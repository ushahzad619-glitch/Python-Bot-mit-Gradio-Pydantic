"""Pydantic-AI-Agent fuer die Chatbot-Applikation.

Dieses Modul kapselt die gesamte Logik des Chatbots:

- Laden des OpenAI-API-Keys aus der ``.env``-Datei.
- Aufbau des Modells mit automatischem Fallback
  (``gpt-5-mini`` -> ``gpt-4o-mini``).
- Definition des Pydantic-AI-Agenten inklusive System-Prompt.
- Ein Beispiel-Tool (``get_current_time``) zur Demonstration von
  Function Calling.
- Eine asynchrone Streaming-Funktion, die von der UI genutzt wird.

Die UI (``app.py``) importiert ausschliesslich die hier bereitgestellten
Bausteine, sodass Logik und Darstellung sauber getrennt bleiben.
"""

from __future__ import annotations

import os
from collections.abc import AsyncIterator
from datetime import datetime
from zoneinfo import ZoneInfo

from pathlib import Path

from dotenv import load_dotenv
from pydantic_ai import Agent, PartDeltaEvent
from pydantic_ai.messages import ModelMessage, TextPartDelta
from pydantic_ai.models.fallback import FallbackModel
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.run import AgentRunResultEvent

_ENV_PATH = Path(__file__).resolve().parent / ".env"
load_dotenv(_ENV_PATH)

PRIMARY_MODEL: str = "gpt-5-mini"
FALLBACK_MODEL: str = "gpt-4o-mini"

SYSTEM_PROMPT: str = (
    "Du bist ein hilfsbereiter, freundlicher und praeziser Assistent. "
    "Antworte immer auf Deutsch, es sei denn, der Nutzer bittet ausdruecklich "
    "um eine andere Sprache. Wenn du nach der aktuellen Uhrzeit oder dem "
    "aktuellen Datum gefragt wirst, nutze das Tool 'get_current_time'."
)


class MissingAPIKeyError(RuntimeError):
    """Wird ausgeloest, wenn kein OpenAI-API-Key konfiguriert ist."""


def _require_api_key() -> str:
    """Liest den OpenAI-API-Key aus der Umgebung und validiert ihn.

    Returns:
        Den konfigurierten API-Key.

    Raises:
        MissingAPIKeyError: Wenn ``OPENAI_API_KEY`` nicht gesetzt oder leer ist.
    """
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key or api_key == "your-openai-api-key-here":
        raise MissingAPIKeyError(
            "Kein gueltiger OpenAI-API-Key gefunden. Bitte lege eine '.env'-Datei "
            "an (siehe '.env.example') und setze 'OPENAI_API_KEY' auf deinen Key."
        )
    return api_key


def _build_model() -> FallbackModel:
    """Erzeugt das Sprachmodell mit automatischem Fallback.

    Versucht zuerst ``gpt-5-mini`` und faellt bei einem Laufzeitfehler
    (z. B. Modell nicht verfuegbar) automatisch auf ``gpt-4o-mini`` zurueck.

    Returns:
        Ein ``FallbackModel``, das die beiden OpenAI-Modelle kombiniert.
    """
    _require_api_key()
    primary = OpenAIChatModel(PRIMARY_MODEL)
    fallback = OpenAIChatModel(FALLBACK_MODEL)
    return FallbackModel(primary, fallback)


agent: Agent[None, str] = Agent(
    _build_model(),
    instructions=SYSTEM_PROMPT,
)


@agent.tool_plain
async def get_current_time() -> str:
    """Gibt die aktuelle Uhrzeit und das Datum zurueck.

    Returns:
        Ein formatierter String mit Datum und Uhrzeit (Zeitzone Europe/Berlin).
    """
    tz = ZoneInfo("Europe/Berlin")
    now = datetime.now(tz)
    return now.strftime("%A, %d.%m.%Y %H:%M:%S (Europe/Berlin)")


async def stream_response(
    message: str,
    message_history: list[ModelMessage] | None = None,
) -> AsyncIterator[str]:
    """Streamt die Antwort des Agenten als kumulative Textbausteine.

    Nutzt ``run_stream_events``, damit Tool-Aufrufe (z. B. ``get_current_time``)
    vollstaendig ausgefuehrt werden, waehrend der Text parallel gestreamt wird.
    Falls Streaming fehlschlaegt, wird auf ``agent.run()`` zurueckgefallen.

    Args:
        message: Die aktuelle Nutzernachricht.
        message_history: Optionaler Gespraechsverlauf als Pydantic-AI-Nachrichten
            zur Wahrung des Kontextes.

    Yields:
        Den bisher gestreamten Gesamttext der Assistentenantwort.
    """
    history = message_history or []
    try:
        async with agent.run_stream_events(message, message_history=history) as events:
            accumulated = ""
            async for event in events:
                if isinstance(event, PartDeltaEvent) and isinstance(
                    event.delta, TextPartDelta
                ):
                    accumulated += event.delta.content_delta
                    yield accumulated
                elif isinstance(event, AgentRunResultEvent) and not accumulated:
                    output = event.result.output
                    if output:
                        yield output
    except Exception:
        run_result = await agent.run(message, message_history=history)
        yield run_result.output
