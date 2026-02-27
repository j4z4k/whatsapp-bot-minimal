import json
import logging
import uuid

from openai import AsyncOpenAI

from app.agent.prompts import SYSTEM_PROMPT, SYSTEM_PROMPT_VOICE
from app.agent.tool_executor import execute_tool
from app.agent.tools import TOOLS
from app.cache import redis_client
from app.config import settings
from app.db import crud
from app.db.session import async_session

logger = logging.getLogger(__name__)

client = AsyncOpenAI(api_key=settings.openai_api_key)

MAX_TOOL_ROUNDS = 5  # Sicherheitsgrenze gegen Endlos-Loops


async def run_agent(user_message: str, session_id: str) -> str:
    """Hauptschleife des Bestellagenten.

    Nimmt eine User-Nachricht entgegen, führt ggf. Tool Calls aus,
    und gibt die finale Antwort als Text zurück.
    """
    session = await redis_client.get_session(session_id)
    if not session:
        return "Entschuldigung, die Sitzung ist abgelaufen. Bitte versuchen Sie es erneut."

    # Restaurant-Name für den System-Prompt holen
    restaurant_id = uuid.UUID(session["restaurant_id"])
    async with async_session() as db:
        restaurant = await crud.get_restaurant_by_id(db, restaurant_id)
    restaurant_name = restaurant.name if restaurant else "Restaurant"

    # Voice-Kanal bekommt kürzeren, telefon-optimierten Prompt
    channel = session.get("channel", "")
    if channel == "voice":
        system_prompt = SYSTEM_PROMPT_VOICE.format(restaurant_name=restaurant_name)
    else:
        system_prompt = SYSTEM_PROMPT.format(restaurant_name=restaurant_name)

    # Konversationshistorie aufbauen
    messages = [{"role": "system", "content": system_prompt}]
    messages.extend(session.get("history", []))
    messages.append({"role": "user", "content": user_message})

    for _ in range(MAX_TOOL_ROUNDS):
        try:
            response = await client.chat.completions.create(
                model=settings.openai_model,
                messages=messages,
                tools=TOOLS,
                tool_choice="auto",
            )
        except Exception:
            logger.exception("OpenAI API Fehler")
            return "Entschuldigung, es gibt gerade ein technisches Problem. Bitte versuchen Sie es gleich nochmal."

        choice = response.choices[0]

        if choice.finish_reason == "stop" or not choice.message.tool_calls:
            # Finale Antwort
            assistant_text = choice.message.content or ""
            # History aktualisieren
            session["history"].append({"role": "user", "content": user_message})
            session["history"].append({"role": "assistant", "content": assistant_text})
            # History auf letzte 20 Nachrichten begrenzen
            if len(session["history"]) > 20:
                session["history"] = session["history"][-20:]
            await redis_client.save_session(session_id, session)
            return assistant_text

        # Tool Calls verarbeiten
        assistant_msg = {
            "role": "assistant",
            "content": choice.message.content,
            "tool_calls": [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    },
                }
                for tc in choice.message.tool_calls
            ],
        }
        messages.append(assistant_msg)

        for tool_call in choice.message.tool_calls:
            fn_name = tool_call.function.name
            try:
                fn_args = json.loads(tool_call.function.arguments)
            except json.JSONDecodeError:
                fn_args = {}

            logger.info(f"Tool Call: {fn_name}({fn_args})")

            result = await execute_tool(fn_name, fn_args, session_id)

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result,
                }
            )

        # Session nach jedem Tool-Call neu laden (könnte sich geändert haben)
        session = await redis_client.get_session(session_id)

    return "Entschuldigung, es gab ein technisches Problem. Bitte versuchen Sie es erneut."
