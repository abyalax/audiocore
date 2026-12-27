# NVIDIA CUDA Setup on Windows (PowerShell + uv)

This guide configures NVIDIA GPU acceleration for a Python project on Windows using `uv`.

It covers:

- Installing PyTorch with CUDA support.
- Installing CUDA 12 runtime DLLs required by CTranslate2 / Faster-Whisper.
- Copying CUDA DLLs into a system-level directory.
- Updating the Windows System `PATH`.
- Verifying GPU availability and running an inference test.

## 1. Prerequisites

- Windows 10/11 x64.
- NVIDIA GPU with a compatible NVIDIA driver.
- PowerShell 7.
- Python 3.12+ managed by `uv`.
- An existing Python project.

Check the NVIDIA driver:

```powershell
nvidia-smi
```

Check `uv`:

```powershell
uv --version
```

> **Important:** Installing CUDA runtime libraries does not require downgrading your NVIDIA driver. The driver and CUDA runtime are separate components.

## 2. Install PyTorch with CUDA Support

First, make sure the project does not have a CPU-only PyTorch installation.

Use the official PyTorch installation selector:

https://pytorch.org/get-started/locally/

Select:

- OS: Windows
- Package: Pip
- Language: Python
- Compute Platform: CUDA

Copy the generated CUDA installation command.

For example, if the selected CUDA wheel index is `cu128`:

```powershell
uv add torch torchaudio --index-url https://download.pytorch.org/whl/cu128
```

Replace `cu128` with the CUDA version selected from the official installation page.

Verify the installation:

```powershell
uv run python -c "import torch; print('PyTorch:', torch.__version__); print('CUDA build:', torch.version.cuda); print('CUDA available:', torch.cuda.is_available()); print('GPU:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'Unavailable')"
```

Expected output should indicate:

```text
CUDA build: <CUDA version>
CUDA available: True
GPU: <Your NVIDIA GPU>
```

If `CUDA available` is `False`, check the PyTorch installation before proceeding.

## 3. Install CUDA 12 Runtime DLLs for CTranslate2

Faster-Whisper uses CTranslate2, which has its own CUDA runtime requirements.

For the CUDA 12 runtime configuration used in this project, install:

```powershell
uv add `
    "nvidia-cublas-cu12==12.2.1.16; sys_platform == 'win32'" `
    "nvidia-cuda-runtime-cu12==12.2.140; sys_platform == 'win32'"
```

These packages provide the required runtime DLLs without installing the complete CUDA Toolkit.

Verify the DLL directories:

```powershell
$site = uv run python -c "import sysconfig; print(sysconfig.get_paths()['purelib'])"

$cudaDllDirs = @(
    "$site\nvidia\cublas\bin",
    "$site\nvidia\cuda_runtime\bin"
)

foreach ($dir in $cudaDllDirs) {
    Write-Host "`n$dir"

    Get-ChildItem $dir -Filter '*.dll' |
        Select-Object -ExpandProperty Name
}
```

You should find at least:

```text
cublas64_12.dll
cublasLt64_12.dll
cudart64_12.dll
```

## 4. Copy CUDA DLLs to a System Directory

Windows needs to be able to locate these DLLs when CTranslate2 loads its CUDA backend.

This setup copies the DLLs out of the project virtual environment into a persistent system-level directory.

Open **PowerShell 7 as Administrator**, then run:

```powershell
$site = uv run python -c "import sysconfig; print(sysconfig.get_paths()['purelib'])"

$sourceDirs = @{
    cublas       = "$site\nvidia\cublas\bin"
    cuda_runtime = "$site\nvidia\cuda_runtime\bin"
}

$installRoot = "$env:ProgramFiles\CUDA-DLL"

# Validate source directories
foreach ($name in $sourceDirs.Keys) {
    if (-not (Test-Path $sourceDirs[$name])) {
        throw "Source directory not found: $($sourceDirs[$name])"
    }
}

# Copy DLLs
$targetDirs = foreach ($name in $sourceDirs.Keys) {
    $source = $sourceDirs[$name]
    $target = Join-Path $installRoot $name

    New-Item -ItemType Directory -Path $target -Force | Out-Null

    $dlls = Get-ChildItem $source -Filter '*.dll' -File

    if (-not $dlls) {
        throw "No DLL files found in $source"
    }

    Copy-Item "$source\*.dll" -Destination $target -Force

    $target
}

# Update Windows System PATH
$machinePath = [Environment]::GetEnvironmentVariable(
    'Path',
    [EnvironmentVariableTarget]::Machine
)

$existingPaths = @($machinePath -split ';' | Where-Object { $_ })

$newPaths = @($targetDirs | Where-Object {
    $_ -notin $existingPaths
})

if ($newPaths.Count -gt 0) {
    $updatedPath = (@($existingPaths) + $newPaths) -join ';'

    [Environment]::SetEnvironmentVariable(
        'Path',
        $updatedPath,
        [EnvironmentVariableTarget]::Machine
    )
}

# Update current session
$env:PATH = (@($targetDirs) + @($env:PATH -split ';')) -join ';'

Write-Host "`nCUDA DLL installation completed." -ForegroundColor Green
Write-Host "Installed at: $installRoot"

$targetDirs | ForEach-Object {
    Write-Host "  $_"
}
```

The resulting directory structure:

```text
C:\Program Files\CUDA-DLL\
├── cublas\
│   ├── cublas64_12.dll
│   └── cublasLt64_12.dll
└── cuda_runtime\
    └── cudart64_12.dll
```

The script also adds both directories to the Windows **System PATH**.

> Open a new terminal after running the script so other applications can inherit the updated System PATH. The script also updates the current PowerShell session.

## 5. Verify Windows Can Locate the DLLs

Run:

```powershell
$env:PATH -split ';' |
    Where-Object { $_ -like '*CUDA-DLL*' }
```

Check the copied DLLs:

```powershell
Get-ChildItem "$env:ProgramFiles\CUDA-DLL" -Recurse -Filter '*.dll' |
    Select-Object Name, FullName
```

You should see the CUDA DLL directories and files.

## 6. Verify CTranslate2 GPU Support

Check whether CTranslate2 detects the GPU:

```powershell
uv run python -c "import ctranslate2; print('CUDA devices:', ctranslate2.get_cuda_device_count()); print('Compute types:', ctranslate2.get_supported_compute_types('cuda'))"
```

Expected:

```text
CUDA devices: 1
```

The compute types should include `float16` if supported by the GPU and installed CTranslate2 build.

## 7. Test Faster-Whisper GPU Inference

Run an actual transcription test using an existing audio file:

```powershell
$audio = Get-ChildItem -Path .\naration\audio -Filter '*.mp3' |
    Select-Object -First 1 -ExpandProperty FullName

if (-not $audio) {
    throw 'No MP3 file found.'
}

uv run python -c "import sys; from faster_whisper import WhisperModel; model = WhisperModel('tiny', device='cuda', compute_type='float16'); segments, info = model.transcribe(sys.argv[1]); print(''.join(segment.text for segment in segments)); print('Language:', info.language); print('GPU inference successful.')" $audio
```

This test performs actual inference rather than merely initializing the model.

After the test succeeds, run the application:

```powershell
uv run stt .\naration\audio\
```

## 8. Troubleshooting

### `Library cublas64_12.dll is not found or cannot be loaded`

Check:

1. `nvidia-cublas-cu12` is installed in the active `uv` environment.
2. `cublas64_12.dll` exists in `C:\Program Files\CUDA-DLL\cublas`.
3. The `cublas` directory is present in the Windows System PATH.
4. The application is running in a new terminal after the PATH update.

### `CUDA available: False` in PyTorch

Check whether the installed PyTorch build is CPU-only:

```powershell
uv run python -c "import torch; print(torch.__version__); print(torch.version.cuda); print(torch.cuda.is_available())"
```

Reinstall PyTorch using the correct CUDA wheel index if necessary.

### `CUDA devices: 0` in CTranslate2

Check:

- NVIDIA driver installation.
- GPU visibility through `nvidia-smi`.
- CUDA runtime DLL availability.
- CTranslate2 installation and version.

### DLL updates

If you update or reinstall the NVIDIA Python runtime packages, rerun the DLL copy script to synchronize the system-level DLL files with the installed package versions.

## References

- PyTorch installation: https://pytorch.org/get-started/locally/
- CTranslate2 installation: https://opennmt.net/CTranslate2/installation.html
- NVIDIA CUDA installation guide: https://docs.nvidia.com/cuda/cuda-installation-guide-microsoft-windows/
- Faster-Whisper: https://github.com/SYSTRAN/faster-whisper
# Speech-to-text (STT)

STT is Audiocore's speech recognition module. It transcribes audio files and directories using Faster-Whisper.

## Basic usage

Transcribe the sample audio directory with the default `large-v3` model:

```powershell
uv run stt naration/audio/
```

Choose a model or pass a single audio file:

```powershell
uv run stt --model small naration/audio/
uv run stt --model large-v3-turbo lesson01.mp3
```

For Japanese transcription, the module supports kanji, kana, and romaji formats. To request kana and romaji:

```powershell
uv run stt --formats kana,romaji lesson01.mp3
```

See the [Audiocore CLI guide](../../docs/CLI.md#speech-to-text-stt) for more examples. For NVIDIA GPU setup on Windows, see [GPU setup](../../docs/GPU_SETUP.md).
