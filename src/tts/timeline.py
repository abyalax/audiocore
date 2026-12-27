"""
Timeline mode: render a TOML script into one audio track where every segment
starts at its own timestamp. A segment that is too long for its slot is
re-generated at a faster rate (up to config.MAX_RATE).
"""

import asyncio
import math
import shutil
import subprocess
import wave
from pathlib import Path

from tts import config
from tts.tts_engine import synthesize, synthesize_voxcpm

SAMPLE_RATE = 24000  # edge-tts output rate (mono)
BYTES_PER_SECOND = SAMPLE_RATE * 2  # 16-bit mono
TRIM = "silenceremove=start_periods=1:start_threshold=-50dB"


def to_seconds(value: str | int | float) -> float:
    """Accept 199, "199", "03:19" or "1:02:03.5"."""
    seconds = 0.0
    for part in str(value).split(":"):
        seconds = seconds * 60 + float(part)
    return seconds


def ffmpeg(*args: str) -> None:
    """Run ffmpeg quietly and raise if it fails."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


def read_pcm(mp3: Path) -> bytes:
    """Decode to PCM with leading and trailing silence removed."""
    wav = mp3.with_suffix(".wav")
    ffmpeg(
        "-i",
        str(mp3),
        "-af",
        f"{TRIM},areverse,{TRIM},areverse",
        "-ar",
        str(SAMPLE_RATE),
        "-ac",
        "1",
        "-c:a",
        "pcm_s16le",
        str(wav),
    )
    with wave.open(str(wav), "rb") as f:
        data = f.readframes(f.getnframes())
    wav.unlink()
    return data


async def fit_segment(segment: dict, slot: float, mp3: Path) -> tuple[bytes, int]:
    """Synthesize a segment, speeding it up until it fits in its slot."""
    if config.TTS_ENGINE == "voxcpm":
        # VoxCPM doesn't support rate adjustment
        synthesize_voxcpm(segment["text"], str(mp3))
        pcm = read_pcm(mp3)
        duration = len(pcm) / BYTES_PER_SECOND
        return pcm, 0
    else:
        base = int(str(segment.get("rate", config.RATE)).rstrip("%"))
        rate = base
        while True:
            await synthesize(
                segment["text"],
                str(mp3),
                segment.get("voice", config.VOICE),
                f"{rate:+d}%",
                segment.get("pitch", config.PITCH),
                segment.get("volume", config.VOLUME),
            )
            pcm = read_pcm(mp3)
            duration = len(pcm) / BYTES_PER_SECOND
            if duration <= slot or rate >= config.MAX_RATE:
                return pcm, rate
            needed = math.ceil(((1 + rate / 100) * duration / slot - 1) * 100) + 1
            rate = min(max(needed, rate + 2), config.MAX_RATE)


def srt_time(seconds: float) -> str:
    """Format seconds as an SRT timestamp (HH:MM:SS,mmm)."""
    ms = round(seconds * 1000)
    hours, ms = divmod(ms, 3_600_000)
    minutes, ms = divmod(ms, 60_000)
    secs, ms = divmod(ms, 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{ms:03}"


async def _render(script_path: str, segments: list[dict]) -> str:
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg not found in PATH")
    if not segments:
        raise ValueError("The script has no [[segment]] entries")

    starts = [to_seconds(s["start"]) for s in segments]
    if starts != sorted(set(starts)):
        raise ValueError("Segment start times must be unique and ascending")

    total = to_seconds(config.TOTAL_DURATION) if config.TOTAL_DURATION else None
    if total is not None and total <= starts[-1]:
        raise ValueError("Total duration must be later than the last segment start")

    stem = Path(script_path).stem
    output_dir = Path(config.OUTPUT_DIR)
    clip_dir = output_dir / stem
    clip_dir.mkdir(parents=True, exist_ok=True)

    track = bytearray()
    subtitles = []
    for i, segment in enumerate(segments):
        start = starts[i]
        end = starts[i + 1] if i + 1 < len(segments) else total
        slot = end - start - config.MIN_GAP if end is not None else float("inf")

        mp3 = clip_dir / f"{i + 1:02}.mp3"
        pcm, rate = await fit_segment(segment, slot, mp3)
        duration = len(pcm) / BYTES_PER_SECOND

        # Never overlap: a late segment pushes the next one back
        offset = max(int(start * SAMPLE_RATE) * 2, len(track))
        track.extend(bytes(offset - len(track)))
        track.extend(pcm)

        actual = offset / BYTES_PER_SECOND
        subtitles.append(
            f"{i + 1}\n{srt_time(actual)} --> {srt_time(actual + duration)}\n"
            f"{segment.get('caption', segment['text'])}\n"
        )
        status = "OK" if duration <= slot else "TOO LONG - shorten the text"
        limit = f"/{slot:5.1f}s" if end is not None else ""
        rate_str = f"{rate:+d}%" if rate != 0 else "N/A"
        print(f"{i + 1:02} @{actual:6.1f}s  {duration:5.1f}s{limit}  {rate_str:>5}  {status}")
        await asyncio.sleep(1)  # avoid rate limiting

    if total is not None:
        length = int(total * SAMPLE_RATE) * 2
        if len(track) > length:
            print(f"[WARN] Track exceeds total by {(len(track) - length) / BYTES_PER_SECOND:.1f}s")
        else:
            track.extend(bytes(length - len(track)))

    full_wav = output_dir / f"{stem}.wav"
    with wave.open(str(full_wav), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SAMPLE_RATE)
        f.writeframes(bytes(track))

    output = output_dir / f"{stem}.{config.FORMAT}"
    if output != full_wav:
        ffmpeg("-i", str(full_wav), "-b:a", "128k", str(output))
        full_wav.unlink()

    (output_dir / f"{stem}.srt").write_text("\n".join(subtitles), encoding="utf-8")
    return str(output)


def render_timeline(script_path: str, segments: list[dict]) -> str:
    """Render a timeline script to a single audio file and return its path."""
    return asyncio.run(_render(script_path, segments))
