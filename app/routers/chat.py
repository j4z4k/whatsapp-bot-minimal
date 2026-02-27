"""Test-Endpoint: Agent per Text testen, ohne Twilio."""

import uuid

from fastapi import APIRouter
from pydantic import BaseModel

from app.agent.agent import run_agent
from app.cache.redis_client import create_session, get_session
from app.db import crud
from app.db.session import async_session

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None
    restaurant_id: str | None = None


class ChatResponse(BaseModel):
    response: str
    session_id: str


@router.post("", response_model=ChatResponse)
async def chat(req: ChatRequest):
    """Text-Chat mit dem Agent — ideal zum Testen ohne Twilio."""

    if req.session_id:
        session = await get_session(req.session_id)
        if session:
            response_text = await run_agent(req.message, req.session_id)
            return ChatResponse(response=response_text, session_id=req.session_id)

    # Neue Session: Restaurant finden
    if req.restaurant_id:
        r_id = uuid.UUID(req.restaurant_id)
    else:
        # Erstes aktives Restaurant nehmen (Demo-Modus)
        from sqlalchemy import select
        from app.db.models import Restaurant

        async with async_session() as db:
            result = await db.execute(
                select(Restaurant).where(Restaurant.active).limit(1)
            )
            restaurant = result.scalar_one_or_none()

        if not restaurant:
            return ChatResponse(
                response="Kein Restaurant konfiguriert. Bitte zuerst Seed-Daten laden.",
                session_id="",
            )
        r_id = restaurant.id

    session_id = await create_session(r_id, "test")
    response_text = await run_agent(req.message, session_id)
    return ChatResponse(response=response_text, session_id=session_id)
