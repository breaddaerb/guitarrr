from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import math

from .audio import estimate_chord_from_chroma
from .chords import parse_chord


@dataclass(frozen=True)
class LabeledChordSegment:
    start: float
    end: float
    label: str
    expected: str


@dataclass(frozen=True)
class ChordEvalRow:
    index: int
    start: float
    end: float
    label: str
    expected: str
    predicted: str
    confidence: float
    correct: bool


@dataclass(frozen=True)
class ChordEvaluation:
    wav_path: Path
    lab_path: Path
    rows: tuple[ChordEvalRow, ...]

    @property
    def correct_count(self) -> int:
        return sum(row.correct for row in self.rows)

    @property
    def total_count(self) -> int:
        return len(self.rows)

    @property
    def accuracy(self) -> float:
        return self.correct_count / self.total_count if self.total_count else math.nan


def reduce_lab_chord_label(label: str) -> str | None:
    """Reduce a common LAB chord label to guitarrr's major/minor vocabulary.

    Examples:
        E:maj   -> E
        F#:min  -> F#m
        C:maj7  -> C
        A:min7  -> Am
        B:7     -> B

    Unsupported diminished/half-diminished labels return None.
    """
    if ":" not in label:
        return None
    root, quality = label.strip().split(":", 1)
    quality = quality.strip().lower()
    if quality in {"maj", "major", "maj7", "7", "dom7", "5"}:
        return root
    if quality in {"min", "minor", "min7"}:
        return f"{root}m"
    return None


def parse_lab_segments(lab_path: Path, only_maj_min: bool = False) -> tuple[LabeledChordSegment, ...]:
    segments: list[LabeledChordSegment] = []
    for line in lab_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        parts = line.split()
        if len(parts) < 3:
            continue
        start_text, end_text, label = parts[:3]
        if only_maj_min and not (label.endswith(":maj") or label.endswith(":min")):
            continue
        expected = reduce_lab_chord_label(label)
        if expected is None:
            continue
        segments.append(LabeledChordSegment(float(start_text), float(end_text), label, expected))
    return tuple(segments)


def equivalent_chords(left: str, right: str) -> bool:
    """Compare chord names enharmonically after reducing quality to major/minor."""
    try:
        left_chord = parse_chord(left)
        right_chord = parse_chord(right)
    except Exception:
        return False
    left_quality = "minor" if left_chord.quality in {"minor", "minor7"} else "major"
    right_quality = "minor" if right_chord.quality in {"minor", "minor7"} else "major"
    return left_chord.root == right_chord.root and left_quality == right_quality


def evaluate_chord_lab(
    wav_path: Path,
    lab_path: Path,
    only_maj_min: bool = False,
    trim_seconds: float = 0.10,
) -> ChordEvaluation:
    try:
        import librosa  # type: ignore
        import numpy as np  # type: ignore
    except Exception as exc:
        raise RuntimeError("librosa/numpy is required for chord evaluation. Install with: pip install -e '.[audio]'") from exc

    wav_path = wav_path.expanduser().resolve()
    lab_path = lab_path.expanduser().resolve()
    segments = parse_lab_segments(lab_path, only_maj_min=only_maj_min)

    y, sr = librosa.load(str(wav_path), sr=22050, mono=True)
    hop_length = 512
    chroma_matrix = librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=hop_length)
    frame_times = librosa.frames_to_time(np.arange(chroma_matrix.shape[1]), sr=sr, hop_length=hop_length)

    rows: list[ChordEvalRow] = []
    for index, segment in enumerate(segments, start=1):
        start = segment.start + trim_seconds
        end = segment.end - trim_seconds
        if end <= start:
            start, end = segment.start, segment.end
        mask = (frame_times >= start) & (frame_times < end)
        if not bool(np.any(mask)):
            mask = (frame_times >= segment.start) & (frame_times < segment.end)
        if not bool(np.any(mask)):
            continue
        mean_chroma = np.asarray(chroma_matrix[:, mask]).mean(axis=1)
        predicted, confidence = estimate_chord_from_chroma([float(value) for value in mean_chroma])
        rows.append(
            ChordEvalRow(
                index=index,
                start=segment.start,
                end=segment.end,
                label=segment.label,
                expected=segment.expected,
                predicted=predicted,
                confidence=confidence,
                correct=equivalent_chords(predicted, segment.expected),
            )
        )

    return ChordEvaluation(wav_path=wav_path, lab_path=lab_path, rows=tuple(rows))


def format_chord_evaluation(evaluation: ChordEvaluation, limit: int | None = 40) -> str:
    accuracy = evaluation.accuracy * 100 if evaluation.total_count else math.nan
    lines = [
        "# Guitarrr chord evaluation",
        "",
        f"- WAV: `{evaluation.wav_path}`",
        f"- LAB: `{evaluation.lab_path}`",
        f"- Accuracy: {evaluation.correct_count}/{evaluation.total_count} ({accuracy:.1f}%)",
        "",
        "## Rows",
        "",
        "```text",
    ]
    rows = evaluation.rows if limit is None else evaluation.rows[:limit]
    for row in rows:
        marker = "OK" if row.correct else "!!"
        lines.append(
            f"{row.index:03d} {row.start:7.2f}-{row.end:7.2f} "
            f"GT={row.label:9s} reduced={row.expected:5s} "
            f"pred={row.predicted:5s} conf={row.confidence:.2f} {marker}"
        )
    if limit is not None and evaluation.total_count > limit:
        lines.append(f"... {evaluation.total_count - limit} more rows")
    lines.extend(["```", ""])

    mismatches = [row for row in evaluation.rows if not row.correct]
    lines.extend(["## Mismatches", "", "```text"])
    if mismatches:
        for row in mismatches[: max(20, limit or 0)]:
            lines.append(
                f"{row.index:03d} {row.start:7.2f}-{row.end:7.2f} "
                f"GT={row.label:9s} pred={row.predicted:5s} conf={row.confidence:.2f}"
            )
        if len(mismatches) > max(20, limit or 0):
            lines.append(f"... {len(mismatches) - max(20, limit or 0)} more mismatches")
    else:
        lines.append("none")
    lines.extend(["```", ""])
    return "\n".join(lines)
