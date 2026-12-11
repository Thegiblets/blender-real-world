"""Printer build volumes and the fit check. Runs without Blender."""

import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "printers", Path(__file__).resolve().parent.parent / "real_world" / "printers.py")
printers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(printers)

A1 = printers.PRINTERS["BAMBU_A1"][1]
MK4 = printers.PRINTERS["PRUSA_MK4"][1]


class Fit(unittest.TestCase):
    def test_fits_with_room_to_spare(self):
        r = printers.fit((100, 50, 80), A1)
        self.assertTrue(r["fits"])
        self.assertFalse(r["turned"])
        self.assertEqual(r["spare"], (156, 206, 176))

    def test_turning_90_degrees(self):
        r = printers.fit((240, 200, 100), MK4)  # 240 wide won't go in 210 deep, but turned it's 200 x 240
        self.assertTrue(r["fits"])
        r = printers.fit((200, 240, 100), MK4)
        self.assertTrue(r["fits"])
        self.assertTrue(r["turned"])

    def test_margin_counts_on_both_sides(self):
        self.assertTrue(printers.fit((250, 100, 10), A1, 3)["fits"])
        self.assertFalse(printers.fit((251, 251, 10), A1, 3)["fits"])  # 256 - 2 x 3 = 250

    def test_too_tall_reports_by_how_much(self):
        fits, message = printers.describe((100, 100, 300), A1)
        self.assertFalse(fits)
        self.assertIn("too tall by 44.0 mm", message)

    def test_reports_the_closer_orientation(self):
        r = printers.fit((260, 200, 10), MK4)  # neither way fits: 10 mm over as it is, 50 mm over turned
        self.assertFalse(r["fits"])
        self.assertFalse(r["turned"])
        self.assertEqual(r["over"], (10.0, 0.0, 0.0))

    def test_bad_values(self):
        for args in (((-1, 1, 1), A1), ((1, 1, 1), (0, 1, 1)), ((1, 1, 1), A1, -1)):
            with self.assertRaises(ValueError):
                printers.fit(*args)

    def test_every_printer_has_a_sensible_size(self):
        for key, (label, size) in printers.PRINTERS.items():
            if size is not None:
                with self.subTest(printer=label):
                    self.assertTrue(all(100 <= v <= 500 for v in size))


if __name__ == "__main__":
    unittest.main()
