"""Pose a skinned WebXR hand in millimetres. No camera or mocap service needed."""

import json
import struct
from math import pi, radians, sin
from pathlib import Path

import numpy as np

from motion import (
    arm_pose,
    articulate,
    finger_curl,
    finger_drives,
    page_angle,
    settle,
    smooth,
    take,
)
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
        (-309, 13, 43, 40.7, 34.6),
        (-334, 12, 42.7, 39, 34),
        (-354, 10, 42, 39, 34),
        (-374, 10, 42, 39, 34),
        (-394, 10, 42, 40, 35),
        (-422, 10, 42, 43, 40),
        (-476, 10, 42, 47, 44),
        (-570, 10, 42, 51, 47),
        (-720, 10, 42, 55, 53),
        (-780, 10, 42, 57, 53),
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


def proportions(points):
    """Shape both the skin and bind joints. Maintain knuckle-centre alignment."""
    x, y, z = points.T
    wrist = smooth((-y - 15) / 60)
    fingers = smooth((y - 27) / 57)
    thumb = smooth((-x - 23) / 32)
    out = points.copy()
    out[:, 0] = 9.2 + (x - 9.2) * (
        0.92 - 0.046 * wrist - 0.032 * fingers + 0.03 * thumb
    )
    out[:, 1] = y + 0.06 * np.maximum(y - 30, 0) * (1 - thumb) + 2.4 * thumb
    out[:, 2] = 34 + (z - 34) * (0.95 - 0.03 * wrist - 0.048 * fingers + 0.03 * thumb)
    return out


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

    def fit(v):
        center = joints[16] + 21.5 * along
        return (
            v
            - 0.085 * ((v - center) @ across)[:, None] * across
            - 0.065 * ((v - center) @ up)[:, None] * up
        )

    return (fit(gold[0]), gold[1]), (fit(points), np.arange(len(points)).reshape(-1, 3))


def surface_normals(v, f):
    tri = v[f]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True).clip(1e-9)
    ids = f.ravel()
    nv = np.column_stack(
        [np.bincount(ids, np.repeat(x, 3), minlength=len(v)) for x in n.T]
    )
    return nv / np.linalg.norm(nv, axis=1, keepdims=True).clip(1e-9)


def enamel_mesh():
    """Shared topology and coordinates for all ten enamel plates."""
    # Build a thin solid shell with a rounded edge. The last coordinates
    # follow the underside so the free edge is visible while pinching.
    q = np.arange(36) * 2 * np.pi / 36
    a, b = np.cos(q), np.sin(q)
    a, b = (np.sign(t) * np.abs(t) ** 0.86 for t in (a, b))
    rings = [(r, 0.0) for r in (0.16, 0.32, 0.48, 0.62, 0.76, 0.87, 0.94, 0.98)]
    rings.extend([(1, 0.12), (0.993, 0.49), (0.95, 0.74), (0.7, 0.86), (0.34, 0.9)])
    uv = np.vstack([np.c_[r * a, r * b, np.full(len(a), h)] for r, h in rings])
    n = len(q)
    i = np.arange(len(uv) - n)
    j = i // n * n + (i + 1) % n
    cap = np.arange(n)
    nxt = (cap + 1) % n
    f = np.vstack(
        [
            np.c_[i, i + n, j],
            np.c_[j, i + n, j + n],
            np.c_[cap, nxt, np.full(n, len(uv))],
            np.c_[nxt + len(uv) - n, cap + len(uv) - n, np.full(n, len(uv) + 1)],
        ]
    )
    return np.vstack([uv, [0, 0, 0], [0, 0, 0.93]]), f


def nail(uv, center, direction, up, width, length):
    # A domed enamel plate in the local frame of the distal phalanx.
    d = np.array(direction, float)
    d /= np.linalg.norm(d)
    x = np.cross(d, up)
    x /= np.linalg.norm(x)
    z = np.cross(x, d)
    u, w, h = uv[:-2].T
    v = (
        center
        + width * np.outer(u * (1 - 0.22 * w), x)
        + length * np.outer(w, d)
        - np.outer(1.72 * u * u + 1.09 * w * w - 0.74 * np.maximum(-w, 0) ** 2 + h, z)
    )
    return np.vstack([v, center, center - 0.93 * z])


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
        self.j = proportions(self.j)
        self.v = proportions(self.v)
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

        self.thumb_ids = distal(3, 32)
        self.pad_ids = distal(8, 112)
        # Cache only soft tissue spanning two neighbouring finger segments.
        # The hinge is their shared pivot in both transformed coordinate frames.
        a, b = self.bones[:, :2].astype(int).T
        hinge = np.maximum(a, b)
        soft = (
            (abs(a - b) == 1)
            & np.isin(hinge, [2, 3, 7, 8, 12, 13, 17, 18, 22, 23])
            & (self.weights[:, 1] > 0.01)
        )
        self.soft_ids = np.flatnonzero(soft)
        self.hinges = hinge[soft]
        self.radii = np.linalg.norm(self.v[soft] - self.j[self.hinges], axis=1)
        closed, *_ = self.local(0, 1)
        index, thumb = closed[self.pad_ids], closed[self.thumb_ids]
        distances = np.linalg.norm(index[:, None, :] - thumb, axis=2)
        a, b = np.unravel_index(distances.argmin(), distances.shape)
        self.contact_vertex = self.pad_ids[a]
        self.half_gap = 0.5 * (thumb[b] - index[a])
        # Warm knuckles and fingertips, fixed in the bind pose so that
        # colour follows the bones without swimming as the wrist rotates.
        pts = self.refine(self.v)

        def tint(bones, scale):
            delta = pts[:, None, :] - self.j[bones]
            return np.exp(
                -0.5 * np.min((delta * delta).sum(axis=2), axis=1) / scale**2
            )[:, None]

        self.skin_tone = (
            np.array([247.0, 215.0, 201.0])
            + tint([4, 9, 14, 19, 24], 12) * [4, -24, -20]
            + tint([2, 3, 6, 7, 8, 11, 12, 13, 16, 17, 18, 21, 22, 23], 10)
            * [5, -19, -15]
        )
        # Joint folds and extensor tendons in bind space.
        # Restrict them to the dorsal side, including during wrist turns.
        self.skin_coords = np.zeros_like(pts)
        for i in (6, 11, 16, 21):
            along = self.j[i + 1] - self.j[i]
            along /= np.linalg.norm(along)
            cross = np.cross(along, Z)
            q = pts - self.j[i]
            x, y, z = q @ cross, q @ along, q[:, 2]
            line = x - 0.09 * y * (i - 12) / 7
            shade = np.exp(-0.5 * ((line + 3) / 2.3) ** 2) - 0.67 * np.exp(
                -0.5 * (line / 2.3) ** 2
            )
            self.skin_tone -= (
                shade * smooth((z - 4) / 6) * np.exp(-(((y + 19) / 37) ** 2))
            )[:, None] * [4, 6, 6]
            # Local coordinates for sub-vertex creases. The intermediate
            # and distal joints lie at longitudinal coordinates 0 and 1.
            q = pts - self.j[i + 1]
            axis = self.j[i + 2] - self.j[i + 1]
            axis_len = np.linalg.norm(axis)
            axis /= axis_len
            across = np.cross(axis, Z)
            across /= np.linalg.norm(across)
            u, w = q @ across, (q @ axis) / axis_len
            dorsal = smooth((q @ np.cross(across, axis) - 1) / 3.5)
            within = (abs(u) < 8.5) & (w > -0.7) & (w < 1.56)
            self.skin_coords[within] = np.stack([u, w, dorsal], axis=1)[within]
        self.ring, self.stone = solitaire(self.j)
        self.enamel, faces = enamel_mesh()
        self.nails = []
        for i, width, length, h in [
            (8, 4.85, 10.6, 6.61),
            (13, 5.05, 11.7, 7.36),
            (18, 4.64, 10.4, 6.25),
            (23, 3.99, 9.05, 5.89),
        ]:
            d = self.j[i + 1] - self.j[i]
            d[2] = 0.18 if i <= 13 else -0.56
            center = self.j[i] + d / np.linalg.norm(d) * (length + 5.35) + Z * h
            verts = nail(self.enamel, center, d, Z, width, length)
            self.nails.append((i, verts, faces))

        # The thumb nail faces obliquely away from the index.
        d = self.j[4] - self.j[3]
        d = d / np.linalg.norm(d)
        x = np.cross(d, Z)
        x /= np.linalg.norm(x)
        up = np.cross(x, d) * 0.8 - 0.6 * x
        center = self.j[3] + d * 16.2 + up * 7.45
        self.nails.append((3, nail(self.enamel, center, d, up, 5.65, 10.65), faces))
        self.arm = None  # Most recent solve, for pose diagnostics.

    def local(self, flex, grip=0.0, t=None, side=1, writing=False):
        """Joint chains and volume-corrected skinning, sampled at any time."""
        mat = np.repeat(np.eye(3)[None], 25, axis=0)
        offset = np.zeros_like(self.j)
        # Each entry contains splay, then three angles along the chain.
        # Interpolate the angles of the bones, never the projected silhouette.
        # Spread the recovery over three digits, from middle to little.
        # Absolute time lets independent render workers seek without history.
        middle, ring, little = (
            (flex,) * 3
            if t is None
            else (
                0.32 * flex + 0.68 * gesture(t - lag, side)[2]
                for lag in (0.036, 0.082, 0.129)
            )
        )
        open_pose = np.array(
            [
                [-12 - 18 * flex, 1.2 * flex, -5 - 3 * flex, -3 - 6 * flex],
                [-3.8 - 2.4 * flex, -5 - 3 * flex, -8 - 12 * flex, -2 - 7 * flex],
                [
                    0.9 - 0.4 * middle,
                    -3.25 + 8 * middle,
                    -12 - 23 * middle,
                    -4 - 13 * middle,
                ],
                [7 + 2.1 * ring, -0.1 + 12 * ring, -14 - 30 * ring, -6 - 14 * ring],
                [
                    11.7 + 5 * little,
                    2 + 16 * little,
                    -14 - 37 * little,
                    -6 - 18 * little,
                ],
            ]
        )
        closed_pose = np.array(
            [
                [-15.428, 4.694, -10.681, -20.45],
                [-4.519, -12.316, -91.043, -58.683],
                [0.5, 4, -43, -24],
                [6.8, 5, -49, -27],
                [11.5, 6, -55, -30],
            ]
        )
        drive = finger_drives(grip)
        commands = (1 - drive) * open_pose + drive * closed_pose
        if writing:
            # Fold the trailing digits under the palm to clear the writing point.
            commands[2:] = [[-2, -28, -82, -40], [4, -32, -86, -43], [9, -38, -88, -38]]
        elif t is not None:
            commands += finger_curl(t, side, grip, flex)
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
        # Linear skinning can collapse the outside of a flexed knuckle.
        # Restore most of its bind radius without moving the pivot or pads.
        k = self.hinges
        pivot = np.einsum("nij,nj->ni", mat[k], self.j[k]) + offset[k]
        ray = surface[self.soft_ids] - pivot
        length = np.linalg.norm(ray, axis=1)
        expansion = np.clip(self.radii / length.clip(1e-6) - 1.0, 0.0, 0.43)
        surface[self.soft_ids] += 0.86 * expansion[:, None] * ray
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
        self,
        side,
        target,
        yaw,
        flex,
        size=0.86,
        *,
        grip=0.0,
        roll=0.0,
        pitch=-10.0,
        t=0.0,
        writing=None,
    ):
        v, mat, offset, lm = self.local(
            flex, grip, None if writing is not None else t, side, writing is not None
        )
        track = take(t, side)
        _, arm, fore, palm = track
        # Retain a trace of the actor's wrist motion. At full opposition the
        # crease orientation takes precedence over the neutral performance.
        yaw += (1 - grip) * (0.29 * palm[0] + 0.19 * fore[0] + 0.13 * arm[0])
        roll += (1 - grip) * (0.25 * fore[1] + 0.54 * palm[0])
        pitch += (1 - grip) * (0.32 * palm[1] + 0.27 * arm[1])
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
        # Follow a moving vertex on the index, then centre the finger gap
        # over the corner. This also keeps the release continuous at the apex.
        pinch = m @ (v[self.contact_vertex] + grip * self.half_gap)
        contact = pad + (pinch - pad) * settle(grip, 0.08, 0.86)
        if writing is not None:
            m = writing
            contact = m @ np.array([-26.08, 65.98, -1.19])
        origin = target - size * contact

        def world(pts):
            return (pts @ m.T) * size + origin

        parts = []

        def add(verts, faces, material):
            parts.append(
                (world(verts), faces, surface_normals(verts, faces) @ m.T, material)
            )

        bones = arm_pose(world(lm[0]), m, t, side, track)
        articulate(v, lm[0], size, bones)
        self.arm = bones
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
        return self.pose(
            side, target, yaw, flex, grip=grip, roll=roll, pitch=pitch, t=t
        )


def wrist(t, side):
    """Orient opposition across the paper, then let go to lay it flat."""
    for i, f in enumerate(FOLDS):
        if f.hand != side or not f.start < t < f.end:
            continue
        u = f.progress(t)
        # Timing is in seconds. The hinge has its own easing curve.
        phase = (t - f.start) / (f.end - f.start)
        grip = settle(min(phase, 1 - phase), 0, 0.408)
        # For the far corner approach more squarely, then turn the hand
        # with the flap. This avoids a sharp wrist bend at maximum reach.
        turn = (58 + 10 * settle(phase, 0.25, 0.65), 56.309932, 56.309932, 65.0)[i]
        twist = (90.0 - 180.0 * u) * (-1 if i == 3 else 1)
        # Short flaps give the trailing digits less clearance. Distribute
        # the rotation between wrist and finger curl as the flap rises.
        roll = twist * grip**2 * (0.80, 0.62, 0.62, 0.26)[i]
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
    start = rot(Z, radians(-45)) @ [s * 391, -85, 48]
    keys = [(0, start, 58 - s * 45, 0.05), (4.7, start, 58 - s * 45, 0.05)]
    # Touch two opposite points and rotate the sheet together.
    if 5.95 <= t <= 7.85:
        return (
            np.array([s * 137, 0, 1.0]),
            58 - s * page_angle(t),
            0.13,
        )
    keys += [
        (5.95, (s * 137, 0, 1), 58 - s * 45, 0.13),
        (7.85, (s * 137, 0, 1), 58, 0.13),
    ]
    for k, f in enumerate(FOLDS):
        a, b = f.start, f.end
        if s == f.hand:
            before, after = [(58, 62), (49, 31), (49, 31), (37, 53)][k]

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
                (38.3, (s * 12, -110, 1.5), 41, 0.17),
                (38.95, (s * 33, -111, 1.5), 45, 0.04),
                (40.0, outer, 40, 0.26),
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
