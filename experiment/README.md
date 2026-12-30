# Paper puppy · left ear · 5 s

This is a separate CPU benchmark based on [V4](https://github.com/lucynguyen777/gapgiay/commit/aeeb808f1893f6622c481596873d30c218771ee7). The production renderer, lessons and workflow are unchanged. The test uses frames 606–755 at 30 fps, starting at 20.2 s and ending just before 25.2 s. Both full frames are shown at 960 × 540. The lower row enlarges the same 384 × 144 area by 2.5× around the moving contact point.

![Left ear at 21 seconds. V4 on the left and Three.js on the right.](../docs/comparison.jpg)

## Results

| Seconds per frame, 150 frames | Mean | Median | 95th percentile |
| --- | ---: | ---: | ---: |
| Native CPU rasterizer | 0.04128 | 0.04110 | 0.04770 |
| Three.js WebGPU on SwiftShader | 0.21240 | 0.20770 | 0.25116 |

The rendering stage took 5.15 times as long with Three.js. Including the shared Python pose and packing time (24.53 ms) and JavaScript unpacking (1.41 ms), the ratio was 3.62. See [raw observations](timings.csv) and the [summary](results.json). These are single-stream timings on an Intel Xeon Platinum 8573C host, with one warm-up frame per renderer. The browser can use multiple CPU threads. Native measures the C++ raster call through the return of the RGB buffer. Three measures buffer updates, shading, shadows, multisample resolve and awaited RGBA readback. Timing excludes file and browser transfers, shader startup, the inset layout and video encoding. Do not extrapolate the ratios directly to full HD or a GPU.

Three preserves the round fingertip silhouette and gives the clear coat a moving strip of light. Around 21.0 s, the pink-to-shadow transition on the pinching hand looks softer. At 21.4–22.1 s, its cast shadow has a conspicuous edge and the facets of the small ring are less distinct. Keep the CPU renderer for full lessons. Test the analytic nail reflection in the native shader before considering a renderer change.

## Reproduce on Linux

Use the Python environment from the [project guide](../README.md), g++, FFmpeg, Node 24 and Chromium with the SwiftShader software adapter. Start from the repository root. No input photos or external textures are needed.

```sh
. .venv/bin/activate
export PYTHONPATH=src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
make prepare
npm ci --prefix experiment --ignore-scripts
experiment/node_modules/.bin/playwright install chromium --only-shell
python experiment/export.py
node experiment/render.cjs
python experiment/compare.py
```

For a preinstalled headless shell, skip the browser download and set CHROMIUM to its executable path. Set VK_ICD_FILENAMES to the bundled vk_swiftshader_icd.json if the Vulkan loader needs it. The measured host used Chromium 138.0.7204.0 from @sparticuz/chromium 138.0.2, Playwright 1.62.1 and Three.js r180. The runner requests a fallback adapter, checks for SwiftShader and rejects a silent backend switch. WebGPU worked in this run. The browser route serves only the local modules and buffers.

The [exporter](export.py) captures the exact per-frame float32 positions and normals received by the V4 native function. Each frame contains 17,111 vertices and 33,871 triangles, grouped by material. Winding is corrected for reflected triangles. The [WebGPU scene](scene.js) reproduces the camera shear, applies MeshSSSNodeMaterial for approximate subsurface scattering and uses MeshPhysicalNodeMaterial with clear coat on enamel. The V4 manicure shader supplies the five nail patterns. There is one directional shadow map (1,024²) and four samples per pixel on the Three.js target. The top row omits instructional graphics from both views. The comparison uses the original V4 audio interval and shared English captions, so it starts midway through the left-ear instruction.

The final clip is out/bench/comparison.mp4 at 1920 × 1080, 150 frames. The working folder also contains frame buffers, positions, timings and results. Allow about 1 GB for this disposable output. The recorded MP4 SHA-256 is `250005082fcdefd5a02c64512480a37baeeed984f6f31f5fa50e9c2be939bd6d`. The time labels vary on each run.

## Attribution

Arm motion adapted from [The 100STYLE Dataset by Ian Mason](https://www.ianxmason.com/100style/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), retargeted, filtered and looped via youtube-phimtruong. The WebXR generic hand is used under the [MIT notice](../WEBXR-LICENSE.md). Three.js is [MIT licensed](https://github.com/mrdoob/three.js/blob/r180/LICENSE). The experiment adds no third-party artwork, recorded music or speech models. The [motion notes](../docs/MOTION.md) describe the original pose transfer.
