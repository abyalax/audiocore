"""STT CLI: transcribe Japanese audio into kanji, kana, and romaji."""

import argparse
import json
import sys
from pathlib import Path

from stt import config
from stt.engines import transcribe
from stt.japanese import to_kana, to_romaji

AUDIO_EXT = {".mp3", ".wav", ".m4a", ".flac", ".ogg", ".webm", ".mp4"}
FORMAT_CHOICES = ("kanji", "kana", "romaji")


def process(path: Path, model: str, formats: list[str], out_dir: Path, device: str, compute_type: str) -> None:
    """Transcribe one file and write one text file per format plus a JSON file."""
    transcript = transcribe(str(path), model, device=device, compute_type=compute_type)
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = path.stem

    rows = []
    for seg in transcript.segments:
        rows.append(
            {
                "start": round(seg.start, 2),
                "end": round(seg.end, 2),
                "kanji": seg.text,
                "kana": to_kana(seg.text),
                "romaji": to_romaji(seg.text),
                "words": seg.words,
            }
        )

    for fmt in formats:
        body = "\n".join(row[fmt] for row in rows)
        (out_dir / f"{stem}.{fmt}.txt").write_text(body, encoding="utf-8")

    payload = {
        "file": path.name,
        "model": model,
        "device": device,
        "compute_type": compute_type,
        "language": transcript.language,
        "segments": rows,
    }
    (out_dir / f"{stem}.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    """Run the STT CLI and return an exit code."""
    parser = argparse.ArgumentParser(description="Japanese speech-to-text: kanji, kana, romaji (local)")
    parser.add_argument("inputs", nargs="+", help="Audio file(s) or folder(s)")
    parser.add_argument(
        "-m",
        "--model",
        choices=config.MODEL_CHOICES,
        default=config.MODEL,
        help=f"Whisper model (default: {config.MODEL})",
    )
    parser.add_argument(
        "--device", choices=("cpu", "cuda"), default=config.DEVICE, help="Inference device (default: STT_DEVICE or cuda)"
    )
    parser.add_argument(
        "--compute-type",
        help="Faster-Whisper compute type (default: int8 for CPU, float16 for CUDA; STT_COMPUTE_TYPE overrides)",
    )
    parser.add_argument("--formats", default=",".join(config.FORMATS), help="Comma-separated: kanji,kana,romaji")
    parser.add_argument("-o", "--output-dir", default=config.OUTPUT_DIR)
    args = parser.parse_args(argv)
    compute_type = args.compute_type or config.compute_type_for(args.device)

    formats = [f.strip() for f in args.formats.split(",") if f.strip()]
    bad = [f for f in formats if f not in FORMAT_CHOICES]
    if bad:
        parser.error(f"Unknown format(s): {', '.join(bad)}")

    files: list[Path] = []
    for inp in args.inputs:
        p = Path(inp)
        if p.is_dir():
            files += sorted(f for f in p.iterdir() if f.suffix.lower() in AUDIO_EXT)
        elif p.is_file():
            files.append(p)
        else:
            print(f"[SKIP] Not found: {inp}", file=sys.stderr)

    if not files:
        print("[ERROR] No audio files to process", file=sys.stderr)
        return 1

    failures = 0
    for f in files:
        print(f"Transcribing: {f.name} [model={args.model}, device={args.device}, compute_type={compute_type}]", flush=True)
        try:
            process(f, args.model, formats, Path(args.output_dir), args.device, compute_type)
            print(f"[OK] {f.name} -> {args.output_dir}", flush=True)
        except Exception as e:
            failures += 1
            print(f"[FAIL] {f.name}: {e}", file=sys.stderr)

    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
