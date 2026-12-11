"""Real-world numbers to Blender numbers. No bpy here, so it can be tested anywhere.

Assumptions (stated in the README):
- Blender's light units are radiometric (W, W/m2). Real lights are sold in
  lumens and measured in lux. The conversion used is 683 lm/W. Blender's own
  physical sky is calibrated close to this: measured in Blender 5.3.1, its
  clear sky with the sun 60 degrees up puts about 135 W/m2 on the ground,
  against about 100,000 lux in reality, which is about 740 lm/W
  (tests/light_check.py).
- Exposure follows a reflected-light meter (calibration K = 12.5): a
  surface the meter reads comes out as 18% grey in scene-linear.
"""

import math

LUMENS_PER_WATT = 683.0
METER_K = 12.5
MID_GREY = 0.18

# Offset so that exposure_stops(ev) = EXPOSURE_OFFSET - ev.
# A meter at ISO 100 maps luminance L (cd/m2) with EV100 = log2(L * 100 / K)
# to mid grey. Blender's scene-linear radiance is L / 683, so the multiplier is
# 683 * 0.18 * 100 / (K * 2**EV100), which is 2**(log2(983.52) - EV100).
EXPOSURE_OFFSET = math.log2(LUMENS_PER_WATT * MID_GREY * 100.0 / METER_K)

SENSORS = {  # name: (width mm, height mm)
    "FULL_FRAME": (36.0, 24.0),
    "APS_C": (23.5, 15.6),
    "MICRO_FOUR_THIRDS": (17.3, 13.0),
    "ONE_INCH": (13.2, 8.8),
    "SUPER_35": (24.89, 18.66),
}

# Clip range per display unit, in metres. Kept to a 1:100,000 range for depth precision.
CLIP = {
    "MILLIMETERS": (0.001, 100.0),
    "CENTIMETERS": (0.01, 1000.0),
    "METERS": (0.01, 1000.0),
}


def ev100(f_number, shutter_seconds, iso):
    """Exposure value at ISO 100 for a camera setting. Higher means a brighter scene."""
    if f_number <= 0 or shutter_seconds <= 0 or iso <= 0:
        raise ValueError("f-number, shutter and ISO must all be positive")
    return math.log2(f_number ** 2 / shutter_seconds) - math.log2(iso / 100.0)


def exposure_stops(ev):
    """Blender's Color Management exposure (stops) for a scene metered at this EV100."""
    return EXPOSURE_OFFSET - ev


def sun_strength(lux):
    """Sun light strength (W/m2) for an illuminance in lux, measured facing the sun."""
    if lux < 0:
        raise ValueError("lux can't be negative")
    return lux / LUMENS_PER_WATT


def light_power(lumens, kind="POINT", spot_size=None, spot_blend=0.0):
    """Blender light power (W) for a lamp's rated lumens.

    Point and area lights: lumens / 683.
    Spot lights: Blender treats a spot as a point light with a mask, so its
    power is what it would emit in every direction. A real spot puts all its
    lumens into the cone, so the power is scaled up by sphere / cone.
    spot_size is the full cone angle in radians. spot_blend (0 to 1) softens
    the edge with a smoothstep over that share of the cone, which keeps
    1 - blend / 2 of the light, so the power is raised to make up for it.
    """
    if lumens < 0:
        raise ValueError("lumens can't be negative")
    watts = lumens / LUMENS_PER_WATT
    if kind == "SPOT":
        if spot_size is None or not 0 < spot_size <= math.pi:
            raise ValueError("spot_size must be the cone angle in radians, up to pi")
        if not 0.0 <= spot_blend <= 1.0:
            raise ValueError("spot_blend must be between 0 and 1")
        watts *= 2.0 / (1.0 - math.cos(spot_size / 2.0)) / (1.0 - spot_blend / 2.0)
    elif kind not in ("POINT", "AREA"):
        raise ValueError("kind must be POINT, SPOT or AREA; use sun_strength for a sun")
    return watts


SUN_ANGLE = math.radians(0.53)  # the real sun's angular diameter, seen from Earth

PRESETS = {
    # name: label, units, camera (sensor, mm, f, 1/shutter, ISO, focus m), sun (lux, K) or None
    "PRODUCT": ("Product (mm)", "MILLIMETERS", ("FULL_FRAME", 100.0, 11.0, 125.0, 100.0, 0.6), None),
    "INTERIOR": ("Interior (m)", "METERS", ("FULL_FRAME", 24.0, 5.6, 60.0, 800.0, 3.0), None),
    "EXTERIOR_SUN": ("Exterior, sunny (m)", "METERS", ("FULL_FRAME", 35.0, 11.0, 250.0, 100.0, 20.0),
                     (100000.0, 5500.0)),
}
