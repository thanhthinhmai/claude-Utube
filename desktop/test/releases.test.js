// The Host's releases folder and the GitHub mirror (specs/059 T006, T020; SC-004, SC-005).
"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const rel = require("../releases.js");

const TOKEN = "github_pat_TESTTOKEN0123456789abcdef";
const tmp = () => fs.mkdtempSync(path.join(os.tmpdir(), "cu-rel-"));
/** @type {Promise<any>} */
const kit = import("./fake-github.mjs");

test("a valid folder; unlisted, .part and missing files are not offered", async () => {
  const { makeRelease } = await kit;
  const dir = tmp();
  makeRelease(dir, "0.4.0");
  fs.writeFileSync(path.join(dir, "notes.txt"), "x");
  fs.writeFileSync(path.join(dir, "claude-Utube-Setup-0.5.0.exe.part"), "x");
  const r = rel.readFolder(dir);
  assert.equal(r && r.version, "0.4.0");
  const win = await rel.folderAsset(dir, "win32");
  assert.equal(win && path.basename(win.file), "claude-Utube-Setup-0.4.0.exe");
  assert.ok(await rel.folderAsset(dir, "darwin"));
  assert.equal(await rel.folderAsset(dir, "linux"), null);
  fs.rmSync(path.join(dir, "claude-Utube-0.4.0-arm64.dmg"));
  assert.equal(await rel.folderAsset(dir, "darwin"), null);
});

test("a folder without release.json, or with a bad one, has no release", () => {
  const dir = tmp();
  fs.writeFileSync(path.join(dir, "claude-Utube-Setup-0.4.0.exe"), "x");
  assert.equal(rel.readFolder(dir), null);
  fs.writeFileSync(path.join(dir, "release.json"), JSON.stringify({ version: "0.4.0", files: [{ name: "../x", size: 1, sha256: "0".repeat(64) }] }));
  assert.equal(rel.readFolder(dir), null);
  fs.writeFileSync(path.join(dir, "release.json"), "{junk");
  assert.equal(rel.readFolder(dir), null);
});

test("one changed byte or a short file is never offered (SC-004)", async () => {
  const { makeRelease } = await kit;
  const dir = tmp();
  const [win] = makeRelease(dir, "0.4.0", ["win"]);
  const file = path.join(dir, win.name);
  const b = fs.readFileSync(file); b[10] ^= 1; fs.writeFileSync(file, b);
  assert.equal(await rel.verifiedFile(dir, win), false);
  fs.writeFileSync(file, b.subarray(0, 100));
  assert.equal(await rel.verifiedFile(dir, win), false);
  assert.equal(await rel.folderAsset(dir, "win32"), null);
});

test("prune keeps only the release's files", async () => {
  const { makeRelease } = await kit;
  const dir = tmp();
  makeRelease(dir, "0.3.0");
  const old = fs.readdirSync(dir).filter((f) => f.endsWith(".exe"));
  const files = makeRelease(dir, "0.4.0");
  rel.prune(dir, rel.readFolder(dir).release);
  const left = fs.readdirSync(dir).sort();
  assert.deepEqual(left, ["release.json", ...files.map((f) => f.name)].sort());
  assert.ok(!left.includes(old[0]));
});

test("mirror from GitHub: new version, then nothing to do; the token never leaves GitHub (SC-005)", async () => {
  const { makeRelease, startFakeGitHub } = await kit;
  const src = tmp(), dir = tmp();
  makeRelease(src, "0.4.0");
  const gh = await startFakeGitHub({ dir: src, token: TOKEN });
  const lines = [];
  try {
    const a = await rel.mirrorGitHub({ token: TOKEN, dir, api: gh.api, log: (l) => lines.push(l) });
    assert.deepEqual(a, { changed: true, version: "0.4.0" });
    assert.ok(await rel.folderAsset(dir, "win32"));
    assert.ok(await rel.folderAsset(dir, "darwin"));
    assert.equal(gh.seen.storageAuth, 0, "the storage host saw the token");
    const b = await rel.mirrorGitHub({ token: TOKEN, dir, api: gh.api, log: (l) => lines.push(l) });
    assert.deepEqual(b, { changed: false, version: "0.4.0" });
    makeRelease(src, "0.5.0");
    const c = await rel.mirrorGitHub({ token: TOKEN, dir, api: gh.api, log: (l) => lines.push(l) });
    assert.equal(c.version, "0.5.0");
    assert.deepEqual(fs.readdirSync(dir).filter((f) => f.includes("0.4.0")), []);       // the older version is gone
    assert.ok(lines.every((l) => !l.includes(TOKEN)));
  } finally {
    await gh.close();
  }
});

test("GitHub's refusals in plain words, without the token", async () => {
  const { makeRelease, startFakeGitHub } = await kit;
  const src = tmp();
  const gh = await startFakeGitHub({ dir: src, token: TOKEN });
  try {
    await assert.rejects(rel.mirrorGitHub({ token: "wrong-token-000000000000", dir: tmp(), api: gh.api }),
      (e) => /wrong or has expired/.test(e.message) && !e.message.includes("wrong-token"));
    await assert.rejects(rel.mirrorGitHub({ token: TOKEN, dir: tmp(), api: gh.api }), (e) => /no release/.test(e.message) && !e.message.includes(TOKEN));
    makeRelease(src, "0.4.0");
    fs.appendFileSync(path.join(src, "claude-Utube-Setup-0.4.0.exe"), "tampered");     // GitHub holds a file that does not match
    const dir = tmp();
    await assert.rejects(rel.mirrorGitHub({ token: TOKEN, dir, api: gh.api }), (e) => /could not be downloaded/.test(e.message) && !e.message.includes(TOKEN));
    assert.equal(rel.readFolder(dir), null);                                             // never half new
  } finally {
    await gh.close();
  }
  await assert.rejects(rel.mirrorGitHub({ token: TOKEN, dir: tmp(), api: "http://127.0.0.1:9" }), /cannot be reached/);
});

test("a newer version already in the folder is kept (versions never go down)", async () => {
  const { makeRelease, startFakeGitHub } = await kit;
  const src = tmp(), dir = tmp();
  makeRelease(src, "0.4.0");
  makeRelease(dir, "0.5.0");
  const gh = await startFakeGitHub({ dir: src, token: TOKEN });
  try {
    assert.deepEqual(await rel.mirrorGitHub({ token: TOKEN, dir, api: gh.api }), { changed: false, version: "0.5.0" });
  } finally {
    await gh.close();
  }
});

test("a folder filled by hand is read the same way (US3)", async () => {
  const { makeRelease } = await kit;
  const dir = tmp();
  makeRelease(dir, "0.4.1", ["win"]);
  const a = await rel.folderAsset(dir, "win32");
  assert.equal(a && a.version, "0.4.1");
});
