import React from 'react';
import { makeRoom, Box, Room, Pt } from '../room';
import { rnd, clamp, lerp } from '../anim';
import { CrowdRow } from '../ink';
import { FONT } from '../fonts';

// The school in a snowstorm (added for "snowed-in"), in the long-form story palette: bright, flat, cream walls over a
// mint dado with a mustard stripe, pale tiled floors, white fluorescent panels, yellow-black hazard stripes in the
// basement. Each set is a one-point room from the room kit. `dark` (0..1) is the power cut: the lights go, a navy
// veil comes down, a red emergency lamp stays on. Snow falls outside every window.

export const PAL = { wall: '#EFE7D4', wallSide: '#E2D8C2', dado: '#A8C8B2', dadoSide: '#98B8A2', stripe: '#E2B13C', floor: '#D9D3C3', floorLine: '#C6BFAE', ceiling: '#F3EEE2', panel: '#FFFFF4', line: '#2A2630', metal: '#9AA3AE', metalDark: '#6E7884', concrete: '#B9BDB2', concreteSide: '#A9AEA2' };

const BODY_H = 378;
const LEG = 196;
/** A crowd row across the floor at depth w, from u0 to u1, k = person height as a share of the room height. */
export const rowAt = (r: Room, w: number, u0: number, u1: number, n: number, k = 0.5, back = false): CrowdRow => {
  const a = r.P(u0, 1, w);
  const b = r.P(u1, 1, w);
  return { y: a.y, s: (k * (r.back.y1 - r.back.y0) * r.s(w)) / BODY_H, x0: a.x, x1: b.x, n, back };
};
/** A person's feet and scale on the floor at (u, w). */
export const feetAt = (r: Room, u: number, w: number, k = 0.5) => {
  const p = r.P(u, 1, w);
  return { x: p.x, y: p.y, s: (k * (r.back.y1 - r.back.y0) * r.s(w)) / BODY_H };
};
export const hipOf = (f: { x: number; y: number; s: number }) => ({ x: f.x, y: f.y - LEG * f.s, scale: f.s });

/** The walls (cream over a mint dado, a mustard stripe), floor (pale tiles), ceiling (light panels). */
export const BrightShell: React.FC<{ r: Room; id: string; wall?: string; side?: string; dado?: string; dadoSide?: string; floor?: string; dadoV?: number; panels?: boolean; tiles?: number }> = ({
  r, id, wall = PAL.wall, side = PAL.wallSide, dado = PAL.dado, dadoSide = PAL.dadoSide, floor = PAL.floor, dadoV = 0.62, panels = true, tiles = 10,
}) => {
  const { P, Q, back: B } = r;
  const fl: React.ReactNode[] = [];
  for (let i = 1; i < tiles; i++) {
    const a = P(i / tiles, 1, 0);
    const b = P(i / tiles, 1, 1.2);
    fl.push(<path key={`a${i}`} d={`M ${a.x} ${a.y} L ${b.x} ${b.y}`} stroke={PAL.floorLine} strokeWidth={2} />);
  }
  for (let j = 1; j < 16; j++) {
    const w = j / 14;
    const a = P(-0.5, 1, w);
    const b = P(1.5, 1, w);
    fl.push(<path key={`b${j}`} d={`M ${a.x} ${a.y} L ${b.x} ${b.y}`} stroke={PAL.floorLine} strokeWidth={2} />);
  }
  const dv = dadoV;
  return (
    <g>
      <defs>
        <linearGradient id={`${id}sh`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#000" stopOpacity={0} />
          <stop offset="100%" stopColor="#000" stopOpacity={0.12} />
        </linearGradient>
      </defs>
      <rect x={-1500} y={-1500} width={5000} height={4000} fill={PAL.ceiling} />
      <polygon points={Q([[0, 1, 0], [1, 1, 0], [1, 1, 1.4], [0, 1, 1.4]])} fill={floor} />
      <polygon points={Q([[-2, 1, 0], [3, 1, 0], [3, 1, 1.4], [-2, 1, 1.4]])} fill={floor} />
      {fl}
      {/* side walls: cream above, mint dado below, the mustard stripe between */}
      {[0, 1].map((u) => (
        <g key={u}>
          <polygon points={Q([[u, 0, 0], [u, 0, 1.4], [u, dv, 1.4], [u, dv, 0]])} fill={side} />
          <polygon points={Q([[u, dv, 0], [u, dv, 1.4], [u, 1, 1.4], [u, 1, 0]])} fill={dadoSide} />
          <polygon points={Q([[u, dv - 0.012, 0], [u, dv - 0.012, 1.4], [u, dv + 0.012, 1.4], [u, dv + 0.012, 0]])} fill={PAL.stripe} />
          <polygon points={Q([[u, 0.975, 0], [u, 0.975, 1.4], [u, 1, 1.4], [u, 1, 0]])} fill="#8A9A8E" />
        </g>
      ))}
      <polygon points={Q([[0, 0, 0], [1, 0, 0], [1, 0, 1.4], [0, 0, 1.4]])} fill={PAL.ceiling} />
      {panels
        ? [0.15, 0.4, 0.7, 1.05].map((w, i) => (
            <g key={`p${i}`}>
              <polygon points={Q([[0.3, 0, w], [0.7, 0, w], [0.7, 0, w + 0.06], [0.3, 0, w + 0.06]])} fill={PAL.panel} stroke="#D8D2C2" strokeWidth={3} />
            </g>
          ))
        : null}
      <rect x={B.x0} y={B.y0} width={B.x1 - B.x0} height={(B.y1 - B.y0) * dv} fill={wall} />
      <rect x={B.x0} y={B.y0 + (B.y1 - B.y0) * dv} width={B.x1 - B.x0} height={(B.y1 - B.y0) * (1 - dv)} fill={dado} />
      <rect x={B.x0} y={B.y0 + (B.y1 - B.y0) * dv - 5} width={B.x1 - B.x0} height={10} fill={PAL.stripe} />
      <rect x={B.x0} y={B.y1 - 10} width={B.x1 - B.x0} height={10} fill="#8A9A8E" />
      <polygon points={Q([[0, 1, 0], [1, 1, 0], [1, 1, 1.4], [0, 1, 1.4]])} fill={`url(#${id}sh)`} opacity={0.6} />
      <path d={`M ${B.x0} ${B.y0} L ${B.x1} ${B.y0} L ${B.x1} ${B.y1} L ${B.x0} ${B.y1} Z`} stroke="#00000018" strokeWidth={3} fill="none" />
    </g>
  );
};

/** A window onto the storm: a pale grey-blue sky, falling snow, a drift banked up `drift` (0..1) of its height. */
export const SnowWindow: React.FC<{ x: number; y: number; w: number; h: number; t: number; drift?: number; id: string; dusk?: number; cols?: number }> = ({ x, y, w, h, t, drift = 0.25, id, dusk = 0, cols = 2 }) => (
  <g>
    <defs>
      <clipPath id={`${id}c`}><rect x={x} y={y} width={w} height={h} /></clipPath>
      <linearGradient id={`${id}g`} x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stopColor={dusk ? '#6E7A9A' : '#C9D6E2'} />
        <stop offset="100%" stopColor={dusk ? '#A9A2B8' : '#EEF2F4'} />
      </linearGradient>
    </defs>
    <g clipPath={`url(#${id}c)`}>
      <rect x={x} y={y} width={w} height={h} fill={`url(#${id}g)`} />
      {Array.from({ length: Math.round(w * h / 2400) }).map((_, i) => {
        const fx = x + ((rnd(i, 1) * w + Math.sin((t + i * 7) / 13) * 14) % w);
        const fy = y + ((rnd(i, 2) * h + t * (1.4 + rnd(i, 3) * 1.6)) % h);
        return <circle key={i} cx={fx} cy={fy} r={1.5 + rnd(i, 4) * 2.5} fill="#FFFFFF" opacity={0.9} />;
      })}
      <path d={`M ${x} ${y + h} L ${x} ${y + h * (1 - drift) + 10} Q ${x + w * 0.3} ${y + h * (1 - drift) - 8} ${x + w * 0.6} ${y + h * (1 - drift) + 4} Q ${x + w * 0.85} ${y + h * (1 - drift) + 12} ${x + w} ${y + h * (1 - drift) - 6} L ${x + w} ${y + h} Z`} fill="#FBFCFD" />
    </g>
    <rect x={x} y={y} width={w} height={h} fill="none" stroke="#7E8894" strokeWidth={10} />
    {Array.from({ length: cols - 1 }).map((_, i) => <rect key={i} x={x + (w * (i + 1)) / cols - 4} y={y} width={8} height={h} fill="#7E8894" />)}
    <rect x={x - 8} y={y + h} width={w + 16} height={10} fill="#C8C2B2" />
  </g>
);

/** A row of lockers along a side wall from depth w0 to w1. */
const Lockers: React.FC<{ r: Room; u: number; w0: number; w1: number; n: number; c: string }> = ({ r, u, w0, w1, n, c }) => (
  <g>
    {Array.from({ length: n }).map((_, i) => {
      const a = lerp(w0, w1, i / n);
      const b = lerp(w0, w1, (i + 1) / n);
      return (
        <g key={i}>
          <polygon points={r.Q([[u, 0.3, a], [u, 0.3, b], [u, 0.97, b], [u, 0.97, a]])} fill={i % 2 ? c : shade(c)} stroke="#2A2630" strokeWidth={2} />
          {[0.36, 0.4, 0.44].map((v, k) => <polygon key={k} points={r.Q([[u, v, a + (b - a) * 0.25], [u, v, b - (b - a) * 0.25], [u, v + 0.012, b - (b - a) * 0.25], [u, v + 0.012, a + (b - a) * 0.25]])} fill="#2A2630" opacity={0.5} />)}
          <polygon points={r.Q([[u, 0.6, b - (b - a) * 0.2], [u, 0.6, b - (b - a) * 0.12], [u, 0.66, b - (b - a) * 0.12], [u, 0.66, b - (b - a) * 0.2]])} fill="#D8DCE0" />
        </g>
      );
    })}
  </g>
);
const shade = (hex: string) => {
  const n = parseInt(hex.slice(1), 16);
  return `#${[(n >> 16) & 255, (n >> 8) & 255, n & 255].map((v) => Math.round(v * 0.9).toString(16).padStart(2, '0')).join('')}`;
};

/** The power cut: a navy veil and a red emergency glow. */
export const PowerCut: React.FC<{ dark: number; t: number; at?: Pt }> = ({ dark, t, at = { x: 960, y: 300 } }) =>
  dark > 0 ? (
    <g>
      <rect x={-1500} y={-1500} width={5000} height={4000} fill="#0A1030" opacity={0.78 * dark} style={{ mixBlendMode: 'multiply' }} />
      <rect x={-1500} y={-1500} width={5000} height={4000} fill="#060818" opacity={0.35 * dark} />
      <circle cx={at.x} cy={at.y} r={520} fill="url(#g3red)" opacity={dark * (0.4 + 0.15 * Math.sin(t / 3))} style={{ mixBlendMode: 'screen' }} />
    </g>
  ) : null;

// ---------- the corridor ----------
export const CORRIDOR = makeRoom({ x: 960, y: 470 }, { x0: 800, x1: 1120, y0: 360, y1: 580 }, 7);
/** The long hallway: lockers both sides, the glass doors at the far end onto the snow, a vending machine near on the right. */
export const Corridor: React.FC<{ t: number; id?: string; drift?: number; vending?: boolean; dark?: number }> = ({ t, id = 'cor', drift = 0.4, vending = false, dark = 0 }) => {
  const r = CORRIDOR;
  const B = r.back;
  return (
    <g>
      <BrightShell r={r} id={id} tiles={6} />
      <SnowWindow x={B.x0 + 30} y={B.y0 + 20} w={B.x1 - B.x0 - 60} h={(B.y1 - B.y0) - 30} t={t} drift={drift} id={`${id}d`} cols={2} />
      <Lockers r={r} u={0} w0={0.05} w1={0.78} n={14} c="#5A86B8" />
      <Lockers r={r} u={1} w0={0.05} w1={0.48} n={9} c="#5A86B8" />
      <Lockers r={r} u={1} w0={0.64} w1={0.9} n={4} c="#5A86B8" />
      {/* a notice board and an exit sign */}
      <polygon points={r.Q([[1, 0.2, 0.55], [1, 0.2, 0.68], [1, 0.45, 0.68], [1, 0.45, 0.55]])} fill="#B8875A" stroke="#6A4A30" strokeWidth={3} />
      {[0, 1, 2].map((k) => <polygon key={k} points={r.Q([[1, 0.24 + k * 0.06, 0.57 + k * 0.03], [1, 0.24 + k * 0.06, 0.61 + k * 0.03], [1, 0.28 + k * 0.06, 0.61 + k * 0.03], [1, 0.28 + k * 0.06, 0.57 + k * 0.03]])} fill={['#F4EEE0', '#FFD25A', '#9FD0E8'][k]} />)}
      <rect x={930} y={330} width={60} height={22} rx={3} fill="#1E6A3A" />
      <text x={960} y={347} textAnchor="middle" fontFamily={FONT.ui} fontSize={15} fill="#9CFFB8">EXIT</text>
      {vending ? <VendingSide r={r} t={t} /> : null}
      <PowerCut dark={dark} t={t} at={{ x: 960, y: 360 }} />
    </g>
  );
};
/** The vending machine against the corridor's right wall, near the camera. */
const VendingSide: React.FC<{ r: Room; t: number }> = ({ r }) => (
  <g>
    <Box r={r} u={[0.86, 1]} v={[0.25, 1]} w={[0.5, 0.62]} front="#C8343E" side="#A82A33" top="#D84A52" />
    <polygon points={r.Q([[0.86, 0.3, 0.505], [0.86, 0.3, 0.6], [0.86, 0.8, 0.6], [0.86, 0.8, 0.505]])} fill="#2A3A4E" />
    {[0, 1, 2, 3].map((row) =>
      [0, 1, 2].map((c) => <polygon key={`${row}${c}`} points={r.Q([[0.86, 0.33 + row * 0.115, 0.515 + c * 0.028], [0.86, 0.33 + row * 0.115, 0.535 + c * 0.028], [0.86, 0.4 + row * 0.115, 0.535 + c * 0.028], [0.86, 0.4 + row * 0.115, 0.515 + c * 0.028]])} fill={['#E2B13C', '#4CAF6A', '#E8833A', '#5AB0D6'][(row + c) % 4]} />),
    )}
  </g>
);

// ---------- the basement ----------
export const BASEMENT = makeRoom({ x: 960, y: 500 }, { x0: 560, x1: 1360, y0: 300, y1: 760 }, 3);
/** The boiler room: concrete, pipes along the ceiling, the generator in the middle of the back wall, hazard stripes. */
export const Basement: React.FC<{ t: number; id?: string; dark?: number; shake?: number; smoke?: number; gaugeP?: number }> = ({ t, id = 'bas', dark = 0, shake = 0, smoke = 0 }) => {
  const r = BASEMENT;
  const B = r.back;
  const sx = shake ? Math.sin(t * 3.1) * 4 * shake : 0;
  return (
    <g>
      <BrightShell r={r} id={id} wall="#E4E0CE" side="#D2CEBC" dado="#9CB0A0" dadoSide="#8EA292" floor="#BDBDB0" dadoV={0.55} panels={false} tiles={8} />
      {/* pipes */}
      {[0.06, 0.11].map((v, i) => <polygon key={i} points={r.Q([[0, v, 0], [1, v, 0], [1, v + 0.025, 0], [0, v + 0.025, 0]])} fill={i ? '#C86A3A' : PAL.metal} />)}
      {[0.06, 0.12].map((v, i) => <polygon key={`s${i}`} points={r.Q([[0, v, 0], [0, v, 1.2], [0, v + 0.025, 1.2], [0, v + 0.025, 0]])} fill={i ? '#C86A3A' : PAL.metal} />)}
      {/* hazard stripes on the floor in front of the generator */}
      <polygon points={r.Q([[0.25, 1, 0.02], [0.75, 1, 0.02], [0.75, 1, 0.32], [0.25, 1, 0.32]])} fill="#E2B13C" />
      {Array.from({ length: 12 }).map((_, i) => <polygon key={i} points={r.Q([[0.25 + i * 0.042, 1, 0.02], [0.27 + i * 0.042, 1, 0.02], [0.25 + i * 0.042, 1, 0.32], [0.23 + i * 0.042, 1, 0.32]])} fill="#2A2630" />)}
      <polygon points={r.Q([[0.27, 1, 0.04], [0.73, 1, 0.04], [0.73, 1, 0.3], [0.27, 1, 0.3]])} fill="#A9AA9E" />
      {/* the generator */}
      <g transform={`translate(${sx} 0)`}>
        <Box r={r} u={[0.3, 0.7]} v={[0.42, 1]} w={[0.06, 0.26]} front="#3E7A5A" side="#2E6048" top="#4E8A6A" />
        {(() => {
          const a = r.P(0.3, 0.42, 0.26);
          const b = r.P(0.7, 1, 0.26);
          const w = b.x - a.x;
          const h = b.y - a.y;
          return (
            <g>
              {Array.from({ length: 7 }).map((_, i) => <rect key={i} x={a.x + w * 0.08} y={a.y + h * (0.12 + i * 0.07)} width={w * 0.4} height={h * 0.035} rx={4} fill="#244A38" />)}
              <rect x={a.x + w * 0.58} y={a.y + h * 0.12} width={w * 0.32} height={h * 0.3} rx={8} fill="#E8E2D2" stroke="#2A2630" strokeWidth={4} />
              <text x={a.x + w * 0.74} y={a.y + h * 0.31} textAnchor="middle" fontFamily={FONT.ui} fontSize={h * 0.09} fill="#2A2630">GEN-2</text>
              <circle cx={a.x + w * 0.66} cy={a.y + h * 0.6} r={h * 0.05} fill="#2A2630" />
              <circle cx={a.x + w * 0.82} cy={a.y + h * 0.6} r={h * 0.05} fill={dark < 0.5 ? '#4CFF7A' : '#5A2A2A'} />
              {/* pull cord */}
              <path d={`M ${a.x + w * 0.66} ${a.y + h * 0.6} Q ${a.x + w * 0.6} ${a.y + h * 0.8} ${a.x + w * 0.52} ${a.y + h * 0.78}`} stroke="#2A2630" strokeWidth={4} fill="none" />
              <rect x={a.x + w * 0.46} y={a.y + h * 0.75} width={w * 0.08} height={h * 0.05} rx={6} fill="#C8343E" />
            </g>
          );
        })()}
        {/* the fuel tank and its line */}
        <Box r={r} u={[0.76, 0.9]} v={[0.6, 1]} w={[0.04, 0.18]} front="#C8343E" side="#A82A33" top="#D84A52" />
        <path d={`M ${r.P(0.76, 0.85, 0.12).x} ${r.P(0.76, 0.85, 0.12).y} Q ${r.P(0.73, 0.9, 0.2).x} ${r.P(0.73, 0.9, 0.2).y} ${r.P(0.7, 0.85, 0.2).x} ${r.P(0.7, 0.85, 0.2).y}`} stroke="#2A2630" strokeWidth={8} fill="none" />
      </g>
      {/* shelves on the left wall */}
      {[0.35, 0.55, 0.75].map((v, i) => <polygon key={i} points={r.Q([[0, v, 0.1], [0, v, 0.6], [0.04, v, 0.6], [0.04, v, 0.1]])} fill="#8A6A4A" />)}
      {[0, 1, 2, 3, 4].map((i) => <polygon key={`b${i}`} points={r.Q([[0, 0.48, 0.12 + i * 0.09], [0, 0.48, 0.18 + i * 0.09], [0, 0.55, 0.18 + i * 0.09], [0, 0.55, 0.12 + i * 0.09]])} fill={['#C9A46A', '#B8875A', '#9AA3AE'][i % 3]} />)}
      {/* a bare bulb */}
      <path d={`M 960 ${B.y0 - 160} L 960 ${B.y0 - 40}`} stroke="#2A2630" strokeWidth={3} />
      <circle cx={960} cy={B.y0 - 30} r={14} fill={dark > 0.5 ? '#6A6458' : '#FFF4C8'} />
      {dark < 0.5 ? <circle cx={960} cy={B.y0 - 30} r={240} fill="url(#g3warm)" opacity={0.35} style={{ mixBlendMode: 'screen' }} /> : null}
      {smoke > 0
        ? Array.from({ length: 6 }).map((_, i) => {
            const k = (t * 0.04 + i / 6) % 1;
            const p = r.P(0.62, 0.42, 0.14);
            return <circle key={i} cx={p.x + Math.sin(i * 2 + t / 9) * 30 * k} cy={p.y - 260 * k} r={30 + 80 * k} fill="#5A5A5A" opacity={smoke * 0.5 * (1 - k)} />;
          })
        : null}
      <PowerCut dark={dark} t={t} at={{ x: 960, y: B.y0 }} />
    </g>
  );
};

// ---------- the cafeteria ----------
export const CAFE = makeRoom({ x: 960, y: 440 }, { x0: 380, x1: 1540, y0: 240, y1: 660 }, 3.6);
/** The cafeteria: long tables running toward the back, the serving counter and the kitchen door on the back wall. */
export const Cafeteria: React.FC<{ t: number; id?: string; tables?: boolean }> = ({ t, id = 'caf', tables = true }) => {
  const r = CAFE;
  const B = r.back;
  return (
    <g>
      <BrightShell r={r} id={id} dadoV={0.6} />
      {[0, 1, 2].map((i) => <SnowWindow key={i} x={B.x0 + 60 + i * 240} y={B.y0 + 40} w={190} h={150} t={t + i * 20} drift={0.35} id={`${id}w${i}`} />)}
      {/* the serving counter, trays, the kitchen door */}
      <Box r={r} u={[0.62, 0.98]} v={[0.68, 1]} w={[0.0, 0.08]} front="#B8BEC6" side="#9AA3AE" top="#D8DCE0" />
      {[0.66, 0.74, 0.82, 0.9].map((u, i) => <polygon key={i} points={r.Q([[u, 0.68, 0.02], [u + 0.06, 0.68, 0.02], [u + 0.06, 0.68, 0.06], [u, 0.68, 0.06]])} fill={['#E8833A', '#E2B13C', '#4CAF6A', '#C8343E'][i]} />)}
      <rect x={B.x1 - 300} y={B.y0 + 30} width={220} height={150} fill="#D8DCE0" stroke="#7E8894" strokeWidth={6} />
      <text x={B.x1 - 190} y={B.y0 + 70} textAnchor="middle" fontFamily={FONT.ui} fontSize={24} fill="#2A2630">MENU</text>
      {[0, 1, 2].map((k) => <rect key={k} x={B.x1 - 270} y={B.y0 + 90 + k * 26} width={160 - k * 30} height={10} fill="#7E8894" />)}
      {tables
        ? [0.12, 0.42, 0.72].map((u, i) => (
            <g key={i}>
              <Box r={r} u={[u, u + 0.16]} v={[0.82, 0.86]} w={[0.15, 1.1]} front="#E8E4DA" side="#C8C2B2" top="#F4F1EA" />
              {[0.3, 0.55, 0.8, 1.0].map((w, k) => <polygon key={k} points={r.Q([[u + 0.03, 0.82, w], [u + 0.07, 0.82, w], [u + 0.07, 0.82, w + 0.05], [u + 0.03, 0.82, w + 0.05]])} fill="#D9534F" opacity={0.7} />)}
            </g>
          ))
        : null}
    </g>
  );
};

// ---------- the gym ----------
export const GYM = makeRoom({ x: 960, y: 430 }, { x0: 300, x1: 1620, y0: 160, y1: 640 }, 3.2);
/** The gym: a wooden floor with court lines, bleachers along the left wall, the hoop on the back wall, the thermostat on
 *  the right wall, high windows onto the snow. `warm` (0..1) is the heat coming on; `night` dims it for sleep. */
export const Gym: React.FC<{ t: number; id?: string; warm?: number; night?: number; mats?: boolean }> = ({ t, id = 'gym', warm = 0, night = 0, mats = true }) => {
  const r = GYM;
  const B = r.back;
  const fl: React.ReactNode[] = [];
  for (let i = 1; i < 24; i++) {
    const a = r.P(i / 24, 1, 0);
    const b = r.P(i / 24, 1, 1.3);
    fl.push(<path key={i} d={`M ${a.x} ${a.y} L ${b.x} ${b.y}`} stroke="#B07A44" strokeWidth={2} />);
  }
  return (
    <g>
      <BrightShell r={r} id={id} wall="#E6DCC6" side="#D6CCB6" dado="#5A86B8" dadoSide="#4E78A8" floor="#D49A5A" dadoV={0.7} panels tiles={2} />
      <polygon points={r.Q([[0, 1, 0], [1, 1, 0], [1, 1, 1.4], [0, 1, 1.4]])} fill="#D49A5A" />
      {fl}
      <polygon points={r.Q([[0.5, 1, 0.1], [0.5, 1, 1.3]])} fill="none" />
      <path d={`M ${r.P(0.5, 1, 0).x} ${r.P(0.5, 1, 0).y} L ${r.P(0.5, 1, 1.3).x} ${r.P(0.5, 1, 1.3).y}`} stroke="#F4F1EA" strokeWidth={5} />
      <path d={`M ${r.P(0.08, 1, 0.4).x} ${r.P(0.08, 1, 0.4).y} L ${r.P(0.92, 1, 0.4).x} ${r.P(0.92, 1, 0.4).y}`} stroke="#F4F1EA" strokeWidth={5} />
      {/* high windows */}
      {[0, 1, 2, 3].map((i) => <SnowWindow key={i} x={B.x0 + 80 + i * 320} y={B.y0 + 30} w={220} h={90} t={t + i * 9} drift={0.45} id={`${id}w${i}`} dusk={night} />)}
      {/* the hoop */}
      <rect x={880} y={B.y0 + 150} width={160} height={110} fill="#FFFFFF" stroke="#C8343E" strokeWidth={6} />
      <rect x={930} y={B.y0 + 200} width={60} height={44} fill="none" stroke="#C8343E" strokeWidth={4} />
      <ellipse cx={960} cy={B.y0 + 270} rx={40} ry={8} fill="none" stroke="#E8833A" strokeWidth={5} />
      {/* bleachers on the left */}
      {[0, 1, 2, 3, 4].map((k) => <Box key={k} r={r} u={[0, 0.06 + k * 0.035]} v={[0.82 - k * 0.09, 0.9 - k * 0.09 + 0.1]} w={[0.05, 0.9]} front="#B8875A" side="#9A6E44" top="#C99A6A" />)}
      {/* banners */}
      {[0.6, 0.75].map((u, i) => <polygon key={i} points={`${lerp(B.x0, B.x1, u) - 50},${B.y0 + 20} ${lerp(B.x0, B.x1, u) + 50},${B.y0 + 20} ${lerp(B.x0, B.x1, u) + 50},${B.y0 + 120} ${lerp(B.x0, B.x1, u)},${B.y0 + 100} ${lerp(B.x0, B.x1, u) - 50},${B.y0 + 120}`} fill={i ? '#E2B13C' : '#C8343E'} />)}
      {/* the thermostat on the right wall */}
      <polygon points={r.Q([[1, 0.5, 0.42], [1, 0.5, 0.47], [1, 0.6, 0.47], [1, 0.6, 0.42]])} fill="#F4F1EA" stroke="#2A2630" strokeWidth={3} />
      {mats
        ? [0.2, 0.42, 0.64].map((w, i) => <polygon key={i} points={r.Q([[0.18, 1, w], [0.82, 1, w], [0.82, 1, w + 0.14], [0.18, 1, w + 0.14]])} fill={['#5A86B8', '#4E78A8', '#5A86B8'][i]} opacity={0.85} />)
        : null}
      {warm > 0 ? <rect x={-1500} y={-1500} width={5000} height={4000} fill="#FF9A4A" opacity={0.12 * warm} style={{ mixBlendMode: 'soft-light' }} /> : null}
      {night > 0 ? <rect x={-1500} y={-1500} width={5000} height={4000} fill="#1A2048" opacity={0.55 * night} style={{ mixBlendMode: 'multiply' }} /> : null}
    </g>
  );
};

// ---------- a classroom ----------
export const CLASS2 = makeRoom({ x: 960, y: 420 }, { x0: 420, x1: 1500, y0: 200, y1: 640 }, 3.4);
/** A bright classroom: the board on the back wall, windows on the left wall onto the snow, rows of desks. */
export const BrightClass: React.FC<{ t: number; id?: string; board?: string }> = ({ t, id = 'cl2', board = 'CHEMISTRY TEST' }) => {
  const r = CLASS2;
  const B = r.back;
  return (
    <g>
      <BrightShell r={r} id={id} dadoV={0.62} />
      <rect x={B.x0 + 160} y={B.y0 + 50} width={B.x1 - B.x0 - 320} height={190} rx={6} fill="#2E5A48" stroke="#8A6A4A" strokeWidth={10} />
      <text x={960} y={B.y0 + 160} textAnchor="middle" fontFamily={FONT.hand} fontWeight={700} fontSize={56} fill="#F4F1EA">{board}</text>
      <circle cx={B.x1 - 90} cy={B.y0 + 70} r={34} fill="#F4F1EA" stroke="#2A2630" strokeWidth={6} />
      {/* windows on the left wall: a parallelogram each, snow beyond */}
      {[0.12, 0.42, 0.72].map((w, i) => (
        <g key={i}>
          <polygon points={r.Q([[0, 0.14, w], [0, 0.14, w + 0.2], [0, 0.55, w + 0.2], [0, 0.55, w]])} fill="#DDE6EE" stroke="#7E8894" strokeWidth={6} />
          <polygon points={r.Q([[0, 0.45, w], [0, 0.4, w + 0.2], [0, 0.55, w + 0.2], [0, 0.55, w]])} fill="#FBFCFD" />
        </g>
      ))}
    </g>
  );
};
/** A school desk seen from the front-ish: its top at (u, w) of a room. */
export const DeskAt: React.FC<{ r: Room; u: number; w: number; wid?: number }> = ({ r, u, w, wid = 0.1 }) => (
  <Box r={r} u={[u - wid / 2, u + wid / 2]} v={[0.8, 1]} w={[w, w + 0.05]} front="#C99A6A" side="#A87A4A" top="#E2B98A" />
);

// ---------- outside ----------
/** The school from outside in the storm: a two-storey brick front, lit windows, buses in the drifts, snow falling.
 *  `drift` raises the snow; `dusk` (0..1) darkens to evening; `dark` blacks out the windows. */
export const SchoolExt: React.FC<{ t: number; drift?: number; dusk?: number; dark?: number; buses?: boolean }> = ({ t, drift = 0.3, dusk = 0, dark = 0, buses = true }) => {
  const gy = 820 - drift * 120;
  return (
    <g>
      <defs>
        <linearGradient id="sxSky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={dusk > 0.5 ? '#3A4468' : '#B8C6D4'} />
          <stop offset="100%" stopColor={dusk > 0.5 ? '#8A7E9A' : '#E6ECF0'} />
        </linearGradient>
      </defs>
      <rect x={-400} y={-400} width={2720} height={1880} fill="url(#sxSky)" />
      {/* far trees */}
      {Array.from({ length: 16 }).map((_, i) => <path key={i} d={`M ${-100 + i * 140} 640 l 50 -150 l 50 150 Z`} fill={dusk > 0.5 ? '#4A5468' : '#9AAAB4'} />)}
      {/* the school */}
      <rect x={360} y={260} width={1200} height={480} fill="#B85A44" />
      <rect x={360} y={240} width={1200} height={30} fill="#8A3E30" />
      <rect x={820} y={180} width={280} height={90} fill="#B85A44" />
      <rect x={810} y={170} width={300} height={20} fill="#8A3E30" />
      <circle cx={960} cy={225} r={30} fill="#F4F1EA" stroke="#2A2630" strokeWidth={5} />
      <path d="M 960 225 L 960 205 M 960 225 L 974 232" stroke="#2A2630" strokeWidth={4} />
      {[0, 1].map((row) =>
        Array.from({ length: 8 }).map((_, i) => {
          const x = 410 + i * 142 + (i >= 4 ? 40 : 0);
          const y = 310 + row * 180;
          const lit = dark < 0.5;
          return (
            <g key={`${row}${i}`}>
              <rect x={x} y={y} width={92} height={110} fill={lit ? (dusk > 0.5 ? '#FFE2A0' : '#E8EEF2') : '#2A2E44'} stroke="#F4F1EA" strokeWidth={6} />
              <rect x={x + 43} y={y} width={6} height={110} fill="#F4F1EA" />
              <path d={`M ${x - 4} ${y - 4} L ${x + 96} ${y - 4}`} stroke="#FBFCFD" strokeWidth={8} strokeLinecap="round" />
            </g>
          );
        }),
      )}
      <rect x={880} y={560} width={160} height={180} fill="#5A3A30" />
      <text x={960} y={300} textAnchor="middle" fontFamily={FONT.title} fontWeight={800} fontSize={34} fill="#F4F1EA" letterSpacing={6}>MAPLE RIDGE MIDDLE</text>
      {buses
        ? [0, 1].map((i) => (
            <g key={i} transform={`translate(${120 + i * 1380} ${gy - 20})`}>
              <rect x={0} y={-130} width={330} height={140} rx={14} fill="#E2B13C" stroke="#2A2630" strokeWidth={5} />
              {[0, 1, 2, 3].map((k) => <rect key={k} x={24 + k * 74} y={-110} width={56} height={44} rx={4} fill="#9AB4C8" />)}
              <rect x={0} y={-40} width={330} height={10} fill="#2A2630" />
              <path d="M -10 -134 Q 165 -170 340 -134 L 340 -126 L -10 -126 Z" fill="#FBFCFD" />
            </g>
          ))
        : null}
      <path d={`M -400 ${gy} Q 200 ${gy - 30} 960 ${gy + 10} Q 1600 ${gy + 30} 2320 ${gy - 20} L 2320 1480 L -400 1480 Z`} fill="#F6F9FB" />
      <path d={`M -400 ${gy + 60} Q 400 ${gy + 40} 960 ${gy + 80} Q 1500 ${gy + 110} 2320 ${gy + 70}`} stroke="#DCE6EE" strokeWidth={10} fill="none" />
      {dusk > 0 ? <rect x={-400} y={-400} width={2720} height={1880} fill="#2A3058" opacity={0.35 * dusk} style={{ mixBlendMode: 'multiply' }} /> : null}
    </g>
  );
};

/** Snow falling over the whole frame (screen space). */
export const Snowfall: React.FC<{ t: number; n?: number; o?: number; seed?: number; wind?: number }> = ({ t, n = 120, o = 0.9, seed = 3, wind = 1 }) => (
  <g opacity={o}>
    {Array.from({ length: n }).map((_, i) => {
      const z = 0.4 + rnd(seed, i * 3) * 1.2;
      const x = ((rnd(seed, i * 3 + 1) * 2200 + t * wind * 1.5 * z + Math.sin((t + i * 11) / 15) * 20) % 2200) - 140;
      const y = ((rnd(seed, i * 3 + 2) * 1200 + t * 3.2 * z) % 1200) - 60;
      return <circle key={i} cx={x} cy={y} r={2.2 * z * z} fill="#FFFFFF" opacity={clamp(0.5 + 0.4 * z, 0, 1)} />;
    })}
  </g>
);
