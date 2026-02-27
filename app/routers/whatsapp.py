import logging

from fastapi import APIRouter, Request
from twilio.rest import Client

from app.agent.agent import run_agent
from app.cache.redis_client import get_or_create_session
from app.config import settings
from app.db import crud
from app.db.session import async_session

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/webhook", tags=["whatsapp"])


@router.post("/whatsapp")
async def whatsapp_webhook(request: Request):
    """Empfängt eingehende WhatsApp-Nachrichten von Twilio."""
    form = await request.form()
    from_number = form.get("From", "")  # whatsapp:+4917XXXXXXXX
    to_number = form.get("To", "")  # whatsapp:+49XXXXXXXXXX
    message = form.get("Body", "")

    logger.info(f"WhatsApp von {from_number}: {message}")

    # Restaurant anhand der Twilio-WhatsApp-Nummer finden
    async with async_session() as db:
        restaurant = await crud.get_restaurant_by_whatsapp(db, to_number)

    if not restaurant:
        logger.warning(f"Kein Restaurant für WhatsApp-Nummer {to_number}")
        return {"status": "no_restaurant"}

    # Session holen oder erstellen
    session_id = await get_or_create_session(from_number, restaurant.id, "whatsapp")

    # Agent ausführen
    response_text = await run_agent(message, session_id)

    # Antwort per Twilio senden
    twilio_client = Client(settings.twilio_account_sid, settings.twilio_auth_token)
    twilio_client.messages.create(
        from_=to_number,
        to=from_number,
        body=response_text,
    )

    return {"status": "ok"}
