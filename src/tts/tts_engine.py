"""
Edge-TTS Engine module.
"""

import asyncio
from pathlib import Path
from typing import TYPE_CHECKING

import edge_tts

from tts import config

if TYPE_CHECKING:
    from voxcpm import VoxCPM

_voxcpm_model = None


def get_voxcpm_model() -> "VoxCPM":
    """Lazy load the VoxCPM model."""
    global _voxcpm_model
    if _voxcpm_model is None:
        from voxcpm import VoxCPM

        _voxcpm_model = VoxCPM.from_pretrained(config.VOXCPM_MODEL, load_denoiser=config.VOXCPM_LOAD_DENOISER)
    return _voxcpm_model


def synthesize_voxcpm(text: str, output_file: str) -> str:
    """Generate speech using VoxCPM."""
    import soundfile as sf

    model = get_voxcpm_model()
    reference_wav = config.VOXCPM_REFERENCE_WAV
    if not Path(reference_wav).exists():
        raise FileNotFoundError(f"Reference wav file not found: {reference_wav}")

    # Combine style with text
    full_text = config.VOXCPM_STYLE + text

    wav = model.generate(
        text=full_text,
        reference_wav_path=reference_wav,
        cfg_value=config.VOXCPM_CFG_VALUE,
        inference_timesteps=config.VOXCPM_INFERENCE_TIMESTEPS,
    )
    sf.write(output_file, wav, model.tts_model.sample_rate)
    return output_file


async def convert_file(input_file: str, output_file: str = None, max_retries: int = 3) -> str:
    """Convert a text file to audio with retry logic."""
    input_path = Path(input_file)
    if not input_path.exists():
        raise FileNotFoundError(f"File not found: {input_file}")

    with open(input_path, encoding="utf-8") as f:
        text = f.read()

    if output_file is None:
        output_dir = Path(config.OUTPUT_DIR)
        output_dir.mkdir(parents=True, exist_ok=True)
        output_file = str(output_dir / f"{input_path.stem}.{config.FORMAT}")

    # Route to appropriate TTS engine
    if config.TTS_ENGINE == "voxcpm":
        return synthesize_voxcpm(text, output_file)
    else:
        return await synthesize(
            text,
            output_file,
            config.VOICE,
            config.RATE,
            config.PITCH,
            config.VOLUME,
            max_retries,
        )


async def synthesize(
    text: str, output_file: str, voice: str, rate: str, pitch: str, volume: str, max_retries: int = 3
) -> str:
    """Generate speech for a text with retry logic."""
    for attempt in range(max_retries):
        try:
            communicate = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, volume=volume)
            await communicate.save(output_file)
            return output_file
        except Exception:
            if attempt == max_retries - 1:
                raise
            wait_time = (2**attempt) * 2  # Exponential backoff: 2s, 4s
            print(f"  [RETRY] Attempt {attempt + 1}/{max_retries} failed, waiting {wait_time}s...")
            await asyncio.sleep(wait_time)


async def convert_all(pattern: str = "*.txt", delay_between: float = 3.0) -> list[str]:
    """Convert all matching files with delay between conversions."""
    output_dir = Path(config.OUTPUT_DIR)
    output_dir.mkdir(parents=True, exist_ok=True)

    files = list(Path("naration").glob(pattern))
    results = []

    for i, file in enumerate(files):
        try:
            output = await convert_file(str(file))
            results.append(output)
            print(f"[OK] {file.name} -> {output}")
            # Add delay between conversions to avoid rate limiting
            if i < len(files) - 1:
                await asyncio.sleep(delay_between)
        except Exception as e:
            print(f"[FAIL] {file.name}: {e}")

    return results


def convert_file_sync(input_file: str, output_file: str = None, max_retries: int = 3) -> str:
    """Synchronous wrapper for convert_file."""
    return asyncio.run(convert_file(input_file, output_file, max_retries))


def convert_all_sync(pattern: str = "*.txt", delay_between: float = 3.0) -> list[str]:
    """Synchronous wrapper for convert_all."""
    return asyncio.run(convert_all(pattern, delay_between))
