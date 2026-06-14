from __future__ import annotations

import re
from typing import Iterable

from .chords import ChordSymbol, parse_chord

_TOKEN_SPLIT_RE = re.compile(r"[\s,]+")


def _clean_token(token: str) -> str:
    return token.strip().strip("[](){}")


def _tokens(segment: str) -> list[str]:
    # Treat spaced hyphens as separators without breaking names like F#m.
    segment = re.sub(r"\s+-\s+", " ", segment)
    return [
        cleaned
        for raw in _TOKEN_SPLIT_RE.split(segment.strip())
        if (cleaned := _clean_token(raw))
    ]


def parse_progression(text: str) -> list[list[ChordSymbol]]:
    """Parse a user chord progression into bars.

    Examples:
        "C G Am F"          -> [[C], [G], [Am], [F]]
        "| C | G | Am F |"  -> [[C], [G], [Am, F]]
    """
    if not text or not text.strip():
        raise ValueError("Progression cannot be empty")

    text = text.strip()
    if "|" in text:
        bars: list[list[ChordSymbol]] = []
        for segment in text.split("|"):
            tokens = _tokens(segment)
            if not tokens:
                continue
            bars.append([parse_chord(token) for token in tokens])
        if not bars:
            raise ValueError("No chords found in progression")
        return bars

    tokens = _tokens(text)
    if not tokens:
        raise ValueError("No chords found in progression")
    return [[parse_chord(token)] for token in tokens]


def flatten_bars(bars: Iterable[Iterable[ChordSymbol]]) -> list[ChordSymbol]:
    return [chord for bar in bars for chord in bar]


def format_bars(bars: Iterable[Iterable[ChordSymbol]], capo: int = 0, difficulty: str = "beginner") -> str:
    rendered: list[str] = []
    for bar in bars:
        names = [chord.transpose(-capo).simplified(difficulty).shape_name() for chord in bar]
        rendered.append(" ".join(names))
    return "| " + " | ".join(rendered) + " |"


def format_original_bars(bars: Iterable[Iterable[ChordSymbol]]) -> str:
    rendered: list[str] = []
    for bar in bars:
        names = [chord.original or chord.name() for chord in bar]
        rendered.append(" ".join(names))
    return "| " + " | ".join(rendered) + " |"
