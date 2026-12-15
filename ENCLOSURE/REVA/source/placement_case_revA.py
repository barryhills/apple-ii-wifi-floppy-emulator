#!/usr/bin/env python3
"""Case rev A placement map (like HW/REVC/placement-revC.png for the board).

    python3 placement_case_revA.py [out.png]    (default: placement-case-revA.png)

Every number comes from case_revA.py (imported, nothing re-typed here), so
the map and the STL files cannot disagree. Top: plan of the lid over the
board, board coordinates (x from the left edge, y from the back/J1 edge).
Bottom: the back wall seen from behind, with the USB hole and heights.
"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
_argv, sys.argv = sys.argv, [sys.argv[0]]
sys.path.insert(0, HERE)
import case_revA as C
sys.argv = _argv
OUTPNG = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "placement-case-revA.png")

S = 18.0                                   # px per mm
M = 70                                     # margin px
oo = C.GAP + C.WALL                        # outer face offset from the board edge
PW = int((C.BW + 2 * oo) * S + 2 * M + 520)
Z0, Z1 = -C.T_PCB - C.UNDER - C.FLOOR, C.LID_TOP
ELEV_H = (Z1 - Z0) * S
PH = int((C.BH + 2 * oo) * S + 2 * M + 80 + ELEV_H + 520)

def font(sz, bold=False):
    for f in (f"/System/Library/Fonts/Supplemental/Arial{' Bold' if bold else ''}.ttf",
              "/Library/Fonts/Arial.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, sz)
    return ImageFont.load_default()
F, FB, FS, FT = font(15), font(15, True), font(13), font(20, True)
MONO = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 14) if os.path.exists("/System/Library/Fonts/Menlo.ttc") else F

ox, oy = M + oo * S, M + oo * S            # board (0,0) in px
def P(x, y): return (ox + x * S, oy + y * S)

base = Image.new("RGBA", (PW, PH), "white")
d = ImageDraw.Draw(base)

# ---- board (seen through the openings) ----
d.rectangle([*P(0, 0), *P(C.BW, C.BH)], fill=(30, 100, 55), outline="black", width=2)
for p in C.m["pads"]:
    x, y = P(p["x"], p["y"]); r = p["dia"] / 2 * S
    d.ellipse([x - r, y - r, x + r, y + r], fill=(205, 170, 90))
# parts that matter to the case, as outlines
def box(x0, y0, x1, y1, col, w=2):
    d.rectangle([*P(x0, y0), *P(x1, y1)], outline=col, width=w)
box(C.j1x - 16.5, C.j1y - 4.45, C.j1x + 16.5, C.j1y + 4.45, "white")
box(C.pico_cx - 10.5, C.p1y - 1.6, C.pico_cx + 10.5, C.p1y - 1.6 + 51, "white")
box(C.pico_cx - 4, 0 + 3.0, C.pico_cx + 4, 3.0 + 5.5, "white")         # USB socket
g = C.GLASS
box(g[0], g[1], g[0] + g[2], g[1] + g[3], (120, 160, 255))
for hx, hy in C.HOLES:
    x, y = P(hx, hy); r = 1.6 * S
    d.ellipse([x - r, y - r, x + r, y + r], fill="black")

# ---- lid: translucent tan with the openings punched out ----
lid = Image.new("RGBA", base.size, (0, 0, 0, 0))
L = ImageDraw.Draw(lid)
TAN = (214, 180, 130, 175)
r_out = C.R_OUT * S
L.rounded_rectangle([*P(-oo, -oo), *P(C.BW + oo, C.BH + oo)], radius=r_out, fill=TAN)
def hole_c(x, y, dia):
    cx, cy = P(x, y); r = dia / 2 * S
    L.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(0, 0, 0, 0))
def hole_r(x0, y0, x1, y1):
    L.rectangle([*P(x0, y0), *P(x1, y1)], fill=(0, 0, 0, 0))
for (x, y) in C.SWITCHES.values(): hole_c(x, y, C.SWITCH_HOLE)
for (x, y) in (C.RESTART, C.BOOTSEL): hole_c(x, y, C.PIN_HOLE)
for (x, y) in (C.ACT, C.PICO_LED): hole_c(x, y, C.LED_HOLE)
wx0, wy0 = C.gcx - C.WIN[0] / 2, C.gcy - C.WIN[1] / 2
hole_r(wx0, wy0, wx0 + C.WIN[0], wy0 + C.WIN[1])
x0, x1, yb, yf = C.J1_BAY
hole_r(x0, yb, x1, yf)
base = Image.alpha_composite(base, lid)
d = ImageDraw.Draw(base)

RED, BLU = (200, 0, 0), (0, 70, 200)
d.rounded_rectangle([*P(-oo, -oo), *P(C.BW + oo, C.BH + oo)], radius=r_out, outline="black", width=3)
d.rectangle([*P(-C.GAP, -C.GAP), *P(C.BW + C.GAP, C.BH + C.GAP)], outline=(120, 90, 50), width=1)
# recess outline (underside, dashed look: thin)
rx0, ry0 = C.gcx - C.RECESS[0] / 2, C.gcy - C.RECESS[1] / 2
d.rectangle([*P(rx0, ry0), *P(rx0 + C.RECESS[0], ry0 + C.RECESS[1])], outline=BLU, width=1)
# openings outlined in red
def ring_c(x, y, dia):
    cx, cy = P(x, y); r = dia / 2 * S
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=RED, width=2)
for (x, y) in C.SWITCHES.values(): ring_c(x, y, C.SWITCH_HOLE)
for (x, y) in (C.RESTART, C.BOOTSEL): ring_c(x, y, C.PIN_HOLE + 0.4)
for (x, y) in (C.ACT, C.PICO_LED): ring_c(x, y, C.LED_HOLE)
d.rectangle([*P(wx0, wy0), *P(wx0 + C.WIN[0], wy0 + C.WIN[1])], outline=RED, width=2)
d.rectangle([*P(x0, yb), *P(x1, yf)], outline=RED, width=2)
# USB hole is in the back wall: show its span on the wall in plan
ux0, ux1 = C.pico_cx - C.USB_W / 2, C.pico_cx + C.USB_W / 2
d.rectangle([*P(ux0, -oo), *P(ux1, 0)], fill=(255, 255, 255), outline=RED, width=2)
# bosses / pins at the mounting holes
for i, (hx, hy) in enumerate(C.HOLES):
    cx, cy = P(hx, hy); r = C.BOSS_D / 2 * S
    clip = C.BOSS_AT.get(i, "none")
    if clip is None:
        tag = "pin only"
    else:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=BLU, width=2)
        tag = "clamp, cut back" if clip != "none" else "clamp"
        if clip != "none":
            xc = P(clip[1], 0)[0]; d.line([xc, cy - r, xc, cy + r], fill=BLU, width=2)
    d.text((cx, cy + r + 4) if hy < C.BH / 2 else (cx, cy - r - 4), tag, fill=BLU, font=FS,
           anchor="ma" if hy < C.BH / 2 else "md")

# labels: name, centre, size
def lab(x, y, txt, dx=0, dy=0, anchor="la"):
    cx, cy = P(x, y)
    d.text((cx + dx, cy + dy), txt, fill="black", font=FS, anchor=anchor,
           stroke_width=3, stroke_fill="white")
def xy(p): return f"({p[0]:.1f}, {p[1]:.1f})"
names = {"SW1": "UP", "SW2": "DOWN", "SW3": "ENTER"}
for r, p in C.SWITCHES.items():
    lab(*p, f"{names[r]} {C.SWITCH_HOLE} {xy(p)}", dx=-34 if r != "SW3" else 34, dy=-8,
        anchor="ra" if r != "SW3" else "la")
lab(*C.RESTART, f"RESTART {C.PIN_HOLE} {xy(C.RESTART)}", dy=14, anchor="ma")
lab(*C.ACT, f"ACT {C.LED_HOLE} {xy(C.ACT)}", dy=-30, anchor="ra")
lab(*C.BOOTSEL, f"BOOTSEL {C.PIN_HOLE} {xy(C.BOOTSEL)}", dx=-14, anchor="rm")
lab(*C.PICO_LED, f"Pico LED {C.LED_HOLE} {xy(C.PICO_LED)}", dx=-24, anchor="rm")
lab(C.gcx, wy0 + C.WIN[1] / 2, f"OLED window {C.WIN[0]:.0f} x {C.WIN[1]:.0f}", dy=-12, anchor="mm")
lab(C.gcx, wy0 + C.WIN[1] / 2, f"x {wx0:.1f}-{wx0 + C.WIN[0]:.1f}, y {wy0:.1f}-{wy0 + C.WIN[1]:.1f}", dy=10, anchor="mm")
lab(C.gcx, ry0 + C.RECESS[1], f"blue: glass recess {C.RECESS[0]:.0f} x {C.RECESS[1]:.1f}, 1 mm deep (underside)",
    dy=6, anchor="ma")
lab((x0 + x1) / 2, (yb + yf) / 2, f"J1 opening {x1 - x0:.1f} x {yf - yb:.1f}", dy=-10, anchor="mm")
lab((x0 + x1) / 2, (yb + yf) / 2, f"x {x0:.1f}-{x1:.1f}, y {yb:.1f}-{yf:.1f}", dy=10, anchor="mm")
dby = C.J1_BAY[2] + 0.75 + C.DIMPLE_D / 2          # board y of the dimple centre
cx, cy = P(C.DIMPLE_X, dby); r = C.DIMPLE_D / 2 * S
d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED)
lab(C.DIMPLE_X, dby, f"pin-1 dimple {C.DIMPLE_D} mm, {C.DIMPLE_D/2} deep", dx=4 * S, anchor="lm")
lab(C.pico_cx, -oo, f"USB hole in back wall, x {ux0:.1f}-{ux1:.1f} (see elevation)", dy=-8, anchor="mb")

# overall dimensions
ow, oh = C.BW + 2 * oo, C.BH + 2 * oo
yb_px = P(0, C.BH + oo)[1] + 26
d.line([P(-oo, 0)[0], yb_px, P(C.BW + oo, 0)[0], yb_px], fill="black", width=1)
d.text(((P(-oo, 0)[0] + P(C.BW + oo, 0)[0]) / 2, yb_px + 4), f"outside {ow:.2f} mm", fill="black", font=F, anchor="ma")
xr = P(C.BW + oo, 0)[0] + 24
d.line([xr, P(0, -oo)[1], xr, P(0, C.BH + oo)[1]], fill="black", width=1)
d.text((xr + 6, (P(0, -oo)[1] + P(0, C.BH + oo)[1]) / 2), f"outside {oh:.2f} mm", fill="black", font=F, anchor="lm")
d.text(P(-oo, -oo), "", font=F)
d.text((P(-oo, 0)[0], M - 48), "BACK (J1, USB)", fill="black", font=FB)
d.text((P(-oo, 0)[0], yb_px + 26), "FRONT", fill="black", font=FB)

# ---- side table of heights ----
tx = P(C.BW + oo, 0)[0] + 170
rows = [("Heights (mm, from the board's TOP surface)", True),
        (f"lid top outside      {C.LID_TOP:+.1f}", False),
        (f"lid inside           {C.LID_IN:+.1f}", False),
        (f"glass recess ceiling {C.LID_IN + C.RECESS[2]:+.1f}  (glass face here)", False),
        (f"J1 header top        +9.0  (in its opening)", False),
        (f"pin-1 dimple bottom  {C.LID_TOP - C.DIMPLE_D/2:+.1f}", False),
        (f"USB socket top       {C.USB_TOP:+.1f}  (Pico dropped {C.PICO_DROP:.0f})", False),
        (f"USB hole             {C.USB_CZ - C.USB_H/2:+.1f} to {C.USB_CZ + C.USB_H/2:+.1f}", False),
        (f"board top            +0.0", False),
        (f"lid/tray joint       0.0 inside, {-C.JOINT:+.1f} outside", False),
        (f"board bottom         {-C.T_PCB:+.1f}", False),
        (f"tray floor top       {-C.T_PCB - C.UNDER:+.1f}", False),
        (f"tray bottom          {Z0:+.1f}", False),
        (f"overall height       {C.LID_TOP - Z0:.1f}", False),
        ("", False),
        ("Walls 2.0, lid top 2.0 (1.0 at the recess),", False),
        ("floor 2.0; 1 mm each at the snap overlap.", False),
        ("Board edge to wall: 0.5 all round.", False),
        ("Pegs: 6.0 shoulder, 3.0 high; 2.9 pin.", False),
        ("Bosses: 6.0 OD, 3.3 bore, end 0.1", False),
        ("above the board (board clamped).", False)]
yy = M
for t, b in rows:
    d.text((tx, yy), t, fill="black", font=FB if b else MONO); yy += 24

# ---- elevation: back wall seen from behind (left/right reversed) ----
ey0 = yb_px + 80
d.text((M, ey0), "Back wall, seen from behind (so J1 is on the RIGHT here). z up; dashed = board.",
       fill="black", font=FB)
ez = ey0 + 30 + (Z1 - 0) * S           # px of z = 0
def E(x, z): return (M + (C.BW + oo - x) * S, ez - z * S)
d.rectangle([*E(C.BW + oo, Z1), *E(-oo, -C.JOINT)], fill=(214, 180, 130), outline="black", width=2)
d.rectangle([*E(C.BW + oo, -C.JOINT), *E(-oo, Z0)], fill=(150, 150, 150), outline="black", width=2)
d.text((E(-oo, -C.JOINT)[0] + 8, E(0, -C.JOINT)[1] - 18), "lid", fill="black", font=F)
d.text((E(-oo, Z0)[0] + 8, E(0, Z0)[1] - 18), "tray", fill="black", font=F)
for z in (0, -C.T_PCB):
    xa, za = E(C.BW, z); xb, _ = E(0, z)
    for k in range(int(xa), int(xb), 14): d.line([k, za, min(k + 7, xb), za], fill=(0, 100, 0), width=2)
hx0, hz0 = E(ux1, C.USB_CZ + C.USB_H / 2); hx1, hz1 = E(ux0, C.USB_CZ - C.USB_H / 2)
d.rectangle([hx0, hz0, hx1, hz1], fill="white", outline=RED, width=2)
sx0, sz0 = E(C.pico_cx + 4, C.USB_TOP); sx1, sz1 = E(C.pico_cx - 4, C.USB_TOP - 2.6)
d.rectangle([sx0, sz0, sx1, sz1], outline="black", width=1)
d.text(((hx0 + hx1) / 2, E(0, Z0)[1] + 8), f"USB {C.USB_W:.0f} x {C.USB_H:.0f}, z {C.USB_CZ - C.USB_H/2:+.1f} to {C.USB_CZ + C.USB_H/2:+.1f}",
       fill=RED, font=F, anchor="ma")
d.text(((hx0 + hx1) / 2, E(0, Z0)[1] + 28), f"centre x {C.pico_cx:.2f} (Pico centre)", fill=RED, font=F, anchor="ma")
for z, t in ((Z1, f"{Z1:+.1f}"), (0, "0 board top"), (-C.JOINT, f"{-C.JOINT:+.1f} joint"), (Z0, f"{Z0:+.1f}")):
    d.text((E(-oo, z)[0] + 10 + 60, E(0, z)[1]), t, fill="black", font=FS, anchor="lm")

# ---- footer ----
fy = ez - Z0 * S + 80
notes = [
    "Case rev A for board rev C. Plan: lid (tan, translucent) over the board; red = openings, blue = bosses and the glass recess.",
    "Coordinates in mm from the board's left edge (x) and back/J1 edge (y), centres in (x, y); hole sizes are diameters.",
    "Measured by Barry 2026-12-03: OLED glass, J1, USB, stems, clearance. Pico LED and BOOTSEL from his photo (+-0.5 mm).",
    "Socket body height 2.6 mm is an estimate: re-measure the USB top after dropping the Pico. Generated from case_revA.py.",
]
for t in notes:
    d.text((M, fy), t, fill="black", font=F); fy += 22

base.convert("RGB").save(OUTPNG)
print("wrote", OUTPNG)
