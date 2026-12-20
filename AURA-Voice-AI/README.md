# AURA - Intelligent Voice AI Assistant

AURA is a web-based personal voice agent. It understands speech, reasons about requests, remembers facts about you, chooses tools, and carries out tasks, then answers in a spoken voice.

**Stack:** React (Vite) frontend, Python FastAPI backend, Google Gemini (LLM with tool calling), Faster-Whisper (speech-to-text), browser SpeechSynthesis (voice output), SQLite (storage).

## What it can do
- Voice conversations in English, Hindi and Telugu
- Long-term memory ("Remember that I am learning Python")
- Tool calling: web search, reminders, tasks, current time and date, saving memories
- Interrupt AURA while it is speaking
- Dashboard: tasks, reminders, memories, conversation history, usage stats and latency

## How it works

```
Browser (React)                      Backend (FastAPI)
---------------                      -----------------
Mic -> MediaRecorder  --audio-->     /transcribe -> Faster-Whisper -> text + language
text + language       --JSON--->     /chat -> ai_engine.py
                                        |  1. load recent chat history (SQLite)
                                        |  2. add relevant memories to the system prompt
                                        |  3. call Gemini with the tool list
                                        |  4. if Gemini asks for a tool -> run it (validated),
                                        |     send the result back, repeat (max 4 rounds)
                                        |  5. save the conversation, return the final answer
reply text  <--------JSON-----       answer + tools used + timings
SpeechSynthesis speaks the reply
```

Key design decisions (good interview talking points):
- **API keys, reasoning, tools and database stay on the backend.** The browser only handles audio and the interface.
- **Tools are a whitelist.** Gemini can only call functions registered in `backend/tools/__init__.py`, and every argument is validated. It cannot run arbitrary code or shell commands.
- **Honest actions.** The system prompt tells the model never to claim an action succeeded unless the tool result says so.
- **Lazy model loading.** Whisper loads on the first voice request, so the server starts fast.
- **Measured performance.** Every request stores speech-to-text and LLM latency, shown in the Stats tab.

## Folder structure
```
AURA-Voice-AI/
  .env                (you create this from .env.example)
  backend/
    main.py           API routes
    config.py         settings from .env
    ai_engine.py      Gemini + tool-calling loop
    speech_to_text.py Faster-Whisper
    text_to_speech.py voice language helpers
    memory.py         long-term memory
    database.py       SQLite
    tools/            web_search, reminders, task_manager, registry
    requirements.txt
  frontend/
    src/App.jsx       recording, chat flow, interruption
    src/components/   VoiceButton, ChatWindow, Message, Dashboard
    src/services/     api.js, speech.js
```

## Setup (Windows, VS Code)

You need Python 3.9 or newer, Node.js LTS, and VS Code.

### 1. Add your API key
Copy `.env.example` to `.env` in the project root and put your Gemini key in it (free key from Google AI Studio).

### 2. Start the backend (Terminal 1)
```
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```
Open http://127.0.0.1:8000 - you should see `"status": "AURA is running"`. Open http://127.0.0.1:8000/docs to try the API.

On Mac or Linux, activate with `source venv/bin/activate`.

### 3. Start the frontend (Terminal 2, click the + in the VS Code terminal panel)
```
cd frontend
npm install
npm run dev
```
Open http://localhost:5173 in **Chrome or Edge**.

### 4. Use it
1. Type a message first to confirm the AI works.
2. Tap the microphone, speak, then tap again to send. The first voice request downloads the Whisper model, which takes a minute.
3. Tap the button while AURA is speaking to interrupt it.

Things to try:
- "Remember that I am learning Python"
- "Add a task to practise SQL"
- "Remind me in 2 minutes to drink water" (it is announced when due)
- "Search the web for Python courses"
- "What time is it?"
- Hindi or Telugu speech

## Troubleshooting
- **"Cannot reach the AURA backend":** Terminal 1 is not running, or it is not on port 8000.
- **"GEMINI_API_KEY is missing":** the `.env` file is not in the project root, or it is still named `.env.example`.
- **Gemini "model not found":** set a current model name as `GEMINI_MODEL` in `.env`.
- **Microphone blocked:** click the lock icon in the browser address bar and allow the microphone.
- **Hindi or Telugu not recognised well:** set `WHISPER_MODEL=small` in `.env` (slower but more accurate).
- **No Telugu or Hindi voice:** the browser speaks with voices installed on your computer. Install the language voice in your OS settings, or Chrome will fall back to a default voice.
- **PowerShell blocks activate:** run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.

## Next steps (roadmap)
1. Semantic memory with ChromaDB embeddings instead of keyword matching
2. WebSocket streaming of the reply and audio for lower latency
3. Hands-free interruption: detect the user speaking while AURA talks (voice activity detection)
4. Weather and calendar tools
5. Migrate SQLite to PostgreSQL
