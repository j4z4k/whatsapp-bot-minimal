"""Seed-Script: Erstellt die Demo-Pizzeria Roma mit Speisekarte.

Ausführen: python -m seed.demo_restaurant
"""

import asyncio
import uuid

from app.db.models import Base, MenuItem, Restaurant
from app.db.session import async_session, engine

RESTAURANT_ID = uuid.UUID("00000000-0000-0000-0000-000000000001")

RESTAURANT = {
    "id": RESTAURANT_ID,
    "name": "Pizzeria Roma",
    "phone_number": "+4930000000001",
    "whatsapp": "whatsapp:+4930000000001",
    "language": "de",
    "active": True,
}

MENU_ITEMS = [
    # Pizza
    {"name": "Margherita", "description": "Tomatensoße, Mozzarella, Basilikum", "price": 8.90, "category": "pizza"},
    {"name": "Salami", "description": "Tomatensoße, Mozzarella, Salami", "price": 10.90, "category": "pizza"},
    {"name": "Prosciutto", "description": "Tomatensoße, Mozzarella, Schinken", "price": 10.90, "category": "pizza"},
    {"name": "Quattro Stagioni", "description": "Tomatensoße, Mozzarella, Schinken, Pilze, Artischocken, Oliven", "price": 12.50, "category": "pizza"},
    {"name": "Quattro Formaggi", "description": "Mozzarella, Gorgonzola, Parmesan, Pecorino", "price": 12.50, "category": "pizza"},
    {"name": "Diavola", "description": "Tomatensoße, Mozzarella, scharfe Salami, Peperoni", "price": 11.90, "category": "pizza"},
    {"name": "Tonno", "description": "Tomatensoße, Mozzarella, Thunfisch, Zwiebeln", "price": 11.50, "category": "pizza"},
    {"name": "Hawaii", "description": "Tomatensoße, Mozzarella, Schinken, Ananas", "price": 10.90, "category": "pizza"},
    # Pasta
    {"name": "Spaghetti Bolognese", "description": "Spaghetti mit Hackfleischsoße", "price": 9.90, "category": "pasta"},
    {"name": "Spaghetti Carbonara", "description": "Spaghetti mit Speck, Ei, Parmesan", "price": 10.50, "category": "pasta"},
    {"name": "Penne Arrabiata", "description": "Penne mit scharfer Tomatensoße", "price": 9.50, "category": "pasta"},
    {"name": "Lasagne", "description": "Klassische Lasagne al Forno", "price": 11.50, "category": "pasta"},
    # Getränke
    {"name": "Cola 0.5l", "price": 2.50, "category": "getraenke"},
    {"name": "Fanta 0.5l", "price": 2.50, "category": "getraenke"},
    {"name": "Wasser 0.5l", "price": 1.80, "category": "getraenke"},
    {"name": "Bier 0.33l", "price": 3.00, "category": "getraenke"},
]


async def seed():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with async_session() as db:
        # Prüfen ob schon vorhanden
        from sqlalchemy import select

        existing = await db.execute(
            select(Restaurant).where(Restaurant.id == RESTAURANT_ID)
        )
        if existing.scalar_one_or_none():
            print("Demo-Restaurant existiert bereits. Überspringe.")
            return

        restaurant = Restaurant(**RESTAURANT)
        db.add(restaurant)

        for item_data in MENU_ITEMS:
            item = MenuItem(restaurant_id=RESTAURANT_ID, **item_data)
            db.add(item)

        await db.commit()
        print(f"Pizzeria Roma mit {len(MENU_ITEMS)} Gerichten erstellt.")


if __name__ == "__main__":
    asyncio.run(seed())
