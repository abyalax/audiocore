# Audiocore CPU and CUDA setup

Audiocore's STT module runs with Faster-Whisper on either CPU or an NVIDIA GPU. Select the device for each run with `--device`, or set `STT_DEVICE` as the default. CPU uses `int8` by default; CUDA uses `float16`.

## CPU

CPU inference needs no NVIDIA driver or CUDA runtime. From the Audiocore project folder, run:

```powershell
uv run stt --device cpu naration/audio/
```

To select a different compute type:

```powershell
uv run stt --device cpu --compute-type int8_float32 naration/audio/
```

## NVIDIA CUDA

Use Windows 10/11 x64, a compatible NVIDIA driver, and Python 3.12 or newer. Check that Windows sees the GPU:

```powershell
nvidia-smi
```

Audiocore's Windows dependencies include the CUDA 12 runtime DLL packages used by CTranslate2/Faster-Whisper. Install or sync project dependencies, then run:

```powershell
uv run stt --device cuda naration/audio/
```

CUDA defaults to `float16`. If VRAM is limited, try:

```powershell
uv run stt --device cuda --compute-type int8_float16 naration/audio/
```

If CTranslate2 cannot load `cublas64_12.dll`, confirm `nvidia-cublas-cu12` and `nvidia-cuda-runtime-cu12` are installed in the active environment and that the NVIDIA driver is current. The [CTranslate2 installation guide](https://opennmt.net/CTranslate2/installation.html) lists its CUDA requirements.

## Set defaults with environment variables

PowerShell:

```powershell
$env:STT_DEVICE = "cpu"  # or "cuda"
$env:STT_COMPUTE_TYPE = "int8"  # optional; defaults by device when unset
uv run stt naration/audio/
```

CLI options override environment defaults for one run:

```powershell
uv run stt --device cuda --compute-type float16 naration/audio/
```

The selected device and compute type are included in each generated STT JSON file. TTS continues to use its selected synthesis engine; these options configure STT inference.
