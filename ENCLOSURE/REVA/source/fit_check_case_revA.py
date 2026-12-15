#!/usr/bin/env python3
"""Case rev A 1:1 fit-check PDF (US Letter, 600 dpi), like HW/REVC's fit check.

    python3 fit_check_case_revA.py [out_dir]     (default: ./out)

Print at 100% / "actual size". Top: the lid seen from above at full size:
outer outline, the board's edge (dashed) to line the real board up with,
every opening as a cut line with a cross at its centre. Cut the openings
out with a hobby knife, lay the sheet on the board (it rests on J1 and the
Pico, so look straight down) and check each part shows through its hole.
Bottom: the back wall at full size with the USB hole, to hold against the
board's back edge. Every number is imported from case_revA.py.
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
_argv, sys.argv = sys.argv, [sys.argv[0]]
sys.path.insert(0, HERE)
import case_revA as C
sys.argv = _argv
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "out")
os.makedirs(OUT, exist_ok=True)

DPI = 600; S = DPI / 25.4
W, H = int(8.5 * DPI), int(11 * DPI)
im = Image.new("L", (W, H), 255); d = ImageDraw.Draw(im)
f = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 48)
fb = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 56)
fs = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 36)
oo = C.GAP + C.WALL
ox, oy = 25 * S + oo * S, 52 * S + oo * S          # board (0,0) = back-left corner, y down the page
P = lambda x, y: (ox + x * S, oy + y * S)
LW = 4                                               # ~0.17 mm lines

d.text((25 * S, 14 * S), "WiFi Disk II case rev A (for board rev C) - 1:1 fit check. Print at 100% / \"actual size\", NOT fit-to-page.", font=fb, fill=0)
d.text((25 * S, 21 * S), "Check: the bar must measure 50.0 mm. Lid seen from above; BACK (J1, USB) at the top. Dashed = board edge.", font=f, fill=0)
d.text((25 * S, 27 * S), "Cut out the openings, line the dashed edge up with the board, look straight down: each part must show through its hole.", font=f, fill=0)
by = 37 * S
d.line([(25 * S, by), (75 * S, by)], fill=0, width=8)
for x in (25, 75): d.line([(x * S, by - 2 * S), (x * S, by + 2 * S)], fill=0, width=8)
d.text((77 * S, by - 1.6 * S), "50 mm", font=f, fill=0)

# outer outline (rounded) and the board edge, dashed
d.rounded_rectangle([*P(-oo, -oo), *P(C.BW + oo, C.BH + oo)], radius=C.R_OUT * S, outline=0, width=LW + 2)
def dashed(a, b):
    (x0, y0), (x1, y1) = a, b; n = int(max(abs(x1 - x0), abs(y1 - y0)) / (2 * S)) or 1
    for k in range(0, n, 2):
        t0, t1 = k / n, min(1, (k + 1) / n)
        d.line([(x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0), (x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1)], fill=0, width=LW)
c = [P(0, 0), P(C.BW, 0), P(C.BW, C.BH), P(0, C.BH)]
for i in range(4): dashed(c[i], c[(i + 1) % 4])

def cross(x, y, r=1.5):
    X, Y = P(x, y)
    d.line([(X - r * S, Y), (X + r * S, Y)], fill=0, width=2); d.line([(X, Y - r * S), (X, Y + r * S)], fill=0, width=2)
def circ(x, y, dia, label=None, side=1):
    X, Y = P(x, y); r = dia / 2 * S
    d.ellipse([X - r, Y - r, X + r, Y + r], outline=0, width=LW); cross(x, y, dia / 2 + 1.2)
    if label: d.text((X + side * (r + 2.2 * S), Y), label, font=fs, fill=0, anchor="lm" if side > 0 else "rm")
def rect(x0, y0, x1, y1, label=None):
    d.rectangle([*P(x0, y0), *P(x1, y1)], outline=0, width=LW); cross((x0 + x1) / 2, (y0 + y1) / 2, 2)
    if label: d.text(P((x0 + x1) / 2, (y0 + y1) / 2 + 3), label, font=fs, fill=0, anchor="ma")

names = {"SW1": "UP", "SW2": "DOWN", "SW3": "ENTER"}
for r, (x, y) in C.SWITCHES.items():
    circ(x, y, C.SWITCH_HOLE, names[r], 1 if r == "SW3" else -1)
circ(*C.RESTART, C.PIN_HOLE, "RESTART", -1); circ(*C.BOOTSEL, C.PIN_HOLE, "BOOTSEL", -1)
circ(*C.ACT, C.LED_HOLE, "ACT", -1); circ(*C.PICO_LED, C.LED_HOLE, "Pico LED", -1)
wx0, wy0 = C.gcx - C.WIN[0] / 2, C.gcy - C.WIN[1] / 2
rect(wx0, wy0, wx0 + C.WIN[0], wy0 + C.WIN[1], "OLED window")
x0, x1, yb, yf = C.J1_BAY
rect(x0, yb, x1, yf, "J1")
for i, (hx, hy) in enumerate(C.HOLES):            # mounting holes: the board's holes show through
    circ(hx, hy, 3.2)
ux0, ux1 = C.pico_cx - C.USB_W / 2, C.pico_cx + C.USB_W / 2
X0, Y0 = P(ux0, -oo); X1, _ = P(ux1, -oo)
d.line([(X0, Y0 - 1.5 * S), (X1, Y0 - 1.5 * S)], fill=0, width=LW)
d.text(((X0 + X1) / 2, Y0 - 2.5 * S), "USB hole (in the back wall, below)", font=fs, fill=0, anchor="md")

# back wall at full size, seen from behind (left/right reversed), z up
ez = oy + (C.BH + oo) * S + 30 * S                  # px of z = 0
E = lambda x, z: (ox + (C.BW - x) * S, ez - z * S)
z0 = -C.T_PCB - C.UNDER - C.FLOOR
d.text((ox - oo * S, ez - C.LID_TOP * S - 9 * S), "Back wall, full size, seen from BEHIND (left/right reversed). Hold against the board's back edge:",
       font=f, fill=0)
d.text((ox - oo * S, ez - C.LID_TOP * S - 4.5 * S), "dashed = board top/bottom; the plug must fit the hole when pushed into the USB socket.", font=f, fill=0)
d.rectangle([*E(C.BW + oo, C.LID_TOP), *E(-oo, z0)], outline=0, width=LW + 2)
d.line([E(C.BW + oo, -C.JOINT), E(-oo, -C.JOINT)], fill=0, width=2)
for z in (0, -C.T_PCB): dashed(E(C.BW, z), E(0, z))
d.rectangle([*E(ux1, C.USB_CZ + C.USB_H / 2), *E(ux0, C.USB_CZ - C.USB_H / 2)], outline=0, width=LW)
X, Z = E(C.pico_cx, C.USB_CZ); d.line([(X - 2 * S, Z), (X + 2 * S, Z)], fill=0, width=2); d.line([(X, Z - 2 * S), (X, Z + 2 * S)], fill=0, width=2)
d.text((E(ux0, 0)[0] + 3 * S, E(0, C.USB_CZ)[1]), f"USB {C.USB_W:.0f} x {C.USB_H:.0f}", font=fs, fill=0, anchor="lm")
d.text((E(-oo, 0)[0] + 2 * S, E(0, 0)[1]), "board top", font=fs, fill=0, anchor="lm")
d.text((E(-oo, 0)[0] + 2 * S, E(0, -C.JOINT)[1]), "lid / tray joint", font=fs, fill=0, anchor="lm")
d.text((E(-oo, 0)[0] - 2 * S, E(0, C.LID_TOP)[1] + 3 * S), "J1 side", font=fs, fill=0, anchor="rm")
d.text((E(C.BW + oo, 0)[0] + 2 * S, E(0, C.LID_TOP)[1] + 3 * S), "Pico side", font=fs, fill=0, anchor="lm")

pdf = os.path.join(OUT, "fit-check-case-revA-1to1.pdf")
im.save(pdf, resolution=DPI)
print("wrote", pdf)
