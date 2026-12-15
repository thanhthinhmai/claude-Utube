// specs/065: a pinhole camera in meters for the 1920 x 1080 frame.
// World axes: x to the right, y up, z away from the default camera. A camera stands at pos, turns by yaw (degrees,
// + turns right) and tilts by pitch (degrees, + looks up); fov is the horizontal field of view.

export type P3 = [number, number, number];
export type Cam3 = { pos: P3; yaw: number; pitch: number; fov: number; focus: number; dof?: number };
export type Shot2 = { x: number; y: number; k: number; d: number };

export const NEAR = 0.25;
const RAD = Math.PI / 180;

/** Focal length in px. */
export const fPx = (c: { fov: number }) => 960 / Math.tan((c.fov * RAD) / 2);
/** The field of view for a focal length in px. */
export const fovOf = (f: number) => (2 * Math.atan(960 / f)) / RAD;

/** The camera's axes: right, up, forward (unit vectors). */
export const basis = (c: Cam3) => {
  const cy = Math.cos(c.yaw * RAD), sy = Math.sin(c.yaw * RAD);
  const cp = Math.cos(c.pitch * RAD), sp = Math.sin(c.pitch * RAD);
  const f: P3 = [sy * cp, sp, cy * cp];
  const r: P3 = [cy, 0, -sy];
  const u: P3 = [-sy * sp, cp, -cy * sp];
  return { r, u, f };
};

const dot = (a: P3, b: P3) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const sub = (a: P3, b: P3): P3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];

/** A world point in camera space: [right, up, forward] in meters. */
export const toCam = (c: Cam3, p: P3): P3 => {
  const { r, u, f } = basis(c);
  const d = sub(p, c.pos);
  return [dot(d, r), dot(d, u), dot(d, f)];
};

/** Camera space to the screen (no clipping). */
export const camToScreen = (c: Cam3, q: P3): Shot2 => {
  const F = fPx(c);
  return { x: 960 + (F * q[0]) / q[2], y: 540 - (F * q[1]) / q[2], k: F / q[2], d: q[2] };
};

/** Where a world point lands: screen x, y, px per meter there (k) and depth d; null behind the near limit. */
export const project = (c: Cam3, p: P3): Shot2 | null => {
  const q = toCam(c, p);
  if (q[2] < NEAR) return null;
  return camToScreen(c, q);
};

/** Depth-of-field blur in px: 0 unless the camera sets dof; grows with |1/d - 1/focus| and the lens; at most 28. */
export const blurOf = (c: Cam3, d: number) => {
  if (!c.dof) return 0;
  const zoom = fPx(c) / 1663; // 1 at a 60 degree lens
  const dd = Math.max(0.35, d);
  const df = Math.max(0.35, c.focus);
  return Math.min(28, c.dof * 55 * Math.pow(zoom, 0.8) * Math.abs(1 / dd - 1 / df));
};

/** Compass bearing (degrees) of a point seen from the camera position, in the floor plane: 0 = +z, 90 = +x. */
export const bearing = (c: { pos: P3 }, p: P3) => Math.atan2(p[0] - c.pos[0], p[2] - c.pos[2]) / RAD;

/** The yaw and pitch that look from pos at target. */
export const lookAt = (pos: P3, target: P3) => {
  const d = sub(target, pos);
  const h = Math.hypot(d[0], d[2]);
  return { yaw: Math.atan2(d[0], d[2]) / RAD, pitch: Math.atan2(d[1], h) / RAD };
};

/** Clip a polygon (camera space) to the near plane: what stays in front of the lens. */
export const clipNear = (poly: P3[], near = NEAR): P3[] => {
  const out: P3[] = [];
  for (let i = 0; i < poly.length; i++) {
    const a = poly[i], b = poly[(i + 1) % poly.length];
    const ia = a[2] >= near, ib = b[2] >= near;
    if (ia) out.push(a);
    if (ia !== ib) {
      const u = (near - a[2]) / (b[2] - a[2]);
      out.push([a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, near]);
    }
  }
  return out;
};

/** A world polygon as an SVG points string through camera c (clipped to the near plane); '' when none is visible. */
export const polyPts = (c: Cam3, poly: P3[]) => {
  const q = clipNear(poly.map((p) => toCam(c, p)));
  if (q.length < 3) return '';
  return q.map((p) => { const s = camToScreen(c, p); return `${s.x.toFixed(1)},${s.y.toFixed(1)}`; }).join(' ');
};
