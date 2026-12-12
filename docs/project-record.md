# Project record: Real World Setup for Blender

Mark It Out v0.2, section 8. 2026-12-11.

| Field | Entry |
| --- | --- |
| Project | Real World Setup, a Blender 5.3 add-on. First version: v1.0.0. Now at v0.5.0 (draft). |
| What it is and who it's for | Sets up a Blender scene with real-world values (units at true scale, a real camera, lights in lux and lumens) and prepares sculpts for FDM 3D printing (STL in mm, printer build volume, scale to target size, checks before export). For James Gilbert, who sculpts for 3D printing, and his peers. |
| Type (personal, portfolio, business) | Portfolio |
| Kind, if personal (tool, experiment, learning, creative) | Not personal |
| Evidence for that type | Named audience: James Gilbert and his peers, on github.com/Thegiblets/blender-real-world. It solves a problem he has himself: a 1 cm sculpt exported by Blender's defaults arrives in a slicer as 0.01 mm. |
| Consequence class (C0–C3) and why | C1, material. If it fails, a print comes out the wrong size or fails, which wastes filament and hours. It isn't used for money, safety or anyone else's data. If it ever is, the class goes up and comes back here. |
| Uses AI? (if yes, SYW reference) | Yes, built in AI-assisted sessions, and cross-checked by a second AI (Gemini CLI, [evidence](../evidence/2026-12-11-gemini-crosscheck.md)). Light records per Show Your Working at C1: a short use record per session. |
| Documents needed | Project record (this), README, CHANGELOG; as a portfolio piece, the test evidence ([evidence/](../evidence/)) and a short case study. |
| Hours, budget and stop point | One week, to **2026-12-18**. No budget: £0. Stop point: 2026-12-18, when a part exported with the add-on has been printed and measures right with calipers, and v1.0.0 is on Thegiblets. If not, a new verdict. |
| What users must be able to do without help | Install it in Blender 5.3, apply a preset, pick their printer, scale a model to a target size, check it, and export an STL that prints at the right size. |
| Ownership and licences checked | Own time and kit, all new code. MIT for code, CC BY 4.0 for everything else. It runs inside Blender (GPL) as an add-on and uses numpy, both bundled with Blender. |
| Verdict (build, change, park, stop) | **Build** |
| If parked, what would restart it | Not parked |
| Signed by and date | James Gilbert, 2026-12-11: type, class, verdict and stop point given in an AI-assisted session and recorded by the assistant at his instruction. |
| Next review | 2026-12-18, the stop point |

## Scope of the first version

- **In (built, v0.5.0):** units at scale 1.0; camera and exposure from f-stop, shutter and ISO; sun from lux and lamps from lumens; STL export in mm with a size readback; FDM printer build volume, drop to bed and fit check; scale to target size (mm, 1:N, 28/32 mm miniatures); checks before export and a triangle-limited export.
- **Still to do for v1.0.0:** a real print. Use **Add 20 mm test cube**, export it, print it, measure it with calipers, and fill in [evidence/print-test.md](../evidence/print-test.md). Then do the same with a scaled sculpt.
- **Later:** a sky and world light for exteriors; OBJ, FBX, glTF and USD export at real size; resin (MSLA) printers and hollowing.

## Clashes

JIG is parked, and syw-health-checker's stop point is 2026-12-15, inside this week. Its remaining work gets less time because of this.
