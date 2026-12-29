"""Extract a small, seam-blended upper-limb track from the studio's neutral take.

Inputs are motion_v2/actor.npz and motion_v4/data/st-dung-nhin.npz from the
studio revision documented in docs/MOTION.md. Only the converted track is
needed to animate the tutorial. Metres, Y-up in. Millimetres, Z-up out.
"""

import argparse
import itertools
import json
from pathlib import Path

import numpy as np


def rotate(q, v):
    """Apply the studio's packed XYZW quaternions to a bind-pose vector."""
    q = q.astype(float)
    q /= np.linalg.norm(q, axis=1, keepdims=True)
    xyz = q[:, :3]
    t = 2 * np.cross(xyz, v)
    return v + q[:, 3:] * t + np.cross(xyz, t)


def convert(actor, take):
    with np.load(actor, allow_pickle=False) as mesh:
        bind = dict(zip(mesh["joints"], mesh["points"], strict=True))
    bind.update(waist=bind["spine-4"], ribs=bind["spine-2"])
    bind["spine-3"] = bind["spine-1"]
    with np.load(take, allow_pickle=False) as m:
        if (
            str(m["source"]) != "Neutral_ID"
            or int(m["fps"]) != 30
            or len(m["quat"]) != 241
        ):
            raise ValueError("Expected the eight-second neutral V4 take")
        q = dict(zip(m["joints"], m["quat"].transpose(1, 0, 2), strict=True))
        root = m["root"].astype(float)
    # Rebuild the V4 chain, keeping shoulder sway and the independent
    # forearm and palm residuals. Re-centring removes the actor's idle pose.
    sides = []
    for side, mirror in (("l", 1), ("r", -1)):
        chain = ["pelvis", "waist", "ribs", "spine-3"] + [
            side + "-" + k for k in ("clavicle", "shoulder", "elbow", "hand")
        ]
        p = {"pelvis": root}
        for a, b in itertools.pairwise(chain):
            p[b] = p[a] + rotate(q[a], bind[b] - bind[a])
        shoulder, elbow, wrist = [p[k] for k in chain[-3:]]
        palm = rotate(q[chain[-1]], bind[side + "-finger-3-1"] - bind[chain[-1]])
        arm = elbow - shoulder
        fore = wrist - elbow
        channels = np.stack([shoulder, arm, fore, palm], axis=1)[:, :, [0, 2, 1]] * [
            mirror,
            1,
            1,
        ]
        sides.append((channels - channels.mean(axis=0)) * 1000)
    raw = np.stack(sides, axis=1)
    # 30 Hz to 10 Hz with a symmetric low-pass. Dissolve the last second
    # into the first so velocity is continuous at every wrap.
    filt = sum(w * raw[n : n + 237] for n, w in enumerate([1, 4, 6, 4, 1])) / 16
    step = filt[1::3]
    overlap = 10
    fade = np.linspace(0, 1, overlap)[:, None, None, None]
    fade = fade * fade * (3 - 2 * fade)
    data = step[overlap:].copy()
    data[-overlap:] += fade * (step[:overlap] - data[-overlap:])
    return {
        "fps": 10,
        "units": "0.01 mm",
        "channels": ["shoulder", "arm", "forearm", "palm"],
        "frames": np.rint(data.reshape(len(data), -1) * 100).astype(int).tolist(),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("actor", type=Path)
    cli.add_argument("take", type=Path)
    cli.add_argument("--out", type=Path, default=Path("lessons/arm-motion.json"))
    args = cli.parse_args()
    track = convert(args.actor, args.take)
    args.out.write_text(
        json.dumps(track, separators=(",", ":")).replace("],[", "],\n[") + "\n"
    )
