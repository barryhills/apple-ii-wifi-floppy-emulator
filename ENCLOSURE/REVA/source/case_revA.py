#!/usr/bin/env python3
"""Case rev A for board rev C: writes OpenSCAD source and exports STL/3MF.

    python3 case_revA.py [out_dir]          (default: ../out)

Reads the board's own coordinates from HW/REVC/out/model.json (written by
HW/REVC/source/pcb/board_c.py; see HW/REVC/NOTES.md "Build"), so holes follow the
board. Writes case_revA.scad and, if `openscad` is on PATH, exports:

    case-revA-lid.stl/.3mf     top half (print orientation: as modelled)
    case-revA-tray.stl/.3mf    bottom half
    case-revA-fitplate.stl     the lid's top skin only: lay it on the board
                               to check every hole position (cheap first order)
    case-revA-*.png            previews

Coordinates: board x from the left edge, board y from the back (J1) edge,
z up from the board's TOP surface. In OpenSCAD, Y = BH - y so the back
edge is at the top of a plan view.

Sources for every number (cite here, not recall):
- Board outline, holes, part pads: model.json (board_c.py).
- Measured on Barry's built rev C board, 2026-12-03 (Barry):
  Pico USB socket top 7.8 mm above the board's BACK surface (6.2 above
  the top); everything else lower except J1; J1 box header (straight, no
  ejector latches) 9 mm tall; USB socket face 3 mm in from the back edge;
  USB plug moulding hole 13 x 8 mm is enough; OLED glass 41 x 22.3 mm,
  left edge 4.2 mm from the board's left edge, bottom edge 11.8 mm from
  the board's front edge; lit area 37 x 20; glass face 7.4 mm above the
  back surface as built (raise the module to meet the lid); stem tips
  3.3 mm; solder-side clearance 3 mm.
- Pico heartbeat LED and BOOTSEL centres: Claude, from Barry's close-up
  photo, scaled by the Pico's own 2.54 mm pin pitch (about +-0.5 mm).
  Cross-check: the USB socket centre from the same photo lands 0.15 mm
  from the Pico's centre line.
- Snap-bead interference 0.3 mm, clearances 0.15-0.5 mm: Claude's
  choices for MJF nylon, NOT checked against a print service's tolerance
  table. The fit plate and the first case are the test.
"""
import json, math, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "out")
MODEL = os.path.join(HERE, "..", "..", "..", "HW", "REVC", "out", "model.json")
if not os.path.exists(MODEL):
    sys.exit(f"{MODEL} missing: run HW/REVC/source/pcb/board_c.py first (see HW/REVC/NOTES.md, Build)")
m = json.load(open(MODEL))
BW, BH, HOLES = m["BW"], m["BH"], m["holes"]

def centre(ref):
    ps = [p for p in m["pads"] if p["ref"] == ref]
    return (sum(p["x"] for p in ps) / len(ps), sum(p["y"] for p in ps) / len(ps))
def pad(ref, pin):
    return next((p["x"], p["y"]) for p in m["pads"] if p["ref"] == ref and p["pin"] == pin)

# ---------------- parameters (mm) ----------------
T_PCB    = 1.6     # as ordered
UNDER    = 3.0     # solder side to tray floor (Barry)
FLOOR    = 2.0     # tray floor
WALL     = 2.0     # side walls and lid top
GAP      = 0.5     # board edge to inside of wall
LID_IN   = 7.0     # lid inside surface above the board top (was USB top 6.2 + 0.8; kept with the Pico dropped)
LID_TOP  = LID_IN + WALL            # 9.0: outer top surface
JOINT    = 3.0     # depth of the tongue / skirt overlap below z=0
BEAD     = 0.5     # bead height; interference = BEAD - SLIDE = 0.3
SLIDE    = 0.2     # tongue-to-skirt clearance (JLC3DP min assembly clearance 0.2 mm)
R_OUT    = 3.0     # outer corner radius
PEG_D, PIN_D, BOSS_D, BORE_D = 6.0, 2.9, 6.0, 3.3
PIN_UP   = 1.5     # pin top above the board top
BOSS_GAP = 0.1     # boss end above the board top (clamp: board + 0.1)

# Openings (board coordinates)
SWITCH_HOLE = 3.3                                   # Barry: stem tips 3.3 mm
SWITCHES = {r: centre(r) for r in ("SW1", "SW2", "SW3")}   # UP, DOWN, ENTER
PIN_HOLE = 1.5                                      # paper-clip holes: Barry asked 1.0; 1.5 agreed
                                                    # 2026-12-03 (JLC3DP min hole 1.0-2.0 mm by process)
RESTART = centre("SW4")
LED_HOLE = 2.0
ACT = centre("D2")
pico_cx = (pad("U3", 1)[0] + pad("U3", 21)[0]) / 2  # 82.55
p1x, p1y = pad("U3", 1)
PICO_LED = (p1x + 3.55, p1y + 3.2)                  # photo, see docstring
BOOTSEL  = (p1x + 5.64, p1y + 10.0)
PICO_EDGE_X = pico_cx + 10.5                        # Pico board is 21 mm wide
# OLED glass (measured) -> window = lit area + 0.5 mm each side, centred
GLASS = (4.2, BH - 11.8 - 22.3, 41.0, 22.3)         # x, y(back edge), w, h
gcx, gcy = GLASS[0] + GLASS[2] / 2, GLASS[1] + GLASS[3] / 2
WIN = (38.0, 21.0)
RECESS = (GLASS[2] + 1.0, GLASS[3] + 1.0, 1.0)      # glass + 0.5 each side; 1 mm deep
# J1 shroud outline as on the silkscreen (gerb_c.py: 33 x 8.9 about the pins)
j1x = (pad("J1", 1)[0] + pad("J1", 19)[0]) / 2
j1y = (pad("J1", 1)[1] + pad("J1", 2)[1]) / 2
# Clearance round the shroud: 0.75 mm, plus J1_EXTRA on the back and both ends
# (Barry, 2026-12-03, from the 1:1 print: "a hair of grace" so the lid lifts
# off easily; he suggested 0.3-0.5).
J1_EXTRA = 0.5
J1_BAY = (j1x - 16.5 - 0.75 - J1_EXTRA, j1x + 16.5 + 0.75 + J1_EXTRA,
          j1y - 4.45 - 0.75 - J1_EXTRA, j1y + 4.45 + 0.75)   # x0, x1, y_back, y_front
# Pico dropped 3 mm onto the board (Barry, 2026-12-03: header spacers
# removed). USB socket top was 6.2 mm above the board top; the socket body
# is taken as 2.6 mm tall (Claude's estimate, NOT measured): centre ~1.9.
# The plug moulding's front face sits at the board's back edge when the
# plug is home (Barry), so the moulding only passes the gap and the wall:
# an enclosed 13 x 8 hole (Barry) through the back wall, centred on the
# socket, split between lid and tray where it crosses the joint.
PICO_DROP = 3.0
USB_TOP = 6.2 - PICO_DROP
USB_CZ = USB_TOP - 2.6 / 2
USB_W, USB_H = 13.0, 8.0

# Lid bosses: none at the bottom-left hole (OLED module over it: locating
# pin only); top-right boss clipped clear of the Pico board edge.
BOSS_AT = {1: ("xmin", PICO_EDGE_X + 0.25), 2: None}   # hole index -> clip (order: TL, TR, BL, BR)
PIN_UP_AT = {2: 1.0}                                 # lower pin under the OLED

def Y(y): return BH - y                             # board y -> OpenSCAD Y

# ---------------- OpenSCAD source ----------------
L = []
w = L.append
w("// GENERATED by case_revA.py from model.json: edit the generator, not this file.")
w("$fn = 64;")
w(f"Y_CUT = {BH - (BH - 11.8 - 22.3/2)};   // section through the OLED glass centre")
w(f"BW={BW}; BH={BH}; T={T_PCB}; GAP={GAP}; WALL={WALL}; R={R_OUT};")
w(f"Z_FLOOR={-T_PCB-UNDER-FLOOR}; Z_JOINT={-JOINT}; LID_IN={LID_IN}; LID_TOP={LID_TOP};")
w("""
module outline(off) {              // board outline grown by off, rounded outside
    r = max(0.01, min(R, off));
    translate([-off + r, -off + r]) offset(r = r) square([BW + 2*off - 2*r, BH + 2*off - 2*r]);
}
module ring(o_out, o_in) { difference() { outline(o_out); outline(o_in); } }
""")
o_in, o_tng, o_out = GAP, GAP + WALL / 2, GAP + WALL   # inner face, tongue/skirt split, outer face
zb = -JOINT / 2                                        # bead height

# ---- tray ----
w(f"module usb_hole() {{ translate([{pico_cx - USB_W/2},{BH - 0.01},{USB_CZ - USB_H/2}]) cube([{USB_W},{o_out + 1},{USB_H}]); }}")
w("module tray() { difference() { tray_body(); usb_hole(); } }")
w("module tray_body() {")
w("  union() {")
w(f"    translate([0,0,{-T_PCB-UNDER-FLOOR}]) linear_extrude({FLOOR}) outline({o_out});")
w(f"    translate([0,0,{-T_PCB-UNDER-FLOOR}]) linear_extrude({FLOOR + T_PCB + UNDER - JOINT}) ring({o_out}, {o_in});")
w(f"    translate([0,0,{-JOINT}]) linear_extrude({JOINT - 0.2}) ring({o_tng - SLIDE}, {o_in});   // tongue")
# bead: a ring of half-round on the tongue's outer face
for dz, h, f in ((-0.4, 0.25, 0.5), (-0.15, 0.3, 1.0), (0.15, 0.25, 0.5)):   # stepped half-round
    w(f"    translate([0,0,{zb + dz}]) linear_extrude({h}) ring({o_tng - SLIDE + f*BEAD}, {o_tng - SLIDE - 0.1});")
for i, (hx, hy) in enumerate(HOLES):
    up = PIN_UP_AT.get(i, PIN_UP)
    w(f"    translate([{hx},{Y(hy)},{-T_PCB-UNDER-FLOOR}]) cylinder(d={PEG_D}, h={FLOOR + UNDER});")
    w(f"    translate([{hx},{Y(hy)},{-T_PCB-UNDER-FLOOR}]) cylinder(d={PIN_D}, h={FLOOR + UNDER + T_PCB + up}, $fn=32);")
w("  }")
w("}")

# ---- lid ----
def boss(i, hx, hy):
    clip = BOSS_AT.get(i, "none")
    if clip is None:
        return ""
    s = (f"difference() {{ translate([{hx},{Y(hy)},{BOSS_GAP}]) cylinder(d={BOSS_D}, h={LID_IN - BOSS_GAP + 0.01});"
         f" translate([{hx},{Y(hy)},{BOSS_GAP - 0.01}]) cylinder(d={BORE_D}, h={PIN_UP + 0.6}, $fn=32); }}")
    if clip != "none" and clip[0] == "xmin":
        s = f"intersection() {{ {s} translate([{clip[1]},-50,-1]) cube([50,{BH + 100},{LID_IN + 2}]); }}"
    return s

def cut_top(x, y, d):          # round hole through the lid top
    return f"translate([{x},{Y(y)},{LID_IN - 1.5}]) cylinder(d={d}, h={WALL + 3}, $fn=48);"

def top_cuts():
    c = []
    for r, (x, y) in SWITCHES.items():
        c.append(cut_top(x, y, SWITCH_HOLE))
    c.append(cut_top(*RESTART, PIN_HOLE)); c.append(cut_top(*BOOTSEL, PIN_HOLE))
    c.append(cut_top(*ACT, LED_HOLE)); c.append(cut_top(*PICO_LED, LED_HOLE))
    # OLED window and the glass recess on the underside
    c.append(f"translate([{gcx - WIN[0]/2},{Y(gcy) - WIN[1]/2},{LID_IN - 1}]) cube([{WIN[0]},{WIN[1]},{WALL + 2}]);")
    c.append(f"translate([{gcx - RECESS[0]/2},{Y(gcy) - RECESS[1]/2},{LID_IN - 1}]) cube([{RECESS[0]},{RECESS[1]},{1 + RECESS[2]}]);")
    # J1 opening: closed all round (Barry: keep the wall behind J1), through the top
    x0, x1, yb, yf = J1_BAY
    c.append(f"translate([{x0},{Y(yf)},0]) cube([{x1 - x0},{yf - yb},{LID_TOP + 2}]);")
    c.append("usb_hole();")
    return c

w("module lid_body() {")
w("  difference() {")
w("    union() {")
w(f"      translate([0,0,{LID_IN}]) linear_extrude({WALL}) outline({o_out});            // top")
w(f"      linear_extrude({LID_IN + 0.01}) ring({o_out}, {o_in});                        // walls")
w(f"      translate([0,0,{-JOINT}]) linear_extrude({JOINT + 0.01}) ring({o_out}, {o_tng});   // skirt")
for i, (hx, hy) in enumerate(HOLES):
    b = boss(i, hx, hy)
    if b: w("      " + b)
w("    }")
w(f"    translate([0,0,{zb - 0.45}]) linear_extrude(0.9) ring({o_tng - SLIDE + BEAD + 0.1}, {o_tng - 0.1});   // bead groove: bead + 0.1")
w(f"    translate([{BW/2 - 5},{-o_out - 1},{-JOINT - 0.01}]) cube([10, 2, 1.5]);           // pry slot, front")
w("  }")
w("}")
w("module lid_cuts() {")
for c in top_cuts(): w("  " + c)
w("}")
# Pin-1 mark (2026-12-07, Barry): a plain 1.5 mm spherical dimple sunk into the
# lid top just off the J1 bay's pin-1 corner (pin 1 is at the bay's right end,
# back row), 0.75 mm rim to the bay on both sides. No legend. Replaces the raised
# arrow + "1", which stood 0.4 mm proud and got in the way of printing the lid
# face-down on a home FDM printer; a sunk dimple leaves the top face flat.
DIMPLE_D = 1.5
DIMPLE_X = J1_BAY[1] + 0.75 + DIMPLE_D / 2          # right of the bay's pin-1 end
DIMPLE_Y = Y(J1_BAY[2]) - 0.75 - DIMPLE_D / 2       # in from the bay's back edge
w("module pin1_dimple() {")
w(f"  translate([{DIMPLE_X},{DIMPLE_Y},{LID_TOP}]) sphere(d={DIMPLE_D}, $fn=32);   // {DIMPLE_D / 2} mm deep")
w("}")
w("module lid() { difference() { lid_body(); lid_cuts(); pin1_dimple(); } }")
w(f"module fitplate() {{ difference() {{ translate([0,0,{LID_IN}]) linear_extrude({WALL}) outline({o_out}); lid_cuts(); pin1_dimple();")
for hx, hy in HOLES:   # see the board's mounting holes through the plate to line it up
    w(f"  translate([{hx},{Y(hy)},{LID_IN - 1}]) cylinder(d=3.2, h={WALL + 2});")
w("} }")

# Board stand-in for previews only (not exported): PCB, Pico, J1, OLED glass at the lid
w(f"""module board_dummy() {{
  color("green") translate([0,0,-T]) cube([BW,BH,T]);
  color("darkgreen") translate([{pico_cx - 10.5},{Y(p1y) - 51 + 1.6},{2.6 - PICO_DROP}]) cube([21,51,1]);
  color("silver") translate([{pico_cx - 4},{Y(3.0) - 5.5},{USB_TOP - 2.6}]) cube([8,5.5,2.6]);
  color("black") translate([{j1x - 16.5},{Y(j1y + 4.45)},0]) cube([33,8.9,9]);
  color("midnightblue") translate([{GLASS[0]},{Y(GLASS[1]) - GLASS[3]},{LID_IN - 1.5}]) cube([{GLASS[2]},{GLASS[3]},1.5]);
}}""")
w("""
PART = "lid";
if (PART == "lid")      lid();
if (PART == "lidflip")  translate([0,0,LID_TOP]) mirror([0,0,1]) lid();
if (PART == "tray")     tray();
if (PART == "fitplate") fitplate();
if (PART == "assembly") { board_dummy(); color("tan") lid(); color("gray") tray(); }
if (PART == "exploded") { color("gray") tray(); translate([0,0,12]) board_dummy(); color("tan") translate([0,0,32]) lid(); }
if (PART == "section")  difference() { union() { board_dummy(); color("tan") lid(); color("gray") tray(); }
                                       translate([-10, -10, -20]) cube([300, Y_CUT + 10, 60]); }
""")

def main():
    os.makedirs(OUT, exist_ok=True)
    scad = os.path.join(HERE, "case_revA.scad")
    open(scad, "w").write("\n".join(L) + "\n")
    print("wrote", scad)

    oscad = shutil.which("openscad")
    if not oscad:
        sys.exit("openscad not on PATH: .scad written, nothing exported")
    def run(part, out, *extra):
        cmd = [oscad, "--backend=manifold", "-D", f'PART="{part}"', "-o", os.path.join(OUT, out), *extra, scad]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode:
            sys.exit(r.stderr)
        print("exported", out)
    for part, name in (("lid", "case-revA-lid"), ("tray", "case-revA-tray"), ("fitplate", "case-revA-fitplate")):
        run(part, name + ".stl"); run(part, name + ".3mf")
    for part, view, cam in (("assembly", "assembly", "50,34,0,50,0,20,240"),
                            ("exploded", "exploded", "50,34,15,60,0,25,300"),
                            ("lid", "lid-underside", "50,34,0,140,0,20,240"),
                            ("tray", "tray", "50,34,0,50,0,20,230"),
                            ("fitplate", "fitplate", "50,34,0,0,0,0,200")):
        run(part, f"case-revA-{view}.png", "--render", "--imgsize=1400,1000", f"--camera={cam}",
            "--colorscheme=Tomorrow", "--projection=p")

if __name__ == "__main__":
    main()
