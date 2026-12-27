"""STT settings. Values can be overridden with environment variables or CLI flags."""

import os

LANGUAGE = "ja"
FORMATS = ["kanji", "kana", "romaji"]
OUTPUT_DIR = "output/stt"

# Whisper models supported (run locally with faster-whisper, no paid API)
MODEL_CHOICES = ["tiny", "base", "small", "medium", "large-v3", "large-v3-turbo"]
MODEL = os.getenv("STT_MODEL", "large-v3")

DEVICE = os.getenv("STT_DEVICE", "cuda").lower()
COMPUTE_TYPE = os.getenv("STT_COMPUTE_TYPE")


def compute_type_for(device: str) -> str:
    """Return the configured or recommended compute type for a device."""
    if COMPUTE_TYPE:
        return COMPUTE_TYPE
    return "int8" if device == "cpu" else "float16"


BEAM_SIZE = 5
VAD_FILTER = True  # Silero VAD: skips silence and reduces hallucinations
WORD_TIMESTAMPS = True
