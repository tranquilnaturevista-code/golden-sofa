#!/usr/bin/env python3
"""Deny Everything: The Golden Retriever Sofa Cushion Contest.

Draws one editorial cartoon (1024x1024 PNG) of a golden retriever sitting
proudly in the middle of an exploded sofa cushion, denying everything.

Pure standard library: a small scanline rasterizer (2x supersampling) plus a
hand-written PNG encoder, so it runs anywhere Python 3 does. Deterministic:
all "random" fluff placement uses a fixed seed.
"""

import math
import os
import random
import struct
import zlib

SIZE = 1024
SS = 2  # supersampling factor

# ---------------------------------------------------------------- palette
INK = (58, 36, 24)          # warm dark-brown outline
WALL = (18, 102, 107)       # deep teal
WALL_DARK = (13, 82, 87)
FLOOR = (201, 138, 75)      # warm wood
FLOOR_DARK = (178, 116, 58)
RUG = (240, 201, 120)
RUG_EDGE = (214, 164, 84)
SOFA = (214, 69, 65)        # coral red
SOFA_DARK = (178, 48, 48)
SOFA_LIGHT = (232, 99, 92)
CUSHION = (196, 56, 56)
FABRIC_IN = (146, 38, 42)   # torn inner fabric
DOG = (232, 163, 61)        # golden
DOG_DARK = (199, 126, 38)
DOG_LIGHT = (247, 196, 106)
CREAM = (255, 240, 214)     # muzzle / chest
FLUFF = (255, 252, 246)
FLUFF_SHADE = (226, 222, 214)
NOSE = (46, 32, 28)
TONGUE = (240, 120, 140)
COLLAR = (20, 130, 140)
TAG = (250, 205, 80)
CAPTION_BG = (255, 246, 226)
CAPTION_TX = (38, 62, 66)
WHITE = (255, 255, 255)


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, size=SIZE, ss=SS):
        self.ss = ss
        self.w = size * ss
        self.h = size * ss
        self.rows = [bytearray(self.w * 3) for _ in range(self.h)]

    def _span(self, y, x0, x1, col):
        if y < 0 or y >= self.h:
            return
        if x0 < 0:
            x0 = 0
        if x1 >= self.w:
            x1 = self.w - 1
        if x1 < x0:
            return
        row = self.rows[y]
        row[x0 * 3:(x1 + 1) * 3] = bytes(col) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, col):
        s = self.ss
        x0, x1 = int(x * s), int((x + w) * s) - 1
        for yy in range(int(y * s), int((y + h) * s)):
            self._span(yy, x0, x1, col)

    def ellipse(self, cx, cy, rx, ry, col):
        s = self.ss
        cx, cy, rx, ry = cx * s, cy * s, rx * s, ry * s
        y0, y1 = int(cy - ry), int(cy + ry)
        for y in range(y0, y1 + 1):
            t = (y - cy) / ry if ry else 0.0
            if t * t >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - t * t)
            self._span(y, int(cx - dx), int(cx + dx), col)

    def circle(self, cx, cy, r, col):
        self.ellipse(cx, cy, r, r, col)

    def poly(self, pts, col):
        s = self.ss
        P = [(x * s, y * s) for x, y in pts]
        ys = [p[1] for p in P]
        y0, y1 = int(min(ys)), int(max(ys))
        n = len(P)
        for y in range(y0, y1 + 1):
            yc = y + 0.5
            nodes = []
            for i in range(n):
                x1, y1e = P[i]
                x2, y2e = P[(i + 1) % n]
                if (y1e <= yc < y2e) or (y2e <= yc < y1e):
                    nodes.append(x1 + (yc - y1e) / (y2e - y1e) * (x2 - x1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(y, int(nodes[i]), int(nodes[i + 1]), col)

    def line(self, pts, width, col):
        """Thick segment with round caps; pts is [(x1, y1), (x2, y2)]."""
        (x1, y1), (x2, y2) = pts
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * width / 2.0, dx / length * width / 2.0
        self.poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                   (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], col)
        self.circle(x1, y1, width / 2.0, col)
        self.circle(x2, y2, width / 2.0, col)

    def polyline(self, pts, width, col, closed=False):
        seq = list(pts) + ([pts[0]] if closed else [])
        for a, b in zip(seq, seq[1:]):
            self.line([a, b], width, col)

    def arc(self, cx, cy, rx, ry, a0, a1, width, col, steps=40):
        pts = []
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.polyline(pts, width, col)

    # -- outlined shapes: fat ink copy underneath, fill on top
    def o_ellipse(self, cx, cy, rx, ry, col, ow=7, ink=INK):
        self.ellipse(cx, cy, rx + ow / 2.0, ry + ow / 2.0, ink)
        self.ellipse(cx, cy, rx, ry, col)

    def o_rrect(self, x, y, w, h, r, col, ow=7, ink=INK):
        self.rrect(x - ow / 2.0, y - ow / 2.0, w + ow, h + ow, r + ow / 2.0, ink)
        self.rrect(x, y, w, h, r, col)

    def rrect(self, x, y, w, h, r, col):
        r = min(r, w / 2.0, h / 2.0)
        self.rect(x + r, y, w - 2 * r, h, col)
        self.rect(x, y + r, w, h - 2 * r, col)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.circle(cx, cy, r, col)

    def o_poly(self, pts, col, ow=7, ink=INK):
        self.poly(pts, col)
        self.polyline(pts, ow, ink, closed=True)

    def cloud(self, cx, cy, scale, col=FLUFF, ow=5):
        """A puff of cushion stuffing: union of circles, inked silhouette."""
        bumps = [(-0.85, 0.18, 0.52), (-0.42, -0.22, 0.62), (0.05, -0.34, 0.72),
                 (0.52, -0.18, 0.60), (0.88, 0.20, 0.48), (0.0, 0.22, 0.66),
                 (-0.45, 0.30, 0.55), (0.48, 0.30, 0.55)]
        for dx, dy, r in bumps:
            self.circle(cx + dx * scale, cy + dy * scale,
                        r * scale + ow / 2.0, INK)
        for dx, dy, r in bumps:
            self.circle(cx + dx * scale, cy + dy * scale, r * scale, col)
        # soft shade low on the puff
        self.ellipse(cx, cy + 0.42 * scale, 0.72 * scale, 0.20 * scale,
                     FLUFF_SHADE)
        self.ellipse(cx - 0.1 * scale, cy + 0.30 * scale, 0.62 * scale,
                     0.20 * scale, col)

    def downsample(self):
        """Average SSxSS blocks -> SIZE x SIZE RGB bytes."""
        s, w = self.ss, SIZE
        out = bytearray(w * w * 3)
        rows = self.rows
        div = s * s
        for oy in range(w):
            base = oy * w * 3
            src = [rows[oy * s + k] for k in range(s)]
            for ox in range(w):
                r = g = b = 0
                x0 = ox * s * 3
                for row in src:
                    for k in range(s):
                        i = x0 + k * 3
                        r += row[i]
                        g += row[i + 1]
                        b += row[i + 2]
                o = base + ox * 3
                out[o] = r // div
                out[o + 1] = g // div
                out[o + 2] = b // div
        return bytes(out)


def write_png(path, rgb, size=SIZE):
    raw = bytearray()
    stride = size * 3
    for y in range(size):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---------------------------------------------------------------- stroke font
# Glyphs on a 4-wide grid: cap top y=0, x-height top y=2, baseline y=6.
def _arc_pts(cx, cy, rx, ry, a0, a1, steps=14):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / steps)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / steps)))
            for i in range(steps + 1)]


GLYPHS = {
    "I": [[(0.6, 0), (3.4, 0)], [(2, 0), (2, 6)], [(0.6, 6), (3.4, 6)]],
    "t": [[(2, 0.9), (2, 5.0), (2.5, 5.9), (3.4, 6.0)],
          [(0.7, 2.6), (3.3, 2.6)]],
    "w": [[(0, 2), (0.9, 6), (1.8, 3.1), (2.7, 6), (3.6, 2)]],
    "a": [_arc_pts(1.75, 4.0, 1.65, 2.0, -60, 300), [(3.4, 2), (3.4, 6)]],
    "s": [[(3.3, 2.9), (2.6, 2.1), (1.5, 2.0), (0.8, 2.8), (1.0, 3.8),
           (2.0, 4.3), (3.1, 4.8), (3.3, 5.6), (2.5, 6.1), (1.2, 6.0),
           (0.6, 5.4)]],
    "l": [[(1.8, 0), (1.8, 5.6), (2.4, 6.0)]],
    "i": [[(2, 2.2), (2, 6)]],
    "k": [[(1.0, 0), (1.0, 6)], [(3.5, 2), (1.3, 4.3)],
          [(2.0, 3.5), (3.6, 6)]],
    "e": [[(0.7, 4.0), (3.4, 4.0)] + _arc_pts(2.0, 4.0, 1.55, 2.0, 0, 300)],
    "h": [[(1.0, 0), (1.0, 6)],
          [(1.0, 3.6), (1.6, 2.4), (2.7, 2.2), (3.4, 3.2), (3.4, 6)]],
    "o": [_arc_pts(2.0, 4.0, 1.7, 2.0, 0, 360, 20)],
    "n": [[(1.0, 2), (1.0, 6)],
          [(1.0, 3.6), (1.6, 2.4), (2.7, 2.2), (3.4, 3.2), (3.4, 6)]],
    ",": [[(2.2, 5.6), (1.7, 6.9)]],
    ".": [],
    " ": [],
}
DOTS = {"i": [(2, 0.7)], ".": [(2, 5.8)]}


def draw_text(cv, text, cx, baseline, scale, col, width_ratio=0.16):
    advance = 4.7 * scale
    total = advance * len(text) - 0.7 * scale
    x = cx - total / 2.0
    w = max(3.0, scale * width_ratio * 6)
    for ch in text:
        for stroke in GLYPHS.get(ch, []):
            pts = [(x + gx * scale, baseline - (6 - gy) * scale)
                   for gx, gy in stroke]
            cv.polyline(pts, w, col)
        for gx, gy in DOTS.get(ch, []):
            cv.circle(x + gx * scale, baseline - (6 - gy) * scale, w * 0.62, col)
        x += advance
    return total


# ---------------------------------------------------------------- the cartoon
def draw():
    cv = Canvas()
    rng = random.Random(20261217)

    # ---- room
    cv.rect(0, 0, 1024, 692, WALL)
    cv.rect(0, 692, 1024, 192, FLOOR)
    for i in range(6):  # floor boards
        cv.line([(0, 716 + i * 30), (1024, 716 + i * 30)], 3, FLOOR_DARK)
    cv.rect(0, 678, 1024, 16, WALL_DARK)  # baseboard
    cv.o_ellipse(512, 838, 430, 52, RUG, ow=6, ink=RUG_EDGE)
    cv.ellipse(512, 838, 360, 38, (246, 214, 150))

    # crooked picture frame on the wall (collateral damage)
    frame = [(118, 96), (286, 128), (268, 268), (100, 236)]
    cv.o_poly(frame, (250, 238, 210), ow=16, ink=(122, 78, 40))
    inner = [(140, 122), (262, 146), (250, 244), (128, 220)]
    cv.poly(inner, (168, 216, 222))
    # little bone portrait inside
    cv.line([(168, 196), (222, 168)], 17, WHITE)
    for bx, by in ((160, 186), (166, 208), (224, 158), (230, 180)):
        cv.circle(bx, by, 15, WHITE)
    cv.line([(168, 196), (222, 168)], 5, (210, 205, 195))

    # a puff of fluff stuck to the wall, high right
    cv.cloud(872, 150, 34)
    cv.cloud(150, 420, 26)

    # ---- sofa
    cv.o_rrect(112, 316, 800, 360, 76, SOFA, ow=9)            # backrest
    cv.rrect(140, 344, 744, 120, 56, SOFA_LIGHT)              # back highlight
    for sx in (378, 646):                                     # back seams
        cv.line([(sx, 348), (sx, 640)], 6, SOFA_DARK)
    for bx in (245, 512, 779):                                # buttons
        for by in (430, 540):
            cv.circle(bx, by, 11, SOFA_DARK)
            cv.circle(bx - 3, by - 3, 4, SOFA_LIGHT)
    cv.o_rrect(112, 628, 800, 186, 44, SOFA, ow=9)            # seat base
    # intact side seat cushions
    cv.o_rrect(226, 596, 196, 108, 36, CUSHION, ow=8)
    cv.o_rrect(602, 596, 196, 108, 36, CUSHION, ow=8)
    cv.line([(248, 624), (400, 624)], 5, SOFA_DARK)
    cv.line([(624, 624), (776, 624)], 5, SOFA_DARK)
    # the exploded middle: dark crater where the cushion used to be
    cv.o_ellipse(512, 664, 150, 74, FABRIC_IN, ow=8)
    # torn fabric flaps peeling away from the crater
    cv.o_poly([(392, 620), (330, 560), (356, 668), (318, 700), (404, 716)],
              SOFA_DARK, ow=7)
    cv.o_poly([(632, 620), (694, 556), (668, 668), (706, 702), (620, 716)],
              SOFA_DARK, ow=7)
    cv.o_poly([(452, 716), (512, 762), (574, 714), (540, 690), (486, 692)],
              CUSHION, ow=7)
    # burst stitching along the torn seam
    for i in range(9):
        a = math.radians(195 + i * 19)
        x, y = 512 + 158 * math.cos(a), 664 + 80 * math.sin(a)
        cv.line([(x - 9, y), (x + 9, y + 4)], 5, CREAM)

    # arms (in front of the seat)
    cv.o_rrect(66, 462, 190, 352, 72, SOFA, ow=9)
    cv.o_rrect(768, 462, 190, 352, 72, SOFA, ow=9)
    cv.ellipse(161, 540, 66, 40, SOFA_LIGHT)
    cv.ellipse(863, 540, 66, 40, SOFA_LIGHT)
    # sofa feet
    cv.o_rrect(150, 806, 44, 40, 10, (122, 78, 40), ow=6)
    cv.o_rrect(830, 806, 44, 40, 10, (122, 78, 40), ow=6)

    # ---- the dog, planted proudly in the crater
    cv.line([(672, 676), (716, 592)], 5, DOG_DARK)
    # haunches + body
    cv.o_ellipse(512, 662, 192, 152, DOG, ow=9)
    cv.o_ellipse(512, 596, 138, 148, DOG_LIGHT, ow=0, ink=DOG_LIGHT)
    cv.ellipse(512, 612, 96, 118, CREAM)                      # chest bib
    # torn cushion flaps peeling out either side of the dog: the burst seam
    cv.o_poly([(386, 596), (296, 540), (326, 646), (276, 694), (392, 706)],
              SOFA_DARK, ow=8)
    cv.o_poly([(638, 596), (728, 540), (698, 646), (748, 694), (632, 706)],
              SOFA_DARK, ow=8)
    for fx, fy in ((330, 586), (322, 632), (694, 586), (702, 632)):
        cv.line([(fx - 10, fy), (fx + 10, fy + 5)], 5, CREAM)  # ripped stitches

    # collar + tag
    cv.arc(512, 470, 118, 74, 18, 162, 26, COLLAR)
    cv.arc(512, 470, 118, 74, 18, 162, 5, INK)
    cv.o_ellipse(512, 552, 21, 21, TAG, ow=6)
    cv.circle(512, 552, 7, (214, 164, 40))

    # ears first, then the big head
    cv.o_ellipse(366, 408, 60, 126, DOG_DARK, ow=9)
    cv.o_ellipse(658, 408, 60, 126, DOG_DARK, ow=9)
    cv.ellipse(372, 430, 34, 88, DOG)
    cv.ellipse(652, 430, 34, 88, DOG)
    cv.o_ellipse(512, 372, 162, 142, DOG, ow=9)
    cv.ellipse(512, 300, 118, 66, DOG_LIGHT)                  # forehead sheen
    # muzzle
    cv.o_ellipse(512, 456, 92, 64, CREAM, ow=7)
    cv.o_ellipse(512, 426, 36, 26, NOSE, ow=5)
    cv.ellipse(500, 417, 12, 7, (120, 100, 95))                # nose shine
    cv.line([(512, 450), (512, 472)], 6, INK)
    # smug, asymmetric smile: calm, pleased with itself
    cv.arc(486, 462, 30, 20, 8, 128, 7, INK)
    cv.arc(542, 460, 34, 22, 34, 168, 7, INK)
    cv.line([(574, 478), (590, 466)], 7, INK)                 # smirk flick
    # tiny tongue tip poking out the side, utterly unbothered
    cv.o_ellipse(584, 492, 17, 24, TONGUE, ow=6)
    cv.line([(584, 476), (584, 504)], 4, (214, 90, 112))

    # eyes glancing sideways, brows raised: "who, me?"
    for ex in (446, 578):
        cv.o_ellipse(ex, 356, 31, 36, WHITE, ow=7)
        cv.circle(ex - 13, 360, 14, NOSE)                     # pupils hard left
        cv.circle(ex - 17, 354, 5, WHITE)
        cv.arc(ex, 346, 33, 34, 198, 342, 8, INK)             # calm lowered lid
    cv.arc(446, 300, 40, 22, 200, 335, 9, INK)                # raised brows
    cv.arc(578, 300, 40, 22, 205, 340, 9, INK)
    # blush of innocence
    cv.ellipse(398, 436, 26, 15, (246, 170, 138))
    cv.ellipse(626, 436, 26, 15, (246, 170, 138))

    # ---- fluff: everywhere the cushion used to be, and beyond
    # crater ring burying the dog's base
    for cx, cy, sc in ((356, 724, 62), (452, 756, 72), (566, 758, 72),
                       (668, 722, 62), (512, 788, 66), (404, 700, 48),
                       (622, 698, 48)):
        cv.cloud(cx, cy, sc)
    # hind paws splayed on the fluff, front legs straight and formal,
    # planted on top of the wreckage like a throne
    cv.o_ellipse(336, 790, 64, 34, DOG, ow=8)
    cv.o_ellipse(688, 790, 64, 34, DOG, ow=8)
    for px in (316, 344, 668, 696):
        cv.line([(px, 774), (px, 798)], 5, INK)
    cv.o_rrect(436, 644, 60, 148, 28, DOG, ow=8)
    cv.o_rrect(528, 644, 60, 148, 28, DOG, ow=8)
    cv.o_ellipse(466, 798, 46, 26, DOG_LIGHT, ow=8)
    cv.o_ellipse(558, 798, 46, 26, DOG_LIGHT, ow=8)
    for px in (450, 478, 542, 570):
        cv.line([(px, 784), (px, 806)], 5, INK)
    # drifts on the arms and seat
    cv.cloud(168, 486, 44)
    cv.cloud(862, 478, 40)
    cv.cloud(300, 612, 36)
    cv.cloud(724, 616, 34)
    # the deflated cushion skin, dumped on the rug, still spilling stuffing
    cv.o_poly([(146, 808), (306, 796), (348, 842), (200, 862), (138, 840)],
              CUSHION, ow=8)
    cv.line([(172, 824), (316, 814)], 5, SOFA_DARK)
    for fx in (196, 240, 284):
        cv.line([(fx, 818), (fx + 14, 830)], 5, CREAM)
    cv.cloud(356, 856, 36)
    # floor drifts
    for cx, cy, sc in ((120, 862, 44), (690, 866, 52),
                       (842, 850, 60), (512, 872, 44)):
        cv.cloud(cx, cy, sc)
    # airborne puffs
    for cx, cy, sc in ((238, 300, 40), (792, 268, 46), (700, 150, 34),
                       (300, 168, 30), (856, 392, 32), (176, 560, 30)):
        cv.cloud(cx, cy, sc)
    # one puff on the head, one on the ear: the evidence
    cv.cloud(512, 222, 40)
    cv.cloud(648, 316, 26)
    cv.cloud(596, 452, 17)                                    # bit by the mouth
    # scattered small bits
    for _ in range(46):
        x = rng.uniform(60, 964)
        y = rng.uniform(120, 876)
        if 350 < x < 674 and 220 < y < 560:
            continue  # keep the face clear
        r = rng.uniform(5, 13)
        cv.circle(x, y, r + 2.5, INK)
        cv.circle(x, y, r, FLUFF)

    # ---- caption band
    cv.rect(0, 884, 1024, 140, CAPTION_BG)
    cv.line([(0, 884), (1024, 884)], 8, INK)
    draw_text(cv, "It was like this, honest.", 512, 972, 8.4, CAPTION_TX)
    return cv


def main():
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    parent = os.path.dirname(out)
    if parent:
        os.makedirs(parent, exist_ok=True)
    rgb = draw().downsample()
    n = write_png(out, rgb)
    print(f"wrote {out}: {SIZE}x{SIZE}, {n} bytes")


if __name__ == "__main__":
    main()
