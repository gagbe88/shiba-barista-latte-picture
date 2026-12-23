"""Draw a Shiba Inu barista pouring latte art with nothing but the standard library.

The picture is built on a 2048 by 2048 pixel canvas, then box filtered down to
1024 by 1024 for clean edges, and written as a PNG by the small encoder below.
"""

import math
import os
import struct
import zlib

W = H = 1024
S = 2
CW = W * S
CH = H * S

WALL_TOP = (255, 227, 176)
WALL_BOTTOM = (242, 189, 123)
WALL_LINE = (232, 173, 112)
BOARD = (32, 74, 73)
CHALK = (244, 233, 204)
WOOD_TOP = (203, 126, 62)
WOOD_FRONT = (142, 78, 34)
WOOD_EDGE = (233, 163, 94)
WOOD_LINE = (113, 60, 26)
ORANGE = (232, 133, 58)
CREAM = (255, 243, 222)
TEAL = (32, 139, 137)
TEAL_DARK = (20, 103, 103)
TEAL_LIGHT = (62, 172, 167)
INK = (61, 36, 22)
STEEL = (201, 212, 216)
STEEL_LIGHT = (240, 247, 249)
STEEL_DARK = (142, 158, 164)
COFFEE = (104, 58, 28)
CREMA = (176, 112, 62)
LATTE = (255, 249, 235)
PINK = (240, 138, 141)
PINK_DARK = (203, 98, 106)
GOLD = (224, 163, 62)
GOLD_DARK = (176, 116, 34)
GLOW = (255, 238, 190)

buf = bytearray(CW * CH * 3)


def s(value):
    return int(round(value * S))


def px(x, y, color):
    i = (y * CW + x) * 3
    buf[i] = color[0]
    buf[i + 1] = color[1]
    buf[i + 2] = color[2]


def blend(x, y, color, alpha):
    if alpha <= 0 or x < 0 or y < 0 or x >= CW or y >= CH:
        return
    if alpha > 1:
        alpha = 1.0
    i = (y * CW + x) * 3
    inv = 1.0 - alpha
    buf[i] = int(buf[i] * inv + color[0] * alpha)
    buf[i + 1] = int(buf[i + 1] * inv + color[1] * alpha)
    buf[i + 2] = int(buf[i + 2] * inv + color[2] * alpha)


def span(y, x0, x1, color):
    if y < 0 or y >= CH:
        return
    a = max(0, int(round(x0)))
    b = min(CW, int(round(x1)))
    if b <= a:
        return
    i = (y * CW + a) * 3
    buf[i:i + 3 * (b - a)] = bytes(color) * (b - a)


def rect(x0, y0, x1, y1, color):
    for y in range(max(0, s(y0)), min(CH, s(y1))):
        span(y, s(x0), s(x1), color)


def grad_rect(x0, y0, x1, y1, top, bottom):
    ya, yb = max(0, s(y0)), min(CH, s(y1))
    for y in range(ya, yb):
        t = (y - ya) / max(1, yb - ya - 1)
        color = (
            int(top[0] + (bottom[0] - top[0]) * t),
            int(top[1] + (bottom[1] - top[1]) * t),
            int(top[2] + (bottom[2] - top[2]) * t),
        )
        span(y, s(x0), s(x1), color)


def poly(points, color):
    pts = [(x * S, y * S) for x, y in points]
    ymin = max(0, int(math.floor(min(p[1] for p in pts))))
    ymax = min(CH - 1, int(math.ceil(max(p[1] for p in pts))))
    edges = []
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        if y0 != y1:
            edges.append((x0, y0, x1, y1))
    for y in range(ymin, ymax + 1):
        yc = y + 0.5
        xs = []
        for x0, y0, x1, y1 in edges:
            if (y0 <= yc < y1) or (y1 <= yc < y0):
                xs.append(x0 + (yc - y0) * (x1 - x0) / (y1 - y0))
        if len(xs) < 2:
            continue
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i], xs[i + 1], color)


def ellipse_points(cx, cy, rx, ry, rotation=0.0, steps=64):
    rot = math.radians(rotation)
    cos_r, sin_r = math.cos(rot), math.sin(rot)
    pts = []
    for i in range(steps):
        a = 2 * math.pi * i / steps
        x = rx * math.cos(a)
        y = ry * math.sin(a)
        pts.append((cx + x * cos_r - y * sin_r, cy + x * sin_r + y * cos_r))
    return pts


def ellipse(cx, cy, rx, ry, color, rotation=0.0):
    poly(ellipse_points(cx, cy, rx, ry, rotation), color)


def capsule(x0, y0, x1, y1, width, color, alpha=1.0):
    r = width / 2.0
    ax, ay, bx, by = x0 * S, y0 * S, x1 * S, y1 * S
    rr = r * S
    xmin = max(0, int(math.floor(min(ax, bx) - rr)) - 1)
    xmax = min(CW - 1, int(math.ceil(max(ax, bx) + rr)) + 1)
    ymin = max(0, int(math.floor(min(ay, by) - rr)) - 1)
    ymax = min(CH - 1, int(math.ceil(max(ay, by) + rr)) + 1)
    dx, dy = bx - ax, by - ay
    length2 = dx * dx + dy * dy
    rr2 = rr * rr
    for y in range(ymin, ymax + 1):
        py_ = y + 0.5
        for x in range(xmin, xmax + 1):
            px_ = x + 0.5
            if length2 == 0:
                t = 0.0
            else:
                t = ((px_ - ax) * dx + (py_ - ay) * dy) / length2
                t = 0.0 if t < 0 else (1.0 if t > 1 else t)
            ex = ax + dx * t - px_
            ey = ay + dy * t - py_
            if ex * ex + ey * ey <= rr2:
                if alpha >= 1.0:
                    px(x, y, color)
                else:
                    blend(x, y, color, alpha)


def polyline(points, width, color, alpha=1.0):
    for i in range(len(points) - 1):
        capsule(points[i][0], points[i][1], points[i + 1][0], points[i + 1][1], width, color, alpha)


def shape_outline(points, width, color=INK):
    for i in range(len(points)):
        x0, y0 = points[i]
        x1, y1 = points[(i + 1) % len(points)]
        capsule(x0, y0, x1, y1, width, color)


def filled_shape(points, color, outline=INK, width=7):
    poly(points, color)
    if outline:
        shape_outline(points, width, outline)


def outlined_ellipse(cx, cy, rx, ry, color, outline=INK, width=7, rotation=0.0):
    fill = ellipse_points(cx, cy, rx, ry, rotation)
    poly(fill, color)
    if outline:
        shape_outline(fill, width, outline)
    return fill


def glow(cx, cy, radius, color, strength):
    x0 = max(0, s(cx - radius))
    x1 = min(CW, s(cx + radius))
    y0 = max(0, s(cy - radius))
    y1 = min(CH, s(cy + radius))
    rx = radius * S
    for y in range(y0, y1):
        dy = y + 0.5 - cy * S
        for x in range(x0, x1):
            dx = x + 0.5 - cx * S
            d = math.sqrt(dx * dx + dy * dy) / rx
            if d < 1.0:
                a = strength * (1.0 - d) ** 2
                blend(x, y, color, a)


def round_rect_points(x0, y0, x1, y1, r, steps=8):
    pts = []
    corners = [
        (x1 - r, y0 + r, -90, 0),
        (x1 - r, y1 - r, 0, 90),
        (x0 + r, y1 - r, 90, 180),
        (x0 + r, y0 + r, 180, 270),
    ]
    for cx, cy, a0, a1 in corners:
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def round_rect(x0, y0, x1, y1, r, color, outline=None, width=6):
    pts = round_rect_points(x0, y0, x1, y1, r)
    if outline:
        filled_shape(pts, color, outline, width)
    else:
        poly(pts, color)
    return pts


def bean(cx, cy, size, rotation):
    outlined_ellipse(cx, cy, size, size * 0.66, (91, 46, 26), INK, 4, rotation)
    capsule(
        cx - size * 0.55 * math.cos(math.radians(rotation)),
        cy - size * 0.55 * math.sin(math.radians(rotation)),
        cx + size * 0.55 * math.cos(math.radians(rotation)),
        cy + size * 0.55 * math.sin(math.radians(rotation)),
        3.4,
        (58, 28, 16),
    )
    ellipse(cx - size * 0.28, cy - size * 0.3, size * 0.22, size * 0.12, (132, 74, 44), rotation)


def heart_points(cx, cy, width, height, rotation=0.0, steps=48):
    rot = math.radians(rotation)
    cos_r, sin_r = math.cos(rot), math.sin(rot)
    pts = []
    for i in range(steps):
        t = 2 * math.pi * i / steps
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        x = x * width / 32.0
        y = -y * height / 32.0
        pts.append((cx + x * cos_r - y * sin_r, cy + x * sin_r + y * cos_r))
    return pts


def draw_wall():
    grad_rect(0, 0, W, 700, WALL_TOP, WALL_BOTTOM)
    for x in (110, 330, 690, 910):
        rect(x, 0, x + 2, 700, WALL_LINE)
    glow(520, 360, 360, GLOW, 0.75)
    glow(770, 250, 230, GLOW, 0.55)


def draw_menu_board():
    round_rect(58, 44, 372, 268, 18, (128, 78, 42))
    round_rect(70, 56, 360, 256, 14, BOARD, (44, 26, 16), 6)
    round_rect(84, 70, 346, 242, 8, (40, 87, 85))
    rows = [(104, 130, 18), (104, 160, 14), (104, 190, 16), (104, 220, 12)]
    for x, y, w in rows:
        capsule(x, y, x + 62 + w, y, 7, CHALK, 0.92)
        capsule(x + 96 + w, y, x + 150 + w, y, 7, CHALK, 0.55)
    # a chalk cup drawing, no letters
    capsule(258, 210, 258, 228, 5, CHALK, 0.9)
    capsule(258, 228, 288, 228, 5, CHALK, 0.9)
    capsule(288, 210, 288, 228, 5, CHALK, 0.9)
    capsule(288, 216, 302, 216, 5, CHALK, 0.9)
    capsule(302, 216, 302, 224, 5, CHALK, 0.9)
    capsule(302, 224, 288, 224, 5, CHALK, 0.9)
    for x in (252, 266, 280):
        polyline([(x, 200), (x + 4, 192), (x - 2, 186), (x + 3, 178)], 3, CHALK, 0.6)
    rect(84, 96, 346, 99, (74, 119, 114))


def draw_lamp(x, top=138, scale=1.0):
    capsule(x, 0, x, top, 6, (74, 48, 30))
    ellipse(x, top + 4, 12, 6, GOLD_DARK)
    dome = []
    for i in range(31):
        a = math.pi + math.pi * i / 30
        dome.append((x + 74 * scale * math.cos(a), top + 8 + 52 * scale * math.sin(a)))
    dome += [(x + 74 * scale, top + 8), (x - 74 * scale, top + 8)]
    filled_shape(dome, GOLD, INK, 7)
    inner = []
    for i in range(21):
        a = math.pi + math.pi * i / 20
        inner.append((x + 48 * scale * math.cos(a), top + 40 + 26 * scale * math.sin(a)))
    inner += [(x + 48 * scale, top + 40), (x - 48 * scale, top + 40)]
    poly(inner, GOLD_DARK)
    glow(x, top + 70, 110 * scale, GLOW, 0.8)
    outlined_ellipse(x, top + 62, 27 * scale, 14 * scale, (255, 247, 205), INK, 4)
    capsule(x, top + 8, x, top + 20, 10, GOLD_DARK)


def draw_shiba_body():
    body = ellipse_points(505, 585, 232, 190)
    poly(body, ORANGE)
    shape_outline(body, 8)
    outlined_ellipse(505, 600, 128, 158, CREAM, INK, 6)
    bib = round_rect_points(410, 486, 600, 690, 26)
    filled_shape(bib, TEAL, INK, 7)
    capsule(438, 492, 462, 424, 14, TEAL)
    capsule(438, 492, 462, 424, 6, TEAL_LIGHT)
    capsule(572, 492, 548, 424, 14, TEAL)
    capsule(572, 492, 548, 424, 6, TEAL_LIGHT)
    rect(410, 604, 600, 620, TEAL_DARK)
    pocket = round_rect_points(468, 620, 542, 668, 10)
    filled_shape(pocket, TEAL_LIGHT, INK, 5)
    capsule(505, 626, 505, 640, 4, (24, 90, 90))
    charm = heart_points(505, 650, 30, 26)
    filled_shape(charm, CREAM, (24, 90, 90), 3)


def draw_arm_and_paw():
    arm = ellipse_points(704, 512, 118, 46, -33)
    filled_shape(arm, ORANGE, INK, 8)
    capsule(690, 498, 742, 470, 5, (206, 110, 42), 0.7)
    cuff = ellipse_points(788, 474, 27, 44, -33)
    filled_shape(cuff, CREAM, INK, 6)
    polyline([(766, 492), (808, 456)], 4, (216, 188, 152))


def draw_head():
    left_ear = [(330, 250), (344, 128), (410, 210)]
    right_ear = [(610, 228), (636, 112), (690, 218)]
    filled_shape(left_ear, ORANGE, INK, 8)
    filled_shape(right_ear, ORANGE, INK, 8)
    filled_shape([(346, 218), (352, 152), (392, 206)], (240, 196, 164), INK, 5)
    filled_shape([(626, 208), (636, 146), (668, 208)], (240, 196, 164), INK, 5)
    head = ellipse_points(505, 334, 180, 150)
    poly(head, ORANGE)
    shape_outline(head, 8)
    outlined_ellipse(372, 382, 82, 68, CREAM, INK, 6)
    outlined_ellipse(638, 382, 82, 68, CREAM, INK, 6)
    outlined_ellipse(505, 396, 112, 84, CREAM, INK, 6)
    ellipse(505, 298, 84, 60, (245, 166, 96))
    # cap dome, band and brim
    cap = []
    for i in range(31):
        a = math.pi + math.pi * i / 30
        cap.append((505 + 154 * math.cos(a), 262 + 90 * math.sin(a)))
    cap += [(659, 262), (351, 262)]
    filled_shape(cap, TEAL, INK, 8)
    band = [(351, 250), (659, 250), (659, 268), (351, 268)]
    filled_shape(band, TEAL_DARK, INK, 5)
    brim = [(336, 264), (500, 240), (510, 272), (330, 290)]
    filled_shape(brim, TEAL_DARK, INK, 6)
    brim_under = [(344, 276), (498, 258), (502, 272), (342, 288)]
    poly(brim_under, (16, 82, 82))
    capsule(505, 174, 505, 192, 6, TEAL_LIGHT)
    outlined_ellipse(505, 172, 15, 11, CREAM, INK, 4)
    # focused eyes looking down at the pour
    for cx in (438, 572):
        eye = ellipse_points(cx, 341, 25, 22)
        poly(eye, (86, 48, 28))
        lid = ellipse_points(cx, 319, 29, 21)
        poly(lid, ORANGE)
        polyline([(cx - 25, 327), (cx, 336), (cx + 25, 327)], 4, INK)
        ellipse(cx + 7, 347, 7, 8, (255, 255, 255))
        ellipse(cx + 14, 354, 3.2, 3.2, (255, 255, 255))
    # brows angled down toward the nose
    capsule(402, 287, 444, 296, 6, INK)
    capsule(608, 287, 566, 296, 6, INK)
    nose = [(505, 352), (534, 372), (505, 396), (476, 372)]
    filled_shape(nose, (58, 33, 24), (40, 22, 16), 5)
    ellipse(495, 364, 8, 5, (120, 78, 58))
    capsule(505, 396, 505, 406, 4, INK)
    polyline([(505, 406), (488, 414), (476, 410)], 4, INK)
    polyline([(505, 406), (520, 416), (532, 412)], 4, INK)
    tongue = ellipse_points(516, 426, 17, 22, 8)
    filled_shape(tongue, PINK, PINK_DARK, 4)
    capsule(516, 408, 516, 436, 2.4, PINK_DARK)
    ellipse(510, 416, 5, 4, (252, 178, 178))
    for i in range(3):
        y = 382 + i * 12
        capsule(340, y, 300, y - 8 + i * 6, 2.6, INK, 0.8)
        capsule(670, y, 710, y - 8 + i * 6, 2.6, INK, 0.8)
    for cx in (372, 638):
        for i in range(3):
            ellipse(cx - 18 + i * 12, 392, 3, 3, (150, 96, 62))
    for cx in (392, 620):
        ellipse(cx, 404, 26, 14, (247, 173, 154))


def draw_counter():
    rect(0, 656, W, 742, WOOD_TOP)
    rect(0, 656, W, 668, WOOD_EDGE)
    rect(0, 732, W, 742, (166, 94, 44))
    grad_rect(0, 742, W, H, WOOD_FRONT, (112, 58, 25))
    for x in (0, 256, 512, 768, 1024):
        rect(x, 742, x + 3, H, WOOD_LINE)
    for y in (884, 970):
        rect(0, y, W, y + 3, WOOD_LINE)
    panel = round_rect_points(388, 796, 636, 930, 16)
    filled_shape(panel, (158, 90, 42), INK, 6)
    inner = round_rect_points(404, 812, 620, 914, 12)
    filled_shape(inner, (171, 100, 47), (120, 66, 28), 4)
    handle = round_rect_points(472, 852, 552, 874, 11)
    filled_shape(handle, GOLD, INK, 5)
    capsule(478, 860, 546, 860, 5, (255, 230, 166), 0.8)


def draw_saucer_and_cup():
    # shadow and saucer on the counter top
    ellipse(720, 762, 176, 34, (150, 82, 34))
    outlined_ellipse(716, 748, 182, 42, CREAM, INK, 7)
    outlined_ellipse(716, 742, 150, 30, (243, 227, 202), (200, 170, 136), 3)
    # handle behind the cup
    polyline([(834, 682), (872, 690), (880, 718), (862, 738), (834, 736)], 30, INK)
    polyline([(834, 682), (872, 690), (880, 718), (862, 738), (834, 736)], 18, CREAM)
    cup = [(598, 660), (834, 660), (806, 728), (782, 740), (650, 740), (626, 728)]
    filled_shape(cup, CREAM, INK, 8)
    band = [(602, 676), (830, 676), (824, 700), (608, 700)]
    filled_shape(band, TEAL, None)
    capsule(608, 688, 824, 688, 4, TEAL_LIGHT)
    poly([(792, 708), (812, 708), (788, 734), (776, 736)], (231, 208, 178))
    # coffee, crema and the latte heart
    outlined_ellipse(716, 660, 124, 33, CREMA, INK, 5)
    ellipse(716, 662, 112, 28, COFFEE)
    ellipse(684, 654, 58, 11, (132, 76, 38))
    ellipse(714, 650, 18, 6, (240, 226, 204))
    shade = heart_points(720, 666, 112, 62)
    poly(shade, (150, 96, 52))
    latte = heart_points(714, 662, 110, 62)
    poly(latte, LATTE)
    ellipse(692, 648, 10, 6, (255, 255, 255))
    ellipse(736, 648, 10, 6, (255, 255, 255))
    capsule(714, 666, 714, 690, 6, (255, 255, 255), 0.6)


def draw_pitcher():
    cx, cy, ang = 880, 420, -28
    rot = math.radians(ang)
    cos_r, sin_r = math.cos(rot), math.sin(rot)

    def rt(pts):
        out = []
        for x, y in pts:
            out.append((cx + x * cos_r - y * sin_r, cy + x * sin_r + y * cos_r))
        return out

    body = rt([(-58, -80), (56, -80), (46, 70), (-48, 70)])
    filled_shape(body, STEEL, (52, 62, 68), 8)
    spout = rt([(-56, -80), (-112, -40), (-58, -30)])
    filled_shape(spout, STEEL, (52, 62, 68), 7)
    shade = rt([(10, -72), (48, -72), (40, 62), (14, 62)])
    poly(shade, STEEL_DARK)
    highlight = rt([(-42, -68), (-20, -68), (-26, 56), (-40, 56)])
    poly(highlight, STEEL_LIGHT)
    top = ellipse_points(cx - 2, cy - 80, 47, 16, ang)
    filled_shape(top, (246, 250, 250), (52, 62, 68), 5)
    ellipse(cx - 2, cy - 76, 33, 10, (255, 252, 240), ang)
    handle = []
    for i in range(21):
        a = math.radians(-98 + 196 * i / 20)
        hx, hy = 60 + 42 * math.cos(a), 4 + 42 * math.sin(a)
        handle.append((cx + hx * cos_r - hy * sin_r, cy + hx * sin_r + hy * cos_r))
    polyline(handle, 26, (52, 62, 68))
    polyline(handle, 15, STEEL)
    # paw gripping the near side of the pitcher
    outlined_ellipse(806, 452, 42, 35, CREAM, INK, 7, 30)
    for i in range(3):
        capsule(792 + i * 12, 436, 798 + i * 12, 460, 4, (216, 188, 152))


def draw_pour():
    pts = [(762, 437), (757, 486), (743, 540), (729, 594), (717, 646)]
    polyline(pts, 15, (232, 220, 198))
    polyline(pts, 9, LATTE)
    polyline(pts, 4, (255, 255, 255))
    ellipse(716, 650, 14, 5, (255, 255, 255))


def draw_steam():
    for x0, drift in ((618, -14), (672, 10), (726, 18)):
        pts = []
        for i in range(12):
            t = i / 11.0
            pts.append((x0 + drift * math.sin(t * 2.3 * math.pi), 640 - 116 * t))
        polyline(pts, 10, (255, 251, 240), 0.34)
        polyline(pts, 4, (255, 255, 255), 0.62)


def draw_counter_props():
    # croissant on a plate at the left of the counter
    ellipse(206, 760, 112, 24, (150, 82, 34))
    outlined_ellipse(206, 748, 118, 28, (243, 231, 210), INK, 6)
    outlined_ellipse(206, 744, 92, 20, (232, 216, 190), (196, 170, 138), 3)
    outer = []
    for i in range(21):
        a = math.radians(180 + 180 * i / 20)
        outer.append((206 + 92 * math.cos(a), 744 + 54 * math.sin(a)))
    inner = []
    for i in range(21):
        a = math.radians(360 - 180 * i / 20)
        inner.append((206 + 60 * math.cos(a), 744 + 32 * math.sin(a)))
    filled_shape(outer + inner, (216, 148, 62), (118, 66, 28), 6)
    for a in (205, 232, 258, 283, 310, 336):
        r = math.radians(a)
        capsule(
            206 + 84 * math.cos(r), 744 + 48 * math.sin(r),
            206 + 54 * math.cos(r), 744 + 27 * math.sin(r),
            4, (170, 108, 42),
        )
    ellipse(176, 714, 26, 9, (243, 190, 104))
    ellipse(238, 710, 20, 7, (243, 190, 104))
    ellipse(210, 706, 14, 6, (250, 216, 150))
    for cx, cy, size, rot in (
        (58, 700, 18, 20), (100, 716, 16, -30), (316, 700, 17, 12),
        (356, 716, 15, -18), (948, 690, 18, 26), (990, 706, 16, -24),
        (296, 684, 14, 8), (932, 660, 13, -14),
    ):
        bean(cx, cy, size, rot)


def draw():
    draw_wall()
    draw_menu_board()
    draw_lamp(742, 130, 1.0)
    draw_lamp(948, 96, 0.8)
    draw_shiba_body()
    draw_arm_and_paw()
    draw_head()
    draw_counter()
    draw_counter_props()
    draw_saucer_and_cup()
    draw_steam()
    draw_pitcher()
    draw_pour()


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        r0 = (y * 2) * CW
        r1 = (y * 2 + 1) * CW
        o = y * W * 3
        for x in range(W):
            a = (r0 + 2 * x) * 3
            b = (r0 + 2 * x + 1) * 3
            c = (r1 + 2 * x) * 3
            d = (r1 + 2 * x + 1) * 3
            out[o] = (buf[a] + buf[b] + buf[c] + buf[d] + 2) >> 2
            out[o + 1] = (buf[a + 1] + buf[b + 1] + buf[c + 1] + buf[d + 1] + 2) >> 2
            out[o + 2] = (buf[a + 2] + buf[b + 2] + buf[c + 2] + buf[d + 2] + 2) >> 2
            o += 3
    return out


def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def write_png(path, pixels):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw.extend(pixels[y * stride:(y + 1) * stride])
    png = bytearray(b"\x89PNG\r\n\x1a\n")
    png.extend(chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)))
    png.extend(chunk(b"IDAT", zlib.compress(bytes(raw), 9)))
    png.extend(chunk(b"IEND", b""))
    with open(path, "wb") as handle:
        handle.write(png)


def main():
    draw()
    pixels = downsample()
    os.makedirs("/output", exist_ok=True)
    write_png("/output/entry.png", pixels)


if __name__ == "__main__":
    main()
