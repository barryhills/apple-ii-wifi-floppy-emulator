# Enclosure rev A (case for board rev C): working notes

**Fits board:** rev C (`HW/REVC/`). The generator reads the board's own
coordinates from `HW/REVC/out/model.json`, so the holes follow the board.
**Status:** generated 2026-12-03; lid + tray ordered from JLC3DP
2026-12-03 (`fab/README.md`). **Fitted 2026-12-15: works** (see "As
fitted" below).

## Where things are

| Path | What |
|---|---|
| `NOTES.md` | this file: design record, Barry's measurements, decisions |
| `PRINTING.md` | notes for whoever prints it (goes in the print bundle) |
| `placement-case-revA.png` | dimensioned map of every opening and height |
| `source/` | generator (`case_revA.py`, writes `case_revA.scad`), map and fit-check scripts |
| `out/` | working output: STL/3MF, preview PNGs, 1:1 fit-check PDF |
| `fab/` | frozen copies of the STLs as ordered, with checksums |
| `photo-case-revA*.jpg` | the JLC3DP parts on rev C boards (2026-12-15) |
| `render-case-revA-*.jpg` | Barry's 3D-viewer renders of the STLs |

## As fitted (2026-12-15)

The JLC3DP parts came back and fit rev C boards "ok" (Barry): a little
trimming, very minor. Left as is; it gets cleaned up only if more are
ordered. The board must be built for the case: C3 on its side, Pico
1 mm off the PCB, buttons and display at lid height (see "Building a
rev C board for this case" below). The parts as ordered carry
the raised pin-1 mark, not the later dimple.

![Case rev A on a rev C board](photo-case-revA.jpg)

![Two cased drives on the //e bench, a bare rev B board in front](photo-case-revA-bench.jpg)

| Assembled | Lid |
|---|---|
| ![render, assembled](render-case-revA-assembled.jpg) | ![render, lid](render-case-revA-lid.jpg) |

## Build

    cd ENCLOSURE/REVA/source
    python3 case_revA.py              # needs OpenSCAD (DESIGN.md toolchain); writes case_revA.scad, ../out/*
    python3 placement_case_revA.py    # ../placement-case-revA.png (imports case_revA.py)
    python3 fit_check_case_revA.py    # ../out/fit-check-case-revA-1to1.pdf: print at 100%, cut out, lay on the board

Run the board build first if `HW/REVC/out/model.json` is missing (see
`HW/REVC/NOTES.md`, Build). Every number is cited in the generator's
docstring; changes go in `case_revA.py`, not the .scad.
Checked: lid vs a board stand-in (PCB, Pico, USB socket, J1, OLED glass
at the lid) no overlap; lid vs tray only the seating face; tray vs board
only the four pins through the holes. Moving the scripts into `source/`
(2026-12-04) left the STLs byte-identical to `fab/`.

Outside 104.1 x 73.6 x 16.0 mm (tray bottom 6.6 mm below the board top,
lid top 9.0 above).

## Pin-1 mark: dimple since 2026-12-07 (after the JLC3DP order)

Barry: the raised arrow + "1" (0.4 mm proud beside J1) is replaced by a
plain 1.5 mm spherical dimple, 0.75 mm deep, sunk into the lid top just
off the J1 opening's pin-1 corner (back right), no legend. Reason: someone
printing the lid face-down on a home FDM printer; the raised mark made
that harder to support. Lid top is now flat; lid and fit plate STL/3MF in
`out/` regenerated, tray geometry unchanged. **`fab/` still holds the
STLs as ordered (with the raised mark).**

## Barry's direction (2026-12-03)

Desk-top box, no feet; printed by a service from STL/3MF that Claude
generates (Barry has no printer). Cutouts in the top for J1 (ribbon), the
Pico USB and the display; a generous pinhole for RESTART; long-stem
switches for UP, DOWN, ENTER, each through a plain hole that guides the
stem without binding. The OLED and the ACT LED are soldered at whatever
height puts them level with the top. Box height is set by the Pico
(nothing socketed). Placement stays as rev C. Keep the lid low: the
long-stem switches' reach limits it.

Mounting: four stepped pegs on the bottom (shoulder clears the solder
side, pin through the hole); the top has receiving bosses that come down
onto the PCB leaving exactly the board thickness; the halves snap
together. Heights measured from the PCB's top surface.

Plan: for the first case Barry adjusts parts to fit the box (e.g. raises
the OLED), then measures for corrections.

## Board rev C as built (Barry's measurements, 2026-12-03)

- Pico top 7.7 mm, Pico USB socket top 7.8 mm above the board's **back**
  surface (= ~6.2 mm above the top surface with a 1.6 mm board);
  everything else lower except J1 + plug. USB socket and J1 line up with
  their silkscreen outlines.
- USB socket face 3 mm in from the board's back edge.
- J1 box header 9 mm above the board top (straight, no ejector latches).
- OLED (1.54in): glass 41 x 22.3 mm, left edge 4.2 mm from the board's
  left edge, bottom edge 11.8 mm from the board's front edge (x 4.2-45.2,
  y 34.48-56.78 in board coordinates). The module sits ~1.2 mm left of
  the silkscreen outline: use these numbers, not model.json's `oled`.
  Glass face 7.4 mm above the back surface (5.8 above the top) as built.
- Switches: a kit with heights 4 to 13 mm, so length is no constraint;
  stem 3.2 mm across, tapering toward the bottom on the longer ones;
  stem tips 3.3 mm whatever the length.
- Solder-side clearance: 3 mm (peg shoulder height).
- Pico LED (77.2, 8.3) and BOOTSEL (79.3, 15.1): Claude, from Barry's
  photo scaled by the pin pitch (about +-0.5 mm).

## Decisions

- **Lid:** inside surface 7.0 mm above the board top (Barry: stays 7),
  2 mm wall; top unbroken. J1 flush with the lid's outer surface
  (7 + 2 mm).
- **OLED window:** recess on the underside thins the lid to 1 mm around
  it; straight-cut window 38 x 21 mm centred on the glass (lit area
  37 x 20 + 0.5 mm margin), no chamfer.
- **Holes:** ACT LED 2 mm (any LED, maybe a plastic-rod light pipe later;
  Barry uses SMD LEDs), Pico heartbeat LED 2 mm, RESTART and BOOTSEL
  1.5 mm paper-clip holes (Barry asked 1.0), UP/DOWN/ENTER 3.3 mm.
- **J1 bay:** silkscreen outline + 0.75 mm (+0.5 more at the back and
  both ends, Barry after the 1:1 print), closed all round (Barry: keep
  the wall behind J1).
- **USB:** with the Pico dropped 3 mm and the plug home, the moulding's
  front face is at the board edge (metal 3.5 mm past it), so an enclosed
  13 x 8 hole in the back wall, centred ~1.9 mm above the board top
  (socket body height 2.6 mm is an estimate), split across the lid/tray
  joint.
- **Pegs and bosses:** pegs at all four holes; lid bosses clamp at three.
  The bottom-left hole is under the OLED (pin only); the top-right boss is
  cut back clear of the Pico board.
- **Snap:** tray tongue with a bead in a groove inside the lid skirt,
  3 mm overlap, pry slot at the front.
- **Changed for JLC3DP's published limits** (Barry agreed): snap sliding
  clearance 0.15 -> 0.2 mm (their minimum assembly clearance), bead
  raised to 0.5 so the interference stays 0.3; pinholes 1.0 -> 1.5 mm
  (their minimum hole 1.0-2.0 by process). The lid skirt is 0.6 mm at
  the bead groove, under their 0.8 mm "thinnest part" check: expect the
  engineer to comment. Clearances are Claude's choices for MJF nylon;
  the fit plate and the first case are the test.

## Building a rev C board for this case

How Barry built the boards that fit the case (2026-12-15). A board
built for bare use (as in `HW/REVC/`) will not fit under the lid.

- **C3 (10 µF):** laid on its side on the board, not standing up.
- **Pico:** mounted 1 mm off the PCB's top surface (header spacers
  removed), not on its usual header height.
- **Buttons (UP, DOWN, ENTER) and the OLED:** soldered at the height
  that suits the lid: switch stems reach up through the lid's holes, and
  the OLED glass sits at the lid's window. For the OLED, remove the
  module's mounting tab over the board's bottom-left hole; the module is
  held by its 4 soldered header pins plus spacers between board and
  module body.
- **ACT LED:** soldered at the height that puts it at the lid's hole.
