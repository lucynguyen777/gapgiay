"""Benchmark V4 and capture its exact camera-space triangle stream for Three.js."""

import ctypes as ct
import json
import struct
import subprocess
import time
from pathlib import Path

import numpy as np
from PIL import Image

from hands import gesture
from scene import Studio

DATA = Path("out/bench")
WIDTH, HEIGHT = 960, 540
FRAMES = range(606, 756)


def buffer(address, ctype, count):
    return np.ctypeslib.as_array((ctype * count).from_address(address)).copy()


def run():
    DATA.mkdir(exist_ok=True, parents=True)
    scene = Studio(WIDTH)
    scene.frame(FRAMES.start / 30)
    native = scene.render
    (DATA / "desk.bin").write_bytes(Image.fromarray(scene.bg).convert("RGBA").tobytes())
    times = []
    focus = []
    start_clock = 0

    def capture(w, h, scale, vertices, indices, count, rgb, noise):
        begin = time.perf_counter()
        native(w, h, scale, vertices, indices, count, rgb, noise)
        finish = time.perf_counter()
        times.append([begin - start_clock, finish - begin])
        faces = buffer(indices, ct.c_int32, 3 * count).reshape(-1, 3)
        verts = buffer(vertices, ct.c_float, 13 * (int(faces.max()) + 1)).reshape(
            -1, 13
        )
        assert np.isfinite(verts).all()
        # Preserve positions/normals/UV exactly. Reorient reflected triangles
        # so both lighting models see an outward-facing normal on the left hand.
        tri = verts[faces, :3]
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        flipped = (n * verts[faces, 3:6].mean(axis=1)).sum(axis=1) < 0
        faces[flipped] = faces[flipped, ::-1]
        ids = verts[faces[:, 0], 9].astype(int)
        groups = np.bincount(ids, minlength=5)
        path = DATA / f"{i}.bin"
        with path.open("wb") as out:
            out.write(struct.pack("<If5I", len(verts), scale, *groups))
            out.write(verts.astype("<f4", copy=False).tobytes())
            out.write(
                faces[np.argsort(ids, kind="stable")]
                .astype("<u4", copy=False)
                .tobytes()
            )

    scene.render = capture
    for i in FRAMES:
        t = i / 30
        start_clock = time.perf_counter()
        cam, img = scene.frame(t)
        (DATA / f"v4-{i}.rgb").write_bytes(img.tobytes())
        focus.append(cam.project(gesture(t, -1)[0]).tolist())
    (DATA / "native.json").write_text(json.dumps({"timings": times, "focus": focus}))
    subprocess.run(
        [
            "g++",
            "-std=c++17",
            "-O2",
            "-Isrc",
            "experiment/enamel.cpp",
            "-o",
            str(DATA / "enamel"),
        ],
        check=True,
    )
    with (DATA / "polish.bin").open("wb") as out:
        subprocess.run([str(DATA / "enamel")], stdout=out, check=True)
    print("V4 preparation and raster seconds per frame:", np.mean(times, axis=0))


if __name__ == "__main__":
    run()
