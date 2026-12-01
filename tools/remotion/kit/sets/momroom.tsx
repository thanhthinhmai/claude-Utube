import React from 'react';
import { makeRoom, Box, S3 } from '../room';
import { Glow, LightVeil } from '../light';
import { RoomShell, BackWindow, WallFrame, FloorShadow } from '../furnish';
import { AlarmClock } from '../props';

// Mum's bedroom at dawn, built with the room kit (added for "skip-sleep"): a double bed against the back wall in the
// middle, a nightstand each side (a lamp on the right, the alarm clock on the left), the window on the back wall to
// the left with the first light coming in, two frames over the bed, a wardrobe on the right wall, a dresser and
// a chair on the left, a rug at the foot of the bed. The light is cool blue dawn from the window; the lamp is off.
// Someone in bed: draw <MomRoom duvet={false} />, the character at momSit(u), then <MomDuvet /> over their legs.
export const MOMROOM = makeRoom({ x: 960, y: 500 }, { x0: 500, x1: 1420, y0: 320, y1: 742 }, 3.4);

const DAWN = { wall: '#3A4364', side: '#30385A', floor: '#2E2A3C', ceiling: '#1C2034', lines: '#1E1A2A' };
const BED = { u0: 0.34, u1: 0.7, top: 0.8, w1: 0.5 };
export const MOM_WINDOW = { x0: 560, x1: 760, y0: 372, y1: 590 };

/** Hip point and scale for someone sitting up in the bed at u (0.38 to 0.66), against the pillows. */
export const momSit = (u: number, w = 0.09) => {
  const p = MOMROOM.P(u, BED.top - 0.02, w);
  return { x: p.x, y: p.y, scale: (0.62 * 422 * MOMROOM.s(w)) / 378 };
};
/** Where someone stands on the floor beside the bed (the right side), at depth w. */
export const momFloor = (u: number, w: number) => {
  const p = MOMROOM.P(u, 1, w);
  return { x: p.x, y: p.y, s: MOMROOM.s(w) / MOMROOM.s(0.3) };
};

/** The duvet over the bed from the pillows' edge (`from`) to the foot. */
export const MomDuvet: React.FC<{ from?: number }> = ({ from = 0.14 }) => {
  const { Q, P } = MOMROOM;
  return (
    <g>
      <polygon points={Q([[BED.u0 - 0.01, BED.top - 0.01, from], [BED.u1 + 0.01, BED.top - 0.01, from], [BED.u1 + 0.012, BED.top - 0.01, BED.w1 + 0.012], [BED.u0 - 0.012, BED.top - 0.01, BED.w1 + 0.012]])} fill="#8A6A8E" />
      <polygon points={Q([[BED.u0 - 0.012, BED.top - 0.01, BED.w1 + 0.012], [BED.u1 + 0.012, BED.top - 0.01, BED.w1 + 0.012], [BED.u1 + 0.012, 0.94, BED.w1 + 0.012], [BED.u0 - 0.012, 0.94, BED.w1 + 0.012]])} fill="#6E5274" />
      <polygon points={Q([[BED.u1 + 0.012, BED.top - 0.01, from], [BED.u1 + 0.012, BED.top - 0.01, BED.w1 + 0.012], [BED.u1 + 0.012, 0.95, BED.w1 + 0.012], [BED.u1 + 0.012, 0.95, from]])} fill="#5E4464" />
      {[0.24, 0.34, 0.44].map((w, i) => (
        <path key={i} d={`M ${P(BED.u0, BED.top - 0.01, w).x} ${P(BED.u0, BED.top - 0.01, w).y} L ${P(BED.u1, BED.top - 0.01, w).x} ${P(BED.u1, BED.top - 0.01, w).y}`} stroke="#7A5C80" strokeWidth={3} />
      ))}
      <polygon points={Q([[BED.u0 - 0.01, BED.top - 0.012, from], [BED.u1 + 0.01, BED.top - 0.012, from], [BED.u1 + 0.01, BED.top - 0.012, from + 0.035], [BED.u0 - 0.01, BED.top - 0.012, from + 0.035]])} fill="#E8E2D6" />
      <path d={`M ${P(BED.u0 - 0.012, BED.top - 0.01, from).x} ${P(BED.u0 - 0.012, BED.top - 0.01, from).y} L ${P(BED.u0 - 0.012, BED.top - 0.01, BED.w1).x} ${P(BED.u0 - 0.012, BED.top - 0.01, BED.w1).y}`} stroke="#BFD4FF" strokeWidth={3} opacity={0.45} />
    </g>
  );
};

/** Mum's room. `clock` is what the alarm clock reads, `dawn` (0..1) how much first light comes in. */
export const MomRoom: React.FC<{ t: number; id?: string; clock?: string; dawn?: number; duvet?: boolean; lamp?: number }> = ({
  t, id = 'mom', clock = '06:00', dawn = 0.6, duvet = true, lamp = 0,
}) => {
  const r = MOMROOM;
  const { P, Q } = r;
  const nsL = { u0: 0.24, u1: 0.32 };
  const nsR = { u0: 0.72, u1: 0.8 };
  const clockAt = P(0.28, 0.78, 0.06);
  const lampAt = P(0.76, 0.78, 0.06);
  return (
    <g>
      <RoomShell r={r} id={id} wall={DAWN.wall} side={DAWN.side} floorC={DAWN.floor} ceiling={DAWN.ceiling} lines={DAWN.lines} />
      {/* the window and its first light */}
      <BackWindow r={r} id={`${id}w`} t={t} x0={MOM_WINDOW.x0} x1={MOM_WINDOW.x1} y0={MOM_WINDOW.y0} y1={MOM_WINDOW.y1} sun={{ x: 700, y: 600 - 30 * dawn }} cols={2} />
      <polygon points={Q([[0.1, 1, 0.05], [0.3, 1, 0.05], [0.42, 1, 0.6], [0.16, 1, 0.6]])} fill="#BFD4FF" opacity={0.1 * dawn} style={{ mixBlendMode: 'screen' }} />
      {/* frames over the bed, a mirror by the window */}
      <WallFrame x={800} y={392} w={130} h={92} art={1} />
      <WallFrame x={960} y={392} w={130} h={92} art={2} />
      <rect x={1160} y={384} width={70} height={130} rx={34} fill="#1E1824" />
      <rect x={1168} y={392} width={54} height={114} rx={27} fill="#5A6A92" />
      <path d="M 1180 410 L 1200 470" stroke="#BFD4FF" strokeWidth={5} opacity={0.5} />
      {/* the wardrobe on the right wall */}
      <FloorShadow r={r} u={[0.88, 1]} w={[0.1, 0.46]} o={0.4} />
      <Box r={r} u={[0.88, 1]} v={[0.08, 1]} w={[0.1, 0.46]} front="#3E3446" side="#322A3A" top="#4A3E52" />
      <polygon points={Q([[0.88, 0.12, 0.28], [0.88, 0.12, 0.282], [0.88, 0.97, 0.282], [0.88, 0.97, 0.28]])} fill="#1E1824" />
      {/* the dresser and a chair with clothes on the left */}
      <FloorShadow r={r} u={[0, 0.12]} w={[0.36, 0.6]} />
      <Box r={r} u={[0, 0.1]} v={[0.72, 1]} w={[0.36, 0.6]} front="#4A3A40" top="#5E4A50" side="#3A2C32" rim />
      {(() => {
        const a = P(0.04, 0.72, 0.42);
        const s = r.s(0.42);
        return (
          <g>
            <rect x={a.x - 16 * s} y={a.y - 50 * s} width={28 * s} height={50 * s} rx={6 * s} fill="#C9A46A" />
            <circle cx={a.x + 30 * s} cy={a.y - 14 * s} r={14 * s} fill="#E8C0D0" />
          </g>
        );
      })()}
      {/* the bed: headboard, frame, sheet, two pillows */}
      <polygon points={Q([[BED.u0, 1, 0.03], [BED.u1 + 0.03, 1, 0.03], [BED.u1 + 0.03, 1, BED.w1 + 0.03], [BED.u0, 1, BED.w1 + 0.03]])} fill="#000" opacity={0.4} />
      <Box r={r} u={[BED.u0, BED.u1]} v={[0.5, 1]} w={[0, 0.03]} front="#5A4450" side="#46343E" top="#6A5260" rim />
      <Box r={r} u={[BED.u0, BED.u1]} v={[0.86, 1]} w={[0.03, BED.w1]} front="#46343E" side="#36282F" top="#54404A" />
      <Box r={r} u={[BED.u0 + 0.005, BED.u1 - 0.005]} v={[BED.top, 0.87]} w={[0.03, BED.w1 - 0.005]} front="#D8D2C4" side="#B8B2A6" top="#E6E0D2" />
      {[0.43, 0.61].map((u, i) => {
        const a = P(u - 0.075, BED.top, 0.04);
        const b = P(u + 0.075, BED.top, 0.04);
        const c = P(u, BED.top, 0.09);
        return (
          <path key={`pw${i}`} d={`M ${a.x} ${a.y} Q ${a.x - 8} ${a.y - 34} ${(a.x + b.x) / 2} ${a.y - 40} Q ${b.x + 8} ${b.y - 34} ${b.x} ${b.y} Q ${c.x} ${c.y + 8} ${a.x} ${a.y} Z`} fill={i ? '#E9E2D2' : '#DCD4C4'} />
        );
      })}
      {duvet ? <MomDuvet /> : null}
      {/* nightstands: the clock on the left one, the lamp on the right one */}
      {[nsL, nsR].map((n, i) => (
        <g key={`ns${i}`}>
          <FloorShadow r={r} u={[n.u0, n.u1]} w={[0.01, 0.11]} />
          <Box r={r} u={[n.u0, n.u1]} v={[0.78, 1]} w={[0.01, 0.11]} front="#4A3A36" top="#5E4A44" side="#3A2C29" rim />
        </g>
      ))}
      <AlarmClock x={clockAt.x} y={clockAt.y} s={0.32 * r.s(0.06)} text={clock} />
      <g>
        <path d={`M ${lampAt.x - 8} ${lampAt.y} L ${lampAt.x + 8} ${lampAt.y} L ${lampAt.x + 4} ${lampAt.y - 60} L ${lampAt.x - 4} ${lampAt.y - 60} Z`} fill="#2A2228" />
        <path d={`M ${lampAt.x - 36} ${lampAt.y - 60} L ${lampAt.x + 36} ${lampAt.y - 60} L ${lampAt.x + 24} ${lampAt.y - 104} L ${lampAt.x - 24} ${lampAt.y - 104} Z`} fill={lamp > 0.5 ? '#FFE2A8' : '#9A8A86'} />
        {lamp > 0 ? <Glow x={lampAt.x} y={lampAt.y - 80} r={260} o={0.5 * lamp} /> : null}
      </g>
      {/* the rug and slippers at the foot of the bed */}
      <polygon points={Q([[0.3, 1, 0.56], [0.76, 1, 0.56], [0.76, 1, 0.86], [0.3, 1, 0.86]])} fill="#4A3A5A" />
      <polygon points={Q([[0.33, 1, 0.59], [0.73, 1, 0.59], [0.73, 1, 0.83], [0.33, 1, 0.83]])} fill="none" stroke="#6A5880" strokeWidth={5} />
      {[[0.42, 0.62], [0.47, 0.64]].map(([u, w], i) => {
        const p = P(u, 1, w);
        const s = r.s(w) * 0.6;
        return <ellipse key={`sl${i}`} cx={p.x} cy={p.y} rx={40 * s} ry={14 * s} fill="#E8C0D0" />;
      })}
      {/* dawn: a cool veil, the window's light the only bright thing */}
      <LightVeil id={`${id}v`} lights={[[660, 480, 520], [1280, 300, 240]]} o={0.5 - 0.15 * dawn} />
      <Glow x={660} y={500} r={420} kind="cool" o={0.35 * dawn} />
      <rect x={-400} y={-400} width={2720} height={1880} fill={S3.warm} opacity={0} />
    </g>
  );
};
