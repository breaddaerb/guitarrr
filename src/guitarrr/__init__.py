"""guitarrr: beginner-friendly guitar arrangement utilities."""

from .arranger import arrange_progression, build_markdown
from .audio import analyze_audio_file
from .chords import parse_chord, recommend_capo
from .progression import parse_progression

__all__ = [
    "analyze_audio_file",
    "arrange_progression",
    "build_markdown",
    "parse_chord",
    "parse_progression",
    "recommend_capo",
]

__version__ = "0.1.0"
