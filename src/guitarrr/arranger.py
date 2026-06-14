from __future__ import annotations

from dataclasses import dataclass

from .chords import CapoOption, ChordSymbol, recommend_capo
from .progression import flatten_bars, format_bars, format_original_bars, parse_progression
from .rhythm import RhythmPattern, get_rhythm
from .tab import chord_diagram_text, generate_picking_tab, generate_strum_grid, picking_summary
from .theory import KeyGuess, guess_major_key


@dataclass(frozen=True)
class Arrangement:
    original_text: str
    bars: list[list[ChordSymbol]]
    rhythm: RhythmPattern
    capo: int
    capo_options: list[CapoOption]
    key_guess: KeyGuess
    difficulty: str = "beginner"
    tempo: int | None = None

    @property
    def playable_progression(self) -> str:
        return format_bars(self.bars, capo=self.capo, difficulty=self.difficulty)

    @property
    def original_progression(self) -> str:
        return format_original_bars(self.bars)


def arrange_progression(
    progression: str,
    style: str = "pop",
    meter: str | None = None,
    difficulty: str = "beginner",
    capo: int | None = None,
    max_capo: int = 7,
    tempo: int | None = None,
) -> Arrangement:
    bars = parse_progression(progression)
    flat = flatten_bars(bars)
    rhythm = get_rhythm(style=style, meter=meter)
    capo_options = recommend_capo(flat, max_fret=max_capo, difficulty=difficulty)
    selected_capo = capo_options[0].fret if capo is None else capo
    key_guess = guess_major_key(flat)
    return Arrangement(
        original_text=progression,
        bars=bars,
        rhythm=rhythm,
        capo=selected_capo,
        capo_options=capo_options,
        key_guess=key_guess,
        difficulty=difficulty,
        tempo=tempo,
    )


def build_markdown(arrangement: Arrangement) -> str:
    rhythm = arrangement.rhythm
    capo_line = f"Capo: {arrangement.capo}" if arrangement.capo else "Capo: 0（不使用变调夹）"
    tempo_line = f"BPM: {arrangement.tempo}" if arrangement.tempo else "BPM: 未指定"

    capo_rows = []
    for option in arrangement.capo_options[:5]:
        marker = " ← 推荐" if option.fret == arrangement.capo else ""
        chord_list = ", ".join(option.chords)
        capo_rows.append(f"- Capo {option.fret}: {chord_list}，难度分 {option.score}{marker}")

    unique_playable: list[ChordSymbol] = []
    seen: set[str] = set()
    for bar in arrangement.bars:
        for chord in bar:
            playable = chord.transpose(-arrangement.capo).simplified(arrangement.difficulty)
            name = playable.shape_name()
            if name not in seen:
                seen.add(name)
                unique_playable.append(playable)

    chord_diagrams = [chord_diagram_text(chord, arrangement.difficulty) for chord in unique_playable]
    picking_rows = picking_summary(
        arrangement.bars,
        rhythm,
        capo=arrangement.capo,
        difficulty=arrangement.difficulty,
    )

    sections = [
        "# Guitarrr 弹唱谱草稿",
        "",
        "## 基本信息",
        "",
        f"- 可能调性: {arrangement.key_guess.name}",
        f"- {tempo_line}",
        f"- 拍号: {rhythm.meter}",
        f"- {capo_line}",
        f"- 难度: {arrangement.difficulty}",
        "",
        "## 和弦进行",
        "",
        f"- 原始/实际和弦: `{arrangement.original_progression}`",
        f"- 按法和弦: `{arrangement.playable_progression}`",
        "",
        "## 变调夹建议",
        "",
        *capo_rows,
        "",
        "## 扫弦节奏型",
        "",
        f"- 风格: {rhythm.name}",
        f"- 口诀: `{rhythm.strum_text()}`",
        f"- 说明: {rhythm.description}",
        "",
        "```text",
        generate_strum_grid(
            arrangement.bars,
            rhythm,
            capo=arrangement.capo,
            difficulty=arrangement.difficulty,
        ),
        "```",
        "",
        "## 分解和弦节奏型",
        "",
        "弦号说明：1 是最细的 e 弦，6 是最粗的低音 E 弦。",
        "",
        *[f"- `{row}`" for row in picking_rows],
        "",
        "## 简化六线谱（分解和弦版）",
        "",
        "```text",
        generate_picking_tab(
            arrangement.bars,
            rhythm,
            capo=arrangement.capo,
            difficulty=arrangement.difficulty,
        ),
        "```",
        "",
        "## 和弦按法",
        "",
        "低到高六根弦：E A D G B e；x 表示不弹。",
        "",
        *[f"- `{row}`" for row in chord_diagrams],
        "",
        "---",
        "提示：这是可练习的自动改编草稿，不是官方扒谱；实际使用时建议根据原曲微调和弦与节奏。",
    ]
    return "\n".join(sections).rstrip() + "\n"


def build_markdown_from_progression(
    progression: str,
    style: str = "pop",
    meter: str | None = None,
    difficulty: str = "beginner",
    capo: int | None = None,
    max_capo: int = 7,
    tempo: int | None = None,
) -> str:
    return build_markdown(
        arrange_progression(
            progression=progression,
            style=style,
            meter=meter,
            difficulty=difficulty,
            capo=capo,
            max_capo=max_capo,
            tempo=tempo,
        )
    )
