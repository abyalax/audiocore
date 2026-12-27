"""Manual VoxCPM comparison script: renders a few cfg/timestep combinations."""

import soundfile as sf
import torch
from voxcpm import VoxCPM

model = VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False)
gaya = "(cheerful but relaxed, warm voice, medium-low pitch, natural pace)"
teks = "Halo teman-teman. Yuk, ikut aku keliling UNISKA Kediri. Itu dia gedung barunya, keren kan."

for cfg, steps in [(2.0, 10), (1.5, 10), (1.5, 20)]:
    torch.manual_seed(42)  # supaya perbandingannya adil
    wav = model.generate(text=gaya + teks, reference_wav_path="ref.wav", cfg_value=cfg, inference_timesteps=steps)
    sf.write(f"s3-cfg{cfg}-step{steps}.wav", wav, model.tts_model.sample_rate)
