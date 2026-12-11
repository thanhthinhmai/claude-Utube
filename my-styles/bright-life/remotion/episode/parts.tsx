import React from 'react';
import {
  ShotProps, Pose, Room, makeRoom, Box, clamp, lerp, rnd, inkLook, Hero, Look, Glow, FloorShadow, FONT,
} from '../../engine';
import { BrightShell, feetAt, hipOf } from '../../engine';

// mood-swipe: a bright office (cream walls over a mint dado, a pale green floor, a glass wall onto the city in the
// day), the boss's glass office, the cast of four in the glossy-ink rig, and the weather that sits over people's heads.

// ======================================================================= the cast
export const HERO = inkLook({ jacket: '#E2A93B', hairdo: 'tuft', hair: '#211F2A', strings: '#F4F1EA', leg: '#3A3F55' });
export const BOSS: Look = { ...inkLook({ jacket: '#3A3F4E', extra: 'suit', hairdo: 'flat', hair: '#DADDE3', leg: '#2A2E3A' }), accent: '#C8323E' };
export const MAYA = inkLook({ jacket: '#E07A5F', hairdo: 'buns', hair: '#3A2620', strings: '#E07A5F', leg: '#3A3F55' });
export const OWEN = inkLook({ jacket: '#2E9C8F', hairdo: 'puff', hair: '#4A3020', strings: '#F4F1EA', leg: '#34384A' });
export const CREW: Look[] = [
  inkLook({ jacket: '#5A7BC4', hairdo: 'bob', hair: '#2A1C18', leg: '#34384A' }),
  inkLook({ jacket: '#8A5CC4', hairdo: 'none', leg: '#34384A' }),
  inkLook({ jacket: '#C94F7C', hairdo: 'puff', hair: '#6A4A30', leg: '#34384A' }),
  inkLook({ jacket: '#4CAF6A', hairdo: 'flat', hair: '#2A1C18', leg: '#34384A' }),
];
export const P: React.FC<{ look: Look; pose: Pose; shadow?: number; rim?: string }> = ({ look, pose, shadow = 0.45, rim = 'soft' }) => (
  <Hero look={look} pose={pose} shadow={shadow} rimId={rim} />
);

// ======================================================================= the calm camera (from the bunker-days template)
export type Mv = { z?: [number, number]; px?: number; py?: number; fl?: number; p?: number; seed?: number };
/** The camera's life over a whole shot: a slow eased push of at most 8 %, a short pan, a float of a few px. */
export const Move: React.FC<ShotProps & { m: Mv; children: React.ReactNode }> = ({ t, len, m, children }) => {
  const { z = [1.04, 1.16], px = 0, py = 0, fl = 10, p = 2.4, seed = 1 } = m;
  const ZMIN = 0.1, ZMAX = 0.15, PX = 160, PY = 60, FL = 3.5;
  const dz = clamp(Math.abs(z[1] - z[0]) * 1.5, ZMIN, ZMAX) * (z[1] < z[0] ? -1 : 1);
  const u = 1 - Math.pow(1 - clamp(t / Math.max(1, len)), p);
  const zz = lerp(z[0], z[0] + dz, u);
  const a = (Math.min(fl, 14) / 14) * FL;
  const fx = a * (Math.sin(t / 17 + seed) + 0.5 * Math.sin(t / 29 + 2 * seed));
  const fy = a * 0.7 * (Math.sin(t / 21 + 3 * seed) + 0.5 * Math.sin(t / 33 + seed));
  const cx = (v: number, mx: number) => Math.max(-mx, Math.min(mx, v));
  const x = 960 + cx(px, PX) * (u - 0.5) + fx;
  const y = 540 + cx(py, PY) * (u - 0.5) + fy;
  return <g transform={`translate(${x} ${y}) scale(${zz}) translate(-960 -540)`}>{children}</g>;
};

// ======================================================================= the city through the glass
/** A daytime city seen through glass: sky, three rows of towers with window grids, a few clouds drifting. */
export const City: React.FC<{ x: number; y: number; w: number; h: number; t: number; id: string }> = ({ x, y, w, h, t, id }) => {
  const rows = [
    { c: '#C9D8E4', base: 0.72, hmin: 0.25, hmax: 0.55, n: 14, s: 11 },
    { c: '#A9BED0', base: 0.86, hmin: 0.3, hmax: 0.7, n: 10, s: 23 },
    { c: '#8EA6BC', base: 1.0, hmin: 0.35, hmax: 0.75, n: 7, s: 37 },
  ];
  return (
    <g>
      <defs>
        <clipPath id={`${id}clip`}><rect x={x} y={y} width={w} height={h} /></clipPath>
        <linearGradient id={`${id}sky`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#8FC3E8" />
          <stop offset="100%" stopColor="#E4F1F8" />
        </linearGradient>
      </defs>
      <g clipPath={`url(#${id}clip)`}>
        <rect x={x} y={y} width={w} height={h} fill={`url(#${id}sky)`} />
        {[0, 1, 2].map((i) => {
          const cxp = x + ((rnd(5, i) * w + t * (0.4 + i * 0.15)) % (w + 300)) - 150;
          const cyp = y + h * (0.12 + 0.12 * i);
          return (
            <g key={i} opacity={0.9}>
              <ellipse cx={cxp} cy={cyp} rx={90} ry={22} fill="#FFFFFF" />
              <ellipse cx={cxp + 40} cy={cyp - 14} rx={50} ry={22} fill="#FFFFFF" />
            </g>
          );
        })}
        {rows.map((r, ri) =>
          Array.from({ length: r.n }).map((_, i) => {
            const bw = (w / r.n) * (0.7 + rnd(r.s, i) * 0.5);
            const bx = x + (i / r.n) * w - bw * 0.1;
            const bh = h * (r.hmin + rnd(r.s + 1, i) * (r.hmax - r.hmin));
            const by = y + h * r.base - bh;
            return (
              <g key={`${ri}-${i}`}>
                <rect x={bx} y={by} width={bw} height={bh + h} fill={r.c} />
                {ri > 0
                  ? Array.from({ length: Math.floor(bh / 26) }).map((__, k) => (
                      <rect key={k} x={bx + 8} y={by + 10 + k * 26} width={bw - 16} height={9} fill="#E8F2F8" opacity={0.55} />
                    ))
                  : null}
              </g>
            );
          }),
        )}
        {/* the glass: two soft diagonal sheens */}
        <polygon points={`${x + w * 0.1},${y} ${x + w * 0.22},${y} ${x + w * 0.08},${y + h} ${x - w * 0.04},${y + h}`} fill="#FFFFFF" opacity={0.18} />
        <polygon points={`${x + w * 0.62},${y} ${x + w * 0.66},${y} ${x + w * 0.52},${y + h} ${x + w * 0.48},${y + h}`} fill="#FFFFFF" opacity={0.14} />
      </g>
    </g>
  );
};

// ======================================================================= props
/** A desk with legs and a contact shadow, a monitor, a mug and a plant or papers: top at v 0.76, depth w..w+dw. */
export const Desk: React.FC<{ r: Room; u: number; w: number; wid?: number; dw?: number; seed?: number; screen?: string }> = ({ r, u, w, wid = 0.16, dw = 0.07, seed = 1, screen = '#BFE3F2' }) => {
  const u0 = u - wid / 2, u1 = u + wid / 2;
  const leg = (uu: number, ww: number) => {
    const a = r.P(uu, 0.79, ww), b = r.P(uu, 1, ww);
    return <path d={`M ${a.x} ${a.y} L ${b.x} ${b.y}`} stroke="#6E7884" strokeWidth={7 * r.s(ww)} strokeLinecap="round" />;
  };
  const m = r.P(u + (rnd(seed, 1) > 0.5 ? 1 : -1) * wid * 0.42, 0.76, w + dw * 0.3);
  const k = r.s(w + dw * 0.3);
  return (
    <g>
      <FloorShadow r={r} u={[u0 - 0.01, u1 + 0.01]} w={[w - 0.005, w + dw + 0.01]} o={0.18} />
      {leg(u0 + 0.01, w + dw - 0.005)}
      {leg(u1 - 0.01, w + dw - 0.005)}
      {leg(u0 + 0.01, w + 0.005)}
      {leg(u1 - 0.01, w + 0.005)}
      <Box r={r} u={[u0, u1]} v={[0.76, 0.79]} w={[w, w + dw]} front="#F4F1EA" top="#FFFFFF" side="#D9D3C3" />
      {/* the monitor on its stand */}
      <rect x={m.x - 4 * k} y={m.y - 40 * k} width={8 * k} height={40 * k} fill="#4A4E5E" />
      <rect x={m.x - 62 * k} y={m.y - 100 * k} width={124 * k} height={72 * k} rx={5 * k} fill="#2A2E3A" />
      <rect x={m.x - 56 * k} y={m.y - 94 * k} width={112 * k} height={60 * k} rx={3 * k} fill={screen} />
      <rect x={m.x - 46 * k} y={m.y - 84 * k} width={60 * k} height={7 * k} fill="#FFFFFF" opacity={0.7} />
      <rect x={m.x - 46 * k} y={m.y - 70 * k} width={80 * k} height={7 * k} fill="#FFFFFF" opacity={0.5} />
      {/* a mug and a little plant */}
      <rect x={m.x + 78 * k} y={m.y - 22 * k} width={18 * k} height={22 * k} rx={3 * k} fill={rnd(seed, 2) > 0.5 ? '#E07A5F' : '#5A7BC4'} />
      {rnd(seed, 3) > 0.4 ? (
        <g>
          <rect x={m.x - 104 * k} y={m.y - 20 * k} width={22 * k} height={20 * k} fill="#C99A6A" />
          <ellipse cx={m.x - 93 * k} cy={m.y - 30 * k} rx={18 * k} ry={14 * k} fill="#5E9E6A" />
        </g>
      ) : (
        <rect x={m.x - 110 * k} y={m.y - 6 * k} width={40 * k} height={6 * k} fill="#FFFFFF" stroke="#C6BFAE" strokeWidth={1} />
      )}
    </g>
  );
};

/** A pendant panel light hanging from the ceiling at (u, w): a cord, a white shade, a warm glow below. */
export const Panel: React.FC<{ r: Room; u: number; w: number }> = ({ r, u, w }) => {
  const a = r.P(u, -0.2, w), b = r.P(u, 0.12, w);
  const k = r.s(w);
  return (
    <g>
      <path d={`M ${a.x} ${a.y} L ${b.x} ${b.y}`} stroke="#6E7884" strokeWidth={2.5 * k} />
      <path d={`M ${b.x - 70 * k} ${b.y + 26 * k} L ${b.x - 40 * k} ${b.y} L ${b.x + 40 * k} ${b.y} L ${b.x + 70 * k} ${b.y + 26 * k} Z`} fill="#F4F1EA" stroke="#2A2630" strokeWidth={3 * k} />
      <ellipse cx={b.x} cy={b.y + 28 * k} rx={60 * k} ry={8 * k} fill="#FFF6D8" />
      <Glow x={b.x} y={b.y + 60 * k} r={180 * k} o={0.35} />
    </g>
  );
};

/** A floor plant in a pot at (u, w). */
export const Plant: React.FC<{ r: Room; u: number; w: number; s?: number; t?: number }> = ({ r, u, w, s = 1, t = 0 }) => {
  const p = r.P(u, 1, w);
  const k = r.s(w) * s;
  const sway = Math.sin(t / 30 + u * 9) * 3;
  return (
    <g>
      <ellipse cx={p.x} cy={p.y + 2} rx={44 * k} ry={10 * k} fill="#000" opacity={0.14} />
      <path d={`M ${p.x - 32 * k} ${p.y - 70 * k} L ${p.x + 32 * k} ${p.y - 70 * k} L ${p.x + 24 * k} ${p.y} L ${p.x - 24 * k} ${p.y} Z`} fill="#F4F1EA" stroke="#2A2630" strokeWidth={3 * k} />
      {[-50, -20, 10, 40, -35, 25].map((a, i) => (
        <ellipse key={i} cx={p.x + Math.sin(((a + sway) * Math.PI) / 180) * 60 * k} cy={p.y - 70 * k - Math.cos((a * Math.PI) / 180) * (70 + (i % 2) * 40) * k} rx={16 * k} ry={46 * k}
          transform={`rotate(${a + sway} ${p.x + Math.sin(((a + sway) * Math.PI) / 180) * 60 * k} ${p.y - 70 * k - Math.cos((a * Math.PI) / 180) * (70 + (i % 2) * 40) * k})`} fill={i % 2 ? '#4E8E5A' : '#5E9E6A'} />
      ))}
    </g>
  );
};

// ======================================================================= the open office
export const OFFICE = makeRoom({ x: 960, y: 470 }, { x0: 360, x1: 1560, y0: 150, y1: 650 }, 3.4);
/** Where the desks of the open office sit: [u, w] of each desk's front edge. */
export const DESKS: [number, number][] = [[0.18, 0.18], [0.5, 0.18], [0.82, 0.18], [0.12, 0.5], [0.42, 0.5], [0.75, 0.5]];

/** The open office: cream walls over a mint dado, a glass wall onto the city at the back, the boss's glass office
 *  on the right wall (its door ajar), panel lights, plants, a clock, a whiteboard, two rows of desks. */
export const Office: React.FC<{ t: number; id?: string; desks?: boolean }> = ({ t, id = 'of', desks = true }) => {
  const r = OFFICE;
  const B = r.back;
  const gx0 = B.x0 + 60, gx1 = B.x1 - 60, gy0 = B.y0 + 40, gy1 = B.y1 - 150;
  return (
    <g>
      <BrightShell r={r} id={id} floor="#CFE0C8" dadoV={0.66} tiles={12} />
      {/* the glass wall: the city behind mullions */}
      <City x={gx0} y={gy0} w={gx1 - gx0} h={gy1 - gy0} t={t} id={`${id}c`} />
      {[0, 1, 2, 3, 4, 5].map((i) => <rect key={i} x={gx0 + (i * (gx1 - gx0)) / 5 - 7} y={gy0} width={14} height={gy1 - gy0} fill="#F4F1EA" stroke="#2A2630" strokeWidth={3} />)}
      <rect x={gx0 - 8} y={gy0 - 10} width={gx1 - gx0 + 16} height={16} fill="#F4F1EA" stroke="#2A2630" strokeWidth={3} />
      <rect x={gx0 - 8} y={gy1 - 4} width={gx1 - gx0 + 16} height={16} fill="#F4F1EA" stroke="#2A2630" strokeWidth={3} />
      {/* the left wall: a whiteboard with notes and a clock */}
      <polygon points={r.Q([[0, 0.22, 0.16], [0, 0.22, 0.42], [0, 0.55, 0.42], [0, 0.55, 0.16]])} fill="#FBFCFD" stroke="#2A2630" strokeWidth={4} />
      {[0.2, 0.27, 0.34].map((w, i) => <polygon key={i} points={r.Q([[0, 0.28, w], [0, 0.28, w + 0.05], [0, 0.36, w + 0.05], [0, 0.36, w]])} fill={['#FFE27A', '#9FD3FF', '#F7A8B8'][i]} />)}
      {(() => { const c = r.P(0, 0.12, 0.05); return <g><circle cx={c.x} cy={c.y} r={22} fill="#F4F1EA" stroke="#2A2630" strokeWidth={4} /><path d={`M ${c.x} ${c.y} L ${c.x} ${c.y - 14} M ${c.x} ${c.y} L ${c.x + 10} ${c.y + 3}`} stroke="#2A2630" strokeWidth={3} /></g>; })()}
      {/* the right wall: the boss's glass office, blinds half down, a door ajar */}
      <polygon points={r.Q([[1, 0.12, 0.08], [1, 0.12, 0.46], [1, 1, 0.46], [1, 1, 0.08]])} fill="#D6E8EE" stroke="#2A2630" strokeWidth={4} opacity={0.9} />
      {[0.16, 0.2, 0.24, 0.28, 0.32].map((v, i) => <polygon key={i} points={r.Q([[1, v, 0.08], [1, v, 0.46], [1, v + 0.025, 0.46], [1, v + 0.025, 0.08]])} fill="#B9C6CE" />)}
      <polygon points={r.Q([[1, 0.12, 0.46], [1, 0.12, 0.6], [1, 1, 0.6], [1, 1, 0.46]])} fill="#E2D8C2" stroke="#2A2630" strokeWidth={4} />
      {(() => { const a = r.P(1, 0.55, 0.57); return <circle cx={a.x} cy={a.y} r={6} fill="#6E7884" />; })()}
      <Plant r={r} u={0.03} w={0.04} s={1.1} t={t} />
      <Plant r={r} u={0.97} w={0.03} s={0.9} t={t} />
      <Plant r={r} u={0.04} w={0.7} s={1.3} t={t} />
      {[0.3, 0.7].map((u) => [0.2, 0.55].map((w) => <Panel key={`${u}${w}`} r={r} u={u} w={w} />))}
      {desks ? DESKS.slice(0, 3).map(([u, w], i) => <Desk key={i} r={r} u={u} w={w} seed={i + 1} />) : null}
    </g>
  );
};
/** The near row of desks: drawn after the people of the back row so they stand behind them. */
export const OfficeNear: React.FC = () => (
  <g>{DESKS.slice(3).map(([u, w], i) => <Desk key={i} r={OFFICE} u={u} w={w} seed={i + 4} />)}</g>
);
/** A person at a desk: feet behind the desk at (u, w), so the desk hides the legs. */
export const atDesk = (u: number, w: number, k = 0.52) => hipOf(feetAt(OFFICE, u, w - 0.01, k));

// ======================================================================= the boss's office
export const BOSSRM = makeRoom({ x: 960, y: 520 }, { x0: 300, x1: 1620, y0: 120, y1: 760 }, 3.0);
/** The boss's office: a window wall onto the city behind the big desk, a shelf of binders, a frame, a plant. */
export const BossOffice: React.FC<{ t: number; id?: string; open?: number }> = ({ t, id = 'bo', open = 0 }) => {
  const r = BOSSRM;
  const B = r.back;
  const gx0 = B.x0 + 260, gx1 = B.x1 - 260, gy0 = B.y0 + 50, gy1 = B.y1 - 230;
  return (
    <g>
      <BrightShell r={r} id={id} wall="#E9E2D0" floor="#C9DCC4" dado="#9EBFAA" dadoV={0.7} tiles={10} />
      <City x={gx0} y={gy0} w={gx1 - gx0} h={gy1 - gy0} t={t} id={`${id}c`} />
      {/* the window: a sliding pane opens by `open` (0..1), so a cloud can leave */}
      <rect x={gx0 + (gx1 - gx0) * 0.5 + open * (gx1 - gx0) * 0.45} y={gy0} width={(gx1 - gx0) * 0.5} height={gy1 - gy0} fill="#DDEFF6" opacity={0.25} />
      {[0, 0.5, 1].map((k, i) => <rect key={i} x={gx0 + k * (gx1 - gx0) - 8} y={gy0} width={16} height={gy1 - gy0} fill="#F4F1EA" stroke="#2A2630" strokeWidth={3} />)}
      <rect x={gx0 - 10} y={gy0 - 12} width={gx1 - gx0 + 20} height={18} fill="#F4F1EA" stroke="#2A2630" strokeWidth={3} />
      <rect x={gx0 - 10} y={gy1 - 4} width={gx1 - gx0 + 20} height={18} fill="#F4F1EA" stroke="#2A2630" strokeWidth={3} />
      {/* a shelf of binders at the left, a framed chart at the right */}
      <rect x={B.x0 + 40} y={B.y0 + 120} width={170} height={300} fill="#C99A6A" stroke="#2A2630" strokeWidth={4} />
      {[0, 1, 2].map((row) => Array.from({ length: 5 }).map((_, i) => <rect key={`${row}${i}`} x={B.x0 + 52 + i * 31} y={B.y0 + 134 + row * 96} width={24} height={80} fill={['#5A7BC4', '#E07A5F', '#E2B13C', '#4CAF6A', '#8A5CC4'][(i + row) % 5]} stroke="#2A2630" strokeWidth={2} />))}
      <rect x={B.x1 - 210} y={B.y0 + 140} width={160} height={120} fill="#FBFCFD" stroke="#2A2630" strokeWidth={5} />
      <path d={`M ${B.x1 - 190} ${B.y0 + 240} L ${B.x1 - 150} ${B.y0 + 210} L ${B.x1 - 110} ${B.y0 + 222} L ${B.x1 - 70} ${B.y0 + 160}`} stroke="#4CAF6A" strokeWidth={6} fill="none" />
      <Plant r={r} u={0.94} w={0.05} s={1.2} t={t} />
      <Panel r={r} u={0.5} w={0.3} />
    </g>
  );
};
/** The boss's big desk across the room at depth w (front edge), drawn in front of him. */
export const BossDesk: React.FC<{ w?: number }> = ({ w = 0.28 }) => {
  const r = BOSSRM;
  return (
    <g>
      <FloorShadow r={r} u={[0.28, 0.72]} w={[w - 0.02, w + 0.1]} o={0.2} />
      <Box r={r} u={[0.28, 0.72]} v={[0.72, 1]} w={[w, w + 0.08]} front="#8A5A3E" top="#B5835E" side="#6E4630" />
      <rect x={r.P(0.36, 0.8, w + 0.08).x} y={r.P(0.36, 0.8, w + 0.08).y} width={r.P(0.64, 0.8, w + 0.08).x - r.P(0.36, 0.8, w + 0.08).x} height={6} fill="#6E4630" />
    </g>
  );
};

// ======================================================================= the weather over people's heads
export type Sky = 'rain' | 'storm' | 'fluffy';
const SKYC: Record<Sky, [string, string]> = { rain: ['#9AA3AE', '#7E8894'], storm: ['#4A4E5E', '#33364A'], fluffy: ['#FFFFFF', '#E6ECF2'] };
const PUFFS: [number, number, number][] = [[-70, 10, 46], [-30, -22, 56], [24, -30, 62], [72, 0, 48], [10, 18, 52], [-40, 22, 40], [50, 24, 40]];
/** A cloud centred at (x, y), scale s. `rain` 0..1 how hard it rains below, `bolt` 0..1 a lightning flash. */
export const Cloud: React.FC<{ x: number; y: number; s?: number; t: number; kind?: Sky; rain?: number; bolt?: number; seed?: number; face?: boolean }> = ({
  x, y, s = 1, t, kind = 'rain', rain = 0, bolt = 0, seed = 1, face = false,
}) => {
  const [c, cs] = SKYC[kind];
  const bob = Math.sin(t / 11 + seed) * 4;
  return (
    <g transform={`translate(${x} ${y + bob}) scale(${s})`}>
      {rain > 0
        ? Array.from({ length: 12 }).map((_, i) => {
            const rx = -80 + i * 15 + rnd(seed, i) * 8;
            const ph = ((t * 9 + rnd(seed, i + 20) * 120) % 120);
            return <path key={i} d={`M ${rx} ${30 + ph} l -4 22`} stroke="#6FA8DC" strokeWidth={5} strokeLinecap="round" opacity={rain * (1 - ph / 140)} />;
          })
        : null}
      {bolt > 0 ? <path d="M 4 30 L -18 92 L 6 88 L -12 150 L 36 70 L 10 74 L 26 30 Z" fill="#FFE27A" stroke="#2A2630" strokeWidth={4} opacity={bolt} /> : null}
      {PUFFS.map(([px, py, pr], i) => <circle key={`o${i}`} cx={px} cy={py} r={pr + 6} fill="#2A2630" />)}
      {PUFFS.map(([px, py, pr], i) => <circle key={`f${i}`} cx={px} cy={py} r={pr} fill={i > 3 ? cs : c} />)}
      <ellipse cx={-10} cy={-34} rx={40} ry={12} fill="#FFFFFF" opacity={kind === 'storm' ? 0.12 : 0.45} />
      {face ? (
        <g>
          <circle cx={-18} cy={4} r={5} fill="#2A2630" />
          <circle cx={18} cy={4} r={5} fill="#2A2630" />
          <path d={kind === 'fluffy' ? 'M -12 18 Q 0 28 12 18' : 'M -12 24 Q 0 14 12 24'} stroke="#2A2630" strokeWidth={4} fill="none" strokeLinecap="round" />
        </g>
      ) : null}
    </g>
  );
};

/** A small sun at (x, y): it pops in over `pop` frames from `t0`, its rays turn. */
export const Sun: React.FC<{ x: number; y: number; s?: number; t: number; t0?: number; pop?: number }> = ({ x, y, s = 1, t, t0 = 0, pop = 8 }) => {
  const k = clamp((t - t0) / pop);
  const sc = s * (k < 1 ? k * (1 + 0.3 * Math.sin(k * Math.PI)) : 1);
  if (sc <= 0) return null;
  return (
    <g transform={`translate(${x} ${y}) scale(${sc}) rotate(${t * 2})`}>
      <circle r={110} fill="#FFE27A" opacity={0.25} />
      {Array.from({ length: 10 }).map((_, i) => <path key={i} d="M 0 -58 L 0 -84" transform={`rotate(${i * 36})`} stroke="#F2B53C" strokeWidth={9} strokeLinecap="round" />)}
      <circle r={46} fill="#FFD84A" stroke="#2A2630" strokeWidth={5} />
      <circle r={30} fill="#FFE98A" opacity={0.7} />
    </g>
  );
};

/** The swipe's trail: a bright arc that draws on from u0 to u1 of `dur` frames and fades. Points along the path. */
export const Streak: React.FC<{ pts: [number, number][]; t: number; t0: number; dur?: number; w?: number }> = ({ pts, t, t0, dur = 8, w = 26 }) => {
  const k = clamp((t - t0) / dur);
  const fade = clamp(1 - (t - t0 - dur) / 10);
  if (k <= 0 || fade <= 0) return null;
  const n = Math.max(2, Math.ceil(k * pts.length));
  const d = pts.slice(0, n).map((p, i) => `${i ? 'L' : 'M'} ${p[0]} ${p[1]}`).join(' ');
  return (
    <g opacity={fade}>
      <path d={d} stroke="#FFFFFF" strokeWidth={w * 1.8} fill="none" strokeLinecap="round" strokeLinejoin="round" opacity={0.35} />
      <path d={d} stroke="#FFF3C4" strokeWidth={w} fill="none" strokeLinecap="round" strokeLinejoin="round" />
      {[0.3, 0.6, 0.9].map((q, i) => { const p = pts[Math.min(n - 1, Math.floor(q * (n - 1)))]; return <path key={i} d={`M ${p[0]} ${p[1] - 30} l 30 -12 M ${p[0]} ${p[1] + 30} l 30 12`} stroke="#FFF3C4" strokeWidth={6} strokeLinecap="round" />; })}
    </g>
  );
};
/** An arc of `n` points from (x0, y0) to (x1, y1), bulging by `bulge` px. */
export const arc = (x0: number, y0: number, x1: number, y1: number, bulge = -80, n = 16): [number, number][] =>
  Array.from({ length: n }).map((_, i) => {
    const u = i / (n - 1);
    return [lerp(x0, x1, u), lerp(y0, y1, u) + bulge * 4 * u * (1 - u)];
  });
