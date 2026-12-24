// specs/082 research R2: draw a film's frames as SVG in Node, without a browser.
//   node frames.cjs <from> <to> <outdir> [--workers N] [--id <composition>]
// Each frame: <Thumbnail> (the Remotion contexts for one frame) → renderToStaticMarkup → tosvg → f<NNNNNN>.svg.gz.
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

function pick(id?: string): Ep {
  const eps = EPISODES as unknown as Ep[];
  const ep = id ? eps.find((e) => e.id === id) : eps[0];
  if (!ep) throw new Error(`no episode ${id ?? ''}`);
  return ep;
}

function size(ep: Ep) {
  return { W: ep.width ?? STUDIO.width, H: ep.height ?? STUDIO.height, fps: STUDIO.fps };
}

function draw(ep: Ep, frames: number[], out: string) {
  const { W, H, fps } = size(ep);
  for (const f of frames) {
    const html = renderToStaticMarkup(
      <Thumbnail component={ep.Main} frameToDisplay={f} compositionWidth={W} compositionHeight={H}
        durationInFrames={Math.max(1, ep.total)} fps={fps} noSuspense style={{ width: W, height: H }} />);
    let svg: string;
    try {
      svg = toSvg(html, W, H);
    } catch (e: any) {
      return { error: e.message, frame: f, unsupported: e.unsupported ?? null };
    }
    fs.writeFileSync(path.join(out, `f${String(f).padStart(6, '0')}.svg.gz`), zlib.gzipSync(svg, { level: 1 }));
  }
  return null;
}

if (!isMainThread) {
  const { id, frames, out } = workerData as { id?: string; frames: number[]; out: string };
  parentPort!.postMessage(draw(pick(id), frames, out));
} else {
  const argv = process.argv.slice(2);
  const opt = (k: string) => { const i = argv.indexOf(k); return i >= 0 ? argv[i + 1] : undefined; };
  const [from, to, out] = [Number(argv[0]), Number(argv[1]), argv[2]];
  if (!(to >= from) || !out) { console.error('usage: frames.cjs <from> <to> <outdir> [--workers N] [--id <comp>]'); process.exit(2); }
  const id = opt('--id');
  const ep = pick(id);
  const n = Math.max(1, Number(opt('--workers') ?? Math.min(8, Math.max(1, os.cpus().length - 2))));
  fs.mkdirSync(out, { recursive: true });
  const all = Array.from({ length: to - from + 1 }, (_, i) => from + i);
  const t0 = Date.now();
  const done = (err: any) => {
    const { W, H } = size(ep);
    console.log(JSON.stringify(err ?? { frames: all.length, ms: Date.now() - t0, width: W, height: H }));
    process.exit(err ? 1 : 0);
  };
  if (n === 1 || all.length < 32) {
    done(draw(ep, all, out));
  } else {
    const chunks = Array.from({ length: n }, (_, k) => all.filter((_, i) => i % n === k));
    let left = chunks.length;
    let first: any = null;
    for (const frames of chunks) {
      const w = new Worker(__filename, { workerData: { id, frames, out } });
      w.on('message', (m) => { if (m && !first) first = m; });
      w.on('error', (e) => { if (!first) first = { error: String(e), frame: frames[0], unsupported: null }; });
      w.on('exit', () => { if (--left === 0) done(first); });
    }
  }
}
