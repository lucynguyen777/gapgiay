# Paper puppy · V2 review

**Editorial score 8/10** against the 7/10 project target. The score reflects a visual review of the lesson and hand poses. Automated checks are reported separately.

| Area | Score | Observation |
| --- | ---: | --- |
| Paper geometry | 9/10 | Rigid faces preserve their dimensions through four rotations. The folded ears end at matching heights. |
| Hand motion | 8/10 | The moving thumb and index finger meet on opposite sides of each lifted corner. The other hand braces the sheet. The hand can briefly hide the small chin flap. |
| Clarity | 8/10 | Arrows, targets, captions and the two-handed press along the first crease show where to press. The optional close-up follows the left hand. |
| English audio and timing | 8/10 | The original 14 lines and narration mix match the reviewed V1 files. The English voice is synthetic. |
| Visual finish | 7/10 | The bare wrists join the hands continuously. Soft pink nails, warm fingertips and a small faceted stone follow the joints. The hands are stylized. |

## What was measured

Run `make test` for the 12 geometry, motion, camera, material and caption tests. Run `make all` to render and verify the complete movie. See the [encoded media checks](puppy-checks.json). The local 1920 × 1080 export has 1,440 frames, 14 audible cues, four folds and an integrated loudness of −14.07 LUFS. The audio mix and English SRT are byte-identical to V1.

The wrist test samples every video frame across each fold. The index pad stays within 4 mm of the animated contact target. The opposed pads are about 1.7 mm apart at full grip. The tests also check that both pads face opposite sides of the turning panel and that the band and stone appear only on the left hand.

An additional local sweep of both hand meshes at 30 fps from 4.7 to 40 seconds found a minimum height of 1 mm above the desk and a maximum index-to-target distance of 3.62 mm. The stone centre stays about 18.5 mm along the proximal bone of the left ring finger. These are geometric checks of a scripted pose. They do not guarantee that all parts of the hand clear every moving layer of paper.

## Review frames

Checked the encoded lesson at two-second intervals and inspected close-ups of the lift, grip, release and smoothing gestures. Run `make closeup` for the vertical framing of the left hand from 14.7 to 25.5 seconds. Caption times in this separate clip are relative to its first frame.

The local full-length MP4 has SHA-256 `acb95e2c178b7b9e8479f78c625e37e408ab79002a895184993a977ebe6b4425`. Encoder builds and speech synthesis can vary between hosts.
