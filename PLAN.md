# Chatbot-Applikation mit Pydantic AI und Gradio

Senior-Python-Architektur: modulare Chatbot-App mit klarer Trennung von Logik (Pydantic AI) und UI (Gradio).

## Projekt-Spezifikationen

| Bereich | Vorgabe |
|---------|---------|
| Sprache | Python 3.12.10 |
| Backend / Logik | Pydantic AI (neueste Version) |
| Frontend | Gradio mit `gr.ChatInterface` |
| LLM | OpenAI `gpt-5-mini` (Fallback: `gpt-4o-mini`) |
| Environment | `.env` fuer API-Keys via `python-dotenv` |

## Architektur-Uebersicht

- **Backend (`agent.py`):** Pydantic-AI-Agent mit System-Prompt, Function-Calling-Tool und asynchronem Streaming
- **Frontend (`app.py`):** Gradio `gr.ChatInterface` fuer die Benutzerinteraktion

**Modularitaet:** UI und Logik sind strikt getrennt -- `app.py` importiert den Agenten ausschliesslich aus `agent.py`.

```mermaid
flowchart LR
    User -->|Nachricht| GradioUI["app.py gr.ChatInterface"]
    GradioUI -->|async stream_response| AgentLogic["agent.py Pydantic AI Agent"]
    AgentLogic -->|FunctionCalling| TimeTool["get_current_time"]
    AgentLogic -->|"gpt-5-mini / Fallback gpt-4o-mini"| OpenAI[(OpenAI API)]
    AgentLogic -->|run_stream stream_text| GradioUI
```

## Dateistruktur

```text
chatbot/
├── requirements.txt    # Python-Abhaengigkeiten
├── .env.example        # Vorlage fuer Umgebungsvariablen
├── agent.py            # Pydantic AI Agent Definition
└── app.py              # Gradio Benutzeroberflaeche
```

## Implementierungsdetails

### 1. `requirements.txt`

Alle Abhaengigkeiten ohne feste Version-Pins (neueste Version):

- `pydantic-ai`
- `openai`
- `gradio`
- `python-dotenv`

### 2. `.env.example`

- Template mit `OPENAI_API_KEY=your-openai-api-key-here`
- Nutzer kopiert nach `.env` und traegt echten Key ein
- `.env` nicht committen

### 3. `agent.py`

**Agent-Konfiguration:**

- `load_dotenv()` beim Import
- Primaermodell: `gpt-5-mini`, Fallback: `gpt-4o-mini` (via `FallbackModel` + `OpenAIChatModel`)
- System-Prompt (`instructions`): definiert den Agenten als hilfsbereiten Assistenten
- Fehlerbehandlung: wenn `OPENAI_API_KEY` fehlt oder Platzhalter ist -> aussagekraeftiger `RuntimeError`

**Tool-Implementierung (Function Calling):**

- `@agent.tool_plain async def get_current_time() -> str` -- einfaches Demo-Tool
- Gibt aktuelle Uhrzeit zurueck, um Function-Calling-Faehigkeit zu demonstrieren
- Vollstaendig async

**Streaming-Funktion:**

- `async def stream_response(message, message_history) -> AsyncIterator[str]`
- Nutzt Pydantic-AI-natives Streaming: `async with agent.run_stream(...) as result` + `result.stream_text()`
- Yieldet kumulativen Text fuer Gradio-`yield`
- Fallback: wenn Streaming nicht verfuegbar, normale `agent.run()`-Antwort

**Coding Guidelines:**

- Type Hints im Python-3.12-Stil (`str | None`, `list[...]`)
- Docstrings fuer Klassen und Funktionen
- Gesamter Code vollstaendig async

### 4. `app.py`

**Gradio ChatInterface:**

- Importiert Agenten-Logik aus `agent.py` (keine Business-Logik in der UI)
- `gr.ChatInterface(fn=chat, type="messages", title=..., examples=[...])`
- `.queue()` aktivieren (erforderlich fuer async Generatoren / Streaming)

**Async Chat-Funktion:**

- `async def chat(message, history) -> AsyncIterator[str]`
- Kommunikation zwischen Gradio und Pydantic AI vollstaendig asynchron
- Streaming: Teilantworten per `yield` an Gradio zurueckgeben
- Gradio-History in Pydantic-AI-`ModelMessage`-Objekte konvertieren

**Fehlerbehandlung:**

- Beim Import/Start: fehlender OpenAI-Key abfangen
- Verstaendliche Fehlermeldung auf stderr, dann `SystemExit(1)`

**Coding Guidelines:**

- Type Hints im Python-3.12-Stil
- Docstrings fuer Funktionen
- Nur Praesentationsschicht

## Datenfluss

1. Nutzer sendet Nachricht in `gr.ChatInterface`
2. `app.py` konvertiert Chat-History in Pydantic-AI-Nachrichten
3. `agent.py` verarbeitet Anfrage asynchron (ggf. Tool-Aufruf `get_current_time`)
4. Antwort wird via `run_stream` / `stream_text` gestreamt
5. Gradio zeigt Antwort schrittweise an

## Start und Nutzung

```powershell
pip install -r requirements.txt
Copy-Item .env.example .env
# In .env den echten OPENAI_API_KEY eintragen
python app.py
```

## Aktueller Status

Die vier Kern-Dateien sind bereits erstellt und syntaktisch geprueft. Offen: Abhaengigkeiten installieren, `.env` anlegen, App testen.

## Hinweise

- Python 3.12.10
- Antwortsprache: Deutsch
- Sicherheit: API-Key nur in `.env`, nie committen
