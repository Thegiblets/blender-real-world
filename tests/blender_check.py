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

    print("-- STL export: 1 cm arrives as 10 mm")
    import tempfile
    from real_world import stl
    folder = Path(tempfile.mkdtemp())
    for obj in list(scene.objects):
        bpy.data.objects.remove(obj)
    bpy.ops.mesh.primitive_cube_add(size=0.01)  # 1 cm at scale 1.0
    cube = bpy.context.object
    bpy.ops.mesh.primitive_cube_add(size=0.02, location=(1.0, 0.0, 0.0))  # a 2 cm cube, 1 m away
    bpy.ops.object.select_all(action="DESELECT")
    cube.select_set(True)
    for ascii_format in (False, True):
        path = str(folder / f"cube_{ascii_format}.stl")
        check("export", bpy.ops.real_world.export_stl(filepath=path, export_selected_objects=True,
                                                      ascii_format=ascii_format), {"FINISHED"})
        check(f"1 cm cube, ascii={ascii_format}, x in mm", stl.extent(path)[0], 10.0)
    path = str(folder / "both.stl")
    bpy.ops.real_world.export_stl(filepath=path)
    check("both cubes: 1 m + 1.5 cm across, in mm", stl.extent(path)[0], 1015.0, tol=1e-2)
    scene.unit_settings.scale_length = 0.01  # someone else's file: 1 Blender unit is 1 cm
    for obj in list(scene.objects):
        bpy.data.objects.remove(obj)
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    path = str(folder / "cm_scene.stl")
    bpy.ops.real_world.export_stl(filepath=path)
    check("1 cm cube in a scale-0.01 file, in mm", stl.extent(path)[0], 10.0)
    scene.unit_settings.scale_length = 1.0
    check("File > Export menu entry", any(getattr(f, "__name__", "") == "export_menu"
                                          for f in bpy.types.TOPBAR_MT_file_export._dyn_ui_initialize()), True)

    print("-- printer bed and fit (FDM)")
    s.printer = "BAMBU_A1"
    for obj in list(scene.objects):
        bpy.data.objects.remove(obj)
    check("show bed", bpy.ops.real_world.show_bed(), {"FINISHED"})
    bpy.ops.real_world.show_bed()
    volumes = [o for o in scene.objects if o.name.startswith(real_world.VOLUME_NAME)]
    check("one build volume after showing twice", len(volumes), 1)
    check("volume width, m", volumes[0].dimensions.x, 0.256)
    check("volume height, m", volumes[0].dimensions.z, 0.256)
    check("volume isn't rendered", volumes[0].hide_render, True)
    s.printer = "PRUSA_MK4"
    bpy.ops.real_world.show_bed()
    check("resized for MK4: depth, m", volumes[0].dimensions.y, 0.210)
    s.printer = "BAMBU_A1"

    bpy.ops.mesh.primitive_cube_add(size=0.05, location=(0.3, -0.2, 0.4), rotation=(0.0, 0.0, 0.5))
    bpy.ops.mesh.primitive_cube_add(size=0.02, location=(0.36, -0.2, 0.37))
    pair = [o for o in scene.objects if o.type == "MESH" and o.name != real_world.VOLUME_NAME]
    bpy.ops.object.select_all(action="DESELECT")
    for o in pair:
        o.select_set(True)
    gap = pair[1].location - pair[0].location
    check("drop to bed", bpy.ops.real_world.drop_to_bed(), {"FINISHED"})
    low, high = real_world.extent_mm(bpy.context, pair)
    check("lowest point on the bed, mm", float(low[2]), 0.0, tol=1e-3)
    check("centred on x, mm", float(low[0] + high[0]), 0.0, tol=1e-3)
    check("centred on y, mm", float(low[1] + high[1]), 0.0, tol=1e-3)
    check("objects kept their spacing", (pair[1].location - pair[0].location - gap).length, 0.0, tol=1e-6)

    fits, message = real_world.fit_report(bpy.context, s, pair)
    check("small parts fit the A1", fits, True)
    bpy.ops.mesh.primitive_cube_add(size=0.3, location=(0.0, 0.0, 0.15))
    big = bpy.context.object
    fits, message = real_world.fit_report(bpy.context, s, [big])
    check("a 300 mm cube doesn't fit", fits, False)
    check("and says by how much", "too tall by 44.0 mm" in message, True)
    bpy.ops.mesh.primitive_cube_add(size=0.1)
    with_mod = bpy.context.object
    with_mod.modifiers.new("Wider", "SOLIDIFY")  # modifiers count in the size
    mod_box = real_world.extent_mm(bpy.context, [with_mod])
    check("modifiers count in the size", float((mod_box[1] - mod_box[0])[0]) > 100.0, True)

    path = str(folder / "big.stl")
    bpy.ops.object.select_all(action="DESELECT")
    big.select_set(True)
    check("export still works when too big", bpy.ops.real_world.export_stl(filepath=path, export_selected_objects=True),
          {"FINISHED"})

    print("-- scale to target size")
    for obj in list(scene.objects):
        bpy.data.objects.remove(obj)
    bpy.ops.mesh.primitive_cube_add(size=0.04, location=(0.2, 0.1, 0.5))  # 40 mm cube
    a = bpy.context.object
    bpy.ops.mesh.primitive_cube_add(size=0.02, location=(0.25, 0.1, 0.49))  # 20 mm cube beside it
    b = bpy.context.object
    bpy.ops.object.select_all(action="DESELECT")
    a.select_set(True)
    b.select_set(True)
    before = real_world.extent_mm(bpy.context, [a, b])
    s.size_mode, s.size_axis, s.target_mm, s.apply_scale = "SIZE", "HEIGHT", 120.0, False
    check("scale to 120 mm tall", bpy.ops.real_world.scale_to_target(), {"FINISHED"})
    low, high = real_world.extent_mm(bpy.context, [a, b])
    check("height, mm", float(high[2] - low[2]), 120.0, tol=1e-3)
    check("stays at the same base height, mm", float(low[2]), float(before[0][2]), tol=1e-3)
    check("only object scale changed", a.scale.x, 3.0, tol=1e-6)
    s.size_axis, s.target_mm = "LONGEST", 50.0
    bpy.ops.real_world.scale_to_target()
    low, high = real_world.extent_mm(bpy.context, [a, b])
    check("longest side, mm", float(max(high - low)), 50.0, tol=1e-3)

    s.size_mode, s.ratio, s.size_axis, s.real_size_m, s.apply_scale = "RATIO", "R12", "HEIGHT", 1.8, True
    bpy.ops.real_world.scale_to_target()
    low, high = real_world.extent_mm(bpy.context, [a, b])
    check("1.8 m at 1:12 is 150 mm tall", float(high[2] - low[2]), 150.0, tol=1e-3)
    check("applied: object scale back to 1", a.scale.x, 1.0, tol=1e-6)

    s.size_mode, s.mini_scale, s.apply_scale = "MINI", "MINI_28", False
    bpy.ops.real_world.scale_to_target()
    low, high = real_world.extent_mm(bpy.context, [a, b])
    check("28 mm miniature: eyes at 28 mm, so 30.1 mm tall", float(high[2] - low[2]), 28.0 / 0.93, tol=1e-3)

    bpy.ops.object.select_all(action="DESELECT")
    check("nothing selected is refused", bpy.ops.real_world.scale_to_target(), {"CANCELLED"})

    print("-- checks before export")
    import bmesh
    for obj in list(scene.objects):
        bpy.data.objects.remove(obj)

    def make(name, edit=None, size=0.01):
        mesh = bpy.data.meshes.new(name)
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=size)
        if edit:
            edit(bm)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(obj)
        return obj

    good = make("Good")
    holed = make("Holed", lambda bm: bmesh.ops.delete(bm, geom=list(bm.faces)[:1], context="FACES_ONLY"))
    flipped = make("Flipped", lambda bm: bmesh.ops.reverse_faces(bm, faces=bm.faces[:]))

    def two(bm):
        bmesh.ops.create_cube(bm, size=0.01, matrix=__import__("mathutils").Matrix.Translation((0.05, 0, 0)))
    pair = make("Pair", two)
    found = {name: (r, p) for name, r, p in real_world.run_checks(bpy.context, [good, holed, flipped, pair])}
    check("good cube: no problems", found["Good"][1], [])
    check("good cube: 1 cm3", found["Good"][0]["volume_mm3"], 1000.0, tol=1e-2)
    check("holed: 4 open edges", found["Holed"][0]["holes"], 4)
    check("flipped: inside out", found["Flipped"][0]["inside_out"], True)
    check("pair: 2 parts", found["Pair"][0]["parts"], 2)
    bpy.ops.object.select_all(action="DESELECT")
    for o in (good, holed):
        o.select_set(True)
    check("check operator", bpy.ops.real_world.check_print(), {"FINISHED"})
    lines = __import__("json").loads(bpy.context.window_manager.real_world_checks)
    check("panel shows the hole", any("Holed" in t and not ok for ok, t in lines), True)
    check("panel shows the STL size", any("MB as STL" in t for ok, t in lines), True)

    print("-- triangle-limited export")
    for obj in list(scene.objects):
        bpy.data.objects.remove(obj)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=0.05)
    ball = bpy.context.object
    faces_before = len(ball.data.polygons)
    full = sum(r["triangles"] for _, r, _ in real_world.run_checks(bpy.context, [ball]))
    s.limit_triangles, s.max_triangles = True, 5000
    path = str(folder / "limited.stl")
    check("export", bpy.ops.real_world.export_stl(filepath=path, export_selected_objects=True), {"FINISHED"})
    written = (Path(path).stat().st_size - 84) // 50
    check(f"triangles written ({full:,} before) at most 5,000 + 2%", written <= 5100, True)
    check("and not far under", written >= 4500, True)
    check("the sculpt isn't changed", len(ball.data.polygons), faces_before)
    check("the export-only modifier is gone", len(ball.modifiers), 0)
    check("still 100 mm across", stl.extent(path)[0], 100.0, tol=0.5)
    s.limit_triangles = False

    print("-- 20 mm test cube")
    for obj in list(scene.objects):
        bpy.data.objects.remove(obj)
    for scale_length in (1.0, 0.001):  # metres, and a file where 1 Blender unit is 1 mm
        scene.unit_settings.scale_length = scale_length
        check("add test cube", bpy.ops.real_world.add_test_cube(), {"FINISHED"})
        cube = bpy.context.active_object
        low, high = real_world.extent_mm(bpy.context, [cube])
        check(f"sits on the bed (scale {scale_length})", float(low[2]), 0.0, tol=1e-6)
        name, result, issues = real_world.run_checks(bpy.context, [cube])[0]
        check(f"watertight, no problems (scale {scale_length})", issues, [])
        check(f"volume 8000 mm3 (scale {scale_length})", result["volume_mm3"], 8000.0, tol=1e-2)
        path = str(folder / f"test_cube_{scale_length}.stl")
        bpy.ops.real_world.export_stl(filepath=path, export_selected_objects=True)
        for axis, size in zip("xyz", stl.extent(path)):
            check(f"STL {axis} = 20.00 mm (scale {scale_length})", size, 20.0, tol=1e-4)
        bpy.data.objects.remove(cube)
    scene.unit_settings.scale_length = 1.0

    real_world.unregister()
    check("unregistered", hasattr(bpy.types.Scene, "real_world"), False)


try:
    run()
except Exception:
    traceback.print_exc()
    failures.append("exception")

print(f"\n{'FAILED: ' + ', '.join(failures) if failures else 'ALL OK'}")
sys.exit(1 if failures else 0)
