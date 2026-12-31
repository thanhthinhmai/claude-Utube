// specs/092: one hand as a small solid thing: a palm, three fingers of two joints and a thumb, turned about the line of
// the forearm and drawn flat. A shape is a row of numbers, so any shape goes over into any other, finger by finger, and the
// hand turns over through its edge. x = along the fingers, y = from the thumb (−) to the little finger (+), z = out of the palm.
import { OW, SKIN, V2, V3, circ, clamp, f, lerp, path, pl, rad, sm } from '../stage/draw';

export type HandKind = 'rest' | 'fist' | 'open' | 'point' | 'cap' | 'hold' | 'wrap' | 'pinch' | 'plate' | 'under' | 'sticks' | 'relax' | 'hip';
/** [thumb: way out and rise of its first joint, of its second joint] [curl, spread of the first, the middle, the little
 *  finger] [roll: 0 its back to us, −90 its thumb side, −180 its palm]. */
export type Shape = number[];
const S = (t: number[], a: number[], b: number[], c: number[], roll: number): Shape => [...t, ...a, ...b, ...c, roll];
const OPEN = [-52, 8, -40, 10], OVER = [-4, 62, 74, 8];
export const SHAPES: Record<HandKind, Shape> = {
  open: S(OPEN, [0.04, -17], [0.0, 0], [0.06, 17], -180),
  rest: S([-30, 14, -8, 12], [0.14, -7], [0.17, 0], [0.24, 7], -22),
  relax: S([-34, 20, -14, 18], [0.18, -6], [0.32, 0], [0.45, 6], -46),
  fist: S(OVER, [0.98, 0], [1, 0], [1, 0], -152),
  hip: S([-20, 10, 0, 10], [0.62, -3], [0.7, 0], [0.76, 3], -10),
  point: S([-6, 58, 66, 8], [0.0, -2], [0.98, 0], [1, 0], -140),
  hold: S([-12, 60, 58, 14], [0.86, 0], [0.88, 0], [0.9, 0], -165),
  cap: S([-30, 30, 4, 20], [0.42, 0], [0.44, 0], [0.46, 0], -168),
  wrap: S([-12, 60, 58, 14], [0.7, 0], [0.7, 0], [0.7, 0], -178),
  pinch: S([-8, 44, 14, 30], [0.56, 4], [0.62, 2], [0.7, 2], -118),
  plate: S([-26, 40, -4, 10], [0.24, 0], [0.26, 0], [0.3, 0], -96),
  under: S([-46, 6, -20, 6], [0.1, -5], [0.1, 0], [0.12, 5], -176),
  sticks: S([-8, 44, 14, 30], [0.5, 4], [0.6, 2], [0.8, 2], -118),
};
export const THUMB = [0, 1, 2, 3], FINGER = [[4, 5], [6, 7], [8, 9]], ROLL = 10;
/** Whether the hand opens more than it closes on its way from a to b. */
export const opens = (a: Shape, b: Shape) => a[4] + a[6] + a[8] >= b[4] + b[6] + b[8];
/** When each part is on its way, as shares of the whole change: opening the thumb leads, then the little finger, the middle
 *  one, the first; closing the fingers fold from the first on and the thumb is laid over them. */
const PLAN = { open: { thumb: [0, 0.55], f: [[0.4, 1], [0.25, 0.9], [0.15, 0.75]] }, close: { thumb: [0.36, 1], f: [[0, 0.62], [0.12, 0.76], [0.24, 0.9]] } };
const soft = (k: number, [a, b]: number[], over = 0) => { const x = clamp((k - a) / (b - a)); return sm(x) + over * Math.sin(Math.PI * clamp((k - lerp(a, b, 0.72)) / (1 - lerp(a, b, 0.72) + 1e-6))) * (x > 0.72 ? 1 : 0); };
export function between(a: Shape, b: Shape, k: number): Shape {
  if (k >= 1) return b;
  const P = opens(a, b) ? PLAN.open : PLAN.close, o = a.slice();
  for (const i of THUMB) o[i] = lerp(a[i], b[i], soft(k, P.thumb));
  FINGER.forEach((q, n) => q.forEach((i) => { o[i] = lerp(a[i], b[i], soft(k, P.f[n], 0.05)); }));
  o[ROLL] = lerp(a[ROLL], b[ROLL], soft(k, [0, 0.85]));
  return o;
}

type C = [number, number, number];                              // a circle on the picture
/** The outline round circles, as one soft shape. */
export function hull(cs: C[], grow = 0, n = 20): string {
  const p: V2[] = cs.flatMap(([x, y, r]) => Array.from({ length: n }, (_, i) => { const a = (2 * Math.PI * i) / n; return [x + (r + grow) * Math.cos(a), y + (r + grow) * Math.sin(a)] as V2; })).sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const half = (q: V2[]) => { const o: V2[] = []; for (const c of q) { while (o.length > 1) { const a = o[o.length - 2], b = o[o.length - 1]; if ((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) > 0) break; o.pop(); } o.push(c); } o.pop(); return o; };
  return pl([...half(p), ...half(p.reverse())]) + 'Z';
}
const ROOT: V3[] = [[5.5, -7.3, 0], [7.2, 0, 0], [5.2, 7, 0]], LEN = [[8.6, 7.4], [9.4, 7.8], [8, 6.8]], R = 4.15, RT = 4.3, INKW = 1.75;
const LILAC = '#d9cdf4', CREASE = '#a893d6';
/** The joints of every finger in the hand's own space. */
export function bones(s: Shape): { fingers: V3[][]; thumb: V3[] } {
  const fingers = FINGER.map(([c, w], n) => {
    const curl = s[c], a = rad(6 + curl * 74), b = rad(10 + curl * 178), sp = rad(s[w] * (1 - 0.7 * clamp(curl))), [l, m] = LEN[n], r = ROOT[n];
    const go = (p: V3, len: number, q: number): V3 => [p[0] + len * Math.cos(q) * Math.cos(sp), p[1] + len * Math.cos(q) * Math.sin(sp), p[2] + len * Math.sin(q)];
    const mid = go(r, l, a);
    return [r, mid, go(mid, m, b)];
  });
  const dir = (p: V3, len: number, az: number, el: number): V3 => [p[0] + len * Math.cos(rad(el)) * Math.cos(rad(az)), p[1] + len * Math.cos(rad(el)) * Math.sin(rad(az)), p[2] + len * Math.sin(rad(el))];
  const t0: V3 = [-5.5, -6.6, 2], t1 = dir(t0, 10.2, s[0], s[1]);
  return { fingers, thumb: [t0, t1, dir(t1, 8.2, s[2], s[3])] };
}
export type HandArt = { back: string; front: string; /** Where the ends of the fingers are, from the wrist's palm: first, middle, little, thumb. */ tips: V2[] };
/** ang = where the fingers point; side = 1 when the thumb is at −y with the back to us; split = a thing goes through it. */
export function hand(x: number, y: number, ang: number, s: Shape, side = 1, skin = SKIN, o: { split?: boolean; only?: 'fingers' } = {}): HandArt {
  const c = Math.cos(rad(s[ROLL])), q = Math.sin(rad(s[ROLL])), ca = Math.cos(rad(ang)), sa = Math.sin(rad(ang));
  const see = (p: V3): V3 => { const v = (p[1] * c + p[2] * q) * side; return [x + p[0] * ca - v * sa, y + p[0] * sa + v * ca, -p[2] * c + p[1] * q]; };   // the last is how near it is
  const B = bones(s), dark = skin === SKIN ? LILAC : undefined, lit = -0.7, up = -0.85;
  const limb = (p: V3[], r: number) => {
    const v = p.map(see), d = pl(v.map((k) => [k[0], k[1]] as V2)), hi = pl(v.map((k) => [k[0] + lit, k[1] + up] as V2));
    return path(d, 'none', 2 * (r + INKW)) + path(d, 'none', 2 * r, '', dark ?? skin) + path(hi, 'none', 2 * r - 2.1, dark ? '' : 'opacity=".22"', dark ? skin : '#ffffff');
  };
  const palm: V3[] = [[-10, -3.4, 0], [-10, 3.4, 0], [4.4, -6.4, 0.4], [5.6, 0, 0.8], [4, 6.2, 0.4], [-3.5, -6, 2.2]], pr = [4.8, 4.8, 4.6, 4.8, 4.6, 4.6];
  const cs = palm.map((p, i) => { const v = see(p); return [v[0], v[1], pr[i]] as C; });
  let body = path(hull(cs, INKW), '#24005b', 0) + path(hull(cs), dark ?? skin, 0) + path(hull(cs.map(([a, b, r]) => [a + lit, b + up, r - 1.3] as C)), skin, 0);
  const face = clamp((-c - 0.35) / 0.4);                        // the inside of the hand: its crease
  if (face > 0 && s[6] < 0.6) { const l = [[-6, 1, 1], [-1, -1.5, 1.2], [2.4, -5.6, 1]].map((p) => see(p as V3)); body += path(`M${f(l[0][0])} ${f(l[0][1])}Q${f(l[1][0])} ${f(l[1][1])} ${f(l[2][0])} ${f(l[2][1])}`, 'none', 0.9, `opacity="${f(face)}"`, CREASE); }
  const parts = [...B.fingers.map((p) => ({ p, r: R })), { p: B.thumb, r: RT }].map(({ p, r }) => ({ svg: limb(p, r), near: (see(p[1])[2] + see(p[2])[2]) / 2 - see([p[0][0], 0, 0])[2], root: see(p[0])[2] })).map((k) => ({ ...k, on: k.near > 0 })).sort((a, b) => a.near - b.near);
  const w = see([0, 0, 0]), tips = [...B.fingers, B.thumb].map((p) => { const v = see(p[2]); return [v[0] - w[0], v[1] - w[1]] as V2; });
  const under = parts.filter((k) => !k.on).map((k) => k.svg).join(''), over = parts.filter((k) => k.on).map((k) => k.svg).join('');
  if (o.only) return { back: '', front: parts.map((k) => k.svg).join(''), tips };
  if (!o.split) return { back: '', front: under + body + over, tips };
  return c < 0 ? { back: under + body, front: over, tips } : { back: under, front: body + over, tips };
}
export { OW, circ };
