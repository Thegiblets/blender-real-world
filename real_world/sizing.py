"""Target sizes for prints: an exact size, a scale ratio, or a miniature scale. No bpy here."""

AXES = {"HEIGHT": 2, "WIDTH": 0, "DEPTH": 1}

# Gaming miniature scales are measured from the feet to the eyes. Eye level is
# about 93% of standing height for an adult, so the figure's full height is eye / 0.93.
EYE_FRACTION = 0.93
MINI_SCALES = {"MINI_28": ("28 mm (heroic)", 28.0), "MINI_32": ("32 mm", 32.0)}

RATIOS = {"R6": 6, "R12": 12, "R24": 24, "R35": 35, "R43": 43, "R72": 72}


def measured(size_mm, axis):
    """The size along an axis (HEIGHT, WIDTH, DEPTH) or the LONGEST side."""
    if axis == "LONGEST":
        return max(size_mm)
    return size_mm[AXES[axis]]


def from_ratio(real_size_m, ratio):
    """Model size in mm for a subject real_size_m long, at 1:ratio."""
    if real_size_m <= 0 or ratio <= 0:
        raise ValueError("the real size and the ratio must be positive")
    return real_size_m * 1000.0 / ratio


def figure_height(eye_mm):
    """Full standing height in mm of a figure whose eyes are at eye_mm."""
    if eye_mm <= 0:
        raise ValueError("the scale must be positive")
    return eye_mm / EYE_FRACTION


def factor(current_mm, target_mm):
    """How much to scale by, uniformly, to turn current_mm into target_mm."""
    if current_mm <= 0:
        raise ValueError("the model has no size along that axis")
    if target_mm <= 0:
        raise ValueError("the target size must be positive")
    return target_mm / current_mm
