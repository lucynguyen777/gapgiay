"""Arm transfer and manicure regression tests for the paper puppy shot."""

import unittest
from unittest.mock import patch

import numpy as np

from hands import Hand, gesture
from motion import FRAMES, LOWER, RATE, UPPER, finger_curl, take
from scene import Studio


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

    def test_visible_ruby_polish(self):
        _, img = Studio(960).frame(15.4)
        r, g, b = np.asarray(img, dtype=int).transpose(2, 0, 1)
        mask = (r > 145) & (g < 60) & (b < 90)
        for half in np.hsplit(mask, 2):
            self.assertGreater(half.sum(), 900)


if __name__ == "__main__":
    unittest.main()
