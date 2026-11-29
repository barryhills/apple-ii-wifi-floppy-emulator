#!/usr/bin/env python3
"""Board rev C, schematic rev 0.4, drawn as a traditional wired schematic.

Same circuit as schematic_rev0.4.py (the net-label sheet the router/DRC parse),
drawn with wires, junction dots, gate symbols and power symbols.

    python3 schematic_trad_rev0.4.py OUT.svg [../out/model.json]

With model.json (written by pcb/board_c.py) the script also rebuilds the
netlist from the drawing's geometry (wire ends, T-junctions, power symbols)
and compares it pin by pin with the routed board; it exits 1 on a mismatch.
"""
import sys, json, math

W, H = 1600, 1180
o = []          # svg elements
segs = []       # wire segments ((x1,y1),(x2,y2))
nodes = {}      # (ref,pin) -> (x,y) electrical end of a pin
power = []      # (net,(x,y))
ncs = []        # (x,y) no-connect marks
INK, PIN, NOTE = "#111", "#555", "#444"
SANS = "DejaVu Sans, Helvetica, Arial, sans-serif"
MONO = "DejaVu Sans Mono, Menlo, monospace"

def esc(s): return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
def text(x, y, s, size=12, anchor="start", fill=INK, weight="normal", fam=SANS, rot=None):
    tr = f' transform="rotate({rot} {x} {y})"' if rot else ""
    o.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{fill}" '
             f'font-weight="{weight}" font-family="{fam}"{tr}>{esc(s)}</text>')
def line(x1, y1, x2, y2, w=1.6, c=INK):
    o.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}" stroke-linecap="round"/>')

def wire(*pts):
    for a, b in zip(pts, pts[1:]):
        assert a[0] == b[0] or a[1] == b[1], f"wire not orthogonal {a}->{b}"
        segs.append((a, b)); line(*a, *b, w=1.8)

def pin(ref, num, x, y, dx, dy, name=None, numside=None):
    """Pin stub from body point (x,y) out by (dx,dy); electrical end at the tip."""
    ex, ey = x + dx, y + dy
    line(x, y, ex, ey, w=1.6)
    nodes[(ref, num)] = (ex, ey)
    if dy == 0:     # horizontal stub: number above the stub, name inside the body
        text((x + ex) / 2, y - 4, str(num), 10, "middle", PIN, fam=MONO)
        if name: text(x + (-6 if dx > 0 else 6), y + 4, name, 12, "end" if dx > 0 else "start", fam=MONO)
    else:           # vertical stub: number beside it, name inside
        text(x + 4, (y + ey) / 2 + 4, str(num), 10, "start", PIN, fam=MONO)
        if name: text(x, y + (14 if dy < 0 else -6), name, 11, "middle", fam=MONO)
    return ex, ey

def pwr(net, x, y, label=None):
    """Power symbol whose connection point is (x,y). GND hangs below; supplies sit above."""
    power.append((net, (x, y)))
    if net == "GND":
        line(x, y, x, y + 10); line(x - 10, y + 10, x + 10, y + 10, w=2)
        line(x - 6, y + 14, x + 6, y + 14, w=2); line(x - 2, y + 18, x + 2, y + 18, w=2)
    else:
        line(x, y, x, y - 12); line(x - 9, y - 12, x + 9, y - 12, w=2.4)
        text(x, y - 17, label or net, 11, "middle", "#a01818", "bold")

def nc(x, y):
    ncs.append((x, y)); line(x - 5, y - 5, x + 5, y + 5, w=1.4); line(x - 5, y + 5, x + 5, y - 5, w=1.4)

def box(x, y, w, h, ref, name, sub=None, inside=False):
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#fffdf2" stroke="{INK}" stroke-width="2"/>')
    if inside:
        cy = y + h / 2
        text(x + w / 2, cy - 6, ref, 15, "middle", weight="bold")
        text(x + w / 2, cy + 12, name, 11, "middle")
        if sub:
            for i, ln in enumerate(sub.split("|")): text(x + w / 2, cy + 30 + i * 14, ln, 10, "middle", NOTE)
        return
    text(x + w / 2, y - 8, f"{ref}  {name}", 13, "middle", weight="bold")
    if sub: text(x + w / 2, y + h + 16, sub, 11, "middle", NOTE)

def resistor(ref, val, a, b, pa=1, pb=2, label_side=1):
    """Resistor between grid points a and b (orthogonal). pa/pb = board pin numbers at a/b."""
    (x1, y1), (x2, y2) = a, b
    nodes[(ref, pa)] = a; nodes[(ref, pb)] = b
    if y1 == y2:
        xm = (x1 + x2) / 2; line(x1, y1, xm - 25, y1); line(xm + 25, y1, x2, y2)
        o.append(f'<rect x="{xm-25}" y="{y1-8}" width="50" height="16" fill="#fff" stroke="{INK}" stroke-width="2"/>')
        text(xm, y1 - 13, f"{ref} {val}", 11, "middle", weight="bold")
    else:
        ym = (y1 + y2) / 2; line(x1, y1, x1, ym - 25); line(x1, ym + 25, x2, y2)
        o.append(f'<rect x="{x1-8}" y="{ym-25}" width="16" height="50" fill="#fff" stroke="{INK}" stroke-width="2"/>')
        text(x1 + 13 * label_side, ym - 2, ref, 11, "start" if label_side > 0 else "end", weight="bold")
        text(x1 + 13 * label_side, ym + 12, val, 11, "start" if label_side > 0 else "end")

def capacitor(ref, val, top, bot):
    (x, y1), (_, y2) = top, bot
    nodes[(ref, 1)] = top; nodes[(ref, 2)] = bot
    ym = (y1 + y2) / 2
    line(x, y1, x, ym - 4); line(x, ym + 4, x, y2)
    line(x - 13, ym - 4, x + 13, ym - 4, w=2.6); line(x - 13, ym + 4, x + 13, ym + 4, w=2.6)
    text(x + 18, ym - 2, ref, 11, weight="bold"); text(x + 18, ym + 12, val, 11)

def diode(ref, val, anode, cathode, led=False, label_above=True):
    """Diode along a horizontal or vertical run; triangle points anode -> cathode."""
    (xa, ya), (xk, yk) = anode, cathode
    nodes[(ref, 1)] = anode; nodes[(ref, 2)] = cathode   # board: pin 1 anode, pin 2 cathode
    if ya == yk:
        s = 1 if xk > xa else -1; xm = (xa + xk) / 2
        line(xa, ya, xm - 11 * s, ya); line(xm + 11 * s, ya, xk, yk)
        o.append(f'<polygon points="{xm-11*s},{ya-11} {xm-11*s},{ya+11} {xm+11*s},{ya}" fill="#fff" stroke="{INK}" stroke-width="2"/>')
        line(xm + 11 * s, ya - 11, xm + 11 * s, ya + 11, w=2.4)
        lx, ly = xm, (ya - 17 if label_above else ya + 26)
        text(lx, ly, f"{ref} {val}", 11, "middle", weight="bold")
        if led:
            for d in (-4, 5):
                line(xm + d, ya - 14, xm + d + 7, ya - 21, w=1.2)
    else:
        s = 1 if yk > ya else -1; ym = (ya + yk) / 2
        line(xa, ya, xa, ym - 11 * s); line(xa, ym + 11 * s, xk, yk)
        o.append(f'<polygon points="{xa-11},{ym-11*s} {xa+11},{ym-11*s} {xa},{ym+11*s}" fill="#fff" stroke="{INK}" stroke-width="2"/>')
        line(xa - 11, ym + 11 * s, xa + 11, ym + 11 * s, w=2.4)
        text(xa + 16, ym - 2, ref, 11, weight="bold"); text(xa + 16, ym + 12, val, 11)
        if led:
            for d in (-5, 3):
                line(xa + 14, ym + d, xa + 22, ym + d - 7, w=1.2)
                line(xa + 22, ym + d - 7, xa + 18, ym + d - 6, w=1.2)

def switch(ref, val, top, bot, pt=1, pb=4):
    """Normally open pushbutton, vertical. Board pins 1 and 4 (2/3 are the same contacts' twins)."""
    (x, y1), (_, y2) = top, bot
    nodes[(ref, pt)] = top; nodes[(ref, pb)] = bot
    ym = (y1 + y2) / 2
    line(x, y1, x, ym - 14); line(x, ym + 14, x, y2)
    for yy in (ym - 14, ym + 14):
        o.append(f'<circle cx="{x}" cy="{yy}" r="3" fill="#fff" stroke="{INK}" stroke-width="1.6"/>')
    line(x - 9, ym - 16, x - 9, ym + 16, w=2.2)          # plunger bar
    line(x - 9, ym, x - 17, ym, w=2)
    text(x + 10, ym - 2, ref, 11, weight="bold"); text(x + 10, ym + 12, val, 11)

def buffer_left(ref, x, y, a_pin, y_pin, oe_pin, oe_up=True):
    """74x125 section drawn pointing LEFT: input A on the right at x+60, output Y tip at x.
    OE* (active low, bubble) on the top (oe_up) or bottom edge."""
    o.append(f'<polygon points="{x+50},{y-22} {x+50},{y+22} {x+8},{y}" fill="#fffdf2" stroke="{INK}" stroke-width="2"/>')
    pin(ref, a_pin, x + 50, y, 20, 0)        # A in
    pin(ref, y_pin, x + 8, y, -18, 0)        # Y out (tip)
    oy = y - 11 if oe_up else y + 11
    o.append(f'<circle cx="{x+29}" cy="{oy - (4 if oe_up else -4)}" r="4" fill="#fff" stroke="{INK}" stroke-width="1.6"/>')
    pin(ref, oe_pin, x + 29, oy - (8 if oe_up else -8), 0, -14 if oe_up else 14)

# ----------------------------------------------------------------- page frame
o.append(f'<rect width="{W}" height="{H}" fill="#fff"/>')
o.append(f'<rect x="8" y="8" width="{W-16}" height="{H-16}" fill="none" stroke="{INK}" stroke-width="2"/>')
text(30, 42, "Apple II WiFi Floppy Emulator: board rev C", 22, weight="bold")

# ----------------------------------------------------------------- J1
# Signal rows (shared by J1, U1 and the Pico so the 5V->3.3V paths are straight wires)
ROWS = [("WRREQ*", 160), ("PH0", 190), ("PH1", 220), ("PH2", 250), ("PH3", 280), ("WRDATA", 310), ("ENABLE*", 340)]
Y_RD, Y_WP = 560, 620
JX, JW = 70, 140                       # J1 body
box(JX, 125, JW, 965, "J1", "Disk II 20-pin", "2x10 box header, to the Disk II card")
jrows = [(10, "WRREQ*", 160), (2, "PH0", 190), (4, "PH1", 220), (6, "PH2", 250), (8, "PH3", 280), (18, "WRDATA", 310),
         (14, "ENABLE*", 340), (16, "RDDATA", Y_RD), (20, "WRPROT", Y_WP),
         (11, "+5V", 700), (12, "+5V", 730),
         (1, "GND", 800), (3, "GND", 830), (5, "GND", 860), (7, "GND", 890),
         (9, "-12V", 960), (13, "+12V", 990), (15, "+12V", 1020), (17, "+12V", 1050), (19, "+12V", 1080 - 0)]
JE = JX + JW + 30                       # J1 pin tips at x=240
for num, name, y in jrows:
    pin("J1", num, JX + JW, y, 30, 0, name)
wire((JE, 700), (JE + 20, 700)); wire((JE, 730), (JE + 20, 730)); wire((JE + 20, 730), (JE + 20, 700))
pwr("+5V", JE + 20, 700, "+5V (Apple)")
wire((JE, 800), (JE + 20, 800)); wire((JE, 830), (JE + 20, 830)); wire((JE, 860), (JE + 20, 860)); wire((JE, 890), (JE + 20, 890))
wire((JE + 20, 800), (JE + 20, 890)); pwr("GND", JE + 20, 890)
for y in (960, 990, 1020, 1050, 1080): nc(JE, y)
text(JE + 20, 975, "-12V / +12V: open on this board.", 11, fill="#a01818", weight="bold")
text(JE + 20, 991, "A reversed ribbon puts them on", 11, fill="#a01818")
text(JE + 20, 1007, "logic: align pin 1.", 11, fill="#a01818")

# ----------------------------------------------------------------- U1 74LVC245
UX, UW, UT, UB = 520, 160, 125, 395
box(UX, UT, UW, UB - UT, "U1", "SN74LVC245A", "Vcc 3.3V|5V-tolerant inputs|A -> B", inside=True)
u1l = [(7, "A6"), (2, "A1"), (3, "A2"), (4, "A3"), (5, "A4"), (8, "A7"), (6, "A5")]
u1r = [(13, "B6"), (18, "B1"), (17, "B2"), (16, "B3"), (15, "B4"), (12, "B7"), (14, "B5")]
for (num, nm), (_, y) in zip(u1l, ROWS): pin("U1", num, UX, y, -40, 0, nm)
for (num, nm), (_, y) in zip(u1r, ROWS): pin("U1", num, UX + UW, y, 40, 0, nm)
pin("U1", 9, UX, 370, -40, 0, "A8"); wire((UX - 40, 370), (UX - 60, 370)); pwr("GND", UX - 60, 370)
pin("U1", 11, UX + UW, 370, 40, 0, "B8"); nc(UX + UW + 40, 370)
pin("U1", 1, UX + 40, UT, 0, -30, "DIR"); pwr("+3V3", UX + 40, UT - 30)
pin("U1", 20, UX + 120, UT, 0, -30, "VCC"); pwr("+3V3", UX + 120, UT - 30)
pin("U1", 19, UX + 40, UB, 0, 30, "OE*"); pwr("GND", UX + 40, UB + 30)
pin("U1", 10, UX + 120, UB, 0, 30, "GND"); pwr("GND", UX + 120, UB + 30)

# J1 -> U1 (5V side)
for (_, y) in ROWS: wire((JE, y), (UX - 40, y))
# R4: WRREQ* pull-up (top row, so it rises clear of everything)
wire((380, 160), (380, 145)); resistor("R4", "10k", (380, 145), (380, 85), 1, 2, -1); pwr("+3V3", 380, 85)
# ENABLE* bus down to U2's enables, with R3 pull-up on a branch
EB = 300
wire((EB, 340), (EB, 500))
wire((EB, 450), (260, 450)); resistor("R3", "10k", (260, 450), (260, 390), 1, 2, -1); pwr("+3V3", 260, 390)

# ----------------------------------------------------------------- U2 74HCT125 / 74LS125
buffer_left("U2", 560, Y_RD, 2, 3, 1, oe_up=True)     # section 1: RDDATA
buffer_left("U2", 640, Y_WP, 5, 6, 4, oe_up=True)     # section 2: WRPROT
text(615, Y_RD + 34, "U2A", 11, "middle", weight="bold"); text(695, Y_WP + 34, "U2B", 11, "middle", weight="bold")
text(470, 655, "U2: 74HCT125 or 74LS125, Vcc 5V", 11, "middle", NOTE)
text(470, 670, "outputs Hi-Z unless ENABLE* low", 11, "middle", NOTE)
wire((EB, 500), (669, 500))
wire((589, 500), nodes[("U2", 1)])
wire((669, 500), nodes[("U2", 4)])
# outputs back to J1
wire((JE, Y_RD), nodes[("U2", 3)])
wire((JE, Y_WP), nodes[("U2", 6)])

# unused sections 3, 4 and U2's power pins
ux2, uy2 = 560, 760
buffer_left("U2", ux2, uy2, 9, 8, 10, oe_up=True); text(ux2 + 30, uy2 + 50, "U2C (unused)", 11, "middle", weight="bold")
buffer_left("U2", ux2 + 150, uy2, 12, 11, 13, oe_up=True); text(ux2 + 180, uy2 + 50, "U2D (unused)", 11, "middle", weight="bold")
for a, yp, oe in ((9, 8, 10), (12, 11, 13)):
    ax, ay = nodes[("U2", a)]; wire((ax, ay), (ax + 10, ay)); wire((ax + 10, ay), (ax + 10, ay + 12)); pwr("GND", ax + 10, ay + 12)
    nc(*nodes[("U2", yp)])
    ox, oy = nodes[("U2", oe)]; pwr("+5V", ox, oy)
bx, by = 900, 730
box(bx, by, 70, 80, "U2", "", inside=True)
pin("U2", 14, bx + 35, by, 0, -28, "VCC"); pwr("+5V", bx + 35, by - 28)
pin("U2", 7, bx + 35, by + 80, 0, 28, "GND"); pwr("GND", bx + 35, by + 108)

# ----------------------------------------------------------------- U3 Pico 2 W
PX, PW, PT, PB = 960, 200, 125, 670
box(PX + 40, PT, PW - 40, PB - PT, "U3", "Raspberry Pi Pico 2 W")
PL = PX + 40                      # body left edge; pin tips at PX
pl = [(10, "GP7"), (4, "GP2"), (5, "GP3"), (6, "GP4"), (7, "GP5"), (11, "GP8"), (9, "GP6")]
for (num, nm), (_, y) in zip(pl, ROWS): pin("U3", num, PL, y, -40, 0, nm)
for (_, y) in ROWS: wire((UX + UW + 40, y), (PX, y))
pin("U3", 14, PL, Y_RD, -40, 0, "GP10"); pin("U3", 15, PL, Y_WP, -40, 0, "GP11")
resistor("R1", "470", (PX - 100, Y_RD), (PX - 20, Y_RD), 1, 2); wire((PX - 20, Y_RD), (PX, Y_RD))
resistor("R2", "470", (PX - 100, Y_WP), (PX - 20, Y_WP), 1, 2); wire((PX - 20, Y_WP), (PX, Y_WP))
wire(nodes[("U2", 2)], (PX - 100, Y_RD)); wire(nodes[("U2", 5)], (PX - 100, Y_WP))
# 3.3V-side net names on the wires between U1 and the Pico
for (nm, y), lab in zip(ROWS, ["WRREQ_3V*", "PH0_3V", "PH1_3V", "PH2_3V", "PH3_3V", "WRDATA_3V", "ENABLE_3V*"]):
    text(820, y - 4, lab, 10, "middle", "#1b6a32", fam=MONO)
for (nm, y) in ROWS: text(450, y - 4, nm, 10, "middle", "#1b6a32", fam=MONO)
text(450, Y_RD - 4, "RDDATA", 10, "middle", "#1b6a32", fam=MONO); text(450, Y_WP - 4, "WRPROT", 10, "middle", "#1b6a32", fam=MONO)

PR = PX + PW                       # body right edge; tips at PR+40
prow = [(39, "VSYS", 160), (40, "VBUS", 200), (36, "3V3_OUT", 240), (16, "GP12", 300), (17, "GP13", 340),
        (21, "GP16", 410), (30, "RUN", 470), (12, "GP9", 510), (19, "GP14", 550), (20, "GP15", 590)]
for num, nm, y in prow: pin("U3", num, PR, y, 40, 0, nm)
nc(PR + 40, 200)
gnds = [3, 8, 13, 18, 23, 28, 33, 38]
for i, g in enumerate(gnds):
    gx = PL + 14 + i * 19
    pin("U3", g, gx, PB, 0, 28)
    o.pop()                              # drop the vertical pin number; a row label below says it
wire((PL + 14, PB + 28), (PL + 14 + 7 * 19, PB + 28)); pwr("GND", PL + 14 + 4 * 19, PB + 28)
text(PL + 80, PB - 8, "GND", 11, "middle", fam=MONO)
text(PL + 80, PB + 60, "GND pins 3 8 13 18 23 28 33 38", 10, "middle", PIN, fam=MONO)
text(PL + 80, PB + 74, "Pins not shown: no connect.", 10, "middle", PIN)

T = PR + 40                        # x of right-side pin tips = 1200
# power: VSYS <- D1 <- +5V; C3 on +5V
diode("D1", "1N5817", (T + 140, 160), (T + 40, 160)); wire((T, 160), (T + 40, 160))
wire((T + 140, 160), (T + 180, 160)); pwr("+5V", T + 180, 160, "+5V (Apple)")
text(T + 20, 152, "VSYS", 10, "middle", "#1b6a32", fam=MONO)
# 3V3 out feeds the +3V3 rail and the OLED
wire((T, 240), (T + 60, 240)); pwr("+3V3", T + 30, 240)
# J3 OLED
JX3 = T + 140
box(JX3, 225, 190, 150, "J3", "OLED (I2C)", None)
for num, nm, y in ((2, "VCC", 260), (4, "SDA", 300), (3, "SCL", 340), (1, "GND", 360 - 0)):
    pin("J3", num, JX3, y, -40, 0, nm)
wire((T + 60, 240), (T + 60, 260)); wire((T + 60, 260), (JX3 - 40, 260))
wire((T, 300), (JX3 - 40, 300)); wire((T, 340), (JX3 - 40, 340))
wire((JX3 - 40, 360), (JX3 - 60, 360)); wire((JX3 - 60, 360), (JX3 - 60, 372)); pwr("GND", JX3 - 60, 372)
text(T + 50, 296, "SDA", 10, "middle", "#1b6a32", fam=MONO); text(T + 50, 336, "SCL", 10, "middle", "#1b6a32", fam=MONO)
for i, ln in enumerate(("0.96in SSD1306 or", "1.54in SH1106-class", "(CH1116) module;", "pins GND VCC SCL SDA")):
    text(JX3 + 125, 262 + i * 15, ln, 10, "middle", NOTE)

# activity LED: GP16 -> R5 -> D2 -> GND
resistor("R5", "180", (T + 20, 410), (T + 100, 410), 1, 2); wire((T, 410), (T + 20, 410))
diode("D2", "LED", (T + 100, 410), (T + 180, 410), led=True, label_above=False)
wire((T + 180, 410), (T + 200, 410)); wire((T + 200, 410), (T + 200, 422)); pwr("GND", T + 200, 422)
text(T + 100, 450, "ACT: activity light", 10, "middle", NOTE)

# buttons: each line runs right to its own column, then drops through the switch to GND
cols = {470: (30, "SW4", "RESTART", T + 310), 510: (12, "SW3", "ENTER", T + 240),
        550: (19, "SW2", "?", T + 190), 590: (20, "SW1", "?", T + 120)}
cols[550] = (19, "SW1", "UP", T + 170); cols[590] = (20, "SW2", "DOWN", T + 100)
for y, (num, ref, val, cx) in cols.items():
    wire((T, y), (cx, y)); wire((cx, y), (cx, 640))
    switch(ref, val, (cx, 640), (cx, 710)); pwr("GND", cx, 710)
text(T + 20, 466, "RESTART*", 10, "start", "#1b6a32", fam=MONO)
text(T + 20, 506, "ENTER*", 10, "start", "#1b6a32", fam=MONO)
text(T + 20, 546, "UP*", 10, "start", "#1b6a32", fam=MONO)
text(T + 20, 586, "DOWN*", 10, "start", "#1b6a32", fam=MONO)

# ----------------------------------------------------------------- decoupling
text(1040, 830, "Decoupling", 13, weight="bold")
for i, (ref, val, net, note) in enumerate((("C1", "0.1uF", "+3V3", "at U1 pin 20"),
                                           ("C2", "0.1uF", "+5V", "at U2 pin 14"),
                                           ("C3", "10uF", "+5V", "bulk, by D1"))):
    cx = 1060 + i * 150
    pwr(net, cx, 870); capacitor(ref, val, (cx, 870), (cx, 930)); pwr("GND", cx, 930)
    text(cx, 975, note, 10, "middle", NOTE)

# ----------------------------------------------------------------- notes / title block
notes = ["NOTES",
 "1. J1 pin numbers: Disk II 20-pin connector (Apple dwg 050-0007-01). * = active low. Wires crossing without a dot do not connect.",
 "2. U1 is powered from 3.3V; its inputs tolerate 5V. R1/R2 limit current into U2 if the Pico runs on USB with the Apple off.",
 "3. R3/R4 hold ENABLE* and WRREQ* high (deselected, not writing) when the ribbon is unplugged or the Apple is off.",
 "4. SW1-SW3 use the Pico's internal pull-ups; RUN is pulled up on the Pico. SW4 resets the Pico. Reflash: hold BOOTSEL, tap SW4.",
 "5. D1 lets USB and the Apple's +5V power the Pico at the same time. D2 (GP16) lights while selected or while writes are unsaved."]
for i, s in enumerate(notes):
    text(450, 1040 + i * 20 - 30, s, 13 if i == 0 else 11, weight="bold" if i == 0 else "normal")
tbx, tby = W - 342, H - 104
o.append(f'<rect x="{tbx}" y="{tby}" width="320" height="90" fill="none" stroke="{INK}" stroke-width="1.6"/>')
line(tbx, tby + 30, tbx + 320, tby + 30, w=1); line(tbx, tby + 60, tbx + 320, tby + 60, w=1)
text(tbx + 10, tby + 21, "WiFi Disk II  board rev C", 13, weight="bold")
text(tbx + 10, tby + 51, "Schematic rev 0.4   2026-11-20", 12)
text(tbx + 10, tby + 81, "Barry Hills   sheet 1 of 1", 12)

# ----------------------------------------------------------------- junction dots + crossings
def on_seg(p, s):
    (x1, y1), (x2, y2) = s
    if x1 == x2 == p[0]: return min(y1, y2) < p[1] < max(y1, y2)
    if y1 == y2 == p[1]: return min(x1, x2) < p[0] < max(x1, x2)
    return False
ends = {}
for s in segs:
    for p in s: ends[p] = ends.get(p, 0) + 1
for p in nodes.values(): ends[p] = ends.get(p, 0) + 1
for _, p in power: ends[p] = ends.get(p, 0) + 1
dots = set(p for p, n in ends.items() if n >= 3)
dots |= set(p for p in ends if any(on_seg(p, s) for s in segs))
for x, y in dots:
    o.append(f'<circle cx="{x}" cy="{y}" r="3.6" fill="{INK}"/>')
crossings = 0
for i, a in enumerate(segs):
    for b in segs[i + 1:]:
        (ax1, ay1), (ax2, ay2) = a; (bx1, by1), (bx2, by2) = b
        if ay1 == ay2 and bx1 == bx2:
            h, v = a, b
        elif ax1 == ax2 and by1 == by2:
            h, v = b, a
        else: continue
        (hx1, hy), (hx2, _) = h; (vx, vy1), (_, vy2) = v
        if min(hx1, hx2) < vx < max(hx1, hx2) and min(vy1, vy2) < hy < max(vy1, vy2): crossings += 1

out = sys.argv[1] if len(sys.argv) > 1 else "wifi-disk-ii-schematic-r0.4-traditional.svg"
open(out, "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">\n'
                     + "\n".join(o) + "\n</svg>\n")
print(f"wrote {out}: {len(segs)} wire segments, {len(dots)} junctions, {crossings} crossings")

# ----------------------------------------------------------------- netlist from geometry vs board
if len(sys.argv) > 2:
    par = {}
    def find(a):
        while par.setdefault(a, a) != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    def union(a, b): par[find(a)] = find(b)
    for a, b in segs: union(a, b)
    pts = set(p for s in segs for p in s) | set(nodes.values()) | set(p for _, p in power)
    for p in pts:
        for s in segs:
            if on_seg(p, s): union(p, s[0])
    for net, p in power: union(p, ("NET", net))
    for k, p in nodes.items(): union(("PIN", k), p)
    pads = json.load(open(sys.argv[2]))["pads"]
    brd = {(p["ref"], p["pin"]): p["net"] for p in pads}
    errs = []
    drawn = set(nodes)
    for k in drawn:
        if k not in brd: errs.append(f"{k} drawn but not on the board")
    groups = {}
    for k, net in brd.items():
        if k not in drawn:
            if not net.startswith("NC"):
                errs.append(f"{k[0]}.{k[1]} ({net}) not drawn")
            continue
        groups.setdefault(net, set()).add(find(("PIN", k)))
    owner = {}
    for net, gs in groups.items():
        if net.startswith("NC"):
            continue
        if len(gs) != 1: errs.append(f"net {net} split into {len(gs)} drawn groups")
        for g in gs:
            if g in owner and owner[g] != net: errs.append(f"nets {owner[g]} and {net} shorted in the drawing")
            owner[g] = net
    ncset = set(ncs)
    for k, net in brd.items():
        if net.startswith("NC") and k in drawn:
            g = find(("PIN", k))
            if g in owner: errs.append(f"{k} is NC on the board but drawn on {owner[g]}")
            elif nodes[k] not in ncset: errs.append(f"{k} is NC on the board; drawn open without an x mark")
    for net, p in power:
        g = find(p)
        if owner.get(g) != net: errs.append(f"power symbol {net} at {p} sits on {owner.get(g)}")
    n_cmp = sum(1 for k in brd if k in drawn)
    print(f"board pins compared: {n_cmp} of {len(brd)} "
          f"(not drawn: board NC pins of U3 and switch twin pins 2/3); mismatches: {len(errs)}")
    for e in errs: print("  ", e)
    sys.exit(1 if errs else 0)
