"""A phone-friendly close-up of the left hand, rendered with its own camera."""

import argparse
import json
import subprocess
from pathlib import Path

from PIL import ImageDraw

from graphics import CREAM, font, guide
from motion import MOTION_CREDIT
from paper import ease
from scene import Camera, Studio
from voice import soundtrack, stamp

START, END, FPS = 14.7, 25.5, 30
WIDTH, HEIGHT = 1080, 1350


class CloseUp(Camera):
    def __init__(self, t, width):
        super().__init__(t, width)
        self.height = width * 5 // 4
        self.ratio = width / WIDTH
        self.offset[:] = 0
        # Open on the enamel detail. Pull back in time to show the arrow
        # and the corner together as the wrist lifts.
        detail = 1 - ease(t, 16.02, 18.12)
        release = ease(t, 23.64, 24.84)
        self.scale = self.ratio * (5.14 + 3.6 * detail - 0.38 * release)
        # Follow the left hand as it travels from the middle to the corner.
        x = -44 - 118 * ease(t, 15.18, 17.26)
        x += (
            57 * ease(t, 20.76, 22.51)
            + 27 * ease(t, 22.76, 23.4)
            - 36 * ease(t, 23.4, 24.36)
        )
        y = -42 + 14 * ease(t, 17, 19) + 15 * ease(t, 20.35, 21.14)
        y += -66 * ease(t, 21.14, 22.6) + 33 * ease(t, 22.77, 23.45)
        x -= 11 * detail + 22 * release
        y -= 3 * detail + 8 * ease(t, 16.9, 17.85) * (1 - ease(t, 18.3, 19.75))
        y -= 9 * ease(t, 21.7, 22.5) * (1 - ease(t, 22.5, 23.32))
        y -= 58 * release
        self.center[:] = (x, y, 0)


def shot_cues(cues):
    """Exclude caption tails lasting less than one frame at either cut."""
    return [
        (a, b, text) for a, b, text in cues if min(END, b) - max(START, a) >= 1 / FPS
    ]


def detail(studio, t, cues):
    cam, img = studio.frame(t)
    draw = ImageDraw.Draw(img, "RGBA")
    if t >= 18.4:
        guide(draw, cam, t)
    for start, end, line in shot_cues(cues):
        if start <= t < end:
            letters = font(48)
            split = min(
                (i for i, char in enumerate(line) if char == " "),
                key=lambda i: abs(i - len(line) / 2),
                default=len(line),
            )
            lines = [line[:split], line[split + 1 :]] if split < len(line) else [line]
            w = max(draw.textlength(s, font=letters) for s in lines) + 76
            h = len(lines) * 59 + 36
            x, y = WIDTH / 2, HEIGHT - 68
            draw.rounded_rectangle(
                (x - w / 2, y - h, x + w / 2, y), radius=32, fill=(17, 47, 55, 239)
            )
            for i, s in enumerate(lines):
                draw.text(
                    (x, y - h + 46 + 59 * i), s, font=letters, fill=CREAM, anchor="mm"
                )
            break
    return img


def subtitles(cues):
    blocks = []
    for start, end, line in shot_cues(cues):
        a = stamp(max(start, START) - START)
        b = stamp(min(end, END) - START)
        blocks.append(f"{len(blocks) + 1}\n{a} --> {b}\n{line}\n\n")
    return "".join(blocks)


def main(folder):
    folder.mkdir(exist_ok=True, parents=True)
    lesson = json.loads(Path("lessons/puppy.json").read_text())
    cues = soundtrack(lesson, folder)
    studio = Studio(WIDTH, CloseUp)
    output = folder / "left-hand.mp4"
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
        f"{WIDTH}x{HEIGHT}",
        "-framerate",
        str(FPS),
        "-i",
        "pipe:0",
        "-ss",
        str(START),
        "-i",
        str(folder / "english.wav"),
        "-t",
        str(END - START),
        "-c:v",
        "libx264",
        "-threads",
        "3",
        "-crf",
        "16",
        "-preset",
        "veryfast",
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
        "-c:a",
        "aac",
        "-b:a",
        "160k",
        "-metadata:s:a:0",
        "language=eng",
        "-metadata",
        "comment=" + MOTION_CREDIT,
        "-movflags",
        "+faststart",
        str(output),
    ]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as ff:
        for frame in range(round(START * FPS), round(END * FPS)):
            ff.stdin.write(detail(studio, frame / FPS, cues).tobytes())
    if ff.returncode:
        raise RuntimeError("Close-up encoding failed")
    output.with_suffix(".srt").write_text(subtitles(cues), encoding="utf8")
    print(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("out/closeup"))
    main(parser.parse_args().out)
