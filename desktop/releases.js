// @ts-check
// The Host's releases folder (specs/059): the newest version's release.json and installers, filled from the private
// repository's newest GitHub release with the owner's token, or copied in by hand. The Host updates itself from it and
// hands it to its paired Clients (share.js) and to the studio's download page (core). No Electron in this file.
"use strict";

const fs = require("node:fs");
const path = require("node:path");
const upd = require("./updates.js");

const GITHUB_API = "https://api.github.com";
const DEFAULT_REPO = "thanhthinhmai/claude-Utube";
const INSTALLER = /^claude-Utube-(Setup-[\w.-]+\.exe|[\w.-]+-arm64\.dmg)$/;
const VERIFIED = ".verified.json";

/** A plain file name of a release. @param {unknown} n */
const plainName = (n) => typeof n === "string" && n.length > 0 && n.length < 200 && !/[\\/]/.test(n) && n !== "." && n !== "..";

/** release.json bytes → the release, or null. @param {Buffer | string} bytes */
function parseRelease(bytes) {
  try {
    const r = JSON.parse(bytes.toString());
    const ok = r && /^\d+\.\d+\.\d+(?:-[\w.]+)?$/.test(String(r.version)) && Array.isArray(r.files)
      && r.files.every((/** @type {any} */ f) => plainName(f.name) && Number.isFinite(f.size) && /^[0-9a-f]{64}$/.test(f.sha256));
    return ok ? r : null;
  } catch {
    return null;
  }
}

/** The installers of a release (Windows .exe, macOS .dmg). @param {{files: {name: string, size: number, sha256: string}[]}} rel */
const installers = (rel) => rel.files.filter((f) => INSTALLER.test(f.name));

/** The folder's release, or null. @param {string} dir
 *  @returns {{version: string, release: any, bytes: Buffer, sig: string | null} | null} */
function readFolder(dir) {
  const f = path.join(dir, "release.json");
  if (!fs.existsSync(f)) return null;
  const bytes = fs.readFileSync(f);
  const release = parseRelease(bytes);
  if (!release) return null;
  const sigFile = f + ".sig";
  return { version: release.version, release, bytes, sig: fs.existsSync(sigFile) ? fs.readFileSync(sigFile, "utf8") : null };
}

/** Does the installer in the folder match its entry? Checked once per size + mtime (remembered in .verified.json).
 *  @param {string} dir @param {{name: string, size: number, sha256: string}} entry */
async function verifiedFile(dir, entry) {
  const file = path.join(dir, entry.name);
  if (!plainName(entry.name) || !fs.existsSync(file)) return false;
  const st = fs.statSync(file);
  if (st.size !== entry.size) return false;
  const memoFile = path.join(dir, VERIFIED);
  /** @type {Record<string, {size: number, mtime: number, sha256: string}>} */
  let memo = {};
  try { memo = JSON.parse(fs.readFileSync(memoFile, "utf8")); } catch { /* none yet */ }
  const m = memo[entry.name];
  if (m && m.size === st.size && m.mtime === st.mtimeMs && m.sha256 === entry.sha256) return true;
  if ((await upd.sha256File(file)) !== entry.sha256) return false;
  memo[entry.name] = { size: st.size, mtime: st.mtimeMs, sha256: entry.sha256 };
  try { fs.writeFileSync(memoFile, JSON.stringify(memo)); } catch { /* the check still holds */ }
  return true;
}

/** The verified installer for a system in the folder, or null. @param {string} dir @param {string} platform */
async function folderAsset(dir, platform) {
  const r = readFolder(dir);
  const a = r && upd.pickAsset(r.release, platform);
  return a && (await verifiedFile(dir, a)) ? { version: r.version, file: path.join(dir, a.name), asset: a } : null;
}

/** Remove what is not part of `release` (older installers, .part files, strays). @param {string} dir @param {any} release */
function prune(dir, release) {
  const keep = new Set(["release.json", "release.json.sig", VERIFIED, ...release.files.map((/** @type {any} */ f) => f.name)]);
  for (const f of fs.existsSync(dir) ? fs.readdirSync(dir) : []) {
    if (!keep.has(f)) fs.rmSync(path.join(dir, f), { force: true, recursive: true });
  }
}

/** What GitHub's answer means, in plain words, with no token in it. @param {number} status @param {string} repo */
function githubProblem(status, repo) {
  if (status === 401) return "GitHub refused the update token: it is wrong or has expired. Change it in the tray, Updates….";
  if (status === 404) return `There is no release on ${repo} yet, or the update token cannot read that repository.`;
  if (status === 403 || status === 429) return "GitHub asks to wait before checking again; the app tries later by itself.";
  return `GitHub answered ${status}.`;
}

/** Bring the newest GitHub release into the folder. Never puts the token in an error or a log line.
 *  @param {{repo?: string, token: string, dir: string, api?: string, fetch?: typeof fetch, log?: (l: string) => void}} o
 *  @returns {Promise<{changed: boolean, version: string}>} */
async function mirrorGitHub(o) {
  const repo = o.repo || DEFAULT_REPO, api = (o.api || GITHUB_API).replace(/\/$/, ""), f = o.fetch || fetch;
  const log = o.log || (() => {});
  const auth = { authorization: `Bearer ${o.token}`, "user-agent": "claude-Utube-desktop", "x-github-api-version": "2022-11-28" };
  /** @param {string} url @param {RequestInit} init */
  const call = async (url, init) => {
    try {
      return await f(url, init);
    } catch {
      throw new Error("GitHub cannot be reached right now.");
    }
  };
  const r = await call(`${api}/repos/${repo}/releases/latest`, { headers: { ...auth, accept: "application/vnd.github+json" },
    signal: AbortSignal.timeout(20_000) });
  if (r.status !== 200) throw new Error(githubProblem(r.status, repo));
  const latest = /** @type {{tag_name: string, assets: {name: string, size: number, url: string}[]}} */ (await r.json());
  const asset = (/** @type {string} */ n) => (latest.assets || []).find((a) => a.name === n);
  const relAsset = asset("release.json");
  if (!relAsset) throw new Error(`The newest release on ${repo} (${latest.tag_name}) has no release.json.`);
  const bin = { ...auth, accept: "application/octet-stream" };
  /** @param {{url: string}} a */
  const bytesOf = async (a) => {
    const x = await call(a.url, { headers: bin, signal: AbortSignal.timeout(60_000) });
    if (x.status !== 200) throw new Error(githubProblem(x.status, repo));
    return Buffer.from(await x.arrayBuffer());
  };
  const relBytes = await bytesOf(relAsset);
  const release = parseRelease(relBytes);
  if (!release) throw new Error(`The release.json of ${latest.tag_name} is not readable.`);
  const have = readFolder(o.dir);
  const wanted = installers(release);
  const complete = async () => { for (const e of wanted) if (!(await verifiedFile(o.dir, e))) return false; return true; };
  if (have && have.version === release.version && (await complete())) return { changed: false, version: release.version };
  if (have && upd.newer(have.version, release.version)) return { changed: false, version: have.version };   // never go down
  fs.mkdirSync(o.dir, { recursive: true });
  log(`update: ${release.version} found on GitHub, downloading`);
  for (const e of wanted) {
    const a = asset(e.name);
    if (!a) throw new Error(`The release ${latest.tag_name} lists ${e.name} but does not hold it.`);
    if (await verifiedFile(o.dir, e)) continue;
    try {
      await upd.downloadTo(a.url, bin, path.join(o.dir, e.name), e, f);
    } catch (err) {
      const msg = String(/** @type {any} */ (err).message || err).split(o.token).join("…");
      throw new Error(`${e.name} could not be downloaded: ${msg}`);
    }
  }
  const sigAsset = asset("release.json.sig");
  const sig = sigAsset ? await bytesOf(sigAsset) : null;
  const tmp = path.join(o.dir, "release.json.tmp");                    // release.json last: the folder is never half new
  fs.writeFileSync(tmp, relBytes);
  if (sig) fs.writeFileSync(path.join(o.dir, "release.json.sig"), sig); else fs.rmSync(path.join(o.dir, "release.json.sig"), { force: true });
  fs.renameSync(tmp, path.join(o.dir, "release.json"));
  prune(o.dir, release);
  log(`update: ${release.version} is in the releases folder`);
  return { changed: true, version: release.version };
}

module.exports = { GITHUB_API, DEFAULT_REPO, INSTALLER, plainName, parseRelease, installers, readFolder, verifiedFile, folderAsset,
  prune, githubProblem, mirrorGitHub };
