// specs/092: the head of ../stage/face.ts, whiter, with longer brows, a resting face of its own, square glasses and hair behind.
import { INK, SHADE, SKIN, V2, circ, clamp, f, g, path, rad, sm, uid } from '../stage/draw';
import { Face, eye, mouth } from '../stage/face';
import type { Who } from './people';
export * from '../stage/face';

const SEEN = (yaw: number) => Math.cos(rad(yaw)) > -0.2;
export const turnOf = (yaw: number) => clamp(Math.sin(rad(yaw)), -1, 1);
const nape = (x: number, sd: number, c: string) => {
  const X = Math.min(x, 49), P = (a: number, b: number) => `${f(a * sd)} ${f(b)}`, w = X * 0.9;
  return path(`M${P(60, -60)}L${P(60, -30)}L${P(46, -24)}C${P((X + 46) / 2, -22)} ${P(X + 1, -14)} ${P(X, 0)}C${P(X, 12)} ${P(w + 3, 24)} ${P(w - 5, 30)}C${P(w - 14, 38)} ${P(-28, 39)} ${P(-44, 27)}L${P(-60, 20)}L${P(-60, -60)}Z`, c, 2);
};
export const skull = (yaw: number, c: string, h: number) => {
  const sd = yaw < 0 ? -1 : 1, P = (a: number, b: number) => `${f(a * sd)} ${f(b)}`, d = `M${P(45, -23)}C${P(41, -46)} ${P(24, -h)} ${P(0, -h)}C${P(-32, -h)} ${P(-55, -36)} ${P(-49.5, 7)}`;
  return path(d + `L${P(0, -20)}Z`, c, 0) + path(d, 'none');
};
// ---------------------------------------------------------------- the head
export function head(who: Who, q: Face = {}): string {
  const { lid = who.mood?.lid ?? 0.46, low = 0, brow = who.mood?.brow ?? [0, 0], mk = who.mood?.mk ?? 'flat', ma = 1, gaze = [0, 0], nod = 0, cr = 0, sad = 0, red = 0 } = q;
  const yaw = ((((q.yaw ?? 0) + 180) % 360) + 360) % 360 - 180, ay = Math.abs(yaw), hair = who.hair;
  const S = (a: number) => Math.sin(rad(yaw + a)), C = (a: number) => Math.cos(rad(yaw + a));
  const c = uid('h'), fy = 5 + nod, r = rad(45 - cr), CX = Math.cos(r) * 1.414, CY = Math.sin(r) * 1.414;
  let o = `<clipPath id="${c}"><circle cx="0" cy="0" r="50"/></clipPath>`;
  if (who.tufts !== false && ay < 100)
    for (const sd of [-1, 1]) {
      const z = clamp(1 - sd * Math.sin(rad(yaw)) * 1.6);
      if (z > 0.05) o += g(path('M44 -12C57 2 56 16 47 24C43 14 41 4 43 -8Z', hair), 0, 0, 0, sd * (0.93 + 0.07 * z), 1);
    }
  if (who.bun && C(0) > -0.3) o += circ(-S(0) * 30, -56, 19, hair);
  o += circ(0, 0, 50, SHADE, 0) + `<g clip-path="url(#${c})">` + circ(6.5 * CX, 6.5 * CY, 50, who.skin ?? SKIN, 0) + circ(9 * CX, 10 * CY, 42, '#ffffff', 0, undefined, `opacity="${who.skin ? '.16' : '.45'}"`)
    + `<radialGradient id="${c}r" gradientUnits="userSpaceOnUse" cx="${f(12 * CX)}" cy="${f(9 * CY)}" r="60"><stop offset=".45" stop-color="#b58fc9" stop-opacity="0"/><stop offset=".8" stop-color="#b58fc9" stop-opacity=".05"/><stop offset="1" stop-color="#9a78c0" stop-opacity=".2"/></radialGradient><circle cx="0" cy="0" r="50" fill="url(#${c}r)"/>`;
  const ed = (a: number) => 50 * Math.sin(rad(clamp(a, -90, 90)));                       // the hair behind the ears comes round with the turn
  const lo = sm((ay - 60) / 60), HA = 108 - 19 * sm((ay - 115) / 60), top = who.top ?? -60;
  if (!SEEN(yaw)) o += nape(ay > 170 ? 50 : ed(ay - HA), yaw < 0 ? -1 : 1, hair);
  else for (const [x, sd] of [[ed(yaw - HA), -1], [ed(yaw + HA), 1]])
    if (Math.abs(x) < 49.5 && ((sd < 0 && x > -49.5) || (sd > 0 && x < 49.5))) {
      const b = 60 * sd;
      o += path(`M${f(b)} ${top}L${f(x)} ${top}Q${f(x + 5 * sd)} -4 ${f(x)} ${f(18 + 12 * lo)}Q${f((x + b) / 2)} ${f(30 + 13 * lo)} ${f(b)} ${f(16 + 12 * lo)}Z`, hair, 1.8);
    }
  if (red) o += circ(0, 0, 50, '#ef6a5c', 0, undefined, `opacity="${f(0.42 * red)}"`);
  const [L, R] = q.lids ?? [lid, lid], see = (a: number) => clamp((C(a) - 0.02) / 0.12);
  if (who.blush) for (const a of [-33, 33])
    if (see(a) > 0.5) o += circ(50 * S(a) * 0.98, fy + 15, 7 * C(a) ** 0.5, '#f3a9c4', 0, 4, 'opacity=".55"');
  for (const [a, l, b] of [[-20.5, L, brow[0]], [20.5, R, brow[1]]]) {
    const k = C(a);
    if (k < 0.06) continue;
    o += eye(50 * S(a), fy, 9 * Math.min(1, k * 1.06) ** 0.6, 14, l, low, gaze[0] * k, gaze[1]);
    const y = fy - 19.5 - b + Math.min(l, 0.7) * 5, x0 = 50 * S(a * 0.36), x1 = C(a * 1.82) < 0 ? Math.sign(S(0)) * 50 : 50 * S(a * 1.82);
    if (C(a * 0.47) > 0)
      o += path(`M${f(x0)} ${f(y + 1.2 - b * 0.05 - 7 * sad)}Q${f((x0 + x1) / 2)} ${f(y - 2.5 - Math.max(0, b) * 0.35 - 2 * sad)} ${f(x1)} ${f(y + 1.5 + 3 * sad)}`, 'none', who.bw ?? 5.6, '', who.brow ?? INK);
  }
  if (C(0) > 0.12) {
    const x = 41 * S(0), k = C(0) > 0.4 ? Math.max(0.62, C(0) ** 0.7) : C(0) ** 0.7 * 1.18;
    if (who.under) o += g(who.under(), x, fy, 0, k, 1);
    o += g(mouth(0, 0, mk, ma), x, fy + 23, 0, k, 1);
    if (who.glasses) {
      for (const a of [-20.5, 20.5]) if (C(a) > 0.1) { const gx = 50 * S(a), gw = 15.8 * C(a) ** 0.7; o += who.glasses === 'square' ? path(`M${f(gx - gw)} ${f(fy - 11)}L${f(gx + gw)} ${f(fy - 11)}L${f(gx + gw * 0.9)} ${f(fy + 13)}L${f(gx - gw * 0.9)} ${f(fy + 13)}Z`, 'none', 3.4) : circ(gx, fy, gw, 'none', 2.6, 16.5); }
      if (C(-14) > 0.1 && C(14) > 0.1) o += path(`M${f(50 * S(-3.5))} ${f(fy - 2)}Q${f(50 * S(0))} ${f(fy - 5)} ${f(50 * S(3.5))} ${f(fy - 2)}`, 'none', 2.4);
      for (const sd of [-1, 1])
        if (C(38 * sd) > 0.1 && ay > 25 && sd * yaw < 0) o += path(`M${f(50 * S(38 * sd))} ${f(fy - 4)}L${f(ed(yaw + 92 * sd))} ${f(fy - 6)}`, 'none', 2.4);
    }
    if (who.face) o += g(who.face(), x, fy, 0, k, 1);
  }
  return (who.behind?.(yaw) ?? '') + o + '</g>' + circ(0, 0, 50, 'none') + who.hat(yaw);
}
