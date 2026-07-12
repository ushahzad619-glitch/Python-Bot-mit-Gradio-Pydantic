# Chatbot-Applikation mit Pydantic AI und Gradio

Eine modulare Chatbot-App mit **Pydantic AI** (Backend/Logik) und **Gradio** (Frontend). Der Agent antwortet auf Deutsch, unterstuetzt Function Calling und streamt Antworten live in die Chat-Oberflaeche.

## Voraussetzungen

- Python **3.12.10** (oder 3.12.x)
- Ein gueltiger **OpenAI API-Key**

## Projektstruktur

```text
.
├── requirements.txt    # Python-Abhaengigkeiten
├── .env.example        # Vorlage fuer Umgebungsvariablen
├── agent.py            # Pydantic-AI-Agent (Logik)
├── app.py              # Gradio ChatInterface (UI)
└── README.md           # Diese Anleitung
```

## Installation

### 1. Abhaengigkeiten installieren

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. API-Key konfigurieren

**Wichtig:** Den echten Key in die Datei **`.env`** eintragen — **nicht** in `.env.example`!

```powershell
Copy-Item .env.example .env
```

Oeffne **`.env`** und setze:

```env
OPENAI_API_KEY=sk-dein-echter-openai-key
OPENAI_PROJECT_ID=proj-deine-project-id
```

`OPENAI_PROJECT_ID` ist nur noetig, wenn dein API-Key an ein bestimmtes OpenAI-Projekt gebunden ist.

**Wichtig:** Die Datei `.env` niemals committen oder teilen.

## App starten

```powershell
.\venv\Scripts\Activate.ps1
python app.py
```

Nach dem Start erreichst du die Chat-Oberflaeche im Browser unter:

- **http://localhost:7860**
- **http://127.0.0.1:7860** (alternative Adresse, gleiche App)

Im Terminal siehst du die URL und den Status des Servers.

## Nutzung

1. Oeffne im Browser: **http://localhost:7860**
2. Schreibe eine Nachricht in das Eingabefeld.
3. Die Antwort erscheint schrittweise (Streaming).
4. Nutze die Beispiel-Fragen als Schnellstart:
   - *"Wie spaet ist es gerade?"* (loest Function Calling mit `get_current_time` aus)
   - *"Erklaere mir kurz, was Pydantic AI ist."*

Der Chatbot merkt sich den bisherigen Gespraechsverlauf innerhalb einer Sitzung.

## Architektur

| Datei | Rolle |
|-------|-------|
| `agent.py` | Pydantic-AI-Agent, System-Prompt, Tool `get_current_time`, Streaming |
| `app.py` | Gradio `gr.ChatInterface`, async Chat-Funktion, History-Konvertierung |

**Datenfluss:**

1. Nutzer sendet Nachricht in Gradio
2. `app.py` wandelt die History in Pydantic-AI-Nachrichten um
3. `agent.py` verarbeitet die Anfrage (ggf. mit Tool-Aufruf)
4. Antwort wird gestreamt zurueck an die UI

## Technische Details

- **LLM:** `gpt-5-mini` mit automatischem Fallback auf `gpt-4o-mini`
- **Streaming:** Pydantic-AI `run_stream()` + `stream_text()`; Fallback auf `agent.run()` bei Fehlern
- **Tool:** `get_current_time` gibt Datum und Uhrzeit zurueck (Demo fuer Function Calling)
- **Sprache:** Assistent antwortet standardmaessig auf Deutsch

## Fehlerbehebung

### "Kein gueltiger OpenAI-API-Key gefunden"

- `.env` existiert nicht oder `OPENAI_API_KEY` ist leer/Platzhalter
- Haeufiger Fehler: Key wurde in `.env.example` statt in `.env` eingetragen
- Loesung: `.env` aus `.env.example` erstellen und echten Key in **`.env`** eintragen

### API-Fehler mit `sk-proj-...`-Keys

- Der **API-Key** gehoert in `OPENAI_API_KEY=sk-proj-...`
- Die **Project ID** gehoert in `OPENAI_PROJECT_ID=proj_...` (Format beginnt mit `proj_`, nicht `sk-proj-`)
- Project ID findest du unter [OpenAI Settings](https://platform.openai.com/settings/organization/general)

### "You exceeded your current quota" / Guthaben aufgebraucht

- Der API-Key ist gueltig, aber dein OpenAI-Guthaben ist leer
- Loesung: Zahlungsmethode und Guthaben unter [OpenAI Billing](https://platform.openai.com/settings/organization/billing) pruefen

### `ModuleNotFoundError: No module named 'pydantic_ai'`

- Abhaengigkeiten fehlen
- Loesung: `pip install -r requirements.txt`

### Port bereits belegt

- Gradio laeuft bereits oder Port 7860 ist belegt
- Loesung: anderen Prozess beenden oder in `app.py` `demo.launch(server_port=7861)` setzen

## Entwicklung

- Logik aendern: `agent.py`
- UI aendern: `app.py`
- Neue Tools: in `agent.py` mit `@agent.tool_plain` registrieren

## Sicherheit

- API-Keys nur in `.env` speichern
- `.env` nicht in Git einchecken
- `.env.example` enthaelt nur einen Platzhalter
