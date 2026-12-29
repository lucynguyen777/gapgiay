# Paper puppy · V3 review

**Editorial score 8.5/10** against the 7/10 target. The hands read well during the press and lift. The close-up still looks like a 3D illustration. The right hand briefly covers the small chin flap, and a few reaches have a pronounced wrist bend.

## Encoded videos

| Check | Full lesson | Left-hand close-up |
| --- | --- | --- |
| Frame size | 1920 × 1080 | 1080 × 1350 |
| Duration at 30 fps | 48 s | 10.8 s |
| Decoded frames | 1,440 | 324 |
| English narration cues with audio | 14 | 3 |
| Video and sound | H.264 and AAC | H.264 and AAC |

The [full export](puppy-checks.json) measured −14.07 LUFS integrated and −1.65 dBTP. The longest near-static interval was 1.467 s. The WAV and SRT matched V2 byte for byte. The close-up covers 14.7–25.5 s of the lesson. Its decoded audio correlated at 0.9998 with that interval in the original mix at 16 kHz.

Reviewed the full video at two-second intervals, the first lift in 0.2-second steps and eight frames from the phone camera. The first crease now has arrows above both sets of polished nails. The arm enters from outside the picture. A plane-depth correction removes striped self-shadows as the first panel rises.

## Contact and motion

All 18 tests passed locally. Run `make test` to check the paper, hands, capture loop, arm lengths, wrist twist, nail attachment, captions and both cameras. Run `make all` for full media verification and `make closeup` for the second camera.

A separate sweep sampled both hands at every frame from 4.7 through 40 s inclusive. Across 1,060 times, the minimum vertex height above the desk was 1.00 mm. The largest distance from an index pad vertex nearest its animated target to that target was 2.515 mm. The two hands stayed at least 6.49 mm apart by sampled vertex distance. The maximum angle between forearm and hand axes was 39.51°. The shoulder-to-elbow and elbow-to-wrist spans stayed at 307 and 258 mm.

| Fold | Largest index pad error | Largest wrist travel per frame |
| --- | ---: | ---: |
| Triangle | 2.48 mm | 11.74 mm |
| Left ear | 2.51 mm | 9.57 mm |
| Right ear | 2.50 mm | 9.88 mm |
| Chin | 2.33 mm | 10.82 mm |

During the full grip the nearest thumb and index pad vertices are 1.665 mm apart, on opposite sides of the turning panel. The stone stays 18.49 mm along the left ring finger's proximal bone and 8.43 mm from its axis. These are measurements of a choreographed animation. Contact targets include an inset from the edge and a small height allowance. The renderer does not model friction or guarantee collision-free contact with every layer of paper.

## Local export identifiers

| File | SHA-256 |
| --- | --- |
| `puppy.mp4` | `bc92c8bb0c35bb466e123eeb3cf9e71e827f1b41dbefcf1cb87749fab37cfb61` |
| `left-hand.mp4` | `d0b23a7a7bf8b66a02002b08135e035026bb39feff375f95ddaf0c4719ea21d8` |

Encoder builds and speech synthesis can vary between hosts. The [motion notes](MOTION.md) identify the input files and attribution for these videos.
