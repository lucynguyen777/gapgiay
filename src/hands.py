"""Pose a skinned WebXR hand in millimetres. No camera or mocap service needed."""

import json
import struct
from math import pi, radians, sin
from pathlib import Path

import numpy as np

from paper import FOLDS, ease, rot, xyz

# WebXR includes a metacarpal for every finger. Map the remaining landmarks to
# MediaPipe order, from WRIST through PINKY_TIP, for consistent pose diagnostics.
MP21 = [0, 1, 2, 3, 4, 6, 7, 8, 9, 11, 12, 13, 14, 16, 17, 18, 19, 21, 22, 23, 24]
X, Y, Z = np.eye(3)


def load_mesh():
    # Restricted to the pinned, tightly packed generic-hand GLB (not a glTF loader).
    raw = Path(".cache/right.glb").read_bytes()
    offset = 20 + struct.unpack_from("<I", raw, 12)[0]
    gltf = json.loads(raw[20:offset])

    def read(i, n):
        a = gltf["accessors"][i]
        v = gltf["bufferViews"][a["bufferView"]]
        dtype = {5126: "<f4", 5121: "u1", 5123: "<u2"}[a["componentType"]]
        return np.frombuffer(
            raw,
            offset=offset + 8 + v.get("byteOffset", 0),
            dtype=dtype,
            count=n * a["count"],
        ).reshape(-1, n)

    def desk(v):
        return np.array(v, dtype=float)[:, [2, 1, 0]] * [1000, -1000, 1000]

    rest = desk([gltf["nodes"][j]["translation"] for j in gltf["skins"][0]["joints"]])
    return (
        desk(read(0, 3)),
        rest,
        read(3, 4),
        read(4, 4),
        read(5, 1).reshape(-1, 3).astype(int),
    )


def tube(rings, n=48):
    phi = np.arange(n) * 2 * np.pi / n
    vertices = np.concatenate(
        [
            np.stack(
                [9 + rx * np.cos(phi), np.full(n, y), 37 + rz * np.sin(phi)], axis=1
            )
            for y, rx, rz in rings
        ]
    )
    i = np.arange(len(vertices) - n)
    j = i // n * n + (i + 1) % n
    tris = np.vstack([np.c_[i, j, j + n], np.c_[i, j + n, i + n]])
    return vertices, tris


def surface_normals(v, f):
    tri = v[f]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True).clip(1e-9)
    ids = f.ravel()
    nv = np.column_stack(
        [np.bincount(ids, np.repeat(x, 3), minlength=len(v)) for x in n.T]
    )
    return nv / np.linalg.norm(nv, axis=1, keepdims=True).clip(1e-9)


def nail(center, direction, up, width, length):
    # A domed enamel plate in the local frame of the distal phalanx.
    d = np.array(direction, float)
    d /= np.linalg.norm(d)
    x = np.cross(d, up)
    x /= np.linalg.norm(x)
    z = np.cross(x, d)
    q = np.arange(24) * 2 * np.pi / 24
    a, b = np.cos(q), np.sin(q)
    pts = [
        center
        + r * width * np.outer(a, x)
        + r * length * np.outer(b, d)
        - r * r * np.outer(1.45 * a * a + 1.0 * b * b, z)
        for r in (0.02, 0.5, 0.94, 1)
    ]
    v = np.vstack(pts)
    i = np.arange(len(v) - 24)
    j = i // 24 * 24 + (i + 1) % 24
    f = np.vstack([np.c_[i, i + 24, j], np.c_[j, i + 24, j + 24]])
    return v, f


class Hand:
    def __init__(self):
        v, self.j, bones, weights, f = load_mesh()
        # Merge duplicate texture seam vertices before computing smooth normals.
        _, unique, inverse = np.unique(
            v.round(4), axis=0, return_index=True, return_inverse=True
        )
        self.v, self.f = v[unique], inverse[f]
        self.bones, self.weights = bones[unique], weights[unique]
        self.pad_ids = np.where((self.bones[:, 0] == 8) & (self.v[:, 1] > 108))[0]
        # Cache the topology of a single subdivision pass. The same edge
        # and opposite vertices are used for all poses of both hands.
        f = self.f
        pairs = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
        adjacent = np.concatenate([f[:, 2], f[:, 0], f[:, 1]])
        edges, ids = np.unique(np.sort(pairs, axis=1), axis=0, return_inverse=True)
        a, b, c = ids.reshape(3, -1) + len(self.v)
        self.refined = np.vstack(
            [
                np.c_[f[:, 0], a, c],
                np.c_[f[:, 1], b, a],
                np.c_[f[:, 2], c, b],
                np.c_[a, b, c],
            ]
        )
        self.edges = edges
        self.ids, self.adjacent = ids, adjacent
        self.edge_counts = np.bincount(ids)[:, None]
        self.cuff = tube(
            [
                (-46, 27, 17),
                (-45, 34, 22),
                (-49, 37, 25),
                (-86, 38, 26),
                (-90, 37, 25),
                (-95, 41, 29),
                (-112, 43, 30),
                (-500, 54, 38),
            ]
        )
        self.bands = [
            tube([(y, 37.6, 25.7), (y - 2.7, 37.7, 25.8)]) for y in (-55, -62)
        ]
        self.nails = []
        for i, width, length, h in [
            (8, 5.4, 7.7, 7.83),
            (13, 5.7, 7.9, 8.24),
            (18, 5.1, 7.5, 6.37),
            (23, 4.5, 6.6, 5.91),
        ]:
            d = self.j[i + 1] - self.j[i]
            d[2] = 0.18 if i <= 13 else -0.56
            center = self.j[i] + d / np.linalg.norm(d) * (length + 4.6) + Z * h
            self.nails.append((i, *nail(center, d, Z, width, length)))

    def local(self, flex):
        """Forward kinematics plus linear blend skinning of the whole hand."""
        mat = np.repeat(np.eye(3)[None], 25, axis=0)
        offset = np.zeros_like(self.j)
        for i, angles, spread in (
            (1, (0, 0, 0), -13 - 26 * flex),
            (6, (-8 - 8 * flex, -10 - 12 * flex, -4 - 6 * flex), 2 + 2 * flex),
            (11, (6 + 10 * flex, -31 - 40 * flex, -12 - 23 * flex), 1),
            (16, (9 + 8 * flex, -40 - 38 * flex, -17 - 24 * flex), 4),
            (21, (10 + 7 * flex, -43 - 34 * flex, -15 - 25 * flex), 3),
        ):
            m = np.eye(3)
            for k, theta in enumerate(angles):
                b = i + k
                new_pivot = m @ self.j[b] + offset[b - 1]
                if not k:
                    m = m @ rot(Z, radians(spread))
                    if i == 1:
                        m = m @ rot(Y, radians(29 - 12 * flex))
                m = m @ rot(X, radians(theta))
                mat[b] = m
                offset[b] = new_pivot - m @ self.j[b]
            mat[i + 3], offset[i + 3] = mat[i + 2], offset[i + 2]
        posed = np.einsum("nbij,nj->nbi", mat[self.bones], self.v) + offset[self.bones]
        surface = np.einsum("nb,nbi->ni", self.weights, posed)
        landmarks = (np.einsum("nij,nj->ni", mat, self.j) + offset)[MP21]
        return surface, mat, offset, landmarks

    def pose(self, side, target, yaw, flex, size=0.86):
        v, mat, offset, lm = self.local(flex)
        m = (
            np.diag([side, 1, 1])
            @ rot(Z, radians(yaw))
            @ rot(Y, radians(-12))
            @ rot(X, radians(-15))
        )
        pad_points = v[self.pad_ids] @ m.T
        pad = np.average(pad_points, axis=0, weights=np.exp(-pad_points[:, 2] * 1.5))
        pad[2] = pad_points[:, 2].min()
        origin = target - size * pad

        def world(pts):
            return (pts @ m.T) * size + origin

        parts = []

        def add(verts, faces, material):
            parts.append(
                (world(verts), faces, surface_normals(verts, faces) @ m.T, material)
            )

        opp = np.column_stack(
            [np.bincount(self.ids, col) for col in v[self.adjacent].T]
        )
        mid = (
            0.375 * (v[self.edges[:, 0]] + v[self.edges[:, 1]])
            + 0.25 * opp / self.edge_counts
        )
        add(np.vstack([v, mid]), self.refined, "skin")
        for i, p, f in self.nails:
            add(p @ mat[i].T + offset[i], f, "nail")
        add(*self.cuff, "cuff")
        for p, f in self.bands:
            add(p, f, "stripe")
        return parts, world(lm)


def gesture(t, side):
    """A moving index pad drives the corner. The other hand braces a fixed panel.
    Keyframes between folds change contact points via lifted arcs, never by dragging.
    """
    # time, position, yaw, flex. Positions are in paper coordinates, not pixels.
    s = side
    outer = (s * 450, -220, 56)
    hold = (s * 124, -1, 1.3)
    keys = [(0, outer, 38, 0.05), (4.7, outer, 38, 0.05)]
    # Touch two opposite points and rotate the sheet together.
    if 5.95 <= t <= 7.85:
        return (
            np.array([s * 137, 0, 1.0]),
            58 - s * 45 * (1 - ease(t, 6.45, 7.85)),
            0.13,
        )
    keys += [
        (5.95, (s * 137, 0, 1), 58 - s * 45, 0.13),
        (7.85, (s * 137, 0, 1), 58, 0.13),
    ]
    for k, f in enumerate(FOLDS):
        a, b = f.start, f.end
        if s == f.hand:
            before, after = [(117, 62), (49, 31), (49, 31), (37, 53)][k]

            def touch(u, f=f, k=k, before=before, after=after):
                # Approach from the exposed edge, then settle onto the folded packet.
                target = f.point(u)
                inset = [(4, -7), (-s * 8, -2), (-s * 8, -2), (2, 7)][k]
                normal = f.turn(xyz(f.tip) + xyz(inset), u) - f.point(u)
                edge = np.array([s * 1.0, 0.0, 0.0])
                target += normal + ease(u, 0.02, 0.25) * (1 - ease(u, 0.58, 0.88)) * (
                    edge - normal
                )
                target[2] += 1.05 + (2.55 if k else 0.2) * u
                return target, before + (after - before) * u, 0.13 + 0.66 * sin(u * pi)

            if a <= t <= b:
                return touch(f.progress(t))
            keys += [
                (a - 0.24, *touch(0)),
                (a, *touch(0)),
                (b, *touch(1)),
                (b + 0.3, *touch(1)),
            ]
        else:
            anchor = [
                hold,
                (s * 33, -38, 1.25),
                (s * 33, -38, 1.25),
                (s * 52, -58, 1.25),
            ][k]
            keys += [(a - 0.8, anchor, 43, 0.12), (b + 0.28, anchor, 43, 0.10)]
        if k == 0:
            keys += [
                (15.15, (s * 13, -5, 1.24), 48, 0.2),
                (16.95, (s * 133, -5, 1.24), 51, 0),
                (17.9, (s * 145, -56, 17), 45, 0.31),
            ]
        elif k in (1, 2):
            if s == f.hand:
                keys += [
                    (b + 0.75, (s * 61, -5, 1.45), 52, 0.24),
                    (b + 1.53, (s * 107, -35, 1.45), 45, 0.04),
                ]
            keys += [(b + 2.15, (s * 153, -115, 26), 43, 0.22)]
        else:
            keys += [
                (38.3, (s * 9, -110, 1.5), 41, 0.17),
                (38.95, (s * 33, -111, 1.5), 45, 0.04),
                (40.0, outer, 40, 0.26),
                (49.0, outer, 40, 0.26),
            ]
    for i, (a, p, yaw, flex) in enumerate(keys[1:], 1):
        if t <= a:
            start, q, yaw0, flex0 = keys[i - 1]
            u = ease(t, start, a)
            travel = np.array(p) - q
            press = any(abs(a - v) < 1e-5 for v in (16.95, 38.95, 24.08, 31.08))
            lift = 0.0 if press else min(30.0, np.linalg.norm(travel) * 0.22)
            lift *= 4 * u * (1 - u)
            return (
                np.array(q) + u * travel + Z * lift,
                yaw0 + (yaw - yaw0) * u,
                flex0 + (flex - flex0) * u + lift * 0.007,
            )
    return np.array(outer), 40, 0.0
