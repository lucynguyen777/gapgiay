"""White gathered blouse sleeves for the overhead paper studio.

All lengths are in millimetres. Each sleeve is swept from its turned hem
towards the shoulder and shares the solved arm's moving elbow plane.
"""

import numpy as np

from hands import surface_normals
from motion import LOWER, desk_frame, smooth, unit

# A loose short sleeve that drapes over the elbow. The arm extends a little
# inside the band, so looking into the opening never reveals a cut edge.
HEM = LOWER - 70
UNDERLAP = 27
STEPS = 80

# Distance from the edge, range across the arm, height and gather amplitude.
# The first sections turn back inside the hem. The outer roll, inset band,
# second welt and gathered cotton are part of the same continuous shell.
PROFILE = np.array(
    [
        (11, 36, 32, 0),
        (2.5, 36.7, 33, 0),
        (0.2, 37.5, 34.1, 0),
        (-0.7, 38.8, 35.5, 0),
        (-0.6, 40.6, 37, 0),
        (0.2, 41.55, 37.7, 0),
        (1.7, 41.9, 37.95, 0),
        (2.5, 41.6, 37.7, 0),
        (3, 41.25, 37.4, 0),
        (4, 41.4, 37.5, 0),
        (8, 41.8, 37.8, 0),
        (13, 42.05, 38.35, 0),
        (15, 42.2, 38.45, 0),
        (16.25, 42, 38.2, 0),
        (17, 42.7, 38.9, 0),
        (18.6, 43.2, 39.1, 0),
        (19.8, 42.7, 38.4, 0),
        (20.1, 41.5, 37.6, 0),
        (21, 41.9, 38.0, 0.22),
        (21.6, 44.2, 40, 0.55),
        (23, 46.1, 42.4, 0.86),
        (26, 48.4, 44.9, 1),
        (30, 50.6, 47, 0.98),
        (37, 53.1, 49.8, 0.92),
        (45, 55, 52.2, 0.84),
        (55, 56, 53.7, 0.74),
        (65, 56.8, 54.5, 0.72),
        (76, 57.5, 55.2, 0.75),
        (88, 57, 55.6, 0.74),
        (104, 56.1, 54, 0.72),
        (122, 55.6, 53.6, 0.68),
        (144, 56, 54.5, 0.63),
        (173, 57, 55, 0.59),
        (204, 57.4, 55.6, 0.55),
        (237, 58.4, 56, 0.51),
        (276, 59.7, 57, 0.5),
        (325, 62.5, 60, 0.44),
        (395, 65.7, 64, 0.35),
        (460, 68, 67, 0.3),
    ]
)


def strips(rows, steps):
    """Join neighbouring rings with a shared, closed angular seam."""
    i = np.arange((rows - 1) * steps)
    j = i // steps * steps + (i + 1) % steps
    return np.vstack([np.c_[i, j, i + steps], np.c_[j, j + steps, i + steps]])


class Sleeve:
    def __init__(self):
        self.faces = strips(len(PROFILE), STEPS)
        self.angle = np.arange(STEPS) * 2 * np.pi / STEPS
        self.coords = np.stack(
            np.broadcast_arrays(
                PROFILE[:, 0, None], np.cos(self.angle), np.sin(self.angle)
            ),
            axis=-1,
        ).reshape(-1, 3)
        # A small domed pearl button set into the outer face of each band.
        self.button_profile = np.array(
            [
                (0.0, -1.5),
                (3.8, -1.5),
                (4.4, -0.5),
                (4.6, 0.35),
                (4.35, 0.8),
                (3.95, 0.94),
                (3.84, 1.15),
                (3.52, 1.99),
                (2.74, 2.72),
                (1.66, 3.19),
                (0.78, 3.4),
                (0.0, 3.45),
            ]
        )
        self.button_faces = strips(len(self.button_profile), 24)
        self.button_angle = np.arange(24) * 2 * np.pi / 24
        self.button_color = np.repeat(
            np.where(
                (self.button_profile[:, 1] < 1)[:, None],
                [210, 165, 95],
                [255, 247, 240],
            ),
            24,
            axis=0,
        )

    @staticmethod
    def edge(arm):
        fore = -arm.forearm[:, 1]
        upper = unit(arm.shoulder - arm.elbow)
        # The gathered edge rides up a few millimetres when the elbow bends.
        return HEM + 4.2 * (0.4 - fore @ upper)

    def geometry(self, arm, t, side):
        # A rounded path through the elbow. Parallel transport around the
        # bend keeps the button on the same side throughout the reach.
        fx, fy, fz = arm.forearm.T
        fore = -fy
        upper = unit(arm.shoulder - arm.elbow)
        axis = unit(np.cross(fore, upper))
        d, rx, rz, gather = PROFILE.T[:, :, None]
        edge = self.edge(arm)
        depth = edge + d
        width = 54
        w = np.clip((depth - LOWER + width) / (2 * width), 0, 1)
        delta = width * w * w + np.maximum(depth - LOWER - width, 0)
        center = arm.wrist + depth * fore + delta * (upper - fore)
        tangent = fore + w * (upper - fore)
        tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
        co = tangent @ fore
        si = tangent @ np.cross(axis, fore)

        def transport(v):
            return (
                co[:, None] * v
                + si[:, None] * np.cross(axis, v)
                + (1 - co[:, None]) * (axis @ v) * axis
            )

        x, z = transport(fx), transport(fz)
        turn = arm.twist * 0.16 * (1 - smooth(d / 116)) + 0.015 * np.sin(t * 2 + side)
        theta = self.angle + turn
        cx, cz = np.cos(theta), np.sin(theta)
        # Offset from joint centres follows the original forearm profile.
        fall = smooth((d - 16) / 80)
        center += (2.9 - 2.1 * fall) * x + (4.1 - 5.4 * fall) * z
        a = self.angle + 0.006 * d + 0.055 * np.sin(d * 0.057 + side)
        crease = (
            2.8 * np.sin(8 * a + 0.62 * np.sin(3 * a))
            + 1.6 * np.cos(13 * a - 0.022 * d)
            + 1.3 * np.sin(5 * a + 0.032 * d)
        )
        # Soft folds drift with the wrist. The hem stays sewn to the band.
        relief = gather * crease
        lip = 0.64 * np.sin(3 * theta + 0.35) + 0.42 * np.cos(theta)
        cloth = (
            center[:, None]
            + ((rx + relief) * cx)[:, :, None] * x[:, None]
            + ((rz + relief) * cz)[:, :, None] * z[:, None]
            + (lip * (1 - fall))[:, :, None] * tangent[:, None]
        )
        # The underside compresses smoothly near the desk.
        h = cloth[:, :, 2]
        cloth[:, :, 2] = 1 + np.logaddexp(0, (h - 1) * 0.36) / 0.36
        # Seat the button on an actual band vertex. Its local basis follows
        # both pronation and inclination of the arm.
        k = STEPS // 4 - 3
        base = 0.6 * cloth[10, k] + 0.4 * cloth[11, k]
        across = unit(cloth[10, k + 1] - cloth[10, k - 1])
        along = unit(cloth[11, k] - cloth[10, k])
        normal = unit(np.cross(across, along))
        along = np.cross(normal, across)
        radius, height = self.button_profile.T[:, :, None]
        button = (
            base
            + height[:, :, None] * normal
            + (radius * np.cos(self.button_angle))[:, :, None] * across
            + (radius * np.sin(self.button_angle))[:, :, None] * along
        )
        return cloth.reshape(-1, 3), button.reshape(-1, 3)

    def parts(self, arm, t, side):
        cloth, button = self.geometry(arm, t, side)
        desk = desk_frame(t, side)
        for verts, faces, params, material in (
            (cloth, self.faces, self.coords, 5),
            (button, self.button_faces, self.button_color, 6),
        ):
            yield (
                verts @ desk,
                faces,
                surface_normals(verts, faces) @ desk,
                params,
                material,
            )
