# Outside cross-check: Gemini CLI

Date: 2026-12-11. Tool: Gemini CLI 0.71.1, headless and read-only, run outside the repo. It was given the README, the add-on, its manifest, the tests and the first render check result, all on stdin.
Where a claim was about physics or Blender's behaviour, it was **measured** in Blender 5.3.1 (Cycles) with `tests/light_check.py` rather than argued.

## Verdicts

| # | Claim | Verdict | Evidence or action |
|---|---|---|---|
| 1 | 683 lm/W is wrong: daylight is about 93–105 lm/W, and it breaks Blender's physical sky | **Half right.** "Blender uses 683" was my unsupported claim and is gone. But measured, Blender's sky works out at about 740 lm/W: 135 W/m² on the ground against about 100,000 lux. So 683 matches Blender's sky within about 0.1 stop, and 100 lm/W would be nearly 3 stops off. | 683 kept; README gives the measurement |
| 2 | Spot power ignores `spot_blend` | **True.** Measured 7.8% too little light at the default blend of 0.15. The smoothstep edge keeps `1 - blend/2` of the light. | Made up for; measured 0.997 |
| 2a | Spots act as masked point lights | **Confirmed** by measurement: a hard spot measured 0.995 | None |
| 3 | A scene camera that's an empty crashes it | **True.** | Refused with a clear message; tested |
| 4 | Depth of field is forced on with no focus distance | **True.** | Focus distance per preset and in the panel; tested |
| 5 | Light node trees can bypass the power | **Partly.** A node-tree strength multiplies the power. | Noted in Limits |
| 6 | Undo doesn't restore the viewport clip range | **True.** It's screen data. | Noted in Limits |
| 7 | Colour temperature isn't tested in a render | **Fair gap.** Measured at 2700, 5500 and 6500 K: brightness unchanged (1.000). | Test added |
| 8 | Lamps are never rendered | **Fair gap.** | Point, spot and area each measured against the maths |
| 9 | The README's "18% grey" is misleading under AgX | **Fair.** | Now says 0.18 scene-linear, which AgX shows as middle grey |
| 10 | Manifest, registration, sensor sizes, sun angle, normalize | **None found** (Gemini's own verdict) | None |

## Measured (Blender 5.3.1, Cycles, 256 samples)

```
ok   point: measured 0.6664, expected 0.6664, ratio 1.000
ok   spot 60 deg, blend 0.0: measured 1.4562, expected 1.4641, ratio 0.995
ok   spot 60 deg, blend 0.15: measured 1.4591, expected 1.4641, ratio 0.997   (was 0.922 before the fix)
ok   area 0.2 m, normalised: measured 1.4533, expected 1.4522, ratio 1.001
ok   sun at 2700 K, luminance vs white: ratio 1.000
ok   sun at 5500 K, luminance vs white: ratio 1.000
ok   sun at 6500 K, luminance vs white: ratio 1.000
     clear sky, sun 60 deg up: 135.4 W/m2 (luminance-weighted) on the ground
     real ground light then is about 100,000 lux, so Blender's sky implies 738 lm/W
```

The 100,000 lux figure for a clear sky with the sun 60° up is approximate (roughly 90,000 to 120,000), which puts Blender's sky at about 660 to 890 lm/W. That's well away from 100 lm/W either way.

## Raw output

### 1. High Severity: Radiometric / Photometric Mismatch

* **683 lm/W assumption:** 
  The claim that *"Blender itself uses 683 lm/W"* is false. Blender's render engines (Cycles/EEVEE) are strictly radiometric ($W$, $W/m^2$); they have no concept of lumens. $683\text{ lm/W}$ is the SI maximum luminous efficacy ($K_m$) for monochromatic green light (555 nm). Broad-spectrum daylight has a luminous efficacy of ~93–105 lm/W, and warm incandescent is ~15 lm/W.
  * **Consequence:** 100,000 lux yields $146.4\text{ W/m}^2$ instead of actual direct solar irradiance (~$1000\text{ W/m}^2$). While the factor of 683 cancels out cleanly between `sun_strength` and `EXPOSURE_OFFSET` for scenes lit *only* via this add-on, it breaks interoperability with physically calibrated assets (e.g., Blender's Nishita Sky texture, which emits ~$1000\text{ W/m}^2$, will render ~2.8 stops overexposed).
* **Reference values (Sensors, Sun Angle, Area `normalize`):** None found. Sensor dimensions, the $0.53^\circ$ sun diameter, and setting `area.normalize = True` (critical in Blender 4.0+) are correct.

---

### 2. Medium Severity: Light Mechanics & API Fragility

* **Spot cone scaling ignores `spot_blend`:**
  * *Does Blender 5.x spot power behave as a masked point light?* **Yes.** Cycles calculates spot intensity from isotropic flux ($I = P / 4\pi$). Scaling by $2 / (1 - \cos(\theta/2))$ correctly compensates for the geometric cone solid angle.
  * *The flaw:* The formula assumes a hard-edged top-hat beam (`spot_blend = 0.0`). Blender spots default to `spot_blend = 0.15`. The angular falloff attenuates beam edges, causing the light to emit ~10–15% fewer lumens than rated.
* **Camera datablock assumption:**
  `active_camera()` and `apply_camera()` assume `scene.camera.data` is a `Camera`. If an artist binds an `Empty` or mesh object as the active scene camera (common in rigging), `apply_camera()` crashes with an unhandled `AttributeError`.
* **Forced DOF without focus targeting:**
  `apply_camera()` forces `cam.dof.use_dof = True` but never sets `focus_distance` or `focus_object` (Blender defaults to 10 m). On the *Product* preset (100 mm at f/11), subjects at macro/tabletop distances will render completely blurred.
* **Silent failure on light nodes:**
  If a light has `use_nodes = True`, setting `light.energy` or `light.color` on the data block can be bypassed by Cycles depending on the shader node tree.
* **Undo desynchronization:**
  `apply_units()` iterates `bpy.data.screens` to adjust 3D viewport clipping. Screen and space properties are WindowManager data outside scene undo stacks; undoing a preset reverts scene scale but leaves viewport clipping altered.
* **Manifest & Registrations:** None found. `blender_manifest.toml` and class registration follow extension standards.

---

### 3. Medium Severity: Test Gaps

* **Render check bypasses color temperature:** `render_check.py` explicitly sets `sun.data.use_temperature = False`. The tests never prove that Kelvin temperature produces correct chromaticity or energy. *(Uncertainty: If Blender 5.3 does not expose native `light.temperature` RNA, `hasattr` silently skips setting temperature without error).*
* **Lamps are never rendered:** Spot, Point, and Area lights are only verified via unit tests and property assignments in `blender_check.py`. Cycles irradiance and spot-cone integration are never tested in an actual render.
* **Scene-linear vs. Displayed AgX:** `render_check.py` checks `rendered * 2**exposure == 0.18`. It tests scene-linear values before view transform. Under AgX, scene-linear 0.18 maps to ~0.5 display sRGB, not 0.18.

---

### 4. Low Severity: Misleading README Claims

* **"What it reads comes out as 18% grey":** Implies output pixel values are 0.18. Under AgX and sRGB display, scene-linear 0.18 is transformed to middle grey (~128/255), not 18% display brightness.
