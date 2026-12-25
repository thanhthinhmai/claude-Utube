// specs/082 research R2: draw a film's frames as SVG in Node, without a browser.
//   node frames.cjs <from> <to> <outdir> [--workers N] [--id <composition>]
//   node frames.cjs --frames <list.json> <outdir> [--id …]   specs/084: any frames, in order, as f000000, f000001 …
//   node frames.cjs --camdata <out.json>                     specs/065: camera.json, without a browser
// <composition>: <Id> (the film), or <Id>Board, <Id>Design, <Id>Cam, <Id>CamEdge as root/Root.tsx registers them.
// Each frame: <Thumbnail> (the Remotion contexts for one frame) → renderToStaticMarkup → tosvg → f<NNNNNN>.svg.gz.
// specs/085: the hrefs of every <image> of each frame go to <outdir>/hrefs.json ({file number: [href]}), when there are any.
// Prints {"frames", "ms", "width", "height"}; on a frame it cannot convert {"error", "frame", "unsupported"} and exit 1.
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { Thumbnail } from '@remotion/player';
import { EPISODES } from 'studio-episodes';
import { STUDIO } from 'studio-config';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import zlib from 'node:zlib';
import { Worker, isMainThread, parentPort, workerData } from 'node:worker_threads';
import { toSvg } from './tosvg.mjs';

type Ep = { id: string; Main: React.FC; total: number; width?: number; height?: number };
type Item = [frame: number, file: number];
type Full = Ep & { shotCount: number; Board?: React.FC; Design?: React.FC; designCount?: number; Cam?: React.FC;
  camTotal?: number; CamData?: React.FC; CamEdge?: React.FC };

function pick(id?: string): Ep {
  const eps = EPISODES as unknown as Full[];
  const ep = id ? eps.find((e) => e.id === id) : eps[0];
  if (ep) return ep;
  for (const e of eps) {                                    // the film's other compositions (root/Root.tsx)
    const own = { id: id!, width: e.width, height: e.height };
    if (id === `${e.id}Board` && e.Board) return { ...own, Main: e.Board, total: e.shotCount };
    if (id === `${e.id}CamEdge` && e.CamEdge) return { ...own, Main: e.CamEdge, total: e.total };
    if (id === `${e.id}Design` && e.Design) return { id: id!, Main: e.Design, total: e.designCount ?? 1 };
    if (id === `${e.id}Cam` && e.Cam) return { id: id!, Main: e.Cam, total: e.camTotal ?? e.total };
  }
  throw new Error(`no composition ${id ?? ''}`);
}

function size(ep: Ep) {
  return { W: ep.width ?? STUDIO.width, H: ep.height ?? STUDIO.height, fps: STUDIO.fps };
}

/** <Id>CamData logs camera.json in chunks from an effect (kit/cam/data.tsx); effects do not run on the server, so it is
 *  run here while the component is drawn, and the chunks are joined as render.mjs does. */
function camdata(out: string) {
  const ep = (EPISODES as unknown as Full[])[0];
  if (!ep?.CamData) throw new Error('this film has no 3D camera data');
  const parts: string[] = [];
  let n = 0;
  const R = React as any;
  const [effect, log] = [R.useEffect, console.log];
  R.useEffect = (fn: () => void) => { fn(); };
  console.log = (t: string) => {
    const o = JSON.parse(t);
    parts[o.camdata] = o.part;
    n = o.n;
  };
  try { renderToStaticMarkup(<ep.CamData />); } finally { R.useEffect = effect; console.log = log; }
  if (!n || parts.filter((x) => x !== undefined).length !== n) throw new Error('camdata: no data');
  const text = parts.join('');
  JSON.parse(text);
  fs.writeFileSync(out, text);
}

const unescape = (s: string) => s.replace(/&quot;/g, '"').replace(/&#x27;/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&');
const hrefs = (svg: string) => [...new Set([...svg.matchAll(/<image\b[^>]*?\s(?:xlink:)?href="([^"]*)"/g)].map((m) => unescape(m[1])))];

function draw(ep: Ep, frames: Item[], out: string): { err: any; seen: Record<string, string[]> } {
  const seen: Record<string, string[]> = {};
  const { W, H, fps } = size(ep);
  for (const [f, name] of frames) {
    let svg: string;
    try {
      const html = renderToStaticMarkup(
        <Thumbnail component={ep.Main} frameToDisplay={f} compositionWidth={W} compositionHeight={H}
          durationInFrames={Math.max(1, ep.total)} fps={fps} noSuspense style={{ width: W, height: H }} />);
      svg = toSvg(html, W, H);
    } catch (e: any) {
      return { err: { error: e?.message ?? String(e), frame: f, unsupported: e?.unsupported ?? null }, seen };
    }
    const own = hrefs(svg);
    if (own.length) seen[name] = own;
    fs.writeFileSync(path.join(out, `f${String(name).padStart(6, '0')}.svg.gz`), zlib.gzipSync(svg, { level: 1 }));
  }
  return { err: null, seen };
}

if (!isMainThread) {
  const { id, frames, out } = workerData as { id?: string; frames: Item[]; out: string };
  parentPort!.postMessage(draw(pick(id), frames, out));
} else {
  const argv = process.argv.slice(2);
  const opt = (k: string) => { const i = argv.indexOf(k); return i >= 0 ? argv[i + 1] : undefined; };
  if (opt('--camdata')) {
    try { camdata(opt('--camdata')!); } catch (e: any) { console.log(JSON.stringify({ error: e.message })); process.exit(1); }
    console.log(JSON.stringify({ frames: 0 }));
    process.exit(0);
  }
  const list: number[] | null = opt('--frames') ? JSON.parse(fs.readFileSync(opt('--frames')!, 'utf8')) : null;
  const [from, to, out] = list ? [0, list.length - 1, argv[2]] : [Number(argv[0]), Number(argv[1]), argv[2]];
  if (!(to >= from) || !out) { console.error('usage: frames.cjs <from> <to> <outdir> [--workers N] [--id <comp>]'); process.exit(2); }
  const id = opt('--id');
  let ep: Ep;
  try { ep = pick(id); } catch (e: any) { console.log(JSON.stringify({ error: e.message })); process.exit(1); }
  const n = Math.max(1, Number(opt('--workers') ?? Math.min(8, Math.max(1, os.cpus().length - 2))));
  fs.mkdirSync(out, { recursive: true });
  const all: Item[] = list ? list.map((f, i) => [f, i]) : Array.from({ length: to - from + 1 }, (_, i) => [from + i, from + i]);
  const t0 = Date.now();
  const done = (err: any, seen: Record<string, string[]>) => {
    if (!err && Object.keys(seen).length) fs.writeFileSync(path.join(out, 'hrefs.json'), JSON.stringify(seen));
    const { W, H } = size(ep);
    console.log(JSON.stringify(err ?? { frames: all.length, ms: Date.now() - t0, width: W, height: H }));
    process.exit(err ? 1 : 0);
  };
  if (n === 1 || all.length < 32) {
    const r = draw(ep, all, out);
    done(r.err, r.seen);
  } else {
    const chunks = Array.from({ length: n }, (_, k) => all.filter((_, i) => i % n === k));
    let left = chunks.length;
    let first: any = null;
    const seen: Record<string, string[]> = {};
    for (const frames of chunks) {
      const w = new Worker(__filename, { workerData: { id, frames, out } });
      w.on('message', (m) => { if (m.err && !first) first = m.err; Object.assign(seen, m.seen); });
      w.on('error', (e) => { if (!first) first = { error: String(e), frame: frames[0][0], unsupported: null }; });
      w.on('exit', () => { if (--left === 0) done(first, seen); });
    }
  }
}
