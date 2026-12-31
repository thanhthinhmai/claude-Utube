// specs/092: one figure as named layers, as ../stage/cast.ts, with the hands, sleeves and clothes of this kit. twist 0 = front,
// 1 = nearly profile.
import { BONE, arm, boneFor, falls } from './arm';
import type { HandKind, Shape } from './hand';
import { V2, clamp, f, g, ik, lerp, path, rad, shade, tube } from '../stage/draw';
import type { Face } from '../stage/face';
import { head } from './head';
import { Who, IdleHand, buildOf, idles, torso } from './people';

/** A foot: x, y (up is negative), turn in degrees, 0..1 how straight the leg above it is. */
export type Foot = [number, number, number] | [number, number, number, number];
const SHOE = 'M-11 -14C-11 -20 10 -20 11 -13C20 -12 27 -8 27 0L-12 0Z', SHOEF = 'M-11 -14C-11 -20 10 -20 11 -13C20 -12 25 -8 25 0L-12 0Z';
function leg(w: Who, hip: V2, ft: Foot, c?: string): string {
  const [x, y, r] = ft, a = rad(r), an: V2 = [x + 13 * Math.sin(a), y - 13 * Math.cos(a)];
  let n = 38;
  if (ft.length > 3) n = lerp(clamp(Math.hypot(an[0] - hip[0], an[1] - hip[1]) / 2 + 0.4, 34, 43), 38, ft[3]!);
  const [k, e] = ik(hip, an, n, n, -1);
  return tube([hip, k, e], buildOf(w).leg, c ?? w.leg) + shin(w, k, e) + g(path(SHOE, w.shoe) + path('M-12 -4L27 -4', 'none', 1.4), e[0] - 13 * Math.sin(a), e[1] + 13 * Math.cos(a), r);
}

/** The reflecting band round the shin. */
function shin(w: Who, k: V2, an: V2): string {
  if (!w.bands) return '';
  const l = Math.hypot(an[0] - k[0], an[1] - k[1]) || 1, u: V2 = [(an[0] - k[0]) / l, (an[1] - k[1]) / l], r = buildOf(w).leg / 2 - 0.6, at = (h: number) => { const m: V2 = [k[0] + u[0] * l * 0.5, k[1] + u[1] * l * 0.5], q = (a: number, b: number) => `${f(m[0] + u[0] * a - u[1] * b)} ${f(m[1] + u[1] * a + u[0] * b)}`; return `M${q(-h, -r)}L${q(-h, r)}L${q(h, r)}L${q(h, -r)}Z`; };
  return path(at(4), w.bands, 1.6) + path(at(1.2), '#f4f7fb', 0);
}
export type Side = 'L' | 'R';
export type HandAt = { at: V2; kind?: HandKind; ang?: number; bend?: number; /** The fingers as numbers, when they are on their way from one kind to another. */ shape?: Shape; /** The thing in the hand is drawn between the fingers and the palm. */ split?: boolean };
export type Body = {
  sc?: number; twist?: number; d?: number; back?: boolean; feet?: [Foot, Foot]; hands: { L: HandAt; R: HandAt }; face?: Face;
  tilt?: number; hx?: number; hy?: number; sq?: number; lean?: number; drop?: number; bone?: number; sit?: boolean;
  go?: Go;
  /** The side of each elbow, −1..1, as the smoothing pass chose it. */
  bends?: { L?: number; R?: number };
  /** Where the elbows are, from the shoulders, in units of an adult: instead of bends. */
  elbows?: { L?: V2; R?: V2 };
};
/** What the body does because its hands are busy: worked out over the frames by the solver. */
export type Go = { lean: number; sq: number; tilt: number; hx: number; sh: { L: V2; R: V2 } };
export type Layer = 'legs' | 'body' | 'head' | 'armL' | 'handL' | 'armR' | 'handR';
export type Figure = {
  layers: Record<Layer, string>;
  /** The palm of a split hand: behind what it holds. */
  palms: { L: string; R: string };
  /** Where things are, in the card's units. */
  joints: { head: V2; mouth: V2; shoulderL: V2; shoulderR: V2; elbowL: V2; elbowR: V2; handL: V2; handR: V2; footL: V2; footR: V2; hip: V2 };
  bone: { L: number; R: number }; /** The wrists, from the shoulders. */ tips: { L: V2; R: V2 }; falls: { L: number; R: number }; ang: { L: number; R: number }; /** The ends of the fingers from the palm: first, middle, little, thumb. */ fingers: { L: V2[]; R: V2[] };
};

/** How far the body is seen from its side, 0..1: the chest is narrow, the near arm lies over it and the far one behind it. */
export const sideOf = (tw: number, back = false) => { const k = back ? 0 : clamp((tw - 0.48) / 0.5); return k * k * (3 - 2 * k); };
const narrow = (tw: number, sv: number) => 1 - 0.16 * tw - 0.11 * sv;
/** Where a shoulder is across the body. The far arm is the one on the side the body faces. */
export const shoulderX = (w: Who, sd: number, tw: number, d: number, sv: number) => { const B = buildOf(w), k = narrow(tw, sv); return lerp(sd * B.arm * k, (sd === d ? 0.5 : -0.36) * d * B.sh * k, sv); };
/** Hands that do nothing, for a body turned by tw: seen from the side both arms hang by the body, not out to its two sides. */
export const resting = (w: Who, tw: number, d: number, back = false): { L: IdleHand; R: IdleHand } => {
  const own = idles(w), sv = sideOf(tw, back), hung = idles({ ...w, idle: 'hang' });
  if (!sv) return own;
  const at = (n: Side, sd: number): IdleHand => {
    const o = own[n], to: V2 = w.idle === 'front' ? [o.at[0] + d * 20, o.at[1]] : [shoulderX(w, sd, tw, d, sv) + d * 3, hung[n].at[1]];
    return { ...(sv > 0.5 && w.idle !== 'front' ? { ...hung[n], kind: 'rest' as HandKind } : o), at: [lerp(o.at[0], to[0], sv), lerp(o.at[1], to[1], sv)] };
  };
  return { L: at('L', -1), R: at('R', 1) };
};
/** The shoulder goes along with its hand: up when the hand is lifted, a little toward where it reaches. */
const shoulder = (s: V2, t: V2): V2 => {
  const d = Math.hypot(t[0] - s[0], t[1] - s[1]), up = clamp((-105 - t[1]) / 95), far = clamp((d - 70) / 40);
  return [s[0] + ((t[0] - s[0]) / (d || 1)) * 4 * far * up, s[1] - 6 * up];
};
/** The figure in the units of its card; hands are given on the card (after size), as the scene solved them. */
export function figure(w: Who, b: Body): Figure {
  const sc = (b.sc ?? 1) * (w.size ?? 1), tw = b.twist ?? 0, d = b.d ?? 1, drop = b.drop ?? 0, lean = (b.lean ?? 0) + (b.go?.lean ?? 0), sq = (b.sq ?? 0) + (b.go?.sq ?? 0), B = buildOf(w), back = !!b.back;
  const hip: V2 = [0, -86 + drop], a = rad(lean);
  const R = (p: V2): V2 => [hip[0] + p[0] * Math.cos(a) - (p[1] + 86) * Math.sin(a), hip[1] + p[0] * Math.sin(a) + (p[1] + 86) * Math.cos(a)];
  const q_ = tw > 0.3 ? d : 1, st = 15 * q_ * (1 - 0.3 * tw);  // turned the other way the legs must not cross
  const feet: [Foot, Foot] = b.feet ?? [[-st, 0, 0], [st, 0, 0]];
  let o = '';
  if (tw > 0.3)
    o = ([[5, feet[1], true], [-5, feet[0], false]] as [number, Foot, boolean][]).map(([q, ft, far]) => g(leg(w, [d * q, hip[1]], ft, far ? shade(w.leg, 0.88) : undefined), 0, 0, 0, d, 1)).join('');
  else
    for (const [sd, ft] of [[-1, feet[0]], [1, feet[1]]] as [number, Foot][]) {
      const h: V2 = [sd * 14, -84 + drop], n = clamp(Math.hypot(ft[0] - h[0], ft[1] - 13 - h[1]) / 2 + 0.35, b.sit ? 20 : 34, 43);
      const [k, an] = ik(h, [ft[0], ft[1] - 13], n, n, sd < 0 ? 1 : -1);
      o += tube([h, k, an], buildOf(w).leg, w.leg) + shin(w, k, an) + (back
        ? path(`M${f(an[0] - 11)} ${f(an[1] - 1)}C${f(an[0] - 13)} ${f(an[1] + 16)} ${f(an[0] + 13)} ${f(an[1] + 16)} ${f(an[0] + 11)} ${f(an[1] - 1)}Z`, w.shoe)
        : g(path(SHOEF, w.shoe) + path('M-12 -4L25 -4', 'none', 1.4), an[0], an[1] + 13, 0, (tw > 0.1 ? d : sd) * 0.85, 1));
    }
  const sv = sideOf(tw, back), kx = narrow(tw, sv), L = { legs: o } as Record<Layer, string>;
  const neck = path('M-13 -200L-13 -190Q0 -182 13 -190L13 -200Z', w.skin ?? '#ded2f4', 1.6);
  L.body = `<g transform="translate(0 ${f(hip[1])}) rotate(${f(lean)}) translate(0 86)">${g(neck + torso(w, back, sq, d * tw, sv), d * 2 * tw, 0, 0, kx, 1)}</g>`;
  const H = R([(b.hx ?? 0) + (b.go?.hx ?? 0), -240 - sq + (b.hy ?? 0)]);
  L.head = g(head(w, b.face), H[0], H[1], (b.tilt ?? 0) + (b.go?.tilt ?? 0) + lean * 0.5);
  const yw = rad(b.face?.yaw ?? 0), mo: V2 = [41 * Math.sin(yw), 28 + (b.face?.nod ?? 0)], ht = rad((b.tilt ?? 0) + (b.go?.tilt ?? 0) + lean * 0.5);
  const m = tw > 0.3 ? d : 1, J: any = { head: H, mouth: [H[0] + mo[0] * Math.cos(ht) - mo[1] * Math.sin(ht), H[1] + mo[0] * Math.sin(ht) + mo[1] * Math.cos(ht)], hip, footL: [m * feet[0][0], feet[0][1]], footR: [m * feet[1][0], feet[1][1]] }, bone: any = {}, fl: any = {}, ang: any = {}, palms: any = {}, tips: any = {}, fingers: any = {};
  for (const [n, sd] of [['L', -1], ['R', 1]] as [Side, number][]) {
    const h = b.hands[n], t: V2 = [h.at[0] / sc, h.at[1] / sc], S0 = R([shoulderX(w, sd, tw, d, sv), -177 - sq]), S1 = shoulder(S0, t), go = b.go?.sh[n] ?? [0, 0], S: V2 = [S1[0] + go[0], S1[1] + go[1]];
    bone[n] = boneFor(S, t, b.bone ?? BONE);
    fl[n] = falls(S, t, bone[n], sv > 0.5 ? -d : sd);   // from the side both elbows are behind
    const bend = b.bends?.[n] ?? h.bend ?? (fl[n] >= 0 ? 1 : -1);
    const out = arm(S, t, { coat: w.coat, sleeve: w.sleeve, patch: w.patch, wide: B.wide, skin: w.glove ?? w.skin, bands: w.bands, cuff: w.cuff, watch: n === 'L' ? w.watch : undefined }, { kind: h.kind, shape: h.shape, ang: h.ang, bend, elbow: b.elbows?.[n], side: -sd, bone: bone[n], split: h.split });
    L[`arm${n}`] = out.sleeve; L[`hand${n}`] = out.hand; palms[n] = out.palm; ang[n] = out.ang; tips[n] = out.tip; fingers[n] = out.tips;
    J[`shoulder${n}`] = S; J[`elbow${n}`] = out.elbow; J[`hand${n}`] = t;
  }
  for (const k of Object.keys(L) as Layer[]) L[k] = `<g transform="scale(${sc.toFixed(4)})">${L[k]}</g>`;
  for (const k of ['L', 'R']) if (palms[k]) palms[k] = `<g transform="scale(${sc.toFixed(4)})">${palms[k]}</g>`;
  for (const k of Object.keys(J)) J[k] = [J[k][0] * sc, J[k][1] * sc];
  return { layers: L, palms, joints: J, bone, tips, falls: fl, ang, fingers };
}
