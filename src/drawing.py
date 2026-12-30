"""One clock for ink, pen travel, nib contact and foley. Units are mm."""

from dataclasses import dataclass
from math import cos, pi, radians, sin

import numpy as np

from hands import X, Y, Z, surface_normals
from motion import settle, unit
from paper import FOLDS, rot

ENTER, EXIT = 39.95, 47.98


@dataclass(frozen=True)
class Stroke:
    start: float
    end: float
    points: np.ndarray
    width: float
    height: float = 1.1

    def trace(self, t):
        # Interpolate by arc length with a brief acceleration at both ends.
        delta = np.linalg.norm(np.diff(self.points, axis=0), axis=1)
        length = np.r_[0, np.cumsum(delta)]
        u = np.clip((t - self.start) / (self.end - self.start), 0, 1)
        distance = length[-1] * (u - 0.65 * sin(2 * pi * u) / (2 * pi))
        i = min(np.searchsorted(length, distance, side="right"), len(delta))
        point = self.points[i - 1] + (self.points[i] - self.points[i - 1]) * (
            (distance - length[i - 1]) / delta[i - 1]
        )
        return np.vstack([self.points[:i], point])


def spiral(x, y, rx, ry, shape=0):
    # Outline first. Pack the inside with the broad side of the same felt tip.
    a = np.linspace(0, 2 * pi * 4, 280)
    r = 1 - np.maximum(0, (a / (2 * pi) - 1) / 3)
    return np.column_stack(
        [x + rx * r * np.sin(a) * (1 + shape * np.cos(a)), y + ry * r * np.cos(a)]
    )


def smile(s):
    u = np.linspace(0, 1, 36)
    return np.column_stack((s * 14 * u, -95 - 4.4 * np.sin(pi * u) + u))


STROKES = (
    Stroke(40.70, 41.77, spiral(-32, -52, 6.9, 7.8), 3.25),
    Stroke(42.24, 43.31, spiral(32, -52, 6.9, 7.8), 3.25),
    Stroke(43.75, 44.98, spiral(0, -84, 9.45, 5.85, 0.37), 3.65, 3.2),
    Stroke(45.12, 45.38, np.array([[0, -89], [0, -95]]), 2.5, 3.2),
    Stroke(45.38, 45.97, smile(-1), 2.5, 3.2),
    Stroke(46.20, 46.86, smile(1), 2.5, 3.2),
)


def pen_tip(t):
    last = ENTER
    origin = np.array([305.0, -153.0, 52.0])
    for stroke in STROKES:
        if t < stroke.start:
            u = settle(t, last, stroke.start)
            dest = np.r_[stroke.points[0], stroke.height]
            lift = min(13.0, np.linalg.norm(dest - origin) * 0.27)
            return origin + (dest - origin) * u + Z * lift * 4 * u * (1 - u)
        if t <= stroke.end:
            return np.r_[stroke.trace(t)[-1], stroke.height]
        last = stroke.end
        origin = np.r_[stroke.points[-1], stroke.height]
    return origin + settle(t, last, EXIT) * np.array([278, -97, 65])


def marker(t):
    """Generate a tipped, lacquered pen with brass ferrules and a rounded cap."""
    tip = pen_tip(t)
    yaw = 75 + 4 * sin(2.1 * t) + 0.06 * tip[0]
    basis = (
        rot(Z, radians(yaw))
        @ rot(Y, radians(15 + 2 * sin(2.8 * t)))
        @ rot(X, radians(-13))
    )
    axis = basis @ unit(np.array([0.0, -0.80, 1.0]))
    u = unit(np.cross(axis, Z))
    v = np.cross(axis, u)
    ink, metal, body, trim = (
        (49, 37, 45),
        (238, 181, 95),
        (20, 97, 105),
        (255, 224, 144),
    )
    profile = [
        (0, 0, ink),
        (0.25, 1.2, ink),
        (3.7, 1.45, ink),
        (4, 2.1, metal),
        (10, 3.2, metal),
        (11, 4.3, body),
        (12, 4.6, body),
        (13, 4.6, metal),
        (14, 4.6, body),
        (80, 4.6, body),
        (82, 4.65, metal),
        (83, 4.65, trim),
        (84, 4.6, body),
        (124, 4.6, body),
        (125, 4.83, metal),
        (127, 4.8, trim),
        (128, 4.7, body),
        (135, 4.5, body),
        (137, 3.7, body),
        (138, 1.8, trim),
        (138.2, 0, metal),
    ]
    a = np.arange(40) * 2 * pi / 40
    circle = np.outer(np.cos(a), u) + np.outer(np.sin(a), v)
    verts = np.vstack([tip + axis * h + r * circle for h, r, col in profile])
    colors = np.repeat([c for _, _, c in profile], len(a), axis=0)
    i = np.arange(len(verts) - len(a))
    j = i // len(a) * len(a) + (i + 1) % len(a)
    faces = np.vstack([np.c_[i, j, i + len(a)], np.c_[j, j + len(a), i + len(a)]])
    return (verts, faces, surface_normals(verts, faces), colors, 7), basis


def writer(hand, t, basis):
    # This pose puts each pad 5.4 bind units from the pen axis. Contact
    # is locked while the wrist rolls around the moving nib.
    grip = pen_tip(t) + 45 * (basis @ unit(np.array([0.0, -0.80, 1.0])))
    return hand.pose(1, grip, 0, 0.45, grip=0.84, t=t, writing=basis)[0]


def flap(t, k, p):
    if k not in (1, 2) or t < EXIT:
        return p
    clock = t - EXIT
    beat = 0.5 - 0.5 * cos(clock * 2 * pi * 1.16 - 0.51 * (k - 1))
    amount = settle(clock, 0, 0.38) * (0.032 + 0.205 * beat)
    # Rotate the displayed packet around the original crease, after folding.
    lifted = FOLDS[k].turn(p - [0, 0, 1], -amount) + [0, 0, 1]
    return lifted


def blink(t):
    closed = max(np.exp(-(((t - c) / 0.088) ** 2)) for c in (48.62, 50.82, 51.16))
    return 1 - 0.91 * closed
