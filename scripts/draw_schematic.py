#!/usr/bin/env python3
"""Generate the VW T3 dashboard schematic (SVG, IEC/GOST-style symbols).

    python3 scripts/draw_schematic.py
    rsvg-convert -w 2700 hardware/schematic.svg -o hardware/schematic.png
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "hardware" / "schematic.svg"

W, H = 2700, 2400
parts: list[str] = []

INK = "#1e293b"
MUTED = "#475569"
RED = "#b91c1c"
ORANGE = "#c2410c"
BLUE = "#1d4ed8"
AMBER = "#a16207"
GREEN = "#15803d"
PURPLE = "#6d28d9"
NC = "#64748b"


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(x, y, s, cls="t", size=12, anchor="start", weight=None, fill=None):
    extra = f' font-weight="{weight}"' if weight else ""
    if fill:
        extra += f' fill="{fill}"'
    parts.append(
        f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" font-size="{size}" '
        f'text-anchor="{anchor}"{extra}>{esc(s)}</text>'
    )


def line(x1, y1, x2, y2, stroke=INK, width=2.0, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    parts.append(
        f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
        f'stroke="{stroke}" stroke-width="{width}" stroke-linecap="round"{d}/>'
    )


def wire(x1, y1, x2, y2, stroke=INK, width=2.0):
    line(x1, y1, x2, y2, stroke, width)


def poly(points, stroke=INK, width=2.0, fill="none", close=False):
    p = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    tag = "polygon" if close else "polyline"
    parts.append(
        f'<{tag} points="{p}" stroke="{stroke}" stroke-width="{width}" '
        f'fill="{fill}" stroke-linejoin="round" stroke-linecap="round"/>'
    )


def rect(x, y, w, h, fill="#ffffff", stroke=INK, sw=2.0, rx=0):
    parts.append(
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
        f'rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
    )


def circle(x, y, r, fill=INK, stroke="none", sw=1.5):
    parts.append(
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{fill}" '
        f'stroke="{stroke}" stroke-width="{sw}"/>'
    )


def dot(x, y, color=INK, r=3.8):
    circle(x, y, r, fill=color)


def card(x, y, w, h, title, subtitle=None):
    rect(x, y, w, h, fill="#ffffff", stroke="#cbd5e1", sw=1.8, rx=14)
    text(x + 18, y + 28, title, cls="h", size=16, weight="700")
    if subtitle:
        text(x + 18, y + 48, subtitle, cls="small", size=11)


def net_tag(x, y, label, color=INK, anchor="start", size=11):
    parts.append(
        f'<rect x="{x - 3:.1f}" y="{y - 3:.1f}" width="6" height="6" fill="{color}"/>'
    )
    dx = 8 if anchor == "start" else -8
    text(x + dx, y + 4, label, cls="net", size=size, anchor=anchor, fill=color,
         weight="600")


def net_text(x, y, label, color=INK, anchor="middle", size=10.5):
    text(x, y, label, cls="net", size=size, anchor=anchor, fill=color,
         weight="600")


def gnd(x, y, label=None, label_side="right", color=INK):
    line(x, y, x, y + 10, color, 2)
    line(x - 10, y + 10, x + 10, y + 10, color, 2.2)
    line(x - 6.5, y + 15, x + 6.5, y + 15, color, 2.2)
    line(x - 3, y + 20, x + 3, y + 20, color, 2.2)
    if label:
        if label_side == "right":
            text(x + 15, y + 17, label, cls="small", size=10, fill=color, weight="600")
        else:
            text(x - 15, y + 17, label, cls="small", size=10, anchor="end",
                 fill=color, weight="600")


def res_h(x1, x2, y, ref, val, labels="above"):
    cx = (x1 + x2) / 2
    w = min(64.0, max(36.0, abs(x2 - x1) - 20))
    l, r = cx - w / 2, cx + w / 2
    wire(x1, y, l, y)
    wire(r, y, x2, y)
    rect(l, y - 9, w, 18, rx=0, sw=2)
    if labels == "above":
        text(cx, y - 15, ref, cls="ref", size=11, anchor="middle")
        text(cx, y + 25, val, cls="val", size=10, anchor="middle")
    else:
        text(cx, y - 15, ref, cls="ref", size=11, anchor="middle")
        text(cx, y - 1, val, cls="val", size=9, anchor="middle")


def res_v(x, y1, y2, ref, val, side="right"):
    cy = (y1 + y2) / 2
    h = min(64.0, max(36.0, abs(y2 - y1) - 20))
    t, b = cy - h / 2, cy + h / 2
    wire(x, y1, x, t)
    wire(x, b, x, y2)
    rect(x - 9, t, 18, h, rx=0, sw=2)
    if side == "right":
        text(x + 15, cy - 4, ref, cls="ref", size=11)
        text(x + 15, cy + 10, val, cls="val", size=10)
    else:
        text(x - 15, cy - 4, ref, cls="ref", size=11, anchor="end")
        text(x - 15, cy + 10, val, cls="val", size=10, anchor="end")


def sensor_v(x, y1, y2, ref, val, side="right"):
    """Variable resistor (temperature / fuel sender) with diagonal arrow."""
    res_v(x, y1, y2, ref, val, side=side)
    yc = (y1 + y2) / 2
    # arrow crossing the body
    line(x - 14, yc + 16, x + 14, yc - 16, width=1.8)
    poly([(x + 14, yc - 16), (x + 5, yc - 14), (x + 10, yc - 8)], fill=INK,
         close=True)


def cap_v(x, y1, y2, ref, val, polar=False, side="right"):
    cy = (y1 + y2) / 2
    gap = 4.0
    wire(x, y1, x, cy - gap)
    wire(x, cy + gap, x, y2)
    line(x - 12, cy - gap, x + 12, cy - gap, width=2.6)
    if polar:
        parts.append(
            f'<path d="M {x - 12:.1f} {cy + gap + 3:.1f} Q {x:.1f} {cy + gap - 1:.1f} '
            f'{x + 12:.1f} {cy + gap + 3:.1f}" fill="none" stroke="{INK}" stroke-width="2.6"/>'
        )
        text(x - 19, cy - gap + 1, "+", cls="ref", size=12, anchor="middle", fill=RED)
    else:
        line(x - 12, cy + gap, x + 12, cy + gap, width=2.6)
    if side == "right":
        text(x + 16, cy - 3, ref, cls="ref", size=11)
        text(x + 16, cy + 12, val, cls="val", size=10)
    else:
        text(x - 16, cy - 3, ref, cls="ref", size=11, anchor="end")
        text(x - 16, cy + 12, val, cls="val", size=10, anchor="end")


def _diode_bar(cx, cy, vertical, kind, cathode_dir):
    if vertical:
        by = cy + 9 * cathode_dir
        line(cx - 9, by, cx + 9, by, width=2.5)
        if kind == "zener":
            line(cx - 9, by, cx - 13, by - 4 * cathode_dir, width=2.2)
            line(cx + 9, by, cx + 13, by + 4 * cathode_dir, width=2.2)
        elif kind == "schottky":
            line(cx - 9, by, cx - 9, by - 5 * cathode_dir, width=2.2)
            line(cx + 9, by, cx + 9, by + 5 * cathode_dir, width=2.2)
    else:
        bx = cx + 9 * cathode_dir
        line(bx, cy - 9, bx, cy + 9, width=2.5)
        if kind == "zener":
            line(bx, cy - 9, bx + 4 * cathode_dir, cy - 13, width=2.2)
            line(bx, cy + 9, bx - 4 * cathode_dir, cy + 13, width=2.2)
        elif kind == "schottky":
            line(bx, cy - 9, bx + 5 * cathode_dir, cy - 9, width=2.2)
            line(bx, cy + 9, bx - 5 * cathode_dir, cy + 9, width=2.2)


def diode_h(x1, x2, y, ref, val, kind="diode", reverse=False):
    cx = (x1 + x2) / 2
    d = -1 if reverse else 1
    base_x = cx - 9 * d
    tip_x = cx + 8 * d
    wire(x1, y, base_x, y)
    wire(cx + 9 * d, y, x2, y)
    poly([(base_x, y - 9), (base_x, y + 9), (tip_x, y)], fill=INK, close=True)
    _diode_bar(cx, y, vertical=False, kind=kind, cathode_dir=d)
    text(cx, y - 17, ref, cls="ref", size=11, anchor="middle")
    text(cx, y + 27, val, cls="val", size=10, anchor="middle")


def diode_v(x, y1, y2, ref, val, kind="diode", anode_top=True, label_side="right"):
    cy = (y1 + y2) / 2
    d = 1 if anode_top else -1
    base_y = cy - 9 * d
    tip_y = cy + 8 * d
    wire(x, y1, x, base_y)
    wire(x, cy + 9 * d, x, y2)
    poly([(x - 9, base_y), (x + 9, base_y), (x, tip_y)], fill=INK, close=True)
    _diode_bar(x, cy, vertical=True, kind=kind, cathode_dir=d)
    if label_side == "right":
        text(x + 15, cy - 3, ref, cls="ref", size=11)
        text(x + 15, cy + 12, val, cls="val", size=10)
    else:
        text(x - 15, cy - 3, ref, cls="ref", size=11, anchor="end")
        text(x - 15, cy + 12, val, cls="val", size=10, anchor="end")


def led_v(x, y1, y2, ref, val):
    """LED diode, anode top, cathode bottom, arrows toward the transistor (right)."""
    cy = (y1 + y2) / 2
    wire(x, y1, x, cy - 9)
    wire(x, cy + 9, x, y2)
    poly([(x - 9, cy - 8), (x + 9, cy - 8), (x, cy + 8)], fill=INK, close=True)
    line(x - 9, cy + 8, x + 9, cy + 9, width=2.5)
    for dy in (-5, 4):
        x0, y0 = x + 14, cy + dy
        x1, y1a = x + 30, cy + dy - 3
        line(x0, y0, x1, y1a, width=1.8)
        poly([(x1, y1a), (x1 - 6, y1a + 1), (x1 - 2, y1a + 6)], fill=INK, close=True)
    text(x - 14, cy - 2, ref, cls="ref", size=10, anchor="end")
    text(x - 14, cy + 12, val, cls="val", size=9, anchor="end")


def fuse_h(x1, x2, y, ref, val):
    cx = (x1 + x2) / 2
    l, r = cx - 28, cx + 28
    wire(x1, y, l, y)
    wire(r, y, x2, y)
    rect(l, y - 9, 56, 18, rx=0, sw=2)
    line(l, y, r, y, width=1.6)
    text(cx, y - 16, ref, cls="ref", size=11, anchor="middle")
    text(cx, y + 27, val, cls="val", size=10, anchor="middle")


def npn(cx, cy, r=32, ref="Q", val=""):
    """Standard NPN in circle; returns base, collector, emitter points."""
    circle(cx, cy, r, fill="#ffffff", stroke=INK, sw=2.2)
    bx = cx - 10
    line(bx, cy - 15, bx, cy + 15, width=2.8)
    wire(cx - r - 16, cy, bx, cy)
    # collector up-right
    line(bx, cy - 7, cx + 14, cy - 26, width=2.6)
    line(cx + 14, cy - 26, cx + 14, cy - r - 14, width=2.6)
    # emitter down-right with arrow
    line(bx, cy + 7, cx + 14, cy + 26, width=2.6)
    line(cx + 14, cy + 26, cx + 14, cy + r + 14, width=2.6)
    poly([(cx + 14, cy + 26), (cx + 4, cy + 21), (cx + 11, cy + 13)],
         fill=INK, close=True)
    text(cx + r + 8, cy - 14, ref, cls="ref", size=12)
    text(cx + r + 8, cy + 4, val, cls="val", size=10)
    return (bx - 16, cy), (cx + 14, cy - r - 14), (cx + 14, cy + r + 14)


def phototransistor(cx, cy, r=32):
    """NPN phototransistor: base bar, collector up, emitter down, light arrows."""
    circle(cx, cy, r, fill="#ffffff", stroke=INK, sw=2.2)
    bx = cx - 12
    line(bx, cy - 15, bx, cy + 15, width=2.8)
    line(bx, cy - 7, cx - 2, cy - 17, width=2.5)
    line(cx - 2, cy - 17, cx - 2, cy - r - 16, width=2.5)
    line(bx, cy + 7, cx - 2, cy + 17, width=2.5)
    line(cx - 2, cy + 17, cx - 2, cy + r + 16, width=2.5)
    poly([(cx - 2, cy + 17), (cx - 12, cy + 12), (cx - 5, cy + 5)],
         fill=INK, close=True)
    # light arrows into base
    for dy in (-8, 6):
        line(cx - 43, cy + dy, cx - 27, cy + dy + 4, width=1.7)
        poly([(cx - 27, cy + dy + 4), (cx - 34, cy + dy + 3),
              (cx - 32, cy + dy + 10)], fill=INK, close=True)
    return (cx - 2, cy - r - 16), (cx - 2, cy + r + 16)


def pin_block(x, y, w, title, pins, pin_step=30):
    h = 44 + len(pins) * pin_step
    rect(x, y, w, h, rx=4, sw=2.2)
    text(x + 10, y + 20, title, cls="ref", size=11, weight="700")
    for i, (num, label, net, color) in enumerate(pins):
        py = y + 42 + i * pin_step
        text(x + 10, py + 4, f"{num}  {label}", cls="pin", size=10)
        line(x + w, py, x + w + 28, py, color, 2)
        circle(x + w + 28, py, 3.2, fill=color)
        net_tag(x + w + 32, py, net, color, anchor="start", size=10)
    return y + h


def pin_block_left(x, y, w, title, pins, pin_step=30):
    """Pins on the left edge, flags to the left (for modules at right edge)."""
    h = 44 + len(pins) * pin_step
    rect(x, y, w, h, rx=4, sw=2.2)
    text(x + 10, y + 20, title, cls="ref", size=11, weight="700")
    for i, (num, label, net, color) in enumerate(pins):
        py = y + 42 + i * pin_step
        text(x + w - 10, py + 4, f"{label} {num}".strip(), cls="pin", size=10, anchor="end")
        line(x - 30, py, x, py, color, 2)
        circle(x - 30, py, 3.2, fill=color)
        net_tag(x - 34, py, net, color, anchor="end", size=10)
    return y + h


# ================================================================ background/frame
parts.append(f'<rect x="0" y="0" width="{W}" height="{H}" fill="#f8fafc"/>')
text(40, 48, "VW T3 Dashboard — принципиальная электрическая схема", size=30, weight="700")
text(40, 77,
     "Waveshare ESP32-S3-Touch-LCD-7 · двигатель 1.6 D/TD · IEC/GOST-обозначения · лист 1/1 · rev 3",
     cls="sub", size=13)
text(2660, 77, "12 В — только через предохранитель и оптроны; логика/I²C — 3,3 В",
     cls="note", size=12, anchor="end", fill=RED)

# ================================================================ POWER
card(40, 100, 940, 570, "Питание: 12 В автомобиля → 5 В",
     "J_PWR → F1 (2 А) → D1 (1N5822) → U6 (MP1584EN) → +5V")
# J_PWR
rect(75, 195, 58, 95, rx=4, sw=2.2)
text(104, 186, "J_PWR", cls="ref", size=12, anchor="middle")
text(104, 228, "1", cls="pin", size=11, anchor="middle")
text(104, 273, "2", cls="pin", size=11, anchor="middle")
net_text(104, 246, "+12V_CAR", RED, size=10)
wire(133, 225, 175, 225)
text(190, 216, "+12V_CAR", cls="net", size=10, fill=RED, weight="600")
# fuse
fuse_h(230, 340, 225, "F1", "2 A")
wire(340, 225, 360, 225)
# D1 Schottky series: anode left, cathode right
diode_h(360, 460, 225, "D1", "1N5822", kind="schottky")
dot(460, 225)
text(535, 214, "+12V_F", cls="net", size=11, fill=RED, weight="600", anchor="middle")
# +12V_F rail to U6 IN+ and branches
wire(460, 225, 590, 225)
wire(590, 225, 590, 300)
wire(590, 300, 610, 300)
# D2 TVS across +12V_F / GND_CAR: cathode top (anode_top=False)
wire(470, 225, 470, 250)
diode_v(470, 250, 340, "D2", "SMBJ15A", kind="zener", anode_top=False, label_side="left")
wire(470, 340, 470, 470)
# C1 bulk
wire(540, 225, 540, 270)
cap_v(540, 270, 350, "C1", "470 µF / 25 V", polar=True, side="right")
wire(540, 350, 540, 470)
# U6 module
rect(630, 250, 130, 130, rx=6, sw=2.2)
text(695, 278, "U6", cls="ref", size=14, anchor="middle", weight="700")
text(695, 298, "MP1584EN", cls="h", size=11, anchor="middle", weight="600")
text(695, 318, "12 В → 5 В, 3 А", cls="small", size=10, anchor="middle")
text(695, 337, "неизолированный", cls="small", size=9, anchor="middle")
# U6 pins
text(642, 304, "IN+", cls="pin", size=10)
text(642, 364, "IN−", cls="pin", size=10)
text(748, 304, "OUT+", cls="pin", size=10, anchor="end")
text(748, 364, "OUT−", cls="pin", size=10, anchor="end")
# J_PWR.2 to GND_CAR bus
wire(133, 270, 160, 270)
wire(160, 270, 160, 470)
net_text(160, 250, "GND_CAR", INK, size=9.5)
dot(160, 470)
# GND_CAR / GND star bus
wire(160, 470, 900, 470)
dot(470, 470)
dot(540, 470)
# U6 IN- down to bus
wire(610, 355, 570, 355)
wire(570, 355, 570, 470)
dot(570, 470)
# star point at U6.OUT- (760,355 -> 760,470)
wire(760, 355, 760, 470)
dot(760, 470)
# +5V rail from OUT+ (760,300) to right, C2/C3 to bus
wire(760, 300, 920, 300)
net_tag(920, 300, "+5V", RED, size=11)
# C2
wire(830, 300, 830, 330)
cap_v(830, 330, 410, "C2", "100 µF / 10 V", polar=True, side="right")
wire(830, 410, 830, 470)
dot(830, 300)
dot(830, 470)
# C3
wire(895, 300, 895, 330)
cap_v(895, 330, 410, "C3", "100 nF", side="right")
wire(895, 410, 895, 470)
dot(895, 470)
# ground symbol on bus
gnd(400, 470, "GND_CAR = GND (звезда у U6.OUT−)", label_side="right")
# notes
note_y = 520
text(70, note_y, "D1 — Schottky, защита от переполюсовки (анод слева, катод справа).", cls="small", size=10.5, fill=MUTED)
text(70, note_y + 22, "D2 — TVS: катод к +12V_F, анод к GND_CAR (в норме закрыт; при выбросе ограничивает +12V_F).", cls="small", size=10.5, fill=MUTED)
text(70, note_y + 44, "C1, C2 — электролитические: «+» к плюсовой шине; C3 — керамика 100 нФ у U6.", cls="small", size=10.5, fill=MUTED)
text(70, note_y + 66, "GND_CAR и GND соединяются только в одной точке (звезда) у U6.OUT−.", cls="small", size=10.5, fill=MUTED)
text(70, note_y + 88, "R1 (делитель АКБ) питать от +12V_CAR до D1 — иначе теряется падение на D1.", cls="small", size=10.5, fill=GREEN, weight="600")

# ================================================================ U1 BOARD
card(1010, 100, 680, 570, "U1 — Waveshare ESP32-S3-Touch-LCD-7",
     "800×480 RGB · GT911 (0x5D/0x14) · CH422G (0x24) · ESP32-S3-R8")
rect(1040, 160, 620, 380, rx=10, sw=2.0, fill="#fbfdff")
text(1060, 190, "U1  ESP32-S3-Touch-LCD-7", cls="ref", size=13, weight="700")
# J_PWR_IN
pin_block(1065, 210, 200, "J_PWR_IN (5V)", [
    ("1", "+5V", "+5V", RED),
    ("2", "GND", "GND", INK),
], pin_step=30)
# J1 I2C
pin_block(1065, 330, 200, "J1  I²C", [
    ("1", "3V3", "+3V3", ORANGE),
    ("2", "GND", "GND", INK),
    ("3", "SDA/GPIO8", "SDA", BLUE),
    ("4", "SCL/GPIO9", "SCL", AMBER),
], pin_step=28)
# J3 UART2 GPS right column
pin_block(1390, 210, 210, "J3  UART2 / GPS", [
    ("1", "3V3", "+3V3", ORANGE),
    ("2", "GND", "GND", INK),
    ("3", "TX/GPIO43", "GPIO43_TX", PURPLE),
    ("4", "RX/GPIO44", "GPIO44_RX", PURPLE),
], pin_step=28)
# J2 SENSOR right column below
pin_block(1390, 385, 210, "J2  SENSOR", [
    ("1", "3V3", "+3V3", ORANGE),
    ("2", "GND", "GND", INK),
    ("3", "ADC/GPIO6", "GPIO6", GREEN),
], pin_step=28)
text(1660, 578, "I²C: GT911 + CH422G; свободны 0x48 (ADS1115) и 0x58 (AW9523B).", cls="small", size=10, fill=MUTED, anchor="end")
text(1660, 598, "I²C level jumper — 3.3 В. GPIO15/16 RS485; 19/20 CAN/USB; 11/12/13 TF.", cls="small", size=10, fill=MUTED, anchor="end")
text(1660, 618, "GPIO6 — резерв ABS (0..3.1 В). UART switch → UART2; лог USB CDC.", cls="small", size=10, fill=RED, anchor="end", weight="600")
text(1660, 638, "5 В — только на U1; 3.3 В на 5 В не подавать.", cls="small", size=10, fill=RED, anchor="end", weight="600")

# ================================================================ U2 ADS1115 + analog
card(1720, 100, 940, 570, "U2 — ADS1115 (0x48) и входные цепи датчиков",
     "A0 — АКБ · A1 — температура/CHT · A2 — топливо · A3 — RPM (LM2917)")
# analog subblock
rect(1745, 160, 345, 490, rx=8, stroke="#cbd5e1", sw=1.5, fill="#fcfdff")
text(1760, 183, "Делители / RC-фильтры", cls="ref", size=11, weight="700")

# --- Battery row (y=220)
by = 220
net_text(1758, by + 4, "+12V_CAR", RED, size=9.5, anchor="start")
wire(1790, by, 1800, by)
res_h(1800, 1880, by, "R1", "100k")
dot(1880, by)
net_text(1880, by - 17, "A0_DIV", GREEN, size=9)
res_v(1880, by, by + 75, "R2", "22k", side="right")
gnd(1880, by + 75, "GND_CAR", label_side="left")
wire(1880, by, 1950, by)
res_h(1950, 2030, by, "R3", "1k")
dot(2030, by)
net_text(2030, by - 17, "A0_BAT", GREEN, size=9)
wire(2030, by, 2070, by)
wire(2030, by, 2030, by + 35)
cap_v(2030, by + 35, by + 105, "C4", "100nF", side="left")
gnd(2030, by + 105, None)
diode_v(2070, by + 35, by + 105, "D3", "3.3V", kind="zener", anode_top=False, label_side="right")
wire(2070, by, 2070, by + 35)
gnd(2070, by + 105, None)
# Coolant row (y=385)
cy = 385
net_text(1758, cy + 4, "+3V3", ORANGE, size=9.5, anchor="start")
wire(1790, cy, 1800, cy)
res_h(1800, 1880, cy, "R4", "2.2k")
dot(1880, cy)
net_text(1880, cy - 17, "A1_DIV", GREEN, size=9)
sensor_v(1880, cy, cy + 95, "S1", "t°C", side="left")
gnd(1880, cy + 95, "GND_CAR", label_side="left")
wire(1880, cy, 1950, cy)
res_h(1950, 2030, cy, "R5", "1k")
dot(2030, cy)
net_text(2030, cy - 17, "A1_COOL", GREEN, size=9)
wire(2030, cy, 2030, cy + 35)
cap_v(2030, cy + 35, cy + 105, "C5", "100nF", side="left")
gnd(2030, cy + 105, None)
# Fuel row (y=540)
fy = 540
net_text(1758, fy + 4, "+3V3", ORANGE, size=9.5, anchor="start")
wire(1790, fy, 1800, fy)
res_h(1800, 1880, fy, "R6", "150")
dot(1880, fy)
net_text(1880, fy - 17, "A2_DIV", GREEN, size=9)
sensor_v(1880, fy, fy + 75, "S2", "топливо", side="left")
gnd(1880, fy + 75, "GND_CAR", label_side="left")
wire(1880, fy, 1950, fy)
res_h(1950, 2030, fy, "R7", "1k")
dot(2030, fy)
net_text(2030, fy - 17, "A2_FUEL", GREEN, size=9)
wire(2030, fy, 2030, fy + 22)
cap_v(2030, fy + 22, fy + 78, "C6", "100nF", side="left")
gnd(2030, fy + 78, None)

# U2 module box
ux, uy, uw, uh = 2220, 180, 310, 280
rect(ux, uy, uw, uh, rx=6, sw=2.2)
text(ux + 12, uy + 24, "U2", cls="ref", size=14, weight="700")
text(ux + 12, uy + 42, "ADS1115", cls="h", size=11, weight="600")
left_pins = [
    ("VDD", "+3V3", ORANGE), ("GND", "GND", INK), ("SDA", "SDA", BLUE),
    ("SCL", "SCL", AMBER), ("ADDR", "GND", INK), ("ALRT", "NC", NC),
]
for i, (name, net, col) in enumerate(left_pins):
    py = uy + 70 + i * 36
    line(ux - 30, py, ux, py, col, 2)
    circle(ux - 30, py, 3.2, fill=col)
    text(ux + 8, py + 4, name, cls="pin", size=10)
    net_tag(ux - 34, py, net, col, anchor="end", size=10)
right_pins = [
    ("A0", "АКБ", "A0_BAT", GREEN), ("A1", "T°", "A1_COOL", GREEN),
    ("A2", "топливо", "A2_FUEL", GREEN), ("A3", "RPM", "A3_RPM", GREEN),
]
for i, (name, desc, net, col) in enumerate(right_pins):
    py = uy + 70 + i * 42
    line(ux + uw, py, ux + uw + 30, py, col, 2)
    circle(ux + uw + 30, py, 3.2, fill=col)
    text(ux + uw - 8, py + 4, f"{name} ({desc})", cls="pin", size=10, anchor="end")
    net_tag(ux + uw + 34, py, net, col, anchor="start", size=10)
# notes under module
text(2175, 520, "ADDR=GND → 0x48; ALRT=NC.", cls="small", size=10, fill=MUTED)
text(2175, 542, "GAIN_ONE ±4.096 В, 128 SPS, single-ended.", cls="small", size=10, fill=MUTED)
text(2175, 564, "VDD только 3.3 В; A0..A3 не выше VDD+0.3 В.", cls="small", size=10, fill=MUTED)
text(2175, 586, "D3/D5: катод к сигналу, анод к GND.", cls="small", size=10, fill=MUTED)
text(2175, 608, "C4/C5/C6 — 100 нФ у входов ADS1115.", cls="small", size=10, fill=MUTED)

# ================================================================ U4 RPM
card(40, 700, 860, 720, "U4 — LM2917N-8: W-терминал → 0..3.3 В (RPM)",
     "F/V преобразователь; питание V+ через R11 470 Ω от +12V_F")
ux, uy, uw, uh = 310, 790, 260, 230
rect(ux, uy, uw, uh, rx=6, sw=2.2)
text(ux + 12, uy + 24, "U4", cls="ref", size=14, weight="700")
text(ux + 12, uy + 42, "LM2917N-8", cls="h", size=11, weight="600")
u4_left = [("1", "TACH+", "W_IN", RED), ("2", "CP1", "CP1", GREEN),
           ("3", "CP2", "CP2", GREEN), ("4", "EMIT", "RPM_OUT", GREEN)]
u4_right = [("8", "GND", "GND", INK), ("7", "IN−", "RPM_OUT", GREEN),
            ("6", "V+", "V_FV", RED), ("5", "COL", "V_FV", RED)]
for i, (pin, name, net, col) in enumerate(u4_left):
    py = uy + 78 + i * 46
    line(ux - 30, py, ux, py, col, 2)
    circle(ux - 30, py, 3.2, fill=col)
    text(ux + 8, py + 4, f"{pin} {name}", cls="pin", size=10)
    net_tag(ux - 34, py, net, col, anchor="end", size=10)
for i, (pin, name, net, col) in enumerate(u4_right):
    py = uy + 78 + i * 46
    line(ux + uw, py, ux + uw + 30, py, col, 2)
    circle(ux + uw + 30, py, 3.2, fill=col)
    text(ux + uw - 8, py + 4, f"{name} {pin}", cls="pin", size=10, anchor="end")
    net_tag(ux + uw + 34, py, net, col, anchor="start", size=10)

# Row 1: V_FV supply + R10 load (y=1075)
vy = 1075
net_text(70, vy - 18, "+12V_F", RED, anchor="start", size=10)
wire(70, vy, 110, vy)
res_h(110, 230, vy, "R11", "470Ω/1W", labels="compact")
dot(280, vy)
wire(230, vy, 280, vy)
net_text(280, vy - 18, "V_FV", RED, size=9.5)
wire(280, vy, 360, vy)
cap_v(360, vy, vy + 80, "C10", "10µF/16V", polar=True, side="right")
gnd(360, vy + 80, None)
wire(360, vy, 470, vy)
dot(360, vy)
dot(470, vy)
cap_v(470, vy, vy + 80, "C11", "100nF", side="right")
gnd(470, vy + 80, None)
net_text(640, vy - 18, "RPM_OUT", GREEN, anchor="start", size=10)
wire(640, vy, 680, vy)
res_v(680, vy, vy + 75, "R10", "10k", side="right")
gnd(680, vy + 75, None)

# Row 2: W input network, CP1, CP2 (y=1200)
wy = 1200
net_text(70, wy - 18, "W_TERM", RED, anchor="start", size=10)
wire(70, wy, 110, wy)
res_h(110, 220, wy, "R8", "10k", labels="compact")
dot(250, wy)
wire(220, wy, 250, wy)
net_text(250, wy - 18, "W_IN", RED, size=9.5)
wire(250, wy, 390, wy)
dot(310, wy)
cap_v(310, wy, wy + 85, "C7", "10nF", side="left")
gnd(310, wy + 85, "GND_CAR", label_side="left")
wire(390, wy, 390, wy + 8)
diode_v(390, wy + 8, wy + 85, "D4", "18V", kind="zener", anode_top=False, label_side="right")
gnd(390, wy + 85, None)
# CP1
net_text(520, wy - 18, "CP1", GREEN, anchor="start", size=10)
wire(520, wy, 570, wy)
cap_v(570, wy, wy + 85, "C8", "3.3nF", side="right")
gnd(570, wy + 85, None)
# CP2
net_text(680, wy - 18, "CP2", GREEN, anchor="start", size=10)
wire(680, wy, 820, wy)
dot(720, wy)
res_v(720, wy, wy + 85, "R9", "100k", side="left")
gnd(720, wy + 85, None)
cap_v(820, wy, wy + 85, "C9", "1µF", side="right")
gnd(820, wy + 85, None)

# Row 3: RPM_OUT -> R12/C12/D5 -> A3_RPM (y=1330)
ry = 1330
net_text(70, ry - 18, "RPM_OUT", GREEN, anchor="start", size=10)
wire(70, ry, 110, ry)
res_h(110, 220, ry, "R12", "1k", labels="compact")
dot(250, ry)
wire(220, ry, 250, ry)
net_text(250, ry - 18, "A3_RPM", GREEN, size=9.5)
wire(250, ry, 360, ry)
dot(300, ry)
cap_v(300, ry, ry + 75, "C12", "100nF", side="left")
gnd(300, ry + 75, None)
wire(360, ry, 360, ry + 8)
diode_v(360, ry + 8, ry + 75, "D5", "3.3V", kind="zener", anode_top=False, label_side="right")
gnd(360, ry + 75, None)
text(450, ry - 4, "Катоды D4/D5 — к сигналу, аноды — к GND_CAR.", cls="small", size=10, fill=MUTED)
text(450, ry + 16, "R12/C12/D5 — непосредственно у входа A3 ADS1115.", cls="small", size=10, fill=MUTED)
text(450, ry + 36, "V+ LM2917: R11 470Ω 1W; V+ ≈ 7.56 В (внутренний стабилитрон).", cls="small", size=10, fill=MUTED)

# ================================================================ U5 ABS
card(920, 700, 650, 720, "U5 — LM1815N (резерв ABS)",
     "адаптивный усилитель индуктивного датчика; выход 3.3 В → GPIO6")
ux, uy, uw, uh = 1000, 790, 280, 320
rect(ux, uy, uw, uh, rx=6, sw=2.2)
text(ux + 12, uy + 24, "U5", cls="ref", size=14, weight="700")
text(ux + 12, uy + 42, "LM1815N", cls="h", size=11, weight="600")
u5_left = [("1", "NC", "NC", NC), ("2", "GND", "GND", INK),
           ("3", "VIN", "ABS_IN", RED), ("4", "NC", "NC", NC),
           ("5", "MODE", "GND", INK), ("6", "NC", "NC", NC),
           ("7", "PEAK", "PEAK", GREEN)]
u5_right = [("14", "RC", "RC", GREEN), ("13", "NC", "NC", NC),
            ("12", "REF", "REF", GREEN), ("11", "SEL", "GND", INK),
            ("10", "OUT", "ABS_OUT", GREEN), ("9", "TIMING", "GND", INK),
            ("8", "VCC", "+3V3", ORANGE)]
for side, pins in (("L", u5_left), ("R", u5_right)):
    for i, (pin, name, net, col) in enumerate(pins):
        py = uy + 72 + i * 34
        if side == "L":
            line(ux - 30, py, ux, py, col, 2)
            circle(ux - 30, py, 3.2, fill=col)
            text(ux + 8, py + 4, f"{pin} {name}", cls="pin", size=9.5)
            net_tag(ux - 34, py, net, col, anchor="end", size=9.5)
        else:
            line(ux + uw, py, ux + uw + 30, py, col, 2)
            circle(ux + uw + 30, py, 3.2, fill=col)
            text(ux + uw - 8, py + 4, f"{name} {pin}", cls="pin", size=9.5, anchor="end")
            net_tag(ux + uw + 34, py, net, col, anchor="start", size=9.5)

# Row A (y=1150): ABS input, PEAK, REF
ay = 1135
net_text(945, ay - 18, "ABS+", RED, anchor="start", size=10)
wire(945, ay, 985, ay)
res_h(985, 1075, ay, "R13", "18k", labels="compact")
dot(1100, ay)
wire(1075, ay, 1100, ay)
net_text(1100, ay - 18, "ABS_IN", RED, size=9.5)
wire(1100, ay, 1150, ay)
cap_v(1150, ay, ay + 70, "C13", "100pF", side="right")
gnd(1150, ay + 70, None)
text(945, ay + 42, "ABS− → GND_CAR", cls="small", size=9, fill=INK, weight="600")
# PEAK
net_text(1240, ay - 18, "PEAK", GREEN, anchor="start", size=10)
wire(1240, ay, 1300, ay)
dot(1300, ay)
res_v(1300, ay, ay + 70, "R14", "1.6M", side="left")
gnd(1300, ay + 70, None)
cap_v(1370, ay, ay + 70, "C14", "0.33µF", side="right")
wire(1300, ay, 1370, ay)
gnd(1370, ay + 70, None)
# REF
net_text(1450, ay - 18, "REF", GREEN, anchor="start", size=10)
wire(1450, ay, 1480, ay)
res_v(1480, ay, ay + 70, "R16", "5.6k", side="right")
gnd(1480, ay + 70, None)

# Row B (y=1295): RC, ABS_OUT -> GPIO6
by2 = 1265
net_text(945, by2 - 18, "RC", GREEN, anchor="start", size=10)
wire(945, by2, 1000, by2)
dot(1000, by2)
res_v(1000, by2, by2 + 75, "R15", "150k", side="left")
wire(1000, by2 + 75, 1000, by2 + 90)
net_text(1000, by2 + 104, "+3V3", ORANGE, anchor="middle", size=9)
cap_v(1080, by2, by2 + 75, "C15", "1nF", side="right")
wire(1000, by2, 1080, by2)
gnd(1080, by2 + 75, None)
# output chain
net_text(1170, by2 - 18, "ABS_OUT", GREEN, anchor="start", size=10)
wire(1170, by2, 1210, by2)
res_h(1210, 1300, by2, "R17", "1k", labels="compact")
dot(1320, by2)
wire(1300, by2, 1320, by2)
net_text(1320, by2 - 18, "GPIO6", GREEN, size=9.5)
wire(1320, by2, 1400, by2)
cap_v(1360, by2, by2 + 75, "C16", "100nF", side="left")
wire(1320, by2, 1360, by2)
dot(1360, by2)
gnd(1360, by2 + 75, None)
diode_v(1400, by2, by2 + 75, "D6", "3.3V", kind="zener", anode_top=False, label_side="right")
gnd(1400, by2 + 75, None)
# notes
text(940, 1390, "Mode 3: MODE=GND, SEL=GND, TIMING=GND. ABS+ через R13; ABS− на GND_CAR.", cls="small", size=10, fill=MUTED)
text(940, 1408, "Катод D6 — к GPIO6, анод — к GND (защита входа ESP32).", cls="small", size=10, fill=MUTED)

# ================================================================ GPS
card(1590, 700, 440, 700, "J4 — NEO-6M GPS",
     "3.3 В · 9600 8N1 · UART2 · TX/RX перекрёстно")
pin_block(1620, 790, 190, "J4  NEO-6M", [
    ("1", "VCC", "+3V3", ORANGE),
    ("2", "GND", "GND", INK),
    ("3", "TX", "GPIO44_RX", PURPLE),
    ("4", "RX", "GPIO43_TX", PURPLE),
], pin_step=34)
text(1615, 1010, "Перекрёстно:", cls="ref", size=11, weight="600")
text(1615, 1034, "TX GPS → RX ESP (GPIO44)", cls="small", size=10, fill=PURPLE, weight="600")
text(1615, 1054, "RX GPS ← TX ESP (GPIO43, опц.)", cls="small", size=10, fill=PURPLE)
text(1615, 1090, "Переключатель UART на U1:", cls="ref", size=11, weight="600")
text(1615, 1112, "положение UART2 — иначе GPS", cls="small", size=10, fill=RED, weight="600")
text(1615, 1130, "подключён к CH343 и не видит ESP32.", cls="small", size=10, fill=RED)
text(1615, 1166, "Проверка: команда 'gps' в USB CDC.", cls="small", size=10, fill=MUTED)
text(1615, 1186, "chars=0 → питание/переключатель/провода/3.3 В;", cls="small", size=10, fill=MUTED)
text(1615, 1204, "chars>0, fix=0 → антенна/открытое небо.", cls="small", size=10, fill=MUTED)
text(1615, 1228, "TX/RX — 3.3 В логика; VCC только 3.3 В.", cls="small", size=10, fill=MUTED)

# ================================================================ BUZZER
card(2050, 700, 650, 700, "BZ1 — зуммер (опционально)",
     "P1_7 AW9523B → R18 → NPN 2N2222 → активный зуммер 5 В")
# P1_7 -> R18 -> base node
net_text(2090, 942, "P1_7", BLUE, anchor="start", size=10.5)
wire(2090, 960, 2130, 960)
res_h(2130, 2250, 960, "R18", "1k")
wire(2250, 960, 2300, 960)
dot(2300, 960)
# R19 base-emitter pulldown
wire(2300, 960, 2300, 1000)
res_v(2300, 1000, 1075, "R19", "10k", side="left")
gnd(2300, 1075, None)
# Q2 NPN
base_pt, col_pt, emit_pt = npn(2440, 960, 32, "Q2", "2N2222")
wire(2300, 960, base_pt[0], 960)
# collector to buzzer
wire(col_pt[0], col_pt[1], col_pt[0], 900)
wire(col_pt[0], 900, 2454, 900)
wire(2454, 900, 2454, 860)
# emitter to GND
wire(emit_pt[0], emit_pt[1], emit_pt[0], 1020)
gnd(emit_pt[0], 1020, None)
# BZ1 box (collector side at bottom, +5V top)
rect(2389, 800, 130, 60, rx=6, sw=2.0)
text(2454, 823, "BZ1", cls="ref", size=12, anchor="middle")
text(2454, 842, "5 В активный", cls="val", size=9, anchor="middle")
wire(2454, 800, 2454, 775)
net_text(2454, 770, "+5V", RED, anchor="middle", size=10.5)
# D7 flyback across BZ1: cathode top (+5V), anode bottom (collector)
wire(2454, 785, 2570, 785)
dot(2454, 785)
wire(2570, 785, 2570, 800)
diode_v(2570, 800, 900, "D7", "1N4148", kind="diode", anode_top=False, label_side="right")
wire(2570, 900, 2470, 900)
wire(2454, 900, 2570, 900)
# notes
text(2090, 1150, "R19 — 10 кОм база-эмиттер: не даёт открыться Q2", cls="small", size=10.5, fill=MUTED)
text(2090, 1170, "при сбросе/инициализации AW9523B.", cls="small", size=10.5, fill=MUTED)
text(2090, 1200, "D7 — обратный диод катушки/зуммера:", cls="small", size=10.5, fill=MUTED)
text(2090, 1220, "катод к +5 В, анод к коллектору Q2.", cls="small", size=10.5, fill=MUTED)
text(2090, 1250, "P1_7 — push-pull выход AW9523B (активный уровень 1).", cls="small", size=10.5, fill=MUTED)
text(2090, 1270, "BZ1 — активный зуммер 5 В (со встроенным генератором).", cls="small", size=10.5, fill=MUTED)
text(2090, 1300, "Пьезо-зуммер пассивного типа не подойдёт без генератора.", cls="small", size=10.5, fill=MUTED)

# ================================================================ AW9523B
card(40, 1430, 1000, 910, "U3 — AW9523B (0x58): оптроны и зуммер",
     "16 I/O: P0_0..P0_7 + P1_0..P1_7 · питание 3.3 В · внешние 10k pull-up на входах")
ux, uy, uw, uh = 100, 1530, 440, 720
rect(ux, uy, uw, uh, rx=6, sw=2.2)
text(ux + 12, uy + 24, "U3", cls="ref", size=14, weight="700")
text(ux + 12, uy + 42, "AW9523B", cls="h", size=11, weight="600")
aw_left = [("1", "VDD", "+3V3", ORANGE), ("2", "GND", "GND", INK),
           ("3", "SDA", "SDA", BLUE), ("4", "SCL", "SCL", AMBER),
           ("5", "AD0", "GND", INK), ("6", "AD1", "GND", INK),
           ("7", "RST", "+3V3", ORANGE), ("8", "INT", "NC", NC)]
for i, (pin, name, net, col) in enumerate(aw_left):
    py = uy + 78 + i * 82
    line(ux - 30, py, ux, py, col, 2)
    circle(ux - 30, py, 3.2, fill=col)
    text(ux + 8, py + 4, f"{pin} {name}", cls="pin", size=10)
    net_tag(ux - 34, py, net, col, anchor="end", size=10)
right = [f"P0_{i}" for i in range(8)] + [f"P1_{i}" for i in range(8)]
for i, name in enumerate(right):
    py = uy + 66 + i * 41
    col = BLUE if name == "P1_7" else GREEN
    line(ux + uw, py, ux + uw + 30, py, col, 2)
    circle(ux + uw + 30, py, 3.2, fill=col)
    text(ux + uw - 8, py + 4, name, cls="pin", size=10, anchor="end")
    net_tag(ux + uw + 34, py, name, col, anchor="start", size=9.5)
# notes right
text(650, 1570, "AD0=AD1=0 → 0x58.", cls="small", size=10.5, fill=MUTED)
text(650, 1594, "RST → +3V3; INT не используется.", cls="small", size=10.5, fill=MUTED)
text(650, 1618, "P0_0..P0_7 — OUT1..OUT8 оптронов.", cls="small", size=10.5, fill=MUTED)
text(650, 1642, "P1_0..P1_2 — OUT9..OUT11 оптронов.", cls="small", size=10.5, fill=MUTED)
text(650, 1666, "P1_3..P1_6 — резерв.", cls="small", size=10.5, fill=MUTED)
text(650, 1690, "P1_7 — выход на зуммер (push-pull).", cls="small", size=10.5, fill=BLUE, weight="600")
text(650, 1728, "Внешние 10k pull-up на всех входах", cls="small", size=10.5, fill=RED, weight="600")
text(650, 1746, "оптронов — к +3V3; без них иконка", cls="small", size=10.5, fill=RED, weight="600")
text(650, 1764, "гаснет с задержкой ~3 с.", cls="small", size=10.5, fill=RED, weight="600")
# table
text(650, 1810, "Каналы оптронов OPT1:", cls="ref", size=11.5, weight="700")
rows = [
    ("IN1", "масло", "OUT1", "P0_0", "low"),
    ("IN2", "заряд", "OUT2", "P0_1", "low"),
    ("IN3", "дальний", "OUT3", "P0_2", "high"),
    ("IN4", "ближний", "OUT4", "P0_3", "high"),
    ("IN5", "поворот L", "OUT5", "P0_4", "high"),
    ("IN6", "поворот R", "OUT6", "P0_5", "high"),
    ("IN7", "свечи", "OUT7", "P0_6", "low"),
    ("IN8", "зажигание", "OUT8", "P0_7", "high"),
    ("IN9", "ручник", "OUT9", "P1_0", "low"),
    ("IN10", "масло 1.8", "OUT10", "P1_1", "low"),
    ("IN11", "тормоза fault", "OUT11", "P1_2", "low"),
]
for i, r in enumerate(rows):
    y = 1838 + i * 24
    text(650, y, r[0], cls="pin", size=10)
    text(710, y, r[1], cls="small", size=10)
    text(825, y, r[2], cls="pin", size=10)
    text(890, y, r[3], cls="pin", size=10)
    text(950, y, r[4], cls="small", size=10, fill=RED if r[4] == "high" else MUTED)
text(650, 2145, "Уровень: low = +12 В → лампа/датчик → GND;", cls="small", size=10, fill=MUTED)
text(650, 2163, "high = +12 В при включении.", cls="small", size=10, fill=MUTED)
text(650, 2190, "Выход оптрона open-collector, active-low;", cls="small", size=10, fill=MUTED)
text(650, 2208, "10k к 3.3 В — на стороне AW9523B.", cls="small", size=10, fill=MUTED)

# ================================================================ OPTO
card(1060, 1430, 860, 910, "OPT1 — 16-канальный модуль PC817 (12 В → 3,3 В)",
     "гальваническая развязка сигнальных цепей; общий GND — только у U6 (звезда)")

# ---- A: high-side input
text(1090, 1520, "A — high-side вход (лампа/шина +12 В):", cls="ref", size=11, weight="700")
net_text(1090, 1564, "IN_HS", RED, anchor="start", size=10)
wire(1090, 1580, 1110, 1580)
res_h(1110, 1230, 1580, "R1", "1k / 2W")
wire(1230, 1580, 1390, 1580)
dot(1290, 1580)
# D1 reverse diode across LED (anode bottom, cathode top)
diode_v(1290, 1580, 1700, "D1", "1N4148", kind="diode", anode_top=False, label_side="left")
# LED inside PC817
led_v(1390, 1580, 1700, "LED1", "PC817")
wire(1290, 1700, 1390, 1700)
gnd(1340, 1700, "GND_CAR", label_side="right")
# isolation barrier
line(1515, 1490, 1515, 1740, stroke="#94a3b8", width=2, dash="8 6")
text(1515, 1512, "барьер", cls="small", size=9, anchor="middle", fill=MUTED)
# output side: +3V3 -> R2 -> collector; phototransistor emitter -> GND
net_text(1650, 1530, "+3V3", ORANGE, anchor="middle", size=10.5)
res_v(1650, 1540, 1615, "R2", "10k", side="right")
net_tag(1770, 1615, "OUT", BLUE, size=10.5)
wire(1650, 1615, 1770, 1615)
dot(1650, 1615)
ct, cb = phototransistor(1650, 1665, 32)
wire(1650, 1615, ct[0], ct[1])
wire(cb[0], cb[1], cb[0], cb[1] + 18)
gnd(cb[0], cb[1] + 18, "GND", label_side="right")

# ---- B: low-side input
text(1090, 1845, "B — low-side вход (замыкание на массу):", cls="ref", size=11, weight="700")
net_text(1090, 1894, "+12V_F", RED, anchor="start", size=10)
wire(1090, 1910, 1160, 1910)
res_h(1160, 1280, 1910, "R3", "1k / 2W")
wire(1280, 1910, 1390, 1910)
dot(1290, 1910)
diode_v(1290, 1910, 2030, "D2", "1N4148", kind="diode", anode_top=False, label_side="left")
led_v(1390, 1910, 2030, "LED2", "PC817")
wire(1290, 2030, 1390, 2030)
# external switch LED cathode -> GND_CAR
wire(1390, 2030, 1390, 2055)
circle(1390, 2055, 3.5, fill="#fff", stroke=INK, sw=2)
circle(1440, 2055, 3.5, fill="#fff", stroke=INK, sw=2)
line(1390, 2055, 1430, 2035, width=2.3)
wire(1440, 2055, 1440, 2080)
gnd(1440, 2080, "GND_CAR", label_side="right")
text(1350, 2090, "SW", cls="small", size=9, fill=MUTED)
# isolation barrier
line(1515, 1820, 1515, 2115, stroke="#94a3b8", width=2, dash="8 6")
# output side
net_text(1650, 1860, "+3V3", ORANGE, anchor="middle", size=10.5)
res_v(1650, 1870, 1945, "R4", "10k", side="right")
net_tag(1770, 1945, "OUT", BLUE, size=10.5)
wire(1650, 1945, 1770, 1945)
dot(1650, 1945)
ct, cb = phototransistor(1650, 1995, 32)
wire(1650, 1945, ct[0], ct[1])
wire(cb[0], cb[1], cb[0], cb[1] + 18)
gnd(cb[0], cb[1] + 18, "GND", label_side="right")

# notes
text(1090, 2170, "LED1/LED2 — входные светодиоды PC817; R1/R3 — 1 кОм 2 Вт.", cls="small", size=10, fill=MUTED)
text(1090, 2190, "D1/D2 — защитные диоды встречно LED (катод к аноду LED).", cls="small", size=10, fill=MUTED)
text(1090, 2210, "Выходы OUT1..OUT11 → P0_0..P0_7, P1_0..P1_2 (таблица слева).", cls="small", size=10, fill=MUTED)
text(1090, 2235, "Если на готовом модуле pull-up на 5 В — убрать: 5 В на AW9523B нельзя.",
     cls="small", size=10, fill=RED, weight="600")
text(1090, 2255, "GND_CAR (вход оптронов) и GND (выход) соединены только в звезде у U6.",
     cls="small", size=10, fill=MUTED)
text(1090, 2275, "Выход open-collector active-low; на каждый вход AW9523B — внешний 10k к +3V3.",
     cls="small", size=10, fill=MUTED)

# ================================================================ NETLIST / RULES
card(1940, 1430, 760, 910, "Netlist и правила монтажа",
     "ключевые цепи; полный netlist — hardware/wiring.json")
notes = [
    ("+12V_CAR", "J_PWR.1 → F1 → D1.anode; R1 (АКБ sense) — до D1"),
    ("+12V_F", "D1.cathode → U6.IN+, D2.cathode, C1+, R11"),
    ("+5V", "U6.OUT+ → U1.5V, C2+, C3, BZ1+"),
    ("GND", "U6.OUT− / C2− / C3− / board GND (звезда)"),
    ("GND_CAR", "J_PWR.2 → U6.IN− → звезда с GND; опто-входы, датчики"),
    ("+3V3", "U1.J1.1 / J3.1 → U2, U3, U5, GPS, R4/R6, pull-up 10k"),
    ("SDA/SCL", "U1.J1.3/4 → U2/U3 (4.7k pull-up на U1)"),
    ("A0_BAT", "R1/R2 (100k/22k) → R3 1k → C4/D3 → U2.A0"),
    ("A1_COOL", "+3V3 → R4 2.2k → датчик t° → GND_CAR; R5 1k → C5 → U2.A1"),
    ("A2_FUEL", "+3V3 → R6 150 → датчик → GND_CAR; R7 1k → C6 → U2.A2"),
    ("A3_RPM", "U4.RPM_OUT → R12 1k → C12/D5 → U2.A3"),
    ("GPIO6", "U5.ABS_OUT → R17 1k → C16/D6 → U1.J2.3"),
    ("P1_7", "U3.P1_7 → R18 1k → Q2.B (зуммер)"),
    ("GPIO43_TX", "U1.J3.3 (TX) → GPS.RX (перекрёстно)"),
    ("GPIO44_RX", "U1.J3.4 (RX) ← GPS.TX (перекрёстно)"),
    ("P0_0..7", "OUT1..OUT8 оптронов → U3"),
    ("P1_0..2", "OUT9..OUT11 оптронов → U3"),
]
for i, (n, d) in enumerate(notes):
    y = 1518 + i * 27
    text(1960, y, n, cls="pin", size=10.5, fill=BLUE, weight="600")
    text(2075, y, d, cls="small", size=10, fill=INK)
rules = [
    "1. 12 В — только через предохранитель и оптрон; на GPIO не заводить.",
    "2. Логика и I²C — 3.3 В; перемычка I²C level на U1 — 3.3 В.",
    "3. Катоды стабилитронов/TVS (D2..D6) — к защищаемой цепи,",
    "   аноды — к GND. D3/D5/D6: катод к сигналу, анод к GND.",
    "4. GND_CAR и GND — одна точка (звезда) у U6.OUT−; в других местах не соединять.",
    "5. Оптроны: вход 12 В → R 1k/2W → LED → лампа/переключатель → GND_CAR;",
    "   выход open-collector, pull-up 10k к +3V3 на каждом входе AW9523B.",
    "6. U4 LM2917: Rdrop 470Ω 1W от +12V_F; V+ ≈ 7.56 В (внутренний стабилитрон).",
    "7. U5 LM1815: питание 3.3 В; для готового square-wave ABS ECU не ставить.",
    "8. GPS NEO-6M: только 3.3 В; TX GPS → GPIO44, RX GPS ← GPIO43 (9600).",
    "   Переключатель UART на U1 — UART2; лог — по нативному USB CDC.",
    "9. Калибровки температуры/топлива — calibration.cpp; RPM F/V — config.h.",
    "10. Первый пуск — через предохранитель 2 А; проверить полярность D1/D2.",
]
for i, r in enumerate(rules):
    text(1960, 2000 + i * 20, r, cls="small", size=9.8,
         fill=RED if ("катод" in r or "звезда" in r) else INK)
text(1960, 2280, "VW T3 Dash · Waveshare ESP32-S3-Touch-LCD-7 · 1.6 D/TD · rev 3 · 2026-12-28",
     cls="small", size=10, fill=MUTED)

svg = f'''<?xml version="1.0" encoding="UTF-8"?>
<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg">
<defs><style>
  .sub {{ font-family: Helvetica, Arial, sans-serif; fill: #546e7a; }}
  .h {{ font-family: Helvetica, Arial, sans-serif; fill: #0f172a; }}
  .t {{ font-family: Helvetica, Arial, sans-serif; fill: #0f172a; }}
  .small {{ font-family: Helvetica, Arial, sans-serif; fill: #475569; }}
  .note {{ font-family: Helvetica, Arial, sans-serif; fill: #334155; }}
  .ref {{ font-family: Helvetica, Arial, sans-serif; fill: #0f172a; }}
  .val {{ font-family: Helvetica, Arial, sans-serif; fill: #475569; }}
  .pin {{ font-family: Helvetica, Arial, sans-serif; fill: #0f172a; }}
  .net {{ font-family: Helvetica, Arial, sans-serif; }}
</style></defs>
{chr(10).join(parts)}
</svg>
'''
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(svg, encoding="utf-8")
print(f"wrote {OUT}")
