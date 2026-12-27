# Command-line usage

Run commands from the project directory with `uv`.

## Text-to-speech (TTS)

Convert text to speech using the default Edge TTS engine:

```powershell
uv run tts input.txt
```

Use VoxCPM:

```powershell
uv run tts --engine voxcpm input.txt
```

Convert all `.txt` files in the `naration` directory:

```powershell
uv run tts
```

Set a voice and synthesis options:

```powershell
uv run tts --voice id-ID-GadisNeural --rate +15% --pitch +0Hz input.txt
```

Render a timeline from a TOML script:

```powershell
uv run tts script.toml
```

## Speech-to-text (STT)

Transcribe an audio directory with the default large-v3 model:

```powershell
uv run stt naration/audio/
```

Choose a model:

```powershell
uv run stt --model small naration/audio/
uv run stt --model large-v3-turbo lesson01.mp3
```

Select the inference device. CPU uses `int8` by default; CUDA uses `float16` by default:

```powershell
uv run stt --device cpu naration/audio/
uv run stt --device cuda --compute-type int8_float16 naration/audio/
```

The default device is CUDA. Set `STT_DEVICE=cpu` or `STT_DEVICE=cuda` to change it, and set `STT_COMPUTE_TYPE` to override the default compute type. The CLI flags `--device` and `--compute-type` override environment settings for that run. CUDA requires a compatible NVIDIA driver and CUDA runtime libraries; see [GPU setup](GPU_SETUP.md).

For Japanese output, request kana and romaji:

```powershell
uv run stt --formats kana,romaji lesson01.mp3
```

The STT module also supports kanji output. See [the STT module README](../src/stt/README.md) for module-specific details.

