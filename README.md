# Gấp giấy tiếng Anh · Paper puppy

Fold one square into a floppy-eared puppy in four moves. Follow the dashed lines, watch the hands, then draw a face. No cuts or glue.

![Four frames from the English paper puppy lesson](docs/preview.jpg)

The first lesson runs for 48 seconds. It includes two articulated hands, an overhead view, English narration, open captions, a separate [SRT file](lessons/puppy.en.srt) and paper sounds. The renderer works on a Linux CPU without an API key or a GPU.

## Get the video on GitHub

1. Open [Actions → Paper puppy](https://github.com/lucynguyen777/gapgiay/actions/workflows/studio.yml).
2. Choose **Run workflow** on `main`. Keep 1920 for full HD or choose 960 for a preview.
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

## Change the lesson

- [puppy.json](lessons/puppy.json) controls the English script, voice, rate and cue times. Audio is cached by text and voice settings. Overlapping takes stop the build.
- [paper.py](src/paper.py) defines the crease axes, tips, order and timing in millimetres. A corner rotates in 3D around the fold line. Two-layer packets travel together. Run `python src/paper.py > lessons/puppy.fold` after editing the pattern.
- [hands.py](src/hands.py) skins a jointed hand mesh and mirrors it. The moving index pad tracks the exposed corner, while the second hand stays near a fixed panel. Edit the contact paths here when changing a fold.
- [scene.py](src/scene.py) and [raster.cpp](src/raster.cpp) handle the camera, lighting, depth test, materials and shadows. [graphics.py](src/graphics.py) adds fold direction, alignment marks, titles and face strokes.
- [voice.py](src/voice.py) generates speech and paper sounds. [render.py](src/render.py) assembles the film. [verify.py](src/verify.py) checks the finished media.

This pilot has one authored model. A new object needs its own geometry, hand poses, timing and illustration. The .fold file exports the unfolded pattern for inspection. The studio does not infer a lesson from an arbitrary pattern or video.

## Review and sources

See the [pilot review](docs/QA.md) and [technical results](docs/puppy-checks.json). The animation uses a scripted touch gesture. There is no force solver or thumb-and-index pinch simulation. The darker ear tint and lighter chin distinguish overlapping paper layers. The eyes and smile are drawn as animated graphics.

- [Origami Simulator](https://github.com/amandaghassaei/OrigamiSimulator) informed crease modelling. This project uses its own sequential rigid rotations.
- [FOLD 1.2](https://github.com/edemaine/fold/blob/master/doc/spec.md) defines the exported vertices, faces and edge assignments. [MediaPipe](https://github.com/google-ai-edge/mediapipe/blob/master/mediapipe/tasks/python/vision/hand_landmarker.py) supplies the 21-landmark naming convention for pose checks. Neither framework runs during rendering.
- [WebXR generic hand](https://github.com/immersive-web/webxr-input-profiles/tree/f4992299601614adbfefd398dc8e281556bb7444/packages/assets/profiles/generic-hand) supplies the mesh, joints and weights under the [MIT notice](WEBXR-LICENSE.md). The studio adds fingernails, sleeves, subdivision and animation.
- [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) via [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0) provides the local English voice. [Nunito](https://github.com/google/fonts/tree/main/ofl/nunito) and [Fraunces](https://github.com/google/fonts/tree/main/ofl/fraunces) provide the typefaces. The binary dependencies remain outside Git.

No footage, narration or music from the reference video is included.
