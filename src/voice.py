"""Create individual English cues offline. Reuse takes across edits and renders."""

import hashlib
import json
from pathlib import Path

import numpy as np

from score import duck, score

CACHE = Path(".cache")
SR = 24000


def narration(lesson):
    """Use the studio's American English narrator unless a lesson specifies its own take."""
    return {
        "voice": lesson.get("voice", "af_heart"),
        "speed": lesson.get("speed", 0.97),
        "lang": "en-us",
    }


def takes(lesson):
    settings = narration(lesson)
    model = None
    for i, (start, line) in enumerate(lesson["lines"]):
        params = {"text": line, **settings}
        key = hashlib.sha256(json.dumps(params).encode()).hexdigest()[:20]
        audio = CACHE / (key + ".npy")
        if not audio.exists():
            if model is None:
                from kokoro_onnx import Kokoro

                model = Kokoro(
                    str(CACHE / "kokoro-v1.0.int8.onnx"), str(CACHE / "voices-v1.0.bin")
                )
            data, rate = model.create(**params)
            assert rate == SR
            np.save(audio, data)
        data = np.load(audio)
        end = start + len(data) / SR
        print(f"{i + 1:2d}  {start:5.2f} - {end:5.2f}   {line}", flush=True)
        yield start, end, line, data


if __name__ == "__main__":
    list(takes(json.loads(Path("lessons/puppy.json").read_text())))


def rustle(track, t, seconds, amplitude, rng, taps=6):
    """Dry, short broadband foley. No external sounds or music."""
    n = round(seconds * SR)
    x = np.linspace(0.0, 1.0, n)
    white = rng.standard_normal(n + 1)
    bright = np.diff(white)
    noise = 0.52 * bright + 0.48 * np.convolve(white, np.ones(4) / 2.0, mode="same")[:n]
    env = np.full(n, 0.15)
    for dt in rng.uniform(0.04, 0.95, taps):
        env += np.exp(-np.square((x - dt) / rng.uniform(0.006, 0.055))) * rng.uniform(
            0.2, 1.0
        )
    sample = noise * env * np.sin(np.pi * x) ** 0.75
    start = int(t * SR)
    track[start : start + n] += amplitude * sample


def stamp(seconds):
    ms = round(1000 * seconds)
    return (
        f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"
    )


def soundtrack(lesson, out):
    import subprocess
    import wave

    from drawing import STROKES
    from paper import FOLDS

    track = np.zeros(round(SR * lesson["duration"]), dtype=float)
    cues, srt = [], []
    recordings = list(takes(lesson))
    for i, (start, end, line, audio) in enumerate(recordings):
        gap = recordings[i + 1][0] if i + 1 < len(recordings) else lesson["duration"]
        if end + 0.09 > gap or not np.isfinite(audio).all() or np.std(audio) < 1e-5:
            raise ValueError(f"Bad audio or overlap in line {i + 1}")
        stop = min(gap - 0.1, max(start + len(line) / 17, end + 0.55))
        cues.append((start, stop, line))
        srt.append(f"{i + 1}\n{stamp(start)} --> {stamp(stop)}\n{line}\n\n")
        pos = round(start * SR)
        track[pos : pos + len(audio)] += audio * (0.115 / np.std(audio))
    (out / "puppy.srt").write_text("".join(srt), encoding="utf-8")
    speech = track
    track = np.zeros_like(speech)
    rng = np.random.default_rng(257)
    for f in FOLDS:
        rustle(track, f.start, f.end - f.start, 0.026, rng, 21)
        rustle(track, f.end - 0.08, 0.18, 0.045, rng, 4)
    for a, b in [
        (6.4, 7.8),
        (15.18, 16.98),
        (23.3, 24.05),
        (30.3, 31.05),
        (38.3, 38.91),
    ]:
        rustle(track, a, b - a, 0.034, rng, 13)
    for stroke in STROKES:
        rustle(track, stroke.start, stroke.end - stroke.start, 0.011, rng)
    track *= 1.20
    bed = score(lesson["duration"], SR) * duck(recordings, len(track), SR)
    track += speech + bed
    # Round off the very short peaks before the final true-peak check.
    track = 0.35 * np.tanh(track / 0.35)
    wav = out / "mix.wav"
    with wave.open(str(wav), "wb") as w:
        w.setparams((1, 2, SR, 0, "NONE", "NONE"))
        w.writeframes(
            (track * 30000 / max(1, np.max(np.abs(track)))).astype("<i2").tobytes()
        )
    # Two-pass EBU R128 normalization.
    base = ["ffmpeg", "-y", "-hide_banner", "-i", str(wav)]
    filt = "loudnorm=I=-14:TP=-2.0:LRA=9"
    log = subprocess.run(
        base + ["-af", filt + ":print_format=json", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=True,
    ).stderr
    data = json.loads(log[log.rindex("{") : log.rindex("}") + 1])
    # Constant gain preserves the sidechain envelope. Limit only the
    # short speech transients, leaving margin for AAC reconstruction.
    gain = -13.30 - float(data["input_i"])
    filt = f"aresample=48000,volume={gain:.2f}dB,alimiter=limit=0.70:level=false:latency=true:attack=5:release=35"
    subprocess.run(
        base
        + ["-loglevel", "error", "-af", filt, "-ar", "48000", str(out / "english.wav")],
        check=True,
    )
    return cues
