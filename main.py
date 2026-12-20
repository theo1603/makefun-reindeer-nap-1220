#!/usr/bin/env python3
"""Wordless picture: Santa's reindeer caught napping on Christmas Eve.

Draws one 1024x1024 PNG with Pillow shapes (supersampled 2x, then
downscaled). Deterministic: fixed coordinates, fixed pseudo-random seed.
No text or letters anywhere in the picture.
"""
import math
import os
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

S = 2                      # supersample factor
W = 1024 * S
INK = (43, 32, 54)         # warm dark outline


def sc(v):
    return v * S


class Pen:
    """Thin wrapper: all coordinates given in 1024-space."""

    def __init__(self, draw):
        self.d = draw

    def ellipse(self, box, fill=None, outline=None, width=1):
        self.d.ellipse([sc(box[0]), sc(box[1]), sc(box[2]), sc(box[3])],
                       fill=fill, outline=outline, width=int(sc(width)))

    def circle(self, cx, cy, r, fill=None, outline=None, width=1):
        self.ellipse([cx - r, cy - r, cx + r, cy + r], fill, outline, width)

    def poly(self, pts, fill=None, outline=None, width=1):
        p = [(sc(x), sc(y)) for x, y in pts]
        self.d.polygon(p, fill=fill)
        if outline:
            self.line(pts + [pts[0]], outline, width)

    def line(self, pts, fill, width=4):
        p = [(sc(x), sc(y)) for x, y in pts]
        self.d.line(p, fill=fill, width=int(sc(width)), joint="curve")
        r = width / 2
        for x, y in (pts[0], pts[-1]):
            self.circle(x, y, r, fill=fill)

    def capsule(self, a, b, width, fill, outline=None, ow=4):
        if outline:
            self.line([a, b], outline, width + ow * 2)
        self.line([a, b], fill, width)

    def arc(self, box, start, end, fill, width=4):
        self.d.arc([sc(box[0]), sc(box[1]), sc(box[2]), sc(box[3])],
                   start, end, fill=fill, width=int(sc(width)))

    def pieslice(self, box, start, end, fill, outline=None, width=1):
        self.d.pieslice([sc(box[0]), sc(box[1]), sc(box[2]), sc(box[3])],
                        start, end, fill=fill, outline=outline,
                        width=int(sc(width)))

    def rrect(self, box, radius, fill=None, outline=None, width=1):
        self.d.rounded_rectangle(
            [sc(box[0]), sc(box[1]), sc(box[2]), sc(box[3])],
            radius=sc(radius), fill=fill, outline=outline,
            width=int(sc(width)))


def bez(p0, p1, p2, n=24):
    pts = []
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        pts.append((x, y))
    return pts


def rotated_ellipse(img, cx, cy, rx, ry, angle, fill, outline=None, ow=5):
    """Ellipse rotated by angle degrees, composited onto img."""
    pad = int(sc(max(rx, ry) + ow + 4))
    layer = Image.new("RGBA", (pad * 2, pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse([pad - sc(rx), pad - sc(ry), pad + sc(rx), pad + sc(ry)],
              fill=fill + (255,) if len(fill) == 3 else fill,
              outline=(outline + (255,)) if outline else None,
              width=int(sc(ow)))
    layer = layer.rotate(angle, resample=Image.BICUBIC, expand=False)
    img.paste(layer, (int(sc(cx)) - pad, int(sc(cy)) - pad), layer)


def gradient_sky(img):
    top = (18, 27, 66)
    mid = (35, 62, 110)
    low = (96, 140, 168)
    px = img.load()
    for y in range(W):
        t = y / W
        if t < 0.55:
            k = t / 0.55
            c = tuple(int(top[i] + (mid[i] - top[i]) * k) for i in range(3))
        else:
            k = (t - 0.55) / 0.45
            c = tuple(int(mid[i] + (low[i] - mid[i]) * k) for i in range(3))
        for x in range(0, W, 8):
            for dx in range(8):
                px[x + dx, y] = c


def pine(pen, x, base, h, col, snow=True):
    w = h * 0.42
    pen.poly([(x - w / 2, base), (x + w / 2, base), (x, base - h)], fill=col)
    pen.poly([(x - w * 0.38, base - h * 0.42), (x + w * 0.38, base - h * 0.42),
              (x, base - h * 1.12)], fill=col)
    pen.poly([(x - w * 0.26, base - h * 0.72), (x + w * 0.26, base - h * 0.72),
              (x, base - h * 1.3)], fill=col)
    if snow:
        pen.line([(x - w * 0.16, base - h * 0.98), (x, base - h * 1.28),
                  (x + w * 0.16, base - h * 0.98)], (235, 244, 252), 5)


def bell(pen, x, y, r=11):
    pen.circle(x, y, r, fill=(250, 196, 64), outline=INK, width=3)
    pen.line([(x - r * 0.7, y + r * 0.35), (x + r * 0.7, y + r * 0.35)], INK, 3)
    pen.circle(x, y + r * 0.62, r * 0.22, fill=INK)
    pen.circle(x - r * 0.35, y - r * 0.4, r * 0.25, fill=(255, 240, 180))


def gift(pen, x, y, w, h, col, ribbon, angle=0):
    pen.rrect([x, y, x + w, y + h], 7, fill=col, outline=INK, width=4)
    pen.line([(x + w / 2, y + 2), (x + w / 2, y + h - 2)], ribbon, 9)
    pen.line([(x + 2, y + h / 2), (x + w - 2, y + h / 2)], ribbon, 9)
    pen.circle(x + w / 2 - 10, y - 6, 10, outline=ribbon, width=6)
    pen.circle(x + w / 2 + 10, y - 6, 10, outline=ribbon, width=6)


def draw():
    img = Image.new("RGB", (W, W), (20, 30, 70))
    gradient_sky(img)
    pen = Pen(ImageDraw.Draw(img, "RGBA"))
    rng = random.Random(1225)

    # --- stars ---
    for _ in range(150):
        x, y = rng.uniform(0, 1024), rng.uniform(0, 560)
        r = rng.uniform(1.2, 3.4)
        a = rng.randint(120, 255)
        pen.circle(x, y, r, fill=(255, 248, 220, a))
    for x, y in [(150, 120), (430, 80), (700, 150), (930, 90), (560, 210)]:
        pen.line([(x - 14, y), (x + 14, y)], (255, 244, 200), 3)
        pen.line([(x, y - 14), (x, y + 14)], (255, 244, 200), 3)
        pen.circle(x, y, 4, fill=(255, 250, 225))

    pen.line([(812, 120), (700, 196)], (255, 244, 200, 200), 5)
    pen.line([(812, 120), (736, 178)], (255, 244, 200, 110), 3)
    pen.circle(816, 117, 7, fill=(255, 250, 225))

    # --- moon with sleepy face, top-left ---
    glow = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    gp = Pen(ImageDraw.Draw(glow))
    gp.circle(128, 128, 118, fill=(255, 238, 180, 70))
    img.paste(Image.alpha_composite(
        Image.new("RGBA", (W, W), (0, 0, 0, 0)),
        glow.filter(ImageFilter.GaussianBlur(sc(28)))), (0, 0),
        glow.filter(ImageFilter.GaussianBlur(sc(28))))
    pen = Pen(ImageDraw.Draw(img, "RGBA"))
    pen.circle(128, 128, 76, fill=(252, 236, 182), outline=INK, width=5)
    pen.circle(100, 105, 14, fill=(240, 216, 150))
    pen.circle(158, 152, 18, fill=(240, 216, 150))
    pen.circle(150, 92, 9, fill=(240, 216, 150))
    # closed sleepy eye + small smile on the moon
    pen.arc([84, 112, 118, 140], 15, 165, INK, 5)
    pen.arc([134, 112, 168, 140], 15, 165, INK, 5)
    pen.arc([112, 138, 146, 164], 20, 140, INK, 4)
    pen.circle(88, 150, 10, fill=(248, 190, 150, 160))

    # --- distant pines + hills ---
    for x, h in [(40, 150), (105, 190), (205, 130), (880, 170), (960, 210),
                 (790, 120), (300, 100)]:
        pine(pen, x, 640, h, (24, 58, 74))
    pen.ellipse([-260, 540, 760, 900], fill=(196, 220, 240))
    pen.ellipse([380, 560, 1300, 920], fill=(210, 230, 246))

    # --- snow ground ---
    pen.poly([(0, 700), (240, 662), (560, 688), (1024, 650), (1024, 1024),
              (0, 1024)], fill=(240, 247, 253))
    pen.line([(0, 700), (240, 662), (560, 688), (1024, 650)],
             (255, 255, 255), 6)
    # soft blue drifts / shadows
    for box in [(-80, 880, 420, 1010), (560, 900, 1120, 1030),
                (120, 760, 520, 830)]:
        pen.ellipse(box, fill=(216, 232, 247, 150))

    # tiny village on the hill, warm windows
    for hx, hw, hh, roof in [(352, 74, 52, (120, 60, 70)), (452, 58, 42, (70, 90, 130)),
                             (528, 66, 48, (120, 60, 70))]:
        hy = 634 - hh
        pen.rrect([hx, hy, hx + hw, 640], 4, fill=(52, 62, 96), outline=INK, width=3)
        pen.poly([(hx - 8, hy + 4), (hx + hw + 8, hy + 4), (hx + hw / 2, hy - 34)],
                 fill=roof, outline=INK, width=3)
        pen.line([(hx - 8, hy + 4), (hx + hw / 2, hy - 34), (hx + hw + 8, hy + 4)],
                 (240, 247, 253), 5)
        for wx in (hx + 12, hx + hw - 26):
            pen.rrect([wx, hy + 16, wx + 14, hy + 32], 2, fill=(255, 205, 110))
    pen.line(bez((560, 596), (548, 560), (566, 528)), (235, 242, 250, 150), 9)
    pen.circle(570, 516, 13, fill=(235, 242, 250, 130))
    pen.circle(584, 492, 17, fill=(235, 242, 250, 100))

    # side pines framing the scene, with lights
    for x, base, h in [(52, 800, 330), (978, 790, 360)]:
        pine(pen, x, base, h, (26, 92, 70))
        pine(pen, x, base, h * 0.98, (32, 110, 82), snow=False)
        cols = [(235, 70, 70), (250, 196, 64), (90, 200, 235), (250, 140, 190)]
        for i in range(9):
            t = i / 8
            lx = x + math.sin(t * 9 + x) * h * 0.16 * (1 - t * 0.6)
            ly = base - h * 0.18 - t * h * 0.95
            pen.circle(lx, ly, 7, fill=cols[i % 4], outline=INK, width=2)

    # warm lantern glow pool centre stage
    glow2 = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    gp2 = Pen(ImageDraw.Draw(glow2))
    gp2.ellipse([120, 560, 940, 1010], fill=(255, 205, 130, 66))
    blurred = glow2.filter(ImageFilter.GaussianBlur(sc(60)))
    img.paste(blurred, (0, 0), blurred)
    pen = Pen(ImageDraw.Draw(img, "RGBA"))

    # ============================================================
    # SLEIGH (right, waiting, loaded) — drawn before Santa/reindeer
    # ============================================================
    # ground shadow
    pen.ellipse([640, 838, 1005, 892], fill=(170, 198, 228, 170))
    # sack of gifts
    pen.ellipse([742, 470, 968, 700], fill=(146, 96, 58), outline=INK, width=6)
    pen.ellipse([770, 500, 930, 660], fill=(164, 112, 70))
    gift(pen, 790, 428, 92, 78, (214, 48, 60), (250, 214, 110))
    gift(pen, 876, 452, 78, 66, (42, 140, 120), (250, 240, 210))
    gift(pen, 828, 392, 70, 60, (70, 110, 200), (250, 150, 170))
    # candy cane poking out
    pen.line(bez((930, 500), (962, 420), (920, 398)), (245, 245, 245), 17)
    for t in (0.15, 0.4, 0.65, 0.88):
        pts = bez((930, 500), (962, 420), (920, 398))
        px_, py_ = pts[int(t * 24)]
        pen.line([(px_ - 8, py_ + 5), (px_ + 8, py_ - 5)], (214, 48, 60), 8)
    pen.line(bez((930, 500), (962, 420), (920, 398)), INK, 2)
    # sleigh body: swooping red hull
    hull = [(648, 640), (700, 596), (820, 578), (950, 596), (992, 640),
            (972, 716), (900, 752), (730, 752), (664, 716)]
    pen.poly(hull, fill=(198, 40, 52), outline=INK, width=6)
    pen.poly([(664, 700), (972, 700), (900, 752), (730, 752)],
             fill=(168, 30, 44))
    # gold trim + curl at the front (left end faces the reindeer)
    pen.line(bez((648, 640), (700, 596), (820, 578)) +
             bez((820, 578), (920, 580), (992, 640))[1:], (250, 196, 64), 10)
    pen.arc([596, 576, 676, 656], 90, 400, (250, 196, 64), 13)
    pen.arc([596, 576, 676, 656], 90, 400, INK, 3)
    pen.circle(636, 576, 13, fill=(250, 196, 64), outline=INK, width=4)
    # seat cushion + lantern hanging at front
    pen.rrect([712, 592, 806, 628], 16, fill=(46, 120, 84), outline=INK, width=5)
    pen.line([(978, 628), (978, 668)], INK, 5)
    pen.rrect([954, 668, 1002, 728], 8, fill=(70, 54, 40), outline=INK, width=4)
    pen.rrect([964, 678, 992, 718], 6, fill=(255, 214, 110))
    pen.circle(978, 698, 9, fill=(255, 246, 200))
    # runners + struts
    for yy in (800, 838):
        pen.line([(618, yy - 26)] + bez((640, yy), (820, yy + 16), (1002, yy - 8)),
                 (120, 84, 50), 11)
        pen.line([(618, yy - 26)] + bez((640, yy), (820, yy + 16), (1002, yy - 8)),
                 (250, 196, 64), 4)
    for x in (700, 800, 900):
        pen.capsule((x, 748), (x - 8, 812), 12, (120, 84, 50), INK, 3)
    # garland of bells along hull
    for i in range(6):
        bx = 700 + i * 52
        by = 724 + math.sin(i * 1.1) * 8
        bell(pen, bx, by, 12)

    # loose traces: one attached line sagging from sleigh toward reindeer,
    # the other dropped in the snow (the half-done job)
    pen.line(bez((660, 690), (560, 760), (470, 742)), (110, 66, 38), 9)
    pen.line(bez((660, 720), (540, 852), (392, 856)), (110, 66, 38), 9)
    bell(pen, 520, 828, 12)
    bell(pen, 452, 850, 12)

    # ============================================================
    # REINDEER — sprawled on its back, centre-left, BIG
    # ============================================================
    pen.ellipse([96, 820, 640, 916], fill=(170, 198, 228, 180))
    BROWN = (166, 106, 64)
    BROWN_D = (132, 80, 46)
    CREAM = (250, 232, 200)

    # all four legs kicked up in the air (far pair darker, behind body)
    pen.capsule((448, 714), (528, 616), 36, BROWN_D, INK, 4)     # hind far
    pen.capsule((528, 616), (492, 512), 29, BROWN_D, INK, 4)
    pen.circle(528, 616, 19, fill=BROWN_D, outline=INK, width=4)
    rotated_ellipse(img, 486, 492, 30, 20, 24, (70, 50, 44), INK, 4)
    pen.capsule((330, 702), (306, 592), 35, BROWN_D, INK, 4)     # front far
    pen.capsule((306, 592), (368, 516), 28, BROWN_D, INK, 4)
    pen.circle(306, 592, 18, fill=BROWN_D, outline=INK, width=4)
    rotated_ellipse(img, 380, 500, 28, 19, -36, (70, 50, 44), INK, 4)
    pen = Pen(ImageDraw.Draw(img, "RGBA"))

    # tail puff
    pen.circle(556, 752, 34, fill=CREAM, outline=INK, width=5)
    pen.circle(540, 730, 22, fill=(255, 246, 228))

    # body: big tilted oval, belly up
    rotated_ellipse(img, 372, 748, 196, 104, -7, BROWN, INK, 6)
    pen = Pen(ImageDraw.Draw(img, "RGBA"))
    # cream belly patch
    rotated_ellipse(img, 382, 736, 126, 62, -7, CREAM)
    pen = Pen(ImageDraw.Draw(img, "RGBA"))
    # belly shading + a round tummy highlight
    rotated_ellipse(img, 428, 762, 92, 40, -7, (244, 218, 178))
    pen = Pen(ImageDraw.Draw(img, "RGBA"))

    # near legs draped / flopped
    pen.capsule((478, 752), (562, 664), 40, BROWN, INK, 4)       # hind near
    pen.capsule((562, 664), (528, 562), 31, BROWN, INK, 4)
    pen.circle(562, 664, 21, fill=BROWN, outline=INK, width=4)
    rotated_ellipse(img, 522, 540, 31, 21, 18, (70, 50, 44), INK, 4)
    pen = Pen(ImageDraw.Draw(img, "RGBA"))
    pen.capsule((272, 758), (238, 656), 38, BROWN, INK, 4)       # front near
    pen.capsule((238, 656), (274, 570), 30, BROWN, INK, 4)       # flops sideways
    pen.circle(238, 656, 20, fill=BROWN, outline=INK, width=4)
    rotated_ellipse(img, 282, 550, 29, 20, -28, (70, 50, 44), INK, 4)
    pen = Pen(ImageDraw.Draw(img, "RGBA"))

    # --- harness HALF ON: red chest strap buckled with bells,
    #     second strap undone, dangling off the belly into the snow ---
    strap1 = bez((292, 652), (330, 748), (308, 850))
    pen.line(strap1, INK, 32)
    pen.line(strap1, (198, 40, 52), 25)
    for bx, by in [(306, 700), (320, 756), (312, 810)]:
        bell(pen, bx, by, 14)
    pen.rrect([292, 732, 340, 776], 8, fill=(250, 196, 64), outline=INK, width=4)
    pen.rrect([304, 742, 328, 766], 5, fill=(198, 40, 52))
    # second strap: half across the belly, then undone and dangling off
    strap2 = bez((408, 656), (452, 724), (470, 800)) + bez((470, 800), (478, 856), (528, 868))[1:]
    pen.line(strap2, INK, 30)
    pen.line(strap2, (198, 40, 52), 23)
    bell(pen, 438, 706, 13)
    bell(pen, 466, 786, 13)
    pen.rrect([520, 848, 570, 892], 8, fill=(250, 196, 64), outline=INK, width=4)
    pen.rrect([533, 858, 557, 882], 5, fill=(240, 247, 253))
    # collar half over one ear side: strap loop near neck, askew
    pen.arc([150, 596, 300, 716], 300, 150, (198, 40, 52), 22)
    bell(pen, 196, 700, 13)

    # --- head flopped sideways on a gift-box pillow (left) ---
    gift(pen, 66, 776, 118, 84, (42, 140, 120), (250, 214, 110))
    # neck
    pen.capsule((238, 716), (176, 688), 74, BROWN, INK, 4)
    # antlers (behind head): one up, one squashed into the snow
    ANTLER = (196, 152, 102)
    for pts, wdt in [([(168, 600), (140, 512), (128, 428)], 15),
                     ([(146, 540), (96, 500)], 11),
                     ([(136, 472), (88, 452)], 10),
                     ([(130, 436), (150, 386)], 9),
                     ([(212, 596), (252, 516), (286, 452)], 15),
                     ([(240, 540), (292, 512)], 11),
                     ([(268, 486), (318, 478)], 10),
                     ([(284, 458), (300, 408)], 9)]:
        pen.line(pts, INK, wdt + 7)
        pen.line(pts, ANTLER, wdt)
    # tangled string of Christmas lights in the antlers (fresh gag)
    wire = bez((96, 500), (200, 430), (318, 478), 32)
    pen.line(wire, (40, 80, 60), 4)
    cols = [(235, 70, 70), (250, 196, 64), (90, 200, 235),
            (120, 230, 140), (250, 140, 190)]
    for i in range(0, 33, 4):
        x, y = wire[i]
        pen.circle(x, y + 12, 9, fill=cols[(i // 4) % 5], outline=INK, width=2)
    # ears
    rotated_ellipse(img, 128, 648, 44, 20, 38, BROWN_D, INK, 4)
    rotated_ellipse(img, 252, 632, 42, 19, -32, BROWN_D, INK, 4)
    pen = Pen(ImageDraw.Draw(img, "RGBA"))
    rotated_ellipse(img, 132, 650, 26, 11, 38, (244, 196, 178))
    rotated_ellipse(img, 248, 634, 24, 10, -32, (244, 196, 178))
    pen = Pen(ImageDraw.Draw(img, "RGBA"))
    # head
    rotated_ellipse(img, 188, 678, 92, 78, 14, BROWN, INK, 6)
    pen = Pen(ImageDraw.Draw(img, "RGBA"))
    # muzzle (cream, pointing left-down), mouth open, tongue lolling
    rotated_ellipse(img, 124, 716, 56, 42, 18, CREAM, INK, 5)
    pen = Pen(ImageDraw.Draw(img, "RGBA"))
    pen.ellipse([92, 726, 150, 764], fill=(120, 52, 58), outline=INK, width=4)
    rotated_ellipse(img, 108, 772, 17, 30, -14, (240, 130, 150), INK, 4)
    pen = Pen(ImageDraw.Draw(img, "RGBA"))
    pen.line([(108, 748), (104, 788)], (208, 96, 120), 4)
    # glowing red nose
    nglow = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    Pen(ImageDraw.Draw(nglow)).circle(84, 688, 52, fill=(255, 80, 70, 120))
    nb = nglow.filter(ImageFilter.GaussianBlur(sc(18)))
    img.paste(nb, (0, 0), nb)
    pen = Pen(ImageDraw.Draw(img, "RGBA"))
    pen.circle(84, 688, 27, fill=(228, 44, 52), outline=INK, width=5)
    pen.circle(74, 678, 9, fill=(255, 170, 160))
    # closed happy eye (curved) + eyebrow, rosy cheek
    pen.arc([158, 640, 214, 684], 15, 165, INK, 7)
    pen.arc([164, 622, 210, 652], 200, 330, BROWN_D, 6)
    pen.circle(216, 706, 17, fill=(244, 150, 130, 170))
    # Santa hat slipped over one antler, pom-pom drooping
    pen.poly([(196, 612), (268, 556), (322, 596), (300, 640), (214, 648)],
             fill=(198, 40, 52), outline=INK, width=5)
    pen.capsule((206, 640), (302, 628), 30, (252, 248, 240), INK, 4)
    pen.circle(322, 600, 21, fill=(252, 248, 240), outline=INK, width=4)

    # sleep bubbles + snore puffs (no letters)
    for x, y, r, a in [(128, 596, 12, 190), (162, 546, 18, 175),
                       (210, 488, 26, 155), (272, 420, 36, 130)]:
        pen.circle(x, y, r, fill=(220, 240, 255, a), outline=(255, 255, 255, 200), width=3)
        pen.circle(x - r * 0.35, y - r * 0.35, r * 0.28, fill=(255, 255, 255, 220))
    for x, y, r in [(52, 742, 15), (30, 712, 11)]:
        pen.circle(x, y, r, fill=(255, 255, 255, 170))

    # alarm clock ringing, ignored, half-buried by the pillow
    pen.ellipse([16, 852, 118, 954], fill=(250, 240, 220), outline=INK, width=6)
    pen.circle(34, 846, 20, fill=(250, 196, 64), outline=INK, width=4)
    pen.circle(100, 846, 20, fill=(250, 196, 64), outline=INK, width=4)
    pen.circle(67, 903, 8, fill=INK)
    pen.line([(67, 903), (67, 866)], INK, 7)          # minute hand up
    pen.line([(67, 903), (92, 918)], (198, 40, 52), 7)  # hour hand
    for ang in (200, 245, 290, 335):
        x1 = 67 + 62 * math.cos(math.radians(ang))
        y1 = 903 + 62 * math.sin(math.radians(ang))
        x2 = 67 + 80 * math.cos(math.radians(ang))
        y2 = 903 + 80 * math.sin(math.radians(ang))
        pen.line([(x1, y1), (x2, y2)], (250, 214, 110), 6)
    # tipped coffee mug + spilled puddle, untouched carrot
    pen.ellipse([252, 896, 392, 934], fill=(120, 76, 48, 200))
    pen.rrect([330, 862, 392, 912], 10, fill=(70, 110, 200), outline=INK, width=5)
    pen.arc([384, 868, 424, 906], 270, 90, INK, 7)
    pen.poly([(430, 918), (512, 894), (516, 916), (438, 936)],
             fill=(242, 128, 44), outline=INK, width=4)
    pen.line([(512, 902), (544, 878)], (52, 150, 80), 8)
    pen.line([(514, 910), (550, 900)], (52, 150, 80), 8)

    # ============================================================
    # SANTA — standing between reindeer and sleigh, arms crossed,
    # tapping one foot, pocket watch dangling, deeply unimpressed
    # ============================================================
    pen.ellipse([540, 862, 700, 904], fill=(170, 198, 228, 180))
    SX = 636
    # legs: one planted, one toe-tapping (heel up, motion arcs)
    pen.capsule((SX - 26, 742), (SX - 34, 848), 40, (178, 34, 46), INK, 4)
    pen.capsule((SX + 30, 742), (SX + 66, 828), 40, (178, 34, 46), INK, 4)
    # boots
    pen.poly([(SX - 58, 846), (SX - 8, 846), (SX - 8, 878), (SX - 66, 878),
              (SX - 66, 862)], fill=(52, 40, 40), outline=INK, width=4)
    rotated_ellipse(img, SX + 84, 846, 34, 17, -24, (52, 40, 40), INK, 4)
    pen = Pen(ImageDraw.Draw(img, "RGBA"))
    for r in (26, 44):
        pen.arc([SX + 84 - r, 846 - r, SX + 84 + r, 846 + r], 300, 60,
                (250, 214, 110), 5)
    # big round belly coat
    rotated_ellipse(img, SX, 648, 92, 118, 0, (204, 42, 54), INK, 6)
    pen = Pen(ImageDraw.Draw(img, "RGBA"))
    pen.line([(SX, 552), (SX, 748)], (252, 248, 240), 22)      # fur trim
    pen.line([(SX - 84, 700), (SX + 84, 700)], (52, 40, 40), 30)  # belt
    pen.rrect([SX - 26, 680, SX + 26, 722], 7, outline=(250, 196, 64), width=10)
    pen.arc([SX - 92, 716, SX + 92, 786], 15, 165, (252, 248, 240), 20)
    # arms crossed tight over chest
    pen.capsule((SX - 78, 586), (SX + 52, 660), 42, (190, 36, 50), INK, 4)
    pen.capsule((SX + 78, 586), (SX - 52, 660), 42, (204, 42, 54), INK, 4)
    pen.line([(SX - 70, 610), (SX + 44, 676)], (150, 26, 38), 5)
    pen.circle(SX + 58, 662, 19, fill=(252, 248, 240), outline=INK, width=4)
    pen.circle(SX - 58, 662, 19, fill=(252, 248, 240), outline=INK, width=4)
    pen.circle(SX + 74, 672, 15, fill=(250, 205, 170), outline=INK, width=3)
    pen.circle(SX - 74, 672, 15, fill=(250, 205, 170), outline=INK, width=3)
    # pocket watch dangling from crossed arm on its chain
    pen.line(bez((SX + 66, 676), (SX + 104, 716), (SX + 96, 756)), (250, 196, 64), 5)
    pen.circle(SX + 96, 782, 27, fill=(250, 214, 110), outline=INK, width=5)
    pen.circle(SX + 96, 782, 19, fill=(252, 248, 238))
    pen.line([(SX + 96, 782), (SX + 96, 768)], INK, 4)
    pen.line([(SX + 96, 782), (SX + 108, 788)], (198, 40, 52), 4)
    # head: beard, grumpy face looking down at reindeer (to his left)
    pen.ellipse([SX - 62, 452, SX + 62, 600], fill=(252, 248, 240),
                outline=INK, width=5)
    for dx, dy, r in [(-44, 566, 26), (0, 584, 30), (44, 566, 26)]:
        pen.circle(SX + dx, dy, r, fill=(252, 248, 240))
    pen.ellipse([SX - 46, 438, SX + 46, 534], fill=(250, 205, 170),
                outline=INK, width=5)
    # moustache + beard over chin
    pen.ellipse([SX - 48, 498, SX + 2, 540], fill=(252, 248, 240))
    pen.ellipse([SX - 2, 498, SX + 48, 540], fill=(252, 248, 240))
    pen.circle(SX - 6, 500, 13, fill=(244, 160, 140), outline=INK, width=3)
    pen.circle(SX - 38, 508, 12, fill=(244, 150, 130, 170))
    pen.circle(SX + 30, 508, 12, fill=(244, 150, 130, 170))
    # eyes half-lidded, glancing left/down; raised eyebrow
    for ex in (SX - 24, SX + 18):
        pen.ellipse([ex - 11, 468, ex + 11, 492], fill=(255, 255, 255),
                    outline=INK, width=3)
        pen.circle(ex - 5, 484, 5, fill=INK)
        pen.line([(ex - 12, 472), (ex + 12, 472)], INK, 5)
    pen.line([(SX - 38, 456), (SX - 12, 448)], (252, 248, 240), 9)
    pen.line([(SX + 6, 448), (SX + 32, 458)], (252, 248, 240), 9)
    # flat unimpressed mouth peeking under moustache
    pen.line([(SX - 18, 534), (SX + 10, 534)], (150, 84, 70), 5)
    # hat
    pen.poly([(SX - 54, 458), (SX - 6, 382), (SX + 44, 388), (SX + 98, 430),
              (SX + 62, 458), (SX + 18, 434)], fill=(204, 42, 54), outline=INK, width=5)
    pen.capsule((SX - 56, 452), (SX + 56, 452), 30, (252, 248, 240), INK, 4)
    pen.circle(SX + 100, 434, 21, fill=(252, 248, 240), outline=INK, width=4)

    # loose trace sagging from the sleigh to the undone buckle in the snow
    trace = bez((684, 742), (634, 856), (570, 866))
    pen.line(trace, INK, 11)
    pen.line(trace, (110, 66, 38), 7)
    bell(pen, 628, 842, 12)

    # --- falling snow, foreground ---
    for _ in range(220):
        x, y = rng.uniform(0, 1024), rng.uniform(0, 1024)
        r = rng.uniform(2, 5.5)
        pen.circle(x, y, r, fill=(255, 255, 255, rng.randint(110, 230)))
    # sparkle drifts
    for _ in range(40):
        x, y = rng.uniform(20, 1000), rng.uniform(730, 1000)
        pen.circle(x, y, 2.4, fill=(255, 255, 255, 230))

    return img.resize((1024, 1024), Image.LANCZOS)


def main():
    img = draw()
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        out_dir = Path("out")
        out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "entry.png"
    img.save(path, format="PNG", optimize=True)
    print("wrote", path)


if __name__ == "__main__":
    main()
