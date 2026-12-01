import React from 'react';
import { Hero, Look, Pose, basePose, LEG_LEN } from './rig';
import { clamp, easeOut, backOut, rnd } from './anim';
import { FONT } from './fonts';

// The glossy-ink cast and the long-form story furniture (added for "snowed-in"): dark shiny heads with white eyes,
// hoodies in flat colours, dark trousers, white shoes; crowds of them; pink callout labels with a leader line;
// white speech bubbles; a small DAY chip. Our own cast: a teal-hoodie hero, never another channel's characters.

const shade = (hex: string, k: number) => {
  const n = parseInt(hex.slice(1), 16);
  const f = (v: number) => Math.max(0, Math.min(255, Math.round(v * k)));
  return `#${[(n >> 16) & 255, (n >> 8) & 255, n & 255].map((v) => f(v).toString(16).padStart(2, '0')).join('')}`;
};

export type InkOpts = { jacket: string; hair?: string; hairdo?: Look['hairdo']; hat?: Look['hat']; hatC?: string; leg?: string; extra?: Look['extra']; strings?: string; skin?: string };
export const inkLook = (o: InkOpts): Look => {
  const skin = o.skin ?? '#211F2A';
  return {
    skin, skinShade: shade(skin, 0.7), hand: skin, jacket: o.jacket, jacketShade: shade(o.jacket, 0.82), accent: shade(o.jacket, 0.7),
    limb: skin, line: '#121019', shoe: '#F4F1EA', face: '#F6EFE3', hair: o.hair ?? '#6A4A30',
    sclera: true, gloss: true, sleeve: o.jacket, leg: o.leg ?? '#2C3048', strings: o.strings ?? (o.extra === 'suit' ? undefined : '#F4F1EA'),
    hairdo: o.hairdo ?? 'none', hat: o.hat ?? 'none', hatC: o.hatC, extra: o.extra,
  };
};

/** The cast of "snowed-in". */
export const INK = {
  hero: inkLook({ jacket: '#2FA8A0', hairdo: 'none' }),
  theo: inkLook({ jacket: '#8A5CC4', hairdo: 'puff', hair: '#4A3020' }),
  pruitt: inkLook({ jacket: '#4A5674', hat: 'cap', hatC: '#2E3448', leg: '#3A4256', strings: '#4A5674' }),
  hartley: inkLook({ jacket: '#3A3F4E', extra: 'suit', hair: '#9A9AA6', leg: '#2A2E3A' }),
  okafor: inkLook({ jacket: '#3F8A5A', hairdo: 'bob', hair: '#2A1C18', strings: '#3F8A5A' }),
};

const KID_JACKETS = ['#D9534F', '#E8833A', '#3E7CC4', '#5AB0D6', '#4CAF6A', '#8A5CC4', '#C94F7C', '#E2B13C', '#6E7B8E', '#2E8C7A', '#B5533C', '#4A63A8'];
const KID_HAIR = ['#6A4A30', '#4A3020', '#8A5A36', '#2A1C18', '#A0703E'];
const KID_DO: Look['hairdo'][] = ['none', 'puff', 'buns', 'bob', 'flat', 'none', 'puff'];
/** A random kid of the crowd, the same for the same seed. */
export const kidLook = (seed: number): Look => {
  const r = (k: number) => rnd(seed, k);
  const hat = r(4) < 0.18 ? (r(5) < 0.5 ? 'beanie' : 'cap') : 'none';
  return inkLook({
    jacket: KID_JACKETS[Math.floor(r(1) * KID_JACKETS.length)], hair: KID_HAIR[Math.floor(r(2) * KID_HAIR.length)],
    hairdo: KID_DO[Math.floor(r(3) * KID_DO.length)], hat, hatC: KID_JACKETS[Math.floor(r(6) * KID_JACKETS.length)],
  });
};

/** A standing person: feet at (x, y), height scale s. Extra pose fields override. */
export const standAt = (x: number, y: number, s: number, p: Partial<Pose> = {}): Pose => ({ ...basePose, x, y: y - LEG_LEN * s, scale: s, ...p });

export type CrowdRow = { y: number; s: number; x0: number; x1: number; n: number; back?: boolean; yaw?: number };
/** Rows of kids, far rows first. `look` per person is random by seed; they breathe, glance and blink on their own.
 *  `calm` stops the random gestures (they only breathe, sway and glance).
 *  `react` (0..1) throws their arms up and makes them shocked (a scream); `sleep` shuts their eyes and lays them flat. */
export const Crowd: React.FC<{ rows: CrowdRow[]; t: number; seed?: number; react?: number; expr?: Pose['expr']; reactExpr?: Pose['expr']; sleep?: boolean; shiver?: number; calm?: boolean; skip?: (x: number, row: number) => boolean }> = ({ rows, t, seed = 1, react = 0, expr = 'neutral', reactExpr = 'shock', sleep = false, shiver = 0, calm = false, skip }) => {
  const sorted = rows.map((r, i) => ({ ...r, i })).sort((a, b) => a.y - b.y);
  return (
    <g>
      {sorted.map((row) =>
        Array.from({ length: row.n }).map((_, k) => {
          const id = seed * 1000 + row.i * 100 + k;
          const jx = (rnd(id, 7) - 0.5) * ((row.x1 - row.x0) / Math.max(1, row.n)) * 0.6;
          const x = row.n === 1 ? (row.x0 + row.x1) / 2 : row.x0 + ((row.x1 - row.x0) * k) / (row.n - 1) + jx;
          if (skip && skip(x, row.i)) return null;
          const s = row.s * (0.88 + 0.22 * rnd(id, 8));
          const ph = rnd(id, 9) * 40;
          const rr = clamp(react * 1.2 - rnd(id, 10) * 0.2);
          const blink = sleep ? 1 : (t + ph * 3) % 97 < 4 ? 1 : 0;
          const hop = rr > 0.4 ? Math.abs(Math.sin((t + ph) / 3)) * 18 * s * rr : 0;
          const sh = shiver ? Math.sin(t * 2.6 + ph) * 5 * shiver : 0;
          // a little life of their own: weight shifts, a nod, and now and then a gesture (point, wave, talk, turn)
          const slot = Math.floor((t + ph * 5) / 46);
          const g = calm || sleep || shiver || rr > 0.2 ? -1 : rnd(id + slot * 7, 12) < 0.45 ? Math.floor(rnd(id + slot * 7, 13) * 4) : -1;
          const env = Math.sin(clamp(((t + ph * 5) % 46) / 30) * Math.PI);
          const gR = g === 0 ? { a: 12 + 80 * env, b: -6 } : g === 1 ? { a: 12 + 140 * env + Math.sin(t / 2) * 14 * env, b: -6 + 20 * env } : g === 2 ? { a: 12 + 30 * env, b: -6 + (70 + Math.sin(t / 2.5) * 20) * env } : null;
          const sway = Math.sin((t + ph) / 19) * 4 * s;
          const pose = standAt(x + sh * s * 3 + sway, row.y - hop, s, {
            yaw: (row.yaw ?? (rnd(id, 11) - 0.5) * 0.5) + (g === 3 ? (rnd(id, 14) - 0.5) * 1.4 * env : 0), look: Math.sin((t + ph) / 23) * 0.6, headTilt: Math.sin((t + ph) / 17) * 6,
            tilt: Math.sin((t + ph) / 19) * 3, squash: Math.max(0, Math.sin((t + ph) / 9)) * 0.03,
            handR: g === 0 ? 'point' : 'open',
            armL: { a: 12 + 140 * rr + Math.sin((t + ph) / 2) * 14 * rr, b: -6 + 10 * rr }, armR: gR ?? { a: 12 + 145 * rr + Math.cos((t + ph) / 2) * 14 * rr, b: -6 + 10 * rr },
            expr: rr > 0.4 ? reactExpr : sleep ? 'tired' : expr, blink, back: row.back ? 1 : 0,
            ...(sleep ? { headTilt: 14 + Math.sin((t + ph) / 30) * 2, armL: { a: 20, b: 40 }, armR: { a: 20, b: 40 } } : {}),
            ...(shiver ? { armL: { a: 30, b: 110 }, armR: { a: 30, b: 110 }, expr: 'worried' as const } : {}),
          });
          return <Hero key={id} look={kidLook(id)} pose={pose} shadow={0.5} rimId="soft" />;
        }),
      )}
    </g>
  );
};

/** A pink callout: a dark tag with a pink border at (x, y) and a leader line to the thing (tx, ty). Pops in at t=0. */
export const Callout: React.FC<{ x: number; y: number; tx: number; ty: number; t: number; text: string; size?: number }> = ({ x, y, tx, ty, t, text, size = 34 }) => {
  if (t < 0) return null;
  const line = easeOut(clamp(t / 6));
  const pop = backOut(clamp((t - 4) / 6));
  const w = text.length * size * 0.62 + 40;
  const h = size * 1.5;
  return (
    <g>
      <path d={`M ${tx} ${ty} L ${tx + (x - tx) * line} ${ty + (y - ty) * line}`} stroke="#FF6FA8" strokeWidth={4} />
      <circle cx={tx} cy={ty} r={7} fill="#FF6FA8" />
      <g transform={`translate(${x} ${y}) scale(${pop})`}>
        <rect x={-w / 2} y={-h / 2} width={w} height={h} rx={10} fill="#2A1A2E" stroke="#FF6FA8" strokeWidth={4} />
        <text x={0} y={size * 0.36} textAnchor="middle" fontFamily={FONT.ui} fontSize={size} fill="#FFF4F8" letterSpacing={2}>{text}</text>
      </g>
    </g>
  );
};

/** A white speech bubble at (x, y) with its tail pointing to (tx, ty), held from t=0; text pops in. */
export const Bubble: React.FC<{ x: number; y: number; tx: number; ty: number; t: number; text: string; size?: number }> = ({ x, y, tx, ty, t, text, size = 46 }) => {
  if (t < 0) return null;
  const pop = backOut(clamp(t / 6));
  const w = text.length * size * 0.56 + 70;
  const h = size * 1.8;
  const bx = tx - x;
  const by = ty - y;
  return (
    <g transform={`translate(${x} ${y}) scale(${pop})`}>
      <path d={`M ${-24 + Math.sign(bx) * 10} ${h / 2 - 4} L ${bx * 0.6} ${by * 0.6} L ${24 + Math.sign(bx) * 10} ${h / 2 - 4} Z`} fill="#FFFFFF" stroke="#121019" strokeWidth={4} strokeLinejoin="round" />
      <rect x={-w / 2} y={-h / 2} width={w} height={h} rx={h / 2.6} fill="#FFFFFF" stroke="#121019" strokeWidth={4} />
      <rect x={-34} y={h / 2 - 8} width={68} height={10} fill="#FFFFFF" />
      <text x={0} y={size * 0.36} textAnchor="middle" fontFamily={FONT.title} fontWeight={800} fontSize={size} fill="#121019">{text}</text>
    </g>
  );
};

/** The DAY chip in the top-left corner. */
export const DayChip: React.FC<{ t: number; text: string }> = ({ t, text }) => (
  <g opacity={clamp(t / 4)} transform="translate(56 52)">
    <rect x={0} y={0} width={text.length * 22 + 40} height={52} rx={10} fill="#1E1A24" opacity={0.85} />
    <rect x={0} y={0} width={text.length * 22 + 40} height={52} rx={10} fill="none" stroke="#E9C46A" strokeWidth={3} />
    <text x={20} y={36} fontFamily={FONT.ui} fontSize={30} fill="#F6EFE3" letterSpacing={3}>{text}</text>
  </g>
);
