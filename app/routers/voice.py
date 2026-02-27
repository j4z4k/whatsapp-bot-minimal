"""Twilio Voice Webhooks: Anruf entgegennehmen und WebSocket-Stream starten."""

import logging
from xml.etree.ElementTree import Element, SubElement, tostring

from fastapi import APIRouter, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import Response

from app.cache.redis_client import create_session
from app.config import settings
from app.db import crud
from app.db.session import async_session
from app.pipeline.voice_pipeline import create_voice_pipeline

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/webhook", tags=["voice"])


def _twiml_connect(websocket_url: str) -> str:
    """Erzeugt TwiML das Twilio anweist, einen WebSocket-Stream zu öffnen."""
    response = Element("Response")
    connect = SubElement(response, "Connect")
    stream = SubElement(connect, "Stream", url=websocket_url)
    return tostring(response, encoding="unicode", xml_declaration=True)


@router.post("/voice")
async def voice_webhook(request: Request):
    """Twilio ruft diesen Endpoint bei eingehendem Anruf auf.

    Wir antworten mit TwiML das einen WebSocket-Stream startet.
    """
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
        response = Element("Response")
        SubElement(response, "Say", voice="alice", language="de-DE").text = (
            "Diese Nummer ist derzeit nicht aktiv. Bitte versuchen Sie es später erneut."
        )
        return Response(
            content=tostring(response, encoding="unicode", xml_declaration=True),
            media_type="application/xml",
        )

    # Session erstellen
    session_id = await create_session(restaurant.id, "voice", caller_number)
    logger.info(f"Voice Session erstellt: {session_id}")

    # WebSocket URL für den Audio-Stream
    proto = "wss" if request.url.scheme == "https" else "ws"
    host = settings.host
    ws_url = f"{proto}://{host}/ws/voice/{session_id}"

    twiml = _twiml_connect(ws_url)
    logger.info(f"TwiML Stream → {ws_url}")

    return Response(content=twiml, media_type="application/xml")
