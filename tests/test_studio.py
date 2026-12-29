import json
import unittest
from pathlib import Path

import numpy as np

from closeup import END, HEIGHT, START, WIDTH, CloseUp, subtitles
from graphics import font
from hands import Hand, gesture
from paper import FOLDS, panels, pattern, xyz
from scene import Camera, Studio


class TestPaper(unittest.TestCase):
    def test_flat_pattern(self):
        spec = pattern()
        self.assertEqual(spec, json.loads(Path("lessons/puppy.fold").read_text()))
        v, e, f = [
            len(spec[x])
            for x in ("vertices_coords", "edges_vertices", "faces_vertices")
        ]
        self.assertEqual(v - e + f, 1)
        self.assertEqual(len(spec["edges_assignment"]), e)
        area = 0
        for face in spec["faces_vertices"]:
            p = np.array(spec["vertices_coords"])[face]
            x, y = p.T
            signed = (x @ np.roll(y, -1) - y @ np.roll(x, -1)) / 2
            self.assertGreater(signed, 0)
            area += signed
        self.assertAlmostEqual(area, 45000.0)

    def test_rigid_faces_and_shared_hinges(self):
        def distances(v):
            return np.linalg.norm(v[:, None] - v[None, :], axis=2)

        flat = list(panels(0, False))
        for hinge in FOLDS:
            for t in np.linspace(hinge.start, hinge.end, 11):
                shared = {}
                for (_, _, old), (_, _, p) in zip(flat, panels(t, False), strict=True):
                    np.testing.assert_allclose(distances(old), distances(p), atol=1e-6)
                    self.assertGreaterEqual(p[:, 2].min(), -1e-6)
                    for key, pt in zip(old, p, strict=True):
                        key = tuple(key.round(4))
                        np.testing.assert_allclose(
                            pt, shared.setdefault(key, pt), atol=1e-6
                        )
                for pt in (hinge.a, hinge.b):
                    np.testing.assert_allclose(
                        hinge.turn(xyz(pt), hinge.progress(t)), xyz(pt), atol=1e-7
                    )

    def test_landing_points(self):
        np.testing.assert_allclose(FOLDS[0].point(1), [0, -150, 0], atol=1e-6)
        np.testing.assert_allclose(FOLDS[3].point(1), [0, -76, 0], atol=1e-6)
        left, right = [f.point(1) for f in FOLDS[1:3]]
        np.testing.assert_allclose(left * [-1, 1, 1], right, atol=1e-6)
        self.assertGreater(abs(left[0]) + abs(left[1]), 150)

    def test_paper_inside_camera_and_above_subtitles(self):
        for t in np.arange(0, 48, 0.1):
            cam = Camera(t, 1920)
            for _, _, p in panels(48 if cam.intro else t):
                x, y = cam.project(p).T
                self.assertTrue(
                    min(x) > 12 and max(x) < 1908 and min(y) > 12 and max(y) < 920, t
                )


class TestAnimation(unittest.TestCase):
    def test_hands(self):
        rig = Hand()
        for f in FOLDS:
            for t in np.linspace(f.start, f.end, 13):
                target, _, _ = gesture(t, f.hand)
                self.assertLess(np.linalg.norm(target - f.point(f.progress(t))), 10)
                parts, joints = rig.at(t, f.hand)
                self.assertEqual(joints.shape, (21, 3))
                self.assertLess(np.linalg.norm(joints[8] - target), 11)
                self.assertLess(np.linalg.norm(parts[0][0] - target, axis=1).min(), 4)
                for v, triangles, n, _ in parts:
                    self.assertTrue(np.isfinite(v).all() and np.isfinite(n).all())
                    self.assertGreaterEqual(v[:, 2].min(), -0.5)
                    self.assertTrue(0 <= triangles.min() <= triangles.max() < len(v))

    def test_opposed_pads_and_release(self):
        rig = Hand()
        for f in FOLDS:
            for fraction in (0, 0.41, 0.50, 0.59, 1):
                t = f.start + fraction * (f.end - f.start)
                parts, _ = rig.at(t, f.hand)
                skin = parts[0][0]
                a, b = skin[rig.pad_ids], skin[rig.thumb_ids]
                gap = np.linalg.norm(a[:, None, :] - b, axis=2)
                if fraction in (0, 1):
                    self.assertGreater(gap.min(), 40)
                    continue
                i, j = np.unravel_index(gap.argmin(), gap.shape)
                self.assertTrue(0.5 < gap[i, j] < 2.5)
                contact = gesture(t, f.hand)[0]
                np.testing.assert_allclose(0.5 * (a[i] + b[j]), contact, atol=0.01)
                u = f.progress(t)
                normal = f.turn(xyz(f.tip) + [0, 0, 1], u) - f.point(u)
                self.assertLess(
                    ((a[i] - contact) @ normal) * ((b[j] - contact) @ normal), -0.2
                )

    def test_wrist_clearance_and_motion(self):
        rig = Hand()
        for f in FOLDS:
            wrists = []
            for frame in range(int(30 * f.start), int(30 * f.end) + 2):
                t = frame / 30
                parts, joints = rig.at(t, f.hand)
                wrists.append(joints[0])
                self.assertGreaterEqual(min(v[:, 2].min() for v, *_ in parts), 0.0)
                target = gesture(t, f.hand)[0]
                distance = np.linalg.norm(parts[0][0][rig.pad_ids] - target, axis=1)
                self.assertLess(distance.min(), 4)
            self.assertLess(np.linalg.norm(np.diff(wrists, axis=0), axis=1).max(), 13)

    def test_bare_wrist_and_left_solitaire(self):
        rig = Hand()
        self.assertTrue((rig.edge_counts == 2).all())
        for t in (6.25, 15.4, 21.1, 21.4, 22.15, 28.4, 36.4):
            for side in (-1, 1):
                parts, joints = rig.at(t, side)
                materials = [part[-1] for part in parts]
                self.assertEqual(materials.count("nail"), 5)
                self.assertEqual(
                    set(materials),
                    {"skin", "nail"} | ({"gold", "diamond"} if side == -1 else set()),
                )
                if side == -1:
                    # Measure the stone in coordinates of the proximal
                    # phalanx, through the hold, pinch and release.
                    center = parts[materials.index("diamond")][0].mean(axis=0)
                    axis = joints[14] - joints[13]
                    axis /= np.linalg.norm(axis)
                    offset = center - joints[13]
                    along = offset @ axis
                    radius = np.linalg.norm(offset - along * axis)
                    self.assertAlmostEqual(along, 18.49, delta=0.05)
                    self.assertAlmostEqual(radius, 8.43, delta=0.05)

    def test_smooth_motion(self):
        for s in (-1, 1):
            p = np.array([gesture(t / 30, s)[0] for t in range(1440)])
            delta = np.linalg.norm(np.diff(p, axis=0), axis=1)
            self.assertLess(max(delta), 22)
            self.assertLess(max(delta[180:1170]), 10)
            self.assertLess(max(delta[450:540]), 5)

    def test_closeup_framing_and_caption_trim(self):
        for t in np.arange(START, END, 1 / 30):
            cam = CloseUp(t, WIDTH)
            px, py = cam.project(gesture(t, -1)[0])
            self.assertTrue(
                30 < px < WIDTH - 30 and 30 < py < HEIGHT - 235, (t, px, py)
            )
        sample = [
            (0, 1, "skip"),
            (14.1, 14.717, "tail"),
            (14.7, 16.0, "first"),
            (25.0, 26.0, "last"),
        ]
        self.assertEqual(
            subtitles(sample),
            "1\n00:00:00,000 --> 00:00:01,300\nfirst\n\n2\n00:00:10,300 --> 00:00:10,800\nlast\n\n",
        )

    def test_subtitle_layout(self):
        lesson = json.loads(Path("lessons/puppy.json").read_text())
        for _, line in lesson["lines"]:
            self.assertLess(font(47).getlength(line) + 84, 1920 * 0.9)

    def test_visible_hand_pair(self):
        _, img = Studio(960).frame(15.4)
        rgb = np.asarray(img, dtype=int)
        # Light skin in both forearm areas and amber paper near the centre.
        for half in np.hsplit(rgb[300:460], 2):
            r, g, b = half.transpose(2, 0, 1)
            self.assertGreater(((r > 220) & (r - g > 18) & (b > 161)).sum(), 3500)
        p = rgb[210, 480]
        self.assertGreater(int(p[0] - p[2]), 60)


if __name__ == "__main__":
    unittest.main()
