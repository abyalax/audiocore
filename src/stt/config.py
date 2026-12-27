"""STT settings. Values can be overridden with environment variables or CLI flags."""

import os

LANGUAGE = "ja"
FORMATS = ["kanji", "kana", "romaji"]
OUTPUT_DIR = "output/stt"

# Whisper models supported (run locally with faster-whisper, no paid API)
MODEL_CHOICES = ["tiny", "base", "small", "medium", "large-v3", "large-v3-turbo"]
MODEL = os.getenv("STT_MODEL", "large-v3")

DEVICE = "cuda"
COMPUTE_TYPE = "float16"  # use "int8_float16" if VRAM is tight
BEAM_SIZE = 5
VAD_FILTER = True  # Silero VAD: skips silence and reduces hallucinations
WORD_TIMESTAMPS = True
