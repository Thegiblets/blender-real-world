"""Print checks on mesh arrays. Uses numpy (bundled with Blender), no bpy.

Everything works on whole arrays, so a sculpt with millions of faces is checked
in seconds, not minutes.
"""

import numpy as np

STL_HEADER = 84
STL_PER_TRIANGLE = 50


def stl_bytes(triangles):
    """Exact size of a binary STL with this many triangles."""
    return STL_HEADER + STL_PER_TRIANGLE * int(triangles)


def parts(edges, used):
    """How many separate pieces: vertices joined by edges, counting only vertices in faces."""
    count = len(used)
    labels = np.arange(count)
    if len(edges):
        a, b = edges[:, 0], edges[:, 1]
        while True:
            before = labels.copy()
            low = np.minimum(labels[a], labels[b])
            np.minimum.at(labels, a, low)
            np.minimum.at(labels, b, low)
            while True:  # pointer jumping: follow labels to their root
                jumped = labels[labels]
                if np.array_equal(jumped, labels):
                    break
                labels = jumped
            if np.array_equal(labels, before):
                break
    return int(len(np.unique(labels[used]))) if used.any() else 0


def analyse(verts, edges, loop_edges, tris, areas, mm_per_unit):
    """Checks for one mesh, in world space.

    verts: (V, 3) world positions; edges: (E, 2) vertex pairs; loop_edges: the
    edge of each face corner; tris: (T, 3) triangulated faces; areas: face
    areas; mm_per_unit converts Blender units to mm.
    """
    faces_per_edge = np.bincount(loop_edges, minlength=len(edges)) if len(edges) else np.zeros(0, int)
    used = np.zeros(len(verts), dtype=bool)
    used[tris.ravel()] = True
    result = {
        "triangles": int(len(tris)),
        "holes": int(np.count_nonzero(faces_per_edge == 1)),  # open edges: a gap in the surface
        "non_manifold": int(np.count_nonzero(faces_per_edge > 2)),  # three or more faces on one edge
        "parts": parts(edges, used),
        # Effectively zero area (below 1e-8 mm2, allowing for float rounding). Tiny but real
        # slivers, like the pole triangles of a dense UV sphere, are harmless and aren't counted.
        "degenerate": int(np.count_nonzero(areas * mm_per_unit ** 2 < 1e-8)),
    }
    result["closed"] = result["holes"] == 0 and result["non_manifold"] == 0 and len(tris) > 0
    if len(tris):
        v0, v1, v2 = (verts[tris[:, i]] for i in range(3))
        volume = float(np.einsum("ij,ij->i", v0, np.cross(v1, v2)).sum() / 6.0) * mm_per_unit ** 3
    else:
        volume = 0.0
    result["volume_mm3"] = volume
    result["inside_out"] = result["closed"] and volume < 0
    return result


def problems(result):
    """Plain-language problems for one mesh's results; empty if it's ready to print."""
    out = []
    if result["triangles"] == 0:
        return ["has no faces to print"]
    if result["holes"]:
        out.append(f"{result['holes']} open edges: there's a hole, so it isn't watertight")
    if result["non_manifold"]:
        out.append(f"{result['non_manifold']} edges shared by 3 or more faces")
    if result["inside_out"]:
        out.append("inside out: the normals face inwards (Recalculate Outside fixes it)")
    if result["degenerate"]:
        out.append(f"{result['degenerate']} faces with no area")
    if result["parts"] > 1:
        out.append(f"{result['parts']} separate parts (fine if intended, e.g. a base and a figure)")
    return out
