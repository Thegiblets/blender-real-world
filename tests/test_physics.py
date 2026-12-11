"""The conversions, checked against known real-world reference points. Runs without Blender."""

import importlib.util
import math
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "physics", Path(__file__).resolve().parent.parent / "real_world" / "physics.py")
physics = importlib.util.module_from_spec(spec)
spec.loader.exec_module(physics)


class Exposure(unittest.TestCase):
    def test_ev100_reference_points(self):
        self.assertAlmostEqual(physics.ev100(1.0, 1.0, 100), 0.0)  # EV 0 is defined as f/1, 1 s, ISO 100
        self.assertAlmostEqual(physics.ev100(16.0, 1 / 100, 100), 14.64, places=2)  # "sunny 16"
        self.assertAlmostEqual(physics.ev100(8.0, 1 / 125, 200), physics.ev100(8.0, 1 / 62.5, 100))  # double ISO, half the light

    def test_metered_grey_card_comes_out_mid_grey(self):
        # An 18% grey card in 100,000 lux sunlight: luminance L = 0.18 * E / pi.
        luminance = 0.18 * 100000 / math.pi
        ev = math.log2(luminance * 100 / physics.METER_K)  # what a meter at ISO 100 reads
        scene_linear = luminance / physics.LUMENS_PER_WATT  # what Blender holds for it
        self.assertAlmostEqual(scene_linear * 2 ** physics.exposure_stops(ev), physics.MID_GREY, places=9)

    def test_brighter_scene_needs_less_exposure(self):
        self.assertLess(physics.exposure_stops(15), physics.exposure_stops(8))
        self.assertAlmostEqual(physics.exposure_stops(10) - physics.exposure_stops(11), 1.0)

    def test_bad_camera_values(self):
        for args in ((0, 1, 100), (8, 0, 100), (8, 1, 0)):
            with self.assertRaises(ValueError):
                physics.ev100(*args)


class Lights(unittest.TestCase):
    def test_sun(self):
        self.assertAlmostEqual(physics.sun_strength(100000), 146.41, places=2)
        self.assertEqual(physics.sun_strength(0), 0)
        self.assertAlmostEqual(math.degrees(physics.SUN_ANGLE), 0.53)

    def test_point_and_area(self):
        self.assertAlmostEqual(physics.light_power(683), 1.0)
        self.assertAlmostEqual(physics.light_power(800, "AREA"), 800 / 683)

    def test_spot_puts_all_lumens_in_the_cone(self):
        # A 180-degree spot covers a hemisphere: twice the point-light power.
        self.assertAlmostEqual(physics.light_power(683, "SPOT", math.pi), 2.0)
        narrow, wide = physics.light_power(800, "SPOT", math.radians(30)), physics.light_power(800, "SPOT", math.radians(90))
        self.assertGreater(narrow, wide)

    def test_soft_spot_edge_is_made_up_for(self):
        hard = physics.light_power(800, "SPOT", math.radians(60))
        self.assertAlmostEqual(physics.light_power(800, "SPOT", math.radians(60), 0.15), hard / 0.925)
        self.assertAlmostEqual(physics.light_power(800, "SPOT", math.radians(60), 1.0), hard * 2)

    def test_bad_light_values(self):
        for call in (lambda: physics.sun_strength(-1), lambda: physics.light_power(-1),
                     lambda: physics.light_power(800, "SPOT"), lambda: physics.light_power(800, "SPOT", 4.0),
                     lambda: physics.light_power(800, "SPOT", 1.0, 1.5),
                     lambda: physics.light_power(800, "SUN")):
            with self.assertRaises(ValueError):
                call()


class Presets(unittest.TestCase):
    def test_presets_are_sensible(self):
        for name, (label, unit, (sensor, mm, f, shutter, iso, focus), sun) in physics.PRESETS.items():
            with self.subTest(preset=name):
                self.assertIn(unit, physics.CLIP)
                self.assertIn(sensor, physics.SENSORS)
                ev = physics.ev100(f, 1 / shutter, iso)
                self.assertTrue(4 <= ev <= 17, ev)  # between a dim room and bright snow
                self.assertGreater(focus, 0)
                if sun:
                    self.assertGreaterEqual(ev, 14)  # sunny scenes need sunny exposure

    def test_clip_ranges_keep_depth_precision(self):
        for unit, (start, end) in physics.CLIP.items():
            self.assertLessEqual(end / start, 100000, unit)


if __name__ == "__main__":
    unittest.main()
