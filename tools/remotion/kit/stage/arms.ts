// specs/086: hands and two-bone arms. A hand is built of parts, each with its own outline: three fingers, a palm, a thumb.
// An arm is never cut: the sleeve and the hand are two layers, so a thing can stand between them.
import { INK, OW, SKIN, V2, circ, clip, clamp, deg, f, g, ik, lerp, path, pl, rad, shade } from './draw';

/** rest (hangs, half open), fist, open, point; cap = over a lid, fingers down its rim; hold = fingers round a thing; wrap =
 *  the fingers come round it from behind; pinch = finger and thumb tips; sticks = chopsticks along the hand; plate = a plate's rim under the thumb, palm and
 *  fingers behind it; under = the same from below. */
export type HandKind = 'rest' | 'fist' | 'open' | 'point' | 'cap' | 'hold' | 'wrap' | 'pinch' | 'plate' | 'under' | 'sticks';
/** How far behind the rim the wrist is, for the hands that carry a plate. */
const PALM = 17, UNDER = 24;
const plated = (k?: HandKind) => k === 'plate' || k === 'under';
const m2 = (a: V2, b: V2): V2 => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
const CREASE = '#d3c6ec', FW = 7.4, TW = 8.6;

/** The outline of a soft limb along a bent line: r0 wide at its root, r1 at its round tip. */
function pod(p: V2[], r0: number, r1: number, grow = 0): string {
  const [a, c, b] = p.length < 3 ? [p[0], m2(p[0], p[1]), p[1]] : p, N = 10, L: V2[] = [], R: V2[] = [];
  let u: V2 = [1, 0];
  for (let i = 0; i <= N; i++) {
    const t = i / N, x = [0, 1].map((k) => (1 - t) ** 2 * a[k] + 2 * t * (1 - t) * c[k] + t * t * b[k]), d = [0, 1].map((k) => 2 * (1 - t) * (c[k] - a[k]) + 2 * t * (b[k] - c[k])), n = Math.hypot(d[0], d[1]) || 1;
    u = [d[0] / n, d[1] / n];
    const w = lerp(r0, r1, Math.sin((t * Math.PI) / 2)) + grow;
    L.push([x[0] + u[1] * w, x[1] - u[0] * w]); R.push([x[0] - u[1] * w, x[1] + u[0] * w]);
  }
  const w = r1 + grow, tip: V2[] = [1, 2, 3, 4, 5, 6, 7].map((i) => { const q = -Math.PI / 2 + (i * Math.PI) / 8; return [b[0] + w * (Math.cos(q) * u[0] - Math.sin(q) * u[1]), b[1] + w * (Math.cos(q) * u[1] + Math.sin(q) * u[0])]; });
  const v0: V2 = [c[0] - a[0], c[1] - a[1]], n0 = Math.hypot(...v0) || 1, z: V2 = [v0[0] / n0, v0[1] / n0], ro = r0 + grow;
  const root: V2[] = [1, 2, 3, 4, 5, 6, 7].map((i) => { const q = Math.PI / 2 + (i * Math.PI) / 8; return [a[0] + ro * (Math.cos(q) * z[0] - Math.sin(q) * z[1]), a[1] + ro * (Math.cos(q) * z[1] + Math.sin(q) * z[0])]; });
  return pl([...L, ...tip, ...R.reverse(), ...root]) + 'Z';
}
const R0 = 4.1, R1 = 5.0;
/** One finger: soft, its own ink, a broad pale shade along one side. */
function digit(p: V2[], w: number, skin: string): string {
  const k = w / FW, q = p.length < 3 ? [p[0], m2(p[0], p[1]), p[1]] as V2[] : p, e = q[2], b = q[1], n = Math.hypot(e[0] - b[0], e[1] - b[1]) || 1, u: V2 = [(e[0] - b[0]) / n, (e[1] - b[1]) / n], s = 1.5 * k;
  const m: V2[] = [[lerp(b[0], e[0], 0.15) - u[1] * s, lerp(b[1], e[1], 0.15) + u[0] * s], [e[0] - u[1] * s, e[1] + u[0] * s]];
  return path(pod(q, R0 * k, R1 * k), skin, 2 * OW) + path(pod(q, R0 * k, R1 * k), skin, 0) + path(pl(m), 'none', 2.6 * k, 'opacity=".6"', CREASE);
}
/** The side of the hand that is seen: its inside (palm), or its back. */
type View = 'palm' | 'back';
/** Fingers from the little one to the first, each root, middle, tip; `over` = folded in front of the palm. */
type Shape = { fingers: { p: [V2, V2, V2]; over: boolean }[]; thumb: [V2, V2, V2]; view: View };
type Free = 'rest' | 'fist' | 'point' | 'open' | 'hold' | 'cap' | 'pinch';
const FR = 3.35, TR = 3.9;
/** The knuckles: where the four fingers grow, and their natural length. The middle one is the longest, the little one sits lowest. */
const ROOT: V2[] = [[4.4, 8.3], [6.6, 3], [7.2, -2.7], [6.2, -8.2]], LEN = [9.6, 12.6, 13.8, 12.4];
/** Straight or half bent fingers: spread in degrees, how long they look, and how much they bend to the little finger's side. */
const long = (spread: number, k = 1, sag = 0): Shape['fingers'] => ROOT.map((r, i) => {
  const a = rad([1.5, 0.45, -0.35, -1.1][i] * spread), l = LEN[i] * k, e: V2 = [r[0] + l * Math.cos(a) - sag * 0.4, r[1] + l * Math.sin(a) + sag];
  return { over: false, p: [r, [lerp(r[0], e[0], 0.5) + sag * 0.35, lerp(r[1], e[1], 0.5) - sag * 0.25], e] };
});
/** Folded into the palm, seen from inside: from the knuckle back over the palm. */
const fold = (i: number, tip = -2.5): Shape['fingers'][0] => { const [x, y] = ROOT[i]; return { over: true, p: [[x + 2.6, y], [lerp(x + 2.6, tip, 0.5), y], [tip + (i === 0 ? 1 : 0), y * 0.96]] }; };
const THUMB: [V2, V2, V2] = [[-9, -7], [-2, -15.5], [5.5, -16.5]];
const SHAPES: Record<Free, Shape> = {
  open: { view: 'back', fingers: long(12), thumb: THUMB },
  rest: { view: 'back', fingers: long(2, 0.78, 1.6), thumb: [[-9, -6], [-1, -13], [6.5, -12.5]] },
  fist: { view: 'back', fingers: long(-1, 0.34), thumb: [[-8, -7], [0, -13], [8, -11.2]] },
  point: { view: 'palm', fingers: [fold(0), fold(1), fold(2), long(4)[3]], thumb: [[-7, -8], [-1, -7.5], [4.5, -1.5]] },
  hold: { view: 'palm', fingers: [fold(0, -1), fold(1, -1), fold(2, -1), fold(3, -1)], thumb: [[-8, -8], [-1, -14.5], [6, -13]] },
  cap: { view: 'palm', fingers: long(2, 0.5), thumb: [[-8, -8], [-1, -14], [5, -13.5]] },
pinch: { view: 'back', fingers: [{ over: false, p: [[2, 8], [7, 13], [12, 13.6]] }, { over: false, p: [[4, 4], [11, 12.4], [18, 12.6]] }, { over: false, p: [[6, -2], [14, 6], [23, 10.4]] }, { over: false, p: [[6, -8], [14, -6], [20, 0]] }], thumb: [[-8, -7], [1, -11.5], [11.5, -5]] },
};
const between = (a: Shape, b: Shape, k: number): Shape => {
  const p = (x: V2[], y: V2[]) => x.map((q, i) => lerp(q, y[i], k)) as [V2, V2, V2];
  return { view: (k < 0.5 ? a : b).view, thumb: p(a.thumb, b.thumb), fingers: a.fingers.map((q, i) => ({ over: (k < 0.5 ? q : b.fingers[i]).over, p: p(q.p, b.fingers[i].p) })) };
};
/** The palm: broad at the knuckles, narrower at the wrist, one mass with the fingers and the ball of the thumb. */
const PALMD = 'M-10.5 -6.6C-8.5 -9 -6 -10.8 -2 -11.2C3 -11.8 7.6 -11.6 8.6 -9.4C10.4 -5 10.2 1 8.8 5C8 8.6 6.6 11 3.4 11.5C-2 11.9 -7 10.6 -10.5 7.4C-13.6 4 -13.6 -3.4 -10.5 -6.6Z';
const soft = (q: V2[], w: number, skin: string, ink = true) => { const e = pod(q, w * 1.02, w); return (ink ? path(e, skin, 2 * OW) : '') + path(e, skin, 0); };
const line = (d: string, w = 1.1, o = 1) => path(d, 'none', w, `opacity="${o}"`, '#a893d6');
/** What stands behind a thing the hand holds, and what is in front of it. */
export type HandArt = { back: string; front: string };
/** ang = direction of the fingers in degrees; flip = −1 puts the thumb on the other side; was = the shape it comes from, k
 *  = how far it is on its way (0..1); split = the folded fingers and the thumb are in front; view = the side of the hand. */
export function hand(x: number, y: number, ang: number, kind: HandKind = 'fist', flip = 1, skin = SKIN, o: { was?: HandKind; k?: number; split?: boolean; view?: View } = {}): HandArt {
  const at = (s: string) => (s ? g(s, x, y, ang, 1, flip) : '');
  if (kind === 'wrap')                                          // seen from the front of the thing: only the bent fingers
    return { back: '', front: at([8.6, 2.9, -2.9, -8.4].map((q, i) => soft([[-4, q], [6, q * 1.03], [[12.5, 15, 15.6, 14.4][i], q + 0.6]], FR, skin)).join('')) };
  if (kind === 'under') {                                       // the flat hand carries it from below: the finger tips touch its underside, the thumb lies beside them
    const F: V2[][] = [[[-13, 7.6], [-7, 10], [-1.5, 10.8]], [[-11, 2.8], [-6, 3.6], [0, 3.8]], [[-11, -2.6], [-6, -3], [0, -3.2]], [[-12, -7.6], [-7, -9.4], [-1, -10]]];
    const palm = (ink: number) => g(path(PALMD, skin, ink), -18.5, 0, 0, 0.94);
    return { back: at(soft([[-23, -7], [-16, -14.5], [-7, -17]], TR, skin) + palm(2 * OW) + F.map((z) => soft(z, FR + 0.35, skin)).join('') + palm(0)), front: '' };
  }
  if (kind === 'sticks') {                                      // two sticks along the hand: in the crook of the thumb, on the middle finger; the tips of the thumb and the first finger press them
    const low: V2[][] = [[[3, 8.4], [9.5, 11], [6, 13.2]], [[5, 5], [13.5, 7.6], [9.5, 10.6]], [[6, 0], [14, 5.2], [19, 2.6]]];
    return { back: at(path(PALMD, skin, 2 * OW) + low.map((z) => soft(z, FR, skin)).join('') + path(PALMD, skin, 0)), front: at(soft([[4, -8], [13, -11], [19.5, -3]], FR, skin) + soft([[-7, -4], [2, -6.6], [11.5, -0.6]], TR, skin) + circ(-7, -3, 4.6, skin, 0, 4)) };
  }
  if (kind === 'plate') {                                       // the rim is at 0: the fingers lie close together under it, the thumb short on top of it
    const F: V2[][] = [[[-9, 12], [-3, 14.6], [3.5, 13.6]], [[-8, 9], [0, 11.6], [8, 10.2]], [[-8, 5.6], [2, 8], [11.5, 6.4]], [[-8, 2.4], [2, 4.4], [13, 2.8]]];
    const palm = (ink: number) => path('M-20 -5.6C-15 -8 -10 -7.6 -7 -5C-4.4 -1 -4.6 6 -6 10.6C-7.6 14.4 -12 14 -16 11.4C-20 9 -23 4 -22.4 0C-22 -3 -21.6 -4.6 -20 -5.6Z', skin, ink);
    return { back: at(palm(2 * OW) + F.map((z) => soft(z, FR + 0.25, skin)).join('') + palm(0)), front: at(soft([[-14, -2.4], [-6, -8.2], [3.6, -5]], TR + 0.2, skin) + circ(-14.5, -0.8, 4.6, skin, 0, 3.6)) };
  }
  if (o.split && kind === 'fist') kind = 'hold';                // round a handle: the fingers close over it
  let q = SHAPES[kind as Free];
  if (o.was && o.was in SHAPES && o.k !== undefined && o.k < 1) q = between(SHAPES[o.was as Free], q, o.k);
  const v = o.view ?? q.view, inside = v === 'palm', free = q.fingers.filter((z) => !z.over), over = q.fingers.filter((z) => z.over);
  const thumb = soft(q.thumb, TR, skin), palm = path(PALMD, skin, 2 * OW) + free.map((z) => soft(z.p, FR, skin)).join('') + path(PALMD, skin, 0);
  // inside: the ball of the thumb is one with the palm, a crease goes round it; back: the thumb comes from behind, small knuckles
  const ball = inside ? circ(-7, -6.4, 5.4, skin, 0, 4.4) + (over.length ? '' : line('M1.6 -8.6C-0.4 -3 -4 0.4 -10 1.2') + line('M8.2 5.6C4.4 3.4 2.6 1.4 1.8 -2.2', 0.9, 0.8)) : '';
  const marks = inside ? '' : free.length === 4 && kind !== 'pinch' ? ROOT.map(([a, b]) => line(`M${f(a - 1.2)} ${f(b - 1.5)}Q${f(a + 0.4)} ${f(b)} ${f(a - 1.2)} ${f(b + 1.5)}`, 0.9, 0.7)).join('') : '';
  const folded = over.map((z) => soft(z.p, FR + 0.1, skin)).join('');
  if (!o.split) return { back: '', front: at(inside ? palm + (over.length ? ball + folded + thumb : thumb + ball) : thumb + palm + marks) };
  return kind === 'pinch' ? { back: at(palm), front: at(thumb) } : { back: at(palm), front: at(folded + thumb) };
}

/** The natural length of one arm bone, and how far a bone may be stretched before `reach` is a fault. */
export const BONE = 48, STRETCH = 62;
export const boneFor = (s: V2, t: V2, base = BONE) => Math.max(base, Math.hypot(t[0] - s[0], t[1] - s[1]) / 2 + 2);

export type ArmOut = { sleeve: string; hand: string; /** The hand's part behind what it holds (split). */ palm: string; elbow: V2; wrist: V2; /** Where the forearm ends: the wrist, from the shoulder. */ tip: V2; ang: number; /** The drawn line from the shoulder to the palm. */ line: V2[] };
/** Widths of the sleeve at the shoulder and at the cuff. */
const WS = 23.5, WC = 25.5, CAP = 8, OVER = 2.5;
/** From the shoulder s to the hand at t. bend −1..1: which side the elbow is on; between them the arm turns past the lens. */
export function arm(s: V2, t: V2, coat: string, o: { kind?: HandKind; ang?: number; bend?: number; /** Where the elbow is, from the shoulder: instead of bend. */ elbow?: V2; flip?: number; bone?: number; skin?: string; was?: HandKind; k?: number; split?: boolean; view?: View } = {}): ArmOut {
  const bone = o.bone ?? BONE, to = t, pd = plated(o.kind);
  if (pd) { const a = rad(o.ang ?? (o.kind === 'under' ? -90 : 0)); const l = o.kind === 'under' ? UNDER : PALM; t = [t[0] - l * Math.cos(a), t[1] - l * Math.sin(a)]; }
  const [e0, h] = ik(s, t, bone, bone, o.bend ?? 1), e: V2 = o.elbow ? [s[0] + o.elbow[0], s[1] + o.elbow[1]] : e0;
  const n = Math.hypot(h[0] - e[0], h[1] - e[1]) || 1, u: V2 = [(h[0] - e[0]) / n, (h[1] - e[1]) / n];
  const A = o.ang ?? (o.kind === 'under' ? -90 : deg(Math.atan2(u[1], u[0])));
  let v: V2 = [e[0] - s[0], e[1] - s[1]];
  const m = Math.hypot(...v) || 1;
  v = [v[0] / m, v[1] / m];
  const p: V2 = pd ? to : o.kind === 'wrap' ? [h[0] - 9 * Math.cos(rad(A)), h[1] - 9 * Math.sin(rad(A))] : [h[0] + u[0] * 5, h[1] + u[1] * 5];   // the palm of `wrap` is beside the thing
  const ov = (k?: HandKind) => (k === 'hold' || k === 'cap' ? -5 : k === 'wrap' ? OVER : -6), over = o.was && o.k !== undefined && o.k < 1 ? lerp(ov(o.was), ov(o.kind), o.k) : ov(o.kind);
  const palm: V2 = pd ? h : p, back = Math.min(pd ? 12 : o.kind === 'wrap' ? 12 : 8 - over, n * 0.6), q: V2 = [h[0] - u[0] * back, h[1] - u[1] * back], c: V2 = [q[0] + u[0] * 8, q[1] + u[1] * 8];
  const end: V2 = pd ? [h[0] + u[0] * (o.kind === 'under' ? -5 : 1), h[1] + u[1] * (o.kind === 'under' ? -5 : 1)] : [p[0] + u[0] * over, p[1] + u[1] * over], r = Math.min(13, m * 0.45, n * 0.35), a: V2 = [e[0] - v[0] * r, e[1] - v[1] * r], b: V2 = [e[0] + u[0] * r, e[1] + u[1] * r];
  const P: V2[] = [s];                                         // a soft elbow: the corner is rounded by a short curve
  for (let j = 0; j < 7; j++) { const k = j / 6; P.push([0, 1].map((i) => (1 - k) ** 2 * a[i] + 2 * k * (1 - k) * e[i] + k * k * b[i]) as V2); }
  const N = 8;
  for (let j = 1; j <= N; j++) P.push(lerp(b, q, j / N));
  // the sleeve gets narrower from the elbow to the cuff
  const w = (j: number) => (j < 8 ? WS : WS + ((WC - WS) * (j - 7)) / N), up = pl(P.slice(0, 8)), low = (extra: number, color?: string) => Array.from({ length: N }, (_, j) => path(pl([P[7 + j], P[8 + j]]), 'none', w(8 + j) + extra, '', color)).join('');
  let d = path(up, 'none', WS + 2 * OW) + low(2 * OW) + path(up, 'none', WS, '', coat) + low(0, coat);
  const side = (k: number) => P.map(([x, y], j) => { const a = P[Math.max(0, j - 1)], b = P[Math.min(P.length - 1, j + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, z = (w(j) / 2) * k; return [x - ((b[1] - a[1]) / l) * z, y + ((b[0] - a[0]) / l) * z] as V2; });
  d += path(pl(side(-0.45)), 'none', WC * 0.21, 'opacity=".10"', '#ffffff') + path(pl(side(0.62)), 'none', WC * 0.38, 'opacity=".13"', '#3a0f4a');
  const turn = v[0] * u[1] - v[1] * u[0];
  if (Math.abs(turn) > 0.3) {                                  // folds on the inside of the elbow: the more it is bent, the longer
    const sg = turn > 0 ? 1 : -1, z = clamp((Math.abs(turn) - 0.3) / 0.6);
    let ix = (-(v[1] + u[1]) / 2) * sg, iy = ((v[0] + u[0]) / 2) * sg;
    const k = Math.hypot(ix, iy) || 1, mid = P[4];
    ix /= k; iy /= k;
    for (const [sh, len] of [[-4, 6 + 5 * z], [4.5, 3.5 + 4 * z]]) {
      const x = mid[0] + (u[0] + v[0]) * sh * 0.6 + ix * 10.5, y = mid[1] + (u[1] + v[1]) * sh * 0.6 + iy * 10.5;
      d += path(`M${f(x)} ${f(y)}L${f(x - ix * len + (u[0] + v[0]) * sh * 0.25)} ${f(y - iy * len + (u[1] + v[1]) * sh * 0.25)}`, 'none', 1.5, 'opacity=".55"');
    }
  }
  const H = hand(p[0], p[1], A, o.kind ?? 'fist', o.flip ?? 1, o.skin, o), wrap = o.kind === 'wrap';
  const band = (end: V2, u: V2) => {                            // the ribbed band, set back inside the end of the sleeve
    const x0 = -CAP - 1.5, bl = (WC / 2) * 0.64, at = (x: number, y: number): V2 => [end[0] + u[0] * x - u[1] * y, end[1] + u[1] * x + u[0] * y];
    let z = path(pl([at(x0, -bl), at(x0, bl)]), 'none', 4.6 + 2 * OW * 0.85) + path(pl([at(x0, -bl), at(x0, bl)]), 'none', 4.6, '', shade(coat, 0.93));
    for (const y of [-0.62, -0.2, 0.22, 0.64]) z += path(pl([at(x0 - 1.4, bl * y), at(x0 + 1.4, bl * y)]), 'none', 1, 'opacity=".4"');
    return z;
  };
  const cuff = (deep: number, whole = false, end_: V2 = end, u_: V2 = u) => {
    const end = end_, u = u_;              // the end of the sleeve, `deep` units of it: rounded, over the palm; whole = round at the elbow too
    const r = WC / 2, n: V2 = [-u[1], u[0]], at = (x: number, y: number): V2 => [end[0] + u[0] * x + n[0] * y, end[1] + u[1] * x + n[1] * y];
    let grow = 0;
    const arc = (k: number, x0: number, c: number): V2[] => Array.from({ length: 17 }, (_, i) => { const q = -Math.PI / 2 + (i * Math.PI) / 16; return at(x0 + k * (c + grow) * Math.max(0, Math.cos(q)) ** 0.85, k * (r + grow) * Math.sin(q)); });
    const line = (q: number) => { grow = q; return [at(-CAP - deep, -r - q), ...arc(1, -CAP, CAP), at(-CAP - deep, r + q), ...(whole ? arc(-1, -CAP - deep, r) : [])]; }, edge = line(0);
    const tone = (y: number, w: number, o: string, c: string) => path(pl([at(-CAP - deep - 3, y * r), at(-CAP * 0.9, y * r)]), 'none', w, o, c);
    let z = path(pl(edge) + 'Z', coat, 0) + clip(pl(edge) + 'Z', (whole ? tone(-0.45, r * 0.42, 'opacity=".10"', '#ffffff') : '') + tone(0.62, r * 0.9, 'opacity=".13"', '#3a0f4a')) + path(pl(line(OW / 2)) + (whole ? 'Z' : ''), 'none', OW);
    if (whole) return z;
    return z + band(end, u);
  };
  const k0 = clamp((-(v[0] * u[0] + v[1] * u[1]) - 0.05) / 0.25) * (wrap ? 0 : 1);   // folded back on the upper arm, or toward the lens: the forearm is a shape of its own
  if (k0 > 0) { const len = Math.max(0, (end[0] - e[0]) * u[0] + (end[1] - e[1]) * u[1] - CAP - 9); 
    if (k0 >= 1) d += cuff(len, true);
    else { const o: V2 = [end[0] - u[0] * (CAP + len), end[1] - u[1] * (CAP + len)], q = WS / 2 - 1.5; d += path(pl(Array.from({ length: 13 }, (_, i) => { const z = -Math.PI / 2 + (i * Math.PI) / 12, x = -q * Math.cos(z), y = q * Math.sin(z); return [o[0] + u[0] * x - u[1] * y, o[1] + u[1] * x + u[0] * y] as V2; })), 'none', OW, `opacity="${f(k0)}"`); } }
  // the arm that carries from below goes out of sight behind the thing: the end of its sleeve is seen under the hand, bent the way the hand is
  const ua: V2 = [Math.cos(rad(A)), Math.sin(rad(A))], stub = pl([q, [h[0] - ua[0] * 9, h[1] - ua[1] * 9]]);
  const tipOf = wrap ? '' : cuff(pd ? 1 : Math.min(10, n * 0.3));
  return { sleeve: o.kind === 'under' ? path(stub, 'none', WC + 2 * OW) + d + path(stub, 'none', WC, '', coat) + H.back + cuff(1, false, [h[0] + ua[0] * 4, h[1] + ua[1] * 4], ua) : d + (pd ? H.back : '') + tipOf, hand: H.front ? H.front + (!H.back && !pd && !wrap ? d : '') + (o.kind === 'under' || (H.back && !pd) ? '' : tipOf) : '', palm: pd || !H.back ? '' : H.back + tipOf, elbow: e, wrist: pd ? to : h, tip: [h[0] - s[0], h[1] - s[1]], ang: A, line: [...P, c, palm] };
}
/** Which way the elbow falls: + for bend 1. Down, and out when the hand is held in front of the shoulder. */
export const falls = (s: V2, t: V2, bone: number, sd: number) => {
  const at = (q: number) => { const e = ik(s, t, bone, bone, q)[0]; return e[1] + 0.6 * sd * e[0]; };
  return clamp(at(1) - at(-1), -1e6, 1e6);
};
/** The way of an elbow over the frames. When a hand passes close to its shoulder the elbow would whip round; a real one
 *  comes toward the lens instead: the bones may look up to a fifth shorter there, and the elbow glides. raw = the elbow of
 *  every frame, tip = the wrist (both from the shoulder), side = the signed bend (between −1 and 1 while it turns over). */
export function glideElbow(raw: V2[], tip: V2[], bone: number[], side: number[]): V2[] {
  const N = raw.length, to = (p: V2, c: V2, lo: number, hi: number): V2 => {
    const x = p[0] - c[0], y = p[1] - c[1], l = Math.hypot(x, y), m = clamp(l, lo, hi);
    return l < 1e-6 || m === l ? p : [c[0] + (x / l) * m, c[1] + (y / l) * m];
  };
  let v = raw;
  for (let n = 0; n < 60; n++) v = v.map((p, i) => {
    const a = v[Math.max(0, i - 1)], b = v[Math.min(N - 1, i + 1)];
    let q: V2 = [0, 1].map((k) => (p[k] * 0.5 + (a[k] + b[k]) * 0.25) * 0.93 + raw[i][k] * 0.07) as V2;
    const lo = bone[i] * 0.8 * Math.min(1, Math.abs(side[i]));
    for (let j = 0; j < 3; j++) q = to(to(q, [0, 0], lo, bone[i]), tip[i], lo, bone[i]);
    return q;
  });
  return v.map((p) => p.map((x) => Math.round(x * 20) / 20) as V2);   // far from a change nothing changes: those pictures are kept
}
