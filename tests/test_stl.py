"""Reading STL files back, and the millimetre scale. Runs without Blender."""

import importlib.util
import struct
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("stl", Path(__file__).resolve().parent.parent / "real_world" / "stl.py")
stl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stl)

TRIANGLE = [(0.0, 0.0, 0.0), (10.0, 0.0, 0.0), (0.0, 20.0, 5.0)]


class Stl(unittest.TestCase):
    def write(self, data):
        path = Path(tempfile.mkdtemp()) / "t.stl"
        path.write_bytes(data)
        return path

    def test_mm_scale(self):
        self.assertEqual(stl.mm_scale(1.0), 1000.0)  # 1 Blender unit = 1 m = 1000 mm
        self.assertEqual(stl.mm_scale(0.01), 10.0)
        with self.assertRaises(ValueError):
            stl.mm_scale(0)

    def test_binary(self):
        data = b"\0" * 80 + struct.pack("<I", 1) + struct.pack("<3f", 0, 0, 1)
        data += b"".join(struct.pack("<3f", *p) for p in TRIANGLE) + b"\0\0"
        self.assertEqual(stl.extent(self.write(data)), (10.0, 20.0, 5.0))

    def test_ascii(self):
        text = "solid t\nfacet normal 0 0 1\nouter loop\n" + "".join(
            f"vertex {x} {y} {z}\n" for x, y, z in TRIANGLE) + "endloop\nendfacet\nendsolid t\n"
        self.assertEqual(stl.extent(self.write(text.encode())), (10.0, 20.0, 5.0))

    def test_broken_files(self):
        for data in (b"short", b"\0" * 80 + struct.pack("<I", 5), b"\0" * 80 + struct.pack("<I", 0)):
            with self.assertRaises(ValueError):
                stl.extent(self.write(data))


if __name__ == "__main__":
    unittest.main()
