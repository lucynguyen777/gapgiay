"""Original two-beat dance for plucked strings, wooden bars and bass.

All sounds are finite sums of damped oscillators. One 4/4 measure lasts
two seconds at 120 BPM. The last two seconds belong to the cadence.
"""

import numpy as np

# Bass and four string pitches, re-entrant tuning. MIDI numbers name pitches only.
CHORDS = {
    "F": (41, 69, 60, 65, 69),
    "C": (48, 67, 60, 64, 67),
    "Dm": (50, 69, 62, 65, 69),
    "Bb": (46, 70, 62, 65, 70),
    "Gm": (43, 67, 62, 65, 70),
    "C7": (48, 67, 60, 64, 70),
    "Am": (45, 69, 60, 64, 69),
    "F6": (41, 67, 62, 65, 69),
}
BARS = [
    "F",
    "C",
    "Dm",
    "Bb",
    "Gm",
    "C7",
    "F",
    "F6",
    "Bb",
    "Am",
    "Gm",
    "C",
    "Dm",
    "Am",
    "Bb",
    "C7",
    "F",
    "Dm",
    "Gm",
    "C",
    "Bb",
    "F",
    "Gm",
    "C7",
    "C7",
]
# Replies move from the offbeat to the downbeat on alternate phrases.
ANSWERS = (
    ((0.52, 2), (1.34, 3), (1.62, 1)),
    ((0.28, 3), (0.78, 1), (1.52, 2)),
    ((0.03, 2), (0.83, 1), (1.30, 3), (1.56, 2)),
    ((0.30, 3), (1.04, 2)),
)


def score(seconds, rate):
    track = np.zeros(round(seconds * rate))

    def strike(t, note, gain, kind, sustain=1):
        start = round(t * rate)
        n = min(len(track) - start, round(1.9 * sustain * rate))
        if n <= 0:
            return
        time = np.arange(n) / rate
        phase = 2 * np.pi * 440 * 2 ** ((note - 69) / 12) * time
        # A struck bar's upper modes decay much faster than its fundamental.
        modes = {
            "wood": [(1, 1, 0.31), (4.01, 0.26, 0.052), (9.28, 0.08, 0.022)],
            "string": [
                (1, 1, 0.28),
                (2.003, 0.45, 0.14),
                (3.01, 0.25, 0.08),
                (4.02, 0.12, 0.047),
            ],
            "bass": [(1, 1, 0.39), (2, 0.26, 0.17), (3, 0.10, 0.09)],
        }[kind]
        tone = sum(
            vol * np.sin(ratio * phase) * np.exp(-time / (decay * sustain))
            for ratio, vol, decay in modes
        )
        track[start : start + n] += gain * tone * (-np.expm1(-time / 0.0035))

    for bar in range(int((seconds - 2) / 2)):
        bass, *strings = CHORDS[BARS[bar % len(BARS)]]
        start = 2 * bar
        strike(start, bass, 0.75, "bass")
        strike(start + 1, bass + 7, 0.50, "bass")
        for beat, level in [(0, 0.38), (0.79, 0.23), (1.27, 0.28), (1.75, 0.15)]:
            for i, note in enumerate(strings if beat in (0, 1.27) else strings[::-1]):
                strike(
                    start + beat + 0.012 * i,
                    note,
                    level,
                    "string",
                    1 if beat == 0 else 0.62,
                )
        if bar % 4 != 2 or bar > 21:
            for beat, degree in ANSWERS[bar % 4]:
                strike(start + beat, strings[degree] + 12, 0.42, "wood")
    coda = seconds - 2
    strike(coda, 41, 0.81, "bass", 1.6)
    for i, note in enumerate((60, 65, 69, 72)):
        strike(coda + i * 0.041, note, 0.38, "string", 1.6)
    for i, note in enumerate((69, 72, 77)):
        strike(coda + 0.23 * i, note, 0.54, "wood", 1.8)
    n = round(0.18 * rate)
    track[-n:] *= np.cos(np.linspace(0, np.pi / 2, n)) ** 2
    return track * (0.023 / np.std(track))


def duck(recordings, samples, rate):
    """Use actual takes, with 160 ms lookahead and a 310 ms release."""
    envelope = np.ones(samples)
    for start, end, *_ in recordings:
        a, b = round(rate * start), round(rate * end)
        lo, hi = max(0, a - round(0.16 * rate)), min(samples, b + round(0.31 * rate))
        u = np.clip(
            np.maximum(
                (a - np.arange(lo, hi)) / (a - lo or 1),
                (np.arange(lo, hi) - b) / (hi - b or 1),
            ),
            0,
            1,
        )
        envelope[lo:hi] = np.minimum(envelope[lo:hi], 0.35 + 0.65 * u * u * (3 - 2 * u))
    return envelope
