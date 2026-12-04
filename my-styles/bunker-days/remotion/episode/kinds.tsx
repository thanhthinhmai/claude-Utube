import React from 'react';
import {
  ShotProps, Pose, basePose, HEAD, camT, clamp, lerp, easeOut, easeIn, backOut, kf, rnd, shake,
  Glow, Cone, Dust, Foreground, TitleCard, DayChip, FONT, Hero, inkLook,
  Schematic, SCH, DrawOn, SchLabel, CountUp,
} from '../../engine';
import {
  Person, BUNKER, PIM_K, Dorm, DORM, bunkSit, Canteen, canteenRow, CANTEEN_TABLES, CanteenTable, canteenFeet,
  Storeroom, STORE, ControlRoom, controlFeet, Surface, ShelterCrowd, WorryRings, ShoutArcs, Zzz, Tears, RingFlash,
  headAt, BD, GearOn, kidLook,
} from './parts';

// thousand-days: the shot vocabulary. Every shot of the episode is one of these kinds with its own parameters
// (shots.tsx). Each kind keeps something moving inside the frame (a person acting, a light, a counter, a hand), and
// every shot sits inside <Move> (run-in push, pan, hand-held float).

// ======================================================================= helpers (from the bunker-dark pilot)
export const P = (p: Partial<Pose>): Pose => ({ ...basePose, ...p });
export const at = (x: number, y: number, s: number, p: Partial<Pose> = {}): Pose => P({ x, y: y - 140 * s, scale: s, ...p });
export const headPose = (x: number, y: number, sc: number, p: Partial<Pose> = {}): Pose =>
  P({ x, y: y - HEAD.y * sc, scale: sc, armL: { a: 14, b: -6 }, armR: { a: 14, b: -6 }, ...p });
export const push = (t: number, len: number, cx: number, cy: number, z0: number, z1: number) => camT(cx, cy, lerp(z0, z1, easeOut(clamp(t / len))));
type R = { P: (u: number, v: number, w: number) => { x: number; y: number }; back: { y0: number; y1: number }; s: (w: number) => number };
export const feet = (r: R, u: number, w: number, k = 0.5) => {
  const p = r.P(u, 1, w);
  return { x: p.x, y: p.y, s: (k * (r.back.y1 - r.back.y0) * r.s(w)) / 378 };
};
export const SoftSet: React.FC<{ cx: number; cy: number; z: number; dark?: number; blur?: number; children: React.ReactNode }> = ({ cx, cy, z, dark = 0.25, blur = 10, children }) => (
  <g>
    <g filter={`url(#blur${blur})`}><g transform={camT(cx, cy, z)}>{children}</g></g>
    <rect x={-400} y={-400} width={2720} height={1880} fill="#05060C" opacity={dark} />
  </g>
);
export const Hand: React.FC<{ x: number; y: number; ang: number; s?: number; sleeve?: string; skin?: string; glove?: boolean; pale?: number }> = ({ x, y, ang, s = 1, sleeve = BUNKER.juno.jacket, skin = '#211F2A', glove = false }) => (
  <g transform={`translate(${x} ${y}) rotate(${ang}) scale(${s})`}>
    <path d="M 0 0 L -900 0" stroke="#121019" strokeWidth={190} strokeLinecap="round" />
    <path d="M 0 0 L -900 0" stroke={sleeve} strokeWidth={170} strokeLinecap="round" />
    <rect x={-50} y={-92} width={46} height={184} rx={18} fill="#121019" opacity={0.3} />
    <ellipse cx={80} cy={0} rx={96} ry={76} fill={glove ? '#3A3C42' : skin} stroke="#121019" strokeWidth={9} />
    {[-40, -14, 12, 38].map((dy, i) => <ellipse key={i} cx={168} cy={dy} rx={40} ry={16} fill={glove ? '#3A3C42' : skin} stroke="#121019" strokeWidth={7} />)}
    <ellipse cx={60} cy={-74} rx={36} ry={20} fill={glove ? '#3A3C42' : skin} stroke="#121019" strokeWidth={8} transform="rotate(-30 60 -74)" />
  </g>
);
export const Stick: React.FC<{ x: number; y: number; t: number; s?: number; walk?: number; color?: string; slump?: number }> = ({ x, y, t, s = 1, walk = 0, color = SCH.line, slump = 0 }) => {
  const sw = Math.sin(t / 3) * 30 * walk;
  return (
    <g transform={`translate(${x} ${y}) scale(${s})`} stroke={color} strokeWidth={9} fill="none" strokeLinecap="round" strokeLinejoin="round">
      <g transform={`rotate(${slump * 25} 0 0)`}>
        <circle cx={0} cy={-150 + slump * 20} r={36} />
        <path d="M 0 -114 L 0 0" />
        <path d={`M 0 -92 L ${-40 - sw * 0.6} ${-36 + slump * 40} M 0 -92 L ${40 + sw * 0.6} ${-36 + slump * 40}`} />
      </g>
      <path d={`M 0 0 L ${-30 + sw} 104 M 0 0 L ${30 - sw} 104`} />
    </g>
  );
};
export const num = (v: number) => String(Math.round(v));
const FgPost: React.FC<{ x: number; w?: number; c?: string }> = ({ x, w = 130, c = '#0D0F13' }) => (
  <Foreground blur={10}><rect x={x} y={-500} width={w} height={2100} fill={c} /><rect x={x + w * 0.7} y={-500} width={w * 0.12} height={2100} fill="#2A3038" /></Foreground>
);
const FgBox: React.FC<{ x0: number; x1: number; y: number; c?: string }> = ({ x0, x1, y, c = '#121418' }) => (
  <Foreground blur={10}><rect x={x0} y={y} width={x1 - x0} height={1600 - y} fill={c} /><rect x={x0} y={y} width={x1 - x0} height={14} fill="#3A3F48" /></Foreground>
);
export const Beam: React.FC<{ t: number; x: number; y: number; ang: number; sw?: number; len?: number; o?: number; seed?: number }> = ({ t, x, y, ang, sw = 20, len = 1900, o = 0.5, seed = 1 }) => {
  const a = ((ang + sw * Math.sin(t / 9 + seed) + sw * 0.3 * Math.sin(t / 3.7 + seed)) * Math.PI) / 180;
  const p = (k: number) => `${x + Math.cos(a + k) * len} ${y + Math.sin(a + k) * len}`;
  return <g><Cone d={`M ${x} ${y} L ${p(-0.16)} L ${p(0.16)} Z`} o={o} /><Glow x={x + Math.cos(a) * len * 0.5} y={y + Math.sin(a) * len * 0.5} r={420} o={o * 0.7} /></g>;
};

/** The camera's own life over a whole shot: a run-in push from frame 0, a pan, a hand-held float, a lamp flicker. */
export type Mv = { z?: [number, number]; px?: number; py?: number; fl?: number; p?: number; lk?: number; seed?: number };
export const Move: React.FC<ShotProps & { m: Mv; children: React.ReactNode }> = ({ t, len, m, children }) => {
  const { z = [1.05, 1.2], px = 0, py = 0, fl = 10, p = 2.4, lk = 0, seed = 1 } = m;
  // a calm camera: a slow eased push of at most ZMAX, a short pan, a slow float of a few px (no handheld jitter);
  // life comes from what moves inside the frame
  const ZMAX = 0.08, PX = 110, PY = 50, FL = 3.5;
  const dz = clamp(Math.abs(z[1] - z[0]) * 0.35, 0, ZMAX) * Math.sign(z[1] - z[0]);
  const u = 1 - Math.pow(1 - clamp(t / Math.max(1, len)), p);
  const zz = lerp(z[0], z[0] + dz, u);
  const a = Math.min(fl, 14) / 14 * FL;
  const fx = a * (Math.sin(t / 17 + seed) + 0.5 * Math.sin(t / 29 + 2 * seed));
  const fy = a * 0.7 * (Math.sin(t / 21 + 3 * seed) + 0.5 * Math.sin(t / 33 + seed));
  const cx = (v: number, mx: number) => Math.max(-mx, Math.min(mx, v * 0.35));
  const x = 960 + cx(px, PX) * (u - 0.5) + fx;
  const y = 540 + cx(py, PY) * (u - 0.5) + fy;
  const dim = lk > 0 ? lk * (0.5 + 0.5 * Math.sin(t / 2.2 + seed)) * (rnd(seed, Math.floor(t / 3)) > 0.6 ? 1 : 0.35) : 0;
  return (
    <g>
      <g transform={`translate(${x} ${y}) scale(${zz}) translate(-960 -540)`}>{children}</g>
      {dim > 0 ? <rect x={0} y={0} width={1920} height={1080} fill="#000" opacity={dim} /> : null}
    </g>
  );
};
const mvOf = (m: Mv | undefined, seed: number, dir = 1): Mv => ({ z: [1.05, 1.32], px: 380 * dir, fl: 14, seed, ...(m || {}) });

// ======================================================================= the cast beyond the six
export type Who = keyof typeof BUNKER | 'woman' | 'sick' | 'adult' | 'kid';
const EXTRA = {
  woman: inkLook({ jacket: '#C88A2E', hairdo: 'bob', hair: '#2A1C18', leg: '#3A3A44', strings: '#C88A2E' }),
  sick: inkLook({ jacket: '#6A7A8A', hairdo: 'flat', hair: '#3A2A20', leg: '#3A3A44' }),
  adult: inkLook({ jacket: '#8A5A4A', hairdo: 'bob', hair: '#4A3020', leg: '#3A3A44' }),
  kid: kidLook(7),
};
export const Fig: React.FC<{ who: Who; pose: Pose; shadow?: number; rimId?: string; grey?: number }> = ({ who, pose, shadow, rimId, grey = 0 }) => {
  if (who in BUNKER) return <Person who={who as keyof typeof BUNKER} pose={pose} shadow={shadow} rimId={rimId} moodKind={grey > 0 ? 'grey' : undefined} moodK={grey} />;
  const look = (EXTRA as Record<string, ReturnType<typeof inkLook>>)[who];
  return (
    <g>
      <Hero look={look} pose={pose} shadow={shadow ?? 0.5} rimId={rimId} />
      {who === 'woman' ? <GearOn pose={pose} gear={['hardhat', 'clipboard']} /> : null}
    </g>
  );
};
const kidK = (who: Who) => (who === 'pim' || who === 'kid' ? PIM_K : 1);

// ======================================================================= acting: a pose that keeps moving
export type Act =
  | 'idle' | 'talk' | 'wave' | 'point' | 'shrug' | 'walk' | 'run' | 'carry' | 'salute' | 'laugh' | 'cry' | 'yawn' | 'drum'
  | 'limp' | 'tiptoe' | 'turn' | 'shout' | 'nod' | 'count' | 'headshake' | 'wind' | 'sniff' | 'shield' | 'doze' | 'shh'
  | 'ten' | 'slump' | 'cheer' | 'frown' | 'clip' | 'grin' | 'squint' | 'eat' | 'argue' | 'stare' | 'sleep' | 'cough'
  | 'eyesclosed' | 'toss' | 'pinker' | 'hush' | 'think';
type ActOut = { p: Partial<Pose>; dx: number; dy: number };
export const act = (a: Act, t: number, seed = 0): ActOut => {
  const s1 = Math.sin(t / 3 + seed), s2 = Math.sin(t / 5 + seed * 2), s3 = Math.sin(t / 1.7 + seed);
  const breath = 4 * Math.sin(t / 9 + seed);
  const o: ActOut = { p: { headTilt: 3 * s2 }, dx: 0, dy: breath };
  const arms = (aL: number, bL: number, aR: number, bR: number) => ({ armL: { a: aL, b: bL }, armR: { a: aR, b: bR } });
  switch (a) {
    case 'talk': o.p = { ...o.p, ...arms(25 + 15 * s2, 50, 60 + 30 * s1, 60 + 20 * s1), headTilt: 6 * s1 }; break;
    case 'wave': o.p = { ...o.p, ...arms(15, -8, 150 + 25 * s3, 30), expr: 'happy' }; break;
    case 'point': o.p = { ...o.p, ...arms(15, -8, 85 + 5 * s1, 5), handR: 'point' }; break;
    case 'shrug': { const k = Math.max(0, Math.sin(t / 6 + seed)); o.p = { ...o.p, ...arms(40 + 30 * k, 110, 40 + 30 * k, 110), headTilt: 10 * k, expr: 'happy' }; o.dy -= 10 * k; break; }
    case 'walk': case 'eyesclosed': {
      const c = Math.sin(t / 3.2 + seed);
      o.p = { ...o.p, legL: { a: 22 * c, b: -20 * Math.max(0, c) }, legR: { a: -22 * c, b: -20 * Math.max(0, -c) }, ...arms(-20 * c, 20, 20 * c, 20), yaw: 0.7 };
      o.dx = t * 3; o.dy -= Math.abs(c) * 8;
      if (a === 'eyesclosed') o.p = { ...o.p, blink: 1, expr: 'smug', armR: { a: 80, b: 10 } };
      break;
    }
    case 'run': {
      const c = Math.sin(t / 2.2 + seed);
      o.p = { ...o.p, legL: { a: 40 * c, b: -40 - 30 * Math.max(0, c) }, legR: { a: -40 * c, b: -40 - 30 * Math.max(0, -c) }, ...arms(-50 * c, 70, 50 * c, 70), yaw: 0.8, tilt: 12, expr: 'happy' };
      o.dx = t * 9; o.dy -= Math.abs(c) * 14;
      break;
    }
    case 'carry': { const c = Math.sin(t / 2.6); o.p = { ...o.p, ...arms(120, 100, 120, 100), tilt: 10, legL: { a: 30 * c, b: -30 }, legR: { a: -30 * c, b: -30 }, expr: 'worried' }; o.dy -= Math.abs(c) * 12; o.dx = t * 5; break; }
    case 'salute': o.p = { ...o.p, ...arms(15, -8, 140, 150), expr: 'happy', headTilt: -6 + 4 * s1 }; break;
    case 'laugh': o.p = { ...o.p, ...arms(35, 120, 35, 120), expr: 'happy', blink: 0.7, headTilt: -10 + 8 * s3 }; o.dy += 6 * s3; break;
    case 'cry': o.p = { ...o.p, ...arms(110, 140, 110, 140), expr: 'worried', blink: 0.6, headTilt: 12 + 4 * s3 }; break;
    case 'yawn': { const k = Math.max(0, Math.sin(t / 8 + seed)); o.p = { ...o.p, ...arms(15 + 140 * k, 40, 15 + 140 * k, 40), expr: k > 0.3 ? 'shock' : 'tired', blink: k > 0.3 ? 0.8 : 0.3, headTilt: -12 * k }; break; }
    case 'drum': o.p = { ...o.p, ...arms(60 + 35 * s3, 60, 60 - 35 * s3, 60), expr: 'happy', headTilt: 8 * s3 }; o.dy += 4 * s3; break;
    case 'limp': { const c = Math.sin(t / 4); o.p = { ...o.p, legL: { a: 18 * c, b: -10 }, legR: { a: -10 * c, b: -60 }, armL: { a: 30, b: 120 }, expr: 'worried', tilt: 8 * c }; o.dx = t * 2; break; }
    case 'tiptoe': o.p = { ...o.p, ...arms(150 + 10 * s1, 20, 150 - 10 * s1, 20), expr: 'worried', squash: -0.08 - 0.04 * s3 }; o.dy -= 18 + 6 * s1; break;
    case 'turn': o.p = { ...o.p, yaw: kf(t, [[0, -0.7], [14, 0.4]], easeOut), look: kf(t, [[0, -0.8], [14, 0.8]]), expr: t > 10 ? 'shock' : 'neutral' }; break;
    case 'shout': o.p = { ...o.p, ...arms(150 + 10 * s3, 20, 150 - 10 * s3, 20), expr: 'shock', headTilt: -8 + 4 * s3 }; o.dy -= 8 * Math.max(0, s3); break;
    case 'cheer': o.p = { ...o.p, ...arms(160 + 15 * s3, 10, 160 - 15 * s3, 10), expr: 'happy' }; o.dy -= 12 * Math.max(0, s3); break;
    case 'nod': o.p = { ...o.p, headTilt: 10 * Math.max(0, Math.sin(t / 4 + seed)), expr: 'smug', ...arms(25, 60, 25, 60) }; break;
    case 'count': o.p = { ...o.p, ...arms(40, 100, 50 + 10 * Math.max(0, s3), 100), handR: 'point', expr: 'worried', look: 0.3 * s2 }; break;
    case 'headshake': o.p = { ...o.p, yaw: 0.35 * Math.sin(t / 2.5), expr: 'cool', ...arms(25, 60, 25, 60) }; break;
    case 'wind': o.p = { ...o.p, armR: { a: 90 + 40 * Math.sin(t / 2.4), b: 40 + 30 * Math.cos(t / 2.4) }, armL: { a: 140, b: 20 }, expr: 'smug' }; break;
    case 'sniff': o.p = { ...o.p, headTilt: -10 + 6 * s3, expr: 'oops', blink: 0.4 + 0.3 * s2, ...arms(20, -6, 60, 140) }; break;
    case 'shield': o.p = { ...o.p, ...arms(15, -8, 150, 120), expr: 'oops', blink: 0.7, headTilt: 8 + 4 * s1 }; o.dx = -3 * t * 0.2; break;
    case 'doze': { const k = clamp(t / 50); o.p = { ...o.p, headTilt: 25 * k + 4 * s2, blink: k, expr: 'tired', ...arms(40, 90, 40, 90) }; o.dy += 20 * k; break; }
    case 'sleep': o.p = { ...o.p, blink: 1, expr: 'tired', headTilt: 18 + 3 * s2, ...arms(30, 110, 30, 110) }; break;
    case 'shh': case 'hush': o.p = { ...o.p, armR: { a: kf(t, [[0, 20], [12, 135]], easeOut), b: kf(t, [[0, 0], [12, 140]]) }, handR: 'point', expr: 'smug', headTilt: 6 * s2 }; break;
    case 'ten': o.p = { ...o.p, ...arms(110 + 6 * s1, 30, 110 - 6 * s1, 30), expr: 'smug' }; break;
    case 'slump': o.p = { ...o.p, tilt: 10, headTilt: 20 + 4 * s2, expr: 'tired', blink: 0.5, ...arms(5, 0, 5, 0) }; o.dy += 14; break;
    case 'frown': o.p = { ...o.p, expr: 'worried', headTilt: 6 * s2, look: -0.3 + 0.2 * s1, ...arms(40, 110, 40, 100) }; break;
    case 'clip': o.p = { ...o.p, expr: 'neutral', look: 0.3 * s1, ...arms(40, 110, 60 + 8 * s3, 100), headTilt: 8 * s2 }; break;
    case 'grin': o.p = { ...o.p, expr: 'happy', headTilt: -6 + 6 * s1, ...arms(20, 30, 20, 30) }; o.dy -= 6 * Math.max(0, s3); break;
    case 'squint': o.p = { ...o.p, expr: 'smug', blink: 0.55 + 0.25 * s3, headTilt: 8 * s1, yaw: 0.15 * s2 }; break;
    case 'eat': o.p = { ...o.p, armR: { a: 70 + 40 * Math.max(0, s1), b: 120 }, armL: { a: 30, b: 90 }, headTilt: 10, expr: 'neutral' }; break;
    case 'argue': o.p = { ...o.p, ...arms(60 + 40 * s3, 20, 70 + 30 * s1, 30), handR: 'point', expr: 'shock', headTilt: 8 * s3 }; break;
    case 'stare': o.p = { ...o.p, expr: 'tired', blink: 0.2 + 0.2 * Math.max(0, Math.sin(t / 20)), look: 0.1 * s2 }; break;
    case 'cough': { const k = Math.max(0, Math.sin(t / 2.2 + seed)); o.p = { ...o.p, ...arms(15, -8, 100 + 30 * k, 140), expr: 'tired', blink: k, headTilt: 14 * k }; o.dy += 8 * k; break; }
    case 'toss': o.p = { ...o.p, armR: { a: kf(t, [[0, 40], [10, 170], [20, 120]], easeOut), b: 20 }, expr: 'happy' }; break;
    case 'pinker': o.p = { ...o.p, expr: 'happy', headTilt: -6 + 8 * s3, ...arms(30 + 20 * s3, 40, 30 - 20 * s3, 40) }; o.dy -= 8 * Math.max(0, s3); break;
    case 'think': o.p = { ...o.p, expr: 'worried', look: 0.6 * s2, headTilt: 10 * s1, ...arms(25, 120, 90, 150) }; break;
    default: break;
  }
  return o;
};

// ======================================================================= the clock that counts the days
const pad4 = (n: number) => String(Math.max(0, Math.floor(n))).padStart(4, '0');
/** The canteen's day clock: a dial of 1000 days, one hand, a counter window and a painted yellow sun at 1000. */
export const DayClock: React.FC<{ x: number; y: number; r: number; day: number; t: number; sun?: number; blur?: number; glow?: number }> = ({ x, y, r, day, t, sun = 1, blur = 0, glow = 0 }) => {
  const a = ((day / 1000) * 360 * Math.PI) / 180;
  const tick = 1.5 * Math.sin(t * 1.3);
  return (
    <g filter={blur ? `url(#blur${blur})` : undefined}>
      <circle cx={x} cy={y + r * 0.06} r={r * 1.12} fill="#000" opacity={0.3} style={{ filter: 'blur(14px)' }} />
      <circle cx={x} cy={y} r={r * 1.1} fill={BD.metalDark} stroke="#1A1820" strokeWidth={r * 0.04} />
      {Array.from({ length: 12 }, (_, i) => { const b = (i * 30 * Math.PI) / 180; return <circle key={i} cx={x + Math.sin(b) * r * 1.04} cy={y - Math.cos(b) * r * 1.04} r={r * 0.025} fill="#2A2C32" />; })}
      <circle cx={x} cy={y} r={r} fill="#EDE6D6" />
      {Array.from({ length: 40 }, (_, i) => {
        const b = (i * 9 * Math.PI) / 180;
        const big = i % 10 === 0;
        return <path key={i} d={`M ${x + Math.sin(b) * r * (big ? 0.76 : 0.84)} ${y - Math.cos(b) * r * (big ? 0.76 : 0.84)} L ${x + Math.sin(b) * r * 0.93} ${y - Math.cos(b) * r * 0.93}`} stroke="#1A1820" strokeWidth={r * (big ? 0.035 : 0.014)} />;
      })}
      {[[0, '1000'], [90, '250'], [180, '500'], [270, '750']].map(([d, s]) => {
        const b = ((d as number) * Math.PI) / 180;
        return <text key={s as string} x={x + Math.sin(b) * r * 0.6} y={y - Math.cos(b) * r * 0.6 + r * 0.06} textAnchor="middle" fontFamily={FONT.title} fontWeight={800} fontSize={r * 0.15} fill="#1A1820">{s}</text>;
      })}
      {/* the painted sun next to 1000 */}
      <g opacity={sun} transform={`translate(${x + r * 0.27} ${y - r * 0.72})`}>
        {Array.from({ length: 8 }, (_, i) => <path key={i} d={`M 0 0 L ${Math.cos(i * 0.785) * r * 0.1} ${Math.sin(i * 0.785) * r * 0.1}`} stroke="#E9B53A" strokeWidth={r * 0.018} transform={`rotate(${t * 0.8})`} />)}
        <circle cx={0} cy={0} r={r * 0.055} fill="#F2C445" />
        {glow ? <Glow x={0} y={0} r={r * 0.4} o={glow} /> : null}
      </g>
      {/* the counter window */}
      <rect x={x - r * 0.3} y={y + r * 0.22} width={r * 0.6} height={r * 0.2} rx={r * 0.03} fill="#1A1820" />
      <text x={x} y={y + r * 0.375} textAnchor="middle" fontFamily={FONT.title} fontWeight={800} fontSize={r * 0.16} fill="#F6EFE3" letterSpacing={r * 0.02}>{pad4(day)}</text>
      <text x={x} y={y + r * 0.53} textAnchor="middle" fontFamily={FONT.ui} fontWeight={800} fontSize={r * 0.07} fill="#5A5048">DAYS</text>
      {/* the hand */}
      <path d={`M ${x - Math.sin(a) * r * 0.15} ${y + Math.cos(a) * r * 0.15} L ${x + Math.sin(a + tick * 0.004) * r * 0.82} ${y - Math.cos(a + tick * 0.004) * r * 0.82}`} stroke="#1A1820" strokeWidth={r * 0.05} strokeLinecap="round" />
      <circle cx={x} cy={y} r={r * 0.07} fill={BD.rust} />
      <circle cx={x + r * 0.55} cy={y + r * 0.35} r={r * 0.045} fill="#3A3C42" stroke="#1A1820" strokeWidth={r * 0.01} />
      <path d={`M ${x - r * 0.7} ${y - r * 0.55} Q ${x - r * 0.3} ${y - r * 0.85} ${x + r * 0.2} ${y - r * 0.8}`} stroke="#fff" strokeWidth={r * 0.05} opacity={0.3} fill="none" strokeLinecap="round" />
    </g>
  );
};
/** A wall with the big day clock and the winding ladder (the "clock wall" set). */
export const ClockWall: React.FC<{ t: number; day: number; ladder?: boolean; dark?: number; blur?: number; sunGlow?: number }> = ({ t, day, ladder = true, dark = 0.2, blur = 0, sunGlow = 0 }) => (
  <g>
    <rect x={-400} y={-400} width={2720} height={1880} fill={BD.wall} />
    <rect x={-400} y={780} width={2720} height={900} fill={BD.dado} />
    <rect x={-400} y={760} width={2720} height={24} fill={BD.hazard} />
    {[0, 1, 2, 3, 4].map((i) => <rect key={i} x={-300 + i * 560} y={-400} width={40} height={1160} fill={BD.side} />)}
    <rect x={-400} y={-400} width={2720} height={120} fill={BD.ceiling} />
    <path d="M -400 -240 L 2320 -240" stroke={BD.metalDark} strokeWidth={28} />
    <DayClock x={960} y={360} r={250} day={day} t={t} blur={blur} glow={sunGlow} />
    {ladder ? (
      <g>
        <path d="M 1290 1300 L 1250 160 M 1430 1300 L 1390 160" stroke={BD.metal} strokeWidth={26} />
        {Array.from({ length: 9 }, (_, i) => <path key={i} d={`M ${1290 - i * 4} ${1220 - i * 130} L ${1430 - i * 4} ${1220 - i * 130}`} stroke={BD.metalDark} strokeWidth={18} />)}
      </g>
    ) : null}
    <Glow x={1500} y={80} r={600} o={0.5} />
    <Dust t={t} seed={7} x0={300} y0={0} w={1300} h={800} n={30} />
    <rect x={-400} y={-400} width={2720} height={1880} fill="#0A0C18" opacity={dark} />
  </g>
);

// ======================================================================= the steel door at the stair foot (our own set)
export type DoorO = { open?: number; seam?: number; wheel?: number; bolts?: number; light?: number };
export const DoorSet: React.FC<{ t: number; o: DoorO }> = ({ t, o }) => {
  const { open = 0, seam = 0, wheel = 0, bolts = 1, light = 0 } = o;
  const cx = 960, cy = 500, R = 330;
  const dx = -720 * easeOut(open);
  const sx = 1 - 0.55 * easeOut(open);
  return (
    <g>
      <rect x={-400} y={-400} width={2720} height={1880} fill="#55585C" />
      {Array.from({ length: 9 }, (_, i) => <rect key={i} x={-400} y={-400 + i * 240} width={2720} height={6} fill="#4A4D52" />)}
      {Array.from({ length: 14 }, (_, i) => <rect key={`v${i}`} x={-400 + i * 220 + ((i % 2) * 110)} y={-400} width={6} height={1300} fill="#4A4D52" opacity={0.5} />)}
      <rect x={-400} y={880} width={2720} height={800} fill={BD.floor} />
      <rect x={-400} y={870} width={2720} height={18} fill={BD.hazard} />
      {Array.from({ length: 16 }, (_, i) => <path key={`h${i}`} d={`M ${-400 + i * 180} 870 l 60 18`} stroke={BD.hazardDark} strokeWidth={16} />)}
      {/* the opening: stairs going up into light */}
      <circle cx={cx} cy={cy} r={R + 20} fill="#15171B" />
      <clipPath id="doorHole"><circle cx={cx} cy={cy} r={R + 18} /></clipPath>
      <g clipPath="url(#doorHole)">
        <rect x={cx - R} y={cy - R} width={R * 2} height={R * 2} fill={`rgb(${lerp(30, 255, light)},${lerp(32, 246, light)},${lerp(36, 220, light)})`} />
        {Array.from({ length: 10 }, (_, i) => {
          const y = cy + R - i * 62;
          const w = 520 - i * 34;
          return <rect key={i} x={cx - w / 2} y={y} width={w} height={22} fill={light > 0.3 ? '#C8B898' : '#2A2C30'} opacity={1 - i * 0.06} />;
        })}
        <Glow x={cx} y={cy - R} r={600} o={light} />
      </g>
      <circle cx={cx} cy={cy} r={R + 50} fill="none" stroke="#3E4248" strokeWidth={60} />
      <circle cx={cx} cy={cy} r={R + 50} fill="none" stroke="#6A7079" strokeWidth={10} />
      {/* bolt sockets on the frame */}
      {[-0.5, -0.17, 0.17, 0.5].map((f, i) => <rect key={i} x={cx + R + 10} y={cy + f * R * 1.4 - 22} width={80} height={44} rx={8} fill="#1E2024" />)}
      {/* the door leaf */}
      <g transform={`translate(${cx + dx} ${cy}) scale(${sx} 1)`}>
        <circle cx={0} cy={0} r={R} fill="#7A8088" stroke="#2A2D33" strokeWidth={14} />
        <circle cx={0} cy={0} r={R * 0.82} fill="none" stroke="#5E646C" strokeWidth={10} />
        {Array.from({ length: 16 }, (_, i) => { const b = (i * 22.5 * Math.PI) / 180; return <circle key={i} cx={Math.cos(b) * R * 0.91} cy={Math.sin(b) * R * 0.91} r={10} fill="#4E535B" />; })}
        <text x={0} y={-R * 0.45} textAnchor="middle" fontFamily={FONT.title} fontWeight={800} fontSize={70} fill={BD.hazard} opacity={0.85}>12</text>
        {/* bolts */}
        {[-0.5, -0.17, 0.17, 0.5].map((f, i) => {
          const k = clamp(bolts * 4 - i);
          return <rect key={i} x={R * 0.62 + 110 * k - 40} y={f * R * 1.4 - 18} width={150} height={36} rx={8} fill="#C9CED6" stroke="#2A2D33" strokeWidth={6} />;
        })}
        {/* the wheel */}
        <g transform={`rotate(${wheel})`}>
          <circle cx={0} cy={0} r={R * 0.42} fill="none" stroke="#2A2D33" strokeWidth={34} />
          <circle cx={0} cy={0} r={R * 0.42} fill="none" stroke={BD.rust} strokeWidth={22} />
          {[0, 60, 120].map((d) => <path key={d} d={`M ${-Math.cos((d * Math.PI) / 180) * R * 0.42} ${-Math.sin((d * Math.PI) / 180) * R * 0.42} L ${Math.cos((d * Math.PI) / 180) * R * 0.42} ${Math.sin((d * Math.PI) / 180) * R * 0.42}`} stroke="#2A2D33" strokeWidth={22} />)}
          <circle cx={0} cy={0} r={46} fill="#3A3E44" stroke="#1A1C20" strokeWidth={8} />
        </g>
        <path d={`M ${-R * 0.7} ${-R * 0.5} Q ${-R * 0.3} ${-R * 0.85} ${R * 0.2} ${-R * 0.82}`} stroke="#fff" strokeWidth={14} opacity={0.18} fill="none" />
      </g>
      {/* the seam of light */}
      {seam > 0 ? <g><circle cx={cx + dx} cy={cy} r={R + 4} fill="none" stroke="#FFF4D8" strokeWidth={6 + 10 * seam} opacity={seam} /><Glow x={cx + R} y={cy} r={400} o={seam * 0.8} /></g> : null}
      <Glow x={300} y={-100} r={600} o={0.35} />
      <Dust t={t} seed={33} x0={300} y0={100} w={1300} h={800} n={40} o={0.6 + light * 0.4} />
      <rect x={-400} y={-400} width={2720} height={1880} fill="#FFF8E6" opacity={0.5 * light * light} style={{ mixBlendMode: 'screen' }} />
    </g>
  );
};

// ======================================================================= sets in one switch
export type SetName = 'canteen' | 'dorm' | 'store' | 'control' | 'surface' | 'door' | 'clock';
export type SetO = { night?: number; lit?: number; red?: number | 'pulse'; sleepers?: number; tables?: boolean; torch?: number; empty?: number; alarm?: number; screens?: number; gauge?: number; day?: number; ladder?: boolean; door?: DoorO; sunGlow?: number };
export type SoF = SetO | ((t: number, len: number) => SetO);
const soOf = (o: SoF | undefined, t: number, len: number): SetO => (typeof o === 'function' ? o(t, len) : o || {});
const redOf = (r: SetO['red'], t: number) => (r === 'pulse' ? 0.35 + 0.35 * Math.max(0, Math.sin(t / 3)) : r || 0);
export const SetBg: React.FC<{ set: SetName; t: number; o?: SetO; id: string }> = ({ set, t, o = {}, id }) => {
  const red = redOf(o.red, t);
  switch (set) {
    case 'canteen': return <Canteen t={t} id={id} red={red} tables={o.tables} lit={o.lit ?? 1} clock={t} />;
    case 'dorm': return <Dorm t={t} id={id} night={o.night ?? 0} sleepers={o.sleepers ?? 0} red={red} lit={o.lit ?? 1} />;
    case 'store': return <Storeroom t={t} id={id} torch={o.torch ?? 0} empty={o.empty ?? 0.1} red={red} lit={o.lit ?? 1} />;
    case 'control': return <ControlRoom t={t} id={id} alarm={o.alarm ?? 0} gauge={o.gauge ?? 0.4} screens={o.screens ?? 1} lit={o.lit ?? 1} />;
    case 'surface': return <Surface t={t} id={id} red={red} />;
    case 'door': return <DoorSet t={t} o={o.door || {}} />;
    case 'clock': return <ClockWall t={t} day={o.day ?? 720} ladder={o.ladder ?? true} sunGlow={o.sunGlow} />;
    default: return null;
  }
};
/** Feet at (u, w) in a set: x, y of the feet and the figure scale. */
export const footAt = (set: SetName, u: number, w: number) => {
  switch (set) {
    case 'canteen': return canteenFeet(u, w, 0.5);
    case 'dorm': return feet(DORM as unknown as R, u, w, 0.62);
    case 'store': return feet(STORE as unknown as R, u, w, 0.62);
    case 'control': return controlFeet(u, w);
    default: return { x: 200 + u * 1520, y: 760 + w * 320, s: 0.7 + w * 0.9 };
  }
};

// ======================================================================= actors
export type Actor = { who: Who; u: number; w?: number; a?: Act; expr?: Pose['expr']; face?: 1 | -1; yaw?: number; look?: number; back?: boolean; seed?: number; grey?: number; k?: number; walk?: number };
const Actors: React.FC<{ set: SetName; t: number; list: Actor[] }> = ({ set, t, list }) => (
  <g>
    {list.map((c, i) => {
      const f = footAt(set, c.u, c.w ?? 0.7);
      const m = act(c.a || 'idle', t, c.seed ?? i * 1.7);
      const s = f.s * kidK(c.who) * (c.k ?? 1);
      const dir = c.face ?? 1;
      const pose = at(f.x + m.dx * dir * (c.walk ?? (c.a === 'walk' || c.a === 'run' || c.a === 'carry' || c.a === 'eyesclosed' || c.a === 'limp' ? 1 : 0)) * s, f.y + m.dy * s, s, {
        yaw: c.yaw ?? 0.3 * dir, facing: dir, look: c.look ?? 0.4 * dir, expr: c.expr, back: c.back ? 1 : undefined, ...m.p,
        ...(c.expr ? { expr: c.expr } : {}),
      });
      if (m.p.yaw !== undefined && dir === -1) pose.yaw = -Math.abs(pose.yaw);
      return <Fig key={i} who={c.who} pose={pose} grey={c.grey} />;
    })}
  </g>
);

// ======================================================================= crowds
export type CrowdMode = 'none' | 'calm' | 'eat' | 'shout' | 'cheer' | 'yawn' | 'still' | 'argue' | 'weak' | 'turn' | 'shield' | 'look';
const Crowd: React.FC<{ set: SetName; t: number; mode: CrowdMode; seed?: number }> = ({ set, t, mode, seed = 11 }) => {
  if (mode === 'none') return null;
  const react = mode === 'shout' || mode === 'cheer' ? 0.6 + 0.4 * Math.max(0, Math.sin(t / 3)) : mode === 'argue' ? 0.5 + 0.5 * Math.sin(t / 2) : mode === 'weak' ? 0.15 + 0.1 * Math.sin(t / 5) : mode === 'turn' ? kf(t, [[0, 0], [16, 1]]) : mode === 'shield' ? 1 : 0;
  const expr: Pose['expr'] | undefined = mode === 'yawn' || mode === 'weak' ? 'tired' : mode === 'shout' || mode === 'cheer' ? 'happy' : mode === 'argue' || mode === 'shield' || mode === 'turn' ? 'shock' : mode === 'still' ? 'worried' : undefined;
  const calm = mode === 'calm' || mode === 'eat' || mode === 'still' || mode === 'look';
  if (set === 'canteen') {
    return (
      <g>
        <ShelterCrowd rows={[canteenRow(0.3, 0.1, 0.9, 12), canteenRow(0.5, 0.06, 0.94, 11), canteenRow(0.7, 0.04, 0.96, 10)]} t={t} seed={seed} calm={calm} react={react} expr={expr} />
        {CANTEEN_TABLES.map((u, i) => <CanteenTable key={i} u0={u} w0={0.78} w1={1.1} seed={i + 4} />)}
        {mode === 'shout' || mode === 'cheer' ? [[640, 420], [1240, 400], [960, 380]].map(([x, y], i) => <ShoutArcs key={i} x={x} y={y} t={t + i * 7} s={0.8} dir={i % 2 ? -1 : 1} />) : null}
        {mode === 'yawn' ? [[700, 470], [1180, 450]].map(([x, y], i) => <Zzz key={i} x={x} y={y} t={t + i * 9} s={0.6} />) : null}
      </g>
    );
  }
  if (set === 'door') {
    return <ShelterCrowd rows={[{ y: 1000, s: 1.1, x0: -100, x1: 2020, n: 9, back: mode !== 'shield' && mode !== 'turn' }, { y: 1120, s: 1.35, x0: -200, x1: 2120, n: 7, back: mode !== 'shield' && mode !== 'turn' }] as never} t={t} seed={seed} calm={calm} react={react} expr={expr} />;
  }
  return null;
};

// ======================================================================= kind: wide
export type WideO = { set: SetName; so?: SoF; crowd?: CrowdMode; cast?: Actor[]; beam?: [number, number, number]; fg?: 'post' | 'box' | 'crowd' | 'none'; mv?: Mv; seed?: number; dir?: 1 | -1; extra?: (t: number, len: number) => React.ReactNode; over?: (t: number, len: number) => React.ReactNode; shakeAt?: number };
export const wide = (o: WideO): React.FC<ShotProps> => (sp) => (
  <Move {...sp} m={mvOf(o.mv, o.seed ?? 3, o.dir ?? 1)}>{(({ t, len }) => {
    const sh = o.shakeAt !== undefined ? shake(t, o.shakeAt, 10, 12) : { x: 0, y: 0 };
    return (
      <g transform={`translate(${sh.x} ${sh.y})`}>
        <g transform={push(t, len, 960, 520, 1.02, 1.08)}>
          <SetBg set={o.set} t={t + (o.seed ?? 0) * 37} o={soOf(o.so, t, len)} id={`w${o.seed ?? 0}`} />
          <Crowd set={o.set} t={t} mode={o.crowd ?? 'none'} seed={(o.seed ?? 1) + 10} />
          {o.extra ? o.extra(t, len) : null}
          <Actors set={o.set} t={t} list={o.cast || []} />
          {o.beam ? <Beam t={t} x={o.beam[0]} y={o.beam[1]} ang={o.beam[2]} sw={24} o={0.4} seed={o.seed ?? 1} /> : null}
        </g>
        {o.fg === 'post' ? <FgPost x={o.dir === -1 ? 1720 : -80} w={200} c={BD.bunkDark} /> : o.fg === 'box' ? <FgBox x0={o.dir === -1 ? 1450 : -300} x1={o.dir === -1 ? 2300 : 420} y={900} c={BD.crateDark} /> : o.fg === 'crowd' ? <Foreground blur={10}><ShelterCrowd rows={[{ y: 1330, s: 1.5, x0: 1300, x1: 2100, n: 2, back: true }] as never} t={t} seed={27} calm /></Foreground> : null}
        {o.over ? o.over(t, len) : null}
      </g>
    );
  })(sp)}</Move>
);

// ======================================================================= kind: medium (the camera on the first actor)
export type MedO = { set: SetName; so?: SoF; cast: Actor[]; z?: number; mv?: Mv; seed?: number; dir?: 1 | -1; crowd?: CrowdMode; extra?: (t: number, len: number, f: { x: number; y: number; s: number }) => React.ReactNode; over?: (t: number, len: number) => React.ReactNode; fg?: boolean };
export const med = (o: MedO): React.FC<ShotProps> => (sp) => (
  <Move {...sp} m={mvOf(o.mv, o.seed ?? 5, o.dir ?? -1)}>{(({ t, len }) => {
    const c0 = o.cast[0];
    const f = footAt(o.set, c0.u, c0.w ?? 0.7);
    const cx = o.cast.length > 1 ? o.cast.reduce((a, c) => a + footAt(o.set, c.u, c.w ?? 0.7).x, 0) / o.cast.length : f.x;
    const z = o.z ?? 1.85;
    return (
      <g>
        <g transform={camT(cx, f.y - 200 * f.s * kidK(c0.who), kf(t, [[0, z], [len, z * 1.05]]))}>
          <SetBg set={o.set} t={t + (o.seed ?? 0) * 53} o={soOf(o.so, t, len)} id={`m${o.seed ?? 0}`} />
          <Crowd set={o.set} t={t} mode={o.crowd ?? 'none'} seed={(o.seed ?? 1) + 20} />
          <Actors set={o.set} t={t} list={o.cast} />
          {o.extra ? o.extra(t, len, f) : null}
        </g>
        {o.fg ? <FgBox x0={-300} x1={380} y={940} c="#1A1D22" /> : null}
        {o.over ? o.over(t, len) : null}
      </g>
    );
  })(sp)}</Move>
);

// ======================================================================= kind: close-up of a face
export type CuO = { who: Who; set: SetName; so?: SoF; a?: Act; expr?: Pose['expr']; x?: number; sc?: number; yaw?: number; light?: 'green' | 'red' | 'warm' | 'white' | 'dim'; tears?: boolean; zzz?: boolean; worry?: boolean; arcs?: boolean; mv?: Mv; seed?: number; dir?: 1 | -1; bg?: [number, number, number]; extra?: (t: number, len: number, h: { x: number; y: number; s: number }) => React.ReactNode };
export const cu = (o: CuO): React.FC<ShotProps> => (sp) => (
  <Move {...sp} m={mvOf({ z: [1.05, 1.3], px: 260 * (o.dir ?? 1), fl: 12, ...(o.mv || {}) }, o.seed ?? 2)}>{(({ t, len }) => {
    const m = act(o.a || 'idle', t, o.seed ?? 1);
    const sc = (o.sc ?? 4.0) * (o.who === 'pim' ? 0.92 : 1);
    const x = o.x ?? 940;
    const pose = headPose(x, 590 + m.dy * 0.6, sc, { yaw: o.yaw ?? 0.2 * (o.dir ?? 1), look: 0.3, ...m.p, ...(o.expr ? { expr: o.expr } : {}), armL: { a: 14, b: -6 }, armR: { a: 14, b: -6 } });
    const h = headAt(pose);
    const bg = o.bg ?? [1000, 420, 2.2];
    const lc = o.light;
    return (
      <g transform={camT(960, 560, kf(t, [[0, 1.0], [len, 1.04]]))}>
        <SoftSet cx={bg[0]} cy={bg[1]} z={bg[2]} dark={lc === 'dim' ? 0.5 : 0.25}><SetBg set={o.set} t={t + 300} o={soOf(o.so, t, len)} id={`c${o.seed ?? 0}`} /></SoftSet>
        <Fig who={o.who} pose={pose} shadow={0} rimId={(o.dir ?? 1) > 0 ? 'rimR' : 'rimL'} />
        {o.tears ? <Tears x={h.x} y={h.y} t={t} s={h.s} /> : null}
        {o.zzz ? <Zzz x={h.x + 120} y={h.y - 220} t={t} s={2.2} /> : null}
        {o.worry ? <WorryRings x={h.x} y={h.y - 40} t={t} s={3.4} /> : null}
        {o.arcs ? <ShoutArcs x={h.x + 200} y={h.y + 40} t={t} s={2.4} /> : null}
        {o.extra ? o.extra(t, len, h) : null}
        {lc === 'green' ? <rect x={-400} y={-400} width={2720} height={1880} fill="#5CFF9A" opacity={0.16 + 0.05 * Math.sin(t / 2.5)} style={{ mixBlendMode: 'screen' }} /> : null}
        {lc === 'red' ? <rect x={-400} y={-400} width={2720} height={1880} fill={BD.alarm} opacity={0.12 + 0.18 * Math.max(0, Math.sin(t / 3))} style={{ mixBlendMode: 'multiply' }} /> : null}
        {lc === 'warm' ? <Glow x={1500} y={100} r={900} o={0.5 + 0.1 * Math.sin(t / 4)} /> : null}
        {lc === 'white' ? <rect x={-400} y={-400} width={2720} height={1880} fill="#FFF6DA" opacity={0.25 + 0.1 * Math.sin(t / 3)} style={{ mixBlendMode: 'screen' }} /> : null}
        {lc === 'dim' ? <rect x={-400} y={-400} width={2720} height={1880} fill="#0A0C18" opacity={0.2 + 0.1 * Math.sin(t / 5)} /> : null}
      </g>
    );
  })(sp)}</Move>
);

// ======================================================================= kind: the clock (counter runs from → to)
export type ClockO = { from: number; to: number; frame: 'cu' | 'xc' | 'low' | 'macro'; mv?: Mv; seed?: number; sunGlow?: number; blur?: number; hand?: boolean; chip?: string; jump?: boolean; steps?: number[] };
export const clockShot = (o: ClockO): React.FC<ShotProps> => (sp) => (
  <Move {...sp} m={mvOf({ z: [1.05, 1.25], px: -300, fl: 12, ...(o.mv || {}) }, o.seed ?? 4)}>{(({ t, len }) => {
    const u = clamp((t - 4) / Math.max(8, len - 14));
    const st = o.steps;
    const day = st ? st[Math.min(st.length - 1, Math.floor(u * st.length))] : o.jump ? lerp(o.from, o.to, Math.floor(u * 3.999) / 3) : lerp(o.from, o.to, easeOut(u));
    const flip = st ? (Math.floor(u * st.length) !== Math.floor(clamp((t - 5) / Math.max(8, len - 14)) * st.length) ? 1 : 0) : o.jump ? (Math.floor(u * 4) !== Math.floor(clamp((t - 5) / Math.max(8, len - 14)) * 4) ? 1 : 0) : 0;
    const z = o.frame === 'xc' ? 2.1 : o.frame === 'macro' ? 1.7 : o.frame === 'low' ? 0.92 : 1.25;
    const cy = o.frame === 'xc' ? 300 : o.frame === 'low' ? 520 : 400;
    const cxx = o.frame === 'xc' ? 1060 : 960;
    return (
      <g transform={camT(cxx, cy, kf(t, [[0, z], [len, z * 1.08]], easeIn))}>
        <ClockWall t={t} day={day} ladder={o.frame === 'low'} blur={o.blur} sunGlow={o.sunGlow ?? 0} dark={0.15} />
        {o.hand ? <Hand x={lerp(1700, 1240, kf(t, [[0, 0], [12, 1]], easeOut)) + 30 * Math.sin(t / 2.4)} y={460 + 30 * Math.cos(t / 2.4)} ang={200} s={0.7} /> : null}
        {o.frame === 'low' ? <Foreground blur={10}><ShelterCrowd rows={[{ y: 1320, s: 1.6, x0: 0, x1: 1920, n: 6, back: true }] as never} t={t} seed={5} /></Foreground> : null}
        {flip ? <rect x={-400} y={-400} width={2720} height={1880} fill="#FFF6DA" opacity={0.25} /> : null}
        {o.chip ? <DayChip t={t - 4} text={o.chip} /> : null}
      </g>
    );
  })(sp)}</Move>
);

// ======================================================================= kind: title cards
export const title = (lines: [string, string], accent?: string, bg: 'surface' | 'dark' | 'rewind' = 'dark', size = 128): React.FC<ShotProps> => (sp) => (
  <Move {...sp} m={{ z: [1.03, 1.14], px: -260, fl: 10 }}>{(({ t, len }) => (
    <g>
      {bg === 'surface' ? <g transform={camT(960, 560, 1.02)}><Surface t={t} open={0} red={0.3} /></g> : <rect x={-400} y={-400} width={2720} height={1880} fill="#14161B" />}
      {bg === 'rewind' ? Array.from({ length: 18 }, (_, i) => <rect key={i} x={-400 + ((i * 397 + t * 90) % 2720)} y={60 * i} width={300 + (i % 3) * 200} height={6} fill="#F6EFE3" opacity={0.35} />) : null}
      {bg === 'dark' ? <g opacity={0.5}>{[520, 440, 360].map((r, i) => <circle key={r} cx={960} cy={560} r={r} fill="none" stroke={i === 1 ? '#3A3F48' : '#2C3038'} strokeWidth={i === 1 ? 26 : 10} />)}{Array.from({ length: 12 }, (_, i) => { const a = (i / 12) * Math.PI * 2 + t * 0.01; return <circle key={i} cx={960 + 440 * Math.cos(a)} cy={560 + 440 * Math.sin(a)} r={10} fill="#6A707A" />; })}</g> : null}
      {bg !== 'surface' ? <Dust t={t} seed={3} x0={0} y0={0} w={1920} h={1080} n={60} o={0.7} /> : null}
      <TitleCard t={t + 6} lines={lines} accent={accent} accentT={Math.min(30, len - 8)} y={bg === 'surface' ? 175 : 330} size={size} />
    </g>
  ))(sp)}</Move>
);
