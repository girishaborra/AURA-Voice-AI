"""Speech-to-text using Faster-Whisper (runs locally on CPU)."""

import config

_model = None


def get_model():
    """Load the Whisper model on first use so the server starts quickly."""
    global _model
    if _model is None:
        from faster_whisper import WhisperModel

        _model = WhisperModel(config.WHISPER_MODEL, device="cpu", compute_type="int8")
    return _model


def transcribe_audio(audio_path: str) -> dict:
    model = get_model()
    segments, info = model.transcribe(audio_path, beam_size=5, vad_filter=True)
    text = " ".join(segment.text.strip() for segment in segments).strip()

    # Only English, Hindi and Telugu are supported replies; anything else falls back to English.
    language = info.language if info.language in config.SUPPORTED_LANGUAGES else "en"
    return {
        "text": text,
        "language": language,
        "detected_language": info.language,
        "confidence": round(float(info.language_probability), 2),
    }
