"""Twilio Voice Webhooks: Anruf entgegennehmen und WebSocket-Stream starten."""

import logging
from xml.etree.ElementTree import Element, SubElement, tostring

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response
from twilio.request_validator import RequestValidator

from app.cache.redis_client import create_session
from app.config import settings
from app.db import crud
from app.db.session import async_session

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/webhook", tags=["voice"])


def _twiml_say(text: str) -> str:
    """Erzeugt TwiML mit einer gesprochenen Nachricht."""
    response = Element("Response")
    SubElement(response, "Say", voice="alice", language="de-DE").text = text
    return tostring(response, encoding="unicode", xml_declaration=True)


def _twiml_connect(websocket_url: str) -> str:
    """Erzeugt TwiML das Twilio anweist, einen WebSocket-Stream zu öffnen."""
    response = Element("Response")
    connect = SubElement(response, "Connect")
    SubElement(connect, "Stream", url=websocket_url)
    return tostring(response, encoding="unicode", xml_declaration=True)


async def _validate_twilio_signature(request: Request) -> bool:
    """Prüft die Twilio-Signatur."""
    if not settings.twilio_auth_token:
        logger.warning("TWILIO_AUTH_TOKEN nicht gesetzt — Signaturprüfung übersprungen")
        return True

    validator = RequestValidator(settings.twilio_auth_token)
    signature = request.headers.get("X-Twilio-Signature", "")
    url = str(request.url)
    form = await request.form()
    params = {k: v for k, v in form.items()}

    return validator.validate(url, params, signature)


@router.post("/voice")
async def voice_webhook(request: Request):
    """Twilio ruft diesen Endpoint bei eingehendem Anruf auf.

    Wir antworten mit TwiML das einen WebSocket-Stream startet.
    """
    # Signatur validieren
    if not await _validate_twilio_signature(request):
        logger.warning("Ungültige Twilio-Signatur bei Voice-Webhook")
        raise HTTPException(status_code=403, detail="Ungültige Signatur")

    form = await request.form()
    called_number = form.get("Called", "")
    caller_number = form.get("From", "")
    call_sid = form.get("CallSid", "")

    logger.info(f"Eingehender Anruf: {caller_number} → {called_number} (SID: {call_sid})")

    # Restaurant anhand der angerufenen Nummer finden
    async with async_session() as db:
        restaurant = await crud.get_restaurant_by_phone(db, called_number)

    if not restaurant:
        logger.warning(f"Kein Restaurant für Nummer {called_number}")
        return Response(
            content=_twiml_say(
                "Diese Nummer ist derzeit nicht aktiv. Bitte versuchen Sie es später erneut."
            ),
            media_type="application/xml",
        )

    # Session erstellen
    session_id = await create_session(restaurant.id, "voice", caller_number)
    logger.info(f"Voice Session erstellt: {session_id} für {restaurant.name}")

    # WebSocket URL für den Audio-Stream
    proto = "wss" if request.url.scheme == "https" else "ws"
    host = settings.host
    ws_url = f"{proto}://{host}/ws/voice/{session_id}"

    twiml = _twiml_connect(ws_url)
    logger.info(f"TwiML Stream → {ws_url}")

    return Response(content=twiml, media_type="application/xml")


@router.post("/voice/status")
async def voice_status(request: Request):
    """Twilio Status-Callback für Anruf-Events (optional konfigurierbar)."""
    form = await request.form()
    call_sid = form.get("CallSid", "")
    call_status = form.get("CallStatus", "")
    logger.info(f"Anruf-Status: {call_sid} → {call_status}")
    return Response(status_code=200)
