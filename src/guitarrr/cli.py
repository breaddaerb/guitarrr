from __future__ import annotations

import argparse
from dataclasses import replace
from pathlib import Path
import sys

from .arranger import arrange_progression, build_markdown
from .audio import analyze_audio_file, build_audio_markdown
from .evaluation import evaluate_chord_lab, format_chord_evaluation
from .rhythm import RHYTHMS


def _add_arrangement_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--style",
        default="pop",
        choices=sorted(RHYTHMS.keys()),
        help="Rhythm style template.",
    )
    parser.add_argument(
        "--meter",
        default=None,
        choices=["4/4", "3/4"],
        help="Meter override. Defaults to the selected style meter.",
    )
    parser.add_argument(
        "--difficulty",
        default="beginner",
        choices=["beginner", "intermediate"],
        help="How aggressively to simplify chords.",
    )
    parser.add_argument(
        "--capo",
        type=int,
        default=None,
        help="Force a capo fret. If omitted, guitarrr recommends one.",
    )
    parser.add_argument(
        "--max-capo",
        type=int,
        default=7,
        help="Highest capo fret considered for auto recommendation.",
    )
    parser.add_argument("--tempo", type=int, default=None, help="Optional BPM to print in the sheet.")
    parser.add_argument("-o", "--output", type=Path, help="Write markdown to a file instead of stdout.")


def build_chords_parser(prog: str = "guitarrr") -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=prog,
        description="Generate a beginner-friendly guitar song sheet from a chord progression.",
    )
    parser.add_argument(
        "progression",
        help='Chord progression, e.g. "C G Am F" or "| C | G | Am F |"',
    )
    _add_arrangement_options(parser)
    return parser


def build_audio_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="guitarrr audio",
        description="Analyze mp3/mp4/wav audio and generate a beginner-friendly guitar sheet draft.",
    )
    parser.add_argument("input", type=Path, help="Input audio/video file: mp3, mp4, m4a, wav, flac, etc.")
    parser.add_argument(
        "--progression",
        help="Manually provide/override the chord progression while still using audio BPM.",
    )
    parser.add_argument(
        "--chord-engine",
        default="auto",
        choices=["auto", "chroma", "none"],
        help="Chord recognition engine. auto/chroma uses a lightweight librosa chroma baseline.",
    )
    parser.add_argument("--max-bars", type=int, default=32, help="Maximum number of bars to transcribe from audio.")
    parser.add_argument(
        "--wav-out",
        type=Path,
        help="Optional path to keep the decoded mono WAV used for analysis.",
    )
    _add_arrangement_options(parser)
    return parser


def build_eval_lab_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="guitarrr eval-lab",
        description="Evaluate the lightweight chord recognizer against a time-aligned LAB chord file.",
    )
    parser.add_argument("wav", type=Path, help="Input WAV/audio file")
    parser.add_argument("lab", type=Path, help="Time-aligned chord LAB file: start end label")
    parser.add_argument(
        "--only-maj-min",
        action="store_true",
        help="Evaluate only labels that are exactly :maj or :min.",
    )
    parser.add_argument(
        "--trim-seconds",
        type=float,
        default=0.10,
        help="Trim this much time from each segment edge before computing chroma.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=40,
        help="Number of row details to print. Use a negative value for all rows.",
    )
    parser.add_argument("-o", "--output", type=Path, help="Write markdown report to a file instead of stdout.")
    return parser


def _write_or_print(markdown: str, output: Path | None) -> None:
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(markdown, encoding="utf-8")
    else:
        print(markdown, end="")


def chords_main(argv: list[str] | None = None, prog: str = "guitarrr") -> int:
    parser = build_chords_parser(prog=prog)
    args = parser.parse_args(argv)

    try:
        arrangement = arrange_progression(
            progression=args.progression,
            style=args.style,
            meter=args.meter,
            difficulty=args.difficulty,
            capo=args.capo,
            max_capo=args.max_capo,
            tempo=args.tempo,
        )
        markdown = build_markdown(arrangement)
    except Exception as exc:  # pragma: no cover - user-facing CLI boundary
        print(f"guitarrr: {exc}", file=sys.stderr)
        return 2

    _write_or_print(markdown, args.output)
    return 0


def audio_main(argv: list[str] | None = None) -> int:
    parser = build_audio_parser()
    args = parser.parse_args(argv)

    try:
        analysis_meter = args.meter or RHYTHMS[args.style].meter
        analysis = analyze_audio_file(
            input_path=args.input,
            meter=analysis_meter,
            max_bars=args.max_bars,
            chord_engine=args.chord_engine,
            wav_out=args.wav_out,
        )

        progression = args.progression or analysis.progression
        if args.progression:
            analysis = replace(analysis, progression=args.progression)
        arrangement = None
        if progression:
            arrangement = arrange_progression(
                progression=progression,
                style=args.style,
                meter=args.meter,
                difficulty=args.difficulty,
                capo=args.capo,
                max_capo=args.max_capo,
                tempo=args.tempo or analysis.bpm_rounded,
            )
        markdown = build_audio_markdown(analysis, arrangement)
    except Exception as exc:  # pragma: no cover - user-facing CLI boundary
        print(f"guitarrr audio: {exc}", file=sys.stderr)
        return 2

    _write_or_print(markdown, args.output)
    return 0


def eval_lab_main(argv: list[str] | None = None) -> int:
    parser = build_eval_lab_parser()
    args = parser.parse_args(argv)

    try:
        evaluation = evaluate_chord_lab(
            wav_path=args.wav,
            lab_path=args.lab,
            only_maj_min=args.only_maj_min,
            trim_seconds=args.trim_seconds,
        )
        limit = None if args.limit < 0 else args.limit
        markdown = format_chord_evaluation(evaluation, limit=limit)
    except Exception as exc:  # pragma: no cover - user-facing CLI boundary
        print(f"guitarrr eval-lab: {exc}", file=sys.stderr)
        return 2

    _write_or_print(markdown, args.output)
    return 0


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] == "audio":
        return audio_main(args[1:])
    if args and args[0] == "chords":
        return chords_main(args[1:], prog="guitarrr chords")
    if args and args[0] == "eval-lab":
        return eval_lab_main(args[1:])
    return chords_main(args, prog="guitarrr")
