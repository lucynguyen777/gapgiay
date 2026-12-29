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


def forearm(v, faces, bones, weights):
    """Replace the closed wrist end of the pinned hand with a continuous arm."""
    faces = faces[(v[faces, 1] >= -60).all(axis=1)]
    used, ids = np.unique(faces.ravel(), return_inverse=True)
    v, bones, weights = v[used], bones[used], weights[used]
    faces = ids.reshape(-1, 3)
    edges = np.vstack([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    _, idx, counts = np.unique(
        np.sort(edges, axis=1), axis=0, return_counts=True, return_index=True
    )
    rim = edges[idx[counts == 1]]
    a, b = rim.T
    x, _, z = v[a].T
    phi = np.arctan2((z - 38.4) / 18.5, (x - 10) / 26.5)
    # Profiles from the wrist crease towards the elbow. Share every seam
    # with the hand before subdivision to keep the shading continuous.
    profiles = [
        (-65, 10, 38.8, 26.4, 18.9),
        (-76, 10, 39, 26.1, 19.4),
        (-89, 10.4, 39.5, 26.6, 20.5),
        (-110, 11.5, 40.5, 28.2, 22),
        (-143, 13, 41.5, 31.8, 24.9),
        (-186, 14.8, 43, 37.3, 29.6),
        (-237, 15, 43.7, 41.5, 34.4),
        (-278, 14.6, 43.5, 42.4, 35.1),
        (-320, 13, 43.2, 40.7, 34.6),
        (-395, 10, 42.7, 42.5, 37),
        (-540, 9, 42, 46, 40),
    ]
    # b[k] is the next vertex of the oriented wrist boundary.
    follow = np.argsort(a)[np.searchsorted(np.sort(a), b)]
    original = len(v)
    for y, cx, cz, rx, rz in profiles:
        ring = np.c_[cx + rx * np.cos(phi), np.full(len(phi), y), cz + rz * np.sin(phi)]
        c = np.arange(len(phi)) + len(v)
        d = c[follow]
        faces = np.vstack([faces, np.c_[b, a, c], np.c_[b, c, d]])
        v = np.vstack([v, ring])
        a, b = c, d
    faces = np.vstack([faces, np.c_[b, a, np.full(len(a), len(v))]])
    v = np.vstack([v, v[a].mean(axis=0)])
    extra = np.zeros((len(v) - original, 4), dtype=bones.dtype)
    bones = np.vstack([bones, extra])
    extra[:, 0] = 1
    weights = np.vstack([weights, extra])
    return v, faces, bones, weights


def solitaire(joints):
    """Gold band, setting and faceted stone in the ring finger's bone frame."""
    along = joints[17] - joints[16]
    along /= np.linalg.norm(along)
    across = np.cross(along, Z)
    across /= np.linalg.norm(across)
    up = np.cross(across, along)
    origin = joints[16] + 21.5 * along - 0.74 * across - 1.55 * up

    def lathe(axis, radial, tangent, center, profiles, steps):
        phi = np.arange(steps) * 2 * pi / steps
        rings = [
            center
            + h * axis
            + rx * np.outer(np.cos(phi), radial)
            + ry * np.outer(np.sin(phi), tangent)
            for h, rx, ry in profiles
        ]
        vertices = np.vstack(rings)
        i = np.arange(len(vertices) - steps)
        j = (i // steps) * steps + (i + 1) % steps
        return vertices, np.vstack(
            [np.c_[i, j, i + steps], np.c_[j, j + steps, i + steps]]
        )

    band, bf = lathe(
        along,
        across,
        -up,
        origin,
        [
            (-1.36, 7.7, 8.5),
            (-1.29, 8.35, 9.12),
            (-0.92, 8.84, 9.55),
            (0, 9, 9.7),
            (0.92, 8.84, 9.55),
            (1.29, 8.35, 9.12),
            (1.36, 7.7, 8.5),
        ],
        48,
    )
    setting, sf = lathe(
        up,
        across,
        along,
        origin,
        [
            (8.6, 1.6, 1.6),
            (9.5, 2.25, 2.25),
            (10.4, 3.3, 3.3),
            (10.85, 3.45, 3.45),
            (11.18, 3.05, 3.05),
        ],
        32,
    )
    gold = np.vstack([band, setting]), np.vstack([bf, sf + len(band)])

    # Independent facet vertices give a cut stone crisp reflections.
    def rim(radius, height, phase):
        angle = np.arange(8) * pi / 4 + phase
        return (
            origin
            + height * up
            + radius
            * (np.outer(np.cos(angle), across) + np.outer(np.sin(angle), along))
        )

    lower = rim(3.1, 11.05, 0)
    upper = rim(1.65, 12.48, pi / 8)
    tri = []
    for i in range(8):
        j = (i + 1) % 8
        tri.extend(
            [
                [lower[i], lower[j], upper[i]],
                [upper[i], lower[j], upper[j]],
                [upper[i], upper[j], origin + 12.49 * up],
            ]
        )
    points = np.vstack(tri)
    return gold, (points, np.arange(len(points)).reshape(-1, 3))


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
    q = np.arange(32) * 2 * np.pi / 32
    a, b = np.cos(q), np.sin(q)
    a, b = (np.sign(t) * np.abs(t) ** 0.81 for t in (a, b))
    pts = [
        center
        + r * width * np.outer(a * (1 - 0.065 * b), x)
        + r * length * np.outer(b, d)
        - r * r * np.outer(1.65 * a * a + 1.0 * b * b, z)
        for r in (0.0, 0.38, 0.65, 0.85, 0.96, 1)
    ]
    v = np.vstack(pts)
    i = np.arange(len(v) - len(q))
    j = i // len(q) * len(q) + (i + 1) % len(q)
    f = np.vstack([np.c_[i, i + len(q), j], np.c_[j, i + len(q), j + len(q)]])
    return v, f


class Hand:
    def __init__(self):
        v, self.j, bones, weights, f = load_mesh()
        # Merge duplicate texture seam vertices before computing smooth normals.
        _, unique, inverse = np.unique(
            v.round(4), axis=0, return_index=True, return_inverse=True
        )
        self.v, self.f, self.bones, self.weights = forearm(
            v[unique], inverse[f], bones[unique], weights[unique]
        )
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
        # Loop subdivision also relocates the old vertices. Otherwise the
        # relocated edge points alone give a scalloped outline along each finger.
        self.directed = np.vstack([edges, edges[:, ::-1]])
        valence = np.bincount(self.directed[:, 0])[:, None]
        self.beta = np.where(valence == 3, 3 / 16, 3 / (8 * valence))
        self.keep = 1 - self.beta * valence

        # Resolve contact against the refined mesh. Include the newly
        # inserted edge vertices belonging to the tip as well.
        def distal(bone, cutoff):
            mask = (self.bones[:, 0] == bone) & (self.v[:, 1] > cutoff)
            return np.flatnonzero(np.r_[mask, mask[edges].all(axis=1)])

        self.thumb_ids = distal(3, 30)
        self.pad_ids = distal(8, 108)
        closed, *_ = self.local(0, 1)
        index, thumb = closed[self.pad_ids], closed[self.thumb_ids]
        distances = np.linalg.norm(index[:, None, :] - thumb, axis=2)
        a, b = np.unravel_index(distances.argmin(), distances.shape)
        self.pinch = 0.5 * (index[a] + thumb[b])
        # Warm knuckles and fingertips, fixed in the bind pose so that
        # colour follows the bones without swimming as the wrist rotates.
        pts = self.refine(self.v)

        def tint(bones, scale):
            delta = pts[:, None, :] - self.j[bones]
            return np.exp(
                -0.5 * np.min((delta * delta).sum(axis=2), axis=1) / scale**2
            )[:, None]

        self.skin_tone = (
            np.array([247.0, 212.0, 198.0])
            + tint([4, 9, 14, 19, 24], 12) * [4, -25, -21]
            + tint([2, 3, 6, 7, 8, 11, 12, 13, 16, 17, 18, 21, 22, 23], 10)
            * [6, -16, -13]
        )
        self.ring, self.stone = solitaire(self.j)
        self.nails = []
        for i, width, length, h in [
            (8, 5.1, 6.8, 7.62),
            (13, 5.3, 7.1, 7.95),
            (18, 4.8, 6.6, 6.4),
            (23, 4.0, 5.8, 6.19),
        ]:
            d = self.j[i + 1] - self.j[i]
            d[2] = 0.18 if i <= 13 else -0.56
            center = self.j[i] + d / np.linalg.norm(d) * (length + 4.55) + Z * h
            self.nails.append((i, *nail(center, d, Z, width, length)))

        # The thumb nail faces obliquely away from the index.
        d = self.j[4] - self.j[3]
        d = d / np.linalg.norm(d)
        x = np.cross(d, Z)
        x /= np.linalg.norm(x)
        up = np.cross(x, d) * 0.8 - 0.6 * x
        center = self.j[3] + d * 13.1 + up * 8.3
        self.nails.append((3, *nail(center, d, up, 5.85, 7.3)))

    def local(self, flex, grip=0.0):
        """Forward kinematics plus linear blend skinning of the whole hand."""
        mat = np.repeat(np.eye(3)[None], 25, axis=0)
        offset = np.zeros_like(self.j)
        # Each entry contains splay, then three angles along the chain.
        # Interpolate the angles of the bones, never the projected silhouette.
        open_pose = np.array(
            [
                [-8 - 17 * flex, 0, -5, -3],
                [3, -5 - 4 * flex, -8 - 10 * flex, -2 - 5 * flex],
                [1, -5 + 4 * flex, -12 - 17 * flex, -4 - 9 * flex],
                [4, -1 + 5 * flex, -14 - 21 * flex, -6 - 8 * flex],
                [4, 2 + 6 * flex, -14 - 24 * flex, -6 - 9 * flex],
            ]
        )
        closed_pose = np.array(
            [
                [-16.2, 4.5, -11.2, -20.7],
                [-4.4, -11.8, -90.5, -58.5],
                [0, 1, -49, -23],
                [3, 3, -47, -23],
                [4, 5, -44, -21],
            ]
        )
        commands = (1 - grip) * open_pose + grip * closed_pose
        for i, (spread, *angles) in zip((1, 6, 11, 16, 21), commands):
            m = np.eye(3)
            for k, theta in enumerate(angles):
                b = i + k
                new_pivot = m @ self.j[b] + offset[b - 1]
                if not k:
                    m = m @ rot(Z, radians(spread))
                if i == 1:
                    m = m @ rot(X if not k else Z, radians(theta))
                    if not k:
                        m = m @ rot(
                            Y, radians((1 - grip) * (28 - 11 * flex) - 4.9 * grip)
                        )
                else:
                    if i == 6 and k == 1:
                        m = m @ rot(Y, radians(20 * grip))
                    m = m @ rot(X, radians(theta))
                mat[b] = m
                offset[b] = new_pivot - m @ self.j[b]
            mat[i + 3], offset[i + 3] = mat[i + 2], offset[i + 2]
        posed = np.einsum("nbij,nj->nbi", mat[self.bones], self.v) + offset[self.bones]
        surface = np.einsum("nb,nbi->ni", self.weights, posed)
        landmarks = (np.einsum("nij,nj->ni", mat, self.j) + offset)[MP21]
        return self.refine(surface), mat, offset, landmarks

    def refine(self, v):
        neighbour = np.column_stack(
            [np.bincount(self.directed[:, 0], col) for col in v[self.directed[:, 1]].T]
        )
        old = self.keep * v + self.beta * neighbour
        opp = np.column_stack(
            [np.bincount(self.ids, col) for col in v[self.adjacent].T]
        )
        mid = (
            0.375 * (v[self.edges[:, 0]] + v[self.edges[:, 1]])
            + 0.25 * opp / self.edge_counts
        )
        return np.vstack([old, mid])

    def pose(
        self, side, target, yaw, flex, size=0.86, *, grip=0.0, roll=0.0, pitch=-10.0
    ):
        v, mat, offset, lm = self.local(flex, grip)
        m = (
            np.diag([side, 1, 1])
            @ rot(Z, radians(yaw))
            @ rot(Y, radians(-8 * (1 - grip) + roll))
            @ rot(X, radians(pitch))
        )
        # Shift contact from the index pad to the two facing fingertip
        # surfaces as the moving triangle approaches vertical.
        pad_points = v[self.pad_ids] @ m.T
        weights = np.exp(-(pad_points[:, 2] - pad_points[:, 2].min()) * 1.5)
        pad = np.average(pad_points, axis=0, weights=weights)
        pad[2] = pad_points[:, 2].min()
        pinch = m @ self.pinch
        contact = pad + (pinch - pad) * ease(grip, 0.57, 1.0)
        origin = target - size * contact

        def world(pts):
            return (pts @ m.T) * size + origin

        parts = []

        def add(verts, faces, material):
            parts.append(
                (world(verts), faces, surface_normals(verts, faces) @ m.T, material)
            )

        add(v, self.refined, "skin")
        for i, p, f in self.nails:
            add(p @ mat[i].T + offset[i], f, "nail")
        if side == -1:
            for (p, f), name in ((self.ring, "gold"), (self.stone, "diamond")):
                add(p @ mat[16].T + offset[16], f, name)
        return parts, world(lm)

    def at(self, t, side, action=None):
        target, yaw, flex = action if action is not None else gesture(t, side)
        grip, roll, pitch, turn = wrist(t, side)
        yaw += grip * (turn - yaw)
        return self.pose(side, target, yaw, flex, grip=grip, roll=roll, pitch=pitch)


def wrist(t, side):
    """Orient opposition across the paper, then let go to lay it flat."""
    for i, f in enumerate(FOLDS):
        if f.hand != side or not f.start < t < f.end:
            continue
        u = f.progress(t)
        grip = ease(u, 0.012, 0.36) * (1 - ease(u, 0.64, 0.98))
        turn = (90.0, 56.309932, 56.309932, 65.0)[i]
        twist = (90.0 - 180.0 * u) * (-1 if i == 3 else 1)
        # The short chin flap only rises 37 mm. Limit pronation there
        # so the outside fingers clear the cutting mat during release.
        roll = twist * grip**2 * (0.50 if i == 3 else 1)
        return grip, roll, -10.0 - 8 * grip, turn
    return 0.0, 0.0, -10.0, 0.0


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
                in_grip = ease(u, 0.02, 0.25) * (1 - ease(u, 0.58, 0.88))
                target += normal * (1 - in_grip)
                target[2] += 1.05 + (2.55 if k else 0.2) * u
                return target, before + (after - before) * u, 0.13 + 0.36 * sin(u * pi)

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
                (s * 65, -54, 1.25),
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
