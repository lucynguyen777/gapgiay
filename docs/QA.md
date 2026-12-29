# Paper puppy · pilot review

**Editorial score 7.8/10** against the 7/10 project target. This is a review of the first English lesson. The technical checks do not award the score.

| Area | Score | Observation |
| --- | ---: | --- |
| Paper geometry | 9/10 | Rigid faces keep their dimensions through the four rotations. The two ear tips end at equal height. |
| Hand motion | 7/10 | Two skinned hands rotate, hold and smooth the sheet. The moving fingertip follows each corner. Grasping is simplified, and fingers can briefly occlude a crease. |
| Clarity | 8/10 | Arrows show direction, dots show the target and a guide compares both ears. Beginners may want to pause after each move. |
| English audio and timing | 8/10 | All 14 spoken lines checked against the script with per-cue English speech recognition. The voice is synthetic. |
| Visual finish | 7/10 | Soft shadows, coloured paper and animated features make the result easy to recognise. The face appears stroke by stroke without a physical pen. |

## Reproducible checks

Run `make all` to test the mesh and motion, then decode the export and measure the audio. The [recorded results](puppy-checks.json) describe the reviewed 1920 × 1080 render. The build checks for 30 fps H.264/AAC, full duration, frame count, no black frames, no static hold of 2.5 seconds or longer, motion in each fold, caption order, audible cues and integrated loudness within 1 LU of −14 LUFS.

The eight tests cover the crease graph and area, rigid panels and shared edges, landing points, camera bounds, both hand meshes, motion continuity, caption width and rendered hand placement. The hand test measures the index target at 13 samples per fold. It cannot rule out every finger–paper intersection.

## Additional review on the local render

Reviewed a frame per second plus close-ups around each fold. Rechecked the first smoothing motion after lengthening its exit and removing a two-frame jump. Transcribed the 14 individual audio windows with Faster Whisper base.en on CPU. All matched after removing punctuation and normalizing case. This transcription is a separate review step outside CI.

- 0–8.75 s — Finished puppy, square sheet and orientation
- 8.75–18.4 s — Match corners and smooth out from the centre
- 18.4–25.65 s — Left ear
- 25.65–33.35 s — Right ear and alignment check
- 33.35–39.6 s — Chin
- 39.6–48 s — Eyes, nose, smile and final view

The MP4 reviewed locally has SHA-256 `ffab4d04acc378995eaa4ae78e083705f1735fd6a0427790d8a1511bfd0dc62e`. Encoder builds and speech synthesis can vary between hosts.
