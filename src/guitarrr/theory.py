from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Iterable

from .chords import ChordSymbol, note_name

_MAJOR_SCALE = (0, 2, 4, 5, 7, 9, 11)
_MAJOR_QUALITIES = ("major", "minor", "minor", "major", "major", "minor", "dim")


@dataclass(frozen=True)
class KeyGuess:
    name: str
    score: float


def guess_major_key(chords: Iterable[ChordSymbol]) -> KeyGuess:
    chord_list = list(chords)
    if not chord_list:
        return KeyGuess("Unknown", 0.0)

    scores: list[tuple[float, int]] = []
    root_counts = Counter(chord.root for chord in chord_list)
    for tonic in range(12):
        score = 0.0
        for chord in chord_list:
            intervals = [(tonic + interval) % 12 for interval in _MAJOR_SCALE]
            if chord.root not in intervals:
                score -= 1.0
                continue
            degree = intervals.index(chord.root)
            expected_quality = _MAJOR_QUALITIES[degree]
            score += 2.0
            simplified_quality = "minor" if chord.quality in {"minor", "minor7", "dim"} else "major"
            if expected_quality == simplified_quality:
                score += 1.0
            if degree in {0, 4, 5}:  # I, V, vi are strong pop-song anchors.
                score += 0.3
        # Favor keys whose tonic actually appears.
        score += min(root_counts[tonic], 2) * 0.7
        scores.append((score, tonic))

    best_score, best_tonic = max(scores, key=lambda item: item[0])
    return KeyGuess(f"{note_name(best_tonic)} major", round(best_score, 2))
