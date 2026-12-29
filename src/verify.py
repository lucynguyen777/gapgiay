"""Reject broken exports. This is a technical check, not an artistic rating."""

import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

from paper import FOLDS
from voice import stamp


def require(condition, label):
    if not condition:
        raise ValueError(label)


def verify(folder):
    lesson = json.loads(Path("lessons/puppy.json").read_text())
    path = str(folder / "puppy.mp4")
    streams = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", path]
        )
    )["streams"]
    v, a = streams
    require(v["codec_name"] == "h264" and a["codec_name"] == "aac", "Video/audio codec")
    require(
        v["width"] in [960, 1280, 1920] and v["height"] * 16 == v["width"] * 9,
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
            "scale=160:90",
            "-pix_fmt",
            "gray",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    frames = np.frombuffer(raw, dtype="u1").reshape(-1, 90, 160)
    require(len(frames) == 30 * lesson["duration"], "Decoded frame count")
    require(frames.mean(axis=(1, 2)).min() > 15, "Black frame")
    same = np.max(np.abs(np.diff(frames.astype(np.int16), axis=0)), axis=(1, 2)) <= 4
    change = np.flatnonzero(~same)
    hold = max(np.diff(np.r_[0, change + 1, len(frames)])) / 30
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
    require(
        peak <= -0.7 and abs(level + 14) <= 1, f"Loudness {level} LUFS / {peak} dBTP"
    )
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
                "16000",
                "-f",
                "f32le",
                "-",
            ]
        ),
        dtype="<f4",
    )
    captions = (folder / "puppy.srt").read_text(encoding="utf8").strip().split("\n\n")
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
            wave[round(16000 * start) : round(16000 * stop)].std() > 0.025,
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
    }
    (folder / "checks.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result))


if __name__ == "__main__":
    verify(Path(sys.argv[1] if len(sys.argv) > 1 else "out"))
