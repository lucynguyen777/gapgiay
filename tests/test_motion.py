"""Arm transfer and manicure regression tests for the paper puppy shot."""

import unittest
from unittest.mock import patch

import numpy as np

from closeup import END, HEIGHT, START, WIDTH, CloseUp
from hands import Hand, gesture
from motion import FRAMES, LOWER, RATE, UPPER, finger_curl, finger_drives, take
from paper import FOLDS
from scene import Camera, Studio


class TestMotion(unittest.TestCase):
    def test_capture_wrap_and_handedness(self):
        self.assertEqual(FRAMES.shape, (69, 2, 4, 3))
        self.assertGreater(np.linalg.norm(take(5.1, -1) - take(5.1, 1)), 1)
        for side in (-1, 1):
            t = 4.7
            period = len(FRAMES) / RATE
            np.testing.assert_allclose(take(t + period, side), take(t, side), atol=1e-8)
            # The spline must have matching velocities across the loop.
            h = 1e-5
            left = (take(t, side) - take(t - h, side)) / h
            right = (take(t + h, side) - take(t, side)) / h
            np.testing.assert_allclose(left, right, atol=0.03)

    def test_skeleton_through_lesson(self):
        hand = Hand()
        for side in (-1, 1):
            previous = None
            # Sample the whole performance including entry, setup and exit.
            for frame in range(141, 1201, 3):
                t = frame / 30
                parts, _ = hand.at(t, side)
                arm = hand.arm
                self.assertAlmostEqual(np.linalg.norm(arm.elbow - arm.shoulder), UPPER)
                self.assertAlmostEqual(np.linalg.norm(arm.elbow - arm.wrist), LOWER)
                self.assertAlmostEqual(np.linalg.det(arm.forearm), 1)
                self.assertAlmostEqual(np.linalg.det(arm.hand), 1)
                self.assertGreater(
                    arm.forearm[:, 1] @ arm.hand[:, 1], np.cos(np.radians(42))
                )
                if previous is not None:
                    self.assertLess(np.linalg.norm(arm.elbow - previous.elbow), 60)
                    self.assertLess(abs(arm.twist - previous.twist), np.deg2rad(10))
                previous = arm
                self.assertGreater(min(p[:, 2].min() for p, *_ in parts), 0)
                index = parts[0][0][hand.pad_ids]
                self.assertLess(
                    np.linalg.norm(index - gesture(t, side)[0], axis=1).min(), 3
                )

    def test_actor_affects_pose_without_displacing_contact(self):
        hand = Hand()
        for side in (-1, 1):
            moving, joints = hand.at(15.5, side)
            elbow = hand.arm.elbow
            with patch("hands.take", return_value=np.zeros((4, 3))):
                still, rest = hand.at(15.5, side)
            self.assertGreater(np.linalg.norm(joints[0] - rest[0]), 0.05)
            self.assertGreater(np.linalg.norm(elbow - hand.arm.elbow), 0.1)
            for parts in (moving, still):
                pad = parts[0][0][hand.pad_ids]
                contact = gesture(15.5, side)[0]
                self.assertLess(np.linalg.norm(pad - contact, axis=1).min(), 1)

    def test_opposition_stops_only_pinching_digits(self):
        a = finger_curl(11.8, 1, 1, 0.41)
        b = finger_curl(12.2, 1, 1, 0.41)
        np.testing.assert_array_equal(a[:2], 0)
        self.assertTrue(np.all(np.linalg.norm((a - b)[2:], axis=1) > 0.001))
        self.assertTrue(
            np.all(np.linalg.norm(finger_curl(11.8, 1, 0, 0.41), axis=1) > 0)
        )

    def test_closed_nail_shells_follow_distal_bones(self):
        h = Hand()
        for _, vertices, faces in h.nails:
            self.assertEqual(len(vertices), len(h.enamel))
            edges = np.vstack([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
            _, counts = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
            self.assertTrue(np.all(counts == 2))
        for t in (15.4, 21.16, 21.4, 22.1, 28.4):
            for s in (-1, 1):
                parts, joints = h.at(t, s)
                for k, tip in enumerate((8, 12, 16, 20, 4)):
                    # Distal bone length and nail attachment are pose-invariant.
                    bone, rest, _ = h.nails[k]
                    expected = np.linalg.norm(rest - h.j[bone], axis=1) * 0.86
                    actual = np.linalg.norm(parts[1 + k][0] - joints[tip - 1], axis=1)
                    np.testing.assert_allclose(expected, actual, atol=1e-6)

    def test_rose_and_white_on_every_nail(self):
        studio = Studio(960)
        cam, img = studio.frame(15.4)
        pixels = np.asarray(img, dtype=int)
        for side in (-1, 1):
            parts, _ = studio.hand.at(15.4, side)
            for verts, _, _, material in parts:
                if material != "nail":
                    continue
                x, y = np.rint(cam.project(verts)).astype(int).T
                r, g, b = pixels[y, x].T
                pink = (r > 160) & (r - g > 27) & (g > 98) & (b - g > 14)
                white = (r > 170) & (np.abs(r - g) < 12) & (np.abs(b - g) < 13)
                self.assertGreater(pink.sum(), 125)
                self.assertGreater(white.sum(), 36)
                self.assertFalse(((r > 145) & (g < 60) & (b < 90)).any())

    def test_staggered_joints_keep_endpoints(self):
        drives = np.array([finger_drives(g) for g in np.linspace(0, 1, 81)])
        np.testing.assert_allclose(drives[0], 0)
        np.testing.assert_allclose(drives[-1], 1)
        self.assertGreater(np.diff(drives, axis=0).min(), 0)
        # Little finger gathers first, then the ring and middle fingers.
        middle, ring, little = drives[40, 2:, 2]
        self.assertTrue(little > ring > middle)
        self.assertGreater(little - middle, 0.20)
        self.assertTrue((drives[40, :, 1] > drives[40, :, 3]).all())

    def test_smooth_release_and_lift(self):
        hand = Hand()
        for fold in FOLDS:
            tips = []
            # Include four frames on each side of the authored fold.
            for i in range(int(fold.start * 30) - 4, int(fold.end * 30) + 5):
                parts, landmarks = hand.at(i / 30, fold.hand)
                tips.append(landmarks[[4, 8, 12, 16, 20]])
                target = gesture(i / 30, fold.hand)[0]
                pad = parts[0][0][hand.pad_ids]
                self.assertLess(np.linalg.norm(pad - target, axis=1).min(), 1.75)
            # Third finite difference of each fingertip, in mm/frame^3.
            jerk = np.linalg.norm(np.diff(tips, n=3, axis=0), axis=2)
            self.assertLess(jerk.max(), 0.85, fold.label)
            self.assertLess(np.sqrt((jerk**2).mean()), 0.28, fold.label)

    def test_far_corner_headroom(self):
        hand = Hand()
        for i in range(30 * 10, 30 * 12 + 1):
            t = i / 30
            parts, _ = hand.at(t, 1)
            cam = Camera(t, 1920)
            top = min(cam.project(v)[:, 1].min() for v, *_ in parts)
            self.assertGreater(top, 24, t)

    def test_nails_clear_caption_panel(self):
        hand = Hand()
        for t in np.arange(START, END, 0.1):
            parts, _ = hand.at(t, -1)
            xy = CloseUp(t, WIDTH).project(
                np.vstack([v for v, _, _, m in parts if m == "nail"])
            )
            self.assertGreater(xy.min(), 22, t)
            self.assertLess(xy[:, 0].max(), WIDTH - 22, t)
            self.assertLess(xy[:, 1].max(), HEIGHT - 222, t)


if __name__ == "__main__":
    unittest.main()
