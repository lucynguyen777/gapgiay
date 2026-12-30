"""Vector teaching marks and ink details, projected through the paper camera."""

from functools import lru_cache
from math import cos, pi, sin

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from drawing import ENTER, EXIT, STROKES, blink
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
    t = EXIT if cam.intro else cam.time
    s = cam.scale

    def circle(x, y, r, c, aspect=1, z=1.1):
        u, v = cam.project([x, y, z])
        if r > 0.05:
            d.ellipse((u - s * r, v - s * r * aspect, u + s * r, v + s * r * aspect), c)

    for k, stroke in enumerate(STROKES):
        if t < stroke.start:
            break
        xy = stroke.trace(t)
        if k < 2 and t >= stroke.end:
            side = k * 2 - 1
            x = 32 * side
            h = blink(cam.time)
            xy[:, 1] = -52 + (xy[:, 1] + 52) * h
        screen = cam.project(np.c_[xy, np.full(len(xy), stroke.height)])
        if not cam.intro and t <= stroke.end:
            cam.ink = screen[-1].astype(int)
        d.line(
            list(map(tuple, screen)),
            DARK,
            max(1, round(stroke.width * s)),
            joint="curve",
        )
        for a, b in xy[[0, -1]]:
            circle(a, b, stroke.width * 0.5, DARK, z=stroke.height)
        if k < 2 and t >= stroke.end:
            glint = ease(t, stroke.end, stroke.end + 0.16) * h
            circle(x - 2.5, -52 + 2.8 * h, 2.35 * glint, CREAM)
            circle(x + 2.8, -52 - 2 * h, 1.05 * glint, CREAM)
        if k == 2 and t >= stroke.end:
            circle(-3, -81.2, 1.8, "#ae8580", 0.6, stroke.height)
    blush = ease(t, EXIT - 0.75, EXIT - 0.12)
    for side in (-1, 1):
        circle(side * 43, -67, 9 * blush, "#f38861", 0.54)
        for dx, dy in [(19, 74), (23, 77), (24, 72)]:
            circle(side * dx, -dy, 1.05 * blush, "#9f512d")
    burst = 1 if cam.intro else ease(t, EXIT - 0.15, EXIT + 0.37)
    for i, (x, y, r) in enumerate(
        [(-130, -14, 7), (-119, 2, 4), (127, -76, 7), (116, -86, 3.7)]
    ):
        if burst:
            a, b = cam.project([x, y, 3])
            star(d, a, b, r * s * burst * (1 + 0.22 * sin(cam.time * 4 + i)), CREAM)


def on_paper(img, cam, marks=True):
    # Restore the exact visible silhouettes from the depth buffer, including
    # jewellery, fingertip enamel and the pen. Text is laid out separately.
    t = cam.time
    if not cam.intro and (
        t < STARTS[0]
        or (
            t < ENTER
            and not (
                15 <= t <= 16.85
                or 31.5 <= t <= 33.22
                or any(a <= t <= f.end + 0.4 for a, f in zip(STARTS, FOLDS))
            )
        )
    ):
        return
    source = img.copy()
    layer = ImageDraw.Draw(img, "RGBA")
    if cam.intro or t >= ENTER:
        face(layer, cam)
    elif marks:
        guide(layer, cam, t)
    img.paste(source, mask=Image.fromarray(cam.material > 0))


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
                screen((a * 8, 25)),
                screen((a * 126, 25)),
                0,
                0.08 + 0.92 * ease(t, 15, 16.3),
            )
    if 31.5 <= t < 33.22:
        p, q = (cam.project(f.point(1)) for f in FOLDS[1:3])
        dash(p, q)
        for a in (p, q):
            dot(a, 11, CREAM)
            dot(a, 6, RED)


def wrap(line, f, width):
    lines = [""]
    for word in line.split():
        current = (lines[-1] + " " + word).strip()
        if f.getlength(current) > width and lines[-1]:
            lines.append(word)
        else:
            lines[-1] = current
    if len(lines) == 2:
        words = line.split()
        candidates = [
            [" ".join(words[:i]), " ".join(words[i:])] for i in range(1, len(words))
        ]
        lines = min(candidates, key=lambda pair: max(f.getlength(q) for q in pair))
    return lines


def caption(draw, cam, line, x, y, max_width, size):
    r = cam.ratio
    f = font(round(size * r))
    lines = wrap(line, f, (max_width - 68) * r)
    w = max(f.getlength(q) for q in lines) + 68 * r
    step = round(size * r * 1.23)
    h = len(lines) * step + 36 * r
    x, y = x * r, y * r
    box = (x - w / 2, y - h / 2, x + w / 2, y + h / 2)
    cam.caption_box = tuple(map(round, box))
    cam.action.append(box[2:])
    draw.rounded_rectangle(box, radius=29 * r, fill=(17, 47, 55, 241))
    for i, q in enumerate(lines):
        draw.text(
            (x, y + step * (i - (len(lines) - 1) * 0.5) - 2 * r),
            q,
            font=f,
            fill=CREAM,
            anchor="mm",
        )


def diagram(d, t, x, y, r):
    """A small hand-free view of the setup and first hinge."""
    fold = t >= STARTS[0]
    rot = pi / 4 * (1 - ease(t, 6.45, 7.85))

    def at(a, b):
        return (
            x + r * (a * cos(rot) + b * sin(rot)),
            y + r * (-a * sin(rot) + b * cos(rot)),
        )

    p = [at(0, 0 if fold else -1), at(1, 0), at(0, 1), at(-1, 0)]
    d.polygon(p, fill="#ffe5ba", outline="#f0ac61", width=max(1, round(r * 0.017)))
    if fold:
        u = FOLDS[0].progress(t)
        a = -cos(pi * u)
        d.polygon([p[3], p[1], at(0, a)], "#ffbc54" if a > 0 else "#ffedcd")
        for i in range(-9, 10):
            d.line(
                [at(i / 10, 0), at(i / 10 + 0.058, 0)], INK, max(1, round(0.022 * r))
            )
        if u < 0.42:
            d.line(
                [at(0, -0.74), at(0.22, -0.25), at(0.22, 0.25), at(0, 0.68)],
                RED,
                round(0.043 * r),
                joint="curve",
            )
            d.polygon([at(-0.02, 0.77), at(0.22, 0.58), at(-0.04, 0.48)], RED)
    else:
        d.line([p[0], p[1], p[2]], "#efa34b", max(1, round(0.027 * r)))
        for a, b in (p[3], p[1]):
            d.ellipse((a - 0.052 * r, b - 0.052 * r, a + 0.052 * r, b + 0.052 * r), RED)


def compose(cam, img, cues):
    t, R = cam.time, cam.ratio
    cam.caption_box = None
    on_paper(img, cam)
    d = ImageDraw.Draw(img, "RGBA")

    def text(x, y, label, size, display=False, anchor="mm"):
        f = font(round(size * R), display)
        cam.action.append(d.textbbox((x * R, y * R), label, font=f, anchor=anchor)[2:])
        d.text((x * R, y * R), label, font=f, fill=INK, anchor=anchor)

    line = next((line for a, b, line in cues if a <= t < b), None)
    n = sum(t >= a for a in STARTS)
    if t >= 39.6:
        label, title = "F I N I S H", "Add a face" if t < EXIT else "All done!"
    elif n:
        label, title = f"F O L D   {n}   /   4", FOLDS[n - 1].label
    else:
        label, title = "S E T U P", "One square"
    if cam.vertical:
        # A second tabletop view on a cream vertical page. The outer rail
        # leaves the native player toolbar and bottom controls clear.
        cover = Image.new("L", img.size, 255)
        bounds = tuple(round(x * R) for x in (17, 455, 955, 1519))
        ImageDraw.Draw(cover).rounded_rectangle(bounds, radius=round(47 * R), fill=0)
        img.paste(CREAM, (0, 0, *img.size), cover)
        d = ImageDraw.Draw(img, "RGBA")
        d.line(
            [(60 * R, 1565 * R), (907 * R, 1565 * R)],
            fill="#eadcc8",
            width=round(4 * R),
        )
        for i in range(4):
            x = (60 + 214 * i) * R
            d.rounded_rectangle(
                (x, 1561 * R, x + 204 * R, 1569 * R),
                radius=4 * R,
                fill="#ef785a" if i < n else "#eadcc8",
            )
        if cam.intro:
            text(486, 103, "E A S Y    O R I G A M I", 31)
            text(486, 198, "Paper puppy", 113, True)
            text(486, 300, "1 square   •   4 folds", 40)
        else:
            text(486, 93, label, 32)
            text(486, 180, title, 77, True)
        if line:
            caption(d, cam, line, 486, 389 if cam.intro else 337, 855, 47)
    elif cam.intro:
        text(113, 278, "E A S Y    O R I G A M I", 33, anchor="lm")
        text(103, 407, "Paper", 161, True, "lm")
        text(100, 568, "puppy", 161, True, "lm")
        d.line(
            [(113 * R, 705 * R), (475 * R, 692 * R)], "#ea654e", max(1, round(12 * R))
        )
        text(113, 778, "1 square   •   4 folds", 42, anchor="lm")
        if line:
            caption(d, cam, line, 960, 975, 1760, 47)
    elif cam.column:
        x = 392
        d.rectangle((0, 0, 785 * R, img.height), CREAM)
        text(x, 146, label, 32)
        text(x, 249, title, 75, True)
        diagram(d, t, x * R, 516 * R, 157 * R)
        if line:
            caption(d, cam, line, x, 849, 694, 48)
    elif 33.35 <= t < 39.6:
        text(70, 54, label, 26, anchor="lm")
        text(68, 112, title, 47, True, "lm")
        if line:
            caption(d, cam, line, 1155, 85, 1380, 46)
    else:
        if t < 18.4:
            text(960, 44, label, 28)
        elif n in (2, 3) and t < 39.6:
            text(960, 52, label, 28)
            text(960, 113, title, 57, True)
        else:
            text(74, 71, label, 28, anchor="lm")
            text(70, 141, title, 57, True, "lm")
        if line:
            if 30 <= t < 33.35:
                caption(d, cam, line, 930, 990, 1690, 43)
            else:
                caption(d, cam, line, 960, 975, 1770, 47)
    if 2.75 < t < 3.35:
        d.rectangle(
            (0, 0, img.width, img.height),
            (255, 250, 240, int(255 * (1 - abs(t - 3.05) / 0.3))),
        )
    return img
