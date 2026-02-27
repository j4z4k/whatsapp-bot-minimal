import logging

from fastapi import APIRouter, HTTPException, Request, Response
from twilio.request_validator import RequestValidator
from twilio.rest import Client

from app.agent.agent import run_agent
from app.cache.redis_client import get_or_create_session
from app.config import settings
from app.db import crud
from app.db.session import async_session

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/webhook", tags=["whatsapp"])


async def _validate_twilio_signature(request: Request) -> bool:
    """Prüft die Twilio-Signatur um sicherzustellen, dass der Request von Twilio kommt."""
    if not settings.twilio_auth_token:
        logger.warning("TWILIO_AUTH_TOKEN nicht gesetzt — Signaturprüfung übersprungen")
        return True

    validator = RequestValidator(settings.twilio_auth_token)
    signature = request.headers.get("X-Twilio-Signature", "")
    url = str(request.url)
    form = await request.form()
    params = {k: v for k, v in form.items()}

    return validator.validate(url, params, signature)


@router.post("/whatsapp")
async def whatsapp_webhook(request: Request):
    """Empfängt eingehende WhatsApp-Nachrichten von Twilio."""
    # Signatur validieren
    if not await _validate_twilio_signature(request):
        logger.warning("Ungültige Twilio-Signatur — Request abgelehnt")
        raise HTTPException(status_code=403, detail="Ungültige Signatur")

    form = await request.form()
    from_number = form.get("From", "")  # whatsapp:+4917XXXXXXXX
    to_number = form.get("To", "")  # whatsapp:+49XXXXXXXXXX
    message = form.get("Body", "")

    if not from_number or not message:
        logger.warning(f"Unvollständiger Request: From={from_number}, Body leer={not message}")
        return Response(status_code=200)

    logger.info(f"WhatsApp von {from_number}: {message[:100]}")

    # Restaurant anhand der Twilio-WhatsApp-Nummer finden
    async with async_session() as db:
        restaurant = await crud.get_restaurant_by_whatsapp(db, to_number)

    if not restaurant:
        logger.warning(f"Kein Restaurant für WhatsApp-Nummer {to_number}")
        return Response(status_code=200)

    # Session holen oder erstellen
    session_id = await get_or_create_session(from_number, restaurant.id, "whatsapp")

    # Agent ausführen
    try:
        response_text = await run_agent(message, session_id)
    except Exception:
        logger.exception(f"Agent-Fehler für Session {session_id}")
        response_text = (
            "Entschuldigung, es gab ein technisches Problem. "
            "Bitte versuchen Sie es in einem Moment erneut."
        )

    # Antwort per Twilio senden
    try:
        twilio_client = Client(settings.twilio_account_sid, settings.twilio_auth_token)
        twilio_client.messages.create(
            from_=to_number,
            to=from_number,
            body=response_text,
        )
    except Exception:
        logger.exception(f"Twilio Sendefehler an {from_number}")

    return Response(status_code=200)


@router.get("/whatsapp")
async def whatsapp_health():
    """Health-Check für den WhatsApp-Webhook (Twilio prüft GET bei Konfiguration)."""
    return {"status": "ok", "webhook": "whatsapp"}
