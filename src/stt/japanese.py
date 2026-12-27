"""Kanji -> kana (hiragana) and romaji (Hepburn) conversion via pykakasi."""

import pykakasi

_kks = None


def _converter() -> "pykakasi.kakasi":
    global _kks
    if _kks is None:
        _kks = pykakasi.kakasi()
    return _kks


def to_kana(text: str) -> str:
    """Convert Japanese text to hiragana."""
    return "".join(item["hira"] for item in _converter().convert(text))


def to_romaji(text: str) -> str:
    """Convert Japanese text to space-separated Hepburn romaji."""
    parts = [item["hepburn"] for item in _converter().convert(text)]
    return " ".join(p for p in parts if p.strip())
