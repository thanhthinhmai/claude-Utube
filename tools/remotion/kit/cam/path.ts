// specs/065: camera paths. Keys in time joined per channel by a monotone cubic (Fritsch-Carlson), so the camera
// never backs up between two keys (no overshoot), with the speed eased to zero at the first and last key and at any
// key marked ease. A key can aim with a look-at point instead of yaw and pitch.
import { Cam3, P3, lookAt } from './cam3d';

export type CamKey = {
  t: number;
  pos: P3;
  look?: P3;
  yaw?: number;
  pitch?: number;
  fov?: number;
  focus?: number;
  dof?: number;
  ease?: 'in' | 'out' | 'both';
};
type Ch = { t: number[]; v: number[]; m: number[] };
export type CamPath = { keys: CamKey[]; ch: Record<string, Ch> };

const CHANNELS = ['x', 'y', 'z', 'yaw', 'pitch', 'fov', 'focus', 'dof'] as const;

/** Tangents of a monotone cubic through (t, v); ends and eased keys get zero speed. */
const tangents = (t: number[], v: number[], flat: boolean[]): number[] => {
  const n = t.length;
  if (n < 2) return [0];
  const d: number[] = [];
  for (let i = 0; i < n - 1; i++) d.push((v[i + 1] - v[i]) / (t[i + 1] - t[i]));
  const m = new Array(n).fill(0);
  for (let i = 1; i < n - 1; i++) m[i] = d[i - 1] * d[i] <= 0 ? 0 : (d[i - 1] + d[i]) / 2;
  m[0] = 0;
  m[n - 1] = 0;
  for (let i = 0; i < n - 1; i++) {
    if (d[i] === 0) { m[i] = 0; m[i + 1] = 0; continue; }
    const a = m[i] / d[i], b = m[i + 1] / d[i];
    const s = a * a + b * b;
    if (s > 9) { const k = 3 / Math.sqrt(s); m[i] = k * a * d[i]; m[i + 1] = k * b * d[i]; }
  }
  flat.forEach((f, i) => { if (f) m[i] = 0; });
  return m;
};

/** A smooth path through the keys (times strictly increasing). */
export const camPath = (keys: CamKey[]): CamPath => {
  if (!keys.length) throw new Error('camPath: no keys');
  for (let i = 1; i < keys.length; i++) if (!(keys[i].t > keys[i - 1].t)) throw new Error(`camPath: key ${i} time ${keys[i].t} is not after ${keys[i - 1].t}`);
  const full = keys.map((k, i) => {
    const prev = keys.slice(0, i + 1).reverse();
    const held = (f: 'fov' | 'focus' | 'dof', d: number) => (prev.find((p) => p[f] !== undefined)?.[f] as number | undefined) ?? d;
    const aim = k.look ? lookAt(k.pos, k.look) : { yaw: k.yaw ?? 0, pitch: k.pitch ?? 0 };
    return { x: k.pos[0], y: k.pos[1], z: k.pos[2], yaw: aim.yaw, pitch: aim.pitch, fov: held('fov', 50), focus: held('focus', 5), dof: held('dof', 0) };
  });
  // unwrap yaw so a turn through +-180 does not spin the long way round
  for (let i = 1; i < full.length; i++) {
    while (full[i].yaw - full[i - 1].yaw > 180) full[i].yaw -= 360;
    while (full[i].yaw - full[i - 1].yaw < -180) full[i].yaw += 360;
  }
  const t = keys.map((k) => k.t);
  const flat = keys.map((k) => !!k.ease);
  const ch: Record<string, Ch> = {};
  CHANNELS.forEach((c) => {
    const v = full.map((f) => f[c]);
    ch[c] = { t, v, m: tangents(t, v, flat) };
  });
  return { keys, ch };
};

const evalCh = (c: Ch, t: number): number => {
  const n = c.t.length;
  if (n === 1 || t <= c.t[0]) return c.v[0];
  if (t >= c.t[n - 1]) return c.v[n - 1];
  let i = 0;
  while (i < n - 2 && t > c.t[i + 1]) i++;
  const h = c.t[i + 1] - c.t[i];
  const s = (t - c.t[i]) / h;
  const s2 = s * s, s3 = s2 * s;
  return (2 * s3 - 3 * s2 + 1) * c.v[i] + (s3 - 2 * s2 + s) * h * c.m[i] + (-2 * s3 + 3 * s2) * c.v[i + 1] + (s3 - s2) * h * c.m[i + 1];
};

/** The camera on the path at time t (held at the ends). */
export const pathAt = (p: CamPath, t: number): Cam3 => {
  const g = (k: string) => evalCh(p.ch[k], t);
  const dof = g('dof');
  return { pos: [g('x'), g('y'), g('z')], yaw: g('yaw'), pitch: g('pitch'), fov: g('fov'), focus: g('focus'), ...(dof > 0.001 ? { dof } : {}) };
};

/** A shot's window on a scene path: shot time t reads the path at t0 + t. */
export const shotOn = (p: CamPath, t0: number) => (t: number) => pathAt(p, t0 + t);
