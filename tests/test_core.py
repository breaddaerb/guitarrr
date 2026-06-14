import unittest

from guitarrr.arranger import arrange_progression, build_markdown
from guitarrr.chords import parse_chord, recommend_capo, transpose_chord_name
from guitarrr.progression import flatten_bars, parse_progression


class ChordTests(unittest.TestCase):
    def test_parse_minor_seventh(self):
        chord = parse_chord("F#m7")
        self.assertEqual(chord.root_name, "F#")
        self.assertEqual(chord.quality, "minor7")

    def test_transpose_for_capo(self):
        self.assertEqual(transpose_chord_name("B", -4), "G")
        self.assertEqual(transpose_chord_name("G#m", -4), "Em")


class ProgressionTests(unittest.TestCase):
    def test_parse_bars(self):
        bars = parse_progression("| C | G | Am F |")
        self.assertEqual(len(bars), 3)
        self.assertEqual([chord.name() for chord in bars[2]], ["Am", "F"])

    def test_plain_progression_is_one_chord_per_bar(self):
        bars = parse_progression("C G Am F")
        self.assertEqual(len(bars), 4)
        self.assertEqual([bar[0].name() for bar in bars], ["C", "G", "Am", "F"])


class ArrangementTests(unittest.TestCase):
    def test_recommend_capo_for_barre_progression(self):
        bars = parse_progression("B F# G#m E")
        options = recommend_capo(flatten_bars(bars), max_fret=7)
        self.assertEqual(options[0].fret, 4)
        self.assertEqual(options[0].chords, ("G", "D", "Em", "C"))

    def test_markdown_contains_tab_and_rhythm(self):
        arrangement = arrange_progression("C G Am F", capo=0)
        markdown = build_markdown(arrangement)
        self.assertIn("## 扫弦节奏型", markdown)
        self.assertIn("## 简化六线谱", markdown)
        self.assertIn("e|", markdown)
        self.assertIn("C: 5-3-2-3-1-3-2-3", markdown)


if __name__ == "__main__":
    unittest.main()
