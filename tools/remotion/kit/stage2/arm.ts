// specs/092: an arm of two sleeves, each a soft tube with its own outline: the forearm lies over the upper arm, so the
// elbow has a corner. The bones, their lengths and the way the elbow falls are those of ../stage/arms.ts.
import { BONE, STRETCH, boneFor, falls, glideElbow } from '../stage/arms';
import { INK, OW, V2, clamp, clip, deg, f, ik, lerp, path, pl, rad, shade } from '../stage/draw';
import { HandKind, SHAPES, Shape, hand, hull } from './hand';
export { BONE, STRETCH, boneFor, falls, glideElbow };

/** The end of a sleeve: rib (a knitted band), shirt (a stiff white cuff under the coat), roll (turned up, the arm bare). */
export type Sleeve = 'rib' | 'shirt' | 'roll';
export type Cloth = { coat: string; sleeve?: Sleeve; patch?: string; bands?: string; wide?: number; skin?: string; cuff?: string; watch?: string };
export type ArmOut = { sleeve: string; hand: string; palm: string; elbow: V2; wrist: V2; tip: V2; ang: number; line: V2[]; tips: V2[] };
const PALM = 17, UNDER = 24, plated = (k?: HandKind) => k === 'plate' || k === 'under';

export function arm(s: V2, t: V2, w: Cloth, o: { kind?: HandKind; shape?: Shape; ang?: number; bend?: number; elbow?: V2; side?: number; bone?: number; split?: boolean } = {}): ArmOut {
  const kind = o.kind ?? 'fist', bone = o.bone ?? BONE, to = t, pd = plated(kind), W = w.wide ?? 23;
  if (pd) { const a = rad(o.ang ?? (kind === 'under' ? -90 : 0)), l = kind === 'under' ? UNDER : PALM; t = [t[0] - l * Math.cos(a), t[1] - l * Math.sin(a)]; }
  const [e0, h] = ik(s, t, bone, bone, o.bend ?? 1), e: V2 = o.elbow ? [s[0] + o.elbow[0], s[1] + o.elbow[1]] : e0;
  const unit = (a: V2, b: V2): [V2, number] => { const n = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [[(b[0] - a[0]) / n, (b[1] - a[1]) / n], n]; };
  const [u, n] = unit(e, h), [v] = unit(s, e), A = o.ang ?? (kind === 'under' ? -90 : deg(Math.atan2(u[1], u[0]))), ua: V2 = [Math.cos(rad(A)), Math.sin(rad(A))];
  const p: V2 = pd ? to : [h[0] + u[0] * 4, h[1] + u[1] * 4], at = (q: V2, x: number, y: number): V2 => [q[0] + u[0] * x - u[1] * y, q[1] + u[1] * x + u[0] * y];
  // ---- the upper arm
  const tube = (cs: [number, number, number][], c: string, d: V2, extra = '') => {                      // its light comes from the upper left, whatever its way
    const N: V2 = [-d[1], d[0]], m = N[0] + N[1] > 0 ? 1 : -1, off = (k: number) => cs.map(([x, y, r]) => [x + N[0] * m * r * k, y + N[1] * m * r * k] as V2), body = hull(cs);
    return path(hull(cs, OW), INK, 0) + path(body, c, 0) + clip(body, path(pl(off(0.86)), 'none', cs[0][2] * 0.75, 'opacity=".2"', '#2a0a48') + path(pl(off(-0.42)), 'none', cs[0][2] * 0.3, 'opacity=".2"', '#ffffff') + extra);
  };
  const r = W / 2, fold = (a: V2, b: V2, c: V2, o_ = 0.6) => path(`M${f(a[0])} ${f(a[1])}Q${f(b[0])} ${f(b[1])} ${f(c[0])} ${f(c[1])}`, 'none', 1.5, `opacity="${o_}"`);
  const turn = v[0] * u[1] - v[1] * u[0], sg = turn > 0 ? 1 : -1, bent = clamp((Math.abs(turn) - 0.15) / 0.6), nv: V2 = [-v[1] * sg, v[0] * sg];
  const by = (q: V2, x: number, y: number): V2 => [q[0] + v[0] * x + nv[0] * y, q[1] + v[1] * x + nv[1] * y];
  let up = '';
  if (bent > 0.05) up = fold(by(e, -13, r), by(e, -12, r - 5 * bent), by(e, -16, r - 10 * bent), 0.55 * bent);
  up += fold(by(s, 12, -r), by(s, 15, -r + 5), by(s, 13, -r + 9), 0.4);
  const strip = (a: V2, dir: V2) => { const q = (z: number): V2 => [a[0] - dir[1] * z, a[1] + dir[0] * z], l = pl([q(-r - 3), q(r + 3)]); return path(l, 'none', 10) + path(l, 'none', 7.2, '', w.bands) + path(l, 'none', 2.4, '', '#f4f7fb'); };
  if (w.bands) up += strip([s[0] + v[0] * bone * 0.56, s[1] + v[1] * bone * 0.56], v);
  let d = tube([[s[0], s[1], r], [e[0] + v[0], e[1] + v[1], r - 0.6]], w.coat, v, up);
  // ---- the forearm, over it
  const sl = w.sleeve ?? 'rib', bare = sl === 'roll', wrist = bare ? Math.min(n * 0.42, 20) : Math.max(6, n - (pd ? 4 : 13)), rc = r - 2.2, end = at(e, wrist, 0), skin = w.skin ?? '#f7f2fd';
  let arm2 = '';
  if (bare) arm2 += tube([[...at(e, 6, 0), 7.2], [...at(e, n - 3, 0), 6.4]], w.skin ?? '#ece4fa', u);
  const N2: V2 = [-u[1] * sg, u[0] * sg], fo = (x: number, y: number): V2 => [e[0] + u[0] * x + N2[0] * y, e[1] + u[1] * x + N2[1] * y];
  let low = '';
  if (bent > 0.05) low += fold(fo(9, r), fo(9, r - 5 * bent), fo(13, r - 11 * bent), 0.6 * bent) + fold(fo(15, r), fo(16, r - 4 * bent), fo(19, r - 7 * bent), 0.45 * bent);
  if (wrist > 20) low += fold(fo(wrist - 5, -rc), fo(wrist - 9, -rc + 5), fo(wrist - 8, -rc + 9), 0.45);
  if (w.bands && !bare) low += strip(at(e, Math.min(wrist, bone) * 0.62, 0), u);
  if (w.patch) low += `<ellipse cx="${f(fo(1, -r * 0.25)[0])}" cy="${f(fo(1, -r * 0.25)[1])}" rx="6" ry="7.5" fill="${w.patch}" stroke="${INK}" stroke-width="1.5"/>`;
  arm2 += tube([[e[0], e[1], r - 0.3], [...end, rc]], w.coat, u, low);
  // ---- the band at its end: a piece of its own, wider than the wrist
  const slab = (x0: number, x1: number, y: number, c: string, rr = 2.2) => { const q = [at(e, x0, -y + rr), at(e, x0, y - rr), at(e, x1, y - rr), at(e, x1, -y + rr)].map((k) => [k[0], k[1], rr] as [number, number, number]); return path(hull(q, OW * 0.9), INK, 0) + path(hull(q), c, 0); };
  const rib = (x0: number, x1: number, y: number, k: number[]) => k.map((q) => path(pl([at(e, x0 + 0.6, y * q), at(e, x1 - 0.6, y * q)]), 'none', 1, 'opacity=".5"')).join('');
  const x1 = wrist + rc * 0.62, dark = w.cuff ?? shade(w.coat, 0.84);
  let band = '';
  if (sl === 'rib') band = slab(x1 - 2, x1 + 5, rc - 0.6, dark) + rib(x1 - 2, x1 + 5, rc, [-0.6, -0.2, 0.2, 0.6]);
  else if (sl === 'shirt') band = slab(x1 - 1, x1 + 5.5, rc - 2.6, w.cuff ?? '#fdf8ee');
  else band = slab(wrist + 1, wrist + 9, rc + 1.4, dark) + rib(wrist + 1, wrist + 9, rc, [0.5]);
  const stub = tube([[...at(e, Math.min(n - 6, x1), 0), 5.6], [h[0] - ua[0] * 3, h[1] - ua[1] * 3, 5.4]], skin === '#f7f2fd' ? '#ece4fa' : skin, u);
  const watch = w.watch ? path(pl([at(e, x1 + 6.2, -6.6), at(e, x1 + 6.2, 6.6)]), 'none', 5.4) + path(pl([at(e, x1 + 6.2, -6.2), at(e, x1 + 6.2, 6.2)]), 'none', 2.6, '', w.watch) + `<circle cx="${f(at(e, x1 + 6.2, 0)[0])}" cy="${f(at(e, x1 + 6.2, 0)[1])}" r="4.6" fill="#fff7dc" stroke="${INK}" stroke-width="1.6"/>` : '';
  const H = hand(p[0], p[1], A, o.shape ?? SHAPES[kind], o.side ?? 1, w.skin, { split: o.split || pd, only: kind === 'wrap' ? 'fingers' : undefined });
  const split = o.split || pd, wrap = kind === 'wrap', tie = stub + watch;   // wrap: the whole arm is behind the thing, only the fingers come round it
  return { sleeve: d + arm2 + (wrap ? tie + band : ''), hand: split || wrap ? H.front : tie + band + H.front, palm: split ? tie + H.back + band : '',
    elbow: e, wrist: pd ? to : h, tip: [h[0] - s[0], h[1] - s[1]], ang: A, line: [s, e, p], tips: H.tips };
}
