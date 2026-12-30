"""Motion V4 adapted to a tabletop. All distances here are millimetres.

The positions of the pads come from the paper. Solve back to a wrist, then
to an elbow using the captured shoulder, upper-arm and forearm movement.
The actor and the precomputed poses are not needed at runtime.
"""

import json
from dataclasses import dataclass
from math import atan2, radians, sin, sqrt
from pathlib import Path

import numpy as np

from paper import ease, rot

X, Y, Z = np.eye(3)
UPPER, LOWER = 307.0, 258.0
MOTION_CREDIT = (
    "Arm motion adapted from The 100STYLE Dataset, Ian Mason "
    "(https://www.ianxmason.com/100style/), CC BY 4.0 "
    "(https://creativecommons.org/licenses/by/4.0/). "
    "Neutral_ID excerpt retargeted, filtered and looped via youtube-phimtruong Motion V4."
)
_TRACK = json.loads(
    (Path(__file__).resolve().parents[1] / "lessons/arm-motion.json").read_text()
)
RATE = _TRACK["fps"]
FRAMES = np.array(_TRACK["frames"], float).reshape(-1, 2, 4, 3) * 0.01


def take(t, side):
    """Periodic cubic sampling. X points outwards on both sides of the desk."""
    u = (t - 4.7) * RATE % len(FRAMES)
    i = int(u)
    a, b, c, d = FRAMES[(np.arange(-1, 3) + i) % len(FRAMES), int(side == 1)]
    x = u - i
    return b + 0.5 * x * (
        (c - a) + x * ((2 * a - 5 * b + 4 * c - d) + x * (-a + 3 * b - 3 * c + d))
    )


def page_angle(t):
    return 45 * (1 - ease(t, 6.45, 7.85))


def unit(p):
    return p / np.linalg.norm(p)


def settle(x, start, end):
    """Quintic interpolation with zero velocity and acceleration at rest."""
    u = min(1.0, max(0.0, (x - start) / (end - start)))
    return u * u * u * (10 + u * (-15 + 6 * u))


# Timing offsets for splay and each of the three joints. A positive offset
# starts the curl earlier and leaves the finger bent longer on release.
FOLLOW = np.array(
    [
        [0.025, 0.036, 0.02, -0.018],  # thumb
        [0, 0.018, 0.012, -0.031],  # index
        [-0.06, -0.08, -0.12, -0.16],  # middle
        [0.04, 0.05, -0.01, -0.06],  # ring
        [0.16, 0.18, 0.135, 0.071],  # little
    ]
)


def finger_drives(grip):
    """Stagger finger closure without changing the two endpoint poses."""
    return grip + 4 * grip * (1 - grip) * FOLLOW


def finger_curl(t, side, grip, flex):
    """The studio's phased finger motion, damped during contact.

    Keep the pinch pair independent from the three trailing digits. Distal
    joints follow first-knuckle rotation a fraction of a beat later.
    """
    curl = np.zeros((5, 4))
    for d, rest in enumerate((0.24, 0.29, 0.37, 0.44, 0.49)):
        phase = d + 1
        for k in (1, 2, 3):
            time = t - 0.038 * k
            slow = 0.05 * sin(0.9 * time + phase * 0.7 - side) + 0.03 * sin(
                2.3 * time + phase * 1.9
            )
            amount = (0.22 + 1.4 * flex) * (1 - grip) if d <= 1 else (0.32 + flex)
            curl[d, k] = -amount * (rest - 0.28 + slow) * (18 if k == 2 else 9)
    return curl


@dataclass
class Arm:
    shoulder: np.ndarray
    elbow: np.ndarray
    wrist: np.ndarray
    forearm: np.ndarray
    hand: np.ndarray
    twist: float


def solve_arm(wrist, hand, track):
    """Motion V4 two-link IK, solved in a right-handed desk frame.

    A projected pole vector sets the elbow plane. Slide the shoulder forward
    during a long reach, keeping limb lengths fixed and pad contact exact.
    """
    sway, upper, lower, _ = track
    reach = ease(wrist[1], -160, 135)
    shoulder = np.array([197 + 44 * reach, -428 + 59 * reach, 349 - 59 * reach]) + sway
    shoulder[0] += 0.75 * max(wrist[0] - 300, 0)
    d = wrist - shoulder
    axis = unit(d)
    length = np.clip(np.linalg.norm(d), abs(UPPER - LOWER) + 2, UPPER + LOWER - 8)
    shoulder = wrist - axis * length
    # Keep the elbows out of the paper area. The animated palm provides an
    # outward hint, but lifting a corner does not pull the elbow off the desk.
    aim = -hand[:, 1]
    guide = (
        wrist
        + np.array(
            [
                166 + 55 * aim[0],
                -165 + 80 * aim[1],
                120 + 0.38 * (wrist[2] - 65) - wrist[2],
            ]
        )
        + upper
        - lower
    )
    pole = guide - shoulder
    pole = unit(pole - (pole @ axis) * axis)
    along = (UPPER**2 - LOWER**2 + length**2) / (2 * length)
    elbow = shoulder + axis * along + pole * sqrt(max(0, UPPER**2 - along**2))
    y = unit(wrist - elbow)
    x = unit(np.cross(y, Z))
    basis = np.column_stack([x, y, np.cross(x, y)])
    # Swing-twist decomposition about the forearm's long axis, evaluated
    # directly from the rotation matrix. V4 passes 80% of roll into the arm.
    rel = basis.T @ hand
    twist = 0.8 * atan2(rel[0, 2] - rel[2, 0], rel[0, 0] + rel[2, 2])
    return Arm(shoulder, elbow, wrist, basis, hand, twist)


def desk_frame(t, side):
    """Undo paper rotation and reflection for the arm and clothing."""
    return np.diag([side, 1, 1]) @ rot(Z, radians(page_angle(t)))


def arm_pose(wrist, hand, t, side, track):
    desk = desk_frame(t, side)
    return solve_arm(desk @ wrist, desk @ hand, track)


def smooth(value):
    u = np.clip(value, 0, 1)
    return u * u * (3 - 2 * u)


def articulate(vertices, pivot, size, bones):
    """Distribute pronation along the radius, blending into the wrist."""
    ids = vertices[:, 1] < pivot[1] + 13
    p = vertices[ids] - pivot
    depth = -p[:, 1] * size
    u = 1 - depth / LOWER
    theta = bones.twist * smooth((u - 0.12) / 0.80)
    c, s = np.cos(theta), np.sin(theta)
    x, y, z = p.T
    twisted = np.stack([x * c + z * s, y, z * c - x * s], axis=1)
    arm = twisted @ (bones.hand.T @ bones.forearm).T
    vertices[ids] += smooth((depth + 9) / 46)[:, None] * (arm - p)
    # Beyond the elbow, turn the cross-sections towards the shoulder.
    # Blend through the olecranon to avoid a sharp break at the joint.
    upper = unit(bones.elbow - bones.shoulder)
    across = unit(np.cross(upper, Z))
    up = np.cross(across, upper)
    q = np.column_stack([across, upper, up])
    arm_top = (bones.elbow - bones.wrist) / size + np.column_stack(
        [x, y + LOWER / size, z]
    ) @ q.T
    elbow_weight = smooth((depth - LOWER + 39) / 79)
    vertices[ids] += elbow_weight[:, None] * (arm_top @ bones.hand - arm)
