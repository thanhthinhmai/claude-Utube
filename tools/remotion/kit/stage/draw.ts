// specs/086: the strokes of the flat cast, as SVG text. Units: 1/100 of an adult's head height, origin on the ground
// between the feet, y down. Text and not React: a scene is thousands of drawings and only the studio reads them.
export type V2 = [number, number];
export type V3 = [number, number, number];
export const INK = '#24005b', SKIN = '#f7f2fd', SHADE = '#c9b9ec';
/** Outline: 2.2 % of the head height. */
export const OW = 2.2;
/** Metres in one unit. */
export const U = 1.7 / 290;

let tint: V3 = [1, 1, 1];
let n = 0;
export const uid = (p = 'i') => `${p}${++n}`;
/** Before every frame: the same ids for the same drawing, and the colour of the light on the cast. */
export const reset = (t: V3 = [1, 1, 1]) => { n = 0; tint = t; };

const hex = (v: number) => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0');
const parts = (h: string) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
export const col = (h: string) => '#' + parts(h).map((c, i) => hex(c * tint[i])).join('');
export const shade = (h: string, k = 0.8) => '#' + parts(h).map((c) => hex(c * k)).join('');
export const f = (v: number) => v.toFixed(2);
export const clamp = (x: number, a = 0, b = 1) => Math.max(a, Math.min(b, x));
export const sm = (x: number) => { x = clamp(x); return x * x * (3 - 2 * x); };
export const rad = (d: number) => (d * Math.PI) / 180;
export const deg = (r: number) => (r * 180) / Math.PI;
export function lerp(a: number, b: number, t: number): number;
export function lerp<T extends number[]>(a: T, b: T, t: number): T;
export function lerp(a: any, b: any, t: number): any {
  return Array.isArray(a) ? a.map((p, i) => p + (b[i] - p) * t) : a + (b - a) * t;
}
/** Eased keys: key(t, [time, value], …). */
export function key<T extends number | number[]>(t: number, ...ks: [number, T][]): T {
  if (t <= ks[0][0]) return ks[0][1];
  for (let i = 1; i < ks.length; i++)
    if (t < ks[i][0]) return lerp(ks[i - 1][1] as any, ks[i][1] as any, sm((t - ks[i - 1][0]) / (ks[i][0] - ks[i - 1][0]))) as any;
  return ks[ks.length - 1][1];
}

export function path(d: string, fill = 'none', ow = OW, extra = '', stroke = INK): string {
  const s = ow ? `stroke="${col(stroke)}" stroke-width="${f(ow)}" stroke-linejoin="round" stroke-linecap="round"` : '';
  return `<path d="${d}" fill="${fill === 'none' ? fill : col(fill)}" ${s} ${extra}/>`;
}
export const pl = (p: V2[]) => 'M' + p.map(([x, y]) => `${f(x)} ${f(y)}`).join('L');
export function circ(x: number, y: number, r: number, fill: string, ow = OW, ry?: number, extra = ''): string {
  const s = ow ? `stroke="${col(INK)}" stroke-width="${f(ow)}"` : '';
  return `<ellipse cx="${f(x)}" cy="${f(y)}" rx="${f(r)}" ry="${f(ry || r)}" fill="${fill === 'none' ? fill : col(fill)}" ${s} ${extra}/>`;
}
export const g = (body: string, x = 0, y = 0, r = 0, s = 1, sy?: number) =>
  `<g transform="translate(${f(x)} ${f(y)}) rotate(${f(r)}) scale(${s.toFixed(4)} ${(sy ?? s).toFixed(4)})">${body}</g>`;
export const clip = (d: string, body: string, k = uid('k')) => `<clipPath id="${k}"><path d="${d}"/></clipPath><g clip-path="url(#${k})">${body}</g>`;

/** A limb: one capsule line with round joints, a light band, and a soft dark side. */
export function tube(p: V2[], w: number, c: string, hi = true): string {
  const d = pl(p);
  let o = path(d, 'none', w + 2 * OW) + path(d, 'none', w, '', c);
  if (hi)
    o += `<path d="${pl(p.map(([x, y]) => [x - w * 0.2, y - w * 0.16]))}" fill="none" stroke="#ffffff" stroke-opacity=".17" stroke-width="${f(w * 0.3)}" stroke-linejoin="round" stroke-linecap="round"/>`;
  if (w >= 16)
    for (const [q, b] of [[0.1, 0.66], [0.15, 0.48], [0.2, 0.3]])
      o += path(pl(p.map(([x, y]) => [x + w * q, y + w * q * 0.8])), 'none', w * b, 'opacity=".10"', '#3a0f4a');
  return o;
}
/** Two bones a and b from s to h: [the joint, where the end really is]. */
export function ik(s: V2, h: V2, a: number, b: number, bend: number): [V2, V2] {
  let dx = h[0] - s[0], dy = h[1] - s[1], d = Math.hypot(dx, dy);
  const m = a + b - 0.5;
  if (d > m) { h = [s[0] + (dx * m) / d, s[1] + (dy * m) / d]; dx = h[0] - s[0]; dy = h[1] - s[1]; d = m; }
  d = Math.max(d, Math.abs(a - b) + 1);
  const k = (a * a - b * b + d * d) / (2 * d), q = Math.sqrt(Math.max(0, a * a - k * k));
  return [[s[0] + (dx * k) / d - (bend * dy * q) / d, s[1] + (dy * k) / d + (bend * dx * q) / d], h];
}
