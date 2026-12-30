# Gấp giấy tiếng Anh · Paper puppy

[Five-second left-ear comparison](experiment/README.md) · V4 and Three.js, frame timings and CPU reproduction steps.

Fold one square into a floppy-eared puppy in four moves. Follow the dashed lines, watch the hands, then draw a face. No cuts or glue.

![Four frames from the English paper puppy lesson](docs/preview.jpg)

The fingers in V4 gather one by one, lift the paper, then open at slightly different times. The phone camera opens on a pale pink manicure with white petals, leaves, French tips and small gold accents. A single diamond sits on the left ring finger.

![The left hand folds one ear, with the crease and direction marked](docs/pinch.webp)

The [arm rig](docs/MOTION.md) blends a neutral motion capture from the film studio with a reach calculated for each fold. The finger joints follow the paper. The embedded preview is silent. The [previous design](https://github.com/lucynguyen777/gapgiay/tree/motion/hand-v3) keeps the red manicure.

The first lesson runs for 48 seconds. It includes two articulated hands, an overhead view, English narration, open captions, a separate [SRT file](lessons/puppy.en.srt) and paper sounds. The renderer works on a Linux CPU without an API key or a GPU.

## Get the video on GitHub

1. Open [Actions → Paper puppy](https://github.com/lucynguyen777/gapgiay/actions/workflows/studio.yml).
2. Choose **Run workflow** and select `motion/hand-v4` for this version. Keep 1920 for full HD or choose 960 for a preview.
3. Open the completed run and download **paper-puppy-en-1920** (or the chosen width) from Artifacts. The archive includes MP4, SRT, eleven review frames and technical checks. Artifacts expire after 14 days.

Changes to the source, tests, lessons or build files on `main` also trigger a render. The workflow has read-only repository access.

## Run locally

Use Linux, Python 3.12, g++, FFmpeg with libx264, curl and make. From the repository root, run

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
make all WORKERS=2
```

The initial run downloads about 122 MB of models and fonts and verifies each SHA-256 digest. Later runs can work offline with the same cache. The default outputs are `out/puppy.mp4` and `out/puppy.srt`. Use `make test` for geometry and rig tests, `make all WIDTH=960` for a lightweight preview, or `make verify` to check an existing export. Run the make targets serially. The renderer splits the film among CPU workers.

## Render a close-up for a phone

Run `make closeup` with the same environment as the full lesson. The [second camera](src/closeup.py) follows the left hand from the first crease through the left ear. It renders the scene again at 1080 × 1350 for 10.8 seconds. The clip and its three English cues are in `out/closeup/left-hand.mp4` and `out/closeup/left-hand.srt`. The standard GitHub workflow exports the full lesson only.

## Change the lesson

- [puppy.json](lessons/puppy.json) controls the English script, voice, rate and cue times. Audio is cached by text and voice settings. Overlapping takes stop the build.
- [paper.py](src/paper.py) defines the crease axes, tips, order and timing in millimetres. A corner rotates in 3D around the fold line. Two-layer packets travel together. Run `python src/paper.py > lessons/puppy.fold` after editing the pattern.
- [motion.py](src/motion.py) samples the actor track and solves the shoulder, elbow and wrist chain. The conversion steps are in the [motion notes](docs/MOTION.md).
- [hands.py](src/hands.py) skins a jointed hand mesh and mirrors it. The moving index pad follows the corner. At the top of the lift, the thumb and index pads face each other across the paper. The other hand holds the fixed panel. Edit the contact paths here when changing a fold.
- [manicure.hpp](src/manicure.hpp) paints five designs in nail coordinates. Edit the polish colour, petal strokes, tips and highlights here.
- [scene.py](src/scene.py) and [raster.cpp](src/raster.cpp) handle the camera, lighting, depth test, materials and shadows. [graphics.py](src/graphics.py) adds fold direction, alignment marks, titles and face strokes.
- [voice.py](src/voice.py) generates speech and paper sounds. [render.py](src/render.py) assembles the film. [verify.py](src/verify.py) checks the finished media.

This pilot has one authored model. A new object needs its own geometry, hand poses, timing and illustration. The .fold file exports the unfolded pattern for inspection. The studio does not infer a lesson from an arbitrary pattern or video.

## Review and sources

See the [pilot review](docs/QA.md) and [technical results](docs/puppy-checks.json). The grip is animated with joint rotations and surface contact targets. There is no force solver or general collision detection. The darker ear tint and lighter chin distinguish overlapping paper layers. The eyes and smile are drawn as animated graphics.

- [Origami Simulator](https://github.com/amandaghassaei/OrigamiSimulator) informed crease modelling. This project uses its own sequential rigid rotations.
- [FOLD 1.2](https://github.com/edemaine/fold/blob/master/doc/spec.md) defines the exported vertices, faces and edge assignments. [MediaPipe](https://github.com/google-ai-edge/mediapipe/blob/master/mediapipe/tasks/python/vision/hand_landmarker.py) supplies the 21-landmark naming convention for pose checks. Neither framework runs during rendering.
- Arm motion adapted from [The 100STYLE Dataset by Ian Mason](https://www.ianxmason.com/100style/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The studio excerpt was retargeted, filtered and looped for this lesson.
- [WebXR generic hand](https://github.com/immersive-web/webxr-input-profiles/tree/f4992299601614adbfefd398dc8e281556bb7444/packages/assets/profiles/generic-hand) supplies the mesh, joints and weights under the [MIT notice](WEBXR-LICENSE.md). The studio adds forearms, fingernails, jewellery, subdivision and animation.
- [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) via [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0) provides the local English voice. [Nunito](https://github.com/google/fonts/tree/main/ofl/nunito) and [Fraunces](https://github.com/google/fonts/tree/main/ofl/fraunces) provide the typefaces. The binary dependencies remain outside Git.

No footage, narration or music from the reference video is included.
