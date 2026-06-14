import unittest

from guitarrr.audio import AudioBar, bars_to_progression, estimate_chord_from_chroma, is_audio_path


class AudioHelperTests(unittest.TestCase):
    def test_is_audio_path(self):
        self.assertTrue(is_audio_path("demo.mp3"))
        self.assertTrue(is_audio_path("demo.MP4"))
        self.assertFalse(is_audio_path("demo.txt"))

    def test_estimate_major_chord_from_chroma(self):
        chroma = [0.0] * 12
        for index in (0, 4, 7):
            chroma[index] = 1.0
        chord, confidence = estimate_chord_from_chroma(chroma)
        self.assertEqual(chord, "C")
        self.assertGreater(confidence, 0.9)

    def test_estimate_minor_chord_from_chroma(self):
        chroma = [0.0] * 12
        # A minor: A C E -> pitch classes 9, 0, 4.
        for index in (9, 0, 4):
            chroma[index] = 1.0
        chord, confidence = estimate_chord_from_chroma(chroma)
        self.assertEqual(chord, "Am")
        self.assertGreater(confidence, 0.9)

    def test_bars_to_progression(self):
        progression = bars_to_progression(
            [
                AudioBar(0.0, 2.0, "C", 0.8),
                AudioBar(2.0, 4.0, "G", 0.8),
                AudioBar(4.0, 6.0, "Am", 0.8),
            ]
        )
        self.assertEqual(progression, "| C | G | Am |")


if __name__ == "__main__":
    unittest.main()
