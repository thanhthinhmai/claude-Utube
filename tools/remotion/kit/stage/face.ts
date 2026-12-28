// specs/086: eyes, mouths, hats and one head for every angle. The crescent of shade stays at the lower right of the
// picture, however the head turns or tilts.
import { INK, OW, SHADE, SKIN, V2, circ, clamp, f, g, path, pl, rad, sm, uid } from './draw';
import type { Who } from './cast';

/** What a face does. yaw 0 = at us, 57 = profile, 180 = from behind, + = to the right of the picture. */
export type Face = {
  yaw?: number; lid?: number; lids?: V2; low?: number; brow?: V2; mk?: string; ma?: number; gaze?: V2; nod?: number;
  cr?: number; sad?: number; red?: number;
};

export function eye(x: number, y: number, rx: number, ry: number, lid: number, low: number, gx: number, gy: number): string {
  if (lid >= 0.93) return path(`M${f(x - rx * 1.1)} ${f(y + 2)}Q${f(x)} ${f(y + 7.5)} ${f(x + rx * 1.1)} ${f(y + 2)}`, 'none', 3.4);
  const top = -ry + 2 * ry * lid, bot = ry - 2 * ry * low;
  const p: V2[] = [];
  for (let i = 0; i <= 40; i++) { const a = (2 * Math.PI * i) / 40; p.push([x + rx * Math.cos(a), y + clamp(ry * Math.sin(a), top, bot)]); }
  let o = path(pl(p) + 'Z', INK, 0);
  if (lid > 0.06) { const w = rx * Math.sqrt(Math.max(0.1, 1 - (top / ry) ** 2)) + 2.4; o += path(pl([[x - w, y + top], [x + w, y + top]]), 'none', 3.6); }
  const hy = Math.max(-ry * 0.42 + gy, top + 4.2);
  if (bot - hy > 1.5) {
    const c = uid('e');
    o = `<clipPath id="${c}"><path d="${pl(p)}Z"/></clipPath>` + o + `<g clip-path="url(#${c})">` + circ(x - rx * 0.28 + gx, y + hy, rx * 0.36, '#ffffff', 0)
      + circ(x + rx * 0.34 + gx, y + Math.min(bot - 3, hy + ry * 0.75), rx * 0.19, '#cfc0ff', 0) + '</g>';
  }
  return o;
}

export function mouth(x: number, y: number, kind: string, a = 1): string {
  const line = (d: string) => path(d, 'none', 2.6);
  const X = (v: number) => f(x + v), Y = (v: number) => f(y + v);
  switch (kind) {
    case 'flat': return line(`M${X(-7)} ${Y(0)}L${X(7)} ${Y(0)}`);
    case 'smirk': return line(`M${X(-7)} ${Y(1)}Q${X(1)} ${Y(4)} ${X(8)} ${Y(-3)}`);
    case 'smile': return line(`M${X(-7)} ${Y(-1)}Q${X(0)} ${Y(6)} ${X(7)} ${Y(-1)}`);
    case 'frown': return line(`M${X(-7)} ${Y(3)}Q${X(0)} ${Y(-3)} ${X(7)} ${Y(3)}`);
    case 'wavy': return line(`M${X(-9)} ${Y(0)}q4.5 -5 9 0t9 0`);
    case 'puff': return line(`M${X(-5)} ${Y(0)}q5 -4 10 0`);
    case 'o': return circ(x, y, 4.6 * a, '#7a1f4b', 2.2, 5.4 * a);
    case 'gasp': return circ(x, y + 2, 5.5 * Math.min(1, 0.5 + a * 0.5), '#5a1540', 2.2, Math.max(1.5, 8.5 * a));
    case 'grit': return path(`M${X(-10)} ${Y(-4)}L${X(10)} ${Y(-4)}L${X(9)} ${Y(5)}L${X(-9)} ${Y(5)}Z`, '#ffffff', 2.4)
      + path(`M${X(-3.5)} ${Y(-4)}v9M${X(3.5)} ${Y(-4)}v9`, 'none', 1.6);
    case 'laugh': case 'yawn': {
      const rx = kind === 'yawn' ? 6 + 5 * a : 11, ry = kind === 'yawn' ? 2 + 14 * a : 3 + 8 * a, c = uid('m');
      const d = kind === 'yawn' ? '' : `M${X(-rx)} ${Y(-3)}Q${X(0)} ${Y(-1)} ${X(rx)} ${Y(-3)}Q${X(rx * 0.8)} ${Y(ry)} ${X(0)} ${Y(ry)}Q${X(-rx * 0.8)} ${Y(ry)} ${X(-rx)} ${Y(-3)}Z`;
      const shape = d ? `<path d="${d}"/>` : `<ellipse cx="${X(0)}" cy="${Y(0)}" rx="${f(rx)}" ry="${f(ry)}"/>`;
      return `<clipPath id="${c}">${shape}</clipPath>` + (d ? path(d, '#6b1a45', 0) : circ(x, y, rx, '#6b1a45', 0, ry))
        + `<g clip-path="url(#${c})">` + circ(x, y + ry * 0.95, rx * 0.95, '#f08a9a', 0, ry * 0.55) + '</g>' + (d ? path(d) : circ(x, y, rx, 'none', OW, ry));
    }
    case 'talko': return circ(x, y, 3.4 + 2 * a, '#5a1540', 2.2, 3 + 4.5 * a);
    case 'talka': {
      const c = uid('m'), w = 7 + 1.5 * a, h = 3 + 7 * a;
      const d = `M${X(-w)} ${Y(-2)}Q${X(0)} ${Y(-4.5)} ${X(w)} ${Y(-2)}Q${X(w * 0.8)} ${Y(h)} ${X(0)} ${Y(h)}Q${X(-w * 0.8)} ${Y(h)} ${X(-w)} ${Y(-2)}Z`;
      return `<clipPath id="${c}"><path d="${d}"/></clipPath>` + path(d, '#5a1540', 0) + `<g clip-path="url(#${c})">` + circ(x, y + h, w * 0.7, '#f08a9a', 0, h * 0.4)
        + path(`M${X(-w)} ${Y(-2.4)}Q${X(0)} ${Y(-4)} ${X(w)} ${Y(-2.4)}`, 'none', 3, '', '#ffffff') + '</g>' + path(d, 'none', 2.2);
    }
  }
  throw new Error(`no mouth "${kind}": flat smirk smile frown wavy puff o gasp grit laugh yawn talko talka`);
}

// ---------------------------------------------------------------- what is worn on the head: (yaw) → over the head
const SEEN = (yaw: number) => Math.cos(rad(yaw)) > -0.2;
export type Hat = (yaw: number) => string;
const turnOf = (yaw: number) => clamp(Math.sin(rad(yaw)), -1, 1);

/** From behind the hair is one mass: its edge runs from the forehead down past the ear and round at the neck. x = where
 *  the edge crosses the middle of the head, sd = the side the face is on; the hat adds only the volume over the skull. */
const nape = (x: number, sd: number, c: string) => {
  const X = Math.min(x, 49), P = (a: number, b: number) => `${f(a * sd)} ${f(b)}`, w = X * 0.9;
  return path(`M${P(60, -60)}L${P(60, -30)}L${P(46, -24)}C${P((X + 46) / 2, -22)} ${P(X + 1, -14)} ${P(X, 0)}C${P(X, 12)} ${P(w + 3, 24)} ${P(w - 5, 30)}C${P(w - 14, 38)} ${P(-28, 39)} ${P(-44, 27)}L${P(-60, 20)}L${P(-60, -60)}Z`, c, 2);
};
const skull = (yaw: number, c: string, h: number) => {
  const sd = yaw < 0 ? -1 : 1, P = (a: number, b: number) => `${f(a * sd)} ${f(b)}`, d = `M${P(45, -23)}C${P(41, -46)} ${P(24, -h)} ${P(0, -h)}C${P(-32, -h)} ${P(-55, -36)} ${P(-49.5, 7)}`;
  return path(d + `L${P(0, -20)}Z`, c, 0) + path(d, 'none');
};

export const cap = (c: string, c2: string): Hat => (yaw) => {
  const s = Math.sin(rad(yaw)), x = s * 30, bx = s * 44, w = 41 * (1 - 0.3 * Math.abs(s)), y = -17, front = SEEN(yaw);
  const brim = path(`M${f(bx - w)} ${y}C${f(bx - w * 0.5)} -31 ${f(bx + w * 0.5)} -31 ${f(bx + w)} ${y}C${f(bx + w * 0.83)} -6 ${f(bx + w * 0.44)} -13 ${f(bx)} -13C${f(bx - w * 0.44)} -13 ${f(bx - w * 0.83)} -6 ${f(bx - w)} ${y}Z`, c2);
  const crown = path(front ? 'M-50.5 -13C-60 -52 -28 -71 6 -67C40 -64 60 -44 51 -13C22 -25 -22 -25 -50.5 -13Z' : 'M-51 -8C-60 -52 -28 -71 0 -69C32 -68 60 -46 51 -8C24 2 -24 2 -51 -8Z', c);
  let seams = '';
  for (let a = -160; a < 181; a += 40)
    if (Math.cos(rad(yaw + a)) > 0.12) { const q = 48 * Math.sin(rad(yaw + a)); seams += path(`M${f(x * 0.3)} -66C${f(q * 0.9)} -54 ${f(q * 1.05)} -38 ${f(q)} ${f(front ? -21 : -5)}`, 'none', 1.6); }
  return g((front ? '' : brim) + crown + seams + path('M-44 -40C-36 -54 -22 -60 -8 -61', 'none', 4.5, 'opacity=".22"', '#ffffff') + circ(x * 0.3, -67, 4.5, c2) + (front ? brim : ''), 0, -7);
};
export const nightcap = (c: string, c2: string): Hat => () =>
  path('M-47 -22C-46 -60 -10 -82 26 -70C52 -62 66 -38 68 -8C58 -20 52 -26 47 -27Z', c) + path('M-34 -52C-14 -42 20 -42 44 -58M-14 -68C4 -58 30 -58 40 -64', 'none', 5, '', c2)
  + circ(69, -3, 9, '#fbf3e2') + path('M-51 -22C-30 -39 30 -39 51 -22C53 -14 50 -11 46 -11C24 -25 -24 -25 -46 -11C-51 -11 -53 -15 -51 -22Z', '#fbf3e2');
export const bowler = (c: string, band: string): Hat => () =>
  path('M-41 -30C-44 -74 -20 -86 0 -86C20 -86 44 -74 41 -30Z', c) + path('M-41 -42C-20 -34 20 -34 41 -42L41 -29C20 -22 -20 -22 -41 -29Z', band)
  + path('M-60 -34C-50 -22 50 -22 60 -34C66 -30 58 -18 40 -16C14 -13 -14 -13 -40 -16C-58 -18 -66 -30 -60 -34Z', c) + path('M-30 -58C-28 -70 -20 -76 -10 -78', 'none', 4.5, 'opacity=".25"', '#ffffff');
/** Hair combed over with a bun behind. */
export const bun = (c: string): Hat => (yaw) => {
  const s = Math.sin(rad(yaw)), k = Math.cos(rad(yaw)), x = clamp(s * 1.4, -1, 1) * 16;
  if (SEEN(yaw)) return circ(-s * 46, -46 + 8 * Math.abs(s), 21, c) + path(`M-51 4C-56 -40 -30 -55 0 -55C30 -55 56 -40 51 4C46 -4 44 -14 ${f(x + 34)} -24C${f(x + 14)} -28 ${f(x - 4)} -34 ${f(x - 10)} -40C${f(x - 18)} -28 -42 -20 -51 4Z`, c)
    + path('M-40 -30C-32 -42 -22 -47 -12 -49', 'none', 4, 'opacity=".3"', '#ffffff');
  return skull(yaw, c, 55) + (k < -0.3 ? circ(-s * 30, -34, 24, c) : '');
};
/** A straw hat with two flowers, over grey hair. */
export const sunhat = (hair = '#c9c6d8', c = '#6f8f52', brim = '#5a7842'): Hat => (yaw) => {
  const s = turnOf(yaw), side = Math.abs(yaw) < 60 ? bun(hair)(deg10(s * 1.6)) : SEEN(yaw) ? bun(hair)(yaw) : skull(yaw, hair, 55);
  let o = side + path('M-44 -40C-40 -66 -20 -74 0 -74C22 -74 42 -64 45 -40Z', c) + path('M-58 -38C-40 -50 40 -50 58 -38C50 -30 -50 -30 -58 -38Z', brim);
  for (const [a, y, z, h] of [[33, -52, 7, '#e98a5c'], [47, -47, 5, '#f0b03c']] as [number, number, number, string][])
    if (Math.cos(rad(yaw + a)) > 0) o += circ((z > 6 ? 38 : 42) * Math.sin(rad(yaw + a)), y, z, h, 1.8);
  return o;
};
const deg10 = (s: number) => (Math.asin(clamp(s / 1.4, -0.98, 0.98)) * 180) / Math.PI;
/** A few hairs over a bald head. */
export const wisps: Hat = () => path('M-16 -50C-10 -57 -4 -53 -2 -49M0 -50C4 -58 12 -56 14 -49', 'none', 2) + path('M-34 -26C-28 -38 -18 -43 -8 -44', 'none', 4.5, 'opacity=".5"', '#ffffff');
/** Short hair without a hat. */
export const crop = (c: string): Hat => (yaw) => {
  const x = turnOf(yaw) * 15;
  return SEEN(yaw) ? path(`M-51 2C-58 -44 -30 -58 0 -58C30 -58 58 -44 51 2C47 -8 45 -16 ${f(38 + x * 0.4)} -26C${f(24 + x)} -20 ${f(8 + x)} -24 ${f(x)} -32C${f(x - 12)} -22 ${f(x - 28)} -20 -40 -26C-45 -16 -47 -8 -51 2Z`, c)
    + path('M-38 -36C-30 -46 -20 -50 -10 -51', 'none', 4, 'opacity=".25"', '#ffffff')
    : skull(yaw, c, 58);
};
/** Two plaits. */
export const plaits = (c: string, bow = '#e8604c'): Hat => (yaw) => {
  const s = Math.sin(rad(yaw));
  let o = '';
  for (const d of [-1, 1]) {
    if (d * s < -0.75) continue;
    const x = d * 52 * (1 - 0.2 * Math.abs(s));
    o += path(`M${f(x)} -6C${f(x + d * 16)} 6 ${f(x + d * 17)} 30 ${f(x + d * 8)} 44C${f(x - d * 3)} 34 ${f(x - d * 6)} 12 ${f(x)} -6Z`, c, 2) + circ(x + d * 3, 0, 5, bow, 1.8);
  }
  return crop(c)(yaw) + o;
};
/** Laid over the middle of the face: a moustache, a beard. */
export const stache = (c: string, w = 1) => () =>
  path(`M0.00 15.00C${f(9 * w)} 9.00 ${f(21 * w)} 13.00 ${f(25 * w)} 23.00C${f(15 * w)} 22.00 ${f(6 * w)} 23.00 0.00 19.00C${f(-6 * w)} 23.00 ${f(-15 * w)} 22.00 ${f(-25 * w)} 23.00C${f(-21 * w)} 13.00 ${f(-9 * w)} 9.00 0.00 15.00Z`, c, 1.8);
export const beard = (c: string) => () =>
  path('M-30 10C-34 40 -14 52 0 52C14 52 34 40 30 10C22 20 14 15 0 15C-14 15 -22 20 -30 10Z', c, 1.8);

// ---------------------------------------------------------------- the head
export function head(who: Who, q: Face = {}): string {
  const { lid = 0.5, low = 0, brow = [0, 0], mk = 'flat', ma = 1, gaze = [0, 0], nod = 0, cr = 0, sad = 0, red = 0 } = q;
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
    + `<radialGradient id="${c}r" gradientUnits="userSpaceOnUse" cx="${f(12 * CX)}" cy="${f(9 * CY)}" r="60"><stop offset=".45" stop-color="#b58fc9" stop-opacity="0"/><stop offset=".8" stop-color="#b58fc9" stop-opacity=".14"/><stop offset="1" stop-color="#9a78c0" stop-opacity=".44"/></radialGradient><circle cx="0" cy="0" r="50" fill="url(#${c}r)"/>`;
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
  if (who.blush !== false) for (const a of [-33, 33])
    if (see(a) > 0.5) o += circ(50 * S(a) * 0.98, fy + 15, 7 * C(a) ** 0.5, '#f3a9c4', 0, 4, 'opacity=".55"');
  for (const [a, l, b] of [[-20.5, L, brow[0]], [20.5, R, brow[1]]]) {
    const k = C(a);
    if (k < 0.06) continue;
    o += eye(50 * S(a), fy, 9 * Math.min(1, k * 1.06) ** 0.6, 14, l, low, gaze[0] * k, gaze[1]);
    const y = fy - 19.5 - b + Math.min(l, 0.7) * 5, x0 = 50 * S(a * 0.47), x1 = C(a * 1.72) < 0 ? Math.sign(S(0)) * 50 : 50 * S(a * 1.72);
    if (C(a * 0.47) > 0)
      o += path(`M${f(x0)} ${f(y + 1.2 - b * 0.05 - 7 * sad)}Q${f((x0 + x1) / 2)} ${f(y - 2.5 - Math.max(0, b) * 0.35 - 2 * sad)} ${f(x1)} ${f(y + 1.5 + 3 * sad)}`, 'none', who.bw ?? 5.2, '', who.brow ?? INK);
  }
  if (C(0) > 0.12) {
    const x = 41 * S(0), k = C(0) > 0.4 ? Math.max(0.62, C(0) ** 0.7) : C(0) ** 0.7 * 1.18;
    if (who.under) o += g(who.under(), x, fy, 0, k, 1);
    o += g(mouth(0, 0, mk, ma), x, fy + 23, 0, k, 1);
    if (who.glasses) {
      for (const a of [-20.5, 20.5]) if (C(a) > 0.1) o += circ(50 * S(a), fy, 15.5 * C(a) ** 0.7, 'none', 2.6, 16.5);
      if (C(-14) > 0.1 && C(14) > 0.1) o += path(`M${f(50 * S(-3.5))} ${f(fy - 2)}Q${f(50 * S(0))} ${f(fy - 5)} ${f(50 * S(3.5))} ${f(fy - 2)}`, 'none', 2.4);
      for (const sd of [-1, 1])
        if (C(38 * sd) > 0.1 && ay > 25 && sd * yaw < 0) o += path(`M${f(50 * S(38 * sd))} ${f(fy - 4)}L${f(ed(yaw + 92 * sd))} ${f(fy - 6)}`, 'none', 2.4);
    }
    if (who.face) o += g(who.face(), x, fy, 0, k, 1);
  }
  return o + '</g>' + circ(0, 0, 50, 'none') + who.hat(yaw);
}
