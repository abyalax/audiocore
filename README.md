# Audiocore

Audiocore is a Python audio project with two command-line modules:

- **TTS** converts text to speech. It supports Edge TTS and VoxCPM, and can render a timeline from a TOML script.
- **STT** converts speech to text. It uses Faster-Whisper and includes Japanese output formats for kanji, kana, and romaji.

The TTS and STT commands are maintained as separate modules in the same project. Their current Python module and command names remain `tts` and `stt`.

## Requirements

- Windows 10/11 x64 is supported by the GPU setup guide.
- Python 3.12 or newer.
- `uv` for installing dependencies and running the commands.
- STT supports CPU and CUDA inference. TTS engine requirements depend on the selected engine.

## Quick start

Run these commands from the Audiocore project directory.

Text to speech:

```powershell
uv run tts input.txt
uv run tts --engine voxcpm input.txt
```

Speech to text:

```powershell
uv run stt naration/audio/
uv run stt --model small lesson01.mp3
uv run stt --device cpu naration/audio/
uv run stt --device cuda naration/audio/
```

STT defaults to CUDA with `float16`. Use `--device cpu` for CPU inference (default compute type `int8`). `STT_DEVICE` and `STT_COMPUTE_TYPE` can set these defaults through environment variables.

More examples and GPU setup instructions are in [docs/CLI.md](docs/CLI.md) and [docs/GPU_SETUP.md](docs/GPU_SETUP.md).

## Project layout

```text
src/
  tts/       Text-to-speech module
  stt/       Speech-to-text module
docs/        CLI and GPU setup documentation
naration/    Sample narration scripts and audio inputs
```

## Module documentation

### Text-to-speech (TTS)

Use the `tts` command to synthesize text, select an engine and voice, or render a TOML timeline. See [CLI usage](docs/CLI.md#text-to-speech-tts).

### Speech-to-text (STT)

Use the `stt` command to transcribe an audio file or a directory of audio files. The module supports model selection and Japanese kanji, kana, and romaji output. See [CLI usage](docs/CLI.md#speech-to-text-stt).

