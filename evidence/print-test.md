# Print test: 20 mm cube

The test for v1.0.0 (see the [project record](../docs/project-record.md)): does a part exported with this add-on print at the right size?

## How to run it

1. In Blender 5.3: *Real World* tab > **Add 20 mm test cube**.
2. **Check before export** should show it as watertight, 8.0 cm3.
3. **STL (mm)** with *Selected only* ticked. The report should say "A slicer will see 20.00 x 20.00 x 20.00 mm".
4. Open the STL in your slicer and check the slicer shows 20 x 20 x 20 mm. Print it with your usual settings.
5. Let it cool, then measure each side with calipers three times, in the middle of the face, away from the corners and the first layer's flare.

**Pass:** every side within **±0.2 mm** of 20.00 mm, which is a usual tolerance for a tuned FDM printer. If it's out by the same amount on every print, that's the printer's calibration (flow, steps or shrinkage), not the file: the slicer's 20 x 20 x 20 mm in step 4 is what proves the export.

## Results

| Field | Entry |
| --- | --- |
| Date | |
| Printer | |
| Slicer and version | |
| Filament, nozzle, layer height | |
| Slicer showed (mm) | |
| X (mm), three readings | |
| Y (mm), three readings | |
| Z (mm), three readings | |
| Largest error (mm) | |
| Pass or fail | |
| Measured by | |
