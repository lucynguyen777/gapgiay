"""Vector teaching marks and ink details, projected through the paper camera."""

from functools import lru_cache
from math import cos, pi, sin

import numpy as np
from PIL import ImageDraw, ImageFont

from paper import FOLDS, STARTS, ease, xyz

INK = "#163b43"
DARK = "#37262b"
RED = "#ce3c40"
CREAM = "#fffaf0"


@lru_cache(maxsize=64)
def font(size, display=False):
    name = "Fraunces" if display else "Nunito"
    f = ImageFont.truetype(".cache/" + name + ".ttf", size)
    f.set_variation_by_axes([44, 720, 80, 1] if display else [820])
    return f


def star(d, x, y, r, fill):
    points = [
        (x + r * k * cos(i * pi / 4), y + r * k * sin(i * pi / 4) * 1.26)
        for i, k in enumerate([1, 0.32] * 4)
    ]
    d.polygon(points, fill)


def face(d, cam):
    t = 48 if cam.intro else cam.time
    s = cam.scale

    def at(x, y):
        return tuple(cam.project([x, y, 3.0]))

    def circle(x, y, r, c, aspect=1):
        u, v = at(x, y)
        if r > 0.05:
            d.ellipse((u - s * r, v - s * r * aspect, u + s * r, v + s * r * aspect), c)

    def path(points, width, color):
        d.line([at(*p) for p in points], color, max(1, round(s * width)), joint="curve")

    # Draw eye highlights, cheek marks and the two arcs of the mouth in order.
    for side, when in [(-1, 40.0), (1, 40.38)]:
        a = ease(t, when, when + 0.32)
        if a:
            x = side * 32
            circle(x, -52, 8.4 * a, DARK, 1.11)
            circle(x - 2.5, -49.2, 2.4 * a, CREAM)
            circle(x + 2.8, -54, 1.05 * a, CREAM)
    u = ease(t, 40.95, 41.36)
    if u:
        # A rounded triangular nose.
        points = [
            (u * 11 * sin(q) * (1 + 0.37 * cos(q)), -84 + u * 7 * cos(q))
            for q in np.linspace(0, 2 * pi, 48)
        ]
        d.polygon([at(*p) for p in points], DARK)
        circle(-3, -81.2, u * 1.8, "#ae8580", 0.6)
    v = ease(t, 41.45, 41.75)
    if v:
        path([(0, -89), (0, -89 - 6 * v)], 2.4, DARK)
    for side in [-1, 1]:
        a = ease(t, 41.72 if side == -1 else 42.05, 42.08 if side == -1 else 42.44)
        if a:
            path(
                [
                    (side * 14 * q, -95 - 4.4 * sin(pi * q) + q)
                    for q in np.linspace(0, a, 30)
                ],
                2.35,
                DARK,
            )
        b = ease(t, 42.4, 42.92)
        if b:
            circle(side * 43, -67, 9 * b, "#f38861", 0.54)
            for dx, dy in [(19, 74), (23, 77), (24, 72)]:
                circle(side * dx, -dy, 1.05 * b, "#9f512d")
    burst = 1 if cam.intro else ease(t, 42.8, 43.35)
    for i, (x, y, r) in enumerate(
        [(-130, -14, 7), (-119, 2, 4), (127, -76, 7), (116, -86, 3.7)]
    ):
        if burst:
            a, b = at(x, y)
            star(d, a, b, r * s * burst * (1 + 0.15 * sin(cam.time * 4 + i)), CREAM)


def guide(d, cam, t):
    R = cam.ratio

    def line(p, col, w):
        d.line([tuple(x) for x in p], col, max(1, round(w * R)), joint="curve")

    def dot(p, r, col):
        x, y = p
        d.ellipse((x - r * R, y - r * R, x + r * R, y + r * R), col)

    def dash(p, q):
        n = max(2, round(np.linalg.norm(p - q) / (28 * R)))
        for i in range(n):
            a, b = p + (q - p) * i / n, p + (q - p) * (i + 0.57) / n
            line([a, b], CREAM, 8)
            line([a, b], INK, 4)

    def arrow(p, q, bend, amount):
        unit = q - p
        unit /= np.linalg.norm(unit)
        perp = np.array([-unit[1], unit[0]])
        curve = [
            p + (q - p) * a + perp * bend * R * 4 * a * (1 - a)
            for a in np.linspace(0, amount, 60)
        ]
        tip = curve[-1]
        u = tip - curve[-2]
        u /= np.linalg.norm(u)
        v = np.array([-u[1], u[0]])
        for c, w in ((CREAM, 15), (RED, 8)):
            line(curve, c, w)
            line(
                [tip + R * (-25 * u - 16 * v), tip, tip + R * (-25 * u + 16 * v)], c, w
            )

    def screen(pt):
        return cam.project(xyz(pt))

    for k, f in enumerate(FOLDS):
        if STARTS[k] <= t < f.start + 0.22:
            a, b = screen(f.a), screen(f.b)
            dash(a, b)
            dest = cam.project(f.point(1.0))
            dot(dest, 13, CREAM)
            dot(dest, 8, RED)
            if t < f.start - 0.03:
                start = screen(f.tip)
                u = ease(t, STARTS[k] + 0.03, f.start - 0.48)
                if u > 0.02:
                    delta = dest - start
                    arrow(
                        start + 0.12 * delta,
                        dest - 0.1 * delta,
                        [122, 90, -90, 55][k],
                        u,
                    )
        if f.end <= t < f.end + 0.4:
            r = ease(t, f.end, f.end + 0.4)
            if r < 0.96:
                p = cam.project(f.point(1.0))
                d.ellipse(
                    [*list(p - R * (12 + 20 * r)), *list(p + R * (12 + 20 * r))],
                    None,
                    CREAM,
                    max(1, round(R * 6 * (1 - r))),
                )
    if 15.0 <= t < 16.85:
        for a in (-1, 1):
            arrow(
                screen((a * 8, 12)),
                screen((a * 126, 12)),
                0,
                0.08 + 0.92 * ease(t, 15, 16.3),
            )
    if 31.5 <= t < 33.22:
        p, q = (cam.project(f.point(1)) for f in FOLDS[1:3])
        dash(p, q)
        for a in (p, q):
            dot(a, 11, CREAM)
            dot(a, 6, RED)


def compose(cam, img, cues):
    t, R = cam.time, cam.ratio
    d = ImageDraw.Draw(img, "RGBA")

    def text(x, y, label, size, color, display=False, anchor="lm"):
        d.text(
            (x * R, y * R),
            label,
            font=font(round(size * R), display),
            fill=color,
            anchor=anchor,
        )

    if cam.intro or t >= 40:
        face(d, cam)
    if cam.intro:
        text(113, 278, "E A S Y    O R I G A M I", 33, INK)
        text(103, 407, "Paper", 161, INK, True)
        text(100, 568, "puppy", 161, INK, True)
        d.line(
            [(113 * R, 705 * R), (475 * R, 692 * R)], "#ea654e", max(1, round(12 * R))
        )
        text(113, 778, "1 square   •   4 folds", 42, INK)
    else:
        n = sum(t >= a for a in STARTS)
        if t >= 39.6:
            label, title = "F I N I S H", "Add a face" if t < 43.5 else "All done!"
        elif n:
            label, title = f"F O L D   {n}   /   4", FOLDS[n - 1].label
        else:
            label, title = "S E T U P", "One square"
        # Keep teaching labels clear of both sleeves as the hands change sides.
        x = 960 if n in (2, 3, 4) and t < 39.6 else 74
        if x == 960:
            text(x, 52, label, 28, INK, anchor="mm")
            text(x, 113, title, 57, INK, True, anchor="mm")
        elif 14.95 <= t < 18.4:
            text(960, 44, "F O L D   1   /   4", 28, INK, anchor="mm")
        else:
            text(x, 71, label, 28, INK)
            text(x - 4, 141, title, 57, INK, True)
        guide(d, cam, t)
    for start, end, line in cues:
        if start <= t < end:
            f = font(round(47 * R))
            width = d.textlength(line, font=f)
            x, y = 960 * R, 975 * R
            d.rounded_rectangle(
                (
                    x - width / 2 - 42 * R,
                    y - 52 * R,
                    x + width / 2 + 42 * R,
                    y + 49 * R,
                ),
                radius=34 * R,
                fill=(17, 47, 55, 239),
            )
            d.text((x, y - 3 * R), line, font=f, fill=CREAM, anchor="mm")
            break
    if 2.75 < t < 3.35:
        d.rectangle(
            (0, 0, img.width, img.height),
            (255, 250, 240, int(255 * (1 - abs(t - 3.05) / 0.3))),
        )
    return img
