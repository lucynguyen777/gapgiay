"""Build a five-second side-by-side animation from the two captured RGB streams."""

import json
import subprocess
from pathlib import Path

import numpy as np
from export import DATA, FRAMES, HEIGHT, WIDTH
from PIL import Image, ImageDraw

from graphics import CREAM, INK, font
from motion import MOTION_CREDIT
from voice import soundtrack


def summarize(rows):
    t = np.array(rows)
    if t.shape != (len(FRAMES), 2) or not np.isfinite(t).all() or (t[:, 1] <= 0).any():
        raise ValueError("Incomplete timing data")
    return {
        "preparation_s": float(t[:, 0].mean()),
        "mean_s": float(t[:, 1].mean()),
        "median_s": float(np.median(t[:, 1])),
        "p95_s": float(np.quantile(t[:, 1], 0.95)),
    }


def compose(index, focus, means, cues):
    slide = Image.new("RGB", (1920, 1080), CREAM)
    d = ImageDraw.Draw(slide)
    d.rectangle((0, 644, 1919, 719), fill=INK)
    # Use the same tracking point for both close-ups. Both full frames are
    # also included at 1:1, without guides or title overlays on the model.
    x = int(np.clip(round(focus[0]) - 223, 0, WIDTH - 384))
    y = int(np.clip(round(focus[1]) - 92, 0, HEIGHT - 144))
    for side, mode, title, note, filename in (
        (0, "RGB", "V4", "CPU rasterizer", f"v4-{index}.rgb"),
        (1, "RGBA", "Three.js", "WebGPU  ·  SwiftShader CPU", f"three-{index}.rgba"),
    ):
        left = side * WIDTH
        pixels = Image.frombytes(
            mode, (WIDTH, HEIGHT), (DATA / filename).read_bytes()
        ).convert("RGB")
        if np.asarray(pixels).std() < 12:
            raise ValueError(f"Empty render at {index}")
        slide.paste(pixels, (left, 104))
        detail = pixels.crop((x, y, x + 384, y + 144)).resize(
            (960, 360), Image.Resampling.LANCZOS
        )
        slide.paste(detail, (left, 720))
        d.text((left + 34, 52), title, INK, font=font(48, True), anchor="lm")
        d.text(
            (left + (140 if side == 0 else 263), 56),
            note,
            INK,
            font=font(27),
            anchor="lm",
        )
        d.text(
            (left + 922, 54),
            f"{means[side]:.4f} s/frame",
            INK,
            font=font(32),
            anchor="rm",
        )
    d.line((960, 0, 960, 643), fill=CREAM, width=4)
    d.line((960, 720, 960, 1079), fill=CREAM, width=4)
    t = index / 30
    d.text((32, 680), "2.5×   ·   Left ear", CREAM, font=font(29), anchor="lm")
    d.text((1884, 680), f"{t:.2f} s", CREAM, font=font(29), anchor="rm")
    for a, b, line in cues:
        if a <= t < b:
            d.text((960, 679), line, CREAM, font=font(34), anchor="mm")
    d.line(
        (0, 717, 1920 * (index - FRAMES.start + 1) / len(FRAMES), 717),
        fill="#ffc46b",
        width=5,
    )
    return slide


def main():
    left = json.loads((DATA / "native.json").read_text())
    right = json.loads((DATA / "webgpu.json").read_text())
    assert right["architecture"] == "swiftshader" and right["backend"] == "WebGPU"
    a, b = summarize(left["timings"]), summarize(right["timings"])
    results = {
        "sample_size": len(FRAMES),
        "frame_numbers": [FRAMES.start, FRAMES.stop - 1],
        "width": WIDTH,
        "height": HEIGHT,
        "revision": right["version"],
        "backend": right["backend"],
        "adapter": right["architecture"],
        "native": a,
        "three": b,
        "raster_ratio": b["mean_s"] / a["mean_s"],
        "with_pose_ratio": (a["preparation_s"] + b["mean_s"] + b["preparation_s"])
        / (a["preparation_s"] + a["mean_s"]),
    }
    print(results, flush=True)
    (DATA / "results.json").write_text(json.dumps(results, indent=2) + "\n")
    positions = np.array(left["focus"])
    smooth = np.pad(positions, ((4, 4), (0, 0)), mode="edge")
    cues = soundtrack(json.loads(Path("lessons/puppy.json").read_text()), DATA)
    dest = DATA / "comparison.mp4"
    args = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1920x1080",
        "-framerate",
        "30",
        "-i",
        "pipe:0",
        "-ss",
        "20.2",
        "-i",
        str(DATA / "english.wav"),
        "-t",
        "5",
        "-c:v",
        "libx264",
        "-crf",
        "15",
        "-preset",
        "veryfast",
        "-pix_fmt",
        "yuv420p",
        "-vf",
        "scale=out_color_matrix=bt709",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-threads",
        "4",
        "-c:a",
        "aac",
        "-b:a",
        "160k",
        "-movflags",
        "+faststart",
        "-metadata",
        "comment="
        + MOTION_CREDIT
        + " WebXR generic hand (MIT), copyright 2019 Amazon.",
        "-metadata:s:a:0",
        "language=eng",
        str(dest),
    ]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as proc:
        for i, index in enumerate(FRAMES):
            frame = compose(
                index, smooth[i : i + 9].mean(axis=0), [a["mean_s"], b["mean_s"]], cues
            )
            proc.stdin.write(frame.tobytes())
    if proc.returncode:
        raise RuntimeError("Comparison encoder failed")
    stream = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-count_frames",
                "-of",
                "json",
                "-show_streams",
                str(dest),
            ]
        )
    )["streams"]
    assert int(stream[0]["nb_read_frames"]) == 150
    assert all(abs(float(s["duration"]) - 5) < 1 / 30 for s in stream)
    assert stream[0]["r_frame_rate"] == "30/1"
    print(dest, "150 frames, 5 s")


if __name__ == "__main__":
    main()
