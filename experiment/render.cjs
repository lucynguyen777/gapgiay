// Offline runner. The local route reads only the experiment and local V4 buffers.
const { chromium } = require("playwright");
const fs = require("node:fs");
const path = require("node:path");
const data = path.resolve("out/bench");
const modules = path.dirname(require.resolve("three"));
const origin = "http://127.0.0.1:8123";
const home = `<script type="importmap">{"imports":{"three/webgpu":"/three.webgpu.js","three/tsl":"/three.tsl.js"}}</script>
<script type="module">import {run} from '/scene.js';window.start=run;</script>`;
async function main() {
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM,
    args: [
      "--use-gl=angle",
      "--use-angle=swiftshader",
      "--enable-unsafe-swiftshader",
      "--enable-unsafe-webgpu",
      "--enable-features=Vulkan",
      "--use-vulkan=swiftshader",
      "--disable-vulkan-surface",
      "--disable-dev-shm-usage",
    ],
  });
  try {
    const page = await browser.newPage();
    page.on("console", (m) => console.log(m.type(), m.text().slice(0, 450)));
    page.on("pageerror", (m) => console.error(m));
    await page.route("**/*", async (route) => {
      const req = route.request(),
        url = new URL(req.url()),
        name = url.pathname.slice(1);
      if (url.origin !== origin) return route.abort();
      if (!name) return route.fulfill({ contentType: "text/html", body: home });
      if (/^three\.(core|webgpu|tsl)\.js$/.test(name) || name === "scene.js")
        return route.fulfill({
          contentType: "text/javascript",
          path: path.join(name === "scene.js" ? __dirname : modules, name),
        });
      if (/^(\d{3}|polish|desk)\.bin$/.test(name))
        return route.fulfill({ path: path.join(data, name) });
      if (/^three-\d{3}\.rgba$/.test(name) && req.method() === "POST") {
        const bytes = req.postDataBuffer();
        if (bytes.length !== 960 * 540 * 4) throw Error("invalid framebuffer");
        fs.writeFileSync(path.join(data, name), bytes);
        return route.fulfill({ body: "ok" });
      }
      return route.abort();
    });
    await page.goto(origin);
    await page.waitForFunction(() => window.start !== undefined);
    const list = process.argv.slice(2).map(Number);
    const indices = list.length
      ? list
      : Array.from({ length: 150 }, (_, i) => 606 + i);
    const result = await page.evaluate((ids) => window.start(ids), indices);
    const name = list.length ? "sample" : "webgpu";
    fs.writeFileSync(path.join(data, name + ".json"), JSON.stringify(result));
    console.log(
      result.backend,
      result.architecture,
      result.timings.length,
      "frames",
    );
  } finally {
    await browser.close();
  }
}
main().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});
