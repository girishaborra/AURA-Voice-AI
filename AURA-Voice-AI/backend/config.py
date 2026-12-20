"""Central configuration. Values come from the .env file in the project root."""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent

load_dotenv(ROOT_DIR / ".env")
load_dotenv(BASE_DIR / ".env")  # optional fallback

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")  # check Google AI docs for current names
WHISPER_MODEL = os.getenv("WHISPER_MODEL", "base")  # tiny / base / small (small is better for Hindi and Telugu)
DB_PATH = os.getenv("AURA_DB_PATH", str(BASE_DIR / "aura.db"))

FRONTEND_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

MAX_HISTORY = 10      # previous messages sent to the LLM
MAX_TOOL_STEPS = 4    # safety limit on tool-calling rounds per request

SUPPORTED_LANGUAGES = {"en": "English", "hi": "Hindi", "te": "Telugu"}
