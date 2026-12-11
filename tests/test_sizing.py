"""Target sizes. Runs without Blender."""

import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("sizing", Path(__file__).resolve().parent.parent / "real_world" / "sizing.py")
sizing = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sizing)


class Sizing(unittest.TestCase):
    def test_measured(self):
        size = (30.0, 20.0, 50.0)
        self.assertEqual(sizing.measured(size, "HEIGHT"), 50.0)
        self.assertEqual(sizing.measured(size, "WIDTH"), 30.0)
        self.assertEqual(sizing.measured(size, "DEPTH"), 20.0)
        self.assertEqual(sizing.measured(size, "LONGEST"), 50.0)

    def test_ratio(self):
        self.assertAlmostEqual(sizing.from_ratio(1.8, 12), 150.0)  # a person at 1:12
        self.assertAlmostEqual(sizing.from_ratio(4.5, 43), 104.65, places=2)  # a car at 1:43

    def test_miniatures(self):
        self.assertAlmostEqual(sizing.figure_height(28), 30.11, places=2)
        self.assertGreater(sizing.figure_height(32), sizing.figure_height(28))

    def test_factor(self):
        self.assertAlmostEqual(sizing.factor(40, 120), 3.0)
        self.assertAlmostEqual(sizing.factor(200, 50), 0.25)

    def test_bad_values(self):
        for call in (lambda: sizing.factor(0, 10), lambda: sizing.factor(10, 0), lambda: sizing.from_ratio(0, 12),
                     lambda: sizing.from_ratio(1, 0), lambda: sizing.figure_height(0)):
            with self.assertRaises(ValueError):
                call()


if __name__ == "__main__":
    unittest.main()
