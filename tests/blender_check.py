"""Run inside Blender, headless, against the real API:

    blender --background --factory-startup --python tests/blender_check.py

Registers the add-on, runs every operator, and checks what Blender ends up holding.
Exits 1 if anything is wrong.
"""

import math
import sys
import traceback
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import real_world  # noqa: E402
from real_world import physics  # noqa: E402

failures = []


def check(label, got, want, tol=1e-4):
    ok = abs(got - want) <= tol if isinstance(want, float) else got == want
    print(("ok   " if ok else "FAIL ") + f"{label}: {got!r}" + ("" if ok else f" (wanted {want!r})"))
    if not ok:
        failures.append(label)


def run():
    real_world.register()
    scene = bpy.context.scene
    s = scene.real_world
    print("Blender", bpy.app.version_string)

    for name, (label, unit, (sensor, mm, f, shutter, iso, focus), sun) in physics.PRESETS.items():
        print(f"-- preset {name}")
        s.preset = name
        check("operator", bpy.ops.real_world.apply_preset(), {"FINISHED"})
        u = scene.unit_settings
        check("system", u.system, "METRIC")
        check("scale stays 1.0", u.scale_length, 1.0)
        check("length unit", u.length_unit, unit)
        check("mass unit", u.mass_unit, "KILOGRAMS")
        cam = scene.camera.data
        check("sensor width", cam.sensor_width, physics.SENSORS[sensor][0])
        check("focal length", cam.lens, mm)
        check("f-stop", cam.dof.aperture_fstop, f)
        check("depth of field on", cam.dof.use_dof, True)
        check("focus distance", cam.dof.focus_distance, focus)
        check("camera clip start", cam.clip_start, physics.CLIP[unit][0])
        check("view transform", scene.view_settings.view_transform, "AgX")
        check("exposure", scene.view_settings.exposure, physics.exposure_stops(physics.ev100(f, 1 / shutter, iso)))
        if sun:
            light = next(o for o in scene.objects if o.type == "LIGHT" and o.data.type == "SUN").data
            check("sun strength", light.energy, physics.sun_strength(sun[0]), tol=1e-3)
            check("sun colour", light.temperature, sun[1])
            check("sun size", light.angle, physics.SUN_ANGLE)

    print("-- only one sun after applying twice")
    bpy.ops.real_world.apply_sun()
    check("suns", sum(o.type == "LIGHT" and o.data.type == "SUN" for o in scene.objects), 1)

    print("-- lamps from lumens")
    bpy.ops.object.select_all(action="DESELECT")
    check("no lamp selected is refused", bpy.ops.real_world.apply_lamps(), {"CANCELLED"})
    lamps = {}
    for kind in ("POINT", "SPOT", "AREA"):
        data = bpy.data.lights.new(kind.title(), kind)
        obj = bpy.data.objects.new(kind.title(), data)
        scene.collection.objects.link(obj)
        obj.select_set(True)
        lamps[kind] = data
    lamps["SPOT"].spot_size = math.radians(60)
    lamps["SPOT"].spot_blend = 0.15
    s.lamp_lumens, s.lamp_kelvin = 1600.0, 3000.0
    check("operator", bpy.ops.real_world.apply_lamps(), {"FINISHED"})
    check("point power", lamps["POINT"].energy, physics.light_power(1600), tol=1e-3)
    check("area power", lamps["AREA"].energy, physics.light_power(1600, "AREA"), tol=1e-3)
    check("spot power", lamps["SPOT"].energy, physics.light_power(1600, "SPOT", math.radians(60), 0.15), tol=1e-3)
    check("lamp colour", lamps["POINT"].temperature, 3000.0)
    check("area normalised", lamps["AREA"].normalize, True)

    print("-- units on their own, in centimetres")
    s.length_unit = "CENTIMETERS"
    bpy.ops.real_world.apply_units()
    check("length unit", scene.unit_settings.length_unit, "CENTIMETERS")
    check("scale stays 1.0", scene.unit_settings.scale_length, 1.0)

    print("-- a scene camera that isn't a camera is refused")
    empty = bpy.data.objects.new("Rig", None)
    scene.collection.objects.link(empty)
    real_camera, scene.camera = scene.camera, empty
    try:
        bpy.ops.real_world.apply_camera()
        refused = False
    except RuntimeError as exc:  # Blender raises when an operator reports an error
        refused = "not a camera" in str(exc)
    check("refused with a clear message", refused, True)
    scene.camera = real_camera

    print("-- camera made when the scene has none")
    bpy.data.objects.remove(scene.camera)
    check("no camera", scene.camera, None)
    bpy.ops.real_world.apply_camera()
    check("camera made", scene.camera is not None, True)

    real_world.unregister()
    check("unregistered", hasattr(bpy.types.Scene, "real_world"), False)


try:
    run()
except Exception:
    traceback.print_exc()
    failures.append("exception")

print(f"\n{'FAILED: ' + ', '.join(failures) if failures else 'ALL OK'}")
sys.exit(1 if failures else 0)
