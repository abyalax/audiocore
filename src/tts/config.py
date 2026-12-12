"""
Configuration for Edge-TTS narration system.
Values below are defaults. They can be overridden by a TOML file or CLI flags.
"""

import tomllib

# Edge-TTS Voice Configuration
DEFAULT_VOICE = "id-ID-ArdiNeural"  # Indonesian male voice
VOICE = "id-ID-ArdiNeural"  # Indonesian male voice

# Alternative voices:
# "id-ID-GadisNeural" - Indonesian female voice
# "en-US-GuyNeural" - English male voice

# Audio Output Configuration
OUTPUT_DIR = "output"
OUTPUT_FORMAT = "mp3"

# TTS Parameters
RATE = "+10%"       # Fast, energetic speaking pace
PITCH = "+3Hz"      # Slightly brighter / higher pitch
VOLUME = "+0%"      # Keep natural volume

# Processing Configuration
MAX_TEXT_LENGTH = 10000
CHUNK_SIZE = 5000

# File Naming
PREFIX = "narration"
FORMAT="mp3"

# Behavior
OVERWRITE = True  # Replace existing output files by default

# Timeline mode (script .toml)
TOTAL_DURATION = ""   # "MM:SS"; empty = end of the last segment
MIN_GAP = 0.3         # minimum silence between segments (seconds)
MAX_RATE = 35         # upper limit for automatic speed-up (percent)

# VoxCPM Configuration
TTS_ENGINE = "edge_tts"  # Options: "edge_tts", "voxcpm"
VOXCPM_MODEL = "openbmb/VoxCPM2"
VOXCPM_LOAD_DENOISER = False
VOXCPM_REFERENCE_WAV = "assets/ref.wav"
VOXCPM_STYLE = "(cheerful but relaxed, warm voice, medium-low pitch, natural pace)"
VOXCPM_CFG_VALUE = 2.0
VOXCPM_INFERENCE_TIMESTEPS = 10


def apply(settings: dict) -> None:
    """Override the defaults above at runtime. None values are ignored."""
    for key, value in settings.items():
        name = key.upper()
        if name not in globals():
            raise ValueError(f"Unknown setting: {key}")
        if value is not None:
            globals()[name] = value


def load_toml(path: str) -> dict:
    """Read a TOML file, apply its [settings] table and return the whole data."""
    with open(path, "rb") as f:
        data = tomllib.load(f)
    apply(data.get("settings", {}))
    return data
