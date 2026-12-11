"""FDM printer build volumes, and whether a model fits. No bpy here.

Sizes are the makers' published build volumes in mm (x, y, z). Check yours
against your printer's spec sheet, or use Custom.
"""

PRINTERS = {
    "BAMBU_A1": ("Bambu Lab A1", (256.0, 256.0, 256.0)),
    "BAMBU_A1_MINI": ("Bambu Lab A1 mini", (180.0, 180.0, 180.0)),
    "BAMBU_P1S": ("Bambu Lab P1S / X1C", (256.0, 256.0, 256.0)),
    "PRUSA_MK4": ("Prusa MK4 / MK4S", (250.0, 210.0, 220.0)),
    "PRUSA_MINI": ("Prusa MINI+", (180.0, 180.0, 180.0)),
    "PRUSA_CORE_ONE": ("Prusa CORE One", (250.0, 220.0, 270.0)),
    "ENDER_3": ("Creality Ender-3 / V3 SE", (220.0, 220.0, 250.0)),
    "CREALITY_K1": ("Creality K1", (220.0, 220.0, 250.0)),
    "CREALITY_K1_MAX": ("Creality K1 Max", (300.0, 300.0, 300.0)),
    "CUSTOM": ("Custom", None),
}


def fit(size_mm, bed_mm, margin_mm=0.0):
    """Does a model of size (x, y, z) fit a bed (x, y, z), leaving margin on each side?

    Tries the model as it is, then turned 90 degrees on the bed. Returns
    {"fits": bool, "turned": bool, "over": (x, y, z) mm too big, or zeros,
     "spare": (x, y, z) mm left over when it fits}.
    """
    if any(v < 0 for v in size_mm) or any(v <= 0 for v in bed_mm) or margin_mm < 0:
        raise ValueError("sizes must be positive and the margin can't be negative")
    room = (bed_mm[0] - 2 * margin_mm, bed_mm[1] - 2 * margin_mm, bed_mm[2])
    best = None
    for turned, (x, y) in ((False, size_mm[:2]), (True, size_mm[1::-1])):
        over = (max(0.0, x - room[0]), max(0.0, y - room[1]), max(0.0, size_mm[2] - room[2]))
        result = {"fits": not any(over), "turned": turned, "over": over,
                  "spare": (room[0] - x, room[1] - y, room[2] - size_mm[2])}
        if result["fits"]:
            return result
        if best is None or sum(over) < sum(best["over"]):
            best = result
    return best


def describe(size_mm, bed_mm, margin_mm=0.0):
    """One line for the user: the size, and whether and how it fits."""
    r = fit(size_mm, bed_mm, margin_mm)
    size = " x ".join(f"{v:.1f}" for v in size_mm)
    if r["fits"]:
        how = " if turned 90 degrees on the bed" if r["turned"] else ""
        return True, f"{size} mm fits{how}. Spare height {r['spare'][2]:.1f} mm"
    too = [f"{name} by {v:.1f} mm" for name, v in zip(("too wide", "too deep", "too tall"), r["over"]) if v > 0]
    return False, f"{size} mm doesn't fit: " + ", ".join(too)
