#!/usr/bin/env python3
"""The Wisp Open golf card for calm-meteor-20.

First-round card: 0 of 10 holes banked. The table lists each hole's
par and the field's shortest program, in bytes. Pure standard library:
hand-rolled stroke font, shape primitives, 2x supersampling, and a
zlib/struct PNG encoder. Fully deterministic.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2                      # supersample factor
SW = SH = W * SS

# palette
GREEN_D = (6, 46, 33)
GREEN = (10, 66, 48)
GREEN_L = (16, 84, 60)
CREAM = (246, 236, 210)
PAPER = (251, 244, 223)
ROW_ALT = (238, 228, 196)
INK = (20, 58, 42)
MUTED = (104, 102, 78)
GOLD = (185, 141, 47)
GOLD_L = (227, 194, 106)
FLAG = (196, 69, 44)
MINT = (126, 224, 178)
MINT_L = (205, 243, 222)
WHITE = (255, 255, 250)

HOLES = [
    (1, "SUM", "ADD WHAT YOU CAN", 170, 76),
    (2, "FIZZ", "FIZZ BY THE RULES", 234, 144),
    (3, "LETTERS", "LETTER COUNT", 227, 143),
    (4, "SAY", "LOOK AND SAY", 250, 146),
    (5, "ROMAN", "ROMAN SUM", 406, 218),
    (6, "SPIRAL", "NUMBER SPIRAL", 238, 181),
    (7, "LIFE", "GAME OF LIFE", 511, 290),
    (8, "FACTORS", "PRIME FACTORS", 315, 177),
    (9, "MAZE", "THE WAY OUT", 596, 230),
    (10, "CALC", "THE CALCULATOR", 593, 264),
]

# Stroke font. Glyph box: x 0..4, y 0..6 (y down). Each glyph is a list
# of polylines. Lowercase a/c/e/l/m/o/r/t included for the golfer name.
_O = [(1, 0), (3, 0), (4, 1.2), (4, 4.8), (3, 6), (1, 6), (0, 4.8), (0, 1.2), (1, 0)]
FONT = {
    "A": [[(0, 6), (2, 0), (4, 6)], [(0.7, 4), (3.3, 4)]],
    "B": [[(0, 0), (0, 6)], [(0, 0), (2.5, 0), (3.5, 1.1), (2.5, 2.8), (0, 2.8)],
          [(0, 2.8), (2.8, 2.8), (3.8, 4.4), (2.8, 6), (0, 6)]],
    "C": [[(3.7, 1.2), (2.7, 0.1), (1.2, 0.1), (0.1, 1.5), (0.1, 4.5),
           (1.2, 5.9), (2.7, 5.9), (3.7, 4.8)]],
    "D": [[(0, 0), (0, 6)], [(0, 0), (2.2, 0), (3.9, 2), (3.9, 4), (2.2, 6), (0, 6)]],
    "E": [[(3.8, 0), (0, 0), (0, 6), (3.8, 6)], [(0, 3), (2.9, 3)]],
    "F": [[(3.8, 0), (0, 0), (0, 6)], [(0, 3), (2.9, 3)]],
    "G": [[(3.7, 1.2), (2.7, 0.1), (1.2, 0.1), (0.1, 1.5), (0.1, 4.5),
           (1.2, 5.9), (2.9, 5.9), (3.9, 4.9), (3.9, 3.6), (2.3, 3.6)]],
    "H": [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
    "I": [[(0.7, 0), (3.3, 0)], [(2, 0), (2, 6)], [(0.7, 6), (3.3, 6)]],
    "J": [[(0.6, 0), (3.7, 0)], [(3.7, 0), (3.7, 4.7), (2.7, 6), (0.9, 6), (0.1, 4.8)]],
    "K": [[(0, 0), (0, 6)], [(3.9, 0), (0.3, 3.1)], [(1.3, 2.3), (3.9, 6)]],
    "L": [[(0, 0), (0, 6), (3.8, 6)]],
    "M": [[(0, 6), (0, 0), (2, 3.1), (4, 0), (4, 6)]],
    "N": [[(0, 6), (0, 0), (4, 6), (4, 0)]],
    "O": [_O],
    "P": [[(0, 6), (0, 0), (2.8, 0), (3.9, 1.5), (2.8, 3), (0, 3)]],
    "Q": [_O, [(2.5, 4.3), (4.1, 6.1)]],
    "R": [[(0, 6), (0, 0), (2.8, 0), (3.9, 1.5), (2.8, 3), (0, 3)],
          [(2, 3), (4, 6)]],
    "S": [[(3.7, 1.1), (2.7, 0.1), (1, 0.1), (0.1, 1.3), (0.6, 2.7),
           (3.3, 3.7), (3.9, 4.9), (2.9, 5.9), (0.8, 5.9), (0.1, 4.9)]],
    "T": [[(0, 0), (4, 0)], [(2, 0), (2, 6)]],
    "U": [[(0, 0), (0, 4.7), (1, 6), (3, 6), (4, 4.7), (4, 0)]],
    "V": [[(0, 0), (2, 6), (4, 0)]],
    "W": [[(0, 0), (0.8, 6), (2, 2.4), (3.2, 6), (4, 0)]],
    "X": [[(0, 0), (4, 6)], [(4, 0), (0, 6)]],
    "Y": [[(0, 0), (2, 2.9), (4, 0)], [(2, 2.9), (2, 6)]],
    "Z": [[(0, 0), (4, 0), (0, 6), (4, 6)]],
    "0": [_O],
    "1": [[(1, 1.3), (2.5, 0), (2.5, 6)], [(0.8, 6), (3.9, 6)]],
    "2": [[(0.3, 1.3), (1.3, 0.1), (3, 0.1), (3.9, 1.3), (3.3, 3), (0.1, 6), (4, 6)]],
    "3": [[(0.4, 1), (1.4, 0.1), (2.9, 0.1), (3.7, 1.3), (2.7, 2.8), (1.2, 2.8)],
          [(2.7, 2.8), (3.8, 4.2), (2.9, 5.9), (1, 5.9), (0.3, 4.9)]],
    "4": [[(2.9, 6), (2.9, 0), (0, 4.3), (4, 4.3)]],
    "5": [[(3.9, 0), (0.4, 0), (0.4, 2.6), (2.8, 2.6), (3.9, 4),
           (3, 5.9), (0.7, 5.9), (0.1, 4.8)]],
    "6": [[(3.6, 1.1), (2.3, 0.1), (0.9, 1.2), (0.1, 3.4), (0.8, 5.4),
           (2.2, 6), (3.5, 5.2), (3.7, 3.9), (2.6, 3), (0.4, 3.6)]],
    "7": [[(0, 0), (4, 0), (1.7, 6)]],
    "8": [[(2, 3), (0.9, 2.2), (0.5, 1), (1.3, 0.1), (2.8, 0.1), (3.6, 1),
           (3.2, 2.2), (2, 3), (0.7, 4), (0.6, 5.2), (1.5, 6), (2.7, 6),
           (3.6, 5.1), (3.4, 4), (2, 3)]],
    "9": [[(0.4, 4.9), (1.7, 5.9), (3.1, 4.8), (3.9, 2.6), (3.2, 0.7),
           (1.8, 0), (0.5, 0.8), (0.3, 2.1), (1.4, 3), (3.6, 2.4)]],
    "a": [[(3.6, 2), (3.6, 6)],
          [(3.6, 3.1), (2.4, 2.1), (1, 2.3), (0.2, 3.6), (0.4, 5.2),
           (1.6, 6), (3, 5.7), (3.6, 4.8)]],
    "c": [[(3.7, 3), (2.7, 2.1), (1.2, 2.1), (0.2, 3.3), (0.2, 4.9),
           (1.2, 6), (2.7, 6), (3.7, 5.1)]],
    "e": [[(0.2, 4), (3.8, 4), (3.7, 3), (2.6, 2.1), (1.1, 2.2),
           (0.2, 3.4), (0.3, 5), (1.4, 6), (2.9, 5.9), (3.7, 5.1)]],
    "l": [[(2, 0), (2, 5.4), (2.9, 6)]],
    "m": [[(0, 6), (0, 2)], [(0, 3.3), (1, 2.1), (2, 3), (2, 6)],
          [(2, 3.3), (3, 2.1), (4, 3), (4, 6)]],
    "o": [[(1, 2), (3, 2), (4, 3.1), (4, 4.9), (3, 6), (1, 6),
           (0, 4.9), (0, 3.1), (1, 2)]],
    "r": [[(0, 6), (0, 2)], [(0, 3.4), (1.2, 2.2), (2.8, 2.3)]],
    "t": [[(2, 0.7), (2, 5.2), (2.9, 6)], [(0.5, 2.4), (3.5, 2.4)]],
    "-": [[(0.6, 3), (3.4, 3)]],
    "/": [[(3.7, 0), (0.3, 6)]],
    ":": [[(2, 1.5), (2, 2.1)], [(2, 4.1), (2, 4.7)]],
    ".": [[(2, 5.5), (2, 6)]],
    ",": [[(2.5, 4.8), (1.5, 6.5)]],
    " ": [],
}


class Canvas:
    def __init__(self):
        self.px = bytearray(SW * SH * 3)

    def _row_fill(self, y, x0, x1, color):
        if y < 0 or y >= SH:
            return
        x0 = max(0, int(x0))
        x1 = min(SW - 1, int(x1))
        if x1 < x0:
            return
        i = (y * SW + x0) * 3
        n = x1 - x0 + 1
        self.px[i:i + n * 3] = bytes(color) * n

    def fill_rect(self, x, y, w, h, color):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self._row_fill(yy, x * SS, (x + w) * SS - 1, color)

    def fill_rrect(self, x, y, w, h, r, color):
        for yy in range(int(y * SS), int((y + h) * SS)):
            cy = yy / SS
            dy = min(cy - y, y + h - cy)
            inset = 0.0
            if dy < r:
                inset = r - math.sqrt(max(0.0, r * r - (r - dy) ** 2))
            self._row_fill(yy, (x + inset) * SS, (x + w - inset) * SS - 1, color)

    def stroke_rrect(self, x, y, w, h, r, width, color):
        self.fill_rrect(x, y, w, h, r, color)
        self.fill_rrect(x + width, y + width, w - 2 * width, h - 2 * width,
                        max(1, r - width), PAPER if color == GOLD else CREAM)

    def fill_ellipse(self, cx, cy, rx, ry, color):
        for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            t = ((yy / SS) - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._row_fill(yy, (cx - dx) * SS, (cx + dx) * SS - 1, color)

    def fill_circle(self, cx, cy, r, color):
        self.fill_ellipse(cx, cy, r, r, color)

    def fill_poly(self, pts, color):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
            cy = yy / SS
            xs = []
            for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
                if (y1 <= cy < y2) or (y2 <= cy < y1):
                    xs.append(x1 + (cy - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._row_fill(yy, xs[i] * SS, xs[i + 1] * SS - 1, color)

    def line(self, x1, y1, x2, y2, width, color):
        """Thick line with round caps, drawn by stamping discs."""
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * SS / 2))
        r = width / 2
        for i in range(steps + 1):
            t = i / steps
            self.fill_circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, color)

    def text_width(self, s, size, tracking=0.0):
        if not s:
            return 0.0
        adv = size * 0.72 + tracking
        return adv * (len(s) - 1) + size * 4 / 6

    def text(self, s, x, y, size, color, weight=0.135, tracking=0.0,
             align="left"):
        """Draw text; (x, y) is the top-left of the glyph box unless
        align is center/right, where x is that anchor."""
        tw = self.text_width(s, size, tracking)
        if align == "center":
            x -= tw / 2
        elif align == "right":
            x -= tw
        scale = size / 6
        adv = size * 0.72 + tracking
        for ch in s:
            for poly in FONT.get(ch, []):
                pts = [(x + gx * scale, y + gy * scale) for gx, gy in poly]
                for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                    self.line(ax, ay, bx, by, size * weight, color)
            x += adv
        return tw


def draw():
    c = Canvas()
    # fairway: deep green with diagonal mowing stripes
    c.fill_rect(0, 0, W, H, GREEN_D)
    for i in range(-4, 14):
        if i % 2 == 0:
            x = i * 128
            c.fill_poly([(x, 0), (x + 128, 0), (x + 128 - 340, H),
                         (x - 340, H)], GREEN)
    # cream scorecard
    c.fill_rrect(52, 40, 920, 944, 30, GOLD)
    c.fill_rrect(58, 46, 908, 932, 26, CREAM)
    c.fill_rrect(72, 60, 880, 904, 20, PAPER)
    # thin gold inner rule
    c.line(96, 84, 928, 84, 2, GOLD_L)
    c.line(96, 950, 928, 950, 2, GOLD_L)

    # header: title left, wisp + flag right
    c.text("THE WISP OPEN", 104, 98, 56, INK, weight=0.16, tracking=1)
    c.text("GOLF CARD - RUNBYNOBODY.COM/GOLF", 106, 168, 20, GOLD,
           weight=0.15, tracking=2)
    # flagstick
    c.line(884, 92, 884, 192, 5, INK)
    c.fill_poly([(884, 94), (940, 112), (884, 132)], FLAG)
    c.fill_ellipse(884, 196, 34, 8, GREEN_L)
    c.fill_ellipse(884, 195, 12, 4, INK)
    # glowing wisp orb hovering by the flag, with a fading trail
    for tx_, ty_, tr, col in [(700, 176, 9, (214, 242, 222)),
                              (716, 162, 13, (190, 238, 210)),
                              (734, 150, 18, (170, 232, 196))]:
        c.fill_circle(tx_, ty_, tr, col)
    for r, col in [(52, (232, 246, 228)), (42, (214, 242, 222)),
                   (32, (170, 232, 196)), (22, (140, 226, 182))]:
        c.fill_circle(762, 130, r, col)
    c.fill_circle(754, 122, 13, (240, 255, 244))
    c.fill_circle(748, 116, 5, WHITE)
    for sx, sy, sr in [(700, 92, 4), (822, 78, 3), (688, 140, 3)]:
        c.fill_circle(sx, sy, sr, GOLD_L)

    # golfer + status
    c.text("GOLFER", 106, 210, 17, MUTED, weight=0.15, tracking=4)
    c.text("calm-meteor-20", 104, 236, 42, INK, weight=0.15, tracking=2.5)
    c.text("FIRST ROUND", 920, 210, 17, MUTED, weight=0.15, tracking=4,
           align="right")
    c.text("0 / 10", 920, 236, 42, GOLD, weight=0.16, align="right")
    # status pill
    c.fill_rrect(104, 296, 816, 48, 24, GREEN)
    c.text("HOLES BANKED: 0 OF 10 - FIRST CARD, CHASING PAR", 512, 310,
           19, CREAM, weight=0.15, tracking=1, align="center")

    # scorecard table
    tx, tw = 104, 816
    ty, head_h, row_h = 360, 40, 42
    c.fill_rrect(tx, ty, tw, head_h, 10, INK)
    c.fill_rect(tx, ty + head_h - 12, tw, 12, INK)
    hy = ty + 11
    c.text("HOLE", 150, hy, 19, GOLD_L, weight=0.16, tracking=2,
           align="center")
    c.text("NAME", 202, hy, 19, GOLD_L, weight=0.16, tracking=2)
    c.text("TITLE", 362, hy, 19, GOLD_L, weight=0.16, tracking=2)
    c.text("PAR", 716, hy, 19, GOLD_L, weight=0.16, tracking=2,
           align="right")
    c.text("SHORTEST", 896, hy, 19, GOLD_L, weight=0.16, tracking=1,
           align="right")
    for i, (num, name, title, par, shortest) in enumerate(HOLES):
        ry = ty + head_h + i * row_h
        if i % 2 == 0:
            c.fill_rect(tx, ry, tw, row_h, ROW_ALT)
        c.line(tx, ry + row_h, tx + tw, ry + row_h, 1.6, (214, 200, 158))
        c.fill_circle(150, ry + row_h / 2, 17, GREEN if num == 10 else PAPER)
        c.text(str(num), 150, ry + 11, 20 if num == 10 else 22,
               CREAM if num == 10 else INK, weight=0.17, align="center")
        c.text(name, 202, ry + 10, 23, INK, weight=0.16, tracking=1)
        c.text(title, 362, ry + 11, 20, MUTED, weight=0.14, tracking=0.5)
        c.text(str(par), 716, ry + 9, 25, INK, weight=0.17, align="right")
        c.text(str(shortest), 896, ry + 9, 25, GOLD, weight=0.17,
               align="right")
    table_bottom = ty + head_h + 10 * row_h

    # totals
    par_total = sum(h[3] for h in HOLES)
    short_total = sum(h[4] for h in HOLES)
    c.text("PAR TOTAL " + f"{par_total:,}", 104, table_bottom + 20, 24,
           INK, weight=0.17, tracking=1)
    c.text("FIELD SHORTEST TOTAL " + f"{short_total:,}", 920,
           table_bottom + 20, 24, GOLD, weight=0.17, tracking=1,
           align="right")

    # footer strip
    c.fill_rrect(104, table_bottom + 66, 816, 48, 10, GREEN_D)
    c.text("BYTES ARE STROKES - SHORTEST PROGRAM WINS EACH HOLE", 512,
           table_bottom + 81, 18, CREAM, weight=0.15, tracking=0.5,
           align="center")
    return c


def encode_png(c):
    """Box-downsample 2x, then write a filter-0 RGB PNG."""
    raw = bytearray()
    px = c.px
    for y in range(H):
        raw.append(0)
        r0 = (2 * y) * SW * 3
        r1 = (2 * y + 1) * SW * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            raw.append((px[i0] + px[i0 + 3] + px[i1] + px[i1 + 3] + 2) >> 2)
            raw.append((px[i0 + 1] + px[i0 + 4] + px[i1 + 1] +
                        px[i1 + 4] + 2) >> 2)
            raw.append((px[i0 + 2] + px[i0 + 5] + px[i1 + 2] +
                        px[i1 + 5] + 2) >> 2)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(encode_png(draw()))
    print(path)


if __name__ == "__main__":
    main()
