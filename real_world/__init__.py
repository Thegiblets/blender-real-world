"""Real World Setup: real units, camera settings and light values for Blender.

Sidebar (N) > Real World. Scale always stays 1.0, so 1 Blender unit is 1 metre
and lights and physics behave at real size; only the displayed unit changes.
"""

import math

import bpy
from mathutils import Matrix, Vector
from bpy.props import BoolProperty, EnumProperty, FloatProperty, PointerProperty, StringProperty
from bpy_extras.io_utils import ExportHelper

import json

from . import checks, physics, printers, sizing, stl

UNIT_ITEMS = [("MILLIMETERS", "Millimetres", "Small objects and products"),
              ("CENTIMETERS", "Centimetres", "Furniture and props"),
              ("METERS", "Metres", "Rooms, buildings, landscapes")]
SENSOR_ITEMS = [(k, k.replace("_", " ").title(), f"{w} x {h} mm") for k, (w, h) in physics.SENSORS.items()]
PRESET_ITEMS = [(k, v[0], "") for k, v in physics.PRESETS.items()]
PRINTER_ITEMS = [(k, label, "" if size is None else " x ".join(f"{v:g}" for v in size) + " mm")
                 for k, (label, size) in printers.PRINTERS.items()]
VOLUME_NAME = "Build Volume"
TEST_CUBE_MM = 20.0
TEST_CUBE_NAME = "Test Cube 20 mm"
SIZE_MODES = [("SIZE", "Exact size", "Set one side to an exact size in mm"),
              ("RATIO", "Scale ratio", "1:N of the real thing, e.g. a 1.8 m person at 1:12"),
              ("MINI", "Miniature", "Gaming scale: the figure's eyes at 28 or 32 mm")]
AXIS_ITEMS = [("HEIGHT", "Height (Z)", ""), ("WIDTH", "Width (X)", ""), ("DEPTH", "Depth (Y)", ""),
              ("LONGEST", "Longest side", "")]
RATIO_ITEMS = [(k, f"1:{n}", "") for k, n in sizing.RATIOS.items()]
MINI_ITEMS = [(k, label, f"Eyes at {mm:g} mm") for k, (label, mm) in sizing.MINI_SCALES.items()]


class RealWorldSettings(bpy.types.PropertyGroup):
    preset: EnumProperty(name="Preset", items=PRESET_ITEMS, default="INTERIOR")
    length_unit: EnumProperty(name="Show lengths in", items=UNIT_ITEMS, default="METERS")
    sensor: EnumProperty(name="Sensor", items=SENSOR_ITEMS, default="FULL_FRAME")
    focal_mm: FloatProperty(name="Focal length", default=35.0, min=1.0, max=5000.0, unit="CAMERA")
    f_number: FloatProperty(name="Aperture (f/)", default=8.0, min=0.5, max=128.0)
    shutter: FloatProperty(name="Shutter 1/", default=125.0, min=0.001, max=100000.0,
                           description="Shutter speed as a fraction of a second: 125 means 1/125 s")
    iso: FloatProperty(name="ISO", default=100.0, min=1.0, max=409600.0)
    focus_m: FloatProperty(name="Focus distance", default=3.0, min=0.001, max=100000.0, unit="LENGTH",
                           description="Where the lens is focused. With a real f-stop, the rest goes soft")
    sun_lux: FloatProperty(name="Sun (lux)", default=100000.0, min=0.0, max=200000.0,
                           description="Clear midday sun about 100,000; hazy 50,000; overcast 10,000; sunrise 400")
    sun_kelvin: FloatProperty(name="Sun colour (K)", default=5500.0, min=1000.0, max=20000.0)
    lamp_lumens: FloatProperty(name="Lamp (lumens)", default=800.0, min=0.0, max=1000000.0,
                               description="From the bulb's box: 800 lm is about a 60 W incandescent bulb")
    lamp_kelvin: FloatProperty(name="Lamp colour (K)", default=2700.0, min=1000.0, max=20000.0,
                               description="Warm white 2700, neutral 4000, daylight 6500")
    printer: EnumProperty(name="Printer", items=PRINTER_ITEMS, default="BAMBU_A1")
    bed_x: FloatProperty(name="Width (mm)", default=220.0, min=1.0, max=5000.0)
    bed_y: FloatProperty(name="Depth (mm)", default=220.0, min=1.0, max=5000.0)
    bed_z: FloatProperty(name="Height (mm)", default=250.0, min=1.0, max=5000.0)
    size_mode: EnumProperty(name="Size by", items=SIZE_MODES, default="SIZE")
    size_axis: EnumProperty(name="Side", items=AXIS_ITEMS, default="HEIGHT")
    target_mm: FloatProperty(name="Target (mm)", default=100.0, min=0.01, max=100000.0)
    ratio: EnumProperty(name="Ratio", items=RATIO_ITEMS, default="R12")
    real_size_m: FloatProperty(name="Real size (m)", default=1.8, min=0.001, max=100000.0,
                               description="How big the real thing is along that side, e.g. 1.8 for a person's height")
    mini_scale: EnumProperty(name="Scale", items=MINI_ITEMS, default="MINI_28")
    limit_triangles: BoolProperty(name="Limit triangles", default=False,
                                  description="Export a lighter copy: a Decimate modifier is added for the export "
                                              "only, then removed. The sculpt isn't changed")
    max_triangles: bpy.props.IntProperty(name="Max triangles", default=1000000, min=1000, max=100000000,
                                         description="1,000,000 triangles is about a 48 MB binary STL")
    apply_scale: BoolProperty(name="Apply to mesh", default=False,
                              description="Bake the new size into the mesh, so object scale stays 1. "
                                          "Off: only the object's scale changes")
    bed_margin: FloatProperty(name="Edge margin (mm)", default=3.0, min=0.0, max=100.0,
                              description="Room to keep clear at each edge, for brims and skirts")

    @property
    def size_target(self):
        """(side, target mm) for the chosen size mode."""
        if self.size_mode == "SIZE":
            return self.size_axis, self.target_mm
        if self.size_mode == "RATIO":
            return self.size_axis, sizing.from_ratio(self.real_size_m, sizing.RATIOS[self.ratio])
        return "HEIGHT", sizing.figure_height(sizing.MINI_SCALES[self.mini_scale][1])

    @property
    def bed_mm(self):
        size = printers.PRINTERS[self.printer][1]
        return size if size is not None else (self.bed_x, self.bed_y, self.bed_z)

    @property
    def ev(self):
        return physics.ev100(self.f_number, 1.0 / self.shutter, self.iso)


def _settings(context):
    return context.scene.real_world


def apply_units(scene, unit):
    u = scene.unit_settings
    u.system = "METRIC"
    u.scale_length = 1.0
    u.length_unit = unit
    u.mass_unit = "KILOGRAMS"
    u.time_unit = "SECONDS"
    u.temperature_unit = "CELSIUS"
    start, end = physics.CLIP[unit]
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type == "VIEW_3D":
                    space.clip_start, space.clip_end = start, end
    return start, end


def active_camera(context):
    """The scene camera, made if there isn't one. Refuses a scene camera that isn't a camera."""
    scene = context.scene
    if scene.camera is not None and scene.camera.type != "CAMERA":
        raise ValueError(f"The scene camera '{scene.camera.name}' is a {scene.camera.type.lower()}, not a camera")
    if scene.camera is None:
        data = bpy.data.cameras.new("Camera")
        cam = bpy.data.objects.new("Camera", data)
        scene.collection.objects.link(cam)
        cam.location = (7.0, -7.0, 5.0)
        cam.rotation_euler = (math.radians(63.0), 0.0, math.radians(45.0))
        scene.camera = cam
    return scene.camera


def apply_camera(context, s):
    scene = context.scene
    cam = active_camera(context).data
    cam.lens_unit = "MILLIMETERS"
    cam.sensor_fit = "HORIZONTAL"
    cam.sensor_width, cam.sensor_height = physics.SENSORS[s.sensor]
    cam.lens = s.focal_mm
    cam.dof.use_dof = True
    cam.dof.aperture_fstop = s.f_number
    cam.dof.focus_object = None
    cam.dof.focus_distance = s.focus_m
    cam.clip_start, cam.clip_end = physics.CLIP[s.length_unit]
    view = scene.view_settings
    scene.display_settings.display_device = "sRGB"
    view.view_transform = "AgX"
    view.look = "None"
    view.gamma = 1.0
    view.exposure = physics.exposure_stops(s.ev)
    return cam


def apply_sun(context, s):
    scene = context.scene
    sun = next((o for o in scene.objects if o.type == "LIGHT" and o.data.type == "SUN"), None)
    if sun is None:
        data = bpy.data.lights.new("Sun", "SUN")
        sun = bpy.data.objects.new("Sun", data)
        scene.collection.objects.link(sun)
        sun.rotation_euler = (math.radians(40.0), 0.0, math.radians(30.0))
    _set_light(sun.data, physics.sun_strength(s.sun_lux), s.sun_kelvin)
    sun.data.angle = physics.SUN_ANGLE
    return sun


def _set_light(light, energy, kelvin):
    light.energy = energy
    light.color = (1.0, 1.0, 1.0)
    if hasattr(light, "use_temperature"):
        light.use_temperature = True
        light.temperature = kelvin
    if hasattr(light, "exposure"):
        light.exposure = 0.0
    if hasattr(light, "normalize"):
        light.normalize = True  # power stays the total, whatever the light's size


def apply_lamp(light, s):
    """Set a point, spot or area light from lumens. Returns its new power in W."""
    if light.type == "SPOT":
        watts = physics.light_power(s.lamp_lumens, "SPOT", light.spot_size, light.spot_blend)
    else:
        watts = physics.light_power(s.lamp_lumens, light.type)
    _set_light(light, watts, s.lamp_kelvin)
    return watts


class REALWORLD_OT_apply_preset(bpy.types.Operator):
    bl_idname = "real_world.apply_preset"
    bl_label = "Apply preset"
    bl_description = "Set units, camera, exposure and (for exterior) the sun from the chosen preset"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        s = _settings(context)
        _, unit, (sensor, mm, f, shutter, iso, focus), sun = physics.PRESETS[s.preset]
        s.length_unit, s.sensor, s.focal_mm, s.f_number, s.shutter, s.iso = unit, sensor, mm, f, shutter, iso
        s.focus_m = focus
        try:
            apply_camera(context, s)
        except ValueError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        apply_units(context.scene, unit)
        if sun:
            s.sun_lux, s.sun_kelvin = sun
            apply_sun(context, s)
        self.report({"INFO"}, f"{physics.PRESETS[s.preset][0]}: EV100 {s.ev:.1f}, exposure "
                              f"{context.scene.view_settings.exposure:+.2f} stops")
        return {"FINISHED"}


class REALWORLD_OT_apply_units(bpy.types.Operator):
    bl_idname = "real_world.apply_units"
    bl_label = "Apply units"
    bl_description = "Metric, scale 1.0, kg, seconds, Celsius; clip range to suit the unit"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        apply_units(context.scene, _settings(context).length_unit)
        return {"FINISHED"}


class REALWORLD_OT_apply_camera(bpy.types.Operator):
    bl_idname = "real_world.apply_camera"
    bl_label = "Apply camera and exposure"
    bl_description = "Sensor, focal length and f-stop on the scene camera; exposure from f-stop, shutter and ISO"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        try:
            apply_camera(context, _settings(context))
        except ValueError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        return {"FINISHED"}


class REALWORLD_OT_apply_sun(bpy.types.Operator):
    bl_idname = "real_world.apply_sun"
    bl_label = "Add or update sun"
    bl_description = "Sun strength from lux, colour from kelvin, and the real sun's 0.53 degree size"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        apply_sun(context, _settings(context))
        return {"FINISHED"}


class REALWORLD_OT_apply_lamps(bpy.types.Operator):
    bl_idname = "real_world.apply_lamps"
    bl_label = "Set selected lamps"
    bl_description = "Power from lumens (allowing for spot cone size) and colour from kelvin, on selected lights"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        s = _settings(context)
        done = 0
        for obj in context.selected_objects:
            if obj.type == "LIGHT" and obj.data.type in ("POINT", "SPOT", "AREA"):
                apply_lamp(obj.data, s)
                done += 1
        if not done:
            self.report({"WARNING"}, "Select at least one point, spot or area light (use Add or update sun for suns)")
            return {"CANCELLED"}
        self.report({"INFO"}, f"Set {done} light(s) to {s.lamp_lumens:.0f} lm at {s.lamp_kelvin:.0f} K")
        return {"FINISHED"}


def mm_per_unit(scene):
    return 1000.0 * scene.unit_settings.scale_length


def printable(objects):
    return [o for o in objects if o.type in ("MESH", "CURVE", "SURFACE", "META", "FONT") and o.name != VOLUME_NAME]


def extent_mm(context, objects):
    """(low, high) corners in mm of the objects' evaluated geometry, modifiers included."""
    import numpy as np
    depsgraph = context.evaluated_depsgraph_get()
    lows, highs = [], []
    for obj in objects:
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        try:
            count = len(mesh.vertices)
            if not count:
                continue
            co = np.empty(count * 3, dtype=np.float64)
            mesh.vertices.foreach_get("co", co)
            co = co.reshape(-1, 3) @ np.array(evaluated.matrix_world.to_3x3()).T + np.array(evaluated.matrix_world.translation)
            lows.append(co.min(axis=0))
            highs.append(co.max(axis=0))
        finally:
            evaluated.to_mesh_clear()
    if not lows:
        return None
    scale = mm_per_unit(context.scene)
    return np.min(lows, axis=0) * scale, np.max(highs, axis=0) * scale


def build_volume(context, s):
    """The wireframe build volume, centred on the origin with the bed at Z = 0. Made or resized."""
    scene = context.scene
    x, y, z = (v / mm_per_unit(scene) for v in s.bed_mm)
    verts = [(sx * x / 2, sy * y / 2, sz * z) for sz in (0, 1) for sy in (-1, 1) for sx in (-1, 1)]
    edges = [(0, 1), (2, 3), (4, 5), (6, 7), (0, 2), (1, 3), (4, 6), (5, 7), (0, 4), (1, 5), (2, 6), (3, 7)]
    obj = bpy.data.objects.get(VOLUME_NAME)
    if obj is None or obj.type != "MESH":
        obj = bpy.data.objects.new(VOLUME_NAME, bpy.data.meshes.new(VOLUME_NAME))
        scene.collection.objects.link(obj)
    old = obj.data
    obj.data = bpy.data.meshes.new(VOLUME_NAME)
    obj.data.from_pydata(verts, edges, [])
    if old.users == 0:
        bpy.data.meshes.remove(old)
    obj.location, obj.rotation_euler, obj.scale = (0, 0, 0), (0, 0, 0), (1, 1, 1)
    obj.display_type = "WIRE"
    obj.hide_render = True
    obj.hide_select = True
    return obj


def fit_report(context, s, objects):
    """(fits, message) for these objects on the chosen printer."""
    box = extent_mm(context, printable(objects))
    if box is None:
        return None, "Nothing printable selected"
    size = tuple(float(v) for v in box[1] - box[0])
    return printers.describe(size, s.bed_mm, s.bed_margin)


class REALWORLD_OT_show_bed(bpy.types.Operator):
    bl_idname = "real_world.show_bed"
    bl_label = "Show build volume"
    bl_description = "A wireframe box the size of your printer's build volume, with the bed at Z = 0"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        build_volume(context, _settings(context))
        return {"FINISHED"}


class REALWORLD_OT_drop_to_bed(bpy.types.Operator):
    bl_idname = "real_world.drop_to_bed"
    bl_label = "Drop to bed"
    bl_description = "Move the selected objects together so they sit on Z = 0, centred on the bed. The sculpt isn't changed"
    bl_options = {"REGISTER", "UNDO"}

    centre: BoolProperty(name="Centre on bed", default=True)

    def execute(self, context):
        objects = printable(context.selected_objects)
        box = extent_mm(context, objects)
        if box is None:
            self.report({"WARNING"}, "Select the objects to drop")
            return {"CANCELLED"}
        low, high = (v / mm_per_unit(context.scene) for v in box)
        shift = [-(low[0] + high[0]) / 2 if self.centre else 0.0,
                 -(low[1] + high[1]) / 2 if self.centre else 0.0, -low[2]]
        moving = set(objects)
        for obj in objects:
            if obj.parent in moving:
                continue  # children move with their parent
            matrix = obj.matrix_world.copy()
            matrix.translation += Vector(shift)
            obj.matrix_world = matrix
        fits, message = fit_report(context, _settings(context), objects)
        self.report({"INFO"} if fits else {"WARNING"}, message)
        return {"FINISHED"}


class REALWORLD_OT_check_fit(bpy.types.Operator):
    bl_idname = "real_world.check_fit"
    bl_label = "Check fit"
    bl_description = "Measure the selection, modifiers included, and check it fits the printer, turned 90 degrees if needed"
    bl_options = {"REGISTER"}

    def execute(self, context):
        fits, message = fit_report(context, _settings(context), context.selected_objects)
        if fits is None:
            self.report({"WARNING"}, message)
            return {"CANCELLED"}
        self.report({"INFO"} if fits else {"WARNING"}, message)
        return {"FINISHED"}


def mesh_arrays(context, obj):
    """World-space arrays of an object's evaluated mesh, modifiers included."""
    import numpy as np
    evaluated = obj.evaluated_get(context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        mesh.calc_loop_triangles()

        def grab(items, attr, width, dtype):
            data = np.empty(len(items) * width, dtype=dtype)
            items.foreach_get(attr, data)
            return data.reshape(-1, width) if width > 1 else data
        verts = grab(mesh.vertices, "co", 3, np.float64)
        m = evaluated.matrix_world
        verts = verts @ np.array(m.to_3x3()).T + np.array(m.translation)
        arrays = (verts, grab(mesh.edges, "vertices", 2, np.int64), grab(mesh.loops, "edge_index", 1, np.int64),
                  grab(mesh.loop_triangles, "vertices", 3, np.int64), grab(mesh.polygons, "area", 1, np.float64))
        # Face areas come in object space; scale them to world space (uniform scale assumed for areas).
        scale = abs(m.to_3x3().determinant()) ** (2.0 / 3.0)
        return arrays[:4] + (arrays[4] * scale,)
    finally:
        evaluated.to_mesh_clear()


def run_checks(context, objects):
    """[(name, results, problems)] for each printable object."""
    out = []
    for obj in printable(objects):
        result = checks.analyse(*mesh_arrays(context, obj), mm_per_unit(context.scene))
        out.append((obj.name, result, checks.problems(result)))
    return out


def export_objects(context, selected_only):
    pool = context.selected_objects if selected_only else context.scene.objects
    return [o for o in printable(pool) if o.visible_get()]


def summary_lines(found, s):
    """Lines for the panel: (ok, text)."""
    lines = []
    total = sum(r["triangles"] for _, r, _ in found)
    for name, result, issues in found:
        if issues:
            lines += [(False, f"{name}: {issue}") for issue in issues]
        else:
            lines.append((True, f"{name}: watertight, {result['volume_mm3'] / 1000:.1f} cm3"))
    size = checks.stl_bytes(total) / 1e6
    lines.append((True, f"{total:,} triangles, about {size:.1f} MB as STL"))
    if s.limit_triangles and total > s.max_triangles:
        lines.append((True, f"Will export {s.max_triangles:,} triangles (about "
                            f"{checks.stl_bytes(s.max_triangles) / 1e6:.1f} MB)"))
    return lines


def add_test_cube(context):
    """An exact 20 mm cube, sitting on the bed at the origin, selected and active."""
    scene = context.scene
    side = TEST_CUBE_MM / mm_per_unit(scene)
    h = side / 2
    verts = [(x, y, z) for z in (0.0, side) for y in (-h, h) for x in (-h, h)]
    faces = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    mesh = bpy.data.meshes.new(TEST_CUBE_NAME)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(TEST_CUBE_NAME, mesh)
    scene.collection.objects.link(obj)
    for other in context.selected_objects:
        other.select_set(False)
    obj.select_set(True)
    context.view_layer.objects.active = obj
    return obj


class REALWORLD_OT_add_test_cube(bpy.types.Operator):
    bl_idname = "real_world.add_test_cube"
    bl_label = "Add 20 mm test cube"
    bl_description = "An exact 20 mm cube on the bed. Export it with STL (mm), print it, and measure it with calipers"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        if context.mode != "OBJECT":
            self.report({"WARNING"}, "Switch to Object Mode first (Tab or Ctrl+Tab)")
            return {"CANCELLED"}
        add_test_cube(context)
        self.report({"INFO"}, "20 mm test cube added and selected. Export it with STL (mm), Selected only, "
                              "then print it and measure each side")
        return {"FINISHED"}


class REALWORLD_OT_check_print(bpy.types.Operator):
    bl_idname = "real_world.check_print"
    bl_label = "Check before export"
    bl_description = ("Holes, edges shared by 3+ faces, inside-out meshes, faces with no area, separate parts, "
                      "triangle count and STL size, on what will be exported")
    bl_options = {"REGISTER"}

    selected_only: BoolProperty(name="Selected only", default=True)

    def execute(self, context):
        objects = export_objects(context, self.selected_only)
        if not objects:
            self.report({"WARNING"}, "Nothing printable to check" + (" in the selection" if self.selected_only else ""))
            return {"CANCELLED"}
        lines = summary_lines(run_checks(context, objects), _settings(context))
        context.window_manager.real_world_checks = json.dumps(lines)
        bad = sum(not ok for ok, _ in lines)
        self.report({"WARNING"} if bad else {"INFO"},
                    f"{bad} problem(s) found; see the panel" if bad else "Ready to print: no problems found")
        return {"FINISHED"}


def scale_to_target(context, s, objects):
    """Scale the objects together, uniformly, about their bottom centre. Returns the factor used."""
    objects = printable(objects)
    box = extent_mm(context, objects)
    if box is None:
        raise ValueError("Select the objects to scale")
    side, target = s.size_target
    k = sizing.factor(sizing.measured(tuple(float(v) for v in box[1] - box[0]), side), target)
    low, high = (v / mm_per_unit(context.scene) for v in box)
    pivot = Vector(((low[0] + high[0]) / 2, (low[1] + high[1]) / 2, low[2]))
    about = Matrix.Translation(pivot) @ Matrix.Scale(k, 4) @ Matrix.Translation(-pivot)
    chosen = set(objects)
    for obj in objects:
        if obj.parent not in chosen:  # children scale with their parent
            obj.matrix_world = about @ obj.matrix_world
    if s.apply_scale:
        context.view_layer.update()
        shared = [o.name for o in objects if o.data is not None and o.data.users > 1]
        if shared:
            raise ValueError("Scaled, but not applied: these share mesh data with other objects: " + ", ".join(shared))
        with context.temp_override(selected_editable_objects=objects, active_object=objects[0],
                                   object=objects[0], selected_objects=objects):
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return k


class REALWORLD_OT_scale_to_target(bpy.types.Operator):
    bl_idname = "real_world.scale_to_target"
    bl_label = "Scale to target"
    bl_description = "Scale the selection together so the chosen side is the target size; it stays on the bed"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        s = _settings(context)
        if context.mode != "OBJECT":
            self.report({"WARNING"}, "Switch to Object Mode first (Tab or Ctrl+Tab)")
            return {"CANCELLED"}
        try:
            k = scale_to_target(context, s, context.selected_objects)
        except ValueError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        fits, message = fit_report(context, s, context.selected_objects)
        self.report({"INFO"} if fits else {"WARNING"}, f"Scaled by {k:.4g}. {message}")
        return {"FINISHED"}


class REALWORLD_OT_export_stl(bpy.types.Operator, ExportHelper):
    bl_idname = "real_world.export_stl"
    bl_label = "Export STL (mm)"
    bl_description = "STL in millimetres, as slicers and CAD expect: a 1 cm cube is written as 10"
    bl_options = {"REGISTER"}

    filename_ext = ".stl"
    filter_glob: StringProperty(default="*.stl", options={"HIDDEN"})
    export_selected_objects: BoolProperty(name="Selected only", default=False)
    apply_modifiers: BoolProperty(name="Apply modifiers", default=True)
    ascii_format: BoolProperty(name="ASCII", default=False, description="Text STL; bigger files")

    def execute(self, context):
        s = _settings(context)
        scale = stl.mm_scale(context.scene.unit_settings.scale_length)
        objects = export_objects(context, self.export_selected_objects)
        found = run_checks(context, objects)
        issues = [f"{name}: {i}" for name, _, problems in found for i in problems if "separate parts" not in i]
        total = sum(r["triangles"] for _, r, _ in found)
        added = []
        if s.limit_triangles and total > s.max_triangles:
            ratio = s.max_triangles / total
            for obj in objects:
                mod = obj.modifiers.new("Real World export limit", "DECIMATE")
                mod.ratio = ratio
                added.append((obj, mod))
        try:
            result = bpy.ops.wm.stl_export(filepath=self.filepath, global_scale=scale, use_scene_unit=False,
                                           export_selected_objects=self.export_selected_objects,
                                           apply_modifiers=self.apply_modifiers or bool(added),
                                           ascii_format=self.ascii_format)
        finally:
            for obj, mod in added:
                obj.modifiers.remove(mod)
        if result != {"FINISHED"}:
            self.report({"ERROR"}, "Blender's STL exporter didn't finish")
            return {"CANCELLED"}
        try:
            x, y, z = stl.extent(self.filepath)
        except (OSError, ValueError) as exc:
            self.report({"WARNING"}, f"Exported, but couldn't read it back: {exc}")
            return {"FINISHED"}
        fits, message = printers.describe((x, y, z), s.bed_mm, s.bed_margin)
        if issues:
            self.report({"WARNING"}, f"Exported, but {len(issues)} print problem(s): " + "; ".join(issues[:3])
                        + (" ..." if len(issues) > 3 else "") + ". Run Check before export for the full list")
        elif fits:
            self.report({"INFO"}, f"Exported in mm. A slicer will see {x:.2f} x {y:.2f} x {z:.2f} mm, which fits "
                                  f"the {printers.PRINTERS[s.printer][0]}")
        else:
            self.report({"WARNING"}, f"Exported in mm, but it won't fit the {printers.PRINTERS[s.printer][0]}: {message}")
        return {"FINISHED"}


def export_menu(self, _context):
    self.layout.operator(REALWORLD_OT_export_stl.bl_idname, text="STL, real size (mm)")


class REALWORLD_PT_panel(bpy.types.Panel):
    bl_label = "Real World"
    bl_idname = "REALWORLD_PT_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Real World"

    def draw(self, context):
        s = _settings(context)
        layout = self.layout
        row = layout.row(align=True)
        row.prop(s, "preset", text="")
        row.operator("real_world.apply_preset", text="Apply")

        box = layout.box()
        box.label(text="Units (scale stays 1.0)", icon="DRIVER_DISTANCE")
        box.prop(s, "length_unit")
        box.operator("real_world.apply_units")

        box = layout.box()
        box.label(text="Camera and exposure", icon="CAMERA_DATA")
        for name in ("sensor", "focal_mm", "f_number", "focus_m", "shutter", "iso"):
            box.prop(s, name)
        box.label(text=f"EV100 {s.ev:.1f}  ->  exposure {physics.exposure_stops(s.ev):+.2f} stops")
        box.operator("real_world.apply_camera")

        box = layout.box()
        box.label(text="Lights", icon="LIGHT_SUN")
        box.prop(s, "sun_lux")
        box.prop(s, "sun_kelvin")
        box.operator("real_world.apply_sun")
        box.prop(s, "lamp_lumens")
        box.prop(s, "lamp_kelvin")
        box.operator("real_world.apply_lamps")

        box = layout.box()
        box.label(text="Printer", icon="MOD_BUILD")
        box.prop(s, "printer", text="")
        if s.printer == "CUSTOM":
            for name in ("bed_x", "bed_y", "bed_z"):
                box.prop(s, name)
        else:
            box.label(text=" x ".join(f"{v:g}" for v in s.bed_mm) + " mm")
        box.prop(s, "bed_margin")
        box.operator("real_world.show_bed")
        row = box.row(align=True)
        row.operator("real_world.drop_to_bed")
        row.operator("real_world.check_fit")

        box = layout.box()
        box.label(text="Scale to target size", icon="FULLSCREEN_ENTER")
        box.prop(s, "size_mode", text="")
        if s.size_mode == "SIZE":
            box.prop(s, "size_axis")
            box.prop(s, "target_mm")
        elif s.size_mode == "RATIO":
            box.prop(s, "ratio")
            box.prop(s, "size_axis")
            box.prop(s, "real_size_m")
        else:
            box.prop(s, "mini_scale")
        side, target = s.size_target
        box.label(text=f"{dict((k, n) for k, n, _ in AXIS_ITEMS)[side]} -> {target:.2f} mm")
        box.prop(s, "apply_scale")
        box.operator("real_world.scale_to_target")

        box = layout.box()
        box.label(text="Export at real size", icon="EXPORT")
        box.operator("real_world.add_test_cube", icon="CUBE")
        box.operator("real_world.check_print")
        found = json.loads(context.window_manager.real_world_checks or "[]")
        for ok, text in found:
            box.label(text=text, icon="CHECKMARK" if ok else "ERROR")
        row = box.row(align=True)
        row.prop(s, "limit_triangles")
        sub = row.row()
        sub.enabled = s.limit_triangles
        sub.prop(s, "max_triangles", text="")
        box.operator("real_world.export_stl", text="STL (mm)")


CLASSES = (RealWorldSettings, REALWORLD_OT_apply_preset, REALWORLD_OT_apply_units, REALWORLD_OT_apply_camera,
           REALWORLD_OT_apply_sun, REALWORLD_OT_apply_lamps, REALWORLD_OT_show_bed, REALWORLD_OT_drop_to_bed, REALWORLD_OT_check_fit,
           REALWORLD_OT_scale_to_target, REALWORLD_OT_add_test_cube, REALWORLD_OT_check_print,
           REALWORLD_OT_export_stl, REALWORLD_PT_panel)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.real_world = PointerProperty(type=RealWorldSettings)
    bpy.types.WindowManager.real_world_checks = StringProperty(options={"SKIP_SAVE"})
    bpy.types.TOPBAR_MT_file_export.append(export_menu)


def unregister():
    bpy.types.TOPBAR_MT_file_export.remove(export_menu)
    del bpy.types.WindowManager.real_world_checks
    del bpy.types.Scene.real_world
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
