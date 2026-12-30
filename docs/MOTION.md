# Arm and finger motion for the paper puppy

## Which movements came from the film studio?

A short neutral take supplies the small shoulder shifts and arm rotations that continue while the hands hold the paper. The original performer was standing still. The folds, reach, thumb opposition and finger movements were choreographed for this lesson.

The source is [Motion V4 in youtube-phimtruong](https://github.com/thuexemayhanoi/youtube-phimtruong/tree/4fec9ca02da50a4843bd02fdcc305422a4d0ff35/motion_v4). The converter reads the same parent chain as [clips.py](https://github.com/thuexemayhanoi/youtube-phimtruong/blob/4fec9ca02da50a4843bd02fdcc305422a4d0ff35/motion_v4/clips.py). The desktop solver adapts the two-link reach, forearm twist and phased finger motion to two independent hands. The studio actor, clothing and textures stay out of this project.

1. The [converter](../tools/import_motion.py) decodes the packed world-space quaternions and reconstructs the shoulder, elbow and wrist from their bind pivots. It subtracts the mean pose on each side. The four retained vectors are shoulder displacement and changes in the upper arm, forearm and palm vectors.
2. A low-pass filter, downsampling and a one-second crossfade turn the eight-second excerpt into 69 looping samples at 10 Hz. The [track](../lessons/arm-motion.json) stores left then right, with XYZ in hundredths of a millimetre. X is outward on each side, Y is forward and Z is up.
3. [Hand.pose](../src/hands.py) uses the capture to modulate the wrist orientation, fades that contribution out at full grip and anchors the pad to the paper. The thumb and index hold the moving corner between them. The remaining fingers keep moving with a small delay between joints.
4. [The arm solver](../src/motion.py) transforms the wrist into desk coordinates and places the elbow on the intersection of two spheres. The shoulder and the direction of the elbow bend respond to the capture. The skin blends through the wrist and elbow. Up to 80% of the roll follows the forearm, fading towards the elbow.
5. The nails and ring use rigid bone transforms. Skin creases and polish reflections use local surface coordinates. The tutorial renders at 30 fps using cubic interpolation between capture samples.

## How V4 closes the fingers

The thumb and index drive the corner. A quintic curve starts and ends with zero speed and acceleration. A separate timing offset on each joint advances the little finger and lets the middle finger open first. The middle, ring and little fingers also sample a small part of the earlier pose at 36, 82 and 129 milliseconds of delay. All poses depend on the lesson clock so parallel video chunks can start at any frame.

During a lift the contact point moves from the lowest point of the index pad to a vertex on that pad. The final offset centres the gap between the thumb and index pads over the paper. For small folds the wrist rolls less to keep the outer nails clear of the desk. Restoring part of the skin radius around flexed joints softens the outline of the knuckles.

The [manicure shader](../src/manicure.hpp) draws in the coordinates of each curved nail. The five designs share a pale rose gradient and white tip. The ring finger has two blossoms and the middle finger carries a white stem. Small gold centres and fine reflections turn with the finger. The close-up camera starts at 8.74 pixels per millimetre and pulls back to show the fold line and release.

## Rebuild the optional track

The committed track is enough for normal use. For a reproducible conversion, check out the film studio at `4fec9ca02da50a4843bd02fdcc305422a4d0ff35` in a sibling folder, then run these commands from the project root.

```sh
python tools/import_motion.py ../youtube-phimtruong/motion_v2/actor.npz \
  ../youtube-phimtruong/motion_v4/data/st-dung-nhin.npz --out /tmp/arm-motion.json
cmp lessons/arm-motion.json /tmp/arm-motion.json
```

The input files are pinned by SHA-256.

| File | SHA-256 |
| --- | --- |
| `actor.npz` | `1da8813ae81bd453f3eb84fc1e77b99c02bd98d57811fb8ac52de46c361323c4` |
| `st-dung-nhin.npz` | `a08c1f2c9bfb78d9a74a0e1289ef31cc588926927b785eb96ef0fcf4a738323c` |

## Attribution for exports

Arm motion adapted from [The 100STYLE Dataset by Ian Mason](https://www.ianxmason.com/100style/), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The `Neutral_ID` excerpt was trimmed and retargeted in the film studio. This project extracted, filtered, looped and blended its arm motion with an original folding sequence. The same credit is embedded in the MP4 comment. Include it in the video description when republishing, since platforms may remove metadata.

See the [film studio's source notes](https://github.com/thuexemayhanoi/youtube-phimtruong/blob/4fec9ca02da50a4843bd02fdcc305422a4d0ff35/motion_v4/SOURCES.md) and [MakeHuman CC0 bind pose](https://github.com/thuexemayhanoi/youtube-phimtruong/blob/4fec9ca02da50a4843bd02fdcc305422a4d0ff35/motion_v2/README.md). The visible hands are based on the [WebXR generic hand under MIT](../WEBXR-LICENSE.md). No CMU motion samples or user photographs are included.

## V5 camera, writing and release

The four hinges and all folding targets are unchanged. From 3.05 to 14.8 s the wide camera reserves a column for a hand-free view of the first crease. The right elbow stays outside the work area. The white sleeve follows the arm above its turned hem, so the tighter camera shows very little fabric. The tall camera reserves separate space for text and platform controls. Both views use the same depth-tested material mask for the crease marks, ink, nails and jewellery.

The writing grip uses a fixed thumb and index opposition around a 9.2 mm barrel. The wrist and curled fingers move with the barrel axis. The right hand enters at 39.95 s. Six paths describe two filled eyes, the nose, a connecting stroke and two smile arcs. Between strokes the tip rises in a shallow arc. The approach, return, marker mesh, sound effects and ink all sample the same absolute lesson time. After release at 47.98 s, the two folded ear panels rotate about their original axes with a phase offset. This final display motion leaves the exported crease pattern unchanged.
