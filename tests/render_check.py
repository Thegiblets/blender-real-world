"""Check the light maths against a real render, headless:

    blender --background --factory-startup --python tests/render_check.py

An 18% grey card faces a 100,000 lux sun set by the add-on, the sky is black,
and the camera looks straight at the card. The rendered scene-linear value
should be 0.18 * (lux / 683) / pi. With the exposure the add-on sets for a
meter reading of that card, it should come out at mid grey (0.18).
Exits 1 if either is more than 2% out.
"""

import math
import sys
import tempfile
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import real_world  # noqa: E402
from real_world import physics  # noqa: E402

LUX = 100000.0

bpy.ops.wm.read_factory_settings(use_empty=True)
real_world.register()
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 16
scene.cycles.use_denoising = False
scene.render.resolution_x = scene.render.resolution_y = 16
scene.world = bpy.data.worlds.new("Black")
scene.world.color = (0.0, 0.0, 0.0)

# The card: a plane facing +Z, 18% grey, diffuse only.
bpy.ops.mesh.primitive_plane_add(size=10.0)
material = bpy.data.materials.new("Grey card")
material.use_nodes = True
bsdf = material.node_tree.nodes["Principled BSDF"]
bsdf.inputs["Base Color"].default_value = (0.18, 0.18, 0.18, 1.0)
bsdf.inputs["Roughness"].default_value = 1.0
specular = bsdf.inputs.get("Specular IOR Level")
if specular is not None:
    specular.default_value = 0.0
bpy.context.object.data.materials.append(material)

# Sun straight down, with white light (temperature off) so only strength is tested.
s = scene.real_world
s.sun_lux = LUX
real_world.apply_sun(bpy.context, s)
sun = next(o for o in scene.objects if o.type == "LIGHT")
sun.rotation_euler = (0.0, 0.0, 0.0)
sun.data.use_temperature = False

# Camera straight down at the card.
real_world.apply_camera(bpy.context, s)
scene.camera.location = (0.0, 0.0, 5.0)
scene.camera.rotation_euler = (0.0, 0.0, 0.0)
scene.camera.data.dof.use_dof = False

out = Path(tempfile.mkdtemp()) / "card.exr"
scene.render.image_settings.file_format = "OPEN_EXR"
scene.render.filepath = str(out)
bpy.ops.render.render(write_still=True)
image = bpy.data.images.load(str(out))
pixels = list(image.pixels)
greys = [pixels[i] for i in range(0, len(pixels), 4)]  # red channel; the card is neutral
rendered = sum(greys) / len(greys)

predicted = 0.18 * physics.sun_strength(LUX) / math.pi
luminance = 0.18 * LUX / math.pi
metered = math.log2(luminance * 100 / physics.METER_K)
displayed = rendered * 2 ** physics.exposure_stops(metered)

print(f"scene-linear: rendered {rendered:.4f}, predicted {predicted:.4f}")
print(f"after exposure for a meter reading: {displayed:.4f} (mid grey is 0.18)")
ok = abs(rendered / predicted - 1) < 0.02 and abs(displayed / 0.18 - 1) < 0.02
print("ALL OK" if ok else "FAILED")
sys.exit(0 if ok else 1)
