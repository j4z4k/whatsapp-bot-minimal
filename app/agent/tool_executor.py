import json
import uuid
from decimal import Decimal
from difflib import SequenceMatcher

from app.cache import redis_client
from app.db import crud
from app.db.session import async_session


async def execute_tool(name: str, args: dict, session_id: str) -> str:
    """Führt ein Agent-Tool aus und gibt das Ergebnis als String zurück."""
    session = await redis_client.get_session(session_id)
    if not session:
        return json.dumps({"error": "Session nicht gefunden"})

    restaurant_id = uuid.UUID(session["restaurant_id"])

    if name == "get_menu":
        return await _get_menu(restaurant_id, args.get("category"))

    elif name == "add_item_to_order":
        return await _add_item(session_id, session, restaurant_id, args)

    elif name == "remove_item_from_order":
        return await _remove_item(session_id, session, args)

    elif name == "update_item_quantity":
        return await _update_item_quantity(session_id, session, args)

    elif name == "get_current_order":
        return await _get_current_order(session)

    elif name == "submit_order":
        return await _submit_order(session_id, session, args)

    return json.dumps({"error": f"Unbekanntes Tool: {name}"})


def _fuzzy_match(query: str, menu_items) -> tuple:
    """Findet das beste Menü-Item per Fuzzy-Matching.

    Returns: (matching_item, score) oder (None, 0)
    """
    query_lower = query.lower().strip()

    # 1. Exakte Übereinstimmung
    for mi in menu_items:
        if mi.name.lower() == query_lower:
            return mi, 1.0

    # 2. Teilstring-Match (z.B. "Margherita" in "Pizza Margherita")
    for mi in menu_items:
        if query_lower in mi.name.lower() or mi.name.lower() in query_lower:
            return mi, 0.9

    # 3. SequenceMatcher für Tippfehler (z.B. "Margarita" → "Margherita")
    best_match = None
    best_score = 0.0
    for mi in menu_items:
        score = SequenceMatcher(None, query_lower, mi.name.lower()).ratio()
        if score > best_score:
            best_score = score
            best_match = mi

    if best_score >= 0.6:
        return best_match, best_score

    return None, 0.0


async def _get_menu(restaurant_id: uuid.UUID, category: str | None) -> str:
    async with async_session() as db:
        items = await crud.get_menu(db, restaurant_id, category)
        menu = []
        for item in items:
            entry = {
                "name": item.name,
                "price": f"{item.price:.2f}€",
                "category": item.category,
            }
            if item.description:
                entry["description"] = item.description
            menu.append(entry)
        return json.dumps(menu, ensure_ascii=False)


async def _add_item(
    session_id: str, session: dict, restaurant_id: uuid.UUID, args: dict
) -> str:
    item_name = args["item_name"]
    quantity = args.get("quantity", 1)
    notes = args.get("notes", "")

    # Prüfen ob Gericht auf der Karte steht
    async with async_session() as db:
        menu_items = await crud.get_menu(db, restaurant_id)

    matching, score = _fuzzy_match(item_name, menu_items)

    if not matching:
        available = [mi.name for mi in menu_items]
        return json.dumps(
            {
                "error": f"'{item_name}' steht nicht auf der Speisekarte.",
                "available": available,
            },
            ensure_ascii=False,
        )

    # Bei unsicherem Match den korrekten Namen mitgeben
    matched_info = {}
    if score < 0.9:
        matched_info["hinweis"] = f"Meinten Sie '{matching.name}'? Wurde als '{matching.name}' hinzugefügt."

    # Prüfen ob Item schon in Bestellung — dann Menge erhöhen
    for existing in session["current_order"]:
        if existing["name"] == matching.name:
            existing["quantity"] += quantity
            if notes:
                existing["notes"] = notes
            await redis_client.save_session(session_id, session)
            return json.dumps(
                {
                    "added": matching.name,
                    "quantity": existing["quantity"],
                    "price": f"{matching.price:.2f}€",
                    "hinweis": f"Menge auf {existing['quantity']} erhöht.",
                    **matched_info,
                },
                ensure_ascii=False,
            )

    order_item = {
        "name": matching.name,
        "quantity": quantity,
        "price": str(matching.price),
        "notes": notes,
    }

    session["current_order"].append(order_item)
    await redis_client.save_session(session_id, session)

    return json.dumps(
        {
            "added": matching.name,
            "quantity": quantity,
            "price": f"{matching.price:.2f}€",
            **matched_info,
        },
        ensure_ascii=False,
    )


async def _remove_item(session_id: str, session: dict, args: dict) -> str:
    item_name = args["item_name"].lower()
    order = session["current_order"]

    for i, item in enumerate(order):
        if item["name"].lower() == item_name or item_name in item["name"].lower():
            removed = order.pop(i)
            await redis_client.save_session(session_id, session)
            return json.dumps(
                {"removed": removed["name"]}, ensure_ascii=False
            )

    # Fuzzy-Suche in der Bestellung
    best_match = None
    best_score = 0.0
    best_idx = 0
    for i, item in enumerate(order):
        score = SequenceMatcher(None, item_name, item["name"].lower()).ratio()
        if score > best_score:
            best_score = score
            best_match = item
            best_idx = i

    if best_match and best_score >= 0.6:
        removed = order.pop(best_idx)
        await redis_client.save_session(session_id, session)
        return json.dumps(
            {"removed": removed["name"]}, ensure_ascii=False
        )

    return json.dumps(
        {"error": f"'{args['item_name']}' ist nicht in der Bestellung."}, ensure_ascii=False
    )


async def _update_item_quantity(session_id: str, session: dict, args: dict) -> str:
    item_name = args["item_name"].lower()
    new_quantity = args["quantity"]
    order = session["current_order"]

    for item in order:
        if item["name"].lower() == item_name or item_name in item["name"].lower():
            if new_quantity <= 0:
                order.remove(item)
                await redis_client.save_session(session_id, session)
                return json.dumps({"removed": item["name"]}, ensure_ascii=False)
            item["quantity"] = new_quantity
            await redis_client.save_session(session_id, session)
            return json.dumps(
                {"updated": item["name"], "quantity": new_quantity},
                ensure_ascii=False,
            )

    return json.dumps(
        {"error": f"'{args['item_name']}' ist nicht in der Bestellung."}, ensure_ascii=False
    )


async def _get_current_order(session: dict) -> str:
    order = session["current_order"]
    if not order:
        return json.dumps({"message": "Die Bestellung ist noch leer."}, ensure_ascii=False)

    total = sum(Decimal(item["price"]) * item["quantity"] for item in order)
    return json.dumps(
        {"items": order, "total": f"{total:.2f}€"},
        ensure_ascii=False,
    )


async def _submit_order(session_id: str, session: dict, args: dict) -> str:
    order = session["current_order"]
    if not order:
        return json.dumps({"error": "Bestellung ist leer."}, ensure_ascii=False)

    delivery_type = args["delivery_type"]
    address = args.get("address")

    if delivery_type == "delivery" and not address:
        return json.dumps(
            {"error": "Für Lieferung wird eine Adresse benötigt."}, ensure_ascii=False
        )

    total = sum(Decimal(item["price"]) * item["quantity"] for item in order)
    restaurant_id = uuid.UUID(session["restaurant_id"])

    async with async_session() as db:
        db_order = await crud.create_order(
            db=db,
            restaurant_id=restaurant_id,
            channel=session["channel"],
            items=order,
            total=total,
            customer_phone=session.get("customer_phone"),
            delivery_type=delivery_type,
            address=address,
        )

    # Dashboard benachrichtigen
    from app.dashboard.manager import dashboard_manager

    await dashboard_manager.broadcast_order(
        {
            "id": str(db_order.id),
            "channel": session["channel"],
            "items": order,
            "total": f"{total:.2f}€",
            "delivery_type": delivery_type,
            "address": address,
            "customer_phone": session.get("customer_phone"),
            "created_at": db_order.created_at.isoformat(),
        }
    )

    # Session-Bestellung leeren (Session bleibt für Folgefragen)
    session["current_order"] = []
    await redis_client.save_session(session_id, session)

    return json.dumps(
        {
            "success": True,
            "order_id": str(db_order.id),
            "total": f"{total:.2f}€",
            "delivery_type": delivery_type,
        },
        ensure_ascii=False,
    )
