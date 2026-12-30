"""Check the first 20 timed scripts against the matrix and actual Kokoro takes."""

import csv
import json
from pathlib import Path

import numpy as np

from voice import narration, stamp, takes


ROOT = Path("docs/scripts")


def require(condition, location):
    if not condition:
        raise ValueError(location)


def milliseconds(text):
    h, m, rest = text.split(":")
    s, ms = rest.split(",")
    return ((int(h) * 60 + int(m)) * 60 + int(s)) * 1000 + int(ms)


def check(path, row):
    item = json.loads(path.read_text(encoding="utf-8"))
    duration = item["duration"]
    require(50 <= duration < 60, path)
    require(item["matrix_id"] == int(row["STT"]), path)
    require(item["title"] == row["Tiêu đề EN đề xuất"], path)
    require(item["keyword"] == row["Từ khóa YouTube"], path)
    require(narration(item) == dict(voice="af_heart", speed=0.97, lang="en-us"), path)
    board = path.with_suffix(".md").read_text(encoding="utf-8").splitlines()
    blocks = path.with_suffix(".srt").read_text(encoding="utf-8").strip().split("\n\n")
    limits = [t for t, _ in item["lines"][1:]] + [duration]
    require(item["lines"] and item["lines"][0][0] >= 0, path)
    gap = duration
    for i, (take, block, direction, limit) in enumerate(
        zip(takes(item), blocks, item["directions_vi"], limits, strict=True), 1
    ):
        start, end, words, audio = take
        where = f"{path.name} cue {i}"
        require(end + 0.09 <= limit, where)
        gap = min(gap, limit - end)
        require(np.isfinite(audio).all() and audio.std() > 1e-5, where)
        number, times, *lines = block.splitlines()
        require(1 <= len(lines) <= 2 and max(map(len, lines)) <= 40, where)
        text = " ".join(lines)
        begin, stop = times.split(" --> ")
        require(number == str(i) and words == text and begin == stamp(start), where)
        require(end <= milliseconds(stop) / 1000 < limit, where)
        line = f"| {start:.2f}–{limit:.2f} | {words} | {direction} |"
        require(direction.strip() and line in board, where)
    return len(blocks), gap


if __name__ == "__main__":
    matrix = Path("docs/matrix/GapGiay-vidIQ-100-50.csv")
    with matrix.open(encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source))[:20]
    require(len(rows) == 20, matrix)
    results = []
    for i, row in enumerate(rows, 1):
        (path,) = ROOT.glob(f"{i:02}-*.json")
        require(int(row["STT"]) == i, path)
        results.append(check(path, row))
    print(f"20 scripts, {sum(n for n, _ in results)} cues, "
          f"minimum gap {min(g for _, g in results):.3f} s")
