// specs/065: sets made in meters, drawn by one camera. Polygons (ground, planes, walls, boxes) are projected point by
// point and clipped at the near limit; flat things standing in the set (trees, crowds, painted flats, people) are
// billboards, drawn in their own units and placed by an affine at their foot point. Optional depth blur per item.
import React, { createContext, useContext } from 'react';
import { Cam3, P3, project, polyPts, blurOf, toCam } from './cam3d';

const Ctx = createContext<Cam3 | null>(null);
/** Draw the children through camera `cam`. */
export const Shoot: React.FC<{ cam: Cam3; children: React.ReactNode }> = ({ cam, children }) => <Ctx.Provider value={cam}>{children}</Ctx.Provider>;
export const useCam = (): Cam3 => {
  const c = useContext(Ctx);
  if (!c) throw new Error('useCam: no <Shoot cam> around this set');
  return c;
};

/** A blur filter that only covers the frame (a layer's own box can be huge). */
const Blur: React.FC<{ id: string; px: number; tx: number; ty: number; k: number; children: React.ReactNode }> = ({ id, px, tx, ty, k, children }) => {
  if (px < 0.6) return <>{children}</>;
  return (
    <>
      <defs>
        <filter id={id} filterUnits="userSpaceOnUse" x={((-260 - tx) / k).toFixed(1)} y={((-260 - ty) / k).toFixed(1)} width={(2440 / k).toFixed(1)} height={(1600 / k).toFixed(1)}>
          <feGaussianBlur stdDeviation={(px / k).toFixed(2)} />
        </filter>
      </defs>
      <g filter={`url(#${id})`}>{children}</g>
    </>
  );
};

/** Any flat quad (ceiling, rug, sign, a face of something), filled. */
export const Plane: React.FC<{ pts: P3[]; fill: string; opacity?: number; stroke?: string; sw?: number }> = ({ pts, fill, opacity, stroke, sw }) => {
  const c = useCam();
  const p = polyPts(c, pts);
  return p ? <polygon points={p} fill={fill} opacity={opacity} stroke={stroke} strokeWidth={sw} /> : null;
};

/** The floor (y = 0) as a big quad around the camera. */
export const Ground: React.FC<{ y?: number; fill: string; extent?: number }> = ({ y = 0, fill, extent = 400 }) => {
  const c = useCam();
  const [x, , z] = c.pos;
  return <Plane pts={[[x - extent, y, z - extent], [x + extent, y, z - extent], [x + extent, y, z + extent], [x - extent, y, z + extent]]} fill={fill} />;
};

/** An upright wall from floor point a to b, h meters tall. Children are drawn in wall units (1 unit = 1 cm, origin
 * at a's foot, x along the wall, y down from the top) and mapped onto it (affine through three corners). */
export const Wall: React.FC<{ a: P3; b: P3; h: number; fill: string; children?: React.ReactNode }> = ({ a, b, h, fill, children }) => {
  const c = useCam();
  const top = (p: P3): P3 => [p[0], p[1] + h, p[2]];
  const quad = <Plane pts={[a, b, top(b), top(a)]} fill={fill} />;
  if (!children) return quad;
  const A = project(c, top(a)), B = project(c, top(b)), D = project(c, a);
  if (!A || !B || !D) return quad;
  const W = Math.hypot(b[0] - a[0], b[2] - a[2]) * 100;
  const H = h * 100;
  const m = [(B.x - A.x) / W, (B.y - A.y) / W, (D.x - A.x) / H, (D.y - A.y) / H, A.x, A.y].map((v) => v.toFixed(5)).join(' ');
  return <g>{quad}<g transform={`matrix(${m})`}>{children}</g></g>;
};

/** A box from min to max corner: faces turned toward the camera only, top lighter, sides darker. */
export const Box3: React.FC<{ min: P3; max: P3; front: string; top?: string; side?: string }> = ({ min, max, front, top, side }) => {
  const c = useCam();
  const [x0, y0, z0] = min, [x1, y1, z1] = max;
  const faces: { n: P3; at: P3; pts: P3[]; fill: string }[] = [
    { n: [0, 0, -1], at: [x0, y0, z0], pts: [[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0]], fill: front },
    { n: [0, 0, 1], at: [x0, y0, z1], pts: [[x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], fill: front },
    { n: [-1, 0, 0], at: [x0, y0, z0], pts: [[x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0]], fill: side ?? front },
    { n: [1, 0, 0], at: [x1, y0, z0], pts: [[x1, y0, z0], [x1, y0, z1], [x1, y1, z1], [x1, y1, z0]], fill: side ?? front },
    { n: [0, 1, 0], at: [x0, y1, z0], pts: [[x0, y1, z0], [x1, y1, z0], [x1, y1, z1], [x0, y1, z1]], fill: top ?? front },
    { n: [0, -1, 0], at: [x0, y0, z0], pts: [[x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1]], fill: side ?? front },
  ];
  const seen = faces.filter((f) => (c.pos[0] - f.at[0]) * f.n[0] + (c.pos[1] - f.at[1]) * f.n[1] + (c.pos[2] - f.at[2]) * f.n[2] > 0);
  return <g>{seen.map((f, i) => { const p = polyPts(c, f.pts); return p ? <polygon key={i} points={p} fill={f.fill} /> : null; })}</g>;
};

/** A flat thing standing at world point `at` (its foot), facing the camera: children drawn in px with the foot at
 * (0, 0) and `unit` px per meter (default 100). Hidden behind the near limit; blurred by depth when the camera
 * sets dof. */
export const Billboard: React.FC<{ at: P3; id: string; unit?: number; noBlur?: boolean; children: React.ReactNode }> = ({ at, id, unit = 100, noBlur, children }) => {
  const c = useCam();
  const s = project(c, at);
  if (!s) return null;
  const k = s.k / unit;
  const b = noBlur ? 0 : blurOf(c, s.d);
  return (
    <g transform={`translate(${s.x.toFixed(2)} ${s.y.toFixed(2)}) scale(${k.toFixed(5)})`}>
      <Blur id={`bb-${id}`} px={b} tx={s.x} ty={s.y} k={k}>{children}</Blur>
    </g>
  );
};

/** The sky behind everything, in screen space; the horizon moves with the camera's tilt. */
export const SkyBand: React.FC<{ stops: [number, string][]; id?: string }> = ({ stops, id = 'skyband' }) => {
  const c = useCam();
  const hz = 540 + Math.tan((c.pitch * Math.PI) / 180) * (960 / Math.tan((c.fov * Math.PI) / 360));
  return (
    <g>
      <defs>
        <linearGradient id={id} gradientUnits="userSpaceOnUse" x1="0" y1={hz - 900} x2="0" y2={hz}>
          {stops.map(([o, col], i) => <stop key={i} offset={o} stopColor={col} />)}
        </linearGradient>
      </defs>
      <rect x={-200} y={-200} width={2320} height={1480} fill={`url(#${id})`} />
    </g>
  );
};

/** Things already drawn in screen space, each at a distance d from the camera: drawn far to near, and blurred by
 * depth in a few shared filters (the blur is rounded to `step` px, so a whole forest costs about ten filters, not one
 * per tree). `sharp` items are never blurred (lights, glows). */
export type DepthItem = { d: number; key: string; node: React.ReactNode; sharp?: boolean };
export const DepthStack: React.FC<{ items: DepthItem[]; id: string; step?: number }> = ({ items, id, step = 1.5 }) => {
  const c = useCam();
  const sorted = [...items].sort((a, b) => b.d - a.d);
  const runs: { q: number; items: DepthItem[] }[] = [];
  sorted.forEach((it) => {
    const q = it.sharp ? 0 : Math.round(blurOf(c, it.d) / step);
    const last = runs[runs.length - 1];
    if (last && last.q === q) last.items.push(it);
    else runs.push({ q, items: [it] });
  });
  return (
    <g>
      {runs.map((r, i) => (
        <Blur key={i} id={`ds-${id}-${i}`} px={r.q * step} tx={0} ty={0} k={1}>
          {r.items.map((it) => <React.Fragment key={it.key}>{it.node}</React.Fragment>)}
        </Blur>
      ))}
    </g>
  );
};

/** Where the horizon crosses the frame (screen y), for skies and ground gradients. */
export const horizonY = (c: Cam3) => 540 + Math.tan((c.pitch * Math.PI) / 180) * (960 / Math.tan((c.fov * Math.PI) / 360));

/** Sort things by distance from the camera, far first. */
export const byDepth = <T extends { at: P3 }>(c: Cam3, items: T[]): T[] =>
  [...items].sort((a, b) => toCam(c, b.at)[2] - toCam(c, a.at)[2]);
