import * as T from "three/webgpu";
import { float, vec3, normalView } from "three/tsl";
const width = 960,
  height = 540;
async function load(name) {
  return (await fetch("/" + name + ".bin")).arrayBuffer();
}
async function atlas(name, w, h) {
  const map = new T.DataTexture(
    new Uint8Array(await load(name)),
    w,
    h,
    T.RGBAFormat,
  );
  map.colorSpace = T.SRGBColorSpace;
  map.magFilter = map.minFilter = T.LinearFilter;
  map.needsUpdate = true;
  return map;
}
const linear = (x) =>
  x <= 0.04045 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4);
function unpack(bytes) {
  const [n, , ...counts] = new Uint32Array(bytes, 0, 7);
  const scale = new Float32Array(bytes, 4, 1)[0];
  const v = new Float32Array(bytes, 28, n * 13);
  const triangles = new Uint32Array(bytes, 28 + n * 52);
  if (counts.reduce((a, b) => a + 3 * b, 0) !== triangles.length)
    throw Error("invalid packet");
  const rgb = new Float32Array(n * 3),
    uv = new Float32Array(n * 2);
  for (let k = 0; k < n; ++k) {
    const j = 13 * k;
    const nail = v[j + 9] === 2;
    for (let c = 0; c < 3; ++c)
      rgb[k * 3 + c] = nail ? 1 : linear(v[j + 6 + c] / 255);
    if (nail) {
      uv[k * 2] = (v[j + 6] + 1) / 2;
      uv[k * 2 + 1] = (v[j + 10] + (v[j + 7] + 1) / 2) / 5;
    }
  }
  return { scale, v, triangles, counts, rgb, uv };
}

function meshFor(first, polish) {
  const geo = new T.BufferGeometry();
  const shared = new T.InterleavedBuffer(first.v, 13);
  geo.setAttribute("position", new T.InterleavedBufferAttribute(shared, 3, 0));
  geo.setAttribute("normal", new T.InterleavedBufferAttribute(shared, 3, 3));
  geo.setAttribute("color", new T.BufferAttribute(first.rgb, 3));
  geo.setAttribute("uv", new T.BufferAttribute(first.uv, 2));
  geo.setIndex(new T.BufferAttribute(first.triangles, 1));
  let offset = 0;
  first.counts.forEach((n, i) => {
    geo.addGroup(offset, 3 * n, i);
    offset += 3 * n;
  });
  const skin = new T.MeshSSSNodeMaterial({
    vertexColors: true,
    roughness: 0.52,
    metalness: 0,
  });
  skin.thicknessColorNode = vec3(0.81, 0.235, 0.12);
  skin.thicknessDistortionNode = float(0.26);
  skin.thicknessPowerNode = float(3.4);
  skin.thicknessScaleNode = float(2.7);
  skin.thicknessAttenuationNode = float(0.078);
  const nail = new T.MeshPhysicalNodeMaterial({
    map: polish,
    roughness: 0.21,
    clearcoat: 1,
    clearcoatRoughness: 0.14,
  });
  // Analytic reflection of a slim rectangular softbox in the clear coat.
  const strip = normalView.x
    .add(0.28)
    .mul(13)
    .pow(2)
    .add(normalView.y.sub(0.2).mul(3).pow(2));
  nail.emissiveNode = vec3(0.48, 0.5, 0.56).mul(strip.negate().exp());
  const paper = new T.MeshStandardNodeMaterial({
    vertexColors: true,
    roughness: 0.96,
  });
  const gold = new T.MeshPhysicalNodeMaterial({
    vertexColors: true,
    metalness: 0.53,
    roughness: 0.23,
  });
  const gem = new T.MeshPhysicalNodeMaterial({
    vertexColors: true,
    clearcoat: 1,
    roughness: 0.13,
  });
  const mesh = new T.Mesh(geo, [paper, skin, nail, gold, gem]);
  mesh.frustumCulled = false;
  mesh.castShadow = mesh.receiveShadow = true;
  function update(next) {
    if (
      next.v.length !== shared.array.length ||
      next.counts.some((n, i) => n !== first.counts[i])
    )
      throw Error("topology changed");
    shared.array.set(next.v);
    shared.needsUpdate = true;
    geo.index.array.set(next.triangles);
    geo.index.needsUpdate = true;
    for (const [name, src] of [
      ["color", next.rgb],
      ["uv", next.uv],
    ]) {
      const a = geo.getAttribute(name);
      a.array.set(src);
      a.needsUpdate = true;
    }
  }
  return { mesh, update };
}

function lighting(scene) {
  scene.add(new T.HemisphereLight(0xf6ffff, 0xf1e9ff, 1.17));
  const key = new T.DirectionalLight(0xfffdf9, 1.85);
  key.position.set(-156, 216, 600);
  key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024);
  Object.assign(key.shadow.camera, {
    left: -300,
    right: 300,
    top: 240,
    bottom: -240,
    near: 40,
    far: 1060,
  });
  key.shadow.camera.updateProjectionMatrix();
  key.shadow.bias = -0.00061;
  key.shadow.normalBias = 0.77;
  key.shadow.radius = 3.4;
  scene.add(key);
  const fill = new T.DirectionalLight(0xe0f4ff, 0.62);
  fill.position.set(320, -230, 270);
  const back = new T.DirectionalLight(0xffdfc5, 0.38);
  back.position.set(48, 450, -310);
  scene.add(fill, back);
}

export async function run(indices) {
  const adapter = await navigator.gpu?.requestAdapter({
    forceFallbackAdapter: true,
  });
  const architecture = adapter?.info.architecture;
  if (architecture !== "swiftshader")
    throw Error("A verified software adapter is required");
  const device = await adapter.requestDevice();
  const errors = [];
  device.addEventListener("uncapturederror", (e) => {
    errors.push(e.error.message);
    console.error(e.error.message);
  });
  const renderer = new T.WebGPURenderer({ device, antialias: false });
  await renderer.init();
  if (!renderer.backend.isWebGPUBackend) throw Error("Unexpected backend");
  renderer.setSize(width, height);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFShadowMap;
  const target = new T.RenderTarget(width, height, {
    colorSpace: T.SRGBColorSpace,
    format: T.RGBAFormat,
    samples: 4,
  });
  renderer.setRenderTarget(target);
  const first = unpack(await load(indices[0]));
  const { mesh, update } = meshFor(first, await atlas("polish", 256, 2560));
  const scene = new T.Scene();
  scene.add(mesh);
  lighting(scene);
  const w = width / first.scale,
    h = height / first.scale;
  const camera = new T.OrthographicCamera(
    -w / 2,
    w / 2,
    h / 2,
    -h / 2,
    0.1,
    1800,
  );
  camera.position.z = 900;
  // Match the CPU projection y' = y + 0.19 z without deforming the mesh.
  camera.coordinateSystem = T.WebGPUCoordinateSystem;
  camera.updateProjectionMatrix();
  camera.projectionMatrix.elements[9] = (0.19 * 2) / h;
  camera.projectionMatrix.elements[13] = (900 * 0.19 * 2) / h;
  camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
  const desk = await atlas("desk", width, height);
  desk.flipY = true;
  const board = new T.PlaneGeometry(w, h);
  const mat = new T.Mesh(board, new T.MeshBasicNodeMaterial({ map: desk }));
  mat.position.z = -0.24;
  scene.add(mat);
  const shade = new T.Mesh(
    board,
    new T.ShadowNodeMaterial({
      color: 0x354653,
      opacity: 0.26,
      transparent: true,
    }),
  );
  shade.receiveShadow = true;
  scene.add(shade);
  async function draw() {
    renderer.render(scene, camera);
    const pixels = await renderer.readRenderTargetPixelsAsync(
      target,
      0,
      0,
      width,
      height,
    );
    if (errors.length) throw Error(errors[0]);
    return pixels;
  }
  await draw();
  const timings = [];
  for (const i of indices) {
    const bytes = await load(i);
    const a = performance.now(),
      pkt = unpack(bytes);
    const b = performance.now();
    update(pkt);
    const frame = await draw();
    const c = performance.now();
    timings.push([(b - a) / 1000, (c - b) / 1000]);
    await fetch("/three-" + i + ".rgba", { method: "POST", body: frame });
    if (i % 25 === 0) console.log("frame", i);
  }
  renderer.dispose();
  return { backend: "WebGPU", architecture, version: T.REVISION, timings };
}
