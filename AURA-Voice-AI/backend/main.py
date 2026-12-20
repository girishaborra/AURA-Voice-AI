"""FastAPI server for AURA. Run with:  uvicorn main:app --reload"""

import os
import tempfile
import time
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import ai_engine
import config
import database
import speech_to_text
import text_to_speech


@asynccontextmanager
async def lifespan(app: FastAPI):
    database.init_db()
    yield


app = FastAPI(title="AURA Voice AI", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.FRONTEND_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ------------------------------------------------------------------ models
class ChatRequest(BaseModel):
    message: str
    session_id: str = "default"
    language: Optional[str] = None
    stt_ms: float = 0


class TaskCreate(BaseModel):
    title: str


class TaskUpdate(BaseModel):
    done: bool


# ------------------------------------------------------------------ routes
@app.get("/")
def home():
    return {
        "status": "AURA is running",
        "gemini_key_configured": bool(config.GEMINI_API_KEY),
        "model": config.GEMINI_MODEL,
    }


@app.post("/transcribe")
def transcribe(file: UploadFile = File(...)):
    """Receive recorded audio from the browser and return the recognised text."""
    suffix = os.path.splitext(file.filename or "")[1] or ".webm"
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    try:
        tmp.write(file.file.read())
        tmp.close()
        started = time.perf_counter()
        result = speech_to_text.transcribe_audio(tmp.name)
        result["stt_ms"] = int((time.perf_counter() - started) * 1000)
        return result
    except Exception as err:
        raise HTTPException(status_code=500, detail="Speech recognition failed: " + str(err))
    finally:
        tmp.close()
        if os.path.exists(tmp.name):
            os.remove(tmp.name)


@app.post("/chat")
def chat(request: ChatRequest):
    message = request.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="Message is empty.")

    language = request.language
    if language not in config.SUPPORTED_LANGUAGES:
        language = text_to_speech.guess_language(message)

    try:
        result = ai_engine.generate_response(message, request.session_id, language)
    except ai_engine.AIError as err:
        raise HTTPException(status_code=503, detail=str(err))

    database.add_usage(request.session_id, request.stt_ms, result["llm_ms"], len(result["tool_calls"]))

    return {
        "user_message": message,
        "assistant_response": result["text"],
        "language": language,
        "voice_lang": text_to_speech.voice_lang(language),
        "tool_calls": [{"name": t["name"], "args": t["args"]} for t in result["tool_calls"]],
        "timings": {"stt_ms": request.stt_ms, "llm_ms": result["llm_ms"]},
    }


@app.get("/dashboard")
def dashboard():
    return {
        "tasks": database.list_tasks(),
        "reminders": database.list_reminders(),
        "memories": database.list_memories(),
        "history": database.list_messages(30),
        "stats": database.usage_stats(),
        "settings": {
            "llm_model": config.GEMINI_MODEL,
            "whisper_model": config.WHISPER_MODEL,
            "languages": list(config.SUPPORTED_LANGUAGES.values()),
        },
    }


@app.post("/tasks")
def create_task(task: TaskCreate):
    title = task.title.strip()
    if not title:
        raise HTTPException(status_code=400, detail="Task title is empty.")
    return {"id": database.add_task(title), "title": title}


@app.patch("/tasks/{task_id}")
def update_task(task_id: int, update: TaskUpdate):
    if not database.set_task_done(task_id, update.done):
        raise HTTPException(status_code=404, detail="Task not found.")
    return {"status": "updated"}


@app.delete("/tasks/{task_id}")
def remove_task(task_id: int):
    if not database.delete_task(task_id):
        raise HTTPException(status_code=404, detail="Task not found.")
    return {"status": "deleted"}


@app.get("/reminders/due")
def due_reminders():
    return {"due": database.pop_due_reminders()}


@app.delete("/reminders/{reminder_id}")
def remove_reminder(reminder_id: int):
    if not database.delete_reminder(reminder_id):
        raise HTTPException(status_code=404, detail="Reminder not found.")
    return {"status": "deleted"}


@app.delete("/memories/{memory_id}")
def remove_memory(memory_id: int):
    if not database.delete_memory(memory_id):
        raise HTTPException(status_code=404, detail="Memory not found.")
    return {"status": "deleted"}
