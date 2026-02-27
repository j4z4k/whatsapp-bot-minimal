"""Pipecat Voice Pipeline: Twilio Audio → Deepgram STT → Agent → Azure TTS → Twilio Audio"""

import json
import logging
import uuid

from pipecat.frames.frames import (
    EndFrame,
    LLMFullResponseEndFrame,
    LLMFullResponseStartFrame,
    LLMMessagesFrame,
    TextFrame,
    TranscriptionFrame,
)
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.runner import PipelineRunner
from pipecat.pipeline.task import PipelineTask
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor
from pipecat.services.azure import AzureTTSService
from pipecat.services.deepgram import DeepgramSTTService
from pipecat.transports.services.twilio import TwilioTransport, TwilioParams

from app.agent.agent import run_agent
from app.cache import redis_client
from app.config import settings

logger = logging.getLogger(__name__)


class AgentProcessor(FrameProcessor):
    """Pipecat-Processor der Transkripte an den Bestellagenten weiterleitet.

    Empfängt TranscriptionFrames (vom STT), ruft den Agent auf,
    und sendet TextFrames (zum TTS) zurück.
    """

    def __init__(self, session_id: str):
        super().__init__()
        self.session_id = session_id
        self._transcript_buffer = ""

    async def process_frame(self, frame, direction: FrameDirection):
        await super().process_frame(frame, direction)

        if isinstance(frame, TranscriptionFrame):
            text = frame.text.strip()
            if not text:
                return

            logger.info(f"[Voice] Kunde: {text}")

            # Agent aufrufen
            response = await run_agent(text, self.session_id)
            logger.info(f"[Voice] Agent: {response}")

            # Antwort-Text zum TTS senden
            await self.push_frame(LLMFullResponseStartFrame())
            await self.push_frame(TextFrame(text=response))
            await self.push_frame(LLMFullResponseEndFrame())

        elif isinstance(frame, EndFrame):
            await self.push_frame(frame, direction)

        else:
            await self.push_frame(frame, direction)


async def create_voice_pipeline(
    websocket,
    session_id: str,
    stream_sid: str | None = None,
):
    """Erstellt und startet die Pipecat Voice Pipeline für einen Twilio-Anruf.

    Args:
        websocket: FastAPI/Starlette WebSocket
        session_id: Redis Session ID
        stream_sid: Twilio Stream SID (optional, wird aus der Nachricht gelesen)
    """
    transport = TwilioTransport(
        websocket,
        TwilioParams(audio_in_enabled=True, audio_out_enabled=True),
    )

    stt = DeepgramSTTService(
        api_key=settings.deepgram_api_key,
        language="de",
    )

    tts = AzureTTSService(
        api_key=settings.azure_tts_key,
        region=settings.azure_tts_region,
        voice=settings.azure_tts_voice,
    )

    agent = AgentProcessor(session_id=session_id)

    pipeline = Pipeline(
        [
            transport.input(),
            stt,
            agent,
            tts,
            transport.output(),
        ]
    )

    task = PipelineTask(pipeline)
    runner = PipelineRunner()

    # Begrüßung senden
    session = await redis_client.get_session(session_id)
    if session:
        restaurant_id = uuid.UUID(session["restaurant_id"])
        from app.db import crud
        from app.db.session import async_session

        async with async_session() as db:
            restaurant = await crud.get_restaurant_by_id(db, restaurant_id)

        greeting = f"Willkommen bei {restaurant.name if restaurant else 'unserem Restaurant'}! Was darf ich für Sie bestellen?"

        @transport.event_handler("on_client_connected")
        async def on_connected(transport, participant):
            await task.queue_frames(
                [
                    LLMFullResponseStartFrame(),
                    TextFrame(text=greeting),
                    LLMFullResponseEndFrame(),
                ]
            )

    await runner.run(task)
