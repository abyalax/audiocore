"""
TTS Narration - Simple CLI (supports edge_tts and voxcpm)
"""

import argparse
import sys
from pathlib import Path

from tts import config
from tts.timeline import render_timeline
from tts.tts_engine import convert_all_sync, convert_file_sync


def main() -> int:
    """Parse CLI arguments, run the requested conversion, and return an exit code."""
    parser = argparse.ArgumentParser(description="Convert text to speech using edge-tts or voxcpm")
    parser.add_argument("file", nargs="?", help="A .txt file, or a .toml timeline script (default: all .txt files)")
    parser.add_argument("-c", "--config", help="TOML file with a [settings] table")
    parser.add_argument("-v", "--voice", help=f"Voice to use (default: {config.VOICE})")
    parser.add_argument("--rate", help="Speaking rate, e.g. --rate=+15%%")
    parser.add_argument("--pitch", help="Pitch, e.g. --pitch=+0Hz")
    parser.add_argument("--volume", help="Volume, e.g. --volume=+0%%")
    parser.add_argument("-o", "--output-dir", help="Output directory")
    parser.add_argument("--total", help="Timeline length, e.g. 03:19")
    parser.add_argument(
        "--engine", choices=["edge_tts", "voxcpm"], help=f"TTS engine to use (default: {config.TTS_ENGINE})"
    )

    args = parser.parse_args()

    # Priority: config.py < --config < script [settings] < CLI flags
    cli = {
        "voice": args.voice,
        "rate": args.rate,
        "pitch": args.pitch,
        "volume": args.volume,
        "output_dir": args.output_dir,
        "total_duration": args.total,
        "tts_engine": args.engine,
    }

    try:
        if args.config:
            config.load_toml(args.config)

        if args.file and Path(args.file).suffix.lower() == ".toml":
            script = config.load_toml(args.file)
            config.apply(cli)
            output = render_timeline(args.file, script.get("segment", []))
            print(f"[OK] Saved to: {output}")
            return 0

        config.apply(cli)

        if args.file:
            # Convert single file
            print(f"Converting: {args.file}")
            output = convert_file_sync(args.file)
            print(f"[OK] Saved to: {output}")
        else:
            # Convert all .txt files
            print("Converting all .txt files...")
            results = convert_all_sync()
            print(f"\n[OK] Converted {len(results)} files")

    except Exception as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
