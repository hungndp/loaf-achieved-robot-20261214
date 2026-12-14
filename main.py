#!/usr/bin/env python3
"""Loaf Achieved: a flour-dusted robot proudly hoists its first sourdough.

Pure-stdlib procedural renderer: a small scanline rasterizer (ellipses,
polygons, soft radial stamps, capsules) paints the scene into an RGB
buffer, a final pass adds painterly grain / vignette / warm light, and a
hand-rolled zlib+struct PNG encoder writes entry.png into
$MAKEFUN_OUTPUT_DIR (default /output). No PIL, no numpy, no assets --
the grading sandbox only needs Python itself. Deterministic: every
random choice comes from one fixed-seed generator.
"""
import math
import os
import random
import struct
import zlib

W = H = 1024
RNG = random.Random(20261214)


def clamp(v, lo=0, hi=255):
    return lo if v < lo else hi if v > hi else int(v)


def mix(c1, c2, t):
    return (clamp(c1[0] + (c2[0] - c1[0]) * t),
            clamp(c1[1] + (c2[1] - c1[1]) * t),
            clamp(c1[2] + (c2[2] - c1[2]) * t))


def shade(c, f):
    return (clamp(c[0] * f), clamp(c[1] * f), clamp(c[2] * f))


def hash2(x, y):
    """Deterministic 0..1 value noise from integer lattice coords."""
    n = (x * 374761393 + y * 668265263) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFF) / 255.0


def vnoise(x, y, cell):
    """Smooth bilinear value noise -- painterly blotches, no cell steps."""
    gx, gy = x / cell, y / cell
    ix, iy = int(gx), int(gy)
    fx, fy = gx - ix, gy - iy
    sx = fx * fx * (3 - 2 * fx)
    sy = fy * fy * (3 - 2 * fy)
    a = hash2(ix, iy) + (hash2(ix + 1, iy) - hash2(ix, iy)) * sx
    b = hash2(ix, iy + 1) + (hash2(ix + 1, iy + 1) - hash2(ix, iy + 1)) * sx
    return a + (b - a) * sy


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.buf = bytearray(w * h * 3)

    # -- low level -----------------------------------------------------
    def span(self, y, x0, x1, col, alpha=255):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w - 1, int(x1))
        if x1 < x0:
            return
        row = y * self.w * 3
        if alpha >= 255:
            self.buf[row + x0 * 3:row + (x1 + 1) * 3] = bytes(col) * (x1 - x0 + 1)
        else:
            a = alpha / 255.0
            ia = 1.0 - a
            r, g, b = col
            buf = self.buf
            for x in range(x0, x1 + 1):
                i = row + x * 3
                buf[i] = int(r * a + buf[i] * ia)
                buf[i + 1] = int(g * a + buf[i + 1] * ia)
                buf[i + 2] = int(b * a + buf[i + 2] * ia)

    def blend_px(self, x, y, col, alpha):
        if 0 <= x < self.w and 0 <= y < self.h and alpha > 0:
            i = (y * self.w + x) * 3
            a = alpha / 255.0
            ia = 1.0 - a
            buf = self.buf
            buf[i] = int(col[0] * a + buf[i] * ia)
            buf[i + 1] = int(col[1] * a + buf[i + 1] * ia)
            buf[i + 2] = int(col[2] * a + buf[i + 2] * ia)

    # -- shapes --------------------------------------------------------
    def rect(self, x0, y0, x1, y1, col, alpha=255):
        for y in range(int(y0), int(y1) + 1):
            self.span(y, x0, x1, col, alpha)

    def vgrad(self, x0, y0, x1, y1, top, bottom):
        n = max(1, int(y1) - int(y0))
        for i, y in enumerate(range(int(y0), int(y1) + 1)):
            self.span(y, x0, x1, mix(top, bottom, i / n))

    def ellipse(self, cx, cy, rx, ry, col, alpha=255, top=None, bottom=None,
                light=0.0):
        """Filled ellipse; optional vertical gradient + left-light shading."""
        y0, y1 = int(cy - ry), int(cy + ry)
        for y in range(y0, y1 + 1):
            t = (y - cy) / ry
            if abs(t) > 1.0:
                continue
            half = rx * math.sqrt(1.0 - t * t)
            if top is None and light == 0.0:
                self.span(y, cx - half, cx + half, col, alpha)
            else:
                base = mix(top, bottom, (t + 1.0) / 2.0) if top else col
                xa, xb = int(cx - half), int(cx + half)
                for x in range(max(0, xa), min(self.w - 1, xb) + 1):
                    nx = (x - cx) / rx
                    f = 1.0 - light * (nx * 0.7 + t * 0.45)
                    self.blend_px(x, y, shade(base, f), alpha)

    def rrect(self, x0, y0, x1, y1, r, col, alpha=255, top=None, bottom=None):
        for y in range(int(y0), int(y1) + 1):
            if y < y0 + r:
                dy = (y0 + r - y) / r
                inset = r - r * math.sqrt(max(0.0, 1.0 - dy * dy))
            elif y > y1 - r:
                dy = (y - (y1 - r)) / r
                inset = r - r * math.sqrt(max(0.0, 1.0 - dy * dy))
            else:
                inset = 0
            c = mix(top, bottom, (y - y0) / max(1.0, y1 - y0)) if top else col
            self.span(y, x0 + inset, x1 - inset, c, alpha)

    def poly(self, pts, col, alpha=255, fn=None):
        """Scanline polygon; fn(x, y) may return a per-pixel colour."""
        ys = [p[1] for p in pts]
        y0, y1 = int(min(ys)), int(max(ys))
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                ax, ay = pts[i]
                bx, by = pts[(i + 1) % n]
                if (ay <= y < by) or (by <= y < ay):
                    xs.append(ax + (bx - ax) * (y - ay) / (by - ay))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                if fn is None:
                    self.span(y, xs[i], xs[i + 1], col, alpha)
                else:
                    for x in range(max(0, int(xs[i])),
                                   min(self.w - 1, int(xs[i + 1])) + 1):
                        c = fn(x, y)
                        if c is not None:
                            self.blend_px(x, y, c, alpha)

    def line(self, x0, y0, x1, y1, width, col, alpha=255):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist / max(1.0, width * 0.32)))
        r = width / 2.0
        for i in range(steps + 1):
            t = i / steps
            self.ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, r,
                          col, alpha)

    def arc(self, cx, cy, rx, ry, a0, a1, width, col, alpha=255):
        steps = max(8, int(abs(a1 - a0) * max(rx, ry) / max(1.0, width * 0.3)))
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            self.ellipse(cx + rx * math.cos(a), cy + ry * math.sin(a),
                         width / 2.0, width / 2.0, col, alpha)

    def soft(self, cx, cy, rx, ry, col, alpha):
        """Radial-falloff stamp: glows, shadows, flour clumps, steam."""
        y0, y1 = int(cy - ry), int(cy + ry)
        for y in range(max(0, y0), min(self.h - 1, y1) + 1):
            t = (y - cy) / ry
            half = rx * math.sqrt(max(0.0, 1.0 - t * t))
            for x in range(max(0, int(cx - half)),
                           min(self.w - 1, int(cx + half)) + 1):
                d2 = ((x - cx) / rx) ** 2 + t * t
                if d2 < 1.0:
                    fall = (1.0 - d2) ** 1.6
                    self.blend_px(x, y, col, int(alpha * fall))

    def outline_ellipse(self, cx, cy, rx, ry, width, col, alpha=255):
        self.arc(cx, cy, rx, ry, 0.0, math.tau, width, col, alpha)


def point_in_poly(x, y, pts):
    inside = False
    n = len(pts)
    for i in range(n):
        ax, ay = pts[i]
        bx, by = pts[(i + 1) % n]
        if (ay > y) != (by > y) and x < ax + (bx - ax) * (y - ay) / (by - ay):
            inside = not inside
    return inside


# ---------------------------------------------------------------- flour
FLOUR = (252, 248, 238)


def flour_clump(cv, cx, cy, scale, alpha=190, seed=0, squash=1.0):
    """Clumpy painterly flour fused to a surface: soft blotches with
    denser cores and ragged satellite smears -- never a dot filter.
    squash < 1 flattens it into a settled pile on a horizontal surface."""
    rng = random.Random(seed)
    # faint shadow lip first so the clump sits ON the surface
    cv.soft(cx + scale * 0.10, cy + scale * 0.16 * squash, scale * 1.05,
            scale * 0.62 * squash, (70, 52, 40), int(alpha * 0.22))
    for _ in range(9):
        ox = rng.gauss(0, scale * 0.42)
        oy = rng.gauss(0, scale * 0.26) * squash
        r = scale * rng.uniform(0.30, 0.62)
        cv.soft(cx + ox, cy + oy, r, r * rng.uniform(0.55, 0.8) * squash,
                FLOUR, int(alpha * rng.uniform(0.45, 0.8)))
    for _ in range(5):  # dense cores
        ox = rng.gauss(0, scale * 0.30)
        oy = rng.gauss(0, scale * 0.18) * squash
        r = scale * rng.uniform(0.14, 0.30)
        cv.soft(cx + ox, cy + oy, r, r * 0.7 * squash, (255, 253, 246),
                int(alpha * 0.95))
    for _ in range(3):  # dragged smear tails, kept faint so flour
        a = rng.uniform(0, math.tau)   # reads as powder, not smoke
        for s in range(3):
            d = scale * (0.5 + 0.2 * s)
            cv.soft(cx + math.cos(a) * d,
                    cy + math.sin(a) * d * 0.6 * squash,
                    scale * 0.18, scale * 0.11 * squash, FLOUR,
                    int(alpha * (0.22 - 0.06 * s)))


def flour_handprint(cv, cx, cy, scale, rot, alpha=215, tint=FLOUR):
    """A floury palm slap: soft palm + four fingers + thumb, smeared."""
    def pt(dx, dy):
        ca, sa = math.cos(rot), math.sin(rot)
        return (cx + (dx * ca - dy * sa) * scale,
                cy + (dx * sa + dy * ca) * scale)
    cv.soft(cx + 3, cy + 5, scale * 0.52, scale * 0.58, (60, 44, 34),
            int(alpha * 0.30))
    px, py = pt(0, 0.12)
    for _ in range(6):
        cv.soft(px + RNG.gauss(0, scale * 0.07),
                py + RNG.gauss(0, scale * 0.07),
                scale * 0.40, scale * 0.46, tint, int(alpha * 0.62))
    fingers = [(-0.34, -0.62, 0.30), (-0.12, -0.78, 0.36),
               (0.12, -0.74, 0.34), (0.34, -0.56, 0.27)]
    for fx, fy, flen in fingers:
        for s in range(6):
            t = s / 5.0
            x, y = pt(fx * (1 + 0.25 * t), -0.18 + (fy + 0.18) * t)
            cv.soft(x, y, scale * 0.115, scale * 0.13, tint,
                    int(alpha * (0.78 - 0.25 * t)))
    for s in range(5):  # thumb off to the side
        t = s / 4.0
        x, y = pt(-0.38 - 0.30 * t, 0.10 - 0.28 * t)
        cv.soft(x, y, scale * 0.12, scale * 0.13, tint,
                int(alpha * (0.75 - 0.2 * t)))


def brush_strokes(cv, x0, y0, x1, y1, col, count, alpha=26, length=46):
    """Short translucent painterly strokes inside a region."""
    for _ in range(count):
        x = RNG.uniform(x0, x1)
        y = RNG.uniform(y0, y1)
        a = RNG.uniform(-0.5, 0.5) + (0.3 if RNG.random() < 0.5 else -0.3)
        ln = RNG.uniform(length * 0.4, length)
        cv.line(x, y, x + math.cos(a) * ln, y + math.sin(a) * ln * 0.4,
                RNG.uniform(5, 11), col, alpha)


# ---------------------------------------------------------------- scene
def paint_background(cv):
    # warm plaster wall, lighter toward the window (upper left)
    def wall(x, y):
        t = y / H
        base = mix((252, 219, 170), (233, 158, 108), t)
        glow = max(0.0, 1.0 - math.hypot(x - 210, y - 260) / 760.0)
        blotch = 0.97 + 0.055 * vnoise(x, y, 140)
        return shade(mix(base, (255, 236, 190), glow * 0.45), blotch)
    cv.poly([(0, 0), (W, 0), (W, 872), (0, 872)], (0, 0, 0), fn=wall)
    # tiled backsplash band
    for ty in range(648, 872, 56):
        for tx in range(-28, W, 84):
            off = 42 if (ty // 56) % 2 else 0
            c = mix((168, 205, 190), (140, 186, 172), hash2(tx, ty))
            cv.rrect(tx + off + 3, ty + 3, tx + off + 81, ty + 53, 7, c)
            cv.rrect(tx + off + 3, ty + 3, tx + off + 81, ty + 16, 7,
                     shade(c, 1.10))
    cv.rect(0, 640, W, 652, (146, 96, 62))          # shelf rail shadow line
    # wooden counter / floor
    cv.vgrad(0, 872, W, H, (166, 106, 64), (112, 66, 38))
    for i in range(9):
        y = 884 + i * 16
        cv.line(0, y, W, y + RNG.uniform(-4, 4), 2, (92, 54, 30), 120)
    for _ in range(46):                              # wood grain streaks
        x, y = RNG.uniform(0, W), RNG.uniform(880, 1010)
        cv.line(x, y, x + RNG.uniform(40, 150), y + RNG.uniform(-3, 3),
                2, (196, 138, 88), 70)
    cv.rect(0, 866, W, 876, (120, 74, 44))


def paint_window(cv):
    # arched window, upper left, morning light
    frame = (122, 76, 46)
    cv.rrect(64, 84, 336, 528, 120, frame)
    cv.rrect(82, 102, 318, 510, 104, (255, 226, 160))
    def sky(x, y):
        t = (y - 102) / 408.0
        c = mix((255, 238, 186), (250, 196, 138), t)
        sun = max(0.0, 1.0 - math.hypot(x - 150, y - 210) / 190.0)
        return mix(c, (255, 252, 230), sun * 0.8)
    # clip sky to the arch by drawing rows with shrinking width
    for y in range(102, 511):
        if y < 206:
            dy = (206 - y) / 104.0
            half = 118 * math.sqrt(max(0.0, 1.0 - dy * dy))
            xa, xb = 200 - half, 200 + half
        else:
            xa, xb = 82, 318
        for x in range(int(xa), int(xb) + 1):
            cv.blend_px(x, y, sky(x, y), 255)
    # distant rooftops / hills silhouette
    cv.poly([(82, 470), (150, 408), (215, 448), (275, 402), (318, 440),
             (318, 510), (82, 510)], (214, 138, 96))
    cv.poly([(82, 510), (170, 452), (260, 486), (318, 462), (318, 510)],
             (186, 110, 78))
    cv.soft(150, 210, 120, 120, (255, 250, 220), 150)     # sun bloom
    cv.ellipse(150, 210, 34, 34, (255, 252, 238), alpha=215)
    # muntins
    cv.rect(192, 102, 208, 510, frame)
    cv.rect(82, 296, 318, 312, frame)
    cv.rrect(52, 510, 348, 540, 10, (146, 94, 58),
             top=(172, 116, 72), bottom=(122, 76, 46))
    # plant on the sill
    cv.poly([(262, 512), (316, 512), (306, 470), (272, 470)], (196, 96, 64))
    cv.rect(266, 462, 312, 474, (172, 78, 52))
    for i in range(11):
        a = -math.pi / 2 + RNG.uniform(-0.9, 0.9)
        ln = RNG.uniform(34, 66)
        x1 = 289 + math.cos(a) * ln
        y1 = 466 + math.sin(a) * ln
        cv.line(289, 466, x1, y1, 5, (84, 142, 84))
        cv.ellipse(x1, y1, 11, 6, (104, 168, 96))
    # light beam slanting into the room
    cv.poly([(300, 150), (330, 470), (760, 900), (430, 930)],
            (255, 232, 175), alpha=34)
    cv.poly([(300, 220), (325, 430), (640, 880), (470, 900)],
            (255, 240, 200), alpha=30)


def paint_shelves(cv):
    wood, wood_d = (150, 98, 60), (112, 70, 42)
    jar_cols = [(214, 120, 84), (120, 170, 160), (238, 200, 130),
                (190, 96, 96), (140, 160, 200), (226, 170, 110)]
    for shelf_y, items in ((286, 4), (420, 4)):
        cv.soft(838, shelf_y + 26, 170, 26, (90, 50, 30), 90)  # wall shadow
        cv.rrect(692, shelf_y, 982, shelf_y + 18, 6, wood,
                 top=(176, 122, 76), bottom=wood_d)
        cv.poly([(716, shelf_y + 18), (740, shelf_y + 18),
                 (716, shelf_y + 52)], wood_d)
        cv.poly([(940, shelf_y + 18), (964, shelf_y + 18),
                 (964, shelf_y + 52)], wood_d)
        x = 706
        for i in range(items):
            wdt = RNG.uniform(38, 56)
            hgt = RNG.uniform(58, 96)
            c = jar_cols[(i + shelf_y) % len(jar_cols)]
            top_y = shelf_y - hgt
            cv.rrect(x, top_y, x + wdt, shelf_y, 9, c,
                     top=shade(c, 1.14), bottom=shade(c, 0.78))
            cv.rrect(x + 4, top_y - 12, x + wdt - 4, top_y + 2, 5,
                     (110, 72, 44))
            cv.rrect(x + 6, top_y + 16, x + 13, shelf_y - 12, 3,
                     (255, 246, 226), alpha=110)        # glass highlight
            cv.rrect(x + 8, top_y + hgt * 0.42, x + wdt - 8,
                     top_y + hgt * 0.72, 4, (250, 240, 218), alpha=200)
            x += wdt + RNG.uniform(10, 22)
    # hanging utensils under lower shelf
    for i, ux in enumerate((736, 796, 856, 916)):
        cv.line(ux, 446, ux, 494, 4, (90, 60, 40))
        if i % 2 == 0:                                   # ladle
            cv.ellipse(ux, 516, 17, 21, (176, 182, 188),
                       top=(214, 220, 226), bottom=(130, 138, 146))
            cv.ellipse(ux - 4, 510, 7, 9, (240, 244, 248), alpha=160)
        else:                                            # spatula
            cv.rrect(ux - 15, 494, ux + 15, 540, 8, (196, 140, 88),
                     top=(220, 168, 112), bottom=(160, 108, 64))
    # string bulbs across the top
    pts = []
    for i in range(41):
        t = i / 40.0
        x = 30 + t * 964
        y = 26 + math.sin(t * math.pi * 3.0) * 16 + t * 10
        pts.append((x, y))
    for i in range(len(pts) - 1):
        cv.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                3, (96, 64, 44), 200)
    for i in range(1, 40, 4):
        x, y = pts[i]
        cv.line(x, y, x, y + 14, 3, (96, 64, 44))
        cv.soft(x, y + 26, 26, 26, (255, 214, 130), 120)
        cv.ellipse(x, y + 26, 9, 11, (255, 224, 150))
        cv.ellipse(x - 3, y + 22, 3, 4, (255, 252, 240))


def paint_robot_body(cv):
    cx = 512
    # ground shadow
    cv.soft(cx, 952, 300, 44, (60, 34, 20), 150)
    # boots
    for bx in (408, 616):
        cv.rrect(bx - 62, 884, bx + 62, 946, 26, (150, 70, 54),
                 top=(186, 94, 70), bottom=(112, 48, 38))
        cv.rrect(bx - 62, 928, bx + 62, 950, 10, (84, 44, 34))
        cv.soft(bx - 26, 902, 34, 12, (255, 220, 190), 70)
    # legs
    for lx in (440, 584):
        cv.rrect(lx - 30, 820, lx + 30, 896, 18, (104, 128, 132),
                 top=(140, 168, 170), bottom=(76, 98, 104))
    # chassis: big enamel egg, lit from the left
    cv.ellipse(cx, 706, 224, 212, (96, 168, 162),
               top=(150, 208, 198), bottom=(58, 120, 118), light=0.30)
    cv.outline_ellipse(cx, 706, 224, 212, 7, (44, 92, 92), alpha=170)
    # side shading + belly sheen (painterly, not flat)
    cv.soft(cx + 168, 720, 96, 180, (30, 80, 82), 110)
    cv.soft(cx - 128, 612, 110, 130, (210, 244, 232), 90)
    brush_strokes(cv, cx - 200, 560, cx + 200, 860, (190, 232, 222),
                  60, alpha=20)
    brush_strokes(cv, cx - 200, 560, cx + 200, 860, (40, 104, 104),
                  46, alpha=18)
    # rivets down the sides
    for ry in (600, 680, 760, 832):
        for rx in (cx - 196, cx + 196):
            cv.ellipse(rx, ry, 8, 8, (66, 110, 110))
            cv.ellipse(rx - 2, ry - 2, 3, 3, (200, 236, 228))


def paint_apron(cv):
    cx = 512
    apron = [(cx - 148, 556), (cx + 148, 556), (cx + 178, 846),
             (cx + 120, 884), (cx - 120, 884), (cx - 178, 846)]
    def cloth(x, y):
        t = (y - 556) / 328.0
        base = mix((252, 243, 224), (236, 214, 182), t)
        fold = 0.97 + 0.05 * math.sin((x - cx) / 34.0)
        edge = 1.0 - 0.10 * max(0.0, (abs(x - cx) - 110) / 70.0)
        return shade(base, fold * edge)
    cv.poly(apron, (0, 0, 0), fn=cloth)
    # red stripes, clipped roughly by shrinking with the apron taper
    for i, sx in enumerate(range(cx - 126, cx + 127, 42)):
        top_x = sx
        bot_x = cx + (sx - cx) * 1.16
        cv.line(top_x, 562, bot_x, 872, 13, (206, 84, 70), alpha=150)
    # bib top + neck strap + waist band + side bow
    cv.rrect(cx - 148, 548, cx + 148, 584, 14, (206, 84, 70),
             top=(228, 110, 92), bottom=(176, 62, 52))
    cv.arc(cx, 566, 92, 66, math.pi * 1.08, math.pi * 1.92, 13,
           (206, 84, 70))
    cv.rrect(cx - 172, 700, cx + 172, 730, 10, (206, 84, 70), alpha=235)
    bow = (cx + 196, 716)
    cv.poly([bow, (bow[0] + 58, bow[1] - 34), (bow[0] + 64, bow[1] + 22)],
            (206, 84, 70))
    cv.poly([bow, (bow[0] + 52, bow[1] + 44), (bow[0] + 6, bow[1] + 58)],
            (188, 70, 58))
    cv.ellipse(bow[0], bow[1], 15, 15, (228, 110, 92))
    # heart on the bib
    hx, hy = cx, 646
    cv.ellipse(hx - 21, hy - 12, 24, 22, (214, 76, 66))
    cv.ellipse(hx + 21, hy - 12, 24, 22, (214, 76, 66))
    cv.poly([(hx - 42, hy - 4), (hx + 42, hy - 4), (hx, hy + 52)],
            (214, 76, 66))
    cv.soft(hx - 16, hy - 16, 16, 12, (255, 190, 175), 130)
    # pocket + wooden spoon
    cv.line(cx + 96, 758, cx + 138, 668, 15, (176, 122, 76))
    cv.ellipse(cx + 142, 652, 21, 27, (198, 146, 94),
               top=(224, 178, 122), bottom=(164, 112, 66))
    cv.ellipse(cx + 142, 652, 12, 18, (170, 118, 70))
    cv.rrect(cx - 92, 756, cx + 92, 846, 16, (244, 228, 198))
    cv.rrect(cx - 92, 756, cx + 92, 776, 10, (206, 84, 70))
    for sx in range(cx - 70, cx + 71, 35):
        cv.line(sx, 782, sx, 840, 8, (206, 84, 70), alpha=120)
    brush_strokes(cv, cx - 150, 580, cx + 150, 860, (255, 252, 240),
                  40, alpha=22)
    brush_strokes(cv, cx - 150, 580, cx + 150, 860, (196, 164, 128),
                  30, alpha=18)


def paint_arms(cv):
    """Segmented arms raised overhead; drawn before board + loaf."""
    metal, metal_d = (128, 164, 166), (82, 116, 120)
    arms = [((338, 596), (292, 408), (332, 238)),
            ((686, 596), (736, 392), (688, 200))]
    for shoulder, elbow, hand in arms:
        cv.soft(shoulder[0], shoulder[1] + 8, 58, 58, (40, 84, 86), 90)
        cv.line(shoulder[0], shoulder[1], elbow[0], elbow[1], 62, metal_d)
        cv.line(shoulder[0] - 8, shoulder[1] - 6, elbow[0] - 8,
                elbow[1] - 6, 40, metal)
        cv.line(elbow[0], elbow[1], hand[0], hand[1], 54, metal_d)
        cv.line(elbow[0] - 7, elbow[1] - 5, hand[0] - 7, hand[1] - 5,
                34, metal)
        for jx, jy, jr in (shoulder + (44,), elbow + (38,)):
            cv.ellipse(jx, jy, jr, jr, (104, 146, 148),
                       top=(156, 196, 196), bottom=(70, 106, 110),
                       light=0.25)
            cv.ellipse(jx, jy, 13, 13, (66, 100, 104))
            cv.ellipse(jx - 4, jy - 4, 5, 5, (214, 240, 236))
        # segment rings along the forearm
        for t in (0.3, 0.55, 0.8):
            rx = elbow[0] + (hand[0] - elbow[0]) * t
            ry = elbow[1] + (hand[1] - elbow[1]) * t
            cv.ellipse(rx, ry, 29, 29, metal_d, alpha=110)
            cv.ellipse(rx - 5, ry - 5, 24, 24, metal, alpha=110)
        # palm cupping under the board
        cv.ellipse(hand[0], hand[1], 40, 30, (104, 146, 148),
                   top=(156, 196, 196), bottom=(70, 106, 110), light=0.2)


def paint_head(cv):
    cx, cy = 512, 404
    # ear caps / side dials
    for ex in (cx - 196, cx + 196):
        cv.ellipse(ex, cy + 16, 34, 52, (206, 120, 78),
                   top=(238, 156, 104), bottom=(166, 88, 56), light=0.2)
        cv.ellipse(ex, cy + 16, 15, 26, (150, 76, 50))
    # dome
    cv.ellipse(cx, cy, 192, 168, (110, 178, 170),
               top=(168, 220, 208), bottom=(66, 128, 126), light=0.30)
    cv.outline_ellipse(cx, cy, 192, 168, 7, (46, 96, 96), alpha=170)
    cv.soft(cx - 104, cy - 96, 110, 70, (226, 250, 240), 110)   # dome sheen
    cv.soft(cx + 150, cy + 60, 70, 130, (34, 86, 88), 100)      # shade side
    brush_strokes(cv, cx - 180, cy - 150, cx + 180, cy + 150,
                  (200, 240, 230), 34, alpha=18)
    # visor / face screen
    cv.ellipse(cx, cy + 14, 152, 122, (38, 46, 58),
               top=(62, 76, 92), bottom=(24, 30, 42), light=0.22)
    cv.outline_ellipse(cx, cy + 14, 152, 122, 6, (20, 26, 36), alpha=200)
    cv.soft(cx - 70, cy - 52, 96, 44, (150, 190, 220), 66)      # glass glare
    cv.arc(cx - 40, cy - 18, 118, 88, math.pi * 1.12, math.pi * 1.52,
           10, (190, 220, 240), alpha=90)
    # brows: raised, proud
    cv.arc(cx - 62, cy - 44, 44, 30, math.pi * 1.12, math.pi * 1.88,
           11, (255, 214, 150))
    cv.arc(cx + 66, cy - 48, 40, 28, math.pi * 1.14, math.pi * 1.86,
           11, (255, 214, 150))
    # the one big glowing eye (left)
    ex, ey = cx - 62, cy + 6
    cv.soft(ex, ey, 62, 62, (255, 176, 70), 150)
    cv.ellipse(ex, ey, 37, 41, (255, 196, 92),
               top=(255, 226, 150), bottom=(240, 150, 52))
    cv.ellipse(ex, ey + 2, 19, 23, (94, 52, 26))
    cv.ellipse(ex - 7, ey - 10, 8, 10, (255, 252, 240))
    cv.ellipse(ex + 9, ey + 12, 4, 5, (255, 240, 200), alpha=220)
    # proud squint / wink (right): a happy downward arc
    cv.arc(cx + 66, cy - 2, 38, 30, math.pi * 0.12, math.pi * 0.88,
           13, (255, 206, 110))
    cv.soft(cx + 66, cy + 8, 48, 30, (255, 176, 70), 70)
    # rosy cheeks
    cv.soft(cx - 108, cy + 62, 40, 26, (244, 138, 118), 130)
    cv.soft(cx + 108, cy + 62, 40, 26, (244, 138, 118), 130)
    # open grin
    cv.poly([(cx - 52, cy + 58), (cx + 52, cy + 58), (cx + 34, cy + 104),
             (cx - 34, cy + 104)], (122, 52, 44))
    cv.ellipse(cx, cy + 100, 36, 16, (122, 52, 44))
    cv.rrect(cx - 50, cy + 56, cx + 50, cy + 74, 8, (255, 250, 238))
    cv.ellipse(cx, cy + 98, 24, 11, (232, 118, 108))            # tongue
    cv.arc(cx, cy + 52, 58, 52, math.pi * 0.08, math.pi * 0.92,
           7, (255, 214, 150), alpha=160)
    # neck ring
    cv.rrect(cx - 64, cy + 152, cx + 64, cy + 182, 12, (82, 116, 120),
             top=(128, 164, 166), bottom=(58, 88, 94))


LOAF = [(292, 196), (296, 150), (348, 96), (430, 60), (512, 52),
        (586, 66), (638, 98), (664, 130), (714, 140), (766, 166),
        (794, 212), (784, 270), (744, 300), (708, 284), (700, 234),
        (674, 204), (560, 210), (420, 212), (330, 208)]


def paint_board_and_loaf(cv):
    # board shadow cast on the dome
    cv.soft(520, 262, 270, 40, (40, 70, 72), 80)
    # wooden peel board, tilted down toward the sagging side
    board = [(218, 216), (806, 158), (822, 190), (236, 252)]
    def wood(x, y):
        t = (y - 158) / 94.0
        grain = 0.94 + 0.09 * math.sin(y * 0.55 + math.sin(x * 0.02) * 3.0)
        knot = 0.9 if math.hypot(x - 640, y - 196) < 16 else 1.0
        return shade(mix((216, 164, 104), (168, 116, 66), t), grain * knot)
    cv.poly(board, (0, 0, 0), fn=wood)
    cv.poly([(236, 252), (822, 190), (822, 204), (240, 268)],
            (128, 84, 46))
    for gy in range(4):
        cv.line(240, 224 + gy * 7, 800, 168 + gy * 7, 2, (150, 102, 58), 110)
    # flour dusting scattered on the board (soft, integrated)
    for fx, fy, fs, sd in ((300, 212, 42, 11), (470, 196, 56, 12),
                           (700, 176, 48, 13), (590, 188, 36, 14)):
        flour_clump(cv, fx, fy, fs, alpha=120, seed=sd)

    # ---- the lopsided sourdough: proud dome left, collapsed sag right,
    #      a teardrop lobe drooping past the board's edge
    def crust(x, y):
        t = max(0.0, min(1.0, (y - 52) / 248.0))
        base = mix((238, 178, 104), (168, 96, 48), t ** 1.25)
        # darker baked patches + pale floury bloom, smooth-noise driven
        patch = 0.65 * vnoise(x, y, 92) + 0.35 * vnoise(x, y, 30)
        if patch > 0.62:
            base = mix(base, (140, 76, 38), min(0.55, (patch - 0.62) * 1.5))
        elif patch < 0.38:
            base = mix(base, (246, 206, 150), min(0.5, (0.38 - patch) * 1.4))
        # collapsed right side reads denser / darker than the risen dome
        sag = max(0.0, (x - 600) / 176.0)
        base = shade(base, 1.0 - 0.16 * sag)
        # light falls from upper left
        lx = max(0.0, 1.0 - math.hypot(x - 400, y - 70) / 460.0)
        return shade(base, 0.92 + 0.20 * lx)
    cv.poly(LOAF, (0, 0, 0), fn=crust)
    # crust outline, heavier under the droop
    for i in range(len(LOAF)):
        ax, ay = LOAF[i]
        bx, by = LOAF[(i + 1) % len(LOAF)]
        cv.line(ax, ay, bx, by, 6, (122, 66, 32), alpha=190)
    # blistered crust: little baked bubbles with a lit top
    placed = 0
    while placed < 105:
        x = RNG.uniform(300, 786)
        y = RNG.uniform(58, 292)
        if not point_in_poly(x, y, LOAF):
            continue
        r = RNG.uniform(2.8, 7.5)
        cv.ellipse(x, y, r, r * 0.78, (150, 84, 40), alpha=120)
        cv.ellipse(x - r * 0.25, y - r * 0.3, r * 0.55, r * 0.4,
                   (250, 206, 144), alpha=140)
        placed += 1
    # scored ear: pale opened slash with a crisp raised lip along the dome
    ear = [(356, 116), (432, 84), (518, 76), (592, 92), (558, 108),
           (472, 100), (396, 124)]
    cv.poly(ear, (246, 210, 154))
    cv.poly([(352, 118), (430, 82), (520, 74), (596, 92), (584, 100),
             (512, 84), (434, 92), (366, 124)], (196, 122, 62))
    for i in range(9):   # ragged crumb teeth inside the score
        t = i / 8.0
        x = 384 + t * 182
        y = 110 - math.sin(t * math.pi) * 24
        cv.poly([(x, y), (x + 10, y - 3), (x + 5, y + 6)], (250, 226, 182))
    # wonky secondary slashes on the sagging side
    for sx, sy, ln in ((640, 140, 52), (676, 172, 44), (612, 118, 38)):
        cv.line(sx, sy, sx + ln, sy + 12, 9, (246, 214, 162), alpha=215)
        cv.line(sx, sy - 6, sx + ln, sy + 6, 4, (150, 84, 40), alpha=180)
    # cracks where the collapse folded the crust
    for cx0, cy0 in ((648, 150), (692, 196), (726, 246)):
        pts = [(cx0, cy0)]
        for s in range(4):
            pts.append((pts[-1][0] + RNG.uniform(8, 20),
                        pts[-1][1] + RNG.uniform(2, 12)))
        for i in range(len(pts) - 1):
            cv.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                    3, (110, 58, 28), alpha=200)
    # flour dusting ON the crust: clumpy patches fused to the surface
    for fx, fy, fs, sd in ((392, 108, 46, 21), (512, 92, 40, 22),
                           (620, 128, 36, 23), (742, 238, 38, 24),
                           (452, 160, 42, 25), (340, 164, 32, 26)):
        flour_clump(cv, fx, fy, fs, alpha=150, seed=sd)
    # glossy highlight on the risen dome + shade under the droop
    cv.soft(420, 86, 110, 44, (255, 230, 180), 100)
    cv.soft(744, 296, 62, 24, (90, 48, 24), 90)
    # wobble marks: it might still slide off
    for wx, wy in ((812, 196), (826, 246)):
        cv.arc(wx, wy, 17, 24, math.pi * 1.2, math.pi * 1.7, 5,
               (146, 88, 52), alpha=170)
    # steam wisps curling off the warm crust
    for sx, phase in ((400, 0.0), (520, 1.7), (640, 3.4)):
        for s in range(9):
            t = s / 8.0
            x = sx + math.sin(phase + t * 4.2) * 22 * t
            y = 52 - t * 46
            if y > 6:
                cv.soft(x, y, 15 + 22 * t, 12 + 16 * t, (255, 250, 240),
                        int(66 * (1.0 - t * 0.7)))
    # fingers curled over the board's front edge
    for hx, hy in ((332, 238), (688, 200)):
        for f in range(4):
            fx = hx - 24 + f * 16
            fy = hy + (10 if hx < 512 else 4) + (f % 2) * 3
            cv.line(fx, fy - 7, fx, fy + 13, 17, (104, 146, 148))
            cv.ellipse(fx, fy + 13, 8, 8, (128, 170, 172))
            cv.soft(fx - 3, fy - 2, 6, 9, (220, 244, 238), 90)


def paint_foreground(cv):
    # tipped flour sack, bottom left, spilling its guts
    sack = [(96, 952), (104, 852), (168, 812), (238, 838), (252, 952)]
    def burlap(x, y):
        weave = 0.95 + 0.07 * ((x // 6 + y // 6) % 2)
        return shade(mix((226, 196, 152), (192, 156, 112),
                         (y - 812) / 140.0), weave)
    cv.poly(sack, (0, 0, 0), fn=burlap)
    cv.poly([(104, 852), (168, 812), (238, 838), (226, 862), (168, 838),
             (116, 874)], (206, 172, 128))
    cv.ellipse(172, 846, 58, 20, (250, 244, 230))          # flour inside
    flour_clump(cv, 172, 848, 52, alpha=200, seed=31)
    cv.rrect(128, 884, 222, 928, 8, (206, 84, 70), alpha=220)
    cv.ellipse(175, 906, 26, 15, (250, 240, 218))          # label blob
    flour_clump(cv, 286, 952, 74, alpha=200, seed=32, squash=0.42)
    flour_clump(cv, 210, 966, 58, alpha=185, seed=33, squash=0.42)
    # rolling pin, bottom right, dusted
    cv.line(742, 946, 952, 916, 34, (206, 158, 104))
    cv.line(742, 938, 952, 908, 12, (232, 190, 138), alpha=160)
    cv.line(712, 952, 746, 946, 16, (150, 100, 60))
    cv.line(948, 916, 984, 910, 16, (150, 100, 60))
    flour_clump(cv, 850, 932, 52, alpha=140, seed=34, squash=0.5)
    # scattered flour piles + footprints of the battle on the counter
    for fx, fy, fs, sd in ((512, 972, 62, 35), (648, 962, 42, 36),
                           (392, 964, 46, 37), (880, 966, 50, 38)):
        flour_clump(cv, fx, fy, fs, alpha=160, seed=sd, squash=0.4)
    # a few soft dust motes drifting in the light beam (not a dot filter)
    for _ in range(26):
        x = RNG.uniform(300, 700)
        y = RNG.uniform(180, 760)
        cv.soft(x, y, RNG.uniform(4, 10), RNG.uniform(4, 10),
                (255, 244, 214), RNG.randint(26, 60))


def paint_flour_on_robot(cv):
    """The lost fight with the flour bag, fused onto every surface."""
    # handprint slapped on the visor cheek
    flour_handprint(cv, 640, 478, 62, rot=0.35, alpha=225)
    # clumps on the dome, shoulder, chassis
    flour_clump(cv, 408, 300, 58, alpha=185, seed=41)
    flour_clump(cv, 618, 282, 46, alpha=170, seed=42)
    flour_clump(cv, 352, 452, 44, alpha=165, seed=43)
    flour_clump(cv, 676, 560, 52, alpha=175, seed=44)
    flour_clump(cv, 330, 640, 48, alpha=160, seed=45)
    flour_clump(cv, 700, 780, 56, alpha=170, seed=46)
    flour_clump(cv, 356, 806, 50, alpha=165, seed=47)
    # apron: two handprints + smeared clumps (brighter than the cloth,
    # shadow-lipped so they read as powder, not print)
    flour_handprint(cv, 420, 726, 58, rot=-0.3, alpha=250,
                    tint=(255, 255, 252))
    flour_handprint(cv, 606, 806, 52, rot=0.5, alpha=245,
                    tint=(255, 255, 252))
    flour_clump(cv, 512, 600, 38, alpha=130, seed=48)
    flour_clump(cv, 448, 868, 44, alpha=155, seed=49)
    flour_clump(cv, 596, 852, 40, alpha=150, seed=50)
    # dusted forearms and palms
    flour_clump(cv, 306, 330, 40, alpha=160, seed=51)
    flour_clump(cv, 722, 310, 40, alpha=160, seed=52)
    flour_clump(cv, 332, 232, 34, alpha=170, seed=53)
    flour_clump(cv, 688, 196, 34, alpha=170, seed=54)
    # flour blob perched on the left ear dial
    flour_clump(cv, 316, 404, 30, alpha=180, seed=55)
    # boots dusted white at the toes
    flour_clump(cv, 392, 922, 44, alpha=175, seed=56)
    flour_clump(cv, 634, 922, 44, alpha=175, seed=57)


def final_grade(cv):
    """Painterly finish: warm light falloff, vignette, film grain."""
    buf = cv.buf
    col_f = [1.0 - 0.16 * ((x - 430) / 720.0) ** 2 for x in range(W)]
    row_f = [1.0 - 0.10 * ((y - 430) / 720.0) ** 2 for y in range(H)]
    grain = [RNG.gauss(0, 1.7) for _ in range(256 * 256)]
    for y in range(H):
        rf = row_f[y]
        grow = (y % 256) * 256
        base = y * W * 3
        for x in range(W):
            f = rf * col_f[x]
            g = grain[grow + ((x + y * 37) % 256)]
            i = base + x * 3
            # gentle 4-step quantize: keeps the grain, tames PNG entropy
            buf[i] = clamp(buf[i] * f * 1.03 + g) & 0xFC
            buf[i + 1] = clamp(buf[i + 1] * f + g) & 0xFC
            buf[i + 2] = clamp(buf[i + 2] * f * 0.96 + g) & 0xFC


def write_png(cv, path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        row = cv.buf[y * stride:(y + 1) * stride]
        raw.append(1)  # Sub filter: gradients + grain compress far better
        sub = bytearray(stride)
        for i in range(stride):
            p = row[i - 3] if i >= 3 else 0
            sub[i] = (row[i] - p) & 0xFF
        raw += sub
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    cv = Canvas(W, H)
    paint_background(cv)
    paint_window(cv)
    paint_shelves(cv)
    paint_arms(cv)
    paint_robot_body(cv)
    paint_apron(cv)
    paint_head(cv)
    paint_board_and_loaf(cv)
    paint_flour_on_robot(cv)
    paint_foreground(cv)
    final_grade(cv)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    size = write_png(cv, os.path.join(out_dir, "entry.png"))
    print("wrote entry.png", size, "bytes")


if __name__ == "__main__":
    main()
