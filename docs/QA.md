# Paper puppy V5 · CPU export review

Rebuilt [V4](https://github.com/lucynguyen777/gapgiay/commit/aeeb808f1893f6622c481596873d30c218771ee7) before editing. All 22 baseline tests passed. Its 48 s export matched the previous SHA-256 (`60ee6c183f37f00332d2476ba47c466d7c3d8cc4e2c4d288edc0227f731df889`). V5 passes those same tests and twelve added tests, including two for narrator defaults. Use `make test`, `make render` and `make verify` in that order with the activated environment.

| Decoded or projected measurement | [Wide](puppy-checks.json) | [Portrait](portrait-checks.json) |
| --- | ---: | ---: |
| H.264 / AAC, 30 fps | 1920 × 1080 | 1080 × 1920 |
| Frames in 52 s | 1,560 | 1,560 |
| English speech cues | 14 | 14 |
| Integrated loudness, LUFS | −14.45 | −14.45 |
| True peak, dBTP | −2.01 | −2.01 |
| Longest quiet interval, seconds | 0.07 | 0.07 |
| Minimum voice correlation | 0.9606 | 0.9606 |
| Contact frames | 148 | 148 |
| Maximum projected nib error, mm | 0.2681 | 0.3753 |
| Caption box over foreground, pixels | 0 | 0 |
| Longest near-static shot in last 3 s | 0.033 s | 0.033 s |
| Longest hold including instructions | 2.0 s | 2.1 s |

The [portrait view](portrait.jpg) uses at most 85.05% of the width and 78.07% of the height for titles, captions, the projected paper and active ink. The limits are 88% and 80%. Decorative boundaries and the progress line are outside this measurement. The early camera cut keeps most of the sleeves out of frame.

## Primary voice

We compared all eleven US female Kokoro voices at 0.97× on the opening, left-ear instruction and final question. At 18.70 s, Heart keeps the direction and destination distinct with a short pause after “down”.

The [narration guidelines](../AGENTS.md) use the same Heart settings as Paper puppy. Removing both `voice` and `speed` from a copy of the lesson produced a byte-identical WAV and SRT. The 14 original takes total 25.728 s, with at least 0.733 s between takes.

## What the checks measure

- [verify.py](../src/verify.py) decodes every frame, measures loudness on the encoded AAC, checks quiet periods below −50 dBFS in 10 ms RMS windows, and correlates each decoded cue against its cached voice take. The music drops by 9.12 dB for speech. Paper sounds have 1.2 times their prior amplitude before master processing.
- For the last 90 frames the hold detector examines the central puppy area, excluding captions. An adjacent change of more than four grayscale levels in the 160 × 90 or 90 × 160 proxy breaks a hold. The limit is 15 frames.
- Each projection row records the distance from the projected nib mesh to the integer raster endpoint in mm, foreground pixels inside the caption box, then the rightmost and lowest content fractions. Pen-up rows have a null distance. This measures registration in the rendered view, not pressure or physical paper deformation.
- Inspected decoded frames from both cameras every two seconds and the problem shots around 9, 11.35, 18.7, 21, 28, 32.77, 34 and 35 s. The first V5 pass caught five overlapping caption frames at 32.63–32.77 s. Reframed that cue and re-rendered. Depth masking protects the hand from arrows and ink. The shadow filter smooths the penumbra and stops across surface discontinuities.

![Decoded V4 and V5 crops at 21 and 28 seconds](v5-review.jpg)

The [writing sequence](preview.jpg) contacts the paper from 40.70 to 46.86 s. Check the eye at 41.30, the nose at 44.50, the mouth at 45.80 and the withdrawal at 47.38 s. The first blink is at 48.62 s. The last two land at 50.82 and 51.16 s. See the [motion notes](MOTION.md) for the animation method and source attribution.

## Local video SHA-256

| Camera | Digest |
| --- | --- |
| Wide | `9439704662006af0cebd2608b70c259ccb358d3be306e85ecf080da00d8771b2` |
| Portrait | `4994d43e6ff7b236db0561a74fca16ec0e6ea0abbe07e64c09d268a76c23d304` |

Encoder and synthesis builds can change export bytes across machines. The [previous motion measurements](https://github.com/lucynguyen777/gapgiay/blob/motion/hand-v4/docs/QA.md) remain available on the V4 branch.
