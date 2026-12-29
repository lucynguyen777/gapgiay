"""Rigid origami in millimetres. z is up. Inner hinges move with their parent."""

from dataclasses import dataclass
from math import cos, pi, sin

import numpy as np


def ease(t, start=0.0, end=1.0):
    u = min(1.0, max(0.0, (t - start) / (end - start)))
    return u * u * (3.0 - 2.0 * u)


def rot(axis, angle):
    x, y, z = axis / np.linalg.norm(axis)
    cross = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + sin(angle) * cross + (1 - cos(angle)) * (cross @ cross)


def xyz(p):
    return np.array([*p, 0.0])


@dataclass(frozen=True)
class Fold:
    label: str
    a: tuple
    b: tuple
    tip: tuple
    start: float
    end: float
    hand: int

    def progress(self, t):
        return ease(t, self.start, self.end)

    def turn(self, pts, u):
        a, b = xyz(self.a), xyz(self.b)
        axis = b - a
        sign = np.sign(np.cross(axis, xyz(self.tip) - a)[2])
        return (pts - a) @ rot(axis, sign * u * pi).T + a

    def point(self, u):
        return self.turn(xyz(self.tip), u)


# Each crease is specified on the folded packet just before that action.
FOLDS = (
    Fold("Make a triangle", (-150, 0), (150, 0), (0, 150), 10.55, 13.45, 1),
    Fold("Left ear", (-56, 0), (-112.4, -37.6), (-150, 0), 20.25, 22.55, -1),
    Fold("Right ear", (56, 0), (112.4, -37.6), (150, 0), 27.25, 29.55, 1),
    Fold("Little chin", (-37, -113), (37, -113), (0, -150), 35.35, 37.45, 1),
)
STARTS = (8.75, 18.4, 25.65, 33.35)
# Keep the first edge split at the two ear hinges for a watertight FOLD graph.
CENTRE = [FOLDS[1].a, FOLDS[1].b, FOLDS[3].a, FOLDS[3].b, FOLDS[2].b, FOLDS[2].a]
BASE = [np.array([xyz(p) for p in CENTRE])]
for f in FOLDS[1:]:
    face = np.array([xyz(p) for p in (f.a, f.b, f.tip)])
    if np.cross(face[1] - face[0], face[2] - face[0])[2] < 0:
        face = face[::-1]
    BASE.append(face)


def panels(t, display=True):
    """Pairs of front/back panels. Disable visual layer gaps for exact geometry."""
    angles = [fold.progress(t) for fold in FOLDS]
    for top in (False, True):
        for k, flat in enumerate(BASE):
            p = flat.copy()
            if top:
                p[:, 1] *= -1
                p = FOLDS[0].turn(p[::-1], angles[0])
            if k and angles[k]:
                p = FOLDS[k].turn(p, angles[k])
            if display:
                # Sub-mm paper, with a small air gap at free edges to catch light.
                p[:, 2] += 1.0 + 0.24 * top * angles[0] * (
                    1 - 2 * angles[k] if k else 1
                )
                if k:
                    free = np.array([np.allclose(v[:2], FOLDS[k].tip) for v in flat])
                    p[free[::-1] if top else free, 2] += angles[k] * 2.6
            yield k, top, p


def pattern():
    """Export a flat FOLD 1.2 crease pattern. Reverse the top layer's M/V signs."""
    vertices, edges, assignments, faces = [], [], [], []
    for _, top, p in panels(0, False):
        face = []
        for v in p:
            xy = v[:2].round(6).tolist()
            if xy not in vertices:
                vertices.append(xy)
            face.append(vertices.index(xy))
        faces.append(face)
        for i, j in zip(face, face[1:] + face[:1]):
            e = sorted([i, j])
            if e in edges:
                on_diameter = vertices[i][1] == vertices[j][1] == 0
                assignments[edges.index(e)] = "V" if on_diameter or not top else "M"
            else:
                edges.append(e)
                assignments.append("B")
    return {
        "file_spec": 1.2,
        "file_creator": "gapgiay",
        "file_classes": ["singleModel"],
        "frame_classes": ["creasePattern"],
        "frame_unit": "mm",
        "vertices_coords": vertices,
        "edges_vertices": edges,
        "edges_assignment": assignments,
        "faces_vertices": faces,
    }


if __name__ == "__main__":
    import json

    print(json.dumps(pattern(), indent=2))
