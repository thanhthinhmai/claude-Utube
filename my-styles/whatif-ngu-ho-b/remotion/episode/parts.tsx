import React from 'react';
import {
  LOOKS, Look, Pose, basePose, HEAD, clamp, lerp, rnd, FONT, Glow, LightVeil, Dust, WallTexture, S3, NightSky, Stars, Moon, Skyline,
  MomRoom, MOMROOM, MOM_WINDOW, BackWindow,
} from '../../engine';

// "Nếu bạn có thể ngủ hộ người khác?" The parts this episode adds on top of the kit: the cast, the silver thread of
// the power, the teddy bear, the contract, a big wall clock, and the front hall (the door the man in the suit knocks on).

export const SILVER = '#D8E6FF';
export const SILVER_DEEP = '#9FB8F0';
/** The hero: Pip's rig, hood and round bright head, in a navy hoodie with a mustard beanie over the hood. */
export const HERO: Look = { ...LOOKS.pipHood, jacket: '#2B3550', jacketShade: '#222A40', limb: '#2B3550', accent: '#F2B33D', line: '#10131D', hat: 'beanie', hatC: '#F2B33D' };
// the supporting cast, ours: same rig as the hero, new hair or hats and colours
export const MO: Look = { ...LOOKS.mo, extra: undefined, hairdo: 'tuft', hat: 'cap', hatC: '#D9534F', jacket: '#4F7CAC', jacketShade: '#3F658E', accent: '#F4F1EA', shoe: '#F4F1EA' };
export const SIS: Look = { ...LOOKS.sis, extra: undefined, hairdo: 'buns', jacket: '#7FB069', jacketShade: '#689456', accent: '#F28C6A', hair: '#3A2620' };
export const MOM: Look = { ...LOOKS.mom, extra: undefined, hairdo: 'puff', hair: '#5A3226', jacket: '#C8553D', jacketShade: '#A84430', accent: '#F2D6A0' };
export const SUIT: Look = { ...LOOKS.suit, hairdo: 'flat', hair: '#DADDE3', jacket: '#1F2230', jacketShade: '#171922', limb: '#1F2230', accent: '#E2A93B' };

/** A close-up: the head centred at (x, y) at scale sc. */
export const headPose = (x: number, y: number, sc: number, extra: Partial<Pose> = {}): Pose => ({
  ...basePose, x, y: y - HEAD.y * sc, scale: sc, armL: { a: 14, b: -6 }, armR: { a: 14, b: -6 }, ...extra,
});
export const headOf = (p: Pose) => ({ x: p.x, y: p.y + HEAD.y * p.scale });

/** A set seen soft behind a close-up. */
export const Soft: React.FC<{ x: number; y: number; k: number; dark?: number; blur?: number; children: React.ReactNode }> = ({ x, y, k, dark = 0.22, blur = 16, children }) => (
  <g>
    <g filter={`url(#blur${blur})`}>
      <g transform={`translate(${x} ${y}) scale(${k})`}>{children}</g>
    </g>
    <rect x={-400} y={-400} width={2720} height={1880} fill="#07040C" opacity={dark} />
  </g>
);

/** The power: a glowing silver thread from a to b, drawn on as p goes 0 to 1, with specks drifting along it. */
export const SilverThread: React.FC<{ x0: number; y0: number; x1: number; y1: number; p: number; t: number; lift?: number; w?: number; seed?: number; o?: number }> = ({
  x0, y0, x1, y1, p, t, lift = 160, w = 6, seed = 1, o = 1,
}) => {
  if (p <= 0) return null;
  const n = 40;
  const pts: [number, number][] = [];
  for (let i = 0; i <= n * clamp(p); i++) {
    const u = i / n;
    const x = lerp(x0, x1, u);
    const y = lerp(y0, y1, u) - Math.sin(u * Math.PI) * lift + Math.sin(u * 9 + t / 7 + seed) * 10 * Math.sin(u * Math.PI);
    pts.push([x, y]);
  }
  if (pts.length < 2) return null;
  const d = 'M ' + pts.map(([x, y]) => `${x.toFixed(1)} ${y.toFixed(1)}`).join(' L ');
  const head = pts[pts.length - 1];
  return (
    <g opacity={o}>
      <path d={d} stroke={SILVER_DEEP} strokeWidth={w * 4} fill="none" strokeLinecap="round" opacity={0.25} style={{ filter: 'blur(8px)' }} />
      <path d={d} stroke={SILVER} strokeWidth={w} fill="none" strokeLinecap="round" style={{ filter: `drop-shadow(0 0 ${w * 2}px ${SILVER})` }} />
      {Array.from({ length: 14 }).map((_, i) => {
        const k = (i / 14 + t / 90 + rnd(seed, i) * 0.1) % 1;
        const q = pts[Math.min(pts.length - 1, Math.floor(k * (pts.length - 1)))];
        return <circle key={i} cx={q[0] + (rnd(seed + 3, i) - 0.5) * 30} cy={q[1] + (rnd(seed + 5, i) - 0.5) * 30} r={w * (0.4 + rnd(seed + 7, i) * 0.6)} fill={SILVER} opacity={0.7} />;
      })}
      <circle cx={head[0]} cy={head[1]} r={w * 3} fill={SILVER} opacity={0.9} style={{ filter: `drop-shadow(0 0 ${w * 4}px ${SILVER})` }} />
    </g>
  );
};

/** Silver specks rising off a sleeper (the power at work). */
export const SleepGlow: React.FC<{ x: number; y: number; t: number; s?: number; o?: number; seed?: number }> = ({ x, y, t, s = 1, o = 1, seed = 2 }) => (
  <g opacity={o}>
    <Glow x={x} y={y} r={220 * s} kind="cool" o={0.45} />
    {Array.from({ length: 12 }).map((_, i) => {
      const k = ((t / 60 + rnd(seed, i)) % 1);
      return <circle key={i} cx={x + (rnd(seed + 1, i) - 0.5) * 160 * s + Math.sin(t / 9 + i) * 8 * s} cy={y - k * 220 * s} r={(3 + rnd(seed + 2, i) * 4) * s} fill={SILVER} opacity={0.8 * (1 - k)} />;
    })}
  </g>
);

/** The little sister's teddy bear, as big as a person (sitting), facing front. x, y the bottom middle. */
export const Teddy: React.FC<{ x: number; y: number; s?: number; tilt?: number; lit?: 'L' | 'R' }> = ({ x, y, s = 1, tilt = 0, lit = 'R' }) => {
  const fur = '#B07A4E';
  const shade = '#8C5C38';
  const light = '#D9A070';
  const dx = lit === 'R' ? 1 : -1;
  return (
    <g transform={`translate(${x} ${y}) rotate(${tilt}) scale(${s})`}>
      <ellipse cx={0} cy={4} rx={190} ry={22} fill="#000" opacity={0.35} />
      {/* legs */}
      <ellipse cx={-95} cy={-50} rx={70} ry={55} fill={shade} />
      <ellipse cx={95} cy={-50} rx={70} ry={55} fill={fur} />
      <ellipse cx={-95} cy={-48} rx={36} ry={30} fill="#E8C9A0" />
      <ellipse cx={95} cy={-48} rx={36} ry={30} fill="#EED4AE" />
      {/* body */}
      <ellipse cx={0} cy={-170} rx={140} ry={150} fill={fur} />
      <ellipse cx={-dx * 40} cy={-160} rx={100} ry={130} fill={shade} opacity={0.35} />
      <ellipse cx={0} cy={-150} rx={80} ry={95} fill="#D9B48A" />
      {/* arms */}
      <ellipse cx={-140} cy={-190} rx={45} ry={90} fill={shade} transform="rotate(20 -140 -190)" />
      <ellipse cx={140} cy={-190} rx={45} ry={90} fill={fur} transform="rotate(-20 140 -190)" />
      {/* head */}
      <circle cx={-95} cy={-430} r={48} fill={fur} />
      <circle cx={95} cy={-430} r={48} fill={fur} />
      <circle cx={-95} cy={-430} r={24} fill="#E8C9A0" />
      <circle cx={95} cy={-430} r={24} fill="#E8C9A0" />
      <circle cx={0} cy={-360} r={115} fill={fur} />
      <ellipse cx={0} cy={-325} rx={55} ry={42} fill="#E8C9A0" />
      <ellipse cx={0} cy={-345} rx={20} ry={14} fill="#2A1C18" />
      <path d="M -16 -318 Q 0 -306 16 -318" stroke="#2A1C18" strokeWidth={5} fill="none" strokeLinecap="round" />
      <circle cx={-42} cy={-385} r={11} fill="#1A1210" />
      <circle cx={42} cy={-385} r={11} fill="#1A1210" />
      <circle cx={-38} cy={-389} r={3} fill="#fff" />
      <circle cx={46} cy={-389} r={3} fill="#fff" />
      {/* a ribbon */}
      <path d="M -60 -258 L 60 -258 L 72 -236 L -72 -236 Z" fill="#F28C6A" />
      <path d="M 0 -248 L -46 -280 L -46 -216 Z M 0 -248 L 46 -280 L 46 -216 Z" fill="#E0704E" />
      {/* the rim on the lit side */}
      <path d={`M ${dx * 128} -260 Q ${dx * 150} -170 ${dx * 120} -60`} stroke={light} strokeWidth={8} fill="none" opacity={0.7} />
      <path d={`M ${dx * 70} -455 Q ${dx * 118} -400 ${dx * 112} -330`} stroke={light} strokeWidth={7} fill="none" opacity={0.7} />
    </g>
  );
};

/** The contract: a cream sheet with lines of text, a heading bar, clause boxes, a signature line, a red seal. */
export const Contract: React.FC<{ x: number; y: number; w?: number; rot?: number; torn?: number; mark?: number }> = ({ x, y, w = 420, rot = 0, torn = 0, mark = -1 }) => {
  const h = w * 1.38;
  const line = (i: number, x0: number, len: number, yy: number) => <rect key={i} x={x0} y={yy} width={len} height={w * 0.018} rx={w * 0.009} fill="#B9B0A0" />;
  const sheet = (clip?: string) => (
    <g clipPath={clip}>
      <rect x={-w / 2} y={-h / 2} width={w} height={h} fill="#F2ECDD" />
      <rect x={-w * 0.36} y={-h * 0.43} width={w * 0.72} height={w * 0.05} rx={w * 0.012} fill="#3A3444" />
      {Array.from({ length: 14 }).map((_, i) => line(i, -w * 0.4, w * (i % 4 === 3 ? 0.5 : 0.8), -h * 0.33 + i * h * 0.045))}
      {mark >= 0 ? <rect x={-w * 0.43} y={-h * 0.33 + mark * h * 0.045 - h * 0.012} width={w * 0.86} height={h * 0.1} fill="#FFD27A" opacity={0.35} /> : null}
      <path d={`M ${-w * 0.4} ${h * 0.36} L ${w * 0.05} ${h * 0.36}`} stroke="#3A3444" strokeWidth={w * 0.006} />
      <circle cx={w * 0.28} cy={h * 0.34} r={w * 0.075} fill="#A8323E" />
      <circle cx={w * 0.28} cy={h * 0.34} r={w * 0.05} fill="none" stroke="#7A1E28" strokeWidth={w * 0.008} />
    </g>
  );
  if (torn <= 0) {
    return <g transform={`translate(${x} ${y}) rotate(${rot})`}><rect x={-w / 2 + w * 0.03} y={-h / 2 + w * 0.03} width={w} height={h} fill="#000" opacity={0.3} />{sheet()}</g>;
  }
  // torn in two along a zigzag down the middle, the halves pulled apart and turned
  const zig = Array.from({ length: 9 }).map((_, i) => `${(i % 2 ? 1 : -1) * w * 0.03} ${-h / 2 + (i * h) / 8}`).join(' L ');
  return (
    <g transform={`translate(${x} ${y}) rotate(${rot})`}>
      <defs>
        <clipPath id={`ctL${Math.round(w)}`}><path d={`M ${-w} ${-h} L ${-w * 0.03} ${-h} L ${zig} L ${-w * 0.03} ${h} L ${-w} ${h} Z`} /></clipPath>
        <clipPath id={`ctR${Math.round(w)}`}><path d={`M ${w} ${-h} L ${-w * 0.03} ${-h} L ${zig} L ${-w * 0.03} ${h} L ${w} ${h} Z`} /></clipPath>
      </defs>
      <g transform={`translate(${-torn * w * 0.4} ${torn * 20}) rotate(${-torn * 14})`}>{sheet(`url(#ctL${Math.round(w)})`)}</g>
      <g transform={`translate(${torn * w * 0.4} ${torn * 10}) rotate(${torn * 12})`}>{sheet(`url(#ctR${Math.round(w)})`)}</g>
    </g>
  );
};

/** A big round wall clock, front-on: r the radius, `sec` the second hand's position in seconds (0..60), h/m the time. */
export const BigClock: React.FC<{ x: number; y: number; r: number; h?: number; m?: number; sec?: number; lit?: number }> = ({ x, y, r, h = 3, m = 0, sec = 0, lit = 1 }) => {
  const ang = (v: number, per: number) => (v / per) * 360;
  const hand = (deg: number, len: number, wd: number, c: string) => (
    <path d={`M 0 ${r * 0.12} L 0 ${-len}`} stroke={c} strokeWidth={wd} strokeLinecap="round" transform={`rotate(${deg})`} />
  );
  return (
    <g transform={`translate(${x} ${y})`}>
      <circle cx={r * 0.05} cy={r * 0.06} r={r * 1.06} fill="#000" opacity={0.4} />
      <circle r={r * 1.06} fill="#2A2232" />
      <circle r={r} fill="#E9E1CF" />
      <circle r={r} fill="#FFC98A" opacity={0.12 * lit} />
      {Array.from({ length: 60 }).map((_, i) => (
        <path key={i} d={`M 0 ${-r * 0.93} L 0 ${-r * (i % 5 ? 0.88 : 0.8)}`} stroke="#3A3444" strokeWidth={i % 5 ? r * 0.012 : r * 0.03} transform={`rotate(${i * 6})`} />
      ))}
      {hand(ang(h + m / 60, 12), r * 0.5, r * 0.06, '#2A2630')}
      {hand(ang(m, 60), r * 0.75, r * 0.04, '#2A2630')}
      {hand(ang(sec, 60), r * 0.82, r * 0.016, '#D93A3A')}
      <circle r={r * 0.05} fill="#D93A3A" />
      <path d={`M ${-r * 0.75} ${-r * 0.65} A ${r} ${r} 0 0 1 ${r * 0.2} ${-r * 0.98}`} stroke="#fff" strokeWidth={r * 0.04} fill="none" opacity={0.35} />
    </g>
  );
};

// ---------- the front hall at night: the door the man in the suit stands in ----------
export const DOOR = { x0: 820, x1: 1130, y0: 210, y1: 900 };
/** The front hall seen from inside: dark walls, the front door open onto the porch light and the night street, a hall
 * table with a lamp, coat hooks, a shoe rack, frames, the door mat. Draw the man in the suit at about (975, 640). */
export const Hall: React.FC<{ t: number; id?: string; open?: number; porch?: number }> = ({ t, id = 'hall', open = 1, porch = 1 }) => {
  const D = DOOR;
  const floorY = D.y1;
  const lamp = { x: 1430, y: 560 };
  return (
    <g>
      <rect x={-400} y={-400} width={2720} height={1880} fill={S3.wall} />
      <WallTexture rect={[-400, -400, 2720, 1300]} />
      {/* wainscot */}
      <rect x={-400} y={640} width={2720} height={floorY - 640} fill="#2B2432" />
      {Array.from({ length: 22 }).map((_, i) => <rect key={i} x={-380 + i * 130} y={668} width={100} height={floorY - 700} rx={6} fill="none" stroke="#231C29" strokeWidth={5} />)}
      <rect x={-400} y={630} width={2720} height={14} fill="#4E4250" />
      {/* floor boards */}
      <rect x={-400} y={floorY} width={2720} height={700} fill="#2A2030" />
      {Array.from({ length: 16 }).map((_, i) => <path key={i} d={`M ${-400 + i * 190} ${floorY} L ${-900 + i * 260} 1480`} stroke="#211A27" strokeWidth={4} />)}
      {/* the doorway: the night outside */}
      <g>
        <clipPath id={`${id}d`}><rect x={D.x0} y={D.y0} width={D.x1 - D.x0} height={D.y1 - D.y0} /></clipPath>
        <g clipPath={`url(#${id}d)`}>
          <NightSky id={`${id}ns`} x0={D.x0} y0={D.y0} w={D.x1 - D.x0} h={D.y1 - D.y0} horizonY={640} />
          <Stars seed={4} x0={D.x0} y0={D.y0} w={D.x1 - D.x0} h={200} t={t} />
          <Skyline y={620} seed={9} color="#1C1F3A" h={140} />
          <rect x={D.x0} y={700} width={D.x1 - D.x0} height={200} fill="#2A2A3E" />
          <rect x={D.x0} y={760} width={D.x1 - D.x0} height={140} fill="#3A3448" />
          {/* the porch light pool */}
          <ellipse cx={(D.x0 + D.x1) / 2} cy={820} rx={260} ry={60} fill="#FFC98A" opacity={0.25 * porch} />
        </g>
        {/* the door itself, swung inward on the left */}
        <polygon points={`${D.x0},${D.y0} ${D.x0 - 170 * open},${D.y0 - 30 * open} ${D.x0 - 170 * open},${D.y1 + 40 * open} ${D.x0},${D.y1}`} fill="#3A2A2E" />
        <polygon points={`${D.x0 - 10},${D.y0 + 40} ${D.x0 - 150 * open},${D.y0 + 20} ${D.x0 - 150 * open},${D.y0 + 300} ${D.x0 - 10},${D.y0 + 300}`} fill="#4A3438" opacity={0.6} />
        <circle cx={D.x0 - 140 * open} cy={560} r={12} fill="#C9A24A" />
        {/* frame and trim */}
        <rect x={D.x0 - 26} y={D.y0 - 30} width={D.x1 - D.x0 + 52} height={30} fill="#4A3E4A" />
        <rect x={D.x0 - 26} y={D.y0 - 30} width={26} height={D.y1 - D.y0 + 30} fill="#4A3E4A" />
        <rect x={D.x1} y={D.y0 - 30} width={26} height={D.y1 - D.y0 + 30} fill="#4A3E4A" />
        <path d={`M ${D.x1 + 26} ${D.y0 - 30} L ${D.x1 + 26} ${D.y1}`} stroke={S3.warm} strokeWidth={3} opacity={0.4} />
      </g>
      {/* the porch lamp outside, above the door */}
      <rect x={(D.x0 + D.x1) / 2 - 20} y={D.y0 - 100} width={40} height={56} rx={8} fill="#2A2232" />
      <circle cx={(D.x0 + D.x1) / 2} cy={D.y0 - 66} r={14} fill="#FFE2A8" />
      {/* coat hooks with coats on the left */}
      <rect x={260} y={300} width={360} height={18} rx={6} fill="#4A3E4A" />
      {[300, 400, 500, 580].map((x, i) => (
        <g key={i}>
          <circle cx={x} cy={322} r={9} fill="#C9A24A" />
          <path d={`M ${x - 40} 330 Q ${x} 320 ${x + 40} 330 L ${x + 52} ${560 + (i % 2) * 40} L ${x - 52} ${560 + (i % 2) * 40} Z`} fill={['#5E6E46', '#8A5A6A', '#3E5A7A', '#E9C46A'][i]} opacity={0.85} />
          <path d={`M ${x} 332 L ${x} ${540 + (i % 2) * 40}`} stroke="#000" strokeWidth={3} opacity={0.25} />
        </g>
      ))}
      {/* shoe rack under the coats */}
      <rect x={250} y={820} width={400} height={80} fill="#3A2E3A" />
      {[0, 1, 2, 3, 4].map((i) => <ellipse key={i} cx={290 + i * 80} cy={816} rx={34} ry={14} fill={['#D9534F', '#F6EFE3', '#3E8C86', '#F28C6A', '#2A2630'][i]} />)}
      {/* frames on the right wall */}
      <rect x={1270} y={240} width={150} height={190} fill="#4A3E4A" />
      <rect x={1284} y={254} width={122} height={162} fill="#6A8AA0" />
      <circle cx={1345} cy={320} r={30} fill="#E9C46A" />
      <rect x={1460} y={280} width={200} height={140} fill="#4A3E4A" />
      <rect x={1474} y={294} width={172} height={112} fill="#8A6A5A" />
      {/* the hall table with its lamp (the light inside) */}
      <rect x={1300} y={680} width={300} height={20} fill="#5A4450" />
      <rect x={1316} y={700} width={14} height={200} fill="#3A2E3A" />
      <rect x={1570} y={700} width={14} height={200} fill="#3A2E3A" />
      <ellipse cx={1450} cy={905} rx={170} ry={14} fill="#000" opacity={0.35} />
      <rect x={1418} y={600} width={24} height={80} fill="#C9A24A" />
      <path d={`M ${lamp.x - 70} ${lamp.y + 40} L ${lamp.x + 70} ${lamp.y + 40} L ${lamp.x + 45} ${lamp.y - 40} L ${lamp.x - 45} ${lamp.y - 40} Z`} fill="#F3D9A8" />
      <rect x={1500} y={650} width={60} height={30} rx={4} fill="#2A2232" />
      {/* the mat */}
      <polygon points={`${D.x0 - 30},${floorY + 10} ${D.x1 + 30},${floorY + 10} ${D.x1 + 70},${floorY + 70} ${D.x0 - 70},${floorY + 70}`} fill="#6A4A3A" />
      {/* the veil, then the lights again */}
      <LightVeil id={`${id}v`} lights={[[(D.x0 + D.x1) / 2, 560, 420], [lamp.x, lamp.y, 330]]} o={0.4} />
      <Glow x={(D.x0 + D.x1) / 2} y={D.y0 - 66} r={260} o={0.7 * porch} />
      <Glow x={(D.x0 + D.x1) / 2} y={700} r={420} o={0.35 * porch} />
      <Glow x={lamp.x} y={lamp.y} r={280} o={0.6} />
      <Dust t={t} seed={11} x0={D.x0 - 100} y0={D.y0} w={D.x1 - D.x0 + 200} h={500} />
    </g>
  );
};

/** The little sister's room at night: the MomRoom set with its lamp on as a night light and the window onto the
 * night (moon, stars, the lit city) instead of the dawn. */
export const SisRoom: React.FC<{ t: number; id: string; clock?: string; duvet?: boolean; lamp?: number; morning?: number }> = ({ t, id, clock = '03:00', duvet = true, lamp = 0.9, morning = 0 }) => (
  <g>
    <MomRoom t={t} id={id} clock={clock} dawn={morning} lamp={lamp} duvet={duvet} />
    {morning > 0 ? null : (
      <g>
        <BackWindow r={MOMROOM} id={`${id}n`} t={t} x0={MOM_WINDOW.x0} x1={MOM_WINDOW.x1} y0={MOM_WINDOW.y0} y1={MOM_WINDOW.y1} cols={2} night />
        <Glow x={(MOM_WINDOW.x0 + MOM_WINDOW.x1) / 2} y={MOM_WINDOW.y0 + 60} r={260} kind="cool" o={0.35} />
      </g>
    )}
  </g>
);

/** A little digital readout chip, top left: the day counter. */
export const DayReadout: React.FC<{ t: number; text: string; x?: number; y?: number }> = ({ t, text, x = 90, y = 90 }) => {
  const p = clamp(t / 6);
  return (
    <g opacity={p} transform={`translate(${x} ${y + (1 - p) * 10})`}>
      <rect x={0} y={0} width={text.length * 30 + 60} height={64} rx={32} fill="#0E0C1E" opacity={0.75} />
      <circle cx={34} cy={32} r={9} fill="#FF6A3A" opacity={0.6 + 0.4 * Math.sin(t / 4)} />
      <text x={58} y={44} fontFamily={FONT.ui} fontSize={34} fill="#F6EFE3" letterSpacing={2}>{text}</text>
    </g>
  );
};

export const nightCity = (seed: number) => <Skyline y={700} seed={seed} color="#1A1C36" h={160} />;
export { Moon };

// ---------- the neighbourhood at night: rooftops, lit windows, a low wall, a street lamp ----------
type Bld = { x: number; w: number; h: number; c: string; roof: number };
const town = (seed: number, y: number, n: number, x0: number, x1: number, hMin: number, hMax: number, c: string[]): Bld[] => {
  const out: Bld[] = [];
  let x = x0;
  for (let i = 0; i < n && x < x1; i++) {
    const w = 120 + rnd(seed, i) * 160;
    out.push({ x, w, h: hMin + rnd(seed + 1, i) * (hMax - hMin), c: c[i % c.length], roof: Math.floor(rnd(seed + 2, i) * 3) });
    x += w + 6 + rnd(seed + 3, i) * 30;
  }
  return out;
};
const ROW_FAR = town(21, 0, 30, -400, 2400, 220, 420, ['#1A1C36', '#1E2140', '#181A30']);
const ROW_MID = town(37, 0, 24, -400, 2400, 160, 300, ['#262A48', '#2C2848', '#232640']);

/** A row of buildings standing on `base`, windows lit unless `dark` (0..1) has swept them off from the left. */
const Row: React.FC<{ b: Bld[]; base: number; seed: number; dark: number; win: string; t: number; k?: number }> = ({ b, base, seed, dark, win, t, k = 1 }) => (
  <g>
    {b.map((q, i) => {
      const top = base - q.h * k;
      const cols = Math.max(2, Math.floor(q.w / 46));
      const rows = Math.max(2, Math.floor((q.h * k) / 60));
      return (
        <g key={i}>
          <rect x={q.x} y={top} width={q.w} height={q.h * k + 400} fill={q.c} />
          {q.roof === 1 ? <polygon points={`${q.x - 8},${top} ${q.x + q.w / 2},${top - 50 * k} ${q.x + q.w + 8},${top}`} fill={q.c} /> : null}
          {q.roof === 2 ? <rect x={q.x + q.w * 0.6} y={top - 40 * k} width={24} height={40 * k} fill={q.c} /> : null}
          {Array.from({ length: cols * rows }).map((_, j) => {
            const cx = j % cols;
            const cy = Math.floor(j / cols);
            const lit = rnd(seed + i, j) > 0.45;
            const off = (q.x + 400) / 2800 + rnd(seed + 9, j) * 0.15 < dark;
            if (!lit || off) return null;
            const fl = 0.75 + 0.25 * Math.sin(t / (20 + rnd(seed + 5, j) * 30) + j);
            return <rect key={j} x={q.x + 14 + cx * ((q.w - 28) / cols)} y={top + 18 + cy * 60 * k} width={((q.w - 28) / cols) * 0.55} height={26 * k} fill={win} opacity={fl} />;
          })}
        </g>
      );
    })}
  </g>
);

/** The neighbourhood at night from a window or a roof: sky, moon, stars, two rows of buildings, a near brick wall at
 * `wall` (its top edge y; omit for none), a street lamp at `lampX`. `dark` (0..1) puts the windows out from the left. */
export const NightTown: React.FC<{ t: number; id: string; dark?: number; wall?: number; lampX?: number; moon?: { x: number; y: number }; warm?: number }> = ({
  t, id, dark = 0, wall, lampX, moon = { x: 1480, y: 190 }, warm = 0,
}) => (
  <g>
    <NightSky id={`${id}s`} horizonY={760} />
    <Stars seed={7} x0={-400} y0={-400} w={2720} h={900} t={t} n={90} />
    <Moon x={moon.x} y={moon.y} r={58} />
    <Glow x={moon.x} y={moon.y} r={360} kind="cool" o={0.45} />
    {warm > 0 ? <rect x={-400} y={300} width={2720} height={600} fill="#FF9A5A" opacity={0.12 * warm} /> : null}
    <Row b={ROW_FAR} base={720} seed={41} dark={dark} win="#FFD9A0" t={t} />
    <rect x={-400} y={560} width={2720} height={300} fill="#0E1024" opacity={0.25} />
    <Row b={ROW_MID} base={860} seed={53} dark={dark} win="#FFC77A" t={t} k={1.2} />
    {wall !== undefined ? (
      <g>
        <rect x={-400} y={wall} width={2720} height={1200} fill="#3A2E3E" />
        {Array.from({ length: 70 }).map((_, i) => (
          <rect key={i} x={-400 + (i % 35) * 80 + (Math.floor(i / 35) % 2) * 40} y={wall + 20 + Math.floor(i / 35) * 44} width={74} height={38} fill="#43354A" />
        ))}
        <rect x={-400} y={wall - 16} width={2720} height={22} fill="#4E4058" />
        <path d={`M -400 ${wall - 16} L 2320 ${wall - 16}`} stroke="#BFD4FF" strokeWidth={3} opacity={0.35} />
      </g>
    ) : null}
    {lampX !== undefined ? (
      <g>
        <rect x={lampX - 9} y={300} width={18} height={900} fill="#1A1626" />
        <path d={`M ${lampX} 310 Q ${lampX + 40} 280 ${lampX + 80} 300`} stroke="#1A1626" strokeWidth={12} fill="none" />
        <path d={`M ${lampX + 50} 300 L ${lampX + 110} 300 L ${lampX + 96} 326 L ${lampX + 64} 326 Z`} fill="#2A2436" />
        <ellipse cx={lampX + 80} cy={328} rx={22} ry={8} fill="#FFE2A8" />
        <Glow x={lampX + 80} y={330} r={300} o={0.7} />
        <path d={`M ${lampX + 60} 330 L ${lampX - 160} ${(wall ?? 1000) + 10} L ${lampX + 320} ${(wall ?? 1000) + 10} L ${lampX + 100} 330 Z`} fill="#FFD9A0" opacity={0.07} />
      </g>
    ) : null}
  </g>
);

// ---------- the bread cart at the end of the lane ----------
export const SELLER: Look = { ...LOOKS.mom, extra: undefined, hairdo: 'flat', jacket: '#4F7CAC', jacketShade: '#3F658E', hair: '#1E1418', accent: '#F2D6A0' };
/** A conical leaf hat on a head at h, scale sc. */
export const LeafHat: React.FC<{ h: { x: number; y: number }; sc: number; tilt?: number }> = ({ h, sc, tilt = 0 }) => (
  <g transform={`translate(${h.x} ${h.y - 40 * sc}) rotate(${tilt}) scale(${sc})`}>
    <polygon points="-110,10 0,-80 110,10" fill="#E9D9A8" />
    <polygon points="0,-80 110,10 20,10" fill="#CDBB86" />
    <path d="M -110 10 L 110 10" stroke="#B8A470" strokeWidth={5} />
    {[-60, -25, 15, 50].map((x, i) => <path key={i} d={`M 0 -80 L ${x * 1.6} 10`} stroke="#C9B680" strokeWidth={2} />)}
  </g>
);
/** The bread cart side-on: a glass case of baguettes, a charcoal grill glowing, a bare bulb on a pole. x, y the front
 * bottom corner on the left; about 640 wide. */
export const BreadCart: React.FC<{ x: number; y: number; s?: number; t: number; bulb?: number }> = ({ x, y, s = 1, t, bulb = 1 }) => (
  <g transform={`translate(${x} ${y}) scale(${s})`}>
    <ellipse cx={320} cy={10} rx={360} ry={22} fill="#000" opacity={0.4} />
    {/* wheels */}
    {[80, 560].map((wx, i) => <g key={i}><circle cx={wx} cy={-40} r={44} fill="#1A1626" /><circle cx={wx} cy={-40} r={14} fill="#5A5466" /></g>)}
    {/* the cart body */}
    <rect x={0} y={-300} width={640} height={230} fill="#3E6A8A" />
    <rect x={0} y={-300} width={640} height={22} fill="#5A88A8" />
    <rect x={30} y={-260} width={580} height={150} rx={8} fill="#2E5270" />
    <text x={320} y={-160} textAnchor="middle" fontFamily={FONT.title} fontWeight={800} fontSize={64} fill="#F6EFE3" opacity={0.0}>.</text>
    {/* the glass case with baguettes */}
    <rect x={20} y={-520} width={420} height={220} fill="#BFD4E8" opacity={0.22} stroke="#D8E6F0" strokeWidth={6} />
    {[0, 1, 2, 3, 4].map((i) => (
      <g key={i} transform={`translate(${70 + i * 76} ${-340 - (i % 2) * 40}) rotate(-28)`}>
        <ellipse cx={0} cy={0} rx={30} ry={110} fill="#D99A4E" />
        <ellipse cx={-8} cy={0} rx={14} ry={96} fill="#E8B36A" />
        {[-60, -20, 20, 60].map((d, k) => <path key={k} d={`M -18 ${d} L 18 ${d - 16}`} stroke="#B87A3A" strokeWidth={5} />)}
      </g>
    ))}
    {/* the grill: coals glowing */}
    <rect x={460} y={-370} width={160} height={70} fill="#2A2226" />
    {[0, 1, 2, 3, 4, 5].map((i) => <circle key={i} cx={480 + i * 24} cy={-372} r={10} fill="#FF7A3A" opacity={0.6 + 0.4 * Math.sin(t / 5 + i)} />)}
    <Glow x={540} y={-380} r={160} kind="warm" o={0.5} />
    {/* the pole and the bare bulb */}
    <rect x={620} y={-760} width={12} height={460} fill="#1A1626" />
    <path d="M 626 -760 L 520 -760 L 520 -720" stroke="#1A1626" strokeWidth={8} fill="none" />
    <circle cx={520} cy={-700} r={20} fill="#FFF2C8" opacity={bulb} />
    <Glow x={520} y={-700} r={380} o={0.75 * bulb} />
  </g>
);
