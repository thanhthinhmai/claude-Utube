// specs/083 T014: the app copies resources/ff to %LOCALAPPDATA%\claude-utube\ff\bundle\<version>\ and writes bundle.json.
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("fs");
const os = require("os");
const path = require("path");
const crypto = require("crypto");
const ffb = require("../ffbundle.js");

function res(version, extra = {}) {
  const d = fs.mkdtempSync(path.join(os.tmpdir(), "ffres-"));
  const files = { "studio-ff.exe": "exe " + version, "avcodec-63.dll": "dll", ...extra };
  const sums = {};
  for (const [n, body] of Object.entries(files)) {
    fs.writeFileSync(path.join(d, n), body);
    sums[n] = crypto.createHash("sha256").update(body).digest("hex");
  }
  fs.writeFileSync(path.join(d, "ff-manifest.json"), JSON.stringify({ version, src_hash: "h" + version, files: sums }));
  return d;
}

const tmpFF = () => fs.mkdtempSync(path.join(os.tmpdir(), "ffdir-"));

test("installs, writes bundle.json last, keeps on a second start", () => {
  const r = res("0.4.0"), ff = tmpFF();
  const a = ffb.install(r, ff);
  assert.strictEqual(a.state, "installed");
  const bj = JSON.parse(fs.readFileSync(path.join(ff, "bundle.json"), "utf8"));
  assert.deepStrictEqual([bj.version, bj.src_hash], ["0.4.0", "h0.4.0"]);
  assert.ok(fs.existsSync(path.join(bj.dir, "studio-ff.exe")));
  assert.strictEqual(ffb.install(r, ff).state, "kept");
});

test("a damaged copy is copied again", () => {
  const r = res("0.4.0"), ff = tmpFF();
  ffb.install(r, ff);
  fs.writeFileSync(path.join(ff, "bundle", "0.4.0", "avcodec-63.dll"), "broken");
  assert.strictEqual(ffb.install(r, ff).state, "installed");
});

test("an update goes to its own folder; the old one is pruned when no render runs", () => {
  const ff = tmpFF();
  ffb.install(res("0.4.0"), ff);
  const b = ffb.install(res("0.4.1"), ff);
  assert.deepStrictEqual([b.state, b.pruned], ["installed", ["0.4.0"]]);
  assert.strictEqual(JSON.parse(fs.readFileSync(path.join(ff, "bundle.json"), "utf8")).version, "0.4.1");
});

test("old versions stay while a render may run (fresh lock)", () => {
  const ff = tmpFF();
  ffb.install(res("0.4.0"), ff);
  fs.writeFileSync(path.join(ff, "lock"), JSON.stringify({ film: "f", pid: 1 }));
  const b = ffb.install(res("0.4.1"), ff);
  assert.deepStrictEqual(b.kept, ["0.4.0"]);
  assert.ok(fs.existsSync(path.join(ff, "bundle", "0.4.0", "studio-ff.exe")));
  const later = ffb.install(res("0.4.1"), ff, { now: Date.now() + ffb.LOCK_FRESH_MS + 1000 });
  assert.deepStrictEqual(later.pruned, ["0.4.0"]);                    // an old lock (a crash) does not keep it forever
});

test("no resources (macOS, dev): nothing happens", () => {
  const ff = tmpFF();
  assert.strictEqual(ffb.install(path.join(ff, "nope"), ff).state, "none");
  assert.ok(!fs.existsSync(path.join(ff, "bundle.json")));
});
