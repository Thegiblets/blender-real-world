"""Read an STL back to see the size a slicer will see. No bpy here.

STL files hold bare numbers with no unit. Slicers and CAD read them as millimetres.
"""

import struct

MM_PER_METRE = 1000.0


def mm_scale(scale_length):
    """global_scale for Blender's STL exporter so the file is in millimetres.

    One Blender unit is scale_length metres, so it's 1000 * scale_length mm.
    """
    if scale_length <= 0:
        raise ValueError("unit scale must be positive")
    return MM_PER_METRE * scale_length


def _points(data):
    if data[:5].lower() == b"solid" and b"facet" in data[:1024]:
        for line in data.decode("ascii", "replace").splitlines():
            parts = line.split()
            if parts and parts[0] == "vertex":
                yield tuple(float(v) for v in parts[1:4])
        return
    if len(data) < 84:
        raise ValueError("too short to be an STL file")
    count = struct.unpack_from("<I", data, 80)[0]
    if len(data) < 84 + count * 50:
        raise ValueError("STL file is cut short")
    for i in range(count):
        base = 84 + i * 50 + 12
        for corner in range(3):
            yield struct.unpack_from("<3f", data, base + corner * 12)


def extent(path):
    """(x, y, z) size of everything in an STL file, in the file's own numbers."""
    with open(path, "rb") as handle:
        points = list(_points(handle.read()))
    if not points:
        raise ValueError("the STL file has no triangles")
    return tuple(max(p[i] for p in points) - min(p[i] for p in points) for i in range(3))
