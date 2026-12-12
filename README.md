# Real World Setup for Blender

A Blender 5.3 add-on that sets a scene up with real-world values: real units at true scale, a camera set like a real one, lights given in the numbers on a bulb's box or a light meter, STL export where 1 cm arrives as 1 cm, your FDM printer's build volume in the scene, scaling a model to an exact print size, and checks before export.

**Status:** v0.6.0 (draft). Portfolio project, C1, verdict build, stop point 2026-12-18: see the [project record](docs/project-record.md). Tested on Blender 5.3.1 (Windows), headless, and cross-checked by an outside review ([evidence](evidence/2026-12-11-gemini-crosscheck.md)).

## Install

1. Build the package. It isn't committed, so build it from the repo folder (create `dist` first):

   ```
   mkdir dist
   blender --command extension build --source-dir real_world --output-dir dist
   ```

2. In Blender 5.3, open *Edit > Preferences > Add-ons*. Click the **drop-down arrow** at the top right of the list, choose **Install from Disk...**, and pick `dist/real_world_setup-0.6.0.zip`. Or drag the zip onto the Blender window.
3. In the 3D viewport, press **N** to open the sidebar and choose the **Real World** tab.

## What it sets

| Section | Sets | Real-world value |
|---|---|---|
| **Units** | Metric, **scale 1.0**, kg, seconds, Celsius. Lengths shown in mm, cm or m. Viewport and camera clip range to suit. | 1 Blender unit is always 1 metre, so lights, physics and depth of field behave at true size. Only the displayed unit changes. |
| **Camera** | Sensor size, focal length in mm, f-stop with depth of field on, focus distance | Full frame 36 x 24 mm, APS-C, Micro Four Thirds, 1 inch, Super 35 |
| **Exposure** | AgX view, sRGB display, and exposure worked out from f-stop, shutter and ISO | The exposure a light meter would pick for that camera setting |
| **Sun** | Strength from **lux**, colour from **kelvin**, the real sun's 0.53 degree size | Clear midday about 100,000 lux, hazy 50,000, overcast 10,000, sunrise 400 |
| **Lamps** | Power from **lumens**, colour from **kelvin**, on selected point, spot and area lights | 800 lm is about a 60 W incandescent bulb. Warm white 2700 K, neutral 4000 K, daylight 6500 K |

| **Printer** | Pick your FDM printer, or enter a custom size. **Show build volume** draws it as a wireframe box with the bed at Z = 0. **Drop to bed** moves the selection so it sits on the bed, centred, without changing the sculpt. **Check fit** measures the selection, modifiers included, and says whether it fits, turned 90° if needed, or how much too big it is. | Bambu Lab A1, A1 mini, P1S / X1C; Prusa MK4 / MK4S, MINI+, CORE One; Creality Ender-3 / V3 SE, K1, K1 Max. An edge margin (3 mm by default) keeps room for a brim |
| **Scale to target** | Scales the selection together, uniformly, around its bottom centre, so it stays on the bed. Then it checks the fit on your printer. By default only the object's scale changes; tick **Apply to mesh** to bake the size in. | **Exact size**: height, width, depth or longest side in mm. **Scale ratio**: 1:6, 1:12, 1:24, 1:35, 1:43 or 1:72 of the real thing (a 1.8 m person at 1:12 is 150 mm). **Miniature**: 28 mm (heroic) or 32 mm, eyes at that height, so a figure is 30.1 or 34.4 mm tall |
| **20 mm test cube** | **Add 20 mm test cube** makes an exact 20 mm cube on the bed, selected and ready to export with STL (mm). Print it and measure it to prove the whole chain, from Blender to slicer to printer. [evidence/print-test.md](evidence/print-test.md) has the steps and a results table | Pass: every side within ±0.2 mm of 20.00 mm |
| **Check before export** | Checks what will be exported, modifiers included, and lists each problem in the panel: holes (open edges), edges shared by 3 or more faces, inside-out meshes, faces with no area, and separate parts. It also gives the triangle count, the exact STL file size, and the volume of each watertight part. Export runs the same checks and warns. | About 3 seconds for a 2-million-triangle sculpt |
| **Lighter export** | **Limit triangles** adds a Decimate modifier for the export only, then removes it, so the sculpt isn't changed. | 1,000,000 triangles is about a 48 MB STL |
| **STL export** | *File > Export > STL, real size (mm)*, or the panel's **STL (mm)** button. Writes the file in millimetres, then reads it back, reports the size a slicer will see, and warns if it won't fit your printer. | A 1 cm cube is written as 10, which slicers and CAD read as 10 mm |

**Presets:** *Product (mm)*, 100 mm lens, f/11, 1/125, ISO 100. *Interior (m)*, 24 mm, f/5.6, 1/60, ISO 800. *Exterior, sunny (m)*, 35 mm, f/11, 1/250, ISO 100, with a 100,000 lux sun at 5500 K.

## The maths, and its assumptions

All in [real_world/physics.py](real_world/physics.py), with no Blender code in it.

- **Lux and lumens to Blender's units:** Blender's light units are radiometric: W/m² for the sun, radiant watts for other lights. Real values are photometric. The conversion used is **683 lm/W**: sun strength = lux / 683, and lamp power = lumens / 683.
  - **Why 683, not daylight's real efficacy of about 100 lm/W?** Because it matches Blender's own physical sky. Measured in 5.3.1, a clear sky with the sun 60° up puts about 135 W/m² on the ground. Real ground light then is about 100,000 lux, so Blender's sky works out at about **740 lm/W**. With 683, a sun from this add-on sits within about a tenth of a stop of Blender's sky. With 100 lm/W it would be nearly 3 stops brighter.
  - The factor cancels out anyway between the lights and the exposure, so scenes lit only by this add-on render correctly either way.
- **Spot lights:** Blender treats a spot as a point light with a mask, so its power is what it would give out in every direction. A real spot puts all its lumens into the cone, so power is scaled up by sphere / cone, `2 / (1 - cos(cone / 2))`. It's then divided by `1 - blend / 2`, to make up for the light Blender's soft edge (`spot_blend`) takes away.
- **Exposure:** EV100 = log2(f² / t) - log2(ISO / 100). Blender exposure = log2(683 x 0.18 x 100 / 12.5) - EV100, about **9.94 - EV100**. That's a reflected-light meter (K = 12.5): a surface the meter reads comes out as 0.18 in scene-linear, which AgX then shows as middle grey.

**Checked by real renders in Cycles.**
- [tests/render_check.py](tests/render_check.py) puts an 18% grey card under a 100,000 lux sun. It renders at 8.398 scene-linear against 8.389 predicted, and comes out at 0.1802 after exposure, against 0.18.
- [tests/light_check.py](tests/light_check.py) measures the light landing on a floor from each lamp type, set to 1,000 lumens. Against the maths:

| Light | Measured / expected |
|---|---|
| Point | 1.000 |
| Spot, hard edge | 0.995 |
| Spot, default soft edge | 0.997 |
| Area, normalised | 1.001 |

  Colour temperature (2700, 5500 and 6500 K) doesn't change brightness (1.000).

## Why STL needs its own export

STL files hold bare numbers with no unit, and slicers (Cura, PrusaSlicer, Bambu Studio) and CAD read them as millimetres. Blender writes its own units, metres at scale 1.0. Measured on 5.3.1, a 1 cm cube is written as **0.01** with Blender's STL defaults, so a slicer shows it as 0.01 mm. The *Scene Unit* option doesn't help: it applies the unit scale, which is also in metres.

This add-on's export sets Blender's own STL exporter to `global_scale = 1000 x unit scale`, so the numbers are millimetres whatever the file's unit scale. Object scale, rotation and modifiers are baked in, as with Blender's exporter.

## Limits

- No sky or world lighting yet: a sunny exterior gets the sun, but not the blue sky's extra light, so shadows render black. Add a sky yourself.
- Lamp colour uses Blender's colour temperature. The bulb's real spectrum and its colour rendering index aren't modelled.
- Shutter speed and ISO only set exposure. They don't change motion blur or noise.
- Tested on Blender 5.3.1 only, so the manifest asks for 5.3 or later.
- Undo puts the scene's units back, but not the viewport clip range. Blender keeps that with the screen, outside scene undo.
- Printer sizes are the makers' published build volumes. Check yours against its spec sheet, or use Custom.
- The fit check turns the model only by 90°. A long part might still fit diagonally.
- Sizes are measured from the viewport's version of the model. With Multires, that's the viewport level, which can differ slightly from the render level the STL uses.
- Miniature scales are measured feet to eyes, with eye level taken as 93% of standing height. Makers vary, so check against a figure you already have.
- Apply to mesh is refused for objects that share their mesh with others, and needs Object Mode. Scaling a Multires sculpt is safest left as object scale.
- The checks don't cover wall thickness or overhangs. The 3D-Print Toolbox extension does those.
- Separate parts are listed but not treated as a problem, since a figure and its base may be meant to print apart.
- The triangle limit uses Decimate's Collapse mode, which can soften very fine detail. Check the result in your slicer.
- STL only, for now. OBJ, FBX, glTF and USD use Blender's own exporters and their own unit rules.
- If a light has its own node tree, the strength in that tree multiplies the power set here.

## Test it

```
python -m unittest discover -s tests
blender --background --factory-startup --python tests/blender_check.py
blender --background --factory-startup --python tests/render_check.py
blender --background --factory-startup --python tests/light_check.py
```

The first runs without Blender: it checks the conversions against known reference points, and reading STL files back. The second registers the add-on, runs every button, and checks what Blender ends up holding. That includes exporting 1 cm cubes and measuring the STL files: 10 mm in binary and ASCII, and in a file with a different unit scale. It also checks the build volume, drop to bed, the fit check, scaling, and the print checks: a holed cube, an inside-out cube and two cubes in one mesh are each caught. The 20 mm test cube exports at exactly 20.00 mm on every axis, including in a file where 1 Blender unit is 1 mm. A triangle-limited export of a 65,000-triangle sphere writes at most 5,100 triangles and leaves the sphere unchanged. The last two render in Cycles and compare what lands on a surface with the maths.

## Licence

MIT for code, CC BY 4.0 for everything else. See [LICENSE](LICENSE).
