// @ts-check
// specs/083 T014 (research R3): the Windows app brings studio-ff and its LGPL FFmpeg (resources/ff). On start it
// copies them to %LOCALAPPDATA%\claude-utube\ff\bundle\<version>\ (a folder per version: an update never overwrites
// a program in use), checks every file against ff-manifest.json, then writes bundle.json last, which the core reads
// (tools/fframes/ff.py programs()). Old versions are removed when no render is using them.
"use strict";
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");

const LOCK_FRESH_MS = 6 * 3600 * 1000;      // a lock younger than this may be a render: keep old versions

/** @param {string} file */
function sha256(file) {
  return crypto.createHash("sha256").update(fs.readFileSync(file)).digest("hex");
}

/** @param {string} dir @returns {any|null} */
function readManifest(dir) {
  try {
    const m = JSON.parse(fs.readFileSync(path.join(dir, "ff-manifest.json"), "utf8"));
    return m && m.version && m.files ? m : null;
  } catch { return null; }
}

/** Every file of the manifest is in `dir` with its SHA-256. @param {string} dir @param {any} m */
function complete(dir, m) {
  return Object.entries(m.files).every(([name, sum]) => {
    const f = path.join(dir, name);
    return fs.existsSync(f) && sha256(f) === sum;
  });
}

/** Whether a render may be running: <ffDir>\lock exists and is recent. @param {string} ffDir @param {number} now */
function renderMayRun(ffDir, now = Date.now()) {
  try { return now - fs.statSync(path.join(ffDir, "lock")).mtimeMs < LOCK_FRESH_MS; } catch { return false; }
}

/**
 * Install the bundled fast path. resDir = <resources>\ff, ffDir = %LOCALAPPDATA%\claude-utube\ff.
 * @param {string} resDir @param {string} ffDir @param {{now?: number}} [opt]
 * @returns {{state: "none"|"installed"|"kept", version?: string, pruned: string[], kept: string[]}}
 */
function install(resDir, ffDir, opt = {}) {
  const m = readManifest(resDir);
  if (!m) return { state: "none", pruned: [], kept: [] };       // a build without the fast path (macOS, dev)
  const dest = path.join(ffDir, "bundle", m.version);
  let state = "kept";
  if (!(fs.existsSync(dest) && readManifest(dest) && complete(dest, m))) {
    const tmp = `${dest}.tmp-${process.pid}`;
    fs.rmSync(tmp, { recursive: true, force: true });
    fs.mkdirSync(tmp, { recursive: true });
    for (const name of [...Object.keys(m.files), "ff-manifest.json"]) fs.copyFileSync(path.join(resDir, name), path.join(tmp, name));
    if (!complete(tmp, m)) throw new Error("the fast path files did not copy whole");
    fs.rmSync(dest, { recursive: true, force: true });
    fs.renameSync(tmp, dest);
    state = "installed";
  }
  const bj = path.join(ffDir, "bundle.json");
  const body = JSON.stringify({ version: m.version, dir: dest, src_hash: m.src_hash }, null, 1) + "\n";
  let old = "";
  try { old = fs.readFileSync(bj, "utf8"); } catch { /* first run */ }
  if (old !== body) {                         // written last, atomically: the core never sees a half bundle
    fs.writeFileSync(`${bj}.tmp`, body);
    fs.renameSync(`${bj}.tmp`, bj);
  }
  return { state, version: m.version, ...prune(ffDir, m.version, opt.now) };
}

/** Remove other versions; Windows refuses to delete a running .exe or a loaded DLL, so a folder in use stays.
 * @param {string} ffDir @param {string} keep @param {number} [now] */
function prune(ffDir, keep, now = Date.now()) {
  const pruned = [], kept = [];
  const base = path.join(ffDir, "bundle");
  let names = [];
  try { names = fs.readdirSync(base); } catch { return { pruned, kept }; }
  const busy = renderMayRun(ffDir, now);
  for (const n of names) {
    if (n === keep) continue;
    if (busy && !n.includes(".tmp-")) { kept.push(n); continue; }
    try { fs.rmSync(path.join(base, n), { recursive: true }); pruned.push(n); } catch { kept.push(n); }
  }
  return { pruned, kept };
}

module.exports = { install, prune, readManifest, complete, renderMayRun, LOCK_FRESH_MS };
