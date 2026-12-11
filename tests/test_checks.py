"""Print checks on hand-made meshes. Needs numpy (bundled with Blender); skipped without it."""

import importlib.util
import unittest
from pathlib import Path

try:
    import numpy as np
except ImportError:  # pragma: no cover
    np = None

if np is not None:
    spec = importlib.util.spec_from_file_location(
        "checks", Path(__file__).resolve().parent.parent / "real_world" / "checks.py")
    checks = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checks)


def cube(offset=0.0, flip=False):
    """A 1-unit cube as triangles: (verts, tris)."""
    v = np.array([(x, y, z) for z in (0, 1) for y in (0, 1) for x in (0, 1)], dtype=float) + offset
    quads = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    tris = []
    for a, b, c, d in quads:
        tris += [(a, b, c), (a, c, d)]
    tris = np.array(tris)
    return v, (tris[:, ::-1] if flip else tris)


def arrays(verts, tris):
    """Edges and face-corner edges from triangles, as Blender would give them."""
    index, edges, loop_edges = {}, [], []
    for tri in tris:
        for i in range(3):
            key = tuple(sorted((int(tri[i]), int(tri[(i + 1) % 3]))))
            if key not in index:
                index[key] = len(edges)
                edges.append(key)
            loop_edges.append(index[key])
    v0, v1, v2 = (verts[tris[:, i]] for i in range(3))
    areas = np.linalg.norm(np.cross(v1 - v0, v2 - v0), axis=1) / 2
    return verts, np.array(edges), np.array(loop_edges), tris, areas


@unittest.skipIf(np is None, "numpy isn't installed")
class Checks(unittest.TestCase):
    def test_closed_cube(self):
        r = checks.analyse(*arrays(*cube()), mm_per_unit=10.0)  # a 10 mm cube
        self.assertEqual((r["triangles"], r["holes"], r["non_manifold"], r["parts"], r["degenerate"]), (12, 0, 0, 1, 0))
        self.assertTrue(r["closed"])
        self.assertFalse(r["inside_out"])
        self.assertAlmostEqual(r["volume_mm3"], 1000.0)
        self.assertEqual(checks.problems(r), [])

    def test_hole(self):
        v, t = cube()
        r = checks.analyse(*arrays(v, t[2:]), mm_per_unit=1.0)  # one side removed
        self.assertEqual(r["holes"], 4)
        self.assertFalse(r["closed"])
        self.assertIn("hole", checks.problems(r)[0])

    def test_inside_out(self):
        r = checks.analyse(*arrays(*cube(flip=True)), mm_per_unit=1.0)
        self.assertTrue(r["inside_out"])
        self.assertIn("inside out", " ".join(checks.problems(r)))

    def test_two_parts(self):
        v1, t1 = cube()
        v2, t2 = cube(offset=3.0)
        r = checks.analyse(*arrays(np.vstack([v1, v2]), np.vstack([t1, t2 + 8])), mm_per_unit=1.0)
        self.assertEqual(r["parts"], 2)
        self.assertAlmostEqual(r["volume_mm3"], 2.0)

    def test_non_manifold_and_degenerate(self):
        v, t = cube()
        v = np.vstack([v, [(0.5, -1.0, 0.0), (0.5, 0.0, 0.0)]])  # a fin on the bottom edge 0-1, and a flat triangle
        t = np.vstack([t, [(0, 1, 8)], [(0, 9, 1)]])
        r = checks.analyse(*arrays(v, t), mm_per_unit=1.0)
        self.assertGreaterEqual(r["non_manifold"], 1)
        self.assertEqual(r["degenerate"], 1)

    def test_stl_size(self):
        self.assertEqual(checks.stl_bytes(12), 684)
        self.assertEqual(checks.stl_bytes(1_000_000), 50_000_084)


if __name__ == "__main__":
    unittest.main()
