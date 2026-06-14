import unittest

from guitarrr.evaluation import equivalent_chords, reduce_lab_chord_label


class EvaluationHelperTests(unittest.TestCase):
    def test_reduce_lab_chord_label(self):
        self.assertEqual(reduce_lab_chord_label("E:maj"), "E")
        self.assertEqual(reduce_lab_chord_label("F#:min"), "F#m")
        self.assertEqual(reduce_lab_chord_label("C:maj7"), "C")
        self.assertEqual(reduce_lab_chord_label("A:min7"), "Am")
        self.assertIsNone(reduce_lab_chord_label("B:hdim7"))

    def test_equivalent_chords_enharmonic(self):
        self.assertTrue(equivalent_chords("Bb", "A#"))
        self.assertTrue(equivalent_chords("Ebm", "D#m"))
        self.assertFalse(equivalent_chords("C", "Cm"))


if __name__ == "__main__":
    unittest.main()
