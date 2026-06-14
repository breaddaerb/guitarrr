from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RhythmPattern:
    key: str
    name: str
    meter: str
    slots: tuple[str, ...]
    picking: tuple[str, ...]
    description: str
    display: str | None = None

    @property
    def subdivision_count(self) -> int:
        return len(self.slots)

    def strum_text(self) -> str:
        return self.display or " ".join(slot for slot in self.slots if slot)

    def count_labels(self) -> tuple[str, ...]:
        if self.meter == "3/4":
            return ("1", "&", "2", "&", "3", "&")
        return ("1", "&", "2", "&", "3", "&", "4", "&")


RHYTHMS: dict[str, RhythmPattern] = {
    "pop": RhythmPattern(
        key="pop",
        name="流行民谣 4/4",
        meter="4/4",
        slots=("↓", "", "↓", "↑", "", "↑", "↓", "↑"),
        picking=("{bass}", "3", "2", "3", "1", "3", "2", "3"),
        description="常见万能型：下、下上、空上、下上。适合大多数流行弹唱。",
        display="↓ ↓↑ ↑↓↑",
    ),
    "folk": RhythmPattern(
        key="folk",
        name="轻快民谣 4/4",
        meter="4/4",
        slots=("↓", "", "↓", "↑", "↓", "", "↓", "↑"),
        picking=("{bass}", "3", "2", "1", "2", "3", "2", "3"),
        description="更稳定的八分律动，适合中速民谣。",
        display="↓ ↓↑ ↓ ↓↑",
    ),
    "ballad": RhythmPattern(
        key="ballad",
        name="慢歌抒情 4/4",
        meter="4/4",
        slots=("↓", "", "", "↑", "", "↑", "↓", "↑"),
        picking=("{bass}", "3", "2", "1", "2", "3", "2", "3"),
        description="留白更多，适合慢速抒情歌。",
        display="↓ ↑ ↑↓↑",
    ),
    "rock": RhythmPattern(
        key="rock",
        name="简化摇滚 4/4",
        meter="4/4",
        slots=("↓", "↓", "↓", "↓", "↓", "↓", "↓", "↓"),
        picking=("{bass}", "{bass}", "4", "{bass}", "3", "{bass}", "4", "{bass}"),
        description="八分下扫，可加入右手闷音。适合 power-chord 风格简化伴奏。",
        display="↓ ↓ ↓ ↓ ↓ ↓ ↓ ↓",
    ),
    "waltz": RhythmPattern(
        key="waltz",
        name="华尔兹 3/4",
        meter="3/4",
        slots=("↓", "", "↓", "↑", "↓", "↑"),
        picking=("{bass}", "3", "2", "1", "2", "3"),
        description="三拍子：强、弱、弱。",
        display="↓ ↓↑ ↓↑",
    ),
}

ALIASES = {
    "流行": "pop",
    "民谣": "folk",
    "抒情": "ballad",
    "慢歌": "ballad",
    "摇滚": "rock",
    "华尔兹": "waltz",
    "3/4": "waltz",
}


def get_rhythm(style: str = "pop", meter: str | None = None) -> RhythmPattern:
    key = ALIASES.get(style, style).lower()
    if meter == "3/4" and key == "pop":
        key = "waltz"
    rhythm = RHYTHMS.get(key, RHYTHMS["pop"])
    if meter and rhythm.meter != meter:
        if meter == "3/4":
            return RHYTHMS["waltz"]
        # Keep the requested style but default to a 4/4 pattern when unsupported.
    return rhythm


def format_strum_grid(rhythm: RhythmPattern) -> str:
    counts = rhythm.count_labels()
    width = 3
    count_line = "Count : |" + "".join(label.center(width) for label in counts) + "|"
    strum_line = "Strum : |" + "".join((slot or " ").center(width) for slot in rhythm.slots) + "|"
    return f"{count_line}\n{strum_line}"
