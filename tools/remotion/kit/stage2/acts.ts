// specs/086: what people do and how the camera moves, as functions of the scene's clock. Every act returns a part of a
// pose; act(...) lays them together, so somebody walks, talks and points at once. Nothing is swapped in the middle of an
// act: a pose always comes from the one before it.
import type { Face } from '../stage/face';
import type { HandKind } from './hand';
import type { Cam, Focus, Gaze, HandPose, Placement, Pose, Target, World } from './scene';
import { cycle, REAR } from './scene';
import { V2, V3, clamp, key, lerp, sm } from '../stage/draw';

export type Part = Partial<Pose>;
const ADD = ['tilt', 'lean', 'drop', 'sq', 'hx', 'hy'] as const;
/** Lays parts together: what bends the body adds up, faces are merged, for the rest the last one wins. */
export function act(...parts: (Part | null | undefined | false)[]): Pose {
  const o = merge(...parts);
  if (!o.at) throw new Error('act(): nobody says where they stand (at)');
  return o as Pose;
}
export function merge(...parts: (Part | null | undefined | false)[]): Part {
  const o: any = {};
  for (const p of parts) {
    if (!p) continue;
    for (const [k, v] of Object.entries(p)) {
      if (v === undefined) continue;
      if ((ADD as readonly string[]).includes(k)) o[k] = (o[k] ?? 0) + (v as number);
      else if (k === 'face') o.face = { ...o.face, ...(v as Face) };
      else o[k] = v;
    }
  }
  return o;
}

// ---------------------------------------------------------------- time
/** 0 → a small dip the other way → 1 with one soft overshoot: how the reference starts and ends a gesture. It is there at
 *  a + d (nine tenths of d are travel: a hand needs 7 to 9 frames) and settles in the third of d after that. */
export function spring(t: number, a: number, d = 0.27, over = 0.12): number {
  const x = (t - a) / d;
  if (x <= 0) return 0;
  if (x >= 1.35) return 1;
  if (x < 0.14) return -0.09 * Math.sin((Math.PI * x) / 0.14);
  return x < 0.92 ? sm((x - 0.14) / 0.78) * (1 + over) : 1 + over * (1 - sm((x - 0.92) / 0.43));
}
/** 0 → 1 → 0 between a and b, d seconds each way. */
export const during = (t: number, a: number, b: number, d = 0.18) => sm((t - a) / d) * (1 - sm((t - b + d) / d));

// ---------------------------------------------------------------- walking
export type Walk = { from: V2 | V3; to: V2 | V3; v?: number; start?: number; look?: Gaze; /** Turns to this when there. */ then?: Gaze };
const RAMP = 0.24;
const D = (a: number[], b: number[]) => Math.hypot(b[0] - a[0], b[1] - a[1]);
/** When somebody who walks is there. */
export const arrives = (o: Walk) => (o.start ?? 0) + D(o.from, o.to) / (o.v ?? 0.9) + RAMP;
/** Walks (v under 1.5 m/s) or runs from one point to another. The step follows the way gone, so no foot slides, also when
 *  slowing down; a last half step brings the feet together. */
/** The foot in front at this phase of the walk. */
const front = (phase: number): 0 | 1 => { const p = ((phase % 1) + 1) % 1; return p < 0.25 || p > 0.75 ? 0 : 1; };
export function walk(t: number, o: Walk): Part {
  const v = o.v ?? 0.9, L = D(o.from, o.to), T = L / v + RAMP, u = clamp(t - (o.start ?? 0), 0, T + 9), at3 = (p: V2 | V3): V3 => [p[0], p[1], p[2] ?? 0];
  const x = u >= T ? L : u < RAMP ? (v * u * u) / (2 * RAMP) : u > T - RAMP ? L - (v * (T - u) ** 2) / (2 * RAMP) : v * (u - RAMP / 2);
  const a = at3(o.from), b = at3(o.to), dir: V2 = L ? [(b[0] - a[0]) / L, (b[1] - a[1]) / L] : [1, 0], ahead: V3 = [b[0] + dir[0] * 50, b[1] + dir[1] * 50, 1.4];
  const turn = sm((u - T + 0.3) / 0.52), body: Gaze = o.then !== undefined && turn > 0 ? { from: ahead, to: o.then, k: turn } : ahead;
  const mix = Math.min(clamp(u / 0.24), clamp((T + 0.18 - u) / 0.28)), run = clamp((v - 1.4) / 0.8);
  const look: Gaze = o.look !== undefined ? (o.then !== undefined && turn > 0 ? { from: o.look, to: o.then, k: turn } : o.look) : body;
  return { at: lerp(a, b, L ? x / L : 1), body, look, gait: mix > 0 ? { v, phase: x / (v * cycle(v)) + 0.02, dir, mix, lead: u < T / 2 ? 0 : front(L / (v * cycle(v)) + 0.02) } : undefined, drop: run * 5 * mix, sq: 0 };
}

/** Turns from one thing to another: the head first, the chest 0.12 s behind. */
export const turn = (t: number, from: Gaze, to: Gaze, a: number, d = 0.34): Part => ({ look: { from, to, k: sm((t - a) / d) }, body: { from, to, k: sm((t - a - 0.12) / d) } });

// ---------------------------------------------------------------- hands
/** The hand goes from one place to the next: [when it leaves, where to, kind], each on its way for d seconds. */
export function hands(t: number, first: Target, ...to: { at: number; to: Target; kind?: HandKind; ang?: number; bend?: number; d?: number }[]): HandPose {
  let o: HandPose = { to: first };
  for (const s of to) {
    const k = spring(t, s.at, s.d ?? 0.3, 0.06);
    if (t < s.at) break;
    const behind = REAR.includes(s.kind ?? '') || (k < 1 && REAR.includes(o.kind ?? '')), free = Array.isArray(s.to), x = clamp(k, -0.05, free ? 1.08 : 1);   // onto a thing: never past it
    o = { to: x === 1 ? s.to : { from: o.to, to: s.to, k: x }, kind: k > 0.3 ? s.kind : o.kind, ang: k > 0.3 ? s.ang : o.ang, bend: k > 0.3 ? s.bend : o.bend, behind };
  }
  return o;
}
/** Where a hand is that does nothing: each person has a way of their own (idle). */
export const REST: Record<'L' | 'R', Target> = { L: { home: 'L' }, R: { home: 'R' } };
/** One hand on a thing: kind 'plate' becomes 'under' at a front grip, and every kind gets the way its fingers point. */
export const grasp = (prop: string, grip: string, side: 'L' | 'R', kind: HandKind = 'wrap'): HandPose => {
  const k = kind === 'plate' && grip === 'front' ? 'under' : kind, in_ = side === 'L' ? 0 : 180;
  return { to: { prop, grip }, kind: k, ang: k === 'under' ? -90 : k === 'wrap' || k === 'plate' ? in_ : undefined };
};
/** Both hands on a thing that is carried, pulled or pushed. kind 'plate' for all that stands on a plate or a tray. */
export const carry = (prop: string, kind: HandKind = 'wrap', gl = 'left', gr = 'right'): Part => ({ L: grasp(prop, gl, 'L', kind), R: grasp(prop, gr, 'R', kind) });
/** Both hands go to a thing at a (carry before and after are the same pose), or leave it at b. */
export const holdFrom = (t: number, prop: string, a: number, b = 1e9, kind: HandKind = 'wrap', gl = 'left', gr = 'right'): Part => {
  const k = clamp(spring(t, a, 0.32, 0.04)) * (1 - sm((t - b) / 0.32));
  if (k <= 0) return {};
  if (k >= 1) return carry(prop, kind, gl, gr);
  const go = (s: 'L' | 'R', grip: string): HandPose => {
    const g = grasp(prop, grip, s, kind), rear = REAR.includes(g.kind!);
    return { to: { from: REST[s], to: { prop, grip }, k }, kind: k > 0.6 ? (rear ? g.kind : 'open') : k > 0.2 ? 'open' : 'rest', ang: k > 0.6 && rear ? g.ang : undefined, behind: rear };
  };
  return { L: go('L', gl), R: go('R', gr) };
};
/** Where a thing is while one hand gives it to another: in the first hand until a, in the second one from a + d. Both reach
 *  for the same point (reachOut), so it never flies. */
export const passed = (t: number, w: World, a: number, from: [string, 'L' | 'R'], to: [string, 'L' | 'R'], o: { d?: number; reach?: number; push?: number; state?: string } = {}): Placement => {
  const d = o.d ?? 0.2, k = sm((t - a) / d);
  if (k <= 0) return w.inHand(from[0], from[1], o);
  const q = w.inHand(to[0], to[1], o);
  if (k >= 1) return q;
  const p = w.inHand(from[0], from[1], o), turn = Math.atan2(Math.sin(q.turn! - p.turn!), Math.cos(q.turn! - p.turn!));
  return { ...(k < 0.5 ? p : q), at: lerp(p.at, q.at, k), turn: p.turn! + turn * k, tip: lerp(p.tip!, q.tip!, k) };
};
/** One hand goes to a point of the set at a and comes back at b: to give, to take, to touch. */
export const reachOut = (t: number, side: 'L' | 'R', at: V3, a: number, b = 1e9, kind: HandKind = 'hold'): Part => {
  const k = clamp(spring(t, a, 0.32, 0.04)) * (1 - sm((t - b) / 0.32));
  return k <= 0 ? {} : { [side]: { to: k >= 1 ? { world: at } : { from: REST[side], to: { world: at }, k }, kind } };
};
/** Points at somebody, a thing or a point of the set. */
export const point = (t: number, side: 'L' | 'R', at: string | V3, a: number, b = 1e9): Part => {
  const k = spring(t, a, 0.26, 0.1) * (1 - sm((t - b) / 0.24));
  return k === 0 ? {} : { [side]: { to: k === 1 ? { toward: at } : { from: REST[side], to: { toward: at }, k: clamp(k, -0.05, 1.08) }, kind: k > 0.2 ? 'point' : 'rest' } };
};
/** An open hand that beats along with the words, from the elbow. */
export const gesture = (t: number, side: 'L' | 'R', a: number, b: number, o: { h?: number; beat?: number } = {}): Part => {
  const k = spring(t, a, 0.28, 0.12) * (1 - sm((t - b) / 0.25)), s = side === 'L' ? -1 : 1, w = Math.sin((t - a) * (o.beat ?? 9));
  return k === 0 ? {} : { [side]: { to: { from: REST[side], to: [s * (75 + 3 * w), -(o.h ?? 148) + 7 * w] as V2, k }, kind: k > 0.25 ? 'open' : 'rest', ang: lerp(90, s > 0 ? -58 + 9 * w : 238 - 9 * w, clamp(k)) } };
};
/** Arms round somebody: use it with a touch group that names every layer. */
export const hug = (who: string, k = 1): Part => {
  const to = (s: 'L' | 'R'): Target => ({ from: REST[s], to: { who, part: 'chest', add: s === 'L' ? [-17, -20] : [17, 0] }, k });
  const kind: HandKind = k > 0.5 ? 'cap' : 'rest';             // fingers together, flat on the back
  return { L: { to: to('L'), kind }, R: { to: to('R'), kind } };
};

// ---------------------------------------------------------------- the whole body
export const sit = (seat: V2 | V3, o: { h?: number } = {}): Part => ({ at: [seat[0], seat[1], o.h ?? (seat[2] ?? 0)], sit: true });
/** Pulls or pushes with the weight of the body: n heaves of d seconds. dir = the way the body leans, −1 left. */
export function heave(t: number, a: number, n: number, d = 0.68, dir = 1): Part & { k: number } {
  const x = (t - a) / d, i = Math.floor(x), w = x - i, k = x < 0 || i >= n ? 0 : sm(w / 0.22) * (1 - sm((w - 0.55) / 0.4));
  return { k, lean: dir * 9 * k, drop: 5 * k, sq: 3 * k, face: k > 0.25 ? { lid: 0.8, brow: [-5, -5], mk: 'grit' } : {} } as any;
}
/** Jumps at something: up on the toes, eyes wide, then holds its breath. */
export function startle(t: number, a: number, o: { hold?: number; size?: number; mk?: string } = {}): Part {
  if (t < a) return {};
  const s = o.size ?? 1, k = spring(t, a, 0.2, 0.3) * (1 - sm((t - a - (o.hold ?? 1.2)) / 0.4));
  return { sq: 6 * k * s, hy: -5 * k * s, tilt: -4 * k * s, face: k > 0.1 ? { lid: lerp(0.4, 0.02, clamp(k)), brow: [11 * k, 11 * k], mk: o.mk ?? 'gasp', ma: clamp(k) } : {} };
}
/** n nods from a. */
export const nod = (t: number, a: number, n = 2, amp = 5): Part => { const x = (t - a) / 0.32; return x < 0 || x > n ? {} : { hy: amp * 0.6 * Math.sin(Math.PI * (x % 1)), face: { nod: amp * Math.sin(Math.PI * (x % 1)) } }; };
export const shakeHead = (t: number, a: number, n = 3): Part => { const x = (t - a) / 0.26; return x < 0 || x > n ? {} : { tilt: 5 * Math.sin(Math.PI * 2 * x) }; };
/** Somebody who hears another speak: looks at them, the brows move with it, a nod now and then. */
export function listen(t: number, who: string, o: { nods?: number[]; mood?: 'calm' | 'warm' | 'doubt' | 'sad' } = {}): Part {
  const f: Record<string, Face> = { calm: { lid: 0.42 }, warm: { lid: 0.4, mk: 'smile', brow: [3, 3] }, doubt: { lid: 0.5, brow: [8, -2], mk: 'smirk' }, sad: { lid: 0.3, sad: 1, mk: 'frown' } };
  return merge({ look: who, tilt: 1.5 * Math.sin(t * 1.3), face: f[o.mood ?? 'calm'] }, ...(o.nods ?? []).map((a) => nod(t, a, 1)));
}
/** Laughs with the shoulders. */
export const laugh = (t: number, a: number, b: number): Part => { const k = during(t, a, b); return k ? { sq: 3 * k * Math.sin(t * 17), hy: -2 * k + 2 * k * Math.sin(t * 17), tilt: -5 * k, face: { mk: 'laugh', ma: k, lid: 1, brow: [4, 4] } } : {}; };
/** What a face is from one moment to the next: numbers glide, mouths change at the key. */
export function faces(t: number, ...ks: [number, Face][]): Part {
  const nums = (k: 'lid' | 'sad' | 'red' | 'nod' | 'ma', d: number) => ks.some(([, x]) => x[k] !== undefined) ? glide(t, ks.map(([a, x]) => [a, x[k] ?? d])) : undefined;
  const last = [...ks].reverse().find(([a]) => t >= a) ?? ks[0], brow = glide(t, ks.map(([a, x]) => [a, x.brow ?? ([0, 0] as V2)])) as V2;
  const o: any = { brow, mk: last[1].mk, lid: nums('lid', 0.5), sad: nums('sad', 0), red: nums('red', 0), nod: nums('nod', 0), ma: nums('ma', 1) };
  for (const k of Object.keys(o)) if (o[k] === undefined) delete o[k];
  return { face: o };
}
const glide = <T extends number | V2>(t: number, ks: [number, T][], d = 0.16): T => {
  let v: any = ks[0][1];
  for (const [a, x] of ks.slice(1)) if (t >= a) v = lerp(v, x as any, sm((t - a) / d));
  return v;
};

// ---------------------------------------------------------------- the camera
export type Lens = { lens?: number; focus?: Focus; fstop?: number };
const cam = (pos: V3, look: V3, o: Lens): Cam => ({ pos, look, lens: o.lens ?? 36, focus: o.focus, fstop: o.fstop });
/** Stands still. */
export const still = (pos: V3, look: V3, o: Lens = {}): Cam => cam(pos, look, o);
/** Goes from one place to another in d seconds (into the depth, sideways, up): soft at both ends unless flat. */
export function dolly(t: number, d: number, o: Lens & { from: V3; to: V3; look: V3; lookTo?: V3; lensTo?: number; start?: number; flat?: boolean }): Cam {
  const x = clamp((t - (o.start ?? 0)) / d), k = o.flat ? x : sm(x);
  return cam(lerp(o.from, o.to, k), lerp(o.look, o.lookTo ?? o.look, k), { ...o, lens: lerp(o.lens ?? 36, o.lensTo ?? o.lens ?? 36, k) });
}
/** Goes along with somebody at a fixed distance; lag softens starts and stops. */
export function along(t: number, w: World, who: (t: number) => V3 | V2, off: V3, o: Lens & { h?: number; lead?: number } = {}): Cam {
  const n = 9, p = Array.from({ length: n }, (_, i) => who(t + (i - n / 2) * 0.05)).reduce((a, b) => [a[0] + b[0] / n, a[1] + b[1] / n] as V2, [0, 0] as V2) as V2;
  return cam([p[0] + off[0], p[1] + off[1], off[2]], [p[0] + (o.lead ?? 0), p[1], o.h ?? 1], o);
}
/** Over the shoulder of one at the face of another. side = −1 puts the near one on the left. By itself it stands far enough
 *  to the side (out) that the near head never covers the far face. */
export function over(w: World, near: V3 | V2, far: V3 | V2, o: Lens & { side?: 1 | -1; back?: number; out?: number; h?: number; hFar?: number } = {}): Cam {
  const d: V2 = [far[0] - near[0], far[1] - near[1]], n = Math.hypot(...d), u: V2 = [d[0] / n, d[1] / n], r: V2 = [u[1], -u[0]], s = -(o.side ?? -1), b = o.back ?? 1.15;
  const q = (o.out ?? (0.36 * (n + b) + 0.33 * b) / n) * s, lens = o.lens ?? 42, k = 0.4 * (18 / lens) * (n + b) * s;
  return cam([near[0] - u[0] * b + r[0] * q, near[1] - u[1] * b + r[1] * q, o.h ?? 1.42], [far[0] - r[0] * k, far[1] - r[1] * k, o.hFar ?? 1.2], { ...o, lens });
}
/** Two people from the side: the camera stands d metres off the middle of the line between them. flip = the other side. */
export function two(a: V3 | V2, b: V3 | V2, d = 2.6, o: Lens & { h?: number; look?: number; flip?: boolean; swing?: number } = {}): Cam {
  const m: V2 = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], v: V2 = [b[0] - a[0], b[1] - a[1]], n = Math.hypot(...v), s = o.flip ? -1 : 1, x = o.swing ?? 0;
  return cam([m[0] + ((v[1] * s + v[0] * x) / n) * d, m[1] + ((-v[0] * s + v[1] * x) / n) * d, o.h ?? 1.3], [m[0], m[1], o.look ?? 1.05], o);
}
/** Looks down from above. */
export const down = (at: V3, h: number, back = 0.35, o: Lens = {}): Cam => cam([at[0], at[1] - back, at[2] + h], at, o);
/** The hand that holds a camera, very little (metres): only for a scene with a reason to shake. */
export const shaken = (c: Cam, t: number, amp = 0.012): Cam => ({ ...c, look: [c.look[0] + amp * Math.sin(t * 31), c.look[1], c.look[2] + amp * Math.sin(t * 43 + 1)] });
export { key };
