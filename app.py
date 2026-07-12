"""Gradio-Benutzeroberflaeche fuer den Pydantic-AI-Chatbot.

Diese Datei enthaelt ausschliesslich die Praesentationsschicht. Die gesamte
Chatbot-Logik wird aus :mod:`agent` importiert, sodass UI und Logik klar
getrennt bleiben.

Start:
    python app.py
"""

from __future__ import annotations

import sys
from collections.abc import AsyncIterator
from typing import Any

import gradio as gr

try:
    from agent import MissingAPIKeyError, stream_response
except RuntimeError as exc:
    if type(exc).__name__ != "MissingAPIKeyError":
        raise
    print(f"[Konfigurationsfehler] {exc}", file=sys.stderr)
    raise SystemExit(1) from exc

from pydantic_ai.messages import (
    ModelMessage,
    ModelRequest,
    ModelResponse,
    TextPart,
    UserPromptPart,
)

TITLE: str = "Pydantic AI Chatbot"
DESCRIPTION: str = (
    "Ein Chatbot auf Basis von Pydantic AI (gpt-5-mini mit Fallback auf "
    "gpt-4o-mini) und Gradio. Frag mich z. B. nach der aktuellen Uhrzeit."
)


def _extract_text(content: Any) -> str | None:
    """Extrahiert Text aus einem Gradio-Nachrichteninhalt.

    Gradio 6 liefert ``content`` als String oder als Liste von Text-/Datei-Teilen.

    Args:
        content: Der ``content``-Wert einer Gradio-Chat-Nachricht.

    Returns:
        Der extrahierte Text oder ``None``, wenn kein Text vorhanden ist.
    """
    if isinstance(content, str):
        return content.strip() or None

    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str) and item.strip():
                parts.append(item.strip())
            elif isinstance(item, dict):
                if item.get("type") == "text" and isinstance(item.get("text"), str):
                    text = item["text"].strip()
                    if text:
                        parts.append(text)
                elif isinstance(item.get("text"), str):
                    text = item["text"].strip()
                    if text:
                        parts.append(text)
        return " ".join(parts) if parts else None

    return None


def _to_message_history(history: list[dict[str, Any]]) -> list[ModelMessage]:
    """Konvertiert den Gradio-Verlauf in Pydantic-AI-Nachrichten.

    Args:
        history: Gespraechsverlauf im Gradio-``MessageDict``-Format.

    Returns:
        Den Verlauf als Liste von :class:`ModelMessage`-Objekten fuer den Agenten.
    """
    messages: list[ModelMessage] = []
    for entry in history:
        role = entry.get("role")
        text = _extract_text(entry.get("content"))
        if not text:
            continue
        if role == "user":
            messages.append(ModelRequest(parts=[UserPromptPart(content=text)]))
        elif role == "assistant":
            messages.append(ModelResponse(parts=[TextPart(content=text)]))
    return messages


def _format_chat_error(exc: Exception) -> str:
    """Formatiert API-Fehler verstaendlich fuer die Chat-Oberflaeche."""
    details: list[str] = [str(exc)]
    if hasattr(exc, "exceptions"):
        details = [str(sub) for sub in exc.exceptions] or details

    combined = " ".join(details).lower()
    if "invalid_api_key" in combined or "incorrect api key" in combined:
        hint = (
            "Dein API-Key ist ungueltig. Trage ihn in die Datei '.env' ein "
            "(OPENAI_API_KEY=...), nicht in '.env.example'."
        )
    elif "insufficient_quota" in combined or "exceeded your current quota" in combined:
        hint = (
            "Dein API-Key ist gueltig, aber dein OpenAI-Guthaben ist aufgebraucht. "
            "Bitte Zahlungsmethode und Guthaben unter "
            "https://platform.openai.com/settings/organization/billing pruefen."
        )
    elif "openai_project" in combined or "project" in combined:
        hint = (
            "Fuer Projekt-Keys (sk-proj-...) setze zusaetzlich "
            "OPENAI_PROJECT_ID=proj_... in der '.env'-Datei."
        )
    else:
        hint = (
            "Bitte pruefe in der Datei '.env':\n"
            "- OPENAI_API_KEY muss dein gueltiger Key sein (nicht in .env.example)\n"
            "- Bei sk-proj- Keys oft zusaetzlich OPENAI_PROJECT_ID=proj_... noetig"
        )

    return f"Es ist ein Fehler aufgetreten:\n\n{'; '.join(details)}\n\n{hint}"


async def chat(
    message: str,
    history: list[dict[str, Any]],
) -> AsyncIterator[str]:
    """Verarbeitet eine Nutzernachricht und streamt die Antwort.

    Args:
        message: Die aktuelle Eingabe des Nutzers.
        history: Bisheriger Gespraechsverlauf im Gradio-Message-Format.

    Yields:
        Den fortlaufend gestreamten Gesamttext der Assistentenantwort.
    """
    message_history = _to_message_history(history)
    try:
        async for partial in stream_response(message, message_history):
            yield partial
    except Exception as exc:
        yield _format_chat_error(exc)


demo = gr.ChatInterface(
    fn=chat,
    title=TITLE,
    description=DESCRIPTION,
    examples=[
        "Wie spaet ist es gerade?",
        "Erklaere mir kurz, was Pydantic AI ist.",
    ],
).queue()


if __name__ == "__main__":
    demo.launch()
