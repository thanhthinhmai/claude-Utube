// A fake Blender for tests and the GitHub Actions smoke run (specs/038 T003): the runners have no Blender or GPU.
//   node fake-blender.mjs -b --factory-startup -P <kit/entry.py> -- <request.json>
// Reads request.json (contracts/bridge-api.md) and writes log.txt next to it like tools/blender/kit/entry.py:
//   START, VERSION, GPU <renderer> <backend>, frame S<n> i/N, shot S<n> ok, DONE (or ERR <code> <msg>).
// kind render: PNG frames <run>/<shot>/f0001.png… (ffmpeg testsrc); frames already there are kept (resume).
// kind check: <run>/<shot>/check.json. kind plan: <run>/<shot>/plan.json (no characters, card angle 0). kind plate: <run>/<shot>/plate.png. kind probe: log only.
// A request with "sets" (specs/085, tools/blender/sets/entry.py): out/<key>/NNNN.png and view.json for every view.
// A request with "scenes" (specs/086, tools/blender/sets/stage.py): <root>/out/<id>/NNNN.png for every frame asked for.
// A request with "probes" (specs/089, tools/blender/sets/probe.py): out/<key>/<n>.png and rays.json, a plain room with nothing wrong.
// FAKE_BLENDER_MODE: gpu_software (ERR gpu_software, exit 3, no frames), hang (sleeps), err (ERR script), slow (100 ms a frame)
// FAKE_BLENDER_STOP=<n>: stop after n new frames without DONE (exit 1), like a machine that went off mid-shot
// FAKE_BLENDER_LOCK=<file>: counts overlapping runs into <file>.overlap
import { createHash } from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { spawnSync } from "node:child_process";

const argv = process.argv.slice(2);
const dash = argv.indexOf("--");
const reqPath = dash >= 0 ? argv[dash + 1] : null;
if (!argv.includes("-b") || !argv.includes("-P") || !reqPath) {
  console.error("usage: fake-blender -b --factory-startup -P <entry.py> -- <request.json>");
  process.exit(2);
}
const mode = process.env.FAKE_BLENDER_MODE || "";
const stopAfter = Number(process.env.FAKE_BLENDER_STOP || 0);
const lock = process.env.FAKE_BLENDER_LOCK;
const sleep = (ms) => Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms);
const dir = path.dirname(reqPath);
const logFile = path.join(dir, "log.txt");
const log = (line) => fs.appendFileSync(logFile, line + "\n");

if (lock) {
  if (fs.existsSync(lock)) fs.appendFileSync(lock + ".overlap", "x");
  fs.writeFileSync(lock, String(process.pid));
}
const leave = (code) => { if (lock) { try { fs.unlinkSync(lock); } catch { /* gone */ } } process.exit(code); };

if (mode === "hang") { sleep(600000); leave(0); }
const req = JSON.parse(fs.readFileSync(reqPath, "utf8"));
const [W, H] = req.size || [320, 180];
const scale = req.quarter ? 4 : 1;
const w = Math.max(16, Math.round(W / scale / 2) * 2), h = Math.max(16, Math.round(H / scale / 2) * 2);
log("START");
log("VERSION 5.2.5 (fake)");
if (mode === "gpu_software") { log("GPU llvmpipe (LLVM 15.0.7, 256 bits) OPENGL"); log("ERR gpu_software llvmpipe"); leave(3); }
log("GPU Fake GPU OPENGL");
if (mode === "err") { log(`ERR script ${req.shots?.[0]?.id || "S1"}: NameError: name 'k2' is not defined line 3`); leave(1); }

let made = 0;
for (const set of req.sets || []) {
  for (const v of set.views) {
    const out = path.join(dir, "out", v.key);
    fs.mkdirSync(out, { recursive: true });
    for (let i = 0; i < v.frames; i++) {
      const file = path.join(out, `${String(i).padStart(4, "0")}.png`);
      if (fs.existsSync(file)) continue;
      if (stopAfter && made >= stopAfter) leave(1);
      const hue = parseInt(v.key.slice(0, 6), 16) % 360;
      spawnSync("ffmpeg", ["-v", "error", "-y", "-f", "lavfi", "-i",
        `color=c=red:s=${Math.round(W * v.over)}x${Math.round(H * v.over)},format=gbrp,hue=h=${hue}:b=${i / 10}${v.alpha ? ",format=rgba,colorchannelmixer=aa=0.5" : ""}`,
        "-frames:v", "1", file]);
      made += 1;
      log(`frame ${v.id} ${i + 1}/${v.frames}`);
    }
    fs.writeFileSync(path.join(out, "view.json"), JSON.stringify({ gamma: 1.2, saturation: 0.96,
      cams: Array.from({ length: v.frames }, () => ({ loc: v.loc, R: [[1, 0, 0], [0, 0, 1], [0, -1, 0]], F: v.lens / 36 * Math.max(W, H) })) }));
  }
}
for (const p of req.probes || []) {
  const out = path.join(path.resolve(dir, req.root || "."), "out", p.key);
  fs.mkdirSync(out, { recursive: true });
  const [gw, gh] = req.grid;
  p.cams.forEach((c, n) => {
    spawnSync("ffmpeg", ["-v", "error", "-y", "-f", "lavfi", "-i", `color=c=${process.env.FAKE_BLENDER_PROBE || "0x909090"}:s=${W}x${H},format=rgb24`, "-frames:v", "1", path.join(out, `${n}.png`)]);
    log(`frame ${p.id} ${n + 1}/${p.cams.length}`);
  });
  fs.writeFileSync(path.join(out, "rays.json"), JSON.stringify(p.cams.map(() => ({ sky: Array(gh).fill("0".repeat(gw)), around: Array(24).fill(3), up: 1.2 }))));
}
for (const s of req.scenes || []) {
  const root = path.resolve(dir, req.root || ".");
  if (path.basename(argv[argv.indexOf("-P") + 1]) === "lane.py") {      // specs/089: the cards are drawn beside us
    while (!fs.existsSync(path.join(root, "scenes", s.id, "READY"))) { log(`wait ${s.id}`); sleep(50); }
  }
  const rows = JSON.parse(fs.readFileSync(path.join(root, "scenes", s.id, "scene.json"), "utf8")).rows;
  const colour = (t) => createHash("sha1").update(JSON.stringify(rows.find((r) => r.i === t))).digest("hex").slice(0, 6);
  const out = path.join(root, "out", s.id);
  fs.mkdirSync(out, { recursive: true });
  s.frames.forEach((t, n) => {
    const file = path.join(out, `${String(t).padStart(4, "0")}.png`);
    if (!fs.existsSync(file)) {
      if (stopAfter && made >= stopAfter) leave(1);
      if (mode === "slow") sleep(100);
      spawnSync("ffmpeg", ["-v", "error", "-y", "-f", "lavfi", "-i", `color=c=0x${colour(t)}:s=${w}x${h},format=rgb24`,
        "-frames:v", "1", file + ".part.png"]);
      fs.renameSync(file + ".part.png", file);
      made += 1;
    }
    log(`frame ${s.id} ${n + 1}/${s.frames.length}`);
  });
  log(`scene ${s.id}`);
}
for (const s of req.shots || []) {
  const out = path.join(dir, s.id);
  fs.mkdirSync(out, { recursive: true });
  if (req.kind === "plan") {
    fs.writeFileSync(path.join(out, "plan.json"), JSON.stringify({ shot: s.id, frames: s.frames, chars: [], card_angle_max: 0 }));
  } else if (req.kind === "check") {      // specs/045: a set that keeps the world rules except one floating cup
    fs.writeFileSync(path.join(out, "check.json"), JSON.stringify({ shot: s.id, objects: 24, wide: true, unshadowed: ["cup"],
      lights: [{ name: "key", kind: "AREA", visible_source: true, by: "window" }], foreground_blur: true,
      issues: [{ rule: "float_or_shadow", level: "block", note: "no contact shadow or floating: cup" }] }));
  } else if (req.kind === "plate" && s.fx) {   // specs/045: a moving plate, the camera still
    spawnSync("ffmpeg", ["-v", "error", "-y", "-f", "lavfi", "-i", `testsrc=size=${w}x${h}:rate=${req.fps || 24}`,
      "-frames:v", String(s.frames), path.join(out, "f%04d.png")]);
  } else if (req.kind === "plate") {
    spawnSync("ffmpeg", ["-v", "error", "-y", "-f", "lavfi", "-i", `testsrc=size=${w}x${h}`, "-frames:v", "1", path.join(out, "plate.png")]);
  } else if (req.kind === "render") {
    const have = fs.readdirSync(out).filter((f) => /^f\d{4}\.png$/.test(f)).length;
    let todo = s.frames - have;
    if (stopAfter && todo > stopAfter - made) todo = Math.max(0, stopAfter - made);
    if (todo > 0) {
      const r = spawnSync("ffmpeg", ["-v", "error", "-y", "-f", "lavfi", "-i", `testsrc=size=${w}x${h}:rate=${req.fps || 24}`,
        "-frames:v", String(todo), "-start_number", String(have + 1), path.join(out, "f%04d.png")]);
      if (r.status !== 0) { log(`ERR script ffmpeg failed for ${s.id}`); leave(1); }
      if (mode === "slow") sleep(100 * todo);
      made += todo;
      log(`frame ${s.id} ${have + todo}/${s.frames}`);
    }
    if (have + todo < s.frames) leave(1);   // stopped mid-shot: no "shot ok", no DONE
  }
  log(`shot ${s.id} ok`);
}
log("DONE");
leave(0);
