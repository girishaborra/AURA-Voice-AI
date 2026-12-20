"""Voice output helpers.

In this version the browser speaks the reply using the SpeechSynthesis API, so the backend only
tells the frontend which voice language to use. A server-side engine (for example Edge-TTS)
can be added here later without changing the rest of the app.
"""

VOICE_LANG = {"en": "en-IN", "hi": "hi-IN", "te": "te-IN"}


def voice_lang(language: str) -> str:
    return VOICE_LANG.get(language, "en-IN")


def guess_language(text: str) -> str:
    """Guess the language of typed text from its script (Devanagari = Hindi, Telugu script = Telugu)."""
    for ch in text:
        code = ord(ch)
        if 0x0900 <= code <= 0x097F:
            return "hi"
        if 0x0C00 <= code <= 0x0C7F:
            return "te"
    return "en"
