# WiFi Disk II case rev A: notes for whoever prints it

Two-part snap-together case for a 99.06 x 68.58 mm board. Outside
104.1 x 73.6 x 16.0 mm. Units: millimetres.

## Files

| File | What |
|---|---|
| `case-revA-fitplate.stl` | 2 mm plate = the lid's top only, with every hole. Print this first; it is laid on the board to check hole positions. |
| `case-revA-lid.stl` | top half |
| `case-revA-tray.stl` | bottom half |
| `*.3mf` | the same three parts in 3MF (same geometry) |
| `case_revA.scad` | the CAD source (OpenSCAD 2021 or later, free). Self-contained: no other files needed. Set `PART = "lid"`, `"tray"`, `"fitplate"`, `"assembly"` or `"exploded"` near the end, F6 to render, F7 to export. |
| `placement-case-revA.png` | dimensioned map: every opening's position and size, heights |
| `fit-check-case-revA-1to1.pdf` | 1:1 paper template (print at 100%) |

The numbers in `case_revA.scad` are written out by a Python generator
in the project (`case_revA.py`) from the board's design data. Small
changes can be made directly in the .scad; tell Barry what changed so
the generator can be updated to match.

## Print orientation

- Lid: upside down (its flat top on the bed). The top is flat; the
  pin-1 mark is a 1.5 mm dimple beside the J1 opening (a tiny bridge
  when printed face-down). The underside recess over
  the display and the snap groove are then simple overhangs/bridges.
- Tray: floor on the bed.
- Fit plate: flat.

## Designed for nylon (MJF) tolerances: check these on an FDM printer

The fits were chosen for JLC3DP's MJF PA12 nylon. On a filament printer
they may need adjusting (all are near the top of the .scad as plain
numbers, or in the generator):

- Snap: a 0.5 mm bead on the tray rim clicks into a groove inside the
  lid's lower edge; 0.2 mm sliding clearance, 0.3 mm interference. PLA is
  brittle for snaps; PETG or nylon flex better. If too tight or loose,
  change the bead height.
- Lid wall at the snap groove is 0.6 mm (thinnest part).
- Holes: buttons 3.3, LEDs 2.0, reset/BOOTSEL pinholes 1.5, peg pins
  2.9 into 3.2 mm board holes and 3.3 mm lid bores. Small holes often
  print undersize on FDM; a drill bit cleans them up.
- USB opening 13 x 8 mm in the back wall, split across the lid/tray joint.
