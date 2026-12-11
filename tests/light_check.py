"""Measure what Blender's lights really deliver, headless, in Cycles:

    blender --background --factory-startup --python tests/light_check.py

An orthographic camera looks down at a large Lambertian floor of known albedo.
Each pixel's radiance R gives the irradiance there, E = pi * R / albedo, so the
average over the floor times its area is the light flux landing on it. That's
compared with what the add-on's maths says each light should put there.

Also measures how much light Blender's own physical sky puts on the ground,
which shows what lumens-per-watt figure Blender's sky is calibrated to.
"""

import math
import sys
import tempfile
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from real_world import physics  # noqa: E402

ALBEDO = 0.8
HALF = 10.0  # floor half-width, metres; lights sit 1 m above it
LUMENS = 1000.0
results = []


def fresh_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 256
    scene.cycles.use_denoising = False
    scene.render.resolution_x = scene.render.resolution_y = 48
    scene.world = bpy.data.worlds.new("Black")
    scene.world.color = (0.0, 0.0, 0.0)
    if scene.world.node_tree:  # a new world in 5.3 has a grey background at strength 1
        scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.0
    bpy.ops.mesh.primitive_plane_add(size=2 * HALF)
    material = bpy.data.materials.new("Floor")
    material.use_nodes = True
    nodes = material.node_tree.nodes
    nodes.remove(nodes["Principled BSDF"])
    diffuse = nodes.new("ShaderNodeBsdfDiffuse")
    diffuse.inputs["Color"].default_value = (ALBEDO, ALBEDO, ALBEDO, 1.0)
    material.node_tree.links.new(diffuse.outputs["BSDF"], nodes["Material Output"].inputs["Surface"])
    bpy.context.object.data.materials.append(material)
    data = bpy.data.cameras.new("Cam")
    data.type = "ORTHO"
    data.ortho_scale = 2 * HALF
    cam = bpy.data.objects.new("Cam", data)
    scene.collection.objects.link(cam)
    cam.location = (0.0, 0.0, 5.0)
    scene.camera = cam
    return scene


def add_light(kind, **settings):
    data = bpy.data.lights.new(kind, kind)
    for key, value in settings.items():
        setattr(data, key, value)
    obj = bpy.data.objects.new(kind, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = (0.0, 0.0, 1.0)
    obj.visible_camera = False
    return data


def render_floor(scene):
    """(mean irradiance in W/m2, mean luminance-weighted irradiance) over the floor."""
    out = Path(tempfile.mkdtemp()) / "floor.exr"
    scene.render.image_settings.file_format = "OPEN_EXR"
    scene.render.filepath = str(out)
    bpy.ops.render.render(write_still=True)
    px = list(bpy.data.images.load(str(out)).pixels)
    n = len(px) // 4
    red = sum(px[i * 4] for i in range(n)) / n
    luminance = sum(0.2126 * px[i * 4] + 0.7152 * px[i * 4 + 1] + 0.0722 * px[i * 4 + 2] for i in range(n)) / n
    return math.pi * red / ALBEDO, math.pi * luminance / ALBEDO


def compare(label, measured, expected, tolerance):
    ratio = measured / expected
    ok = abs(ratio - 1) <= tolerance
    results.append(ok)
    print(f"{'ok  ' if ok else 'FAIL'} {label}: measured {measured:.4f}, expected {expected:.4f}, ratio {ratio:.3f}")


area = (2 * HALF) ** 2
x = HALF / 1.0
point_fraction = 4 * math.asin(x * x / ((1 + x * x))) / (4 * math.pi)  # the floor's share of the sphere
q = x / math.sqrt(1 + x * x) * math.atan(x / math.sqrt(1 + x * x))
lambert_fraction = 4 * (2 * q) / (2 * math.pi)  # view factor from a small downward emitter to the floor

print("-- lamps: flux landing on the floor, in Blender watts")
scene = fresh_scene()
add_light("POINT", energy=physics.light_power(LUMENS), shadow_soft_size=0.0)
compare("point", render_floor(scene)[0] * area, LUMENS / physics.LUMENS_PER_WATT * point_fraction, 0.03)

for blend in (0.0, 0.15):
    scene = fresh_scene()
    cone = math.radians(60)
    add_light("SPOT", spot_size=cone, spot_blend=blend, shadow_soft_size=0.0,
              energy=physics.light_power(LUMENS, "SPOT", cone, blend))
    compare(f"spot 60 deg, blend {blend}", render_floor(scene)[0] * area, LUMENS / physics.LUMENS_PER_WATT, 0.03)

scene = fresh_scene()
add_light("AREA", size=0.2, normalize=True, energy=physics.light_power(LUMENS, "AREA"))
compare("area 0.2 m, normalised", render_floor(scene)[0] * area, LUMENS / physics.LUMENS_PER_WATT * lambert_fraction, 0.03)

print("-- colour temperature: does it change brightness?")
for kelvin in (2700.0, 5500.0, 6500.0):
    scene = fresh_scene()
    white = add_light("SUN", energy=1.0)
    plain = render_floor(scene)[1]
    white.use_temperature, white.temperature = True, kelvin
    compare(f"sun at {kelvin:.0f} K, luminance vs white", render_floor(scene)[1], plain, 0.03)

print("-- Blender's physical sky (informational)")
scene = fresh_scene()
world = scene.world
world.use_nodes = True
sky = world.node_tree.nodes.new("ShaderNodeTexSky")
sky.sky_type = "MULTIPLE_SCATTERING"
sky.sun_elevation = math.radians(60)
world.node_tree.links.new(sky.outputs["Color"], world.node_tree.nodes["Background"].inputs["Color"])
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
irradiance = render_floor(scene)[1]
print(f"     clear sky, sun 60 deg up: {irradiance:.1f} W/m2 (luminance-weighted) on the ground")
print(f"     real ground light then is about 100,000 lux, so Blender's sky implies {100000 / irradiance:.0f} lm/W")

print("ALL OK" if all(results) else "FAILED")
sys.exit(0 if all(results) else 1)
