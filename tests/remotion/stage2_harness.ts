// specs/092: numbers of the stage2 hands for test_stage2.py: every shape to every other, frame by frame at 25 a second.
import { FINGERS } from '../../tools/remotion/kit/stage2/scene';
import { SHAPES, between, hand, opens } from '../../tools/remotion/kit/stage2/hand';
import * as HEAD from '../../tools/remotion/kit/stage2/head';
import { figure, resting, sideOf } from '../../tools/remotion/kit/stage2/figure';
import { BUILD, CUTHEM } from '../../tools/remotion/kit/stage2/people';
import { reset } from '../../tools/remotion/kit/stage2/index';
const N = Math.max(4, Math.round(FINGERS * 25)), names = Object.keys(SHAPES) as (keyof typeof SHAPES)[];
const PARTS = [[4, 5], [6, 7], [8, 9], [0, 1, 2, 3]];           // first, middle, little, thumb
const pairs: any[] = [];
for (const a of names) for (const b of names) {
  if (a === b) continue;
  const A = SHAPES[a], B = SHAPES[b], row = Array.from({ length: N + 1 }, (_x, i) => between(A, B, i / N));
  const tips = row.map((s) => hand(0, 0, 0, s).tips);
  const step = Math.max(...tips.slice(1).flatMap((t, i) => t.map((p, j) => Math.hypot(p[0] - tips[i][j][0], p[1] - tips[i][j][1]))));
  const start = PARTS.map((q) => row.findIndex((s) => q.some((i) => Math.abs(s[i] - A[i]) > 0.02 * Math.max(1, Math.abs(B[i] - A[i])) + 1e-9 || Math.abs(s[i] - A[i]) > 0.1 * Math.abs(B[i] - A[i]) + 1e-9)));
  const roll = Math.max(...row.slice(1).map((s, i) => Math.abs(s[10] - row[i][10])));
  pairs.push({ a, b, step, start, roll, opens: opens(A, B), same: JSON.stringify(row[N]) === JSON.stringify(B) });
}
const draw = names.map((n) => ({ n, art: [1, -1].map((side) => [false, true].map((split) => { const h = hand(0, 0, 20, SHAPES[n], side, undefined, { split }); return h.back + h.front; })).flat() }));
// Every build, cut, idle, size and view of a person: drawn whole, and no two alike (a shirt and hanging hands are what one has who says nothing).
const who = { coat: '#33507d', leg: '#2a3a5a', shoe: '#222222', hair: '#3a2130', hat: HEAD.crop('#3a2130') }, IDLES = ['hips', 'onehip', 'pocket', 'front'];
const people: Record<string, any> = {};
for (const b of Object.keys(BUILD)) people[`build ${b}`] = { ...who, build: b };
for (const c of Object.keys(CUTHEM)) if (c !== 'shirt') people[`cut ${c}`] = { ...who, build: 'slim', cut: c, inner: '#ffffff' };
for (const i of IDLES) people[`idle ${i}`] = { ...who, build: 'round', idle: i };
people['child'] = { ...who, build: 'broad', size: 0.7 };
const VIEWS: [string, number, number, boolean][] = [['front', 0, 1, false], ['right', 1, 1, false], ['left', 1, -1, false], ['back', 0, 1, true]];
const art: Record<string, string> = {};
for (const [n, w] of Object.entries(people)) for (const [v, tw, d, back] of VIEWS) {
  if (back && w.idle) continue;
  reset(); const L = figure(w, { hands: resting(w, tw, d, back), twist: tw, d, back, face: { yaw: back ? 180 : tw * 57 * d } }).layers as any;
  art[`${n}, ${v}`] = Object.keys(L).sort().map((k) => L[k]).join('');
}
const seen: Record<string, string> = {}, alike: string[][] = [];
for (const [n, s] of Object.entries(art)) { if (n.endsWith('front') && seen[s]) alike.push([seen[s], n]); seen[s] = n; }
const crowd = { n: Object.keys(art).length, bad: Object.keys(art).filter((k) => !art[k] || /NaN|undefined|Infinity/.test(art[k])), alike, side: [sideOf(0, false), sideOf(1, false), sideOf(1, true)] };
console.log(JSON.stringify({ crowd, N, names, pairs, bad: draw.filter((d) => d.art.some((s) => !s || /NaN|undefined|Infinity/.test(s))).map((d) => d.n) }));
