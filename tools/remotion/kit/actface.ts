// specs/072 acting v2: the pure acting functions and the rig's hook. No import of rig.tsx (rig imports this file).
// Every function is pure in (frame, data, seed): no Math.random, no Date, no state kept between frames.
import React from 'react';
import { ActingContext, ActingData, ActingFrame, ShotWord, Word, getCur } from './actctx';

// ------------------------------------------------------------------ seeds
export const hash = (s: string): number => {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
};
/** A number in [0, 1) from a seed and an index (a small integer hash, mulberry32-style). */
export const rnd = (seed: number, i: number): number => {
  let t = (seed + Math.imul(i + 1, 0x6d2b79f5)) >>> 0;
  t = Math.imul(t ^ (t >>> 15), t | 1);
  t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};
const clamp = (v: number, a = 0, b = 1) => Math.max(a, Math.min(b, v));

// ------------------------------------------------------------------ names of looks (cast)
const NAMES = new WeakMap<object, string>();
/** Register a cast look under a name (episode cast file): speech marks and keys say `who` by this name. */
export const nameLook = <L extends object>(look: L, name: string): L => {
  NAMES.set(look, name);
  return look;
};
export const lookName = (look: object | undefined): string | undefined => (look ? NAMES.get(look) : undefined);

// ------------------------------------------------------------------ words
const syllables = (w: string) => Math.max(1, (w.toLowerCase().match(/[aeiouy]+/g) || []).length);
/** Emphasis words (research R4): a clause end, a number, or 7+ letters; at least 1.2 s apart. */
export const emphasis = (words: { w: string; p?: string; f0: number }[], fps: number): boolean[] => {
  let last = -1e9;
  return words.map((x) => {
    const letters = x.w.replace(/[^A-Za-z]/g, '').length;
    const cand = /[.,!?;:]/.test(x.p ?? '') || /\d/.test(x.w) || letters >= 7;
    if (cand && x.f0 - last >= 1.2 * fps) {
      last = x.f0;
      return true;
    }
    return false;
  });
};
const CACHE = new WeakMap<ActingData, Map<string, ShotWord[]>>();
/** The words heard inside a shot, in shot frames (start f0, end f1), with emphasis and a syllable estimate. */
export const shotWords = (d: ActingData, shot: string): ShotWord[] => {
  let m = CACHE.get(d);
  if (!m) CACHE.set(d, (m = new Map()));
  const hit = m.get(shot);
  if (hit) return hit;
  const info = d.shots.find((s) => s.id === shot);
  let out: ShotWord[] = [];
  if (info) {
    const inShot = (d.words as Word[]).filter((x) => {
      const f = Math.round(x.s * d.fps);
      return f >= info.first && f < info.first + info.len;
    });
    const raw = inShot.map((x) => ({ w: x.w, p: x.p, f0: Math.round(x.s * d.fps) - info.first, f1: Math.max(Math.round(x.s * d.fps) - info.first, Math.round(x.e * d.fps) - info.first - 1) }));
    const em = emphasis(raw, d.fps);
    out = raw.map((x, i) => ({ w: x.w, f0: x.f0, f1: x.f1, emph: em[i], n: syllables(x.w), i }));
  }
  m.set(shot, out);
  return out;
};
/** Who speaks word i of a shot: a speak mark covering it, else the narration default (the hero, or nobody). */
export const speakerOf = (d: ActingData, shot: string, i: number): string | undefined => {
  for (const s of d.speak?.[shot] ?? []) if (i >= s.from && i <= s.to) return s.who;
  return d.narration === 'hero' ? d.hero ?? 'you' : undefined;
};

// ------------------------------------------------------------------ face
/** Mouth openness from the speaker's own words: 0 shut, 0.5 half, 1 open; drawn on twos (research R3). */
export const mouthAt = (t: number, words: ShotWord[]): 0 | 0.5 | 1 => {
  const tq = Math.floor(t / 2) * 2;
  for (let j = words.length - 1; j >= 0; j--) {
    const x = words[j];                                    // the latest word started wins (the last one gets cut)
    if (tq < x.f0 - 1 || tq > x.f1) continue;
    const len = x.f1 - x.f0 + 2;
    const u = clamp((tq - (x.f0 - 1) + 0.5) / len, 0, 0.999);
    const k = u * x.n;
    const s = k - Math.floor(k);
    const v = Math.sin(Math.PI * (0.15 + 0.7 * s));          // half open at a syllable's edges, open in its middle
    return v >= 0.6 ? 1 : v >= 0.2 ? 0.5 : 0;
  }
  return 0;
};
/** Seeded blinks: every 2–6 s, three frames (half, shut, half). F is the absolute frame. */
export const blinkAt = (F: number, seed: number, fps = 30): number => {
  let b = Math.round(rnd(seed, 0) * 3 * fps);
  for (let i = 1; b <= F + 2 && i < 100000; i++) {
    const d = F - b;
    if (d === 0 || d === 2) return 0.5;
    if (d === 1) return 1;
    b += Math.round((2 + 4 * rnd(seed, i)) * fps);
  }
  return 0;
};
/** Eye darts: every 0.8–2.0 s the gaze jumps (2 frames) to a new small offset, or back to centre. */
export const dartAt = (F: number, seed: number, fps = 30): number => {
  let b = 0;
  let prev = 0;
  let cur = 0;
  for (let i = 1; i < 100000; i++) {
    const nb = b + Math.round((0.8 + 1.2 * rnd(seed ^ 0x9e3779b9, i)) * fps);
    if (nb > F) break;
    b = nb;
    prev = cur;
    const r = rnd(seed ^ 0x51ed27, i);
    // back to centre now and then, never the same place twice (a dart always moves the eyes)
    const side = cur > 0 ? -1 : cur < 0 ? (r < 0.5 ? 0 : 1) : r < 0.5 ? -1 : 1;
    cur = side === 0 ? 0 : side * (0.15 + 0.2 * rnd(seed ^ 0x2545f491, i));
  }
  const u = clamp((F - b) / 2);
  return prev + (cur - prev) * u;
};
/** Brow lift 0..1 on emphasis words: up in 3 frames, held to the word's end (max 8 frames), down in 8. */
export const browAt = (t: number, words: ShotWord[], strength = 1): number => {
  let v = 0;
  for (const x of words) {
    if (!x.emph) continue;
    const a = x.f0 - 1;
    const top = Math.min(x.f1, x.f0 + 8);
    let y = 0;
    if (t >= a && t < a + 3) y = (t - a + 1) / 3;
    else if (t >= a + 3 && t <= top) y = 1;
    else if (t > top && t <= top + 8) y = 1 - (t - top) / 8;
    v = Math.max(v, y);
  }
  return v * strength;
};
/** A nod (headTilt degrees) on the speaker's emphasis words: 4° down and back over 6 frames. */
export const nodAt = (t: number, words: ShotWord[]): number => {
  let v = 0;
  for (const x of words) if (x.emph && t >= x.f0 && t <= x.f0 + 6) v = Math.max(v, 4 * Math.sin((Math.PI * (t - x.f0)) / 6));
  return v;
};

// ------------------------------------------------------------------ body
/** Breathing: a squash about the feet of at most 0.6 %, a seeded 3.2–4.2 s period; and a tiny head sway (deg). */
export const breathAt = (F: number, seed: number, fps = 30, slow = 1): { squash: number; head: number } => {
  const P = (3.2 + rnd(seed, 7)) * fps * slow;
  const ph = rnd(seed, 8) * Math.PI * 2;
  const s = Math.sin((2 * Math.PI * F) / P + ph);
  return { squash: 0.006 * s, head: 0.8 * Math.sin((2 * Math.PI * F) / P + ph - 0.9) };
};
/** Weight shift: hips ±3 rig units over a seeded 4–7 s period, and a ±1.5° lean on another period (so they never rest together). */
export const shiftAt = (F: number, seed: number, fps = 30): { dl: number; tilt: number } => {
  const P = (4 + 3 * rnd(seed, 11)) * fps;
  const ph = rnd(seed, 12) * Math.PI * 2;
  const s = Math.sin((2 * Math.PI * F) / P + ph);
  return { dl: 3 * s, tilt: 1.5 * Math.sin((2 * Math.PI * F) / (P * 0.61) + ph * 0.7) };
};
/** The action accent around keyed frames k (research R5): wind-up k−8..k−4 (+1), through to the hit at k (−1, the
 *  overshoot, so the peak stays on the key), a damped settle over ~10 frames. Multiply: squash 0.035·a, tilt −2·dir·a. */
export const accentAt = (t: number, keys: number[]): number => {
  let best = 0;
  for (const k of keys) {
    let a = 0;
    if (t >= k - 8 && t < k - 4) a = Math.sin(((t - (k - 8)) / 4) * (Math.PI / 2));
    else if (t >= k - 4 && t < k) a = Math.cos(((t - (k - 4)) / 4) * Math.PI);
    else if (t >= k && t <= k + 12) a = -Math.exp(-(t - k) / 3) * Math.cos((Math.PI * (t - k)) / 5);
    if (Math.abs(a) > Math.abs(best)) best = a;
  }
  return best;
};

// ------------------------------------------------------------------ expression blends (faceAt with acting on)
type Ex = string;
const SNAP = new Set(['shock', 'oops']);
/** faceAt when acting is on: a change of face blends over 3 frames (mouth shrinks out, new one grows in, a half-lid in
 *  the middle frame) instead of popping through a 2-frame blink; shock and oops still pop through the blink. */
export const faceBlend = (f: number, keys: [number, Ex][]) => {
  let expr = keys[0][1];
  let blink = 0;
  let exprPrev: Ex | undefined;
  let exprMix: number | undefined;
  for (let i = 0; i < keys.length; i++) {
    const [k, e] = keys[i];
    if (f >= k) expr = e;
    if (i === 0) continue;
    const prev = keys[i - 1][1];
    if (prev === e) continue;
    if (SNAP.has(e)) {
      if (f >= k - 2 && f < k + 1) blink = 1;
    } else if (f >= k - 1 && f < k + 2) {
      exprPrev = prev;
      exprMix = (f - (k - 1) + 0.5) / 3;
      expr = exprMix < 0.5 ? prev : e;
      if (f === k) blink = Math.max(blink, 0.45);
    }
  }
  return { expr, blink, exprPrev, exprMix };
};

// ------------------------------------------------------------------ the rig's hook
export type FaceExtra = { mouth: number; brow: number; prev?: string; mix?: number };
let FACE: FaceExtra | null = null;
/** Face reads the extras its Hero just computed (React renders a Hero's Face right after the Hero). */
export const takeFace = (): FaceExtra | null => {
  const v = FACE;
  FACE = null;
  return v;
};
type PoseLike = {
  scale: number; blink: number; look: number; headTilt: number; squash: number; expr: string; back?: number;
  who?: string; still?: boolean; exprPrev?: string; exprMix?: number;
};
/** Called at the top of Hero. Without an acting context: null (the rig draws exactly as before). */
export const useActing = <P extends PoseLike>(pose: P, look: object): { pose: P } | null => {
  const ctx = React.useContext(ActingContext);
  const rid = React.useId();
  if (!ctx) {
    FACE = null;
    return null;
  }
  // an unnamed Hero's seed: its place in this frame's render order (same in Chrome and Node), not its React id
  const uid = ctx.seq ? `${ctx.shot}#${ctx.seq.n++}` : rid;
  return actOn(pose, look, uid, ctx);
};
export const actOn = <P extends PoseLike>(pose: P, look: object, uid: string, ctx: ActingFrame): { pose: P } => {
  const { d, shot, t, F, words } = ctx;
  if (pose.still) {
    FACE = null;
    return { pose };
  }
  const name = pose.who ?? lookName(look);
  const seed = hash(name ?? uid);
  const asleep = pose.expr === 'tired' && pose.blink >= 0.95;
  const small = pose.scale < 0.45;
  const own = name ? words.filter((x) => speakerOf(d, shot, x.i) === name) : [];
  const b = breathAt(F, seed, d.fps, asleep ? 1.6 : 1);
  const out = { ...pose };
  out.squash = pose.squash + b.squash * (asleep ? 1.5 : 1);
  out.headTilt = pose.headTilt + b.head + (small ? 0 : nodAt(t, own));
  if (!asleep && !pose.back) {
    out.blink = Math.max(pose.blink, blinkAt(F, seed, d.fps));
    if (!small && pose.expr !== 'dizzy') out.look = clamp(pose.look + dartAt(F, seed, d.fps), -1, 1);
  }
  FACE = small || pose.back ? null : {
    mouth: asleep ? 0 : mouthAt(t, own),
    brow: own.length ? browAt(t, own, 1) : browAt(t, words, 0.5),
    prev: pose.exprPrev,
    mix: pose.exprMix,
  };
  return { pose: out };
};
/** For plain helpers: the acting frame being rendered, or null. */
export const actingNow = () => getCur();
