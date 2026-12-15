// Render a Remotion film through its stage (specs/044 research R3, R4). Called by tools/remotion/cli.py.
//   node render.mjs <json>
//   {"rm": ".../films/x/.rm", "id": "SnowedIn", "key": "<bundle hash>", "browser": "<exe or ''>",
//    "jobs": [{"kind": "still", "frame": 120, "out": "a.png", "scale": 0.25}
//             {"kind": "video", "from": 0, "to": 299, "out": "p.mp4", "muted": true, "keys": [67, 135]}
//             {"kind": "audio", "out": "a.aac"}
//             {"kind": "camdata", "out": "camera.json"}]}   (specs/065: with id <Id>CamData)
// Prints one JSON line per job ({"done": out, "frames": n}) and a last line {"ok": true}. GPU or not is
// decided before, by tools/render/probe.mjs with the same browser.
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const req = JSON.parse(process.argv[2]);
const require = createRequire(path.join(req.rm, 'package.json'));
const { bundle } = require('@remotion/bundler');
const { renderStill, renderMedia, selectComposition, openBrowser } = require('@remotion/renderer');

const say = (o) => process.stdout.write(JSON.stringify(o) + '\n');

// webpack keeps the stage's link paths (resolve.symlinks false), so '../../engine' and node_modules resolve inside .rm
const webpackOverride = (c) => ({ ...c, resolve: { ...c.resolve, symlinks: false } });

async function serve() {
  const dir = path.join(req.rm, '.bundle', req.key);
  if (fs.existsSync(path.join(dir, 'index.html'))) return dir;
  fs.rmSync(path.join(req.rm, '.bundle'), { recursive: true, force: true });
  return bundle({ entryPoint: path.join(req.rm, 'src', 'index.ts'), publicDir: path.join(req.rm, 'public'), outDir: dir,
    webpackOverride, enableCaching: true });
}

const serveUrl = await serve();
const opts = { browserExecutable: req.browser || null, chromeMode: req.browser ? 'chrome-for-testing' : 'headless-shell',
  logLevel: 'error' };
const browser = await openBrowser('chrome', { browserExecutable: opts.browserExecutable, chromeMode: opts.chromeMode,
  chromiumOptions: { gl: req.gl || null }, logLevel: 'error' });
try {
  const composition = await selectComposition({ serveUrl, id: req.id, puppeteerInstance: browser, ...opts });
  for (const j of req.jobs) {
    fs.mkdirSync(path.dirname(j.out), { recursive: true });
    if (j.kind === 'still') {
      await renderStill({ serveUrl, composition, frame: j.frame, output: j.out, scale: j.scale || 1,
        ...(j.out.endsWith('.jpg') ? { imageFormat: 'jpeg', jpegQuality: 90 } : { imageFormat: 'png' }), puppeteerInstance: browser, ...opts });
      say({ done: j.out, frames: 1 });
    } else if (j.kind === 'video') {
      const tmp = j.out + '.part.mp4';
      await renderMedia({ serveUrl, composition, codec: 'h264', outputLocation: tmp, frameRange: [j.from, j.to],
        muted: !!j.muted, concurrency: 1, crf: j.crf || 16, x264Preset: 'medium', imageFormat: 'jpeg', jpegQuality: 95,
        pixelFormat: 'yuv420p', colorSpace: 'bt709',
        scale: j.scale || 1, puppeteerInstance: browser, overwrite: true, ...opts,
        // a key frame (closed GOP) at each shot start inside the part, so `fix` can cut there and copy (splice.py)
        ffmpegOverride: j.keys ? ({ args }) => {
          const k = ['-force_key_frames', 'expr:' + [0, ...j.keys].map((f) => `eq(n,${f})`).join('+'), '-x264-params', 'scenecut=0:open-gop=0'];
          return [...args.slice(0, -1), ...k, args[args.length - 1]];
        } : undefined });
      fs.renameSync(tmp, j.out);
      say({ done: j.out, frames: j.to - j.from + 1 });
    } else if (j.kind === 'camdata') {
      // specs/065: frame 0 of <Id>CamData logs camera.json in chunks {"camdata": i, "n": N, "part"}; join, check, write
      const parts = new Map();
      let n = 0;
      const onBrowserLog = (log) => {
        let o;
        try { o = JSON.parse(log.text); } catch { return; }
        if (o && typeof o.camdata === 'number' && typeof o.part === 'string') { parts.set(o.camdata, o.part); n = o.n; }
      };
      await renderStill({ serveUrl, composition, frame: 0, output: j.out + '.png', scale: 0.05, imageFormat: 'png',
        onBrowserLog, timeoutInMilliseconds: 600000, puppeteerInstance: browser, ...opts });
      fs.rmSync(j.out + '.png', { force: true });
      const missing = [];
      for (let i = 0; i < n; i++) if (!parts.has(i)) missing.push(i);
      if (!n || missing.length) throw new Error(`camdata: ${n ? `chunks ${missing.join(',')} of ${n} missing` : 'no data logged'}`);
      const text = Array.from({ length: n }, (_, i) => parts.get(i)).join('');
      JSON.parse(text);
      fs.writeFileSync(j.out, text);
      say({ done: j.out, frames: 1 });
    } else if (j.kind === 'audio') {
      await renderMedia({ serveUrl, composition, codec: 'aac', outputLocation: j.out, puppeteerInstance: browser,
        overwrite: true, ...opts });
      say({ done: j.out, frames: 0 });
    } else throw new Error(`unknown job kind ${j.kind}`);
  }
} finally {
  await browser.close({ silent: true }).catch(() => {});
}
say({ ok: true });
