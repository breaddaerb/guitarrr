from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Iterable

NOTE_TO_SEMITONE = {
    "C": 0,
    "B#": 0,
    "C#": 1,
    "DB": 1,
    "D": 2,
    "D#": 3,
    "EB": 3,
    "E": 4,
    "FB": 4,
    "E#": 5,
    "F": 5,
    "F#": 6,
    "GB": 6,
    "G": 7,
    "G#": 8,
    "AB": 8,
    "A": 9,
    "A#": 10,
    "BB": 10,
    "B": 11,
    "CB": 11,
}

# Friendly names for guitar chords. Flats are used for the common barre keys.
SEMITONE_TO_NAME = {
    0: "C",
    1: "C#",
    2: "D",
    3: "Eb",
    4: "E",
    5: "F",
    6: "F#",
    7: "G",
    8: "G#",
    9: "A",
    10: "Bb",
    11: "B",
}

QUALITY_SUFFIX = {
    "major": "",
    "minor": "m",
    "dominant7": "7",
    "minor7": "m7",
    "major7": "maj7",
    "sus4": "sus4",
    "add9": "add9",
    "dim": "dim",
}

QUALITY_LABEL = {
    "major": "major",
    "minor": "minor",
    "dominant7": "7",
    "minor7": "m7",
    "major7": "maj7",
    "sus4": "sus4",
    "add9": "add9",
    "dim": "dim",
}

# Fingerings are low-to-high strings: E A D G B e. None means muted.
# The library intentionally favors common beginner/open-shape spellings when possible.
FINGERINGS: dict[str, tuple[int | None, int | None, int | None, int | None, int | None, int | None]] = {
    # Major
    "C": (None, 3, 2, 0, 1, 0),
    "C#": (None, 4, 6, 6, 6, 4),
    "D": (None, None, 0, 2, 3, 2),
    "Eb": (None, 6, 8, 8, 8, 6),
    "E": (0, 2, 2, 1, 0, 0),
    "F": (1, 3, 3, 2, 1, 1),
    "F#": (2, 4, 4, 3, 2, 2),
    "G": (3, 2, 0, 0, 0, 3),
    "Ab": (4, 6, 6, 5, 4, 4),
    "G#": (4, 6, 6, 5, 4, 4),
    "A": (None, 0, 2, 2, 2, 0),
    "Bb": (None, 1, 3, 3, 3, 1),
    "B": (None, 2, 4, 4, 4, 2),
    # Minor
    "Cm": (None, 3, 5, 5, 4, 3),
    "C#m": (None, 4, 6, 6, 5, 4),
    "Dm": (None, None, 0, 2, 3, 1),
    "Ebm": (None, 6, 8, 8, 7, 6),
    "Em": (0, 2, 2, 0, 0, 0),
    "Fm": (1, 3, 3, 1, 1, 1),
    "F#m": (2, 4, 4, 2, 2, 2),
    "Gm": (3, 5, 5, 3, 3, 3),
    "G#m": (4, 6, 6, 4, 4, 4),
    "Am": (None, 0, 2, 2, 1, 0),
    "Bbm": (None, 1, 3, 3, 2, 1),
    "Bm": (None, 2, 4, 4, 3, 2),
    # Dominant 7
    "C7": (None, 3, 2, 3, 1, 0),
    "C#7": (None, 4, 6, 4, 6, 4),
    "D7": (None, None, 0, 2, 1, 2),
    "Eb7": (None, 6, 8, 6, 8, 6),
    "E7": (0, 2, 0, 1, 0, 0),
    "F7": (1, 3, 1, 2, 1, 1),
    "F#7": (2, 4, 2, 3, 2, 2),
    "G7": (3, 2, 0, 0, 0, 1),
    "Ab7": (4, 6, 4, 5, 4, 4),
    "G#7": (4, 6, 4, 5, 4, 4),
    "A7": (None, 0, 2, 0, 2, 0),
    "Bb7": (None, 1, 3, 1, 3, 1),
    "B7": (None, 2, 1, 2, 0, 2),
    # Minor 7 / common color chords
    "Am7": (None, 0, 2, 0, 1, 0),
    "Bm7": (None, 2, 4, 2, 3, 2),
    "Cm7": (None, 3, 5, 3, 4, 3),
    "Dm7": (None, None, 0, 2, 1, 1),
    "Em7": (0, 2, 2, 0, 3, 0),
    "F#m7": (2, 4, 2, 2, 2, 2),
    "Gm7": (3, 5, 3, 3, 3, 3),
    "G#m7": (4, 6, 4, 4, 4, 4),
    # Major 7 / sus / add9 useful for pop songs
    "Cmaj7": (None, 3, 2, 0, 0, 0),
    "Dmaj7": (None, None, 0, 2, 2, 2),
    "Emaj7": (0, 2, 1, 1, 0, 0),
    "Fmaj7": (None, None, 3, 2, 1, 0),
    "Gmaj7": (3, 2, 0, 0, 0, 2),
    "Amaj7": (None, 0, 2, 1, 2, 0),
    "Cadd9": (None, 3, 2, 0, 3, 3),
    "Dsus4": (None, None, 0, 2, 3, 3),
    "Asus4": (None, 0, 2, 2, 3, 0),
    "Esus4": (0, 2, 2, 2, 0, 0),
}

BEGINNER_ALTERNATE_FINGERINGS = {
    # Four-string F avoids the full barre while keeping the chord functional.
    "F": (None, None, 3, 2, 1, 1),
}

EASY_SHAPES = {
    "C",
    "G",
    "D",
    "A",
    "E",
    "Am",
    "Em",
    "Dm",
    "A7",
    "D7",
    "E7",
    "G7",
    "Cadd9",
    "Dsus4",
    "Asus4",
    "Esus4",
    "Cmaj7",
    "Dmaj7",
    "Fmaj7",
}
MEDIUM_SHAPES = {"F", "B7", "Bm", "Bm7", "Bb", "C7", "Dm7", "Am7", "Em7"}

_CHORD_RE = re.compile(r"^([A-Ga-g])([#b♯♭]?)(.*)$")


@dataclass(frozen=True)
class ChordSymbol:
    root: int
    quality: str = "major"
    bass: int | None = None
    original: str | None = None

    @property
    def root_name(self) -> str:
        return note_name(self.root)

    def name(self) -> str:
        return f"{self.root_name}{QUALITY_SUFFIX.get(self.quality, '')}"

    def transpose(self, semitones: int) -> "ChordSymbol":
        bass = None if self.bass is None else (self.bass + semitones) % 12
        return ChordSymbol(
            root=(self.root + semitones) % 12,
            quality=self.quality,
            bass=bass,
            original=self.original,
        )

    def simplified(self, level: str = "beginner") -> "ChordSymbol":
        if level == "intermediate":
            if self.shape_name() in FINGERINGS:
                return self
            # Keep sevenths/colors only when we have a fingering for them.
            if self.quality in {"minor7", "dominant7", "major7", "sus4", "add9"}:
                if self.shape_name() in FINGERINGS:
                    return self
        if self.quality in {"minor", "minor7"}:
            quality = "minor"
        elif self.quality == "dim":
            quality = "minor"
        else:
            quality = "major"
        return ChordSymbol(root=self.root, quality=quality, bass=self.bass, original=self.original)

    def shape_name(self) -> str:
        return f"{self.root_name}{QUALITY_SUFFIX.get(self.quality, '')}"


def note_name(semitone: int) -> str:
    return SEMITONE_TO_NAME[semitone % 12]


def parse_note(note: str) -> int:
    key = note.replace("♯", "#").replace("♭", "b").upper()
    if key not in NOTE_TO_SEMITONE:
        raise ValueError(f"Unsupported note: {note}")
    return NOTE_TO_SEMITONE[key]


def normalize_quality(raw_suffix: str) -> str:
    suffix = raw_suffix.strip()
    suffix = suffix.replace("−", "m").replace("-", "m")
    suffix = suffix.replace("min", "m")
    low = suffix.lower()

    if suffix == "M" or low in {"", "maj", "major"}:
        return "major"
    if low.startswith("maj7") or low.startswith("ma7") or low.startswith("△7"):
        return "major7"
    if low.startswith("add9") or low.startswith("2") or low.startswith("add2"):
        return "add9"
    if low.startswith("sus4") or low == "sus":
        return "sus4"
    if low.startswith("sus2"):
        return "add9"
    if low.startswith("dim") or low.startswith("o"):
        return "dim"
    if low.startswith("m") and not low.startswith("maj"):
        return "minor7" if "7" in low else "minor"
    if low.startswith("7"):
        return "dominant7"
    # C6, C9, C11, C13 are simplified as dominant-family colors for intermediate,
    # and as major chords for beginner mode.
    if low[0:1] in {"6", "9", "11", "13"}:
        return "dominant7" if "7" in low else "major"
    return "major"


def parse_chord(token: str) -> ChordSymbol:
    original = token.strip()
    if not original:
        raise ValueError("Empty chord token")
    token = original.replace("♯", "#").replace("♭", "b")
    if token.upper() in {"N", "NC", "N.C.", "NOCHORD", "NO_CHORD"}:
        raise ValueError("No-chord markers are not supported as playable chords yet")

    if "/" in token:
        head, slash_bass = token.split("/", 1)
        bass_match = _CHORD_RE.match(slash_bass)
        bass = parse_note("".join(bass_match.groups()[:2])) if bass_match else None
        token = head
    else:
        bass = None

    match = _CHORD_RE.match(token)
    if not match:
        raise ValueError(f"Unsupported chord token: {original}")
    letter, accidental, suffix = match.groups()
    root = parse_note(f"{letter.upper()}{accidental}")
    quality = normalize_quality(suffix)
    return ChordSymbol(root=root, quality=quality, bass=bass, original=original)


def fingering_for(symbol: ChordSymbol, difficulty: str = "beginner") -> tuple[int | None, ...]:
    candidate = symbol.simplified(difficulty).shape_name()
    if difficulty == "beginner" and candidate in BEGINNER_ALTERNATE_FINGERINGS:
        return BEGINNER_ALTERNATE_FINGERINGS[candidate]
    if candidate in FINGERINGS:
        return FINGERINGS[candidate]
    major_or_minor = symbol.simplified("beginner").shape_name()
    if major_or_minor in FINGERINGS:
        return FINGERINGS[major_or_minor]
    raise KeyError(f"No fingering known for {symbol.name()}")


def bass_string_for(symbol: ChordSymbol, difficulty: str = "beginner") -> int:
    frets = fingering_for(symbol, difficulty)
    for index, fret in enumerate(frets):
        if fret is not None:
            return 6 - index
    return 6


def frets_by_string(symbol: ChordSymbol, difficulty: str = "beginner") -> dict[int, int | None]:
    frets = fingering_for(symbol, difficulty)
    return {6 - index: fret for index, fret in enumerate(frets)}


def shape_cost(symbol: ChordSymbol, difficulty: str = "beginner") -> float:
    shape = symbol.simplified(difficulty).shape_name()
    if difficulty == "beginner" and shape in BEGINNER_ALTERNATE_FINGERINGS:
        return 1.2
    if shape in EASY_SHAPES:
        return 0.0
    if shape in MEDIUM_SHAPES:
        return 2.0
    if shape in FINGERINGS:
        return 5.0
    return 8.0


@dataclass(frozen=True)
class CapoOption:
    fret: int
    score: float
    chords: tuple[str, ...]


def _unique_in_order(items: Iterable[str]) -> tuple[str, ...]:
    seen: set[str] = set()
    output: list[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            output.append(item)
    return tuple(output)


def recommend_capo(
    chords: Iterable[ChordSymbol],
    max_fret: int = 7,
    difficulty: str = "beginner",
) -> list[CapoOption]:
    """Return capo options ordered by beginner playability.

    A capo option transposes the sounding/original chords down by `fret` semitones,
    yielding the chord shapes the player should finger.
    """
    chord_list = list(chords)
    options: list[CapoOption] = []
    for fret in range(max_fret + 1):
        playable = [chord.transpose(-fret).simplified(difficulty) for chord in chord_list]
        chord_cost = sum(shape_cost(chord, difficulty) for chord in playable)
        capo_cost = fret * 0.75 + max(0, fret - 5) * 1.5
        score = chord_cost + capo_cost
        options.append(
            CapoOption(
                fret=fret,
                score=round(score, 2),
                chords=_unique_in_order(chord.shape_name() for chord in playable),
            )
        )
    return sorted(options, key=lambda item: (item.score, item.fret))


def transpose_chord_name(name: str, semitones: int, difficulty: str = "beginner") -> str:
    return parse_chord(name).transpose(semitones).simplified(difficulty).shape_name()
