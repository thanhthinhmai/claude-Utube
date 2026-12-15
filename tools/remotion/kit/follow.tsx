import React from 'react';
import { clamp, lerp } from './anim';
import { ShotProps } from './episode';

// specs/067 US2: the camera of a film that follows a reference shot by shot. Generated per film by
// `sh bin/studio remotion follow <film> --write` into episode/follow.tsx (FOLLOW + followShot), from the reference's
// measured camera (learn camera). Same numbers as the hand-tuned ifn-follow camera (films/ifn-follow/episode/parts.tsx).

/** One shot's camera: zoom z0 -> z1, drift px/py (1080p px, world on screen, over the whole shot), float fl, the
 *  measured ease e (share of the move done at 1/4, 1/2, 3/4). ref: the measured move (no clamps). */
export type Mv = { z?: [number, number]; px?: number; py?: number; fl?: number; p?: number; seed?: number; ref?: boolean; e?: [number, number, number] };

/** The measured ease of a reference shot: a cubic Hermite through (0,0) (.25,e0) (.5,e1) (.75,e2) (1,1), flat at both
 *  ends. No e, or a quarter below 0 (an unreliable measure): a plain smoothstep. */
export const easeRef = (v: number, e?: [number, number, number]) => {
  if (!e || e.some((q) => q < 0)) return v * v * (3 - 2 * v);
  const T = [0, 0.25, 0.5, 0.75, 1], Y = [0, ...e, 1];
  const M = T.map((_, i) => (i === 0 || i === 4 ? 0 : (Y[i + 1] - Y[i - 1]) / (T[i + 1] - T[i - 1])));
  const i = Math.min(3, Math.floor(v * 4)), h = 0.25, s = (v - T[i]) / h;
  const h00 = 2 * s ** 3 - 3 * s ** 2 + 1, h10 = s ** 3 - 2 * s ** 2 + s, h01 = -2 * s ** 3 + 3 * s ** 2, h11 = s ** 3 - s ** 2;
  return h00 * Y[i] + h10 * h * M[i] + h01 * Y[i + 1] + h11 * h * M[i + 1];
};

/** The 2D camera over a whole shot: with ref, the zoom runs exactly z0 -> z1 in log scale on the measured ease and
 *  the drift is not clamped; without ref, the calm template camera (push of 10–15 %, pan ≤ 160 px). A float of a few
 *  px when fl > 0. */
export const FollowMove: React.FC<ShotProps & { m: Mv; children: React.ReactNode }> = ({ t, len, m, children }) => {
  const { z = [1.04, 1.16], px = 0, py = 0, fl = 10, p = 2.4, seed = 1 } = m;
  const ZMIN = 0.1, ZMAX = 0.15, PX = 160, PY = 60, FL = 3.5;
  const v = clamp(t / Math.max(1, len));
  const dz = m.ref ? z[1] - z[0] : clamp(Math.abs(z[1] - z[0]) * 1.5, ZMIN, ZMAX) * (z[1] < z[0] ? -1 : 1);
  const u = m.ref ? easeRef(v, m.e) : 1 - Math.pow(1 - v, p);
  const zz = m.ref ? z[0] * Math.pow(z[1] / z[0], u) : lerp(z[0], z[0] + dz, u);
  const a = (Math.min(fl, 14) / 14) * FL;
  const fx = a * (Math.sin(t / 17 + seed) + 0.5 * Math.sin(t / 29 + 2 * seed));
  const fy = a * 0.7 * (Math.sin(t / 21 + 3 * seed) + 0.5 * Math.sin(t / 33 + seed));
  const cx = (w: number, mx: number) => (m.ref ? w : Math.max(-mx, Math.min(mx, w)));
  const x = 960 + cx(px, PX) * (u - 0.5) + fx;
  const y = 540 + cx(py, PY) * (u - 0.5) + fy;
  return <g transform={`translate(${x} ${y}) scale(${zz}) translate(-960 -540)`}>{children}</g>;
};

/** A still camera, for a shot the generator refused or an own shot. */
export const FOLLOW_STILL: Mv = { z: [1, 1], px: 0, py: 0, fl: 0, ref: true };
