# Changelog

Forward only: entries are added, never edited or removed.

## v0.1.0 (draft), 2026-12-11: first version

### Good
- A sidebar panel with three presets, plus separate buttons for units, camera and exposure, the sun, and lamps.
- Scale always stays 1.0. Lights are set from lux and lumens, colour from kelvin, and exposure from f-stop, shutter and ISO.
- 10 plain tests of the maths, a headless check of every button against Blender 5.3.1, and a Cycles render check that agrees with the maths within 0.1%.

### Bad
- No sky or world light, so sunny exteriors have black shadows until you add a sky.
- Tested on 5.3.1 on Windows only.

### Ugly
- One of my own tests had the ISO rule backwards on the first run. The code was right; the test was fixed.

## v0.1.1 (draft), 2026-12-11: outside cross-check

### Good
- Gemini CLI cross-check ([evidence](evidence/2026-12-11-gemini-crosscheck.md)). Its points were tested with measured renders rather than argued.
  - Spot lights with Blender's default soft edge gave 7.8% too little light. Now made up for: measured 0.997.
  - Depth of field was switched on without a focus distance. Each preset now sets one.
  - A scene camera that isn't a camera is now refused with a clear message, not a crash.
- New `tests/light_check.py`: point, spot and area lights each measured within 0.5% of the maths, and colour temperature shown not to change brightness.

### Bad
- Gemini said 683 lm/W was wrong for daylight. Measured, Blender's own sky works out at about 740 lm/W, so 683 stays, and the README now gives the measurement in place of my earlier unsupported claim that "Blender uses 683".

### Ugly
- Reordering the preset steps broke the camera clip range. The headless check caught it before commit.

## v0.2.0 (draft), 2026-12-11: true-size STL export

### Good
- *File > Export > STL, real size (mm)*, plus a panel button. A 1 cm cube is written as 10, which slicers and CAD read as 10 mm. That holds whatever the file's unit scale.
- After export, it reads the file back and reports the size a slicer will see.
- Tested by exporting 1 cm cubes in binary and ASCII, with selected objects only, in a scale-0.01 file, and by measuring the files.

### Bad
- STL only. OBJ, FBX, glTF and USD aren't covered yet.

### Ugly
- Blender's own defaults write a 1 cm cube as 0.01, which slicers show as 0.01 mm. Measured, not assumed.

## v0.3.0 (draft), 2026-12-11: printer bed and fit check (FDM)

### Good
- Pick a printer (9 FDM models, or a custom size). It shows the build volume as a wireframe in the scene, with the bed at Z = 0.
- **Drop to bed** puts the selection on the bed, centred, keeping the objects' spacing, without changing the mesh.
- **Check fit** measures the real geometry, modifiers included, and tries the model turned 90°. If it's too big, it says by how much on each axis.
- STL export now warns if the exported model won't fit the chosen printer.

### Bad
- The fit check only turns by 90°, not diagonally. Printer sizes come from the makers' published figures.

### Ugly
- One of my own tests named the wrong orientation as the closer fit. The code was right; the test was fixed.

## v0.4.0 (draft), 2026-12-11: scale to target size

### Good
- **Scale to target**: an exact size on any side or the longest side; a scale ratio of the real thing (1:6 to 1:72); or a 28 mm or 32 mm miniature.
- Scales the whole selection together around its bottom centre, so it stays on the bed, then checks the fit on the chosen printer.
- Changes only the object scale unless Apply to mesh is ticked.
- Tested in Blender: 120 mm tall, 50 mm longest side, 1.8 m at 1:12 = 150 mm with scale applied, and a 28 mm miniature at 30.1 mm tall.

### Bad
- Miniature scale conventions vary between makers. The 93% eye-height rule is an average.

### Ugly
- Nothing new.

## v0.5.0 (draft), 2026-12-11: checks before export

### Good
- **Check before export** lists, per object and in plain words: holes, edges shared by 3 or more faces, inside-out meshes, faces with no area, and separate parts. It also gives the triangle count, the exact STL size and the volume.
- The STL export runs the same checks and warns, and can **limit triangles** with an export-only Decimate modifier. The sculpt isn't changed.
- Fast enough for sculpts: 2.1 million triangles checked in 2.85 seconds, all in numpy.
- Proved against Blender's own mesh tools. On a 1024-segment UV sphere the check found 1300 open edges, and bmesh agrees: Blender's primitive leaves seam vertices unmerged at that resolution.

### Bad
- No wall-thickness or overhang checks; the 3D-Print Toolbox extension covers those.

### Ugly
- My first threshold for "faces with no area" was too strict and flagged the harmless pole slivers of a dense sphere. It's now effectively zero. Two of my own test bugs (bmesh indexing, a shell-quoting slip) cost two reruns.

## v0.5.1 (draft), 2026-12-11: marked out

### Good
- [Project record](docs/project-record.md) signed: portfolio, C1, build, one week to 2026-12-18, £0.

### Bad
- Not yet printed. v1.0.0 needs a real part measured with calipers.

### Ugly
- Marked out after it was built, not before. The practice says questions first; this time the code came first.

## v0.6.0 (draft), 2026-12-12: 20 mm test cube

### Good
- **Add 20 mm test cube**: an exact 20 mm cube on the bed, selected and ready to export.
- Tested: it exports at exactly 20.00 mm on all three axes, is watertight at 8,000 mm³, and stays right in a file where 1 Blender unit is 1 mm.
- [evidence/print-test.md](evidence/print-test.md): the steps for the v1.0.0 print test, a pass rule (±0.2 mm), and a results table.

### Bad
- The cube has no X/Y/Z letters, so after printing, measure all three sides. Keep track of which side was Z (the height).

### Ugly
- The test needs a real printer and calipers, so it can't be automated here. The result has to come from you.
