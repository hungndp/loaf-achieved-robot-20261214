#!/usr/bin/env python3
"""Loaf Achieved: a flour-dusted robot proudly hoists its first sourdough.

Procedural PIL illustration, drawn at 2x and downscaled to 1024x1024.
Writes entry.png into $MAKEFUN_OUTPUT_DIR (default /output).
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

S = 2                      # supersample factor
W = 1024 * S
rng = random.Random(20261214)


def c(v):
    return v * S


def box(x0, y0, x1, y1):
    return [c(x0), c(y0), c(x1), c(y1)]


def pts(seq):
    return [(c(x), c(y)) for x, y in seq]


# ---------------------------------------------------------------- gradients
def vgrad(w, h, top, bottom):
    """Vertical gradient image (w,h in device px)."""
    strip = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / max(1, h - 1)
        strip.putpixel((0, y), tuple(int(top[i] + (bottom[i] - top[i]) * t)
                                      for i in range(3)))
    return strip.resize((w, h))


def hgrad(w, h, left, right):
    strip = Image.new("RGB", (w, 1))
    for x in range(w):
        t = x / max(1, w - 1)
        strip.putpixel((x, 0), tuple(int(left[i] + (right[i] - left[i]) * t)
                                      for i in range(3)))
    return strip.resize((w, h))


def fill_shape(img, draw_fn, gradient):
    """Paste `gradient` (full-canvas) through a mask drawn by draw_fn."""
    mask = Image.new("L", img.size, 0)
    draw_fn(ImageDraw.Draw(mask))
    img.paste(gradient, (0, 0), mask)
    return mask


def soft(img, draw_fn, color, blur, alpha=255):
    """Draw a shape on its own layer, blur it, composite over img."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(layer), color + (alpha,))
    layer = layer.filter(ImageFilter.GaussianBlur(c(blur)))
    img.alpha_composite(layer)


def ellipse(d, xy, **kw):
    d.ellipse(box(*xy), **kw)


def rrect(d, xy, r, **kw):
    d.rounded_rectangle(box(*xy), radius=c(r), **kw)


def line(d, seq, **kw):
    if "width" in kw:
        kw["width"] = int(c(kw["width"]))
    d.line(pts(seq), **kw)


def arc(d, xy, a0, a1, **kw):
    if "width" in kw:
        kw["width"] = int(c(kw["width"]))
    d.arc(box(*xy), a0, a1, **kw)


# ---------------------------------------------------------------- background
def background(img):
    d = ImageDraw.Draw(img, "RGBA")
    # warm wall
    img.paste(vgrad(W, W, (250, 214, 160), (214, 138, 92)), (0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    # tiled backsplash band
    d.rectangle(box(0, 640, 1024, 880), fill=(233, 176, 128, 255))
    for x in range(0, 1025, 86):
        line(d, [(x, 640), (x, 880)], fill=(206, 146, 102, 120), width=3)
    for y in (700, 760, 820):
        line(d, [(0, y), (1024, y)], fill=(206, 146, 102, 120), width=3)
    # counter + floor shadow band
    img.paste(vgrad(W, int(c(150)), (150, 92, 58), (104, 60, 38)),
              (0, int(c(874))))
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle(box(0, 862, 1024, 884), fill=(178, 118, 72, 255))
    line(d, [(0, 864), (1024, 864)], fill=(226, 168, 112, 255), width=4)

    # arched window, left, with morning light
    soft(img, lambda dd, col: dd.rounded_rectangle(
        box(38, 78, 268, 470), radius=c(110), fill=col),
        (255, 236, 180), 26, 120)
    d = ImageDraw.Draw(img, "RGBA")
    rrect(d, (52, 92, 254, 456), 100, fill=(255, 240, 196, 255),
          outline=(146, 92, 58, 255), width=int(c(14)))
    # sky gradient inside window
    fill_shape(img, lambda dd: dd.rounded_rectangle(
        box(66, 106, 240, 442), radius=c(88), fill=255),
        _placed(vgrad(int(c(180)), int(c(340)), (255, 226, 158),
                      (255, 178, 118)), 63, 104))
    d = ImageDraw.Draw(img, "RGBA")
    ellipse(d, (88, 140, 168, 220), fill=(255, 248, 214, 255))   # sun
    soft(img, lambda dd, col: dd.ellipse(box(80, 132, 176, 228), fill=col),
         (255, 244, 190), 18, 160)
    d = ImageDraw.Draw(img, "RGBA")
    for (x, y, w) in [(70, 300, 90), (150, 350, 80), (84, 392, 70)]:
        ellipse(d, (x, y, x + w, y + 26), fill=(255, 238, 205, 200))
    line(d, [(153, 100), (153, 450)], fill=(146, 92, 58, 255), width=10)
    line(d, [(58, 282), (248, 282)], fill=(146, 92, 58, 255), width=10)
    # light rays slanting in (soft-edged, barely there)
    def _rays(dd, col):
        for i in range(3):
            dd.polygon(pts([(240, 160 + i * 110), (720, 430 + i * 130),
                            (720, 510 + i * 130), (240, 250 + i * 110)]),
                       fill=col)
    soft(img, _rays, (255, 240, 190), 30, 42)
    d = ImageDraw.Draw(img, "RGBA")

    # shelves, right, with jars and bowls
    d = ImageDraw.Draw(img, "RGBA")
    for sy in (300, 470):
        d.rectangle(box(772, sy, 1006, sy + 16), fill=(146, 92, 58, 255))
        d.rectangle(box(772, sy, 1006, sy + 5), fill=(190, 132, 84, 255))
    jar_cols = [(214, 120, 84), (120, 168, 150), (232, 178, 96),
                (176, 110, 130), (140, 170, 190), (226, 150, 100)]
    for i, (jx, jy, jw, jh) in enumerate([
            (792, 222, 52, 78), (858, 238, 44, 62), (916, 214, 56, 86),
            (798, 398, 48, 72), (862, 412, 58, 58), (934, 392, 46, 78)]):
        col = jar_cols[i]
        rrect(d, (jx, jy, jx + jw, jy + jh), 12, fill=col + (255,),
              outline=(110, 70, 46, 255), width=int(c(4)))
        d.rectangle(box(jx - 3, jy - 12, jx + jw + 3, jy + 2),
                    fill=(110, 70, 46, 255))
        d.rectangle(box(jx + 8, jy + 14, jx + 16, jy + jh - 12),
                    fill=(255, 255, 255, 90))
    # little plant on the window sill instead (clear of the utensils)
    ellipse(d, (96, 414, 140, 448), fill=(196, 104, 72, 255))
    for ang in (-45, -20, 5, 30):
        ex = 118 + 40 * math.sin(math.radians(ang))
        ey = 416 - 46 * math.cos(math.radians(ang))
        line(d, [(118, 420), (ex, ey)], fill=(86, 140, 84, 255), width=8)
        ellipse(d, (ex - 13, ey - 13, ex + 13, ey + 13),
                fill=(106, 166, 96, 255))

    # hanging utensils, top right
    line(d, [(800, 60), (1010, 60)], fill=(110, 70, 46, 255), width=7)
    for ux, kind in [(836, "ladle"), (902, "whisk"), (962, "spatula")]:
        line(d, [(ux, 60), (ux, 104)], fill=(90, 90, 96, 255), width=5)
        if kind == "ladle":
            ellipse(d, (ux - 24, 104, ux + 24, 152), fill=(176, 182, 190, 255),
                    outline=(110, 116, 124, 255), width=int(c(4)))
            ellipse(d, (ux - 14, 112, ux + 6, 132), fill=(220, 226, 232, 255))
        elif kind == "whisk":
            for dx in (-18, -9, 0, 9, 18):
                arc(d, (ux + dx - 16, 100, ux + dx + 16, 176), 300, 240,
                    fill=(150, 156, 164, 255), width=4)
        else:
            rrect(d, (ux - 20, 104, ux + 20, 160), 8,
                  fill=(198, 140, 88, 255), outline=(140, 94, 54, 255),
                  width=int(c(4)))

    # string of warm bulbs across the top corners
    for side in (0, 1):
        xs = [20 + i * 62 for i in range(5)]
        if side:
            xs = [1024 - x for x in xs]
        prev = None
        for i, x in enumerate(xs):
            y = 26 + 34 * math.sin(i / 4 * math.pi)
            if prev:
                line(d, [prev, (x, y)], fill=(120, 80, 52, 200), width=3)
            prev = (x, y)
            soft(img, lambda dd, col, x=x, y=y: dd.ellipse(
                box(x - 13, y + 2, x + 13, y + 28), fill=col),
                (255, 214, 130), 10, 150)
            d = ImageDraw.Draw(img, "RGBA")
            ellipse(d, (x - 9, y + 4, x + 9, y + 24),
                    fill=(255, 226, 150, 255))


def _placed(grad, x, y):
    """Full-canvas image with `grad` pasted at logical (x, y)."""
    canvas = Image.new("RGB", (W, W), (0, 0, 0))
    canvas.paste(grad, (int(c(x)), int(c(y))))
    return canvas


# ---------------------------------------------------------------- flour bits
def handprint(img, cx, cy, scale, alpha, angle=0):
    """A white flour handprint: palm + four fingers + thumb."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    col = (255, 252, 244, alpha)
    s = scale
    ellipse(d, (cx - 20 * s, cy - 6 * s, cx + 20 * s, cy + 30 * s), fill=col)
    for i, (dx, ln) in enumerate([(-21, 30), (-8, 38), (5, 36), (17, 27)]):
        ellipse(d, (cx + dx * s - 6 * s, cy - 8 * s - ln * s,
                    cx + dx * s + 6 * s, cy - 2 * s), fill=col)
    ellipse(d, (cx + 16 * s, cy + 2 * s, cx + 34 * s, cy + 18 * s), fill=col)
    if angle:
        layer = layer.rotate(angle, center=(c(cx), c(cy)),
                             resample=Image.BICUBIC)
    layer = layer.filter(ImageFilter.GaussianBlur(c(1.6)))
    img.alpha_composite(layer)


def flour_cloud(img, cx, cy, radius, n, alpha):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(n):
        ang = rng.uniform(0, math.tau)
        r = radius * math.sqrt(rng.uniform(0, 1))
        x, y = cx + r * math.cos(ang), cy + r * 0.72 * math.sin(ang)
        pr = rng.uniform(9, 30) * (1.15 - r / (radius + 1))
        ellipse(d, (x - pr, y - pr * 0.8, x + pr, y + pr * 0.8),
                fill=(255, 252, 246, rng.randint(alpha // 2, alpha)))
    layer = layer.filter(ImageFilter.GaussianBlur(c(7)))
    img.alpha_composite(layer)


def flour_dust(img, region, n, rmax=4.5, alpha=210):
    d = ImageDraw.Draw(img, "RGBA")
    x0, y0, x1, y1 = region
    for _ in range(n):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        r = rng.uniform(1.2, rmax)
        ellipse(d, (x - r, y - r, x + r, y + r),
                fill=(255, 252, 246, rng.randint(alpha // 2, alpha)))


# ---------------------------------------------------------------- the robot
def arm(img, shoulder, elbow, hand):
    """Segmented robot arm raised overhead."""
    d = ImageDraw.Draw(img, "RGBA")
    outline = (74, 96, 104, 255)
    for a, b, wdt in [(shoulder, elbow, 62), (elbow, hand, 54)]:
        line(d, [a, b], fill=outline, width=wdt + 10)
        line(d, [a, b], fill=(168, 204, 198, 255), width=wdt)
        # highlight stripe offset toward the light
        line(d, [(a[0] - 12, a[1] - 6), (b[0] - 12, b[1] - 6)],
             fill=(226, 242, 236, 200), width=16)
        # segment rings
        for t in (0.3, 0.55, 0.8):
            x = a[0] + (b[0] - a[0]) * t
            y = a[1] + (b[1] - a[1]) * t
            ang = math.atan2(b[1] - a[1], b[0] - a[0]) + math.pi / 2
            dx, dy = math.cos(ang) * wdt / 2, math.sin(ang) * wdt / 2
            line(d, [(x - dx, y - dy), (x + dx, y + dy)],
                 fill=(116, 152, 148, 255), width=7)
    for (jx, jy), jr in [(shoulder, 44), (elbow, 38)]:
        ellipse(d, (jx - jr, jy - jr, jx + jr, jy + jr),
                fill=(214, 150, 92, 255), outline=outline, width=int(c(6)))
        ellipse(d, (jx - 13, jy - 13, jx + 13, jy + 13),
                fill=(146, 92, 58, 255))
        ellipse(d, (jx - 26, jy - 28, jx - 6, jy - 10),
                fill=(255, 226, 180, 220))


def robot(img):
    # ground shadow
    soft(img, lambda dd, col: dd.ellipse(box(300, 918, 724, 972), fill=col),
         (70, 38, 24), 16, 150)
    d = ImageDraw.Draw(img, "RGBA")

    # arms first (behind body & board), hands end under the board
    arm(img, (364, 622), (266, 448), (332, 246))
    arm(img, (660, 622), (764, 448), (674, 268))
    d = ImageDraw.Draw(img, "RGBA")

    # feet / little boots
    for fx in (408, 616):
        rrect(d, (fx - 62, 896, fx + 62, 946), 24, fill=(196, 104, 72, 255),
              outline=(120, 62, 42, 255), width=int(c(6)))
        d.rectangle(box(fx - 62, 926, fx + 62, 946), fill=(120, 62, 42, 255))
        ellipse(d, (fx - 44, 902, fx - 8, 920), fill=(240, 170, 128, 220))

    # body: rounded barrel, mint-cream metal with side shading
    body_grad = _placed(hgrad(int(c(380)), int(c(360)), (238, 246, 236),
                              (150, 196, 188)), 322, 580)
    fill_shape(img, lambda dd: dd.rounded_rectangle(
        box(330, 584, 694, 916), radius=c(120), fill=255), body_grad)
    d = ImageDraw.Draw(img, "RGBA")
    rrect(d, (330, 584, 694, 916), 120, outline=(74, 96, 104, 255),
          width=int(c(7)))
    # belly panel line + rivets
    arc(d, (386, 700, 638, 920), 20, 160, fill=(120, 160, 154, 160), width=5)
    for rx, ry in [(366, 640), (658, 640), (366, 866), (658, 866)]:
        ellipse(d, (rx - 8, ry - 8, rx + 8, ry + 8), fill=(146, 92, 58, 255))

    # apron: warm cream with teal stripes, bib, pocket, bow
    apron_grad = _placed(vgrad(int(c(320)), int(c(330)), (255, 246, 226),
                               (244, 222, 188)), 352, 600)
    apron_pts = [(420, 606), (604, 606), (648, 700), (660, 882),
                 (364, 882), (376, 700)]
    fill_shape(img, lambda dd: dd.polygon(pts(apron_pts), fill=255),
               apron_grad)
    d = ImageDraw.Draw(img, "RGBA")
    d.polygon(pts(apron_pts), outline=(150, 116, 78, 255), width=int(c(6)))
    # stripes clipped to apron
    stripe = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(stripe)
    for x in range(392, 660, 44):
        sd.rectangle(box(x, 600, x + 15, 905), fill=(94, 158, 152, 110))
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).polygon(pts(apron_pts), fill=255)
    img.paste(stripe, (0, 0), Image.composite(
        stripe.split()[3], Image.new("L", img.size, 0), mask))
    d = ImageDraw.Draw(img, "RGBA")
    # neck strap + waist ties with a bow at the side
    line(d, [(448, 612), (470, 566)], fill=(94, 158, 152, 255), width=16)
    line(d, [(576, 612), (554, 566)], fill=(94, 158, 152, 255), width=16)
    d.rectangle(box(374, 716, 650, 744), fill=(94, 158, 152, 255))
    for sgn in (-1, 1):
        d.polygon(pts([(652, 730), (652 + 52 * sgn, 700),
                       (652 + 56 * sgn, 748)]), fill=(120, 182, 174, 255),
                  outline=(70, 120, 114, 255), width=int(c(4)))
    ellipse(d, (640, 716, 666, 744), fill=(70, 120, 114, 255))
    # pocket with a wooden spoon poking out
    line(d, [(548, 828), (574, 758)], fill=(178, 124, 74, 255), width=13)
    ellipse(d, (556, 722, 594, 764), fill=(206, 156, 100, 255),
            outline=(150, 104, 60, 255), width=int(c(4)))
    rrect(d, (452, 800, 592, 884), 16, fill=(250, 238, 212, 255),
          outline=(150, 116, 78, 255), width=int(c(5)))
    line(d, [(452, 824), (592, 824)], fill=(206, 120, 84, 255), width=6)
    # heart emblem on the bib
    hx, hy = 512, 666
    ellipse(d, (hx - 30, hy - 24, hx - 1, hy + 5), fill=(216, 108, 84, 255))
    ellipse(d, (hx + 1, hy - 24, hx + 30, hy + 5), fill=(216, 108, 84, 255))
    d.polygon(pts([(hx - 28, hy - 6), (hx + 28, hy - 6), (hx, hy + 32)]),
              fill=(216, 108, 84, 255))
    # flour handprints on the apron: it has clearly lost to the flour bag
    handprint(img, 446, 772, 1.15, 215, angle=18)
    handprint(img, 606, 856, 0.95, 190, angle=-24)
    flour_dust(img, (370, 620, 660, 900), 130, 3.6, 170)

    # neck ring
    d = ImageDraw.Draw(img, "RGBA")
    rrect(d, (452, 552, 572, 606), 22, fill=(196, 150, 96, 255),
          outline=(120, 84, 50, 255), width=int(c(6)))
    for x in range(472, 560, 22):
        line(d, [(x, 560), (x, 598)], fill=(146, 104, 62, 255), width=6)

    head(img)


def head(img):
    d = ImageDraw.Draw(img, "RGBA")
    # ear dials
    for ex, sgn in [(330, -1), (694, 1)]:
        ellipse(d, (ex - 34, 452, ex + 34, 536), fill=(214, 150, 92, 255),
              outline=(120, 80, 48, 255), width=int(c(6)))
        ellipse(d, (ex - 16, 470, ex + 16, 518), fill=(146, 92, 58, 255))
        ellipse(d, (ex - 22, 460, ex - 4, 480), fill=(255, 226, 180, 230))
    # head shell: big rounded dome, cream-to-mint gradient
    head_grad = _placed(vgrad(int(c(390)), int(c(300)), (252, 248, 238),
                              (196, 226, 216)), 317, 300)
    fill_shape(img, lambda dd: dd.rounded_rectangle(
        box(322, 306, 702, 584), radius=c(130), fill=255), head_grad)
    d = ImageDraw.Draw(img, "RGBA")
    rrect(d, (322, 306, 702, 584), 130, outline=(74, 96, 104, 255),
          width=int(c(7)))
    # teal cap stripe over the dome
    arc(d, (322, 306, 702, 584), 180, 360, fill=(94, 158, 152, 255), width=26)
    # a blob of flour landed on the dome (the board hides any antenna)
    flour_cloud(img, 408, 330, 44, 16, 200)
    d = ImageDraw.Draw(img, "RGBA")

    # face screen: warm dark panel so the glowing eyes pop
    face_grad = _placed(vgrad(int(c(320)), int(c(220)), (74, 66, 78),
                              (46, 40, 56)), 352, 362)
    fill_shape(img, lambda dd: dd.rounded_rectangle(
        box(360, 368, 664, 566), radius=c(96), fill=255), face_grad)
    d = ImageDraw.Draw(img, "RGBA")
    rrect(d, (360, 368, 664, 566), 96, outline=(58, 76, 82, 255),
          width=int(c(6)))
    # screen glass sheen
    soft(img, lambda dd, col: dd.polygon(
        pts([(400, 380), (520, 380), (430, 560), (372, 560)]), fill=col),
        (255, 255, 255), 22, 34)
    d = ImageDraw.Draw(img, "RGBA")

    # raised proud brows
    arc(d, (404, 402, 486, 452), 200, 330, fill=(255, 214, 150, 255), width=11)
    arc(d, (548, 396, 628, 446), 210, 340, fill=(255, 214, 150, 255), width=11)
    # left eye: big, glowing, hopeful
    soft(img, lambda dd, col: dd.ellipse(box(412, 428, 486, 502), fill=col),
         (255, 186, 84), 16, 190)
    d = ImageDraw.Draw(img, "RGBA")
    ellipse(d, (420, 436, 478, 494), fill=(255, 196, 92, 255))
    ellipse(d, (436, 452, 462, 478), fill=(92, 52, 30, 255))
    ellipse(d, (442, 442, 460, 460), fill=(255, 252, 240, 255))
    ellipse(d, (456, 472, 466, 482), fill=(255, 240, 210, 255))
    # right eye: squinting with pride (happy arc)
    soft(img, lambda dd, col: dd.arc(box(548, 430, 626, 500), 200, 340,
                                     fill=col, width=int(c(20))),
         (255, 186, 84), 10, 170)
    d = ImageDraw.Draw(img, "RGBA")
    arc(d, (550, 432, 624, 498), 200, 340, fill=(255, 204, 104, 255), width=17)
    # rosy cheeks
    soft(img, lambda dd, col: dd.ellipse(box(388, 486, 452, 528), fill=col),
         (244, 140, 120), 12, 150)
    soft(img, lambda dd, col: dd.ellipse(box(580, 486, 644, 528), fill=col),
         (244, 140, 120), 12, 150)
    d = ImageDraw.Draw(img, "RGBA")
    # open proud grin with tongue
    d.pieslice(box(462, 478, 562, 562), 15, 165, fill=(70, 34, 34, 255))
    d.pieslice(box(486, 512, 540, 556), 0, 180, fill=(238, 128, 128, 255))
    arc(d, (462, 478, 562, 562), 15, 165, fill=(255, 214, 150, 255), width=7)
    # flour handprint smacked on the right cheek + dusting over the dome
    handprint(img, 618, 512, 0.78, 235, angle=-16)
    flour_dust(img, (340, 320, 690, 430), 90, 4.0, 200)
    flour_cloud(img, 372, 372, 58, 18, 150)
    flour_cloud(img, 664, 356, 50, 15, 140)


# ---------------------------------------------------------------- loaf & board
def loaf_and_board(img):
    # board: wooden plank tilted down toward the sagging side, held high
    # above the head so loaf, board and face read as three clear layers
    board = [(252, 206), (758, 234), (766, 278), (260, 252)]
    soft(img, lambda dd, col: dd.polygon(pts(
        [(x, y + 18) for x, y in board]), fill=col), (80, 44, 26), 14, 120)
    d = ImageDraw.Draw(img, "RGBA")
    d.polygon(pts(board), fill=(202, 148, 94, 255),
              outline=(128, 84, 48, 255), width=int(c(6)))
    d.polygon(pts([board[3], board[2], (766, 294), (260, 268)]),
              fill=(150, 100, 58, 255), outline=(110, 70, 40, 255),
              width=int(c(5)))
    for t in (0.3, 0.6):                            # wood grain
        y0 = 206 + (252 - 206) * t
        y1 = 234 + (278 - 234) * t
        line(d, [(272, y0), (744, y1)], fill=(168, 116, 68, 180), width=4)
    # flour scattered on the board
    flour_dust(img, (272, 212, 748, 266), 70, 3.2, 220)
    d = ImageDraw.Draw(img, "RGBA")

    # THE LOAF: hilariously lopsided, sagging to the right, droop over edge
    loaf_pts = []
    # dome high on the left, collapsing toward the right: the joke in one
    # silhouette. Base follows the board's tilt.
    for i in range(49):
        t = i / 48.0
        ang = math.pi * (1 - t)                    # left -> right over top
        x = 514 + 196 * math.cos(ang) + 52 * t     # mass shifted right
        top = 52 + 112 * t ** 1.6                  # right side sags hard
        base = 224 + 22 * t
        y = base - (base - top) * math.sin(ang) ** 0.8
        loaf_pts.append((x, y))
    loaf_pts += [(748, 252), (700, 262), (540, 252), (400, 240),
                 (332, 234), (318, 222)]
    loaf_grad = _placed(vgrad(int(c(520)), int(c(340)), (246, 190, 116),
                              (176, 104, 50)), 300, 36)
    fill_shape(img, lambda dd: dd.polygon(pts(loaf_pts), fill=255), loaf_grad)
    d = ImageDraw.Draw(img, "RGBA")
    d.polygon(pts(loaf_pts), outline=(128, 72, 34, 255), width=int(c(7)))
    # drooping lobe sliding off the right edge: a smooth teardrop hanging
    # past the board, tip pointing down like it is about to plop off
    droop = []
    for i in range(33):
        ang = i / 32.0 * math.tau
        rx, ry = 56, 80
        x = 728 + rx * math.cos(ang) + 14 * math.sin(ang)
        y = 254 + ry * math.sin(ang) - 18 * math.cos(ang)
        droop.append((x, y))
    fill_shape(img, lambda dd: dd.polygon(pts(droop), fill=255), loaf_grad)
    d = ImageDraw.Draw(img, "RGBA")
    d.polygon(pts(droop), outline=(128, 72, 34, 255), width=int(c(7)))
    # highlight + flour on the droop so it reads as crust, not an egg
    soft(img, lambda dd, col: dd.ellipse(box(696, 196, 756, 282), fill=col),
         (255, 220, 156), 16, 110)
    flour_dust(img, (688, 190, 782, 320), 36, 3.4, 190)
    d = ImageDraw.Draw(img, "RGBA")
    # crust shading: darker base, warm highlight upper-left, toasted patch
    soft(img, lambda dd, col: dd.polygon(pts(
        [(340, 228), (740, 244), (700, 264), (420, 252)]), fill=col),
        (140, 78, 36), 16, 110)
    soft(img, lambda dd, col: dd.ellipse(box(356, 66, 548, 168), fill=col),
         (255, 222, 158), 26, 130)
    soft(img, lambda dd, col: dd.ellipse(box(596, 128, 712, 206), fill=col),
         (164, 92, 42), 22, 90)
    d = ImageDraw.Draw(img, "RGBA")
    # scoring slashes (the baker's signature, slightly wonky)
    for (sx, sy, ln, tilt) in [(384, 128, 98, -16), (486, 104, 112, -6),
                               (592, 128, 90, 8)]:
        ex = sx + ln * math.cos(math.radians(tilt))
        ey = sy + ln * math.sin(math.radians(tilt)) + 26
        mx, my = (sx + ex) / 2, (sy + ey) / 2 - 16
        line(d, [(sx, sy), (mx, my), (ex, ey)], fill=(250, 226, 178, 255),
             width=17)
        line(d, [(sx, sy + 7), (mx, my + 7), (ex, ey + 7)],
             fill=(196, 128, 66, 200), width=6)
    # flour dusting on the crust
    flour_dust(img, (340, 66, 720, 200), 110, 4.0, 190)
    flour_cloud(img, 452, 92, 84, 12, 100)
    d = ImageDraw.Draw(img, "RGBA")
    # two wispy steam curls: fresh out of the oven
    for sx, sy, ph in [(408, 84, 0.0), (612, 118, 2.2)]:
        curl = []
        for i in range(25):
            t = i / 24.0
            curl.append((sx + 20 * math.sin(ph + t * 5.0), sy - t * 62))
        line(d, curl, fill=(255, 250, 240, 68), width=6)
    # motion wobble marks by the droop: it might slide!
    for i, r in enumerate((24, 42)):
        arc(d, (756 - r, 330 - r, 756 + r, 330 + r), 310, 40,
            fill=(255, 240, 210, 190 - i * 60), width=7)

    # palms under the board, short fingers curling over its front edge
    for hx, hy in [(332, 252), (674, 274)]:
        ellipse(d, (hx - 46, hy, hx + 46, hy + 42), fill=(168, 204, 198, 255),
                outline=(74, 96, 104, 255), width=int(c(5)))
        for i in range(4):
            fx = hx - 36 + i * 24
            rrect(d, (fx, hy - 22, fx + 20, hy + 8), 10,
                  fill=(196, 228, 220, 255), outline=(74, 96, 104, 255),
                  width=int(c(4)))


# ---------------------------------------------------------------- foreground
def foreground(img):
    d = ImageDraw.Draw(img, "RGBA")
    # tipped flour sack at the robot's feet, spilling its guts
    sack = [(120, 800), (216, 786), (244, 884), (232, 944), (128, 944),
            (104, 872)]
    fill_shape(img, lambda dd: dd.polygon(pts(sack), fill=255),
               _placed(vgrad(int(c(150)), int(c(170)), (246, 232, 204),
                             (220, 196, 158)), 100, 780))
    d = ImageDraw.Draw(img, "RGBA")
    d.polygon(pts(sack), outline=(160, 130, 92, 255), width=int(c(5)))
    d.polygon(pts([(120, 800), (216, 786), (226, 824), (128, 838)]),
              fill=(206, 176, 134, 255))
    ellipse(d, (132, 786, 214, 822), fill=(255, 252, 244, 255))  # flour top
    # wheat emblem on the sack
    line(d, [(172, 920), (172, 852)], fill=(190, 140, 74, 255), width=6)
    for i in range(4):
        gy = 856 + i * 16
        ellipse(d, (146, gy, 170, gy + 14), fill=(222, 172, 96, 255))
        ellipse(d, (174, gy, 198, gy + 14), fill=(222, 172, 96, 255))
    # spill + footprints of flour across the counter
    soft(img, lambda dd, col: dd.ellipse(box(196, 922, 420, 966), fill=col),
         (255, 250, 240), 10, 200)
    soft(img, lambda dd, col: dd.ellipse(box(600, 928, 830, 968), fill=col),
         (255, 250, 240), 10, 150)
    flour_dust(img, (60, 880, 960, 980), 160, 3.6, 200)
    # a rolling pin resting right, dusted
    d = ImageDraw.Draw(img, "RGBA")
    line(d, [(812, 918), (968, 884)], fill=(206, 156, 100, 255), width=34)
    line(d, [(812, 918), (968, 884)], fill=(150, 104, 60, 255), width=38)
    line(d, [(820, 914), (960, 882)], fill=(222, 178, 122, 255), width=26)
    line(d, [(792, 922), (818, 916)], fill=(150, 104, 60, 255), width=13)
    line(d, [(962, 885), (990, 878)], fill=(150, 104, 60, 255), width=13)
    flour_dust(img, (820, 868, 970, 920), 40, 3.0, 210)
    # big soft flour cloud drifting at head height: the fight's aftermath
    flour_cloud(img, 250, 520, 84, 22, 120)
    flour_cloud(img, 786, 560, 76, 20, 110)
    flour_dust(img, (40, 60, 984, 960), 80, 2.4, 90)


def finish(img):
    img = img.resize((1024, 1024), Image.LANCZOS)
    # gentle vignette
    vig = Image.new("L", (256, 256), 0)
    vd = ImageDraw.Draw(vig)
    vd.ellipse([-40, -40, 296, 296], fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(46)).resize((1024, 1024))
    dark = Image.new("RGB", (1024, 1024), (58, 30, 20))
    img = Image.composite(img.convert("RGB"), dark,
                          vig.point(lambda v: 90 + int(v * 165 / 255)))
    # film grain (seeded): texture, and keeps the PNG honestly rich
    noise = Image.effect_noise((1024, 1024), 7).convert("L")
    grain = Image.merge("RGB", (noise, noise, noise))
    img = Image.blend(img, Image.blend(img, grain, 0.5), 0.03)
    return img


def main():
    img = Image.new("RGBA", (W, W), (250, 214, 160, 255))
    background(img)
    robot(img)
    loaf_and_board(img)
    foreground(img)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    finish(img).save(os.path.join(out_dir, "entry.png"), optimize=True)


if __name__ == "__main__":
    main()
