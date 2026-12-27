"""Local transcription with faster-whisper."""

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from stt import config

if TYPE_CHECKING:
    from faster_whisper import WhisperModel


@dataclass
class Segment:
    """One timed chunk of transcribed speech."""

    start: float
    end: float
    text: str
    words: list[dict] = field(default_factory=list)


@dataclass
class Transcript:
    """Full transcription result: detected language plus timed segments."""

    language: str
    segments: list[Segment]


_models: dict[tuple[str, str, str], "WhisperModel"] = {}


def _get_model(name: str, device: str, compute_type: str) -> "WhisperModel":
    """Load a faster-whisper model once per process (downloads on first use)."""
    key = (name, device, compute_type)
    if key not in _models:
        from faster_whisper import WhisperModel

        print(
            f"Loading model '{name}' on {device} ({compute_type}) (first run downloads it from Hugging Face, this can take a while)...",
            flush=True,
        )
        _models[key] = WhisperModel(name, device=device, compute_type=compute_type)
        print("Model ready.", flush=True)
    return _models[key]


def transcribe(
    path: str, model_name: str | None = None, device: str | None = None, compute_type: str | None = None
) -> Transcript:
    """Transcribe a Japanese audio file with the given Whisper model."""
    device = device or config.DEVICE
    compute_type = compute_type or config.compute_type_for(device)
    model = _get_model(model_name or config.MODEL, device, compute_type)
    segments, info = model.transcribe(
        path,
        language=config.LANGUAGE,
        beam_size=config.BEAM_SIZE,
        vad_filter=config.VAD_FILTER,
        word_timestamps=config.WORD_TIMESTAMPS,
    )
    out = []
    for seg in segments:  # generator: decoding happens during iteration
        words = [{"word": w.word, "start": w.start, "end": w.end} for w in (seg.words or [])]
        out.append(Segment(seg.start, seg.end, seg.text.strip(), words))
    return Transcript(info.language, out)
