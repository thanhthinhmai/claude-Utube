/**
 * specs/074: grown-up builds, tops and a bald head for the rig.
 *
 * The rig was a twelve-year-old: adults were the same body scaled up, so their heads came out bigger than the kids'.
 * Here a look can say `build: 'adult' | 'elder'` (the head shrinks about the neck, the shoulders widen, an elder's head
 * sits a little forward), `top: 'sweater' | 'cardigan' | 'dress'` (no hoodie strings) and `bald: true` (grey hair
 * round the sides and the back only). Draw an adult at about 1.4× a kid's scale: with the smaller head, the head comes
 * out the kids' size and the body a third taller.
 *
 * rig.tsx calls `buildParts` from lines ending in `// build` or `{/* build *\/}`. A look without these fields gets
 * `null`, so it draws exactly as before; films not using them hash rig.tsx without those lines (film.py).
 * No runtime import from rig.tsx (it imports this file): the few numbers it needs are repeated here.
 */
import React from 'react';
import type { Look, Pose } from './rig';

type P = { x: number; y: number };
type J = { armL: { root: P; mid: P; end: P }; armR: { root: P; mid: P; end: P }; legL: { root: P; mid: P; end: P }; legR: { root: P; mid: P; end: P } };

const NECK_Y = -114; // the bottom of the head circle (rig HEAD.y + HEAD.r)
const HEAD_Y = -176;
const HEAD_R = 62;
const HEAD_K = { kid: 1, adult: 0.7, elder: 0.72 } as const; // at 1.4× a kid's scale the head comes out the kids' size

export type Build = keyof typeof HEAD_K;
export type Top = 'hoodie' | 'sweater' | 'cardigan' | 'dress';

/** True when a look uses anything of this file (and so draws differently from the old rig). */
export const usesBuild = (L: Look) => !!(L.build && L.build !== 'kid') || !!(L.top && L.top !== 'hoodie') || !!L.bald;

export const headK = (L: Look) => HEAD_K[(L.build as Build) ?? 'kid'] ?? 1;

/** An elder's head sits a little forward of the shoulders, toward where they face. */
const elderNudge = (pose: Pose, L: Look): P => (L.build === 'elder' ? { x: 7 * pose.facing * (1 - 0.5 * Math.min(1, Math.abs(pose.yaw))), y: 5 } : { x: 0, y: 0 });

/** A grown-up version of a look: the build, a top (a hoodie keeps its strings, any other top drops them). */
export const adult = (look: Look, top: Top = 'hoodie', extra: Partial<Look> = {}): Look => ({
  ...look,
  build: 'adult',
  top,
  strings: top === 'hoodie' ? look.strings : undefined,
  ...extra,
});

/** An elder: like adult, bald by default (grey round the sides; no hairdo on top). */
export const elder = (look: Look, top: Top = 'cardigan', extra: Partial<Look> = {}): Look => ({
  ...adult(look, top),
  build: 'elder',
  bald: true,
  hairdo: 'none',
  ...extra,
});

/** The head's centre in world space for a pose drawn with this look (use it for hats, sweat, things on the head). */
export const headAt = (pose: Pose, L: Look): P => {
  const k = headK(L);
  const n = elderNudge(pose, L);
  const local = { x: n.x, y: NECK_Y + (HEAD_Y - NECK_Y) * k + n.y };
  const r = (pose.tilt * Math.PI) / 180;
  const t = { x: local.x * Math.cos(r) - local.y * Math.sin(r), y: local.x * Math.sin(r) + local.y * Math.cos(r) };
  const s = (pose.spin * Math.PI) / 180;
  const dx = t.x, dy = t.y + 90;
  const spun = { x: dx * Math.cos(s) - dy * Math.sin(s), y: -90 + dx * Math.sin(s) + dy * Math.cos(s) };
  return { x: pose.x + spun.x * pose.scale, y: pose.y + spun.y * pose.scale };
};

/** Wraps the head in the build's transform; with no transform it adds nothing to the markup (a fragment). */
export const HeadWrap: React.FC<{ t?: string; children?: React.ReactNode }> = ({ t, children }) => (t ? <g transform={t}>{children}</g> : <>{children}</>);

export type BuildParts = { headT: string; torso: React.ReactNode; skirt: React.ReactNode; hair: React.ReactNode };

/** The pieces rig.tsx's Hero draws for a look using a build, a top or a bald head; null for any other look. */
export const buildParts = (pose: Pose, L: Look, j: J, kw: number): BuildParts | null => {
  if (!usesBuild(L)) return null;
  const k = headK(L);
  const n = elderNudge(pose, L);
  const headT = `translate(${n.x} ${n.y}) translate(0 ${NECK_Y}) scale(${k}) translate(0 ${-NECK_Y})`;
  const grown = L.build === 'adult' || L.build === 'elder';
  const top = (L.top ?? 'hoodie') as Top;
  const back = !!pose.back;
  const shirt = L.shirt ?? '#EDE8DE';

  // the upper body, in the torso's own frame (same transform as the rig's torso)
  const body = (
    <g transform={`rotate(${pose.tilt}) translate(${pose.yaw * 6} 0) scale(${kw} 1)`}>
      {grown ? (
        // broader shoulders: a wider body drawn over the kid's, then its shading and zip line again
        <g>
          <path d="M -54 -108 Q -50 -122 0 -124 Q 50 -122 54 -108 L 42 2 Q 0 12 -42 2 Z" fill={L.jacket} stroke={L.line} strokeWidth={4} strokeLinejoin="round" />
          <path d="M 12 -120 Q 40 -118 54 -108 L 42 2 Q 28 8 14 9 Z" fill={L.jacketShade} opacity={0.55} />
          {top === 'hoodie' ? <path d="M 0 -118 L 0 4" stroke={L.jacketShade} strokeWidth={4} /> : null}
          {L.extra === 'suit' ? (
            // the suit's shirt and tie again, on the broader body
            <g>
              <path d="M -24 -120 L 0 -54 L 24 -120 Z" fill="#EDE8DE" />
              <path d="M -7 -116 L 7 -116 L 9 -102 L 5 -64 L 0 -56 L -5 -64 L -9 -102 Z" fill={L.accent} />
              <path d="M -26 -120 L 0 -54 M 26 -120 L 0 -54" stroke={L.line} strokeWidth={4} />
            </g>
          ) : null}
          {top === 'hoodie' && L.strings && !back && L.extra !== 'suit' ? (
            <g>
              <path d="M -40 -116 Q 0 -98 40 -116 Q 0 -126 -40 -116 Z" fill={L.jacketShade} stroke={L.line} strokeWidth={3} />
              <path d="M -10 -106 L -12 -68 M 10 -106 L 12 -68" stroke={L.strings} strokeWidth={4} strokeLinecap="round" />
              <circle cx={-12} cy={-66} r={4} fill={L.strings} />
              <circle cx={12} cy={-66} r={4} fill={L.strings} />
            </g>
          ) : null}
        </g>
      ) : top !== 'hoodie' ? (
        // a kid in another top: cover the hoodie's zip line and pocket
        <g>
          <path d="M -46 -112 Q 0 -124 46 -112 L 40 2 Q 0 12 -40 2 Z" fill={L.jacket} stroke={L.line} strokeWidth={4} strokeLinejoin="round" />
          <path d="M 10 -116 Q 30 -114 46 -112 L 40 2 Q 26 8 12 9 Z" fill={L.jacketShade} opacity={0.55} />
        </g>
      ) : null}
      {top === 'sweater' ? (
        // a crew neck: a ribbed collar, a ribbed hem; no zip, no strings
        <g>
          {back ? null : <path d="M -24 -118 Q 0 -100 24 -118" stroke={L.jacketShade} strokeWidth={9} fill="none" strokeLinecap="round" />}
          <path d="M -24 -118 Q 0 -100 24 -118" stroke={L.line} strokeWidth={2.5} fill="none" opacity={back ? 0 : 0.6} />
          <path d="M -41 -8 Q 0 2 41 -8 L 42 2 Q 0 12 -42 2 Z" fill={L.jacketShade} stroke={L.line} strokeWidth={3} strokeLinejoin="round" />
          {[-28, -14, 0, 14, 28].map((x) => <path key={x} d={`M ${x} -5 L ${x} 4`} stroke={L.line} strokeWidth={1.5} opacity={0.35} />)}
        </g>
      ) : null}
      {top === 'cardigan' && !back ? (
        // open at the front: the shirt shows down the middle, a V collar, buttons on one edge, two pockets
        <g>
          <path d="M -15 -120 L 15 -120 L 13 4 L -13 5 Z" fill={shirt} />
          <path d="M -22 -122 L -4 -70 L -13 5 M 22 -122 L 4 -70 L 13 4" stroke={L.line} strokeWidth={4} fill="none" strokeLinejoin="round" />
          <path d="M -9 -118 Q 0 -110 9 -118" stroke={L.line} strokeWidth={3} fill="none" />
          {[-56, -34, -12].map((y) => <circle key={y} cx={-9} cy={y} r={4} fill={L.accent} stroke={L.line} strokeWidth={2} />)}
          <rect x={-36} y={-34} width={18} height={16} rx={3} fill={L.jacketShade} stroke={L.line} strokeWidth={2.5} />
          <rect x={18} y={-34} width={18} height={16} rx={3} fill={L.jacketShade} stroke={L.line} strokeWidth={2.5} />
        </g>
      ) : null}
      {top === 'dress' ? (
        // a round neckline and a waist band; the skirt is drawn separately, following the knees
        <g>
          {back ? null : <path d="M -22 -118 Q 0 -98 22 -118" stroke={L.line} strokeWidth={3} fill="none" />}
          <path d="M -41 -22 Q 0 -14 41 -22 L 41 -12 Q 0 -4 -41 -12 Z" fill={L.accent} stroke={L.line} strokeWidth={3} strokeLinejoin="round" />
        </g>
      ) : null}
    </g>
  );

  // a skirt from the waist to just past the knees; it follows the thighs, so it reads on a chair and mid-step
  let skirt: React.ReactNode = null;
  if (top === 'dress') {
    const kL = j.legL.mid, kR = j.legR.mid;
    const lo = Math.min(kL.x, kR.x) - 20, hi = Math.max(kL.x, kR.x) + 20;
    const yb = Math.max(Math.max(kL.y, kR.y) + 18, 26);
    const w = 41 * kw;
    const cx = pose.yaw * 6;
    skirt = (
      <g>
        <path d={`M ${cx - w} -14 L ${cx + w} -14 L ${hi} ${yb} Q ${(lo + hi) / 2} ${yb + 8} ${lo} ${yb} Z`} fill={L.jacket} stroke={L.line} strokeWidth={4} strokeLinejoin="round" />
        <path d={`M ${cx + w * 0.3} -14 L ${cx + w} -14 L ${hi} ${yb} L ${hi - (hi - lo) * 0.32} ${yb + 4} Z`} fill={L.jacketShade} opacity={0.55} />
      </g>
    );
  }

  // bald: grey hair hugging the head's outline at the sides (temple to ear) and round the back, the crown bare
  let hair: React.ReactNode = null;
  if (L.bald) {
    const ay = Math.min(1, Math.abs(pose.yaw));
    const ox = -pose.yaw * 14;
    const pt = (r: number, deg: number) => {
      const t = (deg * Math.PI) / 180;
      return `${(ox + r * Math.cos(t)).toFixed(1)} ${(HEAD_Y + r * Math.sin(t)).toFixed(1)}`;
    };
    // fluffy tufts: small overlapping puffs just outside the head's outline (the outline pass first, then the fill)
    const puffs = (degs: [number, number, number][], key: string) => (
      <g key={key}>
        {degs.map(([d, rr, r], i) => <circle key={`o${i}`} cx={+pt(rr, d).split(' ')[0]} cy={+pt(rr, d).split(' ')[1]} r={r + 3} fill={L.line} />)}
        {degs.map(([d, rr, r], i) => <circle key={`f${i}`} cx={+pt(rr, d).split(' ')[0]} cy={+pt(rr, d).split(' ')[1]} r={r} fill={L.hair} />)}
      </g>
    );
    const R = HEAD_R;
    const left: [number, number, number][] = [[200, R - 4, 10], [186, R + 1, 12], [170, R + 1, 12], [155, R - 4, 10]];
    const right = left.map(([d, rr, r]) => [180 - d, rr, r] as [number, number, number]);
    const parts: React.ReactNode[] = [];
    if (back) parts.push(puffs([195, 175, 155, 135, 115, 90, 65, 45, 25, 5, -15].map((d) => [d, R - 8, 13] as [number, number, number]), 'back'));
    else {
      if (!(ay > 0.6 && pose.yaw < 0)) parts.push(puffs(left, 'l'));
      if (!(ay > 0.6 && pose.yaw > 0)) parts.push(puffs(right, 'r'));
      if (ay > 0.6) parts.push(puffs((pose.yaw > 0 ? [200, 180, 160, 140, 120] : [-20, 0, 20, 40, 60]).map((d) => [d, R - 6, 12] as [number, number, number]), 'nape'));
    }
    hair = <g>{parts}</g>;
  }

  return { headT, torso: body, skirt, hair };
};
