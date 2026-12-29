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

from graphics import compose
from motion import MOTION_CREDIT
from scene import Studio
from voice import soundtrack

FPS = 30


def init(width, cues):
    global studio, subtitles
    studio, subtitles = Studio(width), cues


def frame(index):
    return compose(*studio.frame(index / FPS), subtitles)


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
        f"{studio.width}x{studio.width * 9 // 16}",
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
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as ff:
        for index in range(begin, end):
            image = frame(index)
            if index in (30, 294, 363, 456, 592, 643, 820, 938, 1044, 1108, 1341):
                image.save(out / f"check-{index:04}.jpg", quality=94)
            ff.stdin.write(image.tobytes())
    if ff.returncode:
        raise RuntimeError("Encoder failed")
    return path.name


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--width", type=int, choices=[960, 1280, 1920], default=1920)
    parser.add_argument(
        "--workers", type=int, default=max(1, min(4, (os.cpu_count() or 2) // 2))
    )
    parser.add_argument("--out", type=Path, default=Path("out"))
    args = parser.parse_args()
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    lesson = json.loads(Path("lessons/puppy.json").read_text())
    cues = soundtrack(lesson, out)
    length = round(lesson["duration"] * FPS)
    work = [(i, min(i + FPS * 2, length), out) for i in range(0, length, FPS * 2)]
    # Spawn isolates the native renderer from the inference thread pool.
    with ProcessPoolExecutor(
        args.workers,
        initializer=init,
        initargs=(args.width, cues),
        mp_context=get_context("spawn"),
    ) as pool:
        names = []
        for name in pool.map(segment, work):
            names.append(name)
            print(f"{len(names)}/{len(work)} segments", flush=True)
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
            str(out / "english.wav"),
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
