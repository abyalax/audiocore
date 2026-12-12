Convert text to speech using edge-tts
```Shell
uv run python -m tts input.txt
```

Convert text to speech using voxcpm
```Shell
uv run python -m tts --engine voxcpm input.txt
```

Convert all .txt files in naration directory
```Shell
uv run python -m tts
```

Convert with custom voice and settings
```Shell
uv run python -m tts --voice id-ID-GadisNeural --rate +15% --pitch +0Hz input.txt
```

Render timeline from TOML script
```Shell
uv run python -m tts script.toml
```

