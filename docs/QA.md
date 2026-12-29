# Paper puppy · V4 review

**Editorial score 9/10** against the 7/10 target. The thumb and index lift the corner while the other fingers gather at different times. The white flower and leaf designs are easiest to see in the opening of the close-up. In the wide shot they read as fine white accents. The hands remain stylized and the right hand briefly covers part of the small chin flap.

## Encoded videos

| Check | Full lesson | Left-hand close-up |
| --- | --- | --- |
| Frame size | 1920 × 1080 | 1080 × 1350 |
| Duration at 30 fps | 48 s | 10.8 s |
| Decoded frames | 1,440 | 324 |
| English narration cues with audio | 14 | 3 |
| Video and sound | H.264 and AAC | H.264 and AAC |

The [full export](puppy-checks.json) measured −14.07 LUFS integrated and −1.65 dBTP. The longest near-static interval was 1.467 s. The WAV and SRT matched V2 byte for byte. The close-up covers 14.7–25.5 s of the lesson. Its decoded audio correlated at 0.9998 with that interval in the original mix at 16 kHz.

Reviewed the full video at two-second intervals, the first lift in 0.2-second steps and ten frames from the phone camera. The camera pulls back during the first lift and follows the hand down after the ear fold. Checked the projected positions of the left nails in all 324 phone frames. The lowest projected point stayed above the caption panel by 28 pixels or more.

## Motion and contact

All 22 tests passed locally. Run `make test` for geometry, skinning, capture, camera, enamel and caption checks. Run `make all` for the lesson and `make closeup` for the portrait camera.

| Metric | V3 | V4 |
| --- | ---: | ---: |
| Largest index pad error | 2.515 mm | 1.494 mm |
| Maximum angle between forearm and hand | 39.51° | 36.59° |
| RMS third difference of fingertip positions | 1.041 mm/frame³ | 0.194 mm/frame³ |
| Peak third difference of fingertip positions | 5.972 mm/frame³ | 0.685 mm/frame³ |

The first two measurements cover both hands at 1,060 times from 4.7 through 40 s inclusive at 30 fps. The closest mesh vertex to the desk was 1.00 mm above it. The minimum sampled distance between vertices on opposite hands was 6.70 mm. The shoulder-to-elbow and elbow-to-wrist spans stayed at 307 and 258 mm.

For the last two rows, the [lift and release test](../tests/test_motion.py) samples the five fingertip landmarks of the active hand, including four frames either side of each fold. Compare the 3D positions at the same 30 fps against [V3](https://github.com/lucynguyen777/gapgiay/commit/5fc3bb832e8867e865ef0bf84a9d25afb3fc3580). The metric uses the Euclidean length of the third finite difference of consecutive landmark positions. Pooling 1,560 values across all four folds gives an 81% decrease in root mean square jerk. This measures abrupt changes of acceleration in the model. It is separate from the editorial score.

| Fold | Largest index pad error | Largest wrist travel per frame |
| --- | ---: | ---: |
| Triangle | 1.41 mm | 10.40 mm |
| Left ear | 1.49 mm | 8.96 mm |
| Right ear | 1.46 mm | 9.21 mm |
| Chin | 1.20 mm | 9.14 mm |

At full grip the nearest thumb and index pad vertices are 1.665 mm apart, on opposite sides of the turning panel. The stone stays 18.49 mm along the left ring finger's proximal bone and 8.43 mm from its axis. Index errors measure the distance from the animated target to the nearest vertex of the index pad. The targets include an inset and a height allowance. The renderer does not model friction or guarantee collision-free contact with every layer of paper.

## Local export identifiers

| File | SHA-256 |
| --- | --- |
| `puppy.mp4` | `60ee6c183f37f00332d2476ba47c466d7c3d8cc4e2c4d288edc0227f731df889` |
| `left-hand.mp4` | `ea72592221e1da3a2cea9248bc69be9181364d53376022a47474fd413911224b` |

Encoder builds and speech synthesis can vary between hosts. See the [motion notes](MOTION.md) for the input files and attribution.
