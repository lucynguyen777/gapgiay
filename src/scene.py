"""Studio framing and mesh assembly for the CPU renderer."""

import ctypes as ct
from math import radians

import numpy as np
from PIL import Image

from drawing import ENTER, EXIT, flap, marker, writer
from hands import Hand, Z, gesture
from motion import page_angle, settle
from paper import FOLDS, ease, panels, rot
from sleeve import HEM, UNDERLAP, Sleeve


class Camera:
    vertical = False

    def __init__(self, t, width):
        self.width = width
        self.height = width * 9 // 16
        self.ratio = width / 1920
        self.time = t
        self.action = []
        self.nib = None
        self.ink = None
        self.intro = t < 3.05
        if self.intro:
            self.scale = 4.8 + 0.24 * ease(t, 0, 2.7)
            angle = 6 - 10 * ease(t, 1.55, 2.55)
            center, shift = -56, 248
        else:
            zoom = float(t >= 14.8)
            reveal = ease(t, 38.9, 40.35)
            # Give the lifted fingers headroom at the far corner while
            # keeping the bottom point above the caption panel.
            reach = settle(t, 8.0, 10.7) * (1 - settle(t, 11.58, 13.48))
            self.scale = 2.58 - 0.17 * reach + 1.34 * zoom + 1.34 * reveal
            angle = (
                page_angle(t)
                + 5.5 * ease(t, EXIT, EXIT + 1.3)
                - 10 * ease(t, EXIT + 1.5, EXIT + 3.45)
            )
            center, shift = 18.6 * reach - 73 * zoom + 16 * reveal, 0
        # Early on, keep only the grip in view. The left column shows
        # the fold in isolation, and slides away as we push into the crease.
        self.column = 0 if self.intro else float(t < 14.8)
        if self.column:
            shift = (377 + 154 * reach) * self.column
            self.scale += 0.23 * (1 - reach) * self.column
        self.scale *= self.ratio
        self.matrix = rot(Z, radians(angle)).T
        self.center = np.array([0.0, center, 0.0])
        self.offset = np.array([shift, 60.0, 0.0]) * self.ratio / self.scale

    def world(self, p):
        return (np.array(p) - self.center) @ self.matrix + self.offset

    def project(self, p):
        x, y, z = self.world(p).T
        return np.stack(
            [
                self.width / 2 + x * self.scale,
                self.height / 2 - (y + 0.19 * z) * self.scale,
            ],
            axis=-1,
        )


class Portrait(Camera):
    """Native 9:16 projection. Reserve room for vertical player controls."""

    vertical = True

    def __init__(self, t, width):
        super().__init__(t, width)
        self.height = width * 16 // 9
        self.ratio = width / 1080
        self.column = 0
        # Separate axis tracking for the tall frame. Lock the corners of
        # the sheet within x=50..922 and leave the bottom fifth empty of cues.
        zoom = settle(t, 13.7, 15.15)
        reveal = settle(t, 39.0, 40.65)
        self.scale = self.ratio * (2.81 + 0.08 * zoom + 0.72 * reveal)
        center = -73 * zoom + 16 * reveal
        if self.intro:
            self.scale = self.ratio * (3.37 + 0.16 * ease(t, 0, 2.7))
            center = -56
        self.center[:] = (0, center, 0)
        reach = settle(t, 9.4, 11.1) * (1 - settle(t, 11.5, 12.35))
        self.offset[:] = np.array([-55, -37 - 81 * reach, 0]) * self.ratio / self.scale


def background(w, h):
    y, x = np.ogrid[:h, :w]
    x, y = x / w, y / h
    rng = np.random.default_rng(713)
    grain = np.clip(rng.normal(0, 2.5, (h, w)), -8, 8).astype("i1")
    glow = 14 - 31 * ((x - 0.41) ** 2 + 0.62 * (y - 0.35) ** 2)
    # Paper fibres and fine centimetre grid on a sea-glass cutting mat.
    for a in (x, y * h / w):
        d = np.abs(np.mod(a * 32 + 0.5, 1) - 0.5)
        glow += 10 * np.clip(1 - d * w / 42, 0, 1)
    bg = np.clip(np.array([181, 218, 207]) + (glow + grain)[:, :, None], 0, 255).astype(
        "u1"
    )
    return bg, grain


MATERIAL = {
    "gold": ((244, 175, 68), 3),
    "diamond": ((208, 235, 255), 4),
}


class Studio:
    def __init__(self, width, camera=Camera):
        self.hand = Hand()
        self.sleeve = Sleeve()
        # Keep the skin under the band. Omit the hidden upper arm so it
        # cannot poke through a fold in the cloth when the elbow bends.
        depth = (self.hand.j[0, 1] - self.hand.refine(self.hand.v)[:, 1]) * 0.86
        f = self.hand.refined
        self.visible_skin = f[depth[f].min(axis=1) < HEM + UNDERLAP]
        self.materials = {
            **MATERIAL,
            "skin": (self.hand.skin_tone, 1),
            "nail": (self.hand.enamel, 2),
        }
        self.width = width
        self.camera = camera
        self.height = camera(0, width).height
        self.bg, self.noise = background(width, self.height)
        self.render = ct.CDLL(".cache/raster.so").render
        self.render.argtypes = [
            ct.c_int,
            ct.c_int,
            ct.c_float,
            ct.c_void_p,
            ct.c_void_p,
            ct.c_int,
            ct.c_void_p,
            ct.c_void_p,
            ct.c_void_p,
        ]
        self.render.restype = None

    def frame(self, t):
        cam = self.camera(t, self.width)
        vertices, faces, count = [], [], 0

        def append(p, f, normals, color, mat, digit=0):
            nonlocal count
            a = np.zeros((len(p), 13), np.float32)
            a[:, :3] = cam.world(p)
            a[:, 3:6] = normals @ cam.matrix
            a[:, 6:9], a[:, 9] = color, mat
            if mat == 1:
                a[:, 10:] = self.hand.skin_coords
                f = self.visible_skin
            elif mat == 2:
                a[:, 10] = digit
            faces.append(np.array(f, dtype="i4") + count)
            vertices.append(a)
            count += len(p)

        clock = FOLDS[-1].end if cam.intro else t
        for k, upper, p in panels(clock):
            # After the first fold the layers travel together. Rasterize their
            # shared outer surface once to avoid depth fighting near vertical.
            packet = clock >= FOLDS[0].end
            if upper and packet:
                continue
            p = flap(clock, k, p)
            cam.action.extend(cam.project(p))
            n = np.cross(p[1] - p[0], p[2] - p[0])
            n /= np.linalg.norm(n)
            front = n[2] - 0.19 * n[1] > 0
            color = (255, 240, 210) if front and not packet else (248, 180, 75)
            if k and packet:
                u = ease(FOLDS[k].progress(clock), 0.36, 0.93)
                color = (
                    np.array(color) * (1 - u)
                    + np.array((225, 129, 48) if k < 3 else (255, 206, 117)) * u
                )
            append(
                p,
                [(0, i, i + 1) for i in range(1, len(p) - 1)],
                n if front else -n,
                color,
                0,
            )

        def add_hand(parts, side):
            for fabric in self.sleeve.parts(self.hand.arm, t, side):
                append(*fabric)
            digit = 0
            for p, f, n, m in parts:
                append(p, f, n, *self.materials[m], digit)
                if m == "nail":
                    digit += 1

        if 4.7 <= t < 40:
            for side in (-1, 1):
                action = gesture(t, side)
                if abs(action[0][0]) <= 435:
                    add_hand(self.hand.at(t, side, action)[0], side)
        elif ENTER <= t < EXIT:
            pen, basis = marker(t)
            cam.nib = cam.project(pen[0][0])
            append(*pen)
            add_hand(writer(self.hand, t, basis), 1)
        vs, fs = np.vstack(vertices), np.vstack(faces)
        rgb = self.bg.copy()
        cam.material = np.empty_like(self.noise, dtype="u1")
        self.render(
            cam.width,
            cam.height,
            cam.scale,
            vs.ctypes.data,
            fs.ctypes.data,
            len(fs),
            rgb.ctypes.data,
            self.noise.ctypes.data,
            cam.material.ctypes.data,
        )
        return cam, Image.fromarray(rgb)
