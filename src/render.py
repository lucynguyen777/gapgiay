"""Run from repository root after python src/assets.py."""

import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"

import argparse
import json
import subprocess
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

import numpy as np

from graphics import compose
from motion import MOTION_CREDIT
from scene import Camera, Portrait, Studio
from voice import soundtrack

FPS = 30


def init(width, cues, tall):
    global studio, subtitles
    studio, subtitles = Studio(width, Portrait if tall else Camera), cues


REVIEW = (
    1,
    6.3,
    8,
    9,
    9.8,
    11.35,
    12,
    15.4,
    18.7,
    19.6,
    21,
    21.4,
    23.4,
    28,
    30,
    34,
    35,
    36,
    38.5,
    40.7,
    41.3,
    42.6,
    44.5,
    45.8,
    46.8,
    47.38,
    48.62,
    49.4,
    50.83,
    51.6,
)
CHECK_FRAMES = {round(t * FPS) for t in REVIEW}


def measure(cam):
    # Compare the projected mesh tip with the actual integer endpoint
    # submitted to the drawing API, including raster quantization.
    error = None
    if cam.ink is not None:
        error = float(np.linalg.norm(cam.ink - cam.nib) / cam.scale)
        cam.action.append(cam.ink)
    overlap = 0
    if cam.caption_box is not None:
        x, y, u, v = cam.caption_box
        # Area behind the opaque poster margins is outside the camera gate.
        if cam.vertical:
            y = max(round(455 * cam.ratio), y)
        elif cam.column:
            x = max(round(785 * cam.ratio) + 1, x)
        overlap = int(np.count_nonzero(cam.material[y : v + 1, x : u + 1]))
    bounds = np.max(cam.action, axis=0) / [cam.width, cam.height]
    return [error, overlap, *bounds.tolist()]


def segment(args):
    begin, end, out = args
    path = out / f"part-{begin:05}.mp4"
    cmd = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{studio.width}x{studio.height}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-filter_threads",
        "1",
        "-vf",
        "scale=out_color_matrix=bt709,format=yuv420p",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-c:v",
        "libx264",
        "-crf",
        "16",
        "-preset",
        "veryfast",
        "-threads",
        "2",
        str(path),
    ]
    stats = []
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as ff:
        for index in range(begin, end):
            cam, img = studio.frame(index / FPS)
            image = compose(cam, img, subtitles)
            stats.append(measure(cam))
            if index in CHECK_FRAMES:
                image.save(out / f"check-{index:04}.jpg", quality=94)
            ff.stdin.write(image.tobytes())
    if ff.returncode:
        raise RuntimeError("Encoder failed")
    return path.name, stats


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--width", type=int, choices=[960, 1280, 1920], default=1920)
    parser.add_argument(
        "--workers", type=int, default=max(1, min(4, (os.cpu_count() or 2) // 2))
    )
    parser.add_argument("--out", type=Path, default=Path("out"))
    parser.add_argument(
        "--layout", choices=["both", "wide", "portrait"], default="both"
    )
    args = parser.parse_args()
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    lesson = json.loads(Path("lessons/puppy.json").read_text())
    cues = soundtrack(lesson, out)
    credit = (
        "WebXR generic hand (MIT), adapted for this lesson. "
        "https://github.com/immersive-web/webxr-input-profiles/tree/f4992299601614adbfefd398dc8e281556bb7444/packages/assets/profiles/generic-hand"
    )
    (out / "description.txt").write_text(
        "Paper puppy | Easy origami in four folds\n\nFold a square, shape two ears and a little chin, then draw your puppy’s face. What will you name it?\n\n"
        + MOTION_CREDIT
        + "\n\n"
        + credit
        + "\n\n"
        + Path("WEBXR-LICENSE.md").read_text()
    )
    for tall in (False, True):
        if args.layout == "both" or tall == (args.layout == "portrait"):
            render(out, lesson, cues, args, tall)


def render(root, lesson, cues, args, tall):
    out = root / "portrait" if tall else root
    out.mkdir(exist_ok=True)
    length = round(lesson["duration"] * FPS)
    work = [(i, min(i + FPS * 2, length), out) for i in range(0, length, FPS * 2)]
    # Spawn isolates the native renderer from the inference thread pool.
    with ProcessPoolExecutor(
        args.workers,
        initializer=init,
        initargs=(args.width * 9 // 16 if tall else args.width, cues, tall),
        mp_context=get_context("spawn"),
    ) as pool:
        names = []
        measurements = []
        for name, samples in pool.map(segment, work):
            measurements.extend(samples)
            names.append(name)
            print(f"{len(names)}/{len(work)} segments", flush=True)
    (out / "projection.json").write_text(json.dumps(measurements))
    (out / "segments.txt").write_text("".join(f"file '{name}'\n" for name in names))
    subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "concat",
            "-i",
            str(out / "segments.txt"),
            "-i",
            str(root / "english.wav"),
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "160k",
            "-movflags",
            "+faststart",
            "-metadata:s:a:0",
            "language=eng",
            "-metadata",
            "comment=" + MOTION_CREDIT,
            str(out / "puppy.mp4"),
        ],
        check=True,
    )
    for name in names:
        (out / name).unlink()


if __name__ == "__main__":
    main()
