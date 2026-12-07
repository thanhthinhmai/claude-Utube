// A fake GitHub for the update tests and smoke runs (specs/059 T001, T002).
//   node test/fake-github.mjs <release-dir> [token] [version]     prints "fake github on <port>"
// GET /repos/:owner/:repo/releases/latest needs "Authorization: Bearer <token>" (401 otherwise, 404 with no release).
// An asset's url answers 302 to a storage server on another port (another origin), which refuses any Authorization
// header, as GitHub's storage would never see the token. With a version, a release is made in <release-dir> first.
import crypto from "node:crypto";
import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { pathToFileURL } from "node:url";

/** Writes test installers and their release.json. @param {string} dir @param {string} version @param {string[]} [systems] */
export function makeRelease(dir, version, systems = ["win", "mac"]) {
  fs.mkdirSync(dir, { recursive: true });
  const files = [];
  for (const s of systems) {
    const name = s === "win" ? `claude-Utube-Setup-${version}.exe` : `claude-Utube-${version}-arm64.dmg`;
    const data = Buffer.concat([Buffer.from(`${name}\n`), crypto.randomBytes(4096)]);
    fs.writeFileSync(path.join(dir, name), data);
    files.push({ name, size: data.length, sha256: crypto.createHash("sha256").update(data).digest("hex") });
  }
  fs.writeFileSync(path.join(dir, "release.json"), JSON.stringify({ version, tag: `desktop-v${version}`, files }, null, 1));
  return files;
}

/** Starts the fake GitHub and its storage. @param {{dir: string, token: string}} o
 *  @returns {Promise<{api: string, close: () => Promise<void>, seen: {storageAuth: number, apiCalls: number}}>} */
export async function startFakeGitHub(o) {
  const seen = { storageAuth: 0, apiCalls: 0 };
  const json = (res, status, body) => { res.writeHead(status, { "content-type": "application/json" }); res.end(JSON.stringify(body)); };
  const send = (res, file) => {
    res.writeHead(200, { "content-type": "application/octet-stream", "content-length": fs.statSync(file).size });
    fs.createReadStream(file).pipe(res);
  };
  const names = () => {
    const f = path.join(o.dir, "release.json");
    if (!fs.existsSync(f)) return null;
    const rel = JSON.parse(fs.readFileSync(f, "utf8"));
    return { rel, list: ["release.json", ...(fs.existsSync(f + ".sig") ? ["release.json.sig"] : []), ...rel.files.map((x) => x.name)] };
  };
  const storage = http.createServer((req, res) => {
    if (req.headers.authorization) { seen.storageAuth++; return json(res, 401, { message: "no token here" }); }
    const name = decodeURIComponent(String(req.url).replace(/^\/storage\//, ""));
    const n = names();
    if (!n || !n.list.includes(name)) return json(res, 404, { message: "Not Found" });
    send(res, path.join(o.dir, name));
  });
  await new Promise((r) => storage.listen(0, "127.0.0.1", r));
  const storagePort = /** @type {any} */ (storage.address()).port;
  const api = http.createServer((req, res) => {
    seen.apiCalls++;
    if (req.headers.authorization !== `Bearer ${o.token}`) return json(res, 401, { message: "Bad credentials" });
    const base = `http://127.0.0.1:${/** @type {any} */ (api.address()).port}`;
    if (/^\/repos\/[^/]+\/[^/]+\/releases\/latest$/.test(String(req.url))) {
      const n = names();
      if (!n) return json(res, 404, { message: "Not Found" });
      return json(res, 200, { tag_name: n.rel.tag, assets: n.list.map((name) => ({ name, size: fs.statSync(path.join(o.dir, name)).size,
        url: `${base}/assets/${encodeURIComponent(name)}` })) });
    }
    const m = /^\/assets\/([^/]+)$/.exec(String(req.url));
    if (m) {
      if (req.headers.accept !== "application/octet-stream") return json(res, 415, { message: "want octet-stream" });
      res.writeHead(302, { location: `http://localhost:${storagePort}/storage/${m[1]}` });      // another origin
      return res.end();
    }
    json(res, 404, { message: "Not Found" });
  });
  await new Promise((r) => api.listen(0, "127.0.0.1", r));
  const port = /** @type {any} */ (api.address()).port;
  return { api: `http://127.0.0.1:${port}`, seen,
    close: () => new Promise((r) => { api.closeAllConnections(); storage.closeAllConnections(); api.close(() => storage.close(() => r())); }) };
}

if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  const [dir, token = "test-token", version] = process.argv.slice(2);
  if (version) makeRelease(dir, version);
  startFakeGitHub({ dir, token }).then((g) => console.log(`fake github on ${new URL(g.api).port}`));
}
