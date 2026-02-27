import json
import uuid

import redis.asyncio as redis

from app.config import settings

SESSION_TTL = 1800  # 30 Minuten

pool = redis.ConnectionPool.from_url(settings.redis_url, decode_responses=True)


def _get_client() -> redis.Redis:
    return redis.Redis(connection_pool=pool)


async def create_session(
    restaurant_id: uuid.UUID, channel: str, customer_phone: str | None = None
) -> str:
    session_id = str(uuid.uuid4())
    session = {
        "restaurant_id": str(restaurant_id),
        "channel": channel,
        "customer_phone": customer_phone,
        "history": [],
        "current_order": [],
    }
    client = _get_client()
    await client.setex(f"session:{session_id}", SESSION_TTL, json.dumps(session))
    return session_id


async def get_session(session_id: str) -> dict | None:
    client = _get_client()
    data = await client.get(f"session:{session_id}")
    return json.loads(data) if data else None


async def save_session(session_id: str, session: dict) -> None:
    client = _get_client()
    await client.setex(f"session:{session_id}", SESSION_TTL, json.dumps(session))


async def delete_session(session_id: str) -> None:
    client = _get_client()
    await client.delete(f"session:{session_id}")


async def get_or_create_session(
    customer_phone: str, restaurant_id: uuid.UUID, channel: str
) -> str:
    """Sucht eine existierende Session für diese Telefonnummer + Restaurant,
    oder erstellt eine neue."""
    client = _get_client()
    lookup_key = f"lookup:{channel}:{customer_phone}:{restaurant_id}"
    existing_sid = await client.get(lookup_key)

    if existing_sid:
        session = await get_session(existing_sid)
        if session:
            return existing_sid

    session_id = await create_session(restaurant_id, channel, customer_phone)
    await client.setex(lookup_key, SESSION_TTL, session_id)
    return session_id
