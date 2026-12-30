"""Export limits and regressions for the two Paper puppy cameras."""

import json
import unittest
from pathlib import Path

import numpy as np

from drawing import ENTER, EXIT, STROKES, blink, flap, marker, writer
from graphics import compose, on_paper
from hands import Hand
from motion import desk_frame
from paper import FOLDS, panels
from render import measure
from scene import Camera, Portrait, Studio
from score import duck, score
from verify import check_tail, levels, projection, silence
from voice import narration

LESSON = json.loads(Path("lessons/puppy.json").read_text())


class Sound(unittest.TestCase):
    def test_default_narrator_matches_paper_puppy(self):
        default = {"voice": "af_heart", "speed": 0.97, "lang": "en-us"}
        self.assertEqual(narration({}), default)
        self.assertEqual(narration(LESSON), default)

    def test_explicit_narrator_settings_are_preserved(self):
        settings = {"voice": "af_sarah", "speed": 1.02}
        self.assertEqual(narration(settings), {**settings, "lang": "en-us"})

    def test_synthesis_and_speech_envelope(self):
        rate = 24000
        music = score(LESSON["duration"], rate)
        self.assertGreater(np.std(music[-rate:]), 0.002)
        self.assertAlmostEqual(music[-1], 0)
        self.assertLessEqual(silence(music), 0.3)
        env = duck([(1, 2), (2.1, 3)], 4 * rate, rate)
        self.assertEqual(env[0], 1)
        self.assertAlmostEqual(env[rate], 0.35)
        self.assertLess(env[round(2.06 * rate)], 0.6)
        self.assertEqual(env[-1], 1)

    def test_encoded_limits(self):
        for tp, lufs in [(-1, -15), (-1.2, -13)]:
            levels(tp, lufs)
        for tp, lufs in [(-0.99, -14), (-2, -12.9), (-2, -15.1)]:
            with self.assertRaises(ValueError):
                levels(tp, lufs)
        samples = np.ones(24000)
        samples[240:7440] = 0
        self.assertEqual(silence(samples), 0.3)
        samples[7440:7680] = 0
        with self.assertRaises(ValueError):
            silence(samples)

    def test_cues(self):
        self.assertEqual(LESSON["voice"], "af_heart")
        self.assertLessEqual(LESSON["duration"], 54)
        self.assertEqual(len(LESSON["lines"]), 14)
        self.assertLess(LESSON["lines"][-2][0], STROKES[0].start)
        self.assertGreater(LESSON["lines"][-1][0], EXIT)
        self.assertTrue(
            all(b > a for (a, _), (b, _) in zip(LESSON["lines"], LESSON["lines"][1:]))
        )


class Finish(unittest.TestCase):
    def test_contact_with_visible_nib(self):
        h = Hand()
        for i in range(round(ENTER * 30), round(EXIT * 30)):
            t = i / 30
            pen, basis = marker(t)
            tip = pen[0][0]
            active = [s for s in STROKES if s.start <= t <= s.end]
            for stroke in active:
                ink = stroke.trace(t)[-1]
                self.assertLessEqual(
                    np.linalg.norm(tip - np.r_[ink, stroke.height]), 1.5
                )
            if i % 6 == 0:
                parts = writer(h, t, basis)
                self.assertGreater(min(v[:, 2].min() for v, *_ in parts), 0)
                axis = pen[0][-1] - tip
                axis /= np.linalg.norm(axis)
                for ids in (h.pad_ids, h.thumb_ids):
                    d = parts[0][0][ids] - tip
                    radial = d - np.outer((d @ axis).clip(0, 138), axis)
                    self.assertAlmostEqual(
                        np.linalg.norm(radial, axis=1).min(), 4.6, delta=0.25
                    )

    def test_blink_and_hinges(self):
        moments = np.arange(LESSON["duration"] - 3, LESSON["duration"], 1 / 30)
        self.assertLess(min(map(blink, moments)), 0.15)
        self.assertGreater(max(map(blink, moments)), 0.98)
        for k, top, pts in panels(EXIT):
            if top or k not in (1, 2):
                continue
            poses = np.stack([flap(t, k, pts) for t in moments])
            self.assertGreater(np.ptp(poses[:, :, 2]), 20)
            for i, j in ((0, 1), (1, 2), (2, 0)):
                lengths = np.linalg.norm(poses[:, i] - poses[:, j], axis=1)
                np.testing.assert_allclose(
                    lengths, np.linalg.norm(pts[i] - pts[j]), atol=1e-6
                )
            self.assertGreater(poses[:, :, 2].min(), 0)

    def test_last_three_seconds_ignore_text(self):
        frames = np.zeros((90, 90, 160), dtype=np.uint8)
        frames[:, 5, :] = np.arange(90)[:, None] * 9
        with self.assertRaises(ValueError):
            check_tail(frames)
        frames[:, 40:50, 38:49] = np.arange(90)[:, None, None] * 9
        self.assertLessEqual(check_tail(frames), 0.5)


class Framing(unittest.TestCase):
    def test_masks_and_captions(self):
        cues = [(a, a + 3.1, line) for a, line in LESSON["lines"]]
        for cls, w in [(Camera, 960), (Portrait, 540)]:
            studio = Studio(w, cls)
            for t in [9, 9.7, 11.36, 18.7, 21, 28, 32.7666, 34, 35, 41, 45.5]:
                cam, img = studio.frame(t)
                hand = cam.material > 0
                self.assertTrue(hand.any())
                baseline = np.asarray(img)[hand]
                overlay = img.copy()
                on_paper(overlay, cam)
                np.testing.assert_array_equal(np.asarray(overlay)[hand], baseline)
                compose(cam, img, cues)
                error, overlap, x, y = measure(cam)
                if error is not None:
                    self.assertLessEqual(error, 1.5)
                self.assertEqual(overlap, 0, (t, w))
                if cam.vertical:
                    self.assertLessEqual(x, 0.88)
                    self.assertLessEqual(y, 0.8)

    def test_elbows_outside_work_area(self):
        hand = Hand()
        for i in range(180, 361, 3):
            t = i / 30
            hand.at(t, 1)
            elbow = hand.arm.elbow @ desk_frame(t, 1)
            for cam in (Camera(t, 1920), Portrait(t, 1080)):
                x, y = cam.project(elbow)
                self.assertTrue(
                    x > (955 if cam.vertical else 1920) or y > cam.height, t
                )

    def test_projection_rejects_failed_frames(self):
        rows = [
            [
                0.1 if any(s.start <= i / 30 <= s.end for s in STROKES) else None,
                0,
                0.84,
                0.76,
            ]
            for i in range(LESSON["duration"] * 30)
        ]
        projection(rows, True, len(rows))
        for col, value in [(0, 1.51), (0, None), (1, 3), (2, 0.89), (3, 0.81)]:
            broken = np.array(rows, dtype=object)
            broken[1230, col] = value
            with self.assertRaises(ValueError):
                projection(broken.tolist(), True, len(rows))

    def test_native_portrait_and_end_card(self):
        for i in range(0, LESSON["duration"] * 30, 4):
            t = i / 30
            cam = Portrait(t, 1080)
            self.assertEqual(cam.height, 1920)
            for k, top, p in panels(FOLDS[-1].end if cam.intro else t):
                x, y = cam.project(flap(t, k, p)).T
                self.assertGreaterEqual(min(x), 17)
                self.assertLessEqual(max(x), 0.88 * 1080)
                self.assertGreaterEqual(min(y), 455)
                self.assertLessEqual(max(y), 1519)
