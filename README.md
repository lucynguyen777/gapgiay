# Gấp giấy tiếng Anh · Paper puppy

Fold one square into a floppy-eared puppy in four moves. Follow the dashed lines, watch the hands, then draw a face. No cuts or glue.

![Four frames from the English paper puppy lesson](docs/preview.jpg)

V5 runs for 52 seconds. A second overhead camera renders the whole lesson in portrait. A felt tip follows the right hand as it draws each feature, then the puppy blinks and wiggles its folded ears. The English recording uses the same fourteen af_heart takes. The final question starts at 48.35 s.

![The portrait camera at the first fold, left ear, chin and smile](docs/portrait.jpg)

The [arm rig](docs/MOTION.md) blends a neutral capture with a reach calculated for each fold. The pink manicure, white floral details and left solitaire are carried over from [V4](https://github.com/lucynguyen777/gapgiay/tree/motion/hand-v4). The wide camera places a diagram next to the first fold to keep the elbow out of view. The renderer uses a Linux CPU. It needs no API key.

## Get the video on GitHub

1. Open [Actions → Paper puppy](https://github.com/lucynguyen777/gapgiay/actions/workflows/studio.yml).
2. Choose **Run workflow** and select `feature/v5` for this version. Keep 1920 for full HD or choose 960 for a preview.
3. Open the completed run and download **paper-puppy-en-1920** (or the chosen width) from Artifacts. The archive includes two MP4s, one shared English SRT, description.txt with attribution, 30 review frames per camera and technical checks. Artifacts expire after 14 days.

Changes to the source, tests, lessons or build files on `main` or `feature/v5` also trigger a render. The workflow has read-only repository access.

## Run locally

Use Linux, Python 3.12, g++, FFmpeg with libx264, curl and make. From the repository root, run

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
make all WORKERS=2
```

The initial run downloads about 122 MB of models and fonts and verifies each SHA-256 digest. Later runs can work offline with the same cache. The default outputs are `out/puppy.mp4` (1920 × 1080), `out/portrait/puppy.mp4` (1080 × 1920), `out/puppy.srt` and `out/description.txt`. WIDTH is the long edge in either orientation. Use `python src/render.py --layout portrait` or `--layout wide` to rebuild one camera. Run verification on a complete pair and its matching projection files. Use `make test` for geometry and rig tests, `make all WIDTH=960` for a lightweight preview, or `make verify` to check an existing export. Run the make targets serially. The renderer splits the film among CPU workers.

## Render a close-up for a phone

Run `make closeup` with the same environment as the full lesson. The [second camera](src/closeup.py) follows the left hand from the first crease through the left ear. It renders the scene again at 1080 × 1350 for 10.8 seconds. The clip and its three English cues are in `out/closeup/left-hand.mp4` and `out/closeup/left-hand.srt`. The standard GitHub workflow exports both full-length views. This optional close-up has its own 4:5 framing.

## Next lessons

[Download the Excel production tracker](docs/matrix/GapGiay-Matrix-100-TaiSan.xlsx?raw=true) to review all 100 topics, track assets for each lesson and see which resources can be reused.

Browse the [20 timed English scripts](docs/scripts/README.md) with Vietnamese staging notes, JSON and SRT files. These are production plans for the first two batches in the [topic matrix](docs/matrix/GapGiay-vidIQ-100-50.csv).

## English narration

**Heart** (`af_heart`) is the primary narrator for English folding lessons. New scripts can omit `voice` and `speed` to use this American female voice at 0.97×. Paper puppy pins the same settings explicitly so its timing stays reproducible. All cameras use the same takes. Follow the [narration guidelines](AGENTS.md) when writing or retiming a lesson.

## Change the lesson

- [puppy.json](lessons/puppy.json) controls the English script, voice, rate and cue times. Audio is cached by text and voice settings. Overlapping takes stop the build.
- [paper.py](src/paper.py) defines the crease axes, tips, order and timing in millimetres. A corner rotates in 3D around the fold line. Two-layer packets travel together. Run `python src/paper.py > lessons/puppy.fold` after editing the pattern.
- [motion.py](src/motion.py) samples the actor track and solves the shoulder, elbow and wrist chain. The conversion steps are in the [motion notes](docs/MOTION.md).
- [hands.py](src/hands.py) skins a jointed hand mesh and mirrors it. The moving index pad follows the corner. At the top of the lift, the thumb and index pads face each other across the paper. The other hand holds the fixed panel. Edit the contact paths here when changing a fold.
- [manicure.hpp](src/manicure.hpp) paints five designs in nail coordinates. Edit the polish colour, petal strokes, tips and highlights here.
- [scene.py](src/scene.py) and [raster.cpp](src/raster.cpp) handle the camera, lighting, depth test, materials and shadows. [graphics.py](src/graphics.py) adds fold direction, alignment marks, titles and face strokes.
- [score.py](src/score.py) synthesizes the plucks, bass and marimba in NumPy. [voice.py](src/voice.py) mixes speech and paper sounds, then lowers the music under each recording. [drawing.py](src/drawing.py) owns the pen paths and the ending. [render.py](src/render.py) assembles the film. [verify.py](src/verify.py) checks the finished media.

This pilot has one authored model. A new object needs its own geometry, hand poses, timing and illustration. The .fold file exports the unfolded pattern for inspection. The studio does not infer a lesson from an arbitrary pattern or video.

## Review and sources

See the [pilot review](docs/QA.md) and [technical results](docs/puppy-checks.json). The grip is animated with joint rotations and surface contact targets. There is no force solver or general collision detection. The darker ear tint and lighter chin distinguish overlapping paper layers. The felt tip and the projected ink share one path. The ink, like the guide marks, is occluded by the visible hand and pen.

- [Origami Simulator](https://github.com/amandaghassaei/OrigamiSimulator) informed crease modelling. This project uses its own sequential rigid rotations.
- [FOLD 1.2](https://github.com/edemaine/fold/blob/master/doc/spec.md) defines the exported vertices, faces and edge assignments. [MediaPipe](https://github.com/google-ai-edge/mediapipe/blob/master/mediapipe/tasks/python/vision/hand_landmarker.py) supplies the 21-landmark naming convention for pose checks. Neither framework runs during rendering.
- Arm motion adapted from [The 100STYLE Dataset by Ian Mason](https://www.ianxmason.com/100style/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The studio excerpt was retargeted, filtered and looped for this lesson.
- [WebXR generic hand](https://github.com/immersive-web/webxr-input-profiles/tree/f4992299601614adbfefd398dc8e281556bb7444/packages/assets/profiles/generic-hand) supplies the mesh, joints and weights under the [MIT notice](WEBXR-LICENSE.md). The studio adds forearms, fingernails, jewellery, subdivision and animation.
- [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) via [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0) provides the local English voice. [Nunito](https://github.com/google/fonts/tree/main/ofl/nunito) and [Fraunces](https://github.com/google/fonts/tree/main/ofl/fraunces) provide the typefaces. The binary dependencies remain outside Git.

No footage, narration or music from the reference video is included.
