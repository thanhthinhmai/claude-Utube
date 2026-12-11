import React from 'react';
import { makeRoom, Box, clamp, lerp, rnd, Glow, FONT, FloorShadow } from '../../engine';
import { BrightShell } from '../../engine';
import { Plant, Cloud } from './parts';

// yawn-sleep (from mood-swipe-long): the places out in the city: the street (day, dusk, sunset, rain), the cafe and the bank counter,
// the wedding lawn, the hospital waiting room. One-point rooms from the room kit in the bright-life palette.

// ======================================================================= the street
export const STREET = makeRoom({ x: 960, y: 470 }, { x0: 700, x1: 1220, y0: 160, y1: 600 }, 5.0);
const SKY: Record<string, [string, string, string]> = {
  day: ['#8FCBF0', '#D8F0FB', '#FFFFFF'],
  dusk: ['#5A6EA8', '#F2A07A', '#FFD9A0'],
  sunset: ['#F2A07A', '#FFC48A', '#FFE9B0'],
  rain: ['#7E8894', '#AEB7C0', '#C9D2DA'],
  night: ['#10142A', '#242A55', '#3E3E6E'],
};
/** A street seen down its length: the road to the vanishing point, sidewalks, shop fronts on both sides (awnings,
 *  doors, windows), lamp posts, a crossing at w 0.7 when `v` has 'cross'. `v`: day | dusk | sunset | rain (+ ' cross'). */
export const Street: React.FC<{ t: number; id: string; v?: string }> = ({ t, id, v = 'day' }) => {
  const r = STREET;
  const { Q, P } = r;
  const mode = (v.split(' ')[0] || 'day') as keyof typeof SKY;
  const [s0, s1, s2] = SKY[mode] ?? SKY.day;
  const dark = mode === 'rain' ? 0.18 : mode === 'dusk' ? 0.12 : mode === 'night' ? 0.34 : 0;
  const fronts = ['#E8B4A0', '#F2D49B', '#A9CBB7', '#C9B8E0', '#F4C7C3', '#B8D4E8'];
  const shop = (side: 0 | 1, w0: number, w1: number, i: number) => {
    const u = side;
    const c = fronts[(i + side * 3) % fronts.length];
    const top = 0.0 - rnd(i, side) * 0.25;
    return (
      <g key={`${side}${i}`}>
        <polygon points={Q([[u, top, w0], [u, top, w1], [u, 1, w1], [u, 1, w0]])} fill={c} stroke="#2A2630" strokeWidth={3} />
        <polygon points={Q([[u, 0.55, w0 + 0.02], [u, 0.55, w1 - 0.02], [u, 0.62, w1 - 0.02], [u, 0.62, w0 + 0.02]])} fill={['#E05A5A', '#5A8AD6', '#4CAF6A', '#F2B53C'][i % 4]} />
        <polygon points={Q([[u, 0.64, w0 + 0.03], [u, 0.64, lerp(w0, w1, 0.55)], [u, 0.96, lerp(w0, w1, 0.55)], [u, 0.96, w0 + 0.03]])} fill={mode === 'day' ? '#DDEFF6' : '#FFE2A0'} stroke="#2A2630" strokeWidth={3} />
        <polygon points={Q([[u, 0.68, lerp(w0, w1, 0.65)], [u, 0.68, w1 - 0.03], [u, 1, w1 - 0.03], [u, 1, lerp(w0, w1, 0.65)]])} fill="#8A5A3E" stroke="#2A2630" strokeWidth={3} />
        {[0.15, 0.32].map((vv, k) => <polygon key={k} points={Q([[u, vv + top * 0.3, w0 + 0.03], [u, vv + top * 0.3, w1 - 0.03], [u, vv + 0.12 + top * 0.3, w1 - 0.03], [u, vv + 0.12 + top * 0.3, w0 + 0.03]])} fill={mode === 'day' ? '#BFE3F2' : '#FFE2A0'} opacity={0.9} stroke="#2A2630" strokeWidth={2} />)}
      </g>
    );
  };
  return (
    <g>
      <defs>
        <linearGradient id={`${id}sk`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={s0} /><stop offset="70%" stopColor={s1} /><stop offset="100%" stopColor={s2} />
        </linearGradient>
      </defs>
      <rect x={-600} y={-600} width={3120} height={2280} fill={`url(#${id}sk)`} />
      {mode === 'sunset' || mode === 'dusk' ? <g><circle cx={960} cy={420} r={90} fill="#FFE9B0" /><Glow x={960} y={420} r={500} o={0.5} /></g> : null}
      {mode === 'day' ? [0, 1, 2].map((i) => <g key={i} transform={`translate(${(300 + i * 600 + t * 0.4) % 2200 - 150} ${120 + i * 50})`} opacity={0.9}><ellipse rx={90} ry={30} fill="#FFFFFF" /><ellipse cx={50} cy={-16} rx={60} ry={30} fill="#FFFFFF" /></g>) : null}
      {/* the far buildings round the vanishing point */}
      {Array.from({ length: 7 }).map((_, i) => <rect key={i} x={680 + i * 80} y={240 - rnd(2, i) * 140} width={84} height={400} fill={['#B9A8C8', '#A8B8C8', '#C8B8A8'][i % 3]} stroke="#2A2630" strokeWidth={2} opacity={0.9} />)}
      {/* road and sidewalks */}
      <polygon points={Q([[-0.6, 1, 0], [1.6, 1, 0], [1.6, 1, 1.15], [-0.6, 1, 1.15]])} fill="#8A8F9A" />
      <polygon points={Q([[0, 1, 0], [0.22, 1, 0], [0.22, 1, 1.15], [0, 1, 1.15]])} fill="#D8D0C2" />
      <polygon points={Q([[0.78, 1, 0], [1, 1, 0], [1, 1, 1.15], [0.78, 1, 1.15]])} fill="#D8D0C2" />
      {Array.from({ length: 11 }).map((_, i) => <polygon key={i} points={Q([[0.49, 1, i * 0.1], [0.51, 1, i * 0.1], [0.51, 1, i * 0.1 + 0.05], [0.49, 1, i * 0.1 + 0.05]])} fill="#F4F1EA" />)}
      {Array.from({ length: 10 }).map((_, i) => [0, 0.78].map((u0) => { const a = P(u0, 1, i * 0.12), b = P(u0 + 0.22, 1, i * 0.12); return <path key={`${u0}${i}`} d={`M ${a.x} ${a.y} L ${b.x} ${b.y}`} stroke="#C2B9AA" strokeWidth={2} />; }))}
      {v.includes('cross') ? Array.from({ length: 7 }).map((_, i) => <polygon key={i} points={Q([[0.24 + i * 0.075, 1, 0.66], [0.27 + i * 0.075, 1, 0.66], [0.27 + i * 0.075, 1, 0.78], [0.24 + i * 0.075, 1, 0.78]])} fill="#F4F1EA" />) : null}
      {/* traffic: cars cross on the side street far down the road (always behind the cast) */}
      {v.includes('empty') ? null : [0, 1].map((k) => {
        const dir = k ? -1 : 1;
        const ph = ((t + k * 61) % 120) / 120;
        const w = k ? 0.16 : 0.09;
        const a = P(dir > 0 ? lerp(-0.8, 1.8, ph) : lerp(1.8, -0.8, ph), 1, w), sc = r.s(w);
        const col = ['#E05A5A', '#5A8AD6'][k];
        return (
          <g key={`car${k}`} transform={`translate(${a.x} ${a.y}) scale(${sc * dir} ${sc})`}>
            <ellipse cx={0} cy={4} rx={130} ry={14} fill="#000" opacity={0.2} />
            <path d="M -130 -20 L -130 -70 Q -120 -90 -80 -92 L -50 -140 L 60 -140 L 100 -92 L 125 -88 Q 135 -80 132 -20 Z" fill={col} stroke="#2A2630" strokeWidth={6} />
            <path d="M -40 -132 L 50 -132 L 82 -94 L -66 -94 Z" fill="#BFE3F2" stroke="#2A2630" strokeWidth={4} />
            {[-80, 80].map((x) => <circle key={x} cx={x} cy={-16} r={26} fill="#2A2630" />)}
            <circle cx={122} cy={-70} r={10} fill={mode === 'day' ? '#FFF6D0' : '#FFE27A'} />
            {mode !== 'day' ? <Glow x={150} y={-70} r={110} o={0.5} /> : null}
          </g>
        );
      })}
      {[0, 1].map((sd) => [0, 0.22, 0.44, 0.66, 0.88].map((w, i) => shop(sd as 0 | 1, w, Math.min(1.15, w + 0.22), i)))}
      {/* lamp posts */}
      {[0.3, 0.7, 1.05].map((w, i) => [0.2, 0.8].map((u) => {
        const a = P(u, 1, w), b = P(u, 0.25, w), k = r.s(w);
        return <g key={`${i}${u}`}><path d={`M ${a.x} ${a.y} L ${b.x} ${b.y}`} stroke="#3A3F4E" strokeWidth={8 * k} /><circle cx={b.x} cy={b.y} r={14 * k} fill={mode === 'day' ? '#F4F1EA' : '#FFE27A'} stroke="#3A3F4E" strokeWidth={3 * k} />{mode !== 'day' ? <Glow x={b.x} y={b.y} r={80 * k} o={0.5} /> : null}</g>;
      }))}
      {mode === 'rain' || v.includes('wet') ? Array.from({ length: 70 }).map((_, i) => { const ph = ((t * 8 + rnd(3, i) * 1200) % 1200); return <path key={i} d={`M ${rnd(4, i) * 2000 - 40} ${ph - 100} l -6 30`} stroke="#DDE6EE" strokeWidth={3} opacity={0.7} />; }) : null}
      {dark ? <rect x={-600} y={-600} width={3120} height={2280} fill="#2A2E4A" opacity={dark} /> : null}
      {mode === 'sunset' ? <rect x={-600} y={-600} width={3120} height={2280} fill="#FF9A4A" opacity={0.08} /> : null}
    </g>
  );
};

// ======================================================================= the cafe (and the bank counter)
export const CAFE = makeRoom({ x: 960, y: 500 }, { x0: 320, x1: 1600, y0: 140, y1: 720 }, 3.0);
/** The cafe: a menu board on the back wall, a counter across the room at w 0.32 (the barista stands behind it),
 *  an espresso machine, a pastry case, pendant lamps, a window on the left wall, small tables near. `v` 'bank' makes
 *  it the bank: a long counter with glass screens and a BANK sign. */
export const Cafe: React.FC<{ t: number; id: string; v?: string }> = ({ t, id, v }) => {
  const r = CAFE;
  const B = r.back;
  const bank = v === 'bank';
  return (
    <g>
      <BrightShell r={r} id={id} wall={bank ? '#E9EEF2' : '#F2E2C9'} side={bank ? '#D6DEE6' : '#E8D2B2'} dado={bank ? '#9EB4C8' : '#B5835E'} dadoSide={bank ? '#8AA0B4' : '#9A6A48'} floor={bank ? '#D8DCE0' : '#D9C2A0'} dadoV={0.7} tiles={10} />
      {bank ? (
        <g>
          <rect x={B.x0 + 420} y={B.y0 + 40} width={440} height={110} rx={10} fill="#2E4A7A" stroke="#2A2630" strokeWidth={5} />
          <text x={B.x0 + 640} y={B.y0 + 120} textAnchor="middle" fontFamily={FONT.title} fontWeight={800} fontSize={76} fill="#F2D33C">BANK</text>
          {[0, 1, 2].map((i) => <rect key={i} x={B.x0 + 120 + i * 380} y={B.y0 + 200} width={260} height={170} rx={8} fill="#BFE3F2" stroke="#2A2630" strokeWidth={4} />)}
        </g>
      ) : (
        <g>
          <rect x={B.x0 + 360} y={B.y0 + 30} width={560} height={240} rx={10} fill="#2E3A30" stroke="#6E4630" strokeWidth={10} />
          <text x={B.x0 + 640} y={B.y0 + 90} textAnchor="middle" fontFamily={FONT.title} fontWeight={800} fontSize={48} fill="#F4F1EA">MENU</text>
          {['COFFEE  3', 'LATTE  4', 'MUFFIN  3', 'TEA  2'].map((s, i) => <text key={i} x={B.x0 + 420 + (i % 2) * 260} y={B.y0 + 160 + Math.floor(i / 2) * 60} fontFamily={FONT.ui} fontSize={30} fill="#E8D8B8">{s}</text>)}
          {[0, 1, 2].map((i) => <rect key={i} x={B.x0 + 80 + i * 40} y={B.y0 + 330} width={30} height={60} fill={['#C99A6A', '#E8D8B8', '#8A5A3E'][i]} stroke="#2A2630" strokeWidth={3} />)}
          <rect x={B.x0 + 60} y={B.y0 + 390} width={1160} height={14} fill="#8A5A3E" />
        </g>
      )}
      {/* the window on the left wall, the street light through it */}
      <polygon points={r.Q([[0, 0.2, 0.3], [0, 0.2, 0.75], [0, 0.66, 0.75], [0, 0.66, 0.3]])} fill="#D8F0FB" stroke="#2A2630" strokeWidth={5} />
      <polygon points={r.Q([[0, 0.2, 0.52], [0, 0.2, 0.53], [0, 0.66, 0.53], [0, 0.66, 0.52]])} fill="#2A2630" />
      {/* pendant lamps */}
      {[0.3, 0.5, 0.7].map((u, i) => { const a = r.P(u, 0, 0.25), b = r.P(u, 0.2, 0.25), k = r.s(0.25); return <g key={i}><path d={`M ${a.x} ${a.y} L ${b.x} ${b.y}`} stroke="#2A2630" strokeWidth={3} /><path d={`M ${b.x - 30 * k} ${b.y + 26 * k} L ${b.x} ${b.y} L ${b.x + 30 * k} ${b.y + 26 * k} Z`} fill={bank ? '#C9D2DA' : '#E2A93B'} stroke="#2A2630" strokeWidth={3} /><Glow x={b.x} y={b.y + 30 * k} r={120 * k} o={0.35} /></g>; })}
      <Plant r={r} u={0.95} w={0.08} s={1.1} t={t} />
    </g>
  );
};
/** The counter, drawn in front of whoever stands behind it (a prop at its front depth). */
export const CafeCounter: React.FC<{ v?: string; t: number }> = ({ v, t }) => {
  const r = CAFE;
  const bank = v === 'bank';
  const w = 0.32;
  return (
    <g>
      <FloorShadow r={r} u={[0.12, 0.88]} w={[w, w + 0.08]} o={0.18} />
      <Box r={r} u={[0.12, 0.88]} v={[0.66, 1]} w={[w, w + 0.06]} front={bank ? '#E9EEF2' : '#8A5A3E'} top={bank ? '#C9D2DA' : '#C99A6A'} side={bank ? '#B9C6CE' : '#6E4630'} />
      {bank ? [0.25, 0.5, 0.75].map((u, i) => { const a = r.P(u - 0.1, 0.36, w), b = r.P(u + 0.1, 0.66, w); return <rect key={i} x={a.x} y={a.y} width={b.x - a.x} height={b.y - a.y} fill="#DDEFF6" opacity={0.35} stroke="#8A939E" strokeWidth={4} />; }) : (
        <g>
          {(() => { const a = r.P(0.66, 0.5, w + 0.01), b = r.P(0.8, 0.66, w + 0.01); return <g><rect x={a.x} y={a.y} width={b.x - a.x} height={b.y - a.y} rx={10} fill="#C9D2DA" stroke="#2A2630" strokeWidth={4} /><rect x={a.x + 20} y={a.y + 20} width={b.x - a.x - 40} height={30} fill="#5E646E" /><path d={`M ${a.x + 40} ${b.y} l 0 -20 M ${b.x - 40} ${b.y} l 0 -20`} stroke="#2A2630" strokeWidth={6} />{[0, 1].map((i) => <path key={i} d={`M ${a.x + 50 + i * 60} ${a.y - 10} q -10 -20 0 -40`} stroke="#FFFFFF" strokeWidth={5} fill="none" opacity={0.4 + 0.4 * Math.sin(t / 7 + i)} />)}</g>; })()}
          {(() => { const a = r.P(0.2, 0.52, w + 0.06), b = r.P(0.42, 0.66, w + 0.06); return <g><rect x={a.x} y={a.y} width={b.x - a.x} height={b.y - a.y} rx={6} fill="#DDEFF6" opacity={0.7} stroke="#2A2630" strokeWidth={4} />{[0, 1, 2, 3].map((i) => <ellipse key={i} cx={a.x + 30 + i * ((b.x - a.x - 60) / 3)} cy={b.y - 20} rx={22} ry={16} fill="#C9884A" stroke="#2A2630" strokeWidth={3} />)}</g>; })()}
        </g>
      )}
    </g>
  );
};

// ======================================================================= the wedding lawn
export const LAWN = makeRoom({ x: 960, y: 470 }, { x0: 420, x1: 1500, y0: 140, y1: 640 }, 3.6);
/** A garden wedding: a lawn, hedges on both sides, a flower arch at the back centre, rows of white chairs with an
 *  aisle, bunting. The guests are a Crowd from the back drawn by the shot. */
export const Lawn: React.FC<{ t: number; id: string; v?: string }> = ({ t, id }) => {
  const r = LAWN;
  const { Q, P } = r;
  return (
    <g>
      <rect x={-600} y={-600} width={3120} height={2280} fill="#BFE3F2" />
      <Glow x={1500} y={100} r={600} o={0.4} />
      <polygon points={Q([[-1, 1, 0], [2, 1, 0], [2, 1, 1.15], [-1, 1, 1.15]])} fill="#9BCB7E" />
      <polygon points={Q([[0.44, 1, 0], [0.56, 1, 0], [0.56, 1, 1.15], [0.44, 1, 1.15]])} fill="#F4F1EA" />
      {[0, 1].map((sd) => <polygon key={sd} points={Q([[sd, 0.55, 0], [sd, 0.55, 1.15], [sd, 1, 1.15], [sd, 1, 0]])} fill="#5E9C5A" stroke="#3E7A3E" strokeWidth={4} />)}
      <polygon points={Q([[0, 0.55, 0], [1, 0.55, 0], [1, 1, 0], [0, 1, 0]])} fill="#6AAA62" />
      {/* the arch */}
      {(() => {
        const a = P(0.38, 1, 0.06), b = P(0.62, 1, 0.06), k = r.s(0.06);
        const top = a.y - 330 * k;
        return (
          <g>
            <path d={`M ${a.x} ${a.y} L ${a.x} ${top + 100 * k} Q ${(a.x + b.x) / 2} ${top - 80 * k} ${b.x} ${top + 100 * k} L ${b.x} ${b.y}`} stroke="#F4F1EA" strokeWidth={22 * k} fill="none" />
            {Array.from({ length: 16 }).map((_, i) => { const u = i / 15; const x = lerp(a.x, b.x, u); const y = top + 100 * k - Math.sin(u * Math.PI) * 170 * k + (i % 2) * 10; return <circle key={i} cx={x} cy={y} r={20 * k} fill={['#F7A8B8', '#FFFFFF', '#F2D33C'][i % 3]} stroke="#2A2630" strokeWidth={2} />; })}
          </g>
        );
      })()}
      {/* bunting */}
      {[0, 1].map((k) => { const pts: React.ReactNode[] = []; for (let i = 0; i < 14; i++) { const u = i / 13; const p = P(lerp(-0.1, 1.1, u), 0.15 + 0.06 * Math.sin(u * Math.PI), 0.3 + k * 0.4); pts.push(<path key={i} d={`M ${p.x - 14} ${p.y} L ${p.x + 14} ${p.y} L ${p.x} ${p.y + 26} Z`} fill={['#F7A8B8', '#FFE27A', '#9FD3FF'][i % 3]} />); } return <g key={k}>{pts}</g>; })}
    </g>
  );
};
/** The rows of white chairs (props at their depths). */
export const lawnChairs = (): { y: number; node: React.ReactNode }[] => {
  const out: { y: number; node: React.ReactNode }[] = [];
  for (let i = 0; i < 5; i++) {
    const w = 0.28 + i * 0.13;
    for (const [u0, u1] of [[0.08, 0.42], [0.58, 0.92]]) {
      out.push({ y: LAWN.P(0.5, 1, w + 0.03).y, node: <Box r={LAWN} u={[u0, u1]} v={[0.86, 0.9]} w={[w, w + 0.03]} front="#FBFCFD" top="#FFFFFF" side="#DDE6EE" /> });
    }
  }
  return out;
};

// ======================================================================= the hospital waiting room
export const WARD = makeRoom({ x: 960, y: 480 }, { x0: 360, x1: 1560, y0: 150, y1: 680 }, 3.4);
/** A waiting room: pale blue walls, a reception window at the back with a WAITING sign and a clock, a number display,
 *  a water cooler, rows of blue chairs across the room (props) facing the camera. */
export const Ward: React.FC<{ t: number; id: string; v?: string }> = ({ t, id, v }) => {
  const r = WARD;
  const B = r.back;
  const clinic = v === 'clinic';
  return (
    <g>
      <BrightShell r={r} id={id} wall={clinic ? '#EEF4F0' : '#DDEBF2'} side={clinic ? '#D8E6DE' : '#C9DCE6'} dado={clinic ? '#A8CDB8' : '#9EC2D6'} dadoSide={clinic ? '#8EB8A2' : '#86ADC2'} floor={clinic ? '#E2E6E0' : '#E6E9EC'} dadoV={0.66} tiles={10} />
      {clinic ? (
        <g>
          <rect x={B.x0 + 140} y={B.y0 + 70} width={240} height={300} fill="#FBFCFD" stroke="#2A2630" strokeWidth={5} />
          {[0, 1, 2, 3, 4].map((i) => <rect key={i} x={B.x0 + 180} y={B.y0 + 110 + i * 50} width={160 - i * 20} height={20} fill="#2A2630" opacity={0.7} />)}
          <rect x={B.x1 - 420} y={B.y0 + 80} width={300} height={200} fill="#BFE3F2" stroke="#2A2630" strokeWidth={5} />
          <path d={`M ${B.x1 - 390} ${B.y0 + 200} l 60 0 l 20 -60 l 30 110 l 20 -50 l 130 0`} stroke="#E05A5A" strokeWidth={6} fill="none" />
        </g>
      ) : (
        <g>
          <rect x={B.x0 + 400} y={B.y0 + 150} width={400} height={180} fill="#BFE3F2" stroke="#2A2630" strokeWidth={6} />
          <rect x={B.x0 + 400} y={B.y0 + 330} width={400} height={30} fill="#F4F1EA" stroke="#2A2630" strokeWidth={4} />
          <rect x={B.x0 + 450} y={B.y0 + 50} width={300} height={70} rx={8} fill="#2E6E9A" />
          <text x={B.x0 + 600} y={B.y0 + 100} textAnchor="middle" fontFamily={FONT.title} fontWeight={800} fontSize={44} fill="#FFFFFF">WAITING</text>
          <rect x={B.x0 + 900} y={B.y0 + 60} width={160} height={90} rx={8} fill="#14151A" />
          <text x={B.x0 + 980} y={B.y0 + 125} textAnchor="middle" fontFamily={FONT.ui} fontSize={56} fill="#E05A5A">{`A${17 + Math.floor(t / 60)}`}</text>
          {(() => { const c = { x: B.x0 + 200, y: B.y0 + 90 }; return <g><circle cx={c.x} cy={c.y} r={40} fill="#F4F1EA" stroke="#2A2630" strokeWidth={5} /><path d={`M ${c.x} ${c.y} L ${c.x} ${c.y - 26} M ${c.x} ${c.y} L ${c.x + 18} ${c.y + 6}`} stroke="#2A2630" strokeWidth={4} /></g>; })()}
        </g>
      )}
      <Plant r={r} u={0.05} w={0.1} s={1.1} t={t} />
    </g>
  );
};
/** Rows of waiting-room chairs facing the camera: props at depths `ws`. People sit with base poses from wardSeat. */
export const wardChairs = (ws: number[] = [0.3, 0.5, 0.7]): { y: number; node: React.ReactNode }[] =>
  ws.flatMap((w) => [[0.1, 0.42], [0.58, 0.9]].map(([u0, u1]) => ({
    y: WARD.P(0.5, 1, w - 0.02).y,
    node: (
      <g>
        <Box r={WARD} u={[u0, u1]} v={[0.83, 0.87]} w={[w, w + 0.05]} front="#3E7CC4" top="#5A96DA" side="#2E64A8" />
        <Box r={WARD} u={[u0, u1]} v={[0.66, 0.84]} w={[w - 0.01, w]} front="#3E7CC4" top="#5A96DA" side="#2E64A8" />
      </g>
    ),
  })));

// ======================================================================= the office tower (outside and in section)
/** The office tower from the street, looking up: 12 floors of windows, a little cloud in each; `fly` 0..1 sends the
 *  clouds out of the windows like a flock (each on its own delay). `low` tilts it (a low angle). */
export const Tower: React.FC<{ t: number; fly?: number; low?: boolean; sunny?: number }> = ({ t, fly = -1, low = true, sunny = 0 }) => {
  const floors = 12, cols = 6;
  const X0 = 560, X1 = 1360, Y0 = low ? 60 : 120, Y1 = 1080;
  const fy = (f: number) => lerp(Y1, Y0, f / floors);
  const shrink = (y: number) => (low ? lerp(0.78, 1, (y - Y0) / (Y1 - Y0)) : 1);
  return (
    <g>
      <rect x={-200} y={-200} width={2320} height={1480} fill={sunny ? '#BFE3F2' : '#AFC4D6'} />
      <Glow x={1500} y={150} r={600} o={0.4} />
      {[0, 1, 2].map((i) => <g key={i} transform={`translate(${(200 + i * 650 + t * 0.5) % 2300 - 200} ${150 + i * 90})`}><ellipse rx={110} ry={34} fill="#FFFFFF" opacity={0.8} /></g>)}
      <rect x={-200} y={860} width={720} height={400} fill="#9AA8B8" /><rect x={1400} y={820} width={720} height={460} fill="#A8B4C4" />
      {(() => {
        const pts = `${960 - (X1 - X0) / 2 * shrink(Y0)},${Y0} ${960 + (X1 - X0) / 2 * shrink(Y0)},${Y0} ${X1},${Y1} ${X0},${Y1}`;
        return <polygon points={pts} fill="#DCD3C4" stroke="#2A2630" strokeWidth={6} />;
      })()}
      {Array.from({ length: floors }).map((_, f) => Array.from({ length: cols }).map((__, c) => {
        const y = fy(f + 0.75), k = shrink(y);
        const wdt = ((X1 - X0) * k) / cols;
        const x = 960 - ((X1 - X0) * k) / 2 + c * wdt + wdt * 0.15;
        const h = ((Y1 - Y0) / floors) * 0.55;
        const id = f * cols + c;
        const d = rnd(id, 3) * 0.5;
        const q = fly >= 0 ? clamp((fly - d) / 0.5) : 0;
        const cx = x + wdt * 0.35, cy = y + h * 0.5;
        return (
          <g key={id}>
            <rect x={x} y={y} width={wdt * 0.7} height={h} fill={sunny || q > 0.5 ? '#FFE9B0' : '#BFD8E8'} stroke="#2A2630" strokeWidth={3} />
            {q < 1 ? <g transform={`translate(${q * (600 + rnd(id, 4) * 900) * (c < 3 ? -1 : 1)} ${-q * (500 + rnd(id, 5) * 500)})`}><Cloud x={cx} y={cy} s={0.22 * k * (1 + q * 0.6)} t={t} kind={id % 5 === 1 ? 'storm' : 'rain'} seed={id} /></g> : null}
          </g>
        );
      }))}
      <rect x={X0 - 20} y={Y1 - 60} width={X1 - X0 + 40} height={60} fill="#8A8278" stroke="#2A2630" strokeWidth={5} />
    </g>
  );
};
/** The tower in cross-section: 12 floors as rooms, little people at desks, a cloud over each; `count` 0..1 the
 *  number of floors lit, `clear` 0..1 the clouds gone. */
export const Section: React.FC<{ t: number; count?: number; clear?: number }> = ({ t, count = 1, clear = 0 }) => {
  const floors = 12;
  const X0 = 520, X1 = 1400, Y0 = 70, Y1 = 1040;
  const fh = (Y1 - Y0) / floors;
  return (
    <g>
      <rect x={-200} y={-200} width={2320} height={1480} fill="#BFE3F2" />
      <rect x={X0 - 30} y={Y0 - 30} width={X1 - X0 + 60} height={Y1 - Y0 + 40} fill="#8A8278" stroke="#2A2630" strokeWidth={6} />
      {Array.from({ length: floors }).map((_, f) => {
        const y = Y1 - (f + 1) * fh;
        const lit = f < count * floors;
        return (
          <g key={f}>
            <rect x={X0} y={y + 4} width={X1 - X0} height={fh - 8} fill={lit ? '#F4ECD8' : '#C9C2B4'} />
            <rect x={X0} y={y + fh - 14} width={X1 - X0} height={10} fill="#CFE0C8" />
            <text x={X0 - 60} y={y + fh * 0.65} textAnchor="middle" fontFamily={FONT.ui} fontSize={28} fill="#2A2630">{f + 1}</text>
            {Array.from({ length: 8 }).map((__, i) => {
              const x = X0 + 60 + i * ((X1 - X0 - 120) / 7);
              const off = clamp(clear * 1.4 - rnd(f, i) * 0.4);
              return (
                <g key={i}>
                  <circle cx={x} cy={y + fh - 34} r={11} fill="#211F2A" />
                  <rect x={x - 9} y={y + fh - 24} width={18} height={12} rx={4} fill={['#E2A93B', '#E07A5F', '#5A7BC4', '#4CAF6A', '#8A5CC4'][(f + i) % 5]} />
                  {off < 1 ? <g transform={`translate(${off * 700} ${-off * 200})`} opacity={lit ? 1 : 0.4}><Cloud x={x} y={y + fh - 62} s={0.15} t={t} kind={(f + i) % 4 === 1 ? 'storm' : 'rain'} seed={f * 8 + i} /></g> : null}
                </g>
              );
            })}
          </g>
        );
      })}
    </g>
  );
};

// ======================================================================= the real sky
export const Sky: React.FC<{ t: number }> = ({ t }) => (
  <g>
    <defs><linearGradient id="realsky" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#5AA8E0" /><stop offset="100%" stopColor="#D8F0FB" /></linearGradient></defs>
    <rect x={-200} y={-200} width={2320} height={1480} fill="url(#realsky)" />
    <g transform={`translate(${960 + Math.sin(t / 60) * 20} 380)`}>
      {[[-260, 60, 150], [-120, -40, 190], [60, -80, 210], [230, -10, 170], [350, 80, 120], [-380, 110, 100], [0, 70, 200], [160, 90, 160], [-200, 120, 140]].map(([x, y, r], i) => <circle key={i} cx={x} cy={y} r={r} fill={i > 5 ? '#E6ECF2' : '#FFFFFF'} />)}
      <rect x={-480} y={120} width={960} height={110} fill="#E6ECF2" />
    </g>
    {Array.from({ length: 16 }).map((_, i) => <rect key={i} x={-120 + i * 140} y={860 - rnd(7, i) * 260} width={130} height={500} fill={i % 2 ? '#7A86A0' : '#8A96B0'} stroke="#2A2630" strokeWidth={2} />)}
    {Array.from({ length: 16 }).map((_, i) => Array.from({ length: 5 }).map((__, k) => <rect key={`${i}${k}`} x={-100 + i * 140} y={890 - rnd(7, i) * 260 + k * 50} width={90} height={14} fill="#DDE6EE" opacity={0.6} />))}
  </g>
);

// ======================================================================= home (the hero's flat and the hallway)
export const HOME = makeRoom({ x: 960, y: 490 }, { x0: 380, x1: 1540, y0: 150, y1: 690 }, 3.2);
/** The flat: v 'living' (day), 'night' (2 am, the TV glow), 'hall' (the corridor of the flats: doors on both walls,
 *  the hero's door left near, Mrs. Ortiz's door right), 'stairs' (a staircase climbing to the right at the back),
 *  'bath' (blue tiles, a shower at the back with a curtain), 'door' (the front door at the back wall, the hallway). */
export const Home: React.FC<{ t: number; id: string; v?: string }> = ({ t, id, v = 'living' }) => {
  const r = HOME;
  const { Q, P, back: B } = r;
  const night = v === 'night';
  if (v === 'hall') {
    return (
      <g>
        <BrightShell r={r} id={id} wall="#E8E0F0" side="#D8CEE6" dado="#A89CC0" dadoSide="#9488B0" floor="#C9B89A" dadoV={0.72} tiles={8} />
        {[0, 1].map((sd) => [0.12, 0.45, 0.78].map((w, i) => (
          <g key={`${sd}${i}`}>
            <polygon points={Q([[sd, 0.3, w], [sd, 0.3, w + 0.14], [sd, 1, w + 0.14], [sd, 1, w]])} fill={sd === 1 && i === 1 ? '#8A939E' : ['#B5533C', '#3E7CC4', '#4E8E5A'][i]} stroke="#2A2630" strokeWidth={4} />
            {(() => { const a = P(sd, 0.4, w + 0.07), k = r.s(w + 0.07); return <g><rect x={a.x - 16 * k} y={a.y - 12 * k} width={32 * k} height={22 * k} fill="#F2D33C" stroke="#2A2630" strokeWidth={2} /><text x={a.x} y={a.y + 6 * k} textAnchor="middle" fontFamily={FONT.ui} fontSize={16 * k} fill="#2A2630">{`${sd ? 4 : 3}${i + 1}`}</text></g>; })()}
          </g>
        )))}
        <rect x={B.x0 + 480} y={B.y0 + 100} width={200} height={300} fill="#BFE3F2" stroke="#2A2630" strokeWidth={5} />
      </g>
    );
  }
  if (v === 'bath') {
    return (
      <g>
        <BrightShell r={r} id={id} wall="#CFE6EE" side="#B9D6E2" dado="#9EC8D8" dadoSide="#88B4C6" floor="#E6EEF2" dadoV={0.4} tiles={12} panels={false} />
        {Array.from({ length: 10 }).map((_, i) => <rect key={i} x={B.x0} y={B.y0 + i * 54} width={B.x1 - B.x0} height={2} fill="#9EC8D8" />)}
        <rect x={B.x0 + 380} y={B.y0} width={420} height={B.y1 - B.y0} fill="#E6F2F6" stroke="#2A2630" strokeWidth={4} />
        <path d={`M ${B.x0 + 590} ${B.y0 + 40} l 0 40 l -40 30`} stroke="#8A939E" strokeWidth={12} fill="none" />
        <ellipse cx={B.x0 + 550} cy={B.y0 + 112} rx={40} ry={12} fill="#8A939E" />
        {Array.from({ length: 6 }).map((_, i) => <path key={i} d={`M ${B.x0 + 300 + i * 6} ${B.y0 + 10} q 0 ${B.y1 - B.y0} ${(i % 2 ? 10 : -10)} ${B.y1 - B.y0}`} stroke="#F7A8B8" strokeWidth={20} fill="none" opacity={0.95} />)}
      </g>
    );
  }
  return (
    <g>
      <BrightShell r={r} id={id} wall={night ? '#6A6488' : '#F2E4CF'} side={night ? '#5A5478' : '#E6D3B6'} dado={night ? '#4E4870' : '#D9B98A'} dadoSide={night ? '#443E66' : '#C9A878'} floor={night ? '#6E5E58' : '#C9A882'} dadoV={0.7} tiles={9} panels={!night} />
      {/* window on the back wall */}
      <rect x={B.x0 + 120} y={B.y0 + 70} width={300} height={240} fill={night ? '#2A2E4A' : '#BFE3F2'} stroke="#2A2630" strokeWidth={6} />
      <path d={`M ${B.x0 + 270} ${B.y0 + 70} L ${B.x0 + 270} ${B.y0 + 310} M ${B.x0 + 120} ${B.y0 + 190} L ${B.x0 + 420} ${B.y0 + 190}`} stroke="#2A2630" strokeWidth={5} />
      {night ? <circle cx={B.x0 + 200} cy={B.y0 + 130} r={22} fill="#FFF3C4" /> : null}
      {/* a frame, a lamp */}
      <rect x={B.x1 - 360} y={B.y0 + 90} width={150} height={110} fill="#FBFCFD" stroke="#2A2630" strokeWidth={5} />
      <circle cx={B.x1 - 285} cy={B.y0 + 145} r={30} fill="#FFE27A" />
      {v === 'stairs' ? (
        <g>
          {Array.from({ length: 9 }).map((_, i) => <Box key={i} r={r} u={[0.62, 0.95]} v={[1 - (i + 1) * 0.07, 1 - i * 0.07]} w={[0.02 + i * 0.0 , 0.1 + (8 - i) * 0.05]} front="#B5835E" top="#D9A878" side="#8A5A3E" />)}
        </g>
      ) : v === 'door' || v === 'dooropen' ? (
        <g>
          <rect x={B.x0 + 480} y={B.y0 + 100} width={250} height={B.y1 - B.y0 - 100} fill={v === 'dooropen' ? '#6A6E8A' : '#3E7CC4'} stroke="#2A2630" strokeWidth={6} />
          {v === 'dooropen' ? <g><polygon points={`${B.x0 + 480},${B.y0 + 100} ${B.x0 + 400},${B.y0 + 60} ${B.x0 + 400},${B.y1 + 40} ${B.x0 + 480},${B.y1}`} fill="#3E7CC4" stroke="#2A2630" strokeWidth={5} />{Array.from({ length: 14 }).map((_, i) => { const ph = ((t * 7 + i * 37) % 300) / 300; return <path key={i} d={`M ${B.x0 + 490 + i * 17} ${B.y0 + 100 + ph * (B.y1 - B.y0 - 100)} l -3 16`} stroke="#9FD3FF" strokeWidth={3} />; })}</g> : <circle cx={B.x0 + 700} cy={B.y0 + 320} r={10} fill="#F2D33C" />}
        </g>
      ) : (
        <g>
          {/* the sofa against the back wall, the TV on the left wall */}
          <Box r={r} u={[0.3, 0.7]} v={[0.66, 0.84]} w={[0.06, 0.18]} front={night ? '#5A6E9A' : '#5A8AD6'} top={night ? '#6A7EAA' : '#7AA2E0'} side="#3E6AB0" />
          <Box r={r} u={[0.3, 0.7]} v={[0.5, 0.66]} w={[0.02, 0.06]} front={night ? '#4A5E8A' : '#4A7AC6'} top={night ? '#5A6E9A' : '#6A92D6'} />
          <Box r={r} u={[0.27, 0.31]} v={[0.58, 0.84]} w={[0.02, 0.2]} front="#3E6AB0" top="#5A8AD6" />
          <Box r={r} u={[0.69, 0.73]} v={[0.58, 0.84]} w={[0.02, 0.2]} front="#3E6AB0" top="#5A8AD6" />
          <polygon points={Q([[0, 0.3, 0.4], [0, 0.3, 0.62], [0, 0.6, 0.62], [0, 0.6, 0.4]])} fill="#1A1A22" stroke="#2A2630" strokeWidth={5} />
          {night ? <polygon points={Q([[0, 0.33, 0.42], [0, 0.33, 0.6], [0, 0.57, 0.6], [0, 0.57, 0.42]])} fill="#8AB4E0" opacity={0.6 + 0.3 * Math.sin(t / 5)} /> : null}
          {night ? <Glow x={P(0, 0.45, 0.5).x + 200} y={P(0, 0.45, 0.5).y} r={600} o={0.25} /> : null}
          <polygon points={Q([[0.25, 1, 0.3], [0.75, 1, 0.3], [0.75, 1, 0.6], [0.25, 1, 0.6]])} fill={night ? '#7A5E6E' : '#E07A5F'} opacity={0.8} />
        </g>
      )}
      {night ? <rect x={-600} y={-600} width={3120} height={2280} fill="#1A1E3A" opacity={0.25} /> : null}
    </g>
  );
};
/** A seat on the hero's sofa (hips on the cushion at u, w 0.14). */
export const sofaHip = (u: number) => HOME.P(u, 0.68, 0.13);

// ======================================================================= a window two streets away
export const Window: React.FC<{ t: number; id: string; v?: string }> = ({ t }) => (
  <g>
    <rect x={-200} y={-200} width={2320} height={1480} fill="#E8B4A0" />
    {Array.from({ length: 20 }).map((_, i) => <rect key={i} x={-200} y={-200 + i * 80} width={2320} height={3} fill="#D49A86" />)}
    <rect x={560} y={160} width={800} height={720} fill="#4E5A72" stroke="#2A2630" strokeWidth={14} />
    <rect x={520} y={860} width={880} height={50} fill="#F4F1EA" stroke="#2A2630" strokeWidth={6} />
    <rect x={580} y={180} width={760} height={680} fill="#6A7894" />
    <Glow x={960} y={400} r={400} o={0.15} />
  </g>
);

// ======================================================================= Bea's room
export const BEAROOM = makeRoom({ x: 960, y: 500 }, { x0: 420, x1: 1500, y0: 170, y1: 700 }, 3.0);
/** Bea's room: pastel walls, a bed under the window (a street with a moving van outside), her door on the right wall
 *  with a big crayon sun on it, a small desk with paper and crayons, stars on the wall, a rug. */
export const BeaRoom: React.FC<{ t: number; id: string; v?: string }> = ({ t, id, v }) => {
  const r = BEAROOM;
  const { Q, P, back: B } = r;
  const grey = v === 'grey' ? 0.18 : 0;
  return (
    <g>
      <BrightShell r={r} id={id} wall="#FBE3EA" side="#F2CCD8" dado="#C9B8E0" dadoSide="#B8A6D2" floor="#E8D2B8" dadoV={0.7} tiles={8} />
      {[[0.2, 0.2], [0.35, 0.12], [0.8, 0.18], [0.65, 0.1]].map(([u, vv], i) => { const a = P(u, vv, 0); return <path key={i} d={`M ${a.x} ${a.y - 16} L ${a.x + 5} ${a.y - 5} L ${a.x + 16} ${a.y} L ${a.x + 5} ${a.y + 5} L ${a.x} ${a.y + 16} L ${a.x - 5} ${a.y + 5} L ${a.x - 16} ${a.y} L ${a.x - 5} ${a.y - 5} Z`} fill="#FFE27A" />; })}
      {/* the window and the street outside */}
      <rect x={B.x0 + 330} y={B.y0 + 70} width={420} height={260} fill="#BFE3F2" stroke="#2A2630" strokeWidth={8} />
      <rect x={B.x0 + 330} y={B.y0 + 250} width={420} height={80} fill="#8A8F9A" />
      {v === 'van' ? (() => { const x = B.x0 + 420 + (t * 6) % 600; return <g><rect x={x} y={B.y0 + 200} width={150} height={80} rx={8} fill="#F4F1EA" stroke="#2A2630" strokeWidth={4} /><rect x={x + 150} y={B.y0 + 220} width={50} height={60} rx={6} fill="#E05A5A" stroke="#2A2630" strokeWidth={4} /><circle cx={x + 40} cy={B.y0 + 285} r={14} fill="#2A2630" /><circle cx={x + 160} cy={B.y0 + 285} r={14} fill="#2A2630" /><text x={x + 75} y={B.y0 + 250} textAnchor="middle" fontFamily={FONT.title} fontWeight={800} fontSize={24} fill="#5A7BC4">MOVING</text></g>; })() : null}
      <path d={`M ${B.x0 + 540} ${B.y0 + 70} L ${B.x0 + 540} ${B.y0 + 330}`} stroke="#2A2630" strokeWidth={6} />
      {/* the bed under the window */}
      <Box r={r} u={[0.24, 0.66]} v={[0.8, 1]} w={[0.02, 0.22]} front="#F7A8B8" top="#FBC8D4" side="#E08898" />
      <Box r={r} u={[0.27, 0.4]} v={[0.74, 0.8]} w={[0.03, 0.08]} front="#FFFFFF" top="#FFFFFF" />
      {/* her door on the right wall with the crayon sun */}
      <polygon points={Q([[1, 0.25, 0.3], [1, 0.25, 0.56], [1, 1, 0.56], [1, 1, 0.3]])} fill="#FFFFFF" stroke="#2A2630" strokeWidth={5} />
      {(() => { const c = P(1, 0.48, 0.43), k = r.s(0.43); return <g transform={`translate(${c.x} ${c.y}) scale(${k * 0.55} ${k * 0.8})`}>{Array.from({ length: 10 }).map((_, i) => <path key={i} d="M 0 -60 L 0 -90" transform={`rotate(${i * 36})`} stroke="#F2A03C" strokeWidth={10} strokeLinecap="round" />)}<circle r={52} fill="#FFD84A" stroke="#F2A03C" strokeWidth={6} /><circle cx={-16} cy={-10} r={6} fill="#2A2630" /><circle cx={16} cy={-10} r={6} fill="#2A2630" /><path d="M -22 14 Q 0 34 22 14" stroke="#2A2630" strokeWidth={5} fill="none" /></g>; })()}
      {/* a rug */}
      <polygon points={Q([[0.3, 1, 0.4], [0.7, 1, 0.4], [0.7, 1, 0.7], [0.3, 1, 0.7]])} fill="#C9B8E0" opacity={0.8} />
      {grey ? <rect x={-600} y={-600} width={3120} height={2280} fill="#5A6070" opacity={grey} /> : null}
    </g>
  );
};
/** Bea's little desk at the left (a prop at its front depth): paper with a sun drawing and crayons. */
export const BeaDesk: React.FC<{ t: number; wet?: number }> = ({ t, wet = 0 }) => {
  const r = BEAROOM;
  const a = r.P(0.12, 0.8, 0.5), b = r.P(0.36, 0.8, 0.5);
  return (
    <g>
      <Box r={r} u={[0.1, 0.38]} v={[0.8, 0.83]} w={[0.42, 0.56]} front="#B5835E" top="#D9A878" side="#8A5A3E" />
      {[[0.12, 0.44], [0.36, 0.44], [0.12, 0.54], [0.36, 0.54]].map(([u, w], i) => { const p = r.P(u, 0.83, w), q = r.P(u, 1, w); return <path key={i} d={`M ${p.x} ${p.y} L ${q.x} ${q.y}`} stroke="#8A5A3E" strokeWidth={8} />; })}
      <polygon points={r.Q([[0.18, 0.8, 0.46], [0.3, 0.8, 0.46], [0.3, 0.8, 0.53], [0.18, 0.8, 0.53]])} fill="#FBFCFD" stroke="#C6BFAE" strokeWidth={2} />
      {(() => { const c = r.P(0.24, 0.8, 0.5); return <g><circle cx={c.x} cy={c.y} r={22} fill="#FFD84A" opacity={1 - wet * 0.5} />{wet > 0 ? [0, 1, 2].map((i) => <ellipse key={i} cx={c.x - 30 + i * 30} cy={c.y + 6} rx={10 + wet * 8} ry={5} fill="#8FB6D6" opacity={0.7} />) : null}</g>; })()}
      {[0, 1, 2].map((i) => <rect key={i} x={a.x + 30 + i * 18} y={a.y - 4} width={12} height={40} rx={4} fill={['#E05A5A', '#5A8AD6', '#4CAF6A'][i]} transform={`rotate(70 ${a.x + 30 + i * 18} ${a.y})`} />)}
    </g>
  );
};

// ======================================================================= the two flats in section
/** The hero's flat and Bea's room side by side in cross-section; the hero's rain seeps through the wall (`seep` 0..1). */
export const FlatSection: React.FC<{ t: number; seep?: number }> = ({ t, seep = 1 }) => (
  <g>
    <rect x={-200} y={-200} width={2320} height={1480} fill="#BFE3F2" />
    <rect x={160} y={160} width={1600} height={800} fill="#8A8278" stroke="#2A2630" strokeWidth={8} />
    <rect x={190} y={190} width={760} height={740} fill="#C9C2D8" />
    <rect x={970} y={190} width={760} height={740} fill="#FBE3EA" />
    <rect x={190} y={880} width={760} height={50} fill="#9A8A7E" /><rect x={970} y={880} width={760} height={50} fill="#E8D2B8" />
    <rect x={950} y={190} width={20} height={740} fill="#6E665E" />
    <text x={570} y={250} textAnchor="middle" fontFamily={FONT.title} fontWeight={800} fontSize={40} fill="#4A4E5E">YOUR FLAT</text>
    <text x={1350} y={250} textAnchor="middle" fontFamily={FONT.title} fontWeight={800} fontSize={40} fill="#C94F7C">BEA</text>
    {Array.from({ length: 12 }).map((_, i) => { const ph = ((t * 3 + i * 23) % 120) / 120; const y = 300 + i * 48; return <g key={i}>{seep > 0 ? <path d={`M ${950} ${y} q ${10 + ph * 40 * seep} 10 ${ph * 120 * seep} ${30 + ph * 40}`} stroke="#6FA8DC" strokeWidth={6} fill="none" opacity={seep * (1 - ph * 0.5)} /> : null}</g>; })}
    <ellipse cx={1060} cy={890} rx={90 * seep} ry={12} fill="#8FB6D6" opacity={0.7} />
  </g>
);
