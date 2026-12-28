// specs/086: one figure as named layers (legs, body, head, armL, handL, armR, handR), so that several who touch are drawn
// on one card in a declared order. twist 0 = front, 1 = nearly profile; the same drawing walks, stops and hugs, so
// nothing is swapped in the middle of a shot.
import { BONE, HandKind, arm, boneFor, falls } from './arms';
import { V2, circ, clamp, col, f, g, ik, lerp, path, rad, shade, sm, tube, uid } from './draw';
import { Face, Hat, head } from './face';

/** Who somebody is: clothes, hair, what is worn on the face. Add your own in the film's episode/stage/cast.ts. */
export type Who = {
  coat: string; dark: string; leg: string; shoe: string; hair: string; hat: Hat;
  /** jacket, knit, gown (a long shirt), dress, suit. */
  kind: 'jacket' | 'knit' | 'gown' | 'dress' | 'suit';
  hem?: number; scarf?: string; apron?: string; collar?: string; buttons?: number; skin?: string; bare?: boolean;
  tufts?: boolean; bun?: boolean; top?: number; glasses?: boolean; brow?: string; bw?: number; blush?: boolean;
  face?: () => string; under?: () => string;
  /** Size against an adult (a child .74). */
  size?: number;
};
const HEM = { jacket: -78, knit: -61, gown: -44, dress: -20, suit: -56 }, WIDE = { jacket: 43, knit: 47, gown: 48, dress: 56, suit: 40 };

export function scarf(c: string, back = false): string {
  return back ? path('M-34 -198C-22 -186 22 -186 34 -198C40 -190 38 -176 30 -172C12 -165 -12 -165 -30 -172C-38 -176 -40 -190 -34 -198Z', c)
    : path('M18 -190C30 -170 30.00 -150 26.00 -132L40.00 -130C46 -152 44 -176 32 -194Z', c) + path('M-34 -198C-22 -184 22 -184 34 -198C40 -190 38 -178 30 -174C12 -166 -12 -166 -30 -174C-38 -178 -40 -190 -34 -198Z', c)
      + path('M-20 -184Q0 -174 20 -184', 'none', 1.6);
}

/** Front or back of the clothes, with soft shade under the chin, down one side and toward the hem. */
export function torso(w: Who, back = false, sq = 0): string {
  const c = w.coat, d = w.dark, h = w.hem ?? HEM[w.kind], t = -194 - sq, W = WIDE[w.kind], k = uid('b');
  const out = `M-22 ${t}C-38 ${t + 3} -41 ${t + 14} -41 ${t + 28}L${-W} ${h}Q0 ${h + 9} ${W} ${h}L41 ${t + 28}C41 ${t + 14} 38 ${t + 3} 22 ${t}Z`;
  let o = `<clipPath id="${k}"><path d="${out}"/></clipPath>` + path(out, c, 0) + `<g clip-path="url(#${k})">`
    + path(`M20 ${t}L60 ${t}L64 ${h + 20}L26 ${h + 20}Q34 -120 20 ${t}Z`, d, 0) + path(`M-33 ${t + 20}Q-40 -110 ${-W + 9} ${h}`, 'none', 6, 'opacity=".2"', '#ffffff');
  if (w.apron && !back)
    o += path(`M-24 -140L24 -140L34 ${h - 6}Q0 ${h + 4} -34 ${h - 6}Z`, w.apron, 1.8) + path('M-24 -140L-16 -190M24 -140L16 -190', 'none', 5, '', w.apron) + path('M-46 -128L46 -128', 'none', 6, '', w.apron);
  o += '</g>';
  if (back) {
    o += path(`M0 -118L0 ${h + 5}M-34 -124Q0 -116 34 -124`, 'none', 1.8);
    if (w.apron) o += path('M-10 -140L-30 -160M10 -140L30 -160', 'none', 7, '', w.apron) + path('M-46 -130L46 -130', 'none', 8, '', w.apron);
  } else if (w.kind === 'jacket')
    o += path(`M3 ${t + 20}L4 ${h + 4}`, 'none', 1.8) + [-152, -128, -104].slice(0, w.buttons ?? 3).map((y) => circ(-6, y, 3.4, '#7a3f2c', 1.5)).join('')
      + path('M-34 -106L-15 -104L-15 -90Q-24 -85 -34 -92ZM18 -104L37 -106L37 -92Q28 -85 18 -90Z', d, 1.7);
  else if (w.kind === 'knit')
    o += path(`M3 ${t + 20}L4 ${h + 4}`, 'none', 1.8) + [-152, -128, -104].slice(0, w.buttons ?? 3).map((y) => circ(-6, y, 3.4, '#7a3f2c', 1.5)).join('')
      + path(`M${-W + 2} ${h - 11}Q0 ${h - 2} ${W - 2} ${h - 11}`, 'none', 1.5);
  else if (w.kind === 'gown')
    o += path(`M0 ${t + 12}L0 -140`, 'none', 1.8) + circ(0, -160, 2.6, '#ffffff', 1.4) + circ(0, -146, 2.6, '#ffffff', 1.4) + path(`M-20 ${h}L-17 -80M14 ${h + 2}L12 -92`, 'none', 1.6);
  else if (w.kind === 'suit')
    o += path(`M-12 ${t + 6}L0 -128L12 ${t + 6}Z`, '#fdf6e8', 1.8) + path(`M-4 ${t + 12}L4 ${t + 12}L6 -146L0 -134L-6 -146Z`, '#c8503f', 1.6)
      + path(`M-12 ${t + 6}L-19 -160L0 -126L19 -160L12 ${t + 6}M0 -126L0 ${h + 3}`, 'none', 1.8) + circ(-5, -108, 2.8, '#f0b03c', 1.4) + circ(-5, -88, 2.8, '#f0b03c', 1.4);
  else if (!w.apron) o += path(`M-38 ${h}L-32 -66M38 ${h}L33 -70`, 'none', 1.6);
  const D = col('#3a0f4a'), st = (a: number, p: number) => `<stop offset="${a}" stop-color="${D}" stop-opacity="${p}"/>`;
  o += `<linearGradient id="${k}x" gradientUnits="userSpaceOnUse" x1="-46" y1="0" x2="48" y2="0">${st(0, 0.3)}${st(0.22, 0.04)}${st(0.55, 0)}${st(1, 0.36)}</linearGradient>`
    + `<linearGradient id="${k}y" gradientUnits="userSpaceOnUse" x1="0" y1="${t}" x2="0" y2="${h + 6}">${st(0, 0.42)}${st(0.24, 0.05)}${st(0.6, 0)}${st(1, 0.3)}</linearGradient>`
    + `<g clip-path="url(#${k})"><path d="${out}" fill="url(#${k}x)"/><path d="${out}" fill="url(#${k}y)"/>`;
  if (!back) for (const q of [`M-30 ${t + 50}Q-22 ${t + 56} -16 ${t + 55}`, `M31 ${t + 62}Q24 ${t + 69} 17 ${t + 68}`, `M-34 ${h - 9}Q-30 ${h - 18} -31 ${h - 26}`, `M33 ${h - 8}Q30 ${h - 16} 31 ${h - 23}`]) o += path(q, 'none', 1.5, 'opacity=".55"');
  return o + '</g>' + path(out, 'none');
}

/** A foot: x, y (up is negative), turn in degrees, 0..1 how straight the leg above it is. */
export type Foot = [number, number, number] | [number, number, number, number];
const SHOE = 'M-11 -14C-11 -20 10 -20 11 -13C20 -12 27 -8 27 0L-12 0Z', SHOEF = 'M-11 -14C-11 -20 10 -20 11 -13C20 -12 25 -8 25 0L-12 0Z';
function leg(w: Who, hip: V2, ft: Foot, c?: string): string {
  const [x, y, r] = ft, a = rad(r), an: V2 = [x + 13 * Math.sin(a), y - 13 * Math.cos(a)];
  let n = 38;
  if (ft.length > 3) n = lerp(clamp(Math.hypot(an[0] - hip[0], an[1] - hip[1]) / 2 + 0.4, 34, 43), 38, ft[3]!);
  const [k, e] = ik(hip, an, n, n, -1);
  return tube([hip, k, e], 20, c ?? w.leg, !w.bare) + g(path(SHOE, w.shoe) + path('M-12 -4L27 -4', 'none', 1.4), e[0] - 13 * Math.sin(a), e[1] + 13 * Math.cos(a), r);
}

export type Side = 'L' | 'R';
/** Which way the hand is turned: −1 = its back to the lens (it hangs, it holds), 1 = its inside, the thumb toward the head (it is
 *  raised open, or it points). Between the two it turns over: narrower, never a jump. */
const turned = (h: HandAt): number => {
  const of = (k?: HandKind) => (k === 'point' ? 1 : k === 'open' ? 2 * sm((-Math.sin(rad(h.ang ?? 0)) - 0.42) / 0.2) - 1 : -1);
  const v = h.was && h.k !== undefined && h.k < 1 ? lerp(of(h.was), of(h.kind), h.k) : of(h.kind);
  return (v < 0 ? -1 : 1) * Math.max(0.35, Math.abs(v));
};
export type HandAt = { at: V2; kind?: HandKind; ang?: number; bend?: number; flip?: number; /** The shape the fingers come from, and how far they are. */ was?: HandKind; k?: number; /** The thing in the hand is drawn between the fingers and the thumb. */ split?: boolean };
export type Body = {
  sc?: number; twist?: number; d?: number; back?: boolean; feet?: [Foot, Foot]; hands: { L: HandAt; R: HandAt }; face?: Face;
  tilt?: number; hx?: number; hy?: number; sq?: number; lean?: number; drop?: number; bone?: number; sit?: boolean;
  /** The side of each elbow, −1..1, as the smoothing pass chose it. */
  bends?: { L?: number; R?: number };
  /** Where the elbows are, from the shoulders, in units of an adult: instead of bends. */
  elbows?: { L?: V2; R?: V2 };
};
export type Layer = 'legs' | 'body' | 'head' | 'armL' | 'handL' | 'armR' | 'handR';
export type Figure = {
  layers: Record<Layer, string>;
  /** The palm of a split hand: behind what it holds. */
  palms: { L: string; R: string };
  /** Where things are, in the card's units. */
  joints: { head: V2; mouth: V2; shoulderL: V2; shoulderR: V2; elbowL: V2; elbowR: V2; handL: V2; handR: V2; footL: V2; footR: V2; hip: V2 };
  bone: { L: number; R: number }; /** The wrists, from the shoulders. */ tips: { L: V2; R: V2 }; falls: { L: number; R: number }; ang: { L: number; R: number };
};

/** The shoulder goes along with its hand: up when the hand is lifted, a little toward where it reaches. */
const shoulder = (s: V2, t: V2): V2 => {
  const d = Math.hypot(t[0] - s[0], t[1] - s[1]), up = clamp((-105 - t[1]) / 95), far = clamp((d - 70) / 40);
  return [s[0] + ((t[0] - s[0]) / (d || 1)) * 4 * far * up, s[1] - 6 * up];
};
/** The figure in the units of its card; hands are given on the card (after size), as the scene solved them. */
export function figure(w: Who, b: Body): Figure {
  const sc = (b.sc ?? 1) * (w.size ?? 1), tw = b.twist ?? 0, d = b.d ?? 1, drop = b.drop ?? 0, lean = b.lean ?? 0, sq = b.sq ?? 0, back = !!b.back;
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
      o += tube([h, k, an], 20, w.leg, !w.bare) + (back
        ? path(`M${f(an[0] - 11)} ${f(an[1] - 1)}C${f(an[0] - 13)} ${f(an[1] + 16)} ${f(an[0] + 13)} ${f(an[1] + 16)} ${f(an[0] + 11)} ${f(an[1] - 1)}Z`, w.shoe)
        : g(path(SHOEF, w.shoe) + path('M-12 -4L25 -4', 'none', 1.4), an[0], an[1] + 13, 0, (tw > 0.1 ? d : sd) * 0.85, 1));
    }
  const kx = 1 - 0.16 * tw, L = { legs: o } as Record<Layer, string>;
  const neck = w.scarf ? scarf(w.scarf, back) : path('M-24 -196Q0 -182 24 -196L20 -186Q0 -174 -20 -186Z', w.collar ?? '#fdf6e8', 1.8);
  L.body = `<g transform="translate(0 ${f(hip[1])}) rotate(${f(lean)}) translate(0 86)">${g(torso(w, back, sq) + neck, d * 2 * tw, 0, 0, kx, 1)}</g>`;
  const H = R([b.hx ?? 0, -240 - sq + (b.hy ?? 0)]);
  L.head = g(head(w, b.face), H[0], H[1], (b.tilt ?? 0) + lean * 0.5);
  const yw = rad(b.face?.yaw ?? 0), mo: V2 = [41 * Math.sin(yw), 28 + (b.face?.nod ?? 0)], ht = rad((b.tilt ?? 0) + lean * 0.5);
  const m = tw > 0.3 ? d : 1, J: any = { head: H, mouth: [H[0] + mo[0] * Math.cos(ht) - mo[1] * Math.sin(ht), H[1] + mo[0] * Math.sin(ht) + mo[1] * Math.cos(ht)], hip, footL: [m * feet[0][0], feet[0][1]], footR: [m * feet[1][0], feet[1][1]] }, bone: any = {}, fl: any = {}, ang: any = {}, palms: any = {}, tips: any = {};
  for (const [n, sd] of [['L', -1], ['R', 1]] as [Side, number][]) {
    const h = b.hands[n], t: V2 = [h.at[0] / sc, h.at[1] / sc], S = shoulder(R([sd * 33 * kx, -176 - sq]), t);
    bone[n] = boneFor(S, t, b.bone ?? BONE);
    fl[n] = falls(S, t, bone[n], sd);
    const bend = b.bends?.[n] ?? h.bend ?? (fl[n] >= 0 ? 1 : -1);
    const out = arm(S, t, w.coat, { kind: h.kind, ang: h.ang, bend, elbow: b.elbows?.[n], flip: h.flip ?? turned(h) * sd, view: h.kind === 'open' ? (turned(h) > 0 && !b.back ? 'palm' : 'back') : undefined, bone: bone[n], skin: w.skin, was: h.was, k: h.k, split: h.split });
    L[`arm${n}`] = out.sleeve; L[`hand${n}`] = out.hand; palms[n] = out.palm; ang[n] = out.ang; tips[n] = out.tip;
    J[`shoulder${n}`] = S; J[`elbow${n}`] = out.elbow; J[`hand${n}`] = t;
  }
  for (const k of Object.keys(L) as Layer[]) L[k] = `<g transform="scale(${sc.toFixed(4)})">${L[k]}</g>`;
  for (const k of ['L', 'R']) if (palms[k]) palms[k] = `<g transform="scale(${sc.toFixed(4)})">${palms[k]}</g>`;
  for (const k of Object.keys(J)) J[k] = [J[k][0] * sc, J[k][1] * sc];
  return { layers: L, palms, joints: J, bone, tips, falls: fl, ang };
}
