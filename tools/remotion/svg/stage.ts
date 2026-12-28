// specs/086: solve stage scenes frame by frame, and draw their cards as SVG sheets for fframes.
//   node stage.cjs <request.json>
// request: {scenes: [{id, frames, fps, place, words, out, draw: [frame] | null}], size: [w, h], workers}
// Each scene leaves in its folder: scene.json {U, fps, rows}, rows as kit/stage/scene.ts (Row) and per row its cards;
// when it draws: sheets/<n>.svg (the cards of a sheet, without a background) and scene.json → pics, sheets.
// Prints one line per scene: {"id", "frames", "ms", "key"} or {"id", "error", "frame"}.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { Worker, isMainThread, parentPort, workerData } from 'node:worker_threads';
import { SCENES, CAST } from 'studio-stage';
import { Solver, U, onto } from 'studio-kit';

const STEPS = [270, 360, 540, 1080];                         // pixels: the squares a sheet of the film's size is cut into; a bigger card takes a whole sheet
type Pic = { file: string; /** left, top, width, height in units */ region: number[]; n: [number, number] };
const sha = (s: string) => crypto.createHash('sha256').update(s).digest('hex').slice(0, 20);
const r5 = (_: string, v: any) => (typeof v === 'number' ? Math.round(v * 1e5) / 1e5 : v);

/** The part of a card the camera can see, in the card's units, and the picture it gets; null = nothing of it is in sight. */
function window_(cam: any, pos: number[], region: number[], W: number, H: number): { region: number[]; n: [number, number] } | null {
  const F = (cam.lens / 36) * Math.max(W, H), R = cam.R, m = 1.04, p: number[][] = [], [x0, y0, s] = region;
  const z = Math.max(0.2, Math.hypot(pos[0] - cam.pos[0], pos[1] - cam.pos[1])), per = (U * F) / z;                     // pixels a unit takes in the frame
  const square = (x: number, y: number, side: number): { region: number[]; n: [number, number] } | null => {
    const n = STEPS.find((q) => q >= side * per * 1.25) ?? (side * per <= 1080 * 1.05 ? 1080 : 0);
    return n ? { region: [x, y, side, side], n: [n, n] } : null;
  };
  let all = false;
  for (const [sx, sy] of [[-1, -1], [1, -1], [1, 1], [-1, 1], [0, 1], [0, -1]]) {
    const c = [(sx * m * W) / 2 / F, (sy * m * H) / 2 / F, -1], d = [0, 1, 2].map((i) => R[0][i] * c[0] + R[1][i] * c[1] + R[2][i] * c[2]);
    const q = [0, 1, 2].map((i) => cam.pos[i] + d[i]);
    try { p.push(onto(cam.pos, pos as any, q as any).p); } catch { all = true; }
  }
  const lo = (i: number) => Math.min(...p.map((q) => q[i])), hi = (i: number) => Math.max(...p.map((q) => q[i]));
  const a = all ? x0 : Math.max(x0, lo(0)), b = all ? x0 + s : Math.min(x0 + s, hi(0)), c = all ? y0 : Math.max(y0, lo(1)), d = all ? y0 + s : Math.min(y0 + s, hi(1));
  if (b <= a || d <= c) return null;
  const g = 10, fit = (v: number, from: number, size: number) => Math.min(Math.max(from, Math.floor(v / g) * g), Math.max(from, from + s - size));   // steps of 10 units: a slow camera does not crawl over the pixels
  const side = Math.min(s, Math.ceil(Math.max(b - a, d - c) / g) * g + g), whole = square(x0, y0, s);
  if (whole && side >= s * 0.8) return whole;
  const part = square(fit(a, x0, side), fit(c, y0, side), side);
  if (part) return part;
  const w = Math.max(Math.ceil((b - a) / g) * g + g, (Math.ceil((d - c) / g) * g + g) * (W / H));                        // a close-up: what is seen has the shape of the frame
  return { region: [Math.floor(a / g) * g, Math.floor(c / g) * g, w, (w * H) / W], n: [W, H] };
}

function scene(q: any, size: number[]) {
  const t0 = Date.now(), def = (SCENES as any)[q.id], [W, H] = size;
  if (!def) return { id: q.id, error: `episode/stage/${q.id}.tsx is not there` };
  let at = 0;
  try {
    const sol = new Solver({ def, cast: CAST, place: q.place, words: q.words, frames: q.frames, fps: q.fps });
    const region: number[] = def.region ?? [-190, -350, 380], rows: any[] = [], pics = new Map<string, Pic>(), body = new Map<string, string>();
    const want = q.draw ? new Set<number>(q.draw) : null, h = crypto.createHash('sha256'), hashes: string[] = [];
    const pic = (svg: string, reg: number[], n: [number, number]): Pic => {
      const k = sha(`${reg}|${n}|${svg}`);
      if (!pics.has(k)) { pics.set(k, { file: `pics/${k}.png`, region: reg, n }); body.set(k, svg); }
      return pics.get(k)!;
    };
    for (let i = 0; i < q.frames; i++) {
      at = i;
      const { row, cards } = sol.frame(i), list: any[] = [];
      for (const c of cards) {
        const one: any = { name: c.name, pos: c.pos, push: c.push, shadow: c.shadow, seen: c.seen, feet: c.feet, svg: sha(c.svg) };
        if (want?.has(i)) {
          if (c.seen && c.svg) {
            const v = window_(row.cam, c.pos, region, W, H);
            if (v) one.pic = pic(c.svg, v.region, v.n);
          }
          if (c.shadow && c.svg) one.shade = pic(c.svg, [region[0], region[1], region[2], region[2]], [360, 360]);
        }
        list.push(one);
      }
      const text = JSON.stringify({ ...row, cards: list.map(({ pic: _p, shade: _s, ...x }) => x) }, r5);
      h.update(text);
      hashes.push(sha(text));
      rows.push({ ...row, cards: list });
    }
    fs.mkdirSync(q.out, { recursive: true });
    const sheets: any[] = [];
    if (want) {
      const dir = path.join(q.out, 'sheets');
      fs.rmSync(dir, { recursive: true, force: true });
      fs.mkdirSync(dir, { recursive: true });
      for (const [n, m] of [...STEPS.map((x) => [x, x]), [W, H]]) {
        const own = [...pics].filter(([, p]) => p.n[0] === n && p.n[1] === m), cols = Math.floor(W / n), per = cols * Math.floor(H / m);
        for (let i = 0; i < own.length; i += per) {
          const grp = own.slice(i, i + per), at_ = (j: number) => [(j % cols) * n, Math.floor(j / cols) * m];
          const svg = grp.map(([k, p], j) => {
            const [x, y] = at_(j), b = body.get(k)!.replace(/\b(id="|url\(#|href="#)/g, `$1c${j}_`);                       // ids are unique in a figure, not in a sheet
            return `<clipPath id="q${j}"><rect width="${n}" height="${m}"/></clipPath><g transform="translate(${x} ${y})"><g clip-path="url(#q${j})"><g transform="scale(${n / p.region[2]}) translate(${-p.region[0]} ${-p.region[1]})">${b}</g></g></g>`;
          }).join('');
          fs.writeFileSync(path.join(dir, `${sheets.length}.svg`), svg);
          sheets.push(grp.map(([, p], j) => ({ file: p.file, x: at_(j)[0], y: at_(j)[1], w: n, h: m })));
        }
      }
    }
    const key = h.digest('hex').slice(0, 16);
    fs.writeFileSync(path.join(q.out, 'scene.json'), JSON.stringify({ id: q.id, U, fps: q.fps, place: q.place.id, variant: def.variant ?? null, time: def.time ?? null, region, sheet: [W, H], sheets, hashes, events: def.events ?? [], key, rows }, r5));
    return { id: q.id, frames: q.frames, pics: pics.size, sheets: sheets.length, ms: Date.now() - t0, key };
  } catch (e: any) {
    return { id: q.id, error: e?.message ?? String(e), frame: at, stack: String(e?.stack ?? '').split('\n').slice(1, 4).join('\n') };
  }
}

if (!isMainThread) {
  parentPort!.on('message', (q: any) => { if (q === null) process.exit(0); parentPort!.postMessage(scene(q, workerData.size)); });
} else if (process.argv[2] === '--places') {
  console.log(JSON.stringify(Object.fromEntries(Object.entries(SCENES as any).map(([k, d]: any) => [k, { place: d.place, variant: d.variant ?? null }]))));
} else {
  const req = JSON.parse(fs.readFileSync(process.argv[2], 'utf8')), todo = [...req.scenes].sort((a: any, b: any) => b.frames - a.frames);
  const n = Math.min(req.workers ?? 6, todo.length);
  let bad = false, open = n;
  for (let i = 0; i < n; i++) {
    const w = new Worker(__filename, { workerData: { size: req.size } });
    const next = () => { const q = todo.shift(); w.postMessage(q ?? null); };
    w.on('message', (m: any) => { if (m.error) bad = true; console.log(JSON.stringify(m)); next(); });
    w.on('error', (e: any) => { bad = true; console.log(JSON.stringify({ error: e.message })); });
    w.on('exit', () => { if (--open === 0) process.exitCode = bad ? 1 : 0; });
    next();
  }
}
