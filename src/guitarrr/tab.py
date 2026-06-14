from __future__ import annotations

from .chords import ChordSymbol, bass_string_for, frets_by_string, fingering_for
from .rhythm import RhythmPattern

STRING_LINES = (("e", 1), ("B", 2), ("G", 3), ("D", 4), ("A", 5), ("E", 6))
CELL_WIDTH = 3


def _cell(value: int | str | None, played: bool = True) -> str:
    if not played:
        return "-" * CELL_WIDTH
    if value is None:
        return "x".center(CELL_WIDTH, "-")
    return str(value).center(CELL_WIDTH, "-")


def _resolve_pattern_token(token: str, chord: ChordSymbol, difficulty: str) -> int:
    if token == "{bass}":
        return bass_string_for(chord, difficulty)
    return int(token)


def _safe_string_for(chord: ChordSymbol, requested: int, difficulty: str) -> int:
    frets = frets_by_string(chord, difficulty)
    if frets.get(requested) is not None:
        return requested
    # If a requested string is muted, fall back to a nearby playable string.
    playable = [string for string, fret in frets.items() if fret is not None]
    if not playable:
        return requested
    return min(playable, key=lambda string: abs(string - requested))


def picking_pattern_for_chord(chord: ChordSymbol, rhythm: RhythmPattern, difficulty: str = "beginner") -> tuple[int, ...]:
    return tuple(
        _safe_string_for(chord, _resolve_pattern_token(token, chord, difficulty), difficulty)
        for token in rhythm.picking
    )


def _event_allocations(total: int, chord_count: int) -> list[int]:
    base, remainder = divmod(total, chord_count)
    return [base + (1 if index < remainder else 0) for index in range(chord_count)]


def _bar_events(
    bar: list[ChordSymbol],
    rhythm: RhythmPattern,
    capo: int,
    difficulty: str,
) -> list[tuple[ChordSymbol, int]]:
    playable = [chord.transpose(-capo).simplified(difficulty) for chord in bar]
    allocations = _event_allocations(rhythm.subdivision_count, len(playable))
    events: list[tuple[ChordSymbol, int]] = []
    for chord, count in zip(playable, allocations):
        pattern = picking_pattern_for_chord(chord, rhythm, difficulty)
        for string in pattern[:count]:
            events.append((chord, string))
    return events


def generate_picking_tab(
    bars: list[list[ChordSymbol]],
    rhythm: RhythmPattern,
    capo: int = 0,
    difficulty: str = "beginner",
) -> str:
    lines = {label: f"{label}|" for label, _ in STRING_LINES}
    label_line = "  "

    for bar in bars:
        events = _bar_events(bar, rhythm, capo, difficulty)
        bar_width = len(events) * CELL_WIDTH
        chord_names = " ".join(chord.transpose(-capo).simplified(difficulty).shape_name() for chord in bar)
        label_line += chord_names.center(bar_width + 1)

        for label, string_number in STRING_LINES:
            for chord, played_string in events:
                frets = frets_by_string(chord, difficulty)
                lines[label] += _cell(frets.get(string_number), played=(played_string == string_number))
            lines[label] += "|"

    return "\n".join([label_line] + [lines[label] for label, _ in STRING_LINES])


def generate_strum_grid(
    bars: list[list[ChordSymbol]],
    rhythm: RhythmPattern,
    capo: int = 0,
    difficulty: str = "beginner",
) -> str:
    width = 3
    counts = rhythm.count_labels()
    count_bar = "".join(label.center(width) for label in counts)
    strum_bar = "".join((slot or " ").center(width) for slot in rhythm.slots)
    chord_chunks: list[str] = []
    for bar in bars:
        chord_names = [chord.transpose(-capo).simplified(difficulty).shape_name() for chord in bar]
        allocations = _event_allocations(rhythm.subdivision_count, len(chord_names))
        chunk = ""
        for name, count in zip(chord_names, allocations):
            chunk += name.center(count * width)
        chord_chunks.append(chunk)

    lines = [
        "Count : |" + "|".join(count_bar for _ in bars) + "|",
        "Strum : |" + "|".join(strum_bar for _ in bars) + "|",
        "Chord : |" + "|".join(chord_chunks) + "|",
    ]
    return "\n".join(lines)


def chord_diagram_text(chord: ChordSymbol, difficulty: str = "beginner") -> str:
    shape = chord.simplified(difficulty).shape_name()
    frets = fingering_for(chord.simplified(difficulty), difficulty)
    rendered = "".join("x" if fret is None else str(fret) for fret in frets)
    return f"{shape}: {rendered}"


def picking_summary(
    bars: list[list[ChordSymbol]],
    rhythm: RhythmPattern,
    capo: int = 0,
    difficulty: str = "beginner",
) -> list[str]:
    seen: set[str] = set()
    rows: list[str] = []
    for bar in bars:
        for original in bar:
            chord = original.transpose(-capo).simplified(difficulty)
            name = chord.shape_name()
            if name in seen:
                continue
            seen.add(name)
            pattern = "-".join(str(string) for string in picking_pattern_for_chord(chord, rhythm, difficulty))
            rows.append(f"{name}: {pattern}")
    return rows
