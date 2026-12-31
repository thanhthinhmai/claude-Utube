// specs/092: who somebody is, and what tells them from the others when all colour is gone: the build, the cut of the
// clothes, the hair, what is worn. Add your own in the film's episode/stage/cast.ts.
import { OW, V2, circ, clamp, clip, col, f, g, lerp, path, pl, rad, shade, uid } from '../stage/draw';
import type { Hat } from '../stage/face';
import type { HandKind } from './hand';
import type { Sleeve } from './arm';

export type Build = 'slim' | 'regular' | 'broad' | 'round';
export type Cut = 'worker' | 'coverall' | 'blazer' | 'hoodie' | 'shirt' | 'cardigan' | 'dress';
export type Who = {
  coat: string; leg: string; shoe: string; hair: string; hat: Hat; /** What is behind the head: long hair, a hood. */ behind?: Hat;
  build?: Build; cut?: Cut; sleeve?: Sleeve; /** What is under an open coat, a trim, a tie. */ inner?: string; trim?: string; tie?: string; patch?: string; /** Reflecting bands on the chest, the sleeves and the trousers. */ bands?: string; /** Work gloves. */ glove?: string; cuff?: string; watch?: string;
  hem?: number; skin?: string; brow?: string; bw?: number; blush?: boolean; tufts?: boolean; bun?: boolean; top?: number; glasses?: boolean | 'square';
  face?: () => string; under?: () => string; /** Drawn on the chest: a badge, a pen. */ extras?: string;
  /** How the hands are when they do nothing, and the face. */
  idle?: Idle; mood?: { lid?: number; brow?: V2; mk?: string }; size?: number;
};
export type IdleHand = { at: V2; kind: HandKind; ang?: number };
export type Idle = 'hang' | 'hips' | 'pocket' | 'front' | 'onehip';
/** Half the width of the shoulders and of the hem, how far the arms are apart, the width of a sleeve and of a leg. */
export const BUILD: Record<Build, { sh: number; hem: number; arm: number; wide: number; leg: number }> = {
  slim: { sh: 30, hem: 31, arm: 26, wide: 20, leg: 19 }, regular: { sh: 36, hem: 39, arm: 31, wide: 22, leg: 20 },
  broad: { sh: 47, hem: 46, arm: 42, wide: 26, leg: 21 }, round: { sh: 40, hem: 53, arm: 37, wide: 24, leg: 23 },
};
export const buildOf = (w: Who) => BUILD[w.build ?? 'regular'];
/** Where a hand is that does nothing, each side by itself: nobody stands like a mirror. */
export function idles(w: Who): { L: IdleHand; R: IdleHand } {
  const b = buildOf(w), x = b.arm + 17, hang = (s: number): IdleHand => ({ at: [s * (x + (s > 0 ? 3 : -1)), s > 0 ? -84 : -89], kind: s > 0 ? 'relax' : 'rest' });
  const hip = (s: number): IdleHand => ({ at: [s * (b.hem - 3), -106], kind: 'hip', ang: s > 0 ? 160 : 20 });
  switch (w.idle) {
    case 'hips': return { L: hip(-1), R: hip(1) };
    case 'onehip': return { L: hang(-1), R: hip(1) };
    case 'pocket': return { L: { at: [-b.hem + 4, -88], kind: 'hip', ang: 78 }, R: hang(1) };
    case 'front': return { L: { at: [-7, -106], kind: 'fist', ang: 10 }, R: { at: [9, -110], kind: 'relax', ang: 168 } };
  }
  return { L: hang(-1), R: hang(1) };
}
export const CUTHEM: Record<Cut, number> = { worker: -80, coverall: -76, blazer: -60, hoodie: -70, shirt: -72, cardigan: -46, dress: -24 };

/** The clothes from the front or from behind. */
export function torso(w: Who, back = false, sq = 0, turn = 0, side = 0): string {
  const b = buildOf(w), cut = w.cut ?? 'shirt', h = w.hem ?? CUTHEM[cut], t = -196 - sq, S = b.sh, W = b.hem, c = w.coat, d = shade(c, 0.86), x = (7 + S * 0.42 * side) * turn;   // x: the middle of the chest goes with the turn
  const mid = w.build === 'round' ? W + 3 : lerp(S, W, 0.55) + (w.build === 'broad' ? 7 : 0);
  const out = `M-17 ${t}C${-S * 0.72} ${t + 1} ${-S} ${t + 8} ${-S} ${t + 26}C${-S} ${t + 60} ${-mid} ${t + 74} ${-W} ${h - 3}Q${-W + 1} ${h + 1} ${-W + 5} ${h + 2}Q0 ${h + 8} ${W - 5} ${h + 2}Q${W - 1} ${h + 1} ${W} ${h - 3}C${mid} ${t + 74} ${S} ${t + 60} ${S} ${t + 26}C${S} ${t + 8} ${S * 0.72} ${t + 1} 17 ${t}Z`;
  const bw = lerp(24.6, 17, clamp(Math.abs(turn) * 1.4)), LF = `M-17 ${t}C${-S * 0.72} ${t + 1} ${-S} ${t + 8} ${-S} ${t + 26}C${-S} ${t + 60} ${-mid + 2.5} ${t + 74} ${-W} ${h - 22}C${-W - 0.5} ${h - 10} ${-bw - 1} ${h - 6} ${-bw} ${h + 6}`;
  const UP = `${bw} ${h + 6}C${bw + 1} ${h - 6} ${W + 0.5} ${h - 10} ${W} ${h - 22}C${mid - 2.5} ${t + 74} ${S} ${t + 60} ${S} ${t + 26}C${S} ${t + 8} ${S * 0.72} ${t + 1} 17 ${t}`;
  const fork = `${LF}L-4 ${h + 6}L0 ${h - 1}L4 ${h + 6}L${UP}Z`;                                     // the trousers go on into the legs: no line across them
  const shape = cut === 'coverall' ? fork : out;
  const line = (p: string, o = 1, q = 1.7) => path(p, 'none', q, o < 1 ? `opacity="${o}"` : ''), P = (a: number, z: number) => `${f(a)} ${f(z)}`;
  let o = path(shape, c, 0) + path(`M${S - 12} ${t}L${W + 14} ${t}L${W + 14} ${h + 14}L${W - 9} ${h + 14}Q${mid - 4} ${t + 80} ${S - 12} ${t}Z`, '#2a0a48', 0, 'opacity=".17"') + path(`M${-S + 7} ${t + 22}Q${-S + 5} ${t + 66} ${-W + 8} ${h - 8}`, 'none', 5.5, 'opacity=".22"', '#ffffff');
  if (cut === 'blazer') {
    const y = t + 62, i = w.inner ?? '#fdf8ee', open = 9;
    if (!back) {
      o += path(`M${P(x - 17, t - 2)}L${P(x - open, y)}L${P(x - 13, h + 14)}L${P(x + 13, h + 14)}L${P(x + open, y)}L${P(x + 17, t - 2)}Z`, i, 1.7) + path(`M${P(x - 14, h - 14)}L${P(x + 14, h - 14)}L${P(x + 14, h + 14)}L${P(x - 14, h + 14)}Z`, w.leg, 1.5);
      if (w.tie) o += path(`M${P(x - 4.4, t + 9)}L${P(x + 4.4, t + 9)}L${P(x + 3, t + 18)}L${P(x + 6.6, y + 8)}L${P(x, y + 19)}L${P(x - 6.6, y + 8)}L${P(x - 3, t + 18)}Z`, w.tie, 1.6) + line(`M${P(x - 3.4, t + 18)}L${P(x + 3.4, t + 18)}`);
      for (const s of [-1, 1]) o += path(`M${P(x + s * 16, t - 2)}L${P(x + s * (S * 0.62), t + 21)}L${P(x + s * (S * 0.5), t + 28)}L${P(x + s * (S * 0.58), t + 33)}L${P(x + s * open, y + 3)}L${P(x + s * 11, t + 26)}Z`, shade(c, 1.12), 1.7) + line(`M${P(x + s * open, y + 3)}Q${P(x + s * 9, h - 16)} ${P(x + s * 17, h + 7)}`);
      o += path(`M${P(x + S * 0.42, t + 45)}l12 -3l1 6l-12 3Z`, w.trim ?? '#f6c945', 1.4) + circ(x - open - 5, y + 14, 2.7, w.trim ?? '#f6c945', 1.4) + line(`M${P(-W + 8, h - 22)}l15 2M${P(W - 23, h - 20)}l15 -2`, 1, 2);
    } else o += line(`M0 ${t + 20}L0 ${h - 24}M-6 ${h + 6}L-1 ${h - 22}M6 ${h + 6}L1 ${h - 22}`, 0.8);
  } else if (cut === 'coverall') {
    const tr = w.trim ?? '#ffd23f';
    o += path(pl([[-W - 9, h - 27], [W + 9, h - 27]]), 'none', 9.6) + path(pl([[-W - 9, h - 27], [W + 9, h - 27]]), 'none', 6.6, '', d);
    if (!back) {
      o += path(`M${P(x - 14, t - 1)}L${P(x - 19, t + 14)}L${P(x - 4, t + 20)}L${P(x, t + 7)}L${P(x + 4, t + 20)}L${P(x + 19, t + 14)}L${P(x + 14, t - 1)}Z`, shade(c, 1.15), 1.7) + path(`M${P(x - 8, t)}L${P(x, t + 9)}L${P(x + 8, t)}Z`, w.inner ?? '#fdf8ee', 1.5);
      o += line(`M${P(x, t + 20)}L${P(x * 0.5, h + 2)}`) + path(pl([[x, t + 24], [x, h - 33]]), 'none', 1.1, 'stroke-dasharray="1.6 2.2"', '#ffffff') + path(`M${P(x - 4.6, h - 31.5)}h9.2v9h-9.2Z`, tr, 1.6);
      o += path(`M${P(x - S * 0.76, t + 38)}h${f(S * 0.47)}v${f(17)}q${f(-S * 0.235)} 5 ${f(-S * 0.47)} 0Z`, d, 1.5) + line(`M${P(x - S * 0.76, t + 43)}h${f(S * 0.47)}`, 0.9, 1.3) + path(`M${P(x + S * 0.24, t + 39)}h${f(S * 0.46)}v9h${f(-S * 0.46)}Z`, '#fdf8ee', 1.4) + line(`M${P(x + S * 0.3, t + 43.5)}h${f(S * 0.32)}`, 1, 1.5);
    } else o += line(`M${-S + 8} ${t + 26}Q0 ${t + 36} ${S - 8} ${t + 26}`, 0.8);
  } else if (cut === 'worker') {
    const B = w.bands ?? '#d8f03c', y2 = h - 21, y1 = t + 47, yoke = w.inner ?? '#c9d3df', bar = (y: number) => path(pl([[-W - 14, y], [W + 14, y]]), 'none', 10.4) + path(pl([[-W - 14, y], [W + 14, y]]), 'none', 7.6, '', B) + path(pl([[-W - 14, y], [W + 14, y]]), 'none', 2.6, '', '#f4f7fb');
    o += path(`M${-S - 6} ${t - 4}L${S + 6} ${t - 4}L${S + 6} ${t + 30}Q0 ${t + 38} ${-S - 6} ${t + 30}Z`, yoke, 1.7) + bar(y1) + bar(y2);
    if (!back) {
      o += path(`M${P(x - 14, t - 1)}L${P(x - 19, t + 14)}L${P(x - 4, t + 20)}L${P(x, t + 7)}L${P(x + 4, t + 20)}L${P(x + 19, t + 14)}L${P(x + 14, t - 1)}Z`, shade(c, 1.12), 1.7) + path(`M${P(x - 8, t)}L${P(x, t + 9)}L${P(x + 8, t)}Z`, '#fdf8ee', 1.5) + line(`M${P(x, t + 20)}L${P(x, h + 6)}`, 1, 2);
      for (const s of [-1, 1]) o += path(`M${P(x + s * S * 0.5 - 7.5, y1 + 9)}h15v12q-7.5 4 -15 0Z`, d, 1.5) + line(`M${P(x + s * S * 0.5 - 7.5, y1 + 13)}h15`, 0.9, 1.3);
    }
    o += line(`M${-W - 4} ${h - 5}Q0 ${h + 2} ${W + 4} ${h - 5}`, 0.8, 1.5);
  } else if (cut === 'hoodie') {
    if (!back) o += path(`M${P(x - 25, t - 2)}C${P(x - 24, t + 22)} ${P(x + 24, t + 22)} ${P(x + 25, t - 2)}Z`, d, 1.8) + path(`M${P(x - 21, h - 9)}L${P(x - 14, h - 31)}L${P(x + 14, h - 31)}L${P(x + 21, h - 9)}Z`, shade(c, 1.08), 1.6) + path(`M${P(x - 8, t + 14)}q-3 11 0 21M${P(x + 8, t + 14)}q4 9 1 17`, 'none', 2.6, '', w.trim ?? '#fdf8ee');
    else o += path(`M-27 ${t - 4}C-34 ${t + 36} 34 ${t + 36} 27 ${t - 4}Z`, d, 1.8);
    o += line(`M${-W - 4} ${h - 5}Q0 ${h + 3} ${W + 4} ${h - 5}`, 0.8, 1.5);
  } else if (cut === 'cardigan' || cut === 'dress') {
    if (!back) o += cut === 'cardigan' ? path(`M${P(x - 14, t - 2)}C${P(x - 5, t + 50)} ${P(x - 12, h - 30)} ${P(x - 15, h + 14)}L${P(x + 15, h + 14)}C${P(x + 12, h - 30)} ${P(x + 5, t + 50)} ${P(x + 14, t - 2)}Z`, w.inner ?? '#fbf0cf', 1.7) + [30, 48, 66, 84].map((y) => circ(x, t + y, 1.7, '#e9d7a4', 1.1)).join('') : line(`M${P(x - 12, h)}L${P(x - 9, h - 44)}M${P(x + 13, h)}L${P(x + 11, h - 36)}`, 0.7);
  } else if (!back) o += path(`M${P(x - 15, t - 1)}L${P(x - 13, t + 15)}L${P(x, t + 8)}L${P(x + 13, t + 15)}L${P(x + 15, t - 1)}Z`, shade(c, 1.12), 1.7) + line(`M${P(x, t + 8)}L${P(x, h + 5)}`) + [24, 44, 64, 84].map((y) => circ(x + 4, t + y, 1.8, '#ffffff', 1.2)).join('');
  if (!back && w.extras) o += g(w.extras, x, 0);
  const k = uid('b');
  o += path(`M-60 ${t - 4}L60 ${t - 4}L60 ${t + 5}Q0 ${t + 21} -60 ${t + 5}Z`, '#2a0a48', 0, 'opacity=".2"');                    // the head's shade
  return clip(shape, o, k) + (cut === 'coverall' ? path(`${LF}M-4 ${h + 6}L0 ${h - 1}L4 ${h + 6}M${UP}L-17 ${t}`, 'none') : path(out, 'none'));
}

// ---------------------------------------------------------------- hair
import { skull, turnOf } from './head';
const front = (yaw: number) => Math.cos(rad(yaw)) > -0.2;
const streaks = (d: string, o = 0.32) => path(d, 'none', 1.4, `opacity="${o}"`, '#ffffff');
/** Combed up from the forehead into a wave: a man who looks in mirrors. */
export const quiff = (c: string): Hat => (yaw) => {
  const x = turnOf(yaw) * 14, m = yaw < -4 ? -1 : 1;
  if (!front(yaw)) return skull(yaw, c, 60) + path(`M-26 -52C-22 -76 20 -84 34 -62C30 -50 -10 -46 -26 -52Z`, c);
  return g(path(`M-50.5 1C-53 -14 -52 -32 -44 -43C-47 -62 -30 -76 -8 -74C10 -84 42 -80 50 -58C54 -48 49 -42 45 -37C51 -26 52 -12 50.5 1C46 -5 45 -14 42 -22C26 -20 6 -23 -14 -35C-22 -31 -36 -28 -41 -20C-45 -12 -46 -6 -50.5 1Z`, c)
    + streaks('M-34 -48C-22 -64 6 -66 36 -58M-24 -42C-8 -54 14 -56 42 -48M-6 -37C8 -44 24 -45 43 -40') + path('M-43 -43C-34 -48 -26 -44 -14 -35', 'none', 1.6), x * 0.35, 0, 0, m, 1);
};
/** Unruly tufts, for under a cap or by themselves. */
export const messy = (c: string): Hat => (yaw) => {
  const x = turnOf(yaw) * 12;
  if (!front(yaw)) return skull(yaw, c, 57) + path('M-20 -54L-14 -66L-6 -56L2 -68L8 -56L20 -63L20 -52Z', c);
  return path(`M-51 4C-58 -22 -50 -50 -22 -58L-20 -67L-9 -60L0 -70L8 -60L22 -66L24 -57C50 -48 57 -22 51 4C47 -4 46 -12 43 -19L${f(33 + x)} -22L${f(29 + x)} -12L${f(18 + x)} -24L${f(8 + x)} -14L${f(-2 + x)} -27L${f(-14 + x)} -16L${f(-22 + x)} -27L-37 -16L-41 -22C-46 -12 -46 -4 -51 4Z`, c) + streaks('M-36 -36C-28 -46 -18 -51 -6 -52M16 -52C28 -48 36 -40 40 -30');
};
/** A working cap over tufts of hair: a tall front, a brim to the side the face looks at. */
export const workcap = (c: string, brim: string, hair: string, badge = '#ffd23f'): Hat => (yaw) => {
  const s = Math.sin(rad(yaw)), x = s * 30, seen = front(yaw), w = 43 * (1 - 0.22 * Math.abs(s)), bx = s * 40;
  const tuft = seen ? path('M-51 6C-57 -8 -54 -24 -47 -30L-36 -26L-38 -14L-42 -18C-46 -10 -46 -2 -51 6Z', hair) + path('M51 6C57 -8 54 -24 47 -30L36 -26L38 -14L42 -18C46 -10 46 -2 51 6Z', hair) + path(`M${f(-22 + x)} -28L${f(-15 + x)} -18L${f(-9 + x)} -23L${f(-2 + x)} -17L${f(6 + x)} -26Z`, hair) : skull(yaw, hair, 52);
  const crown = path('M-49 -24C-54 -58 -30 -76 0 -76C32 -76 54 -58 49 -24C26 -33 -26 -33 -49 -24Z', c) + path('M-40 -44C-34 -58 -22 -66 -8 -68', 'none', 4.6, 'opacity=".3"', '#ffffff') + path(`M${f(x * 0.5)} -75C${f(x * 0.9 - 12)} -60 ${f(x - 14)} -44 ${f(x - 14)} -32M${f(x * 0.5)} -75C${f(x * 0.9 + 12)} -60 ${f(x + 14)} -44 ${f(x + 14)} -32`, 'none', 1.5, 'opacity=".7"');
  const band = path('M-50 -31C-26 -41 26 -41 50 -31L49.5 -22C26 -32 -26 -32 -49.5 -22Z', shade(c, 0.82));
  const lip = path(`M${f(bx - w)} -27C${f(bx - w * 0.5)} -38 ${f(bx + w * 0.5)} -38 ${f(bx + w)} -27C${f(bx + w * 0.98)} -14 ${f(bx + w * 0.5)} -19 ${f(bx)} -19C${f(bx - w * 0.5)} -19 ${f(bx - w * 0.98)} -14 ${f(bx - w)} -27Z`, brim);
  return tuft + crown + band + (seen ? circ(x, -52, 8, badge, 1.7) + path(`M${f(x - 4)} -52l3 3.4l5.4 -6.4`, 'none', 2.2) + lip : '');
};
/** The palm-leaf cone of Việt Nam, a ribbon under the chin. */
export const nonla = (hair: string, ribbon = '#e8486a', leaf = '#f0d79a'): Hat => (yaw) => {
  const s = Math.sin(rad(yaw)), seen = front(yaw), under = seen ? path('M-51 10C-57 -6 -55 -24 -48 -32L-37 -26L-39 -12L-43 -16C-46 -8 -46 0 -51 10Z', hair) + path('M51 10C57 -6 55 -24 48 -32L37 -26L39 -12L43 -16C46 -8 46 0 51 10Z', hair) : skull(yaw, hair, 52);
  const strap = seen ? path(`M-47 -20C-50 14 -34 44 ${f(s * 14 - 2)} 50.5`, 'none', 4.6) + path(`M47 -20C50 14 34 44 ${f(s * 14 + 2)} 50.5`, 'none', 4.6) + path(`M-47 -20C-50 14 -34 44 ${f(s * 14 - 2)} 50.5M47 -20C50 14 34 44 ${f(s * 14 + 2)} 50.5`, 'none', 2.2, '', ribbon) : '';
  const cone = 'M-3 -97Q0 -100 3 -97C26 -72 54 -46 78 -25Q80 -21 76 -20C40 -11 -40 -11 -76 -20Q-80 -21 -78 -25C-54 -46 -26 -72 -3 -97Z', k = uid('n');
  const rings = [-84, -72, -60, -48, -36].map((y, i) => { const w = (y + 99) * 1.04; return `M${f(-w)} ${y}Q0 ${f(y + 5 + i * 1.6)} ${f(w)} ${y}`; }).join(''), ribs = [-62, -40, -18, 6, 28, 50].map((q) => `M0 -98Q${f(q * 0.45)} -62 ${q} -14`).join('');
  return under + strap + path(cone, leaf, 0) + clip(cone, path('M16 -100C40 -70 60 -40 90 -10L30 -8C34 -40 26 -70 4 -98Z', '#7a3a1c', 0, 'opacity=".17"') + path(ribs, 'none', 1, 'opacity=".28"') + path(rings, 'none', 1.3, 'opacity=".45"') + path('M-12 -80C-28 -62 -44 -48 -60 -34', 'none', 5, 'opacity=".5"', '#fffbe8') + path('M-80 -27C-40 -16 40 -16 80 -27L80 -8L-80 -8Z', shade(leaf, 0.84), 1.5), k) + path(cone, 'none');
};
/** A hard hat with a peak. */
export const helmet = (c: string, hair: string): Hat => (yaw) => {
  const s = Math.sin(rad(yaw)), x = s * 28, seen = front(yaw), w = 46 * (1 - 0.2 * Math.abs(s)), bx = s * 36;
  const under = seen ? path('M-51 10C-57 -6 -55 -24 -48 -32L-37 -26L-39 -12L-43 -16C-46 -8 -46 0 -51 10Z', hair) + path('M51 10C57 -6 55 -24 48 -32L37 -26L39 -12L43 -16C46 -8 46 0 51 10Z', hair) : skull(yaw, hair, 52);
  const st = `M-47 -20C-50 14 -34 44 ${f(s * 14 - 2)} 50.5M47 -20C50 14 34 44 ${f(s * 14 + 2)} 50.5`;
  return under + (seen ? path(st, 'none', 4.4) + path(st, 'none', 1.8, '', '#5a4a86') : '') + path('M-52 -24C-56 -62 -28 -78 0 -78C28 -78 56 -62 52 -24C26 -32 -26 -32 -52 -24Z', c) + path(`M${f(x - 8)} -74C${f(x - 11)} -62 ${f(x - 12)} -46 ${f(x - 12)} -30M${f(x + 8)} -74C${f(x + 11)} -62 ${f(x + 12)} -46 ${f(x + 12)} -30`, 'none', 1.8, 'opacity=".7"') + path('M-40 -46C-35 -58 -26 -65 -17 -68', 'none', 5, 'opacity=".4"', '#ffffff')
    + (seen ? path(`M${f(bx - w)} -28C${f(bx - w * 0.5)} -36 ${f(bx + w * 0.5)} -36 ${f(bx + w)} -28C${f(bx + w)} -17 ${f(bx + w * 0.5)} -20 ${f(bx)} -20C${f(bx - w * 0.5)} -20 ${f(bx - w)} -17 ${f(bx - w)} -28Z`, shade(c, 0.85)) : '');
};
/** A bob with a parting. */
export const bob = (c: string): Hat => (yaw) => {
  const x = turnOf(yaw) * 15;
  if (!front(yaw)) return path('M-52 26C-62 -30 -40 -62 0 -62C40 -62 62 -30 52 26C30 36 -30 36 -52 26Z', c);
  return path(`M-48 30C-62 22 -62 -12 -54 -30C-44 -56 -20 -62 2 -62C28 -62 48 -52 55 -30C62 -10 61 20 48 30C42 24 43 6 42 -8C30 -10 ${f(10 + x)} -20 ${f(-6 + x)} -36C${f(-16 + x)} -20 -34 -12 -42 -8C-43 6 -42 24 -48 30Z`, c) + streaks('M-40 -34C-30 -46 -18 -52 -6 -52M10 -50C26 -46 38 -36 44 -22');
};
export const none: Hat = () => '';
