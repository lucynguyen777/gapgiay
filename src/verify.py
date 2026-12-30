"""Reject broken exports. This is a technical check, not an artistic rating."""

import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

from paper import FOLDS
from voice import SR, narration, stamp, takes


def require(condition, label):
    if not condition:
        raise ValueError(label)


def silence(wave, rate=24000):
    # -50 dBFS threshold on 10 ms RMS windows. Count even the final decay.
    hop = rate // 100
    rms = np.sqrt(np.mean(wave[: len(wave) // hop * hop].reshape(-1, hop) ** 2, axis=1))
    active = np.flatnonzero(rms > 10 ** (-50 / 20))
    gap = (np.diff(np.r_[-1, active, len(rms)]).max() - 1) * hop / rate
    require(gap <= 0.3, f"Quiet gap {gap:.3f} s")
    return float(gap)


def hold_seconds(frames):
    delta = np.abs(np.diff(frames.astype(np.int16), axis=0))
    change = np.flatnonzero(delta.max(axis=(1, 2)) > 4)
    return float(max(np.diff(np.r_[0, change + 1, len(frames)])) / 30)


def check_tail(frames):
    # Restrict the test to the moving puppy. Caption changes do not count.
    h, w = frames.shape[1:]
    tail = frames[-90:, int(0.30 * h) : int(0.68 * h), int(0.14 * w) : int(0.86 * w)]
    hold = hold_seconds(tail)
    require(hold <= 0.5, f"Static ending {hold:.3f} s")
    return hold


def projection(samples, tall, count):
    from drawing import STROKES

    expected = [
        i for i in range(count) if any(s.start <= i / 30 <= s.end for s in STROKES)
    ]
    actual = [i for i, row in enumerate(samples) if row[0] is not None]
    require(
        len(samples) == count and expected == actual, "Missing projected pen samples"
    )
    error = max(samples[i][0] for i in actual)
    require(error <= 1.5, f"Pen drift {error:.3f} mm")
    overlap = sum(row[1] for row in samples)
    require(overlap == 0, f"Caption / hand overlap {overlap} px")
    x, y = np.max([row[2:] for row in samples], axis=0)
    if tall:
        require(
            x <= 0.88 and y <= 0.80, f"Portrait safe area exceeded {x:.3f} / {y:.3f}"
        )
    return {
        "pen_frames": len(actual),
        "max_pen_mm": round(error, 4),
        "caption_overlap_px": overlap,
        "max_x_fraction": round(float(x), 4),
        "max_y_fraction": round(float(y), 4),
    }


def levels(peak, level):
    require(peak <= -1 and abs(level + 14) <= 1, f"Loudness {level} LUFS / {peak} dBTP")


def verify(root, tall=False):
    folder = root / "portrait" if tall else root

    lesson = json.loads(Path("lessons/puppy.json").read_text())
    require(
        lesson["duration"] <= 54 and narration(lesson)["voice"] == "af_heart",
        "Lesson duration or voice",
    )
    credit = (root / "description.txt").read_text()
    require(
        all(
            term in credit
            for term in (
                "100STYLE",
                "Ian Mason",
                "CC BY 4.0",
                "WebXR generic hand",
                "MIT",
                "2019 Amazon",
            )
        ),
        "Missing credit",
    )
    path = str(folder / "puppy.mp4")
    streams = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", path]
        )
    )["streams"]
    v, a = streams
    require(v["codec_name"] == "h264" and a["codec_name"] == "aac", "Video/audio codec")
    w, h = (v["height"], v["width"]) if tall else (v["width"], v["height"])
    require(
        w in [960, 1280, 1920] and h * 16 == w * 9,
        "Resolution",
    )
    require(
        v["r_frame_rate"] == "30/1" and v["pix_fmt"] == "yuv420p", "Frame rate / format"
    )
    for stream in streams:
        require(
            abs(float(stream["duration"]) - lesson["duration"]) < 1 / 30, "Duration"
        )
    # Check all frames, including every chunk boundary. Short teaching holds are intentional.
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-xerror",
            "-loglevel",
            "error",
            "-i",
            path,
            "-an",
            "-vf",
            "scale=90:160" if tall else "scale=160:90",
            "-pix_fmt",
            "gray",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    frames = np.frombuffer(raw, dtype="u1").reshape(
        (-1, 160, 90) if tall else (-1, 90, 160)
    )
    require(len(frames) == 30 * lesson["duration"], "Decoded frame count")
    require(frames.mean(axis=(1, 2)).min() > 15, "Black frame")
    hold = hold_seconds(frames)
    ending = check_tail(frames)
    metrics = projection(
        json.loads((folder / "projection.json").read_text()), tall, len(frames)
    )
    require(hold < 2.5, f"Static shot lasted {hold}s")
    for f in FOLDS:
        active = frames[round(f.start * 30) : round(f.end * 30)]
        require(np.max(np.std(active, axis=0)) > 25, "No movement in " + f.label)
    # Measure the encoded audio, not just the premix.
    log = subprocess.run(
        [
            "ffmpeg",
            "-nostats",
            "-i",
            path,
            "-vn",
            "-af",
            "loudnorm=print_format=json",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        check=True,
    ).stderr
    stats = json.loads(log[log.rindex("{") : log.rindex("}") + 1])
    peak, level = float(stats["input_tp"]), float(stats["input_i"])
    levels(peak, level)
    wave = np.frombuffer(
        subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                path,
                "-vn",
                "-ac",
                "1",
                "-ar",
                str(SR),
                "-f",
                "f32le",
                "-",
            ]
        ),
        dtype="<f4",
    )
    gap = silence(wave[: round(lesson["duration"] * SR)])
    # Check that the decoded audio contains each actual af_heart take.
    # Music and paper foley alone could easily pass a cue energy check.
    correlations = []
    for start, _, _, speech in takes(lesson):
        i = round(start * SR)
        matched = wave[i : i + len(speech)]
        correlation = float(np.corrcoef(matched, speech)[0, 1])
        require(correlation >= 0.78, f"Speech mismatch at {start}: {correlation:.3f}")
        correlations.append(correlation)
    captions = (root / "puppy.srt").read_text(encoding="utf8").strip().split("\n\n")
    require(len(captions) == len(lesson["lines"]), "Subtitle count")
    for i, (block, (start, text)) in enumerate(
        zip(captions, lesson["lines"], strict=True)
    ):
        no, times, caption = block.splitlines()
        begin, end = times.split(" --> ")
        require(
            int(no) == i + 1 and begin == stamp(start) and text == caption,
            "Wrong cue " + no,
        )
        h, m, s, ms = map(int, re.split("[:,]", end))
        stop = 3600 * h + 60 * m + s + 0.001 * ms
        next_start = (
            lesson["lines"][i + 1][0] if i + 1 < len(captions) else lesson["duration"]
        )
        require(start < stop <= next_start, "Overlapping cues")
        require(
            wave[round(SR * start) : round(SR * stop)].std() > 0.025,
            "Silent cue " + no,
        )
    result = {
        "size": [v["width"], v["height"]],
        "fps": 30,
        "seconds": float(v["duration"]),
        "frames": len(frames),
        "cues": len(captions),
        "integrated_lufs": level,
        "true_peak_dbtp": peak,
        "max_static_s": round(float(hold), 3),
        "folds": len(FOLDS),
        "max_quiet_s": gap,
        "last_three_static_s": round(ending, 3),
        "min_voice_correlation": round(min(correlations), 4),
        **metrics,
    }
    (folder / "checks.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result))


if __name__ == "__main__":
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "out")
    verify(root)
    verify(root, True)
