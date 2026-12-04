import React from 'react';
import {
  ShotProps, camT, clamp, lerp, easeOut, easeIn, backOut, kf, rnd, shake,
  Glow, Cone, Dust, Foreground, FONT, Hero,
  Schematic, SCH, DrawOn, SchLabel, CountUp,
} from '../../engine';
import { BUNKER, BD, ShelterCrowd, Zzz, Canteen, ControlRoom, Dorm, Storeroom, RingFlash, PIM_K, ShoutArcs, CanteenTable, canteenRow, controlFeet } from './parts';
import { Move, Mv, Hand, Stick, num, at, headPose, P, Fig, act, Act, Who, DayClock, ClockWall, DoorSet, SoftSet, Beam } from './kinds';

// thousand-days: inserts (hands and objects), schematics, high angles, over-the-shoulder and low angles.

const mvOf = (m: Mv | undefined, seed: number, dir = 1): Mv => ({ z: [1.05, 1.4], px: 360 * dir, fl: 14, seed, ...(m || {}) });
const bg = (c: string) => <rect x={-400} y={-400} width={2720} height={1880} fill={c} />;
const DARK = '#0A0C18';
const PillShape: React.FC<{ x: number; y: number; s: number; rot?: number; cut?: number }> = ({ x, y, s, rot = 0, cut = 1 }) => (
  <g transform={`translate(${x} ${y}) rotate(${rot}) scale(${s})`}>
    <clipPath id={`pc${Math.round(x)}${Math.round(y)}`}><rect x={-60} y={-40} width={120 * cut} height={80} /></clipPath>
    <g clipPath={`url(#pc${Math.round(x)}${Math.round(y)})`}>
      <ellipse cx={0} cy={0} rx={60} ry={34} fill="#F2C445" stroke="#7A5A10" strokeWidth={5} />
      <path d="M -40 -12 Q 0 -26 40 -12" stroke="#FFF2B0" strokeWidth={6} fill="none" opacity={0.7} />
    </g>
  </g>
);
const Key: React.FC<{ x: number; y: number; s?: number; rot?: number; c?: string }> = ({ x, y, s = 1, rot = 0, c = '#E8D29A' }) => (
  <g transform={`translate(${x} ${y}) rotate(${rot}) scale(${s})`}>
    <circle cx={-220} cy={0} r={110} fill="none" stroke="#121019" strokeWidth={56} />
    <rect x={-122} y={-34} width={396} height={68} rx={14} fill="#121019" />
    <circle cx={-220} cy={0} r={110} fill="none" stroke={c} strokeWidth={40} />
    <rect x={-120} y={-26} width={380} height={52} rx={12} fill={c} />
    <rect x={180} y={20} width={40} height={80} rx={8} fill={c} stroke="#121019" strokeWidth={6} />
    <rect x={110} y={20} width={40} height={60} rx={8} fill={c} stroke="#121019" strokeWidth={6} />
    <path d="M -300 -40 Q -220 -90 -140 -40" stroke="#FFF2C0" strokeWidth={10} fill="none" opacity={0.6} />
  </g>
);
const Rabbit: React.FC<{ x: number; y: number; s?: number; rot?: number }> = ({ x, y, s = 1, rot = 0 }) => (
  <g transform={`translate(${x} ${y}) rotate(${rot}) scale(${s})`}>
    <ellipse cx={0} cy={-260} rx={44} ry={130} fill="#D8CFC0" stroke="#121019" strokeWidth={8} />
    <ellipse cx={0} cy={-260} rx={20} ry={90} fill="#E8A8A0" />
    <ellipse cx={90} cy={-230} rx={40} ry={120} fill="#D8CFC0" stroke="#121019" strokeWidth={8} transform="rotate(25 90 -230)" />
    <circle cx={40} cy={-60} r={130} fill="#D8CFC0" stroke="#121019" strokeWidth={8} />
    <circle cx={0} cy={-80} r={14} fill="#121019" /><circle cx={80} cy={-80} r={14} fill="#121019" />
    <path d="M 20 -30 Q 40 -10 60 -30" stroke="#121019" strokeWidth={6} fill="none" />
    <ellipse cx={40} cy={140} rx={150} ry={130} fill="#CFC5B4" stroke="#121019" strokeWidth={8} />
    <path d="M -60 120 Q 40 170 140 120" stroke="#A89C88" strokeWidth={10} fill="none" />
  </g>
);
const Screen: React.FC<{ t: number; rows: [string, string, boolean?][]; hi?: number }> = ({ t, rows, hi = -1 }) => (
  <g>
    {bg('#06100C')}
    <rect x={160} y={120} width={1600} height={840} rx={40} fill="#0C2A1C" stroke="#1E4A34" strokeWidth={16} />
    {Array.from({ length: 28 }, (_, i) => <rect key={i} x={160} y={120 + i * 30} width={1600} height={3} fill="#5CFF9A" opacity={0.05} />)}
    {rows.map(([a, b, bad], i) => {
      const on = clamp((t - i * 6) / 6);
      const blink = i === hi ? (Math.floor(t / 6) % 2 ? 1 : 0.35) : 1;
      return (
        <g key={i} opacity={on * blink}>
          <text x={260} y={300 + i * 170} fontFamily={FONT.ui} fontWeight={800} fontSize={86} fill={bad ? '#FF6A5A' : '#7FFFB0'}>{a}</text>
          <text x={1660} y={300 + i * 170} textAnchor="end" fontFamily={FONT.ui} fontWeight={800} fontSize={86} fill={bad ? '#FF6A5A' : '#7FFFB0'}>{b}</text>
        </g>
      );
    })}
    <Glow x={960} y={540} r={900} kind="cool" o={0.5 + 0.08 * Math.sin(t / 3)} />
    {t % 40 < 20 ? <rect x={260 + ((t * 30) % 1300)} y={130} width={8} height={820} fill="#5CFF9A" opacity={0.12} /> : null}
  </g>
);
const Stamp: React.FC<{ t: number; at: number }> = ({ t, at: a }) => (t > a ? (
  <g transform={`translate(1500 880) rotate(-8) scale(${backOut(clamp((t - a) / 7))})`}>
    <rect x={-250} y={-70} width={500} height={120} rx={14} fill="none" stroke="#FF8A3D" strokeWidth={10} />
    <text x={0} y={18} textAnchor="middle" fontFamily={FONT.title} fontWeight={800} fontSize={74} fill="#FF8A3D">THAT'S REAL</text>
  </g>
) : null);

// ======================================================================= kind: macro inserts
export type Item =
  | 'bulb-half' | 'bulb-buzz' | 'bulb-on' | 'bulb-wrong' | 'wheel-turn' | 'wheel-locked' | 'wheel-nohandle' | 'bolts-home' | 'bolts-back' | 'clang' | 'seam'
  | 'rabbit-run' | 'rabbit-sleep' | 'fan' | 'vent-weak' | 'spoons' | 'pancake' | 'key-give' | 'key-turn' | 'sun-paint' | 'watch' | 'scratch' | 'scratches'
  | 'pale-hands' | 'pill-cut' | 'pill-small' | 'screen-filters' | 'screen-oxygen' | 'screen-food' | 'keyring' | 'key-second' | 'notch' | 'bottle-slide'
  | 'bottle-pills' | 'bottle-take' | 'clock-hand-set';
export const macro = (item: Item, m?: Mv, seed = 5): React.FC<ShotProps> => (sp) => (
  <Move {...sp} m={mvOf(m, seed, seed % 2 ? 1 : -1)}>{(({ t, len }) => <g transform={camT(960, 540, kf(t, [[0, 1.0], [len, 1.1]]))}>{drawItem(item, t, len)}</g>)(sp)}</Move>
);
const drawItem = (item: Item, t: number, len: number): React.ReactNode => {
  const u = clamp(t / Math.max(1, len));
  switch (item) {
    case 'bulb-half': case 'bulb-buzz': case 'bulb-on': case 'bulb-wrong': {
      const flick = rnd(13, Math.floor(t / 3)) > 0.55 ? 1 : 0.7;
      const k = item === 'bulb-half' ? 0.55 * flick : item === 'bulb-buzz' ? (t < 8 ? 0 : t < 16 ? (Math.floor(t) % 3 ? 0.2 : 0.9) : 0.8) : item === 'bulb-on' ? kf(t, [[0, 0], [6, 1.2], [14, 0.9]], easeOut) : 0.6 + 0.15 * Math.sin(t / 2);
      const tint = item === 'bulb-wrong' ? '#FFD6A0' : '#FFF6DA';
      return (
        <g>
          {bg('#2A2E35')}
          <rect x={900} y={-400} width={120} height={420} fill="#1A1C20" />
          <Glow x={960} y={560} r={900} o={0.9 * k} />
          <ellipse cx={960} cy={580} rx={170} ry={210} fill={tint} opacity={0.35 + 0.65 * k} />
          <path d="M 920 600 Q 960 520 1000 600" stroke="#FFB15A" strokeWidth={10} fill="none" opacity={0.4 + 0.6 * k} />
          {[-1, -0.5, 0, 0.5, 1].map((f) => <path key={f} d={`M ${960 + f * 60} 330 Q ${960 + f * 250} 580 ${960 + f * 60} 830`} stroke="#3A3C42" strokeWidth={16} fill="none" />)}
          {[440, 580, 720].map((y) => <ellipse key={y} cx={960} cy={y} rx={y === 580 ? 230 : 180} ry={34} stroke="#3A3C42" strokeWidth={14} fill="none" />)}
          <rect x={880} y={300} width={160} height={50} rx={10} fill="#4A4C52" />
          {item === 'bulb-half' || item === 'bulb-buzz' ? [0, 1, 2].map((i) => <path key={i} d={`M ${1240 + i * 40} ${560 - 60 + i * 30} q 20 ${30 * Math.sin(t / 1.5 + i)} 0 60`} stroke="#FFE2A8" strokeWidth={6} opacity={0.5 * k} fill="none" />) : null}
          {item === 'bulb-wrong' ? <Dust t={t} seed={9} x0={600} y0={300} w={700} h={600} n={30} /> : null}
          <rect x={-400} y={-400} width={2720} height={1880} fill="#000" opacity={0.6 * (1.2 - k)} />
        </g>
      );
    }
    case 'wheel-turn': case 'wheel-locked': case 'wheel-nohandle': {
      const w = item === 'wheel-turn' ? kf(t, [[4, 0], [len, 220]], easeIn) : 4 * Math.sin(t / 1.2) * (item === 'wheel-locked' ? 1 : 0.4);
      return (
        <g transform={`translate(${item === 'wheel-turn' ? 0 : 0} 0) ${camT(960, 500, 2.4)}`}>
          <DoorSet t={t} o={{ wheel: w, bolts: 1 }} />
          {item === 'wheel-nohandle' ? <g><rect x={1230} y={380} width={170} height={240} rx={20} fill="none" stroke="#FF5A5A" strokeWidth={12} strokeDasharray="26 18" opacity={0.6 + 0.4 * Math.sin(t / 3)} /><path d="M 1250 400 L 1380 600 M 1380 400 L 1250 600" stroke="#FF5A5A" strokeWidth={12} opacity={clamp((t - 10) / 6)} /></g> : null}
          {item === 'wheel-locked' ? <path d="M 760 300 L 1160 700" stroke="#FF5A5A" strokeWidth={0} /> : null}
        </g>
      );
    }
    case 'bolts-home': case 'bolts-back': {
      const b = item === 'bolts-home' ? clamp(t / (len * 0.85)) : 1 - clamp(t / (len * 0.85));
      const s = shake(t, Math.floor(b * 4) * (len * 0.85) / 4, 4, 6);
      return <g transform={`translate(${s.x} ${s.y}) ${camT(1310, 500, 2.0)}`}><DoorSet t={t} o={{ bolts: b, light: item === 'bolts-back' ? 0 : 0 }} /></g>;
    }
    case 'clang': {
      const s = shake(t, 3, 14, 26);
      return (
        <g transform={`translate(${s.x} ${s.y}) ${camT(1290, 500, 2.6)}`}>
          <DoorSet t={t} o={{ open: kf(t, [[0, 0.06], [3, 0]]) }} />
          {t > 3 && t < 16 ? <RingFlash x={1290} y={500} t={(t - 3) * 2} s={2.4} /> : null}
          <rect x={-400} y={-400} width={2720} height={1880} fill="#FFFFFF" opacity={t > 2 && t < 6 ? 0.4 : 0} />
        </g>
      );
    }
    case 'seam': {
      const k = kf(t, [[0, 0.3], [10, 1.4]], easeIn);
      return <g transform={camT(1290, 460, 2.2)}><DoorSet t={t} o={{ seam: k }} /><rect x={-400} y={-400} width={2720} height={1880} fill="#FFFFFF" opacity={clamp((t - 14) / 8)} /></g>;
    }
    case 'rabbit-run': {
      const c = Math.sin(t / 2.2);
      return (
        <g>
          <g transform={camT(960, 500 + 40 * c, 1.5)}><DoorSet t={t} o={{ light: 0.1 }} /></g>
          <rect x={-400} y={-400} width={2720} height={1880} fill={DARK} opacity={0.35} />
          <g filter="url(#blur6)"><rect x={-400} y={-400} width={2720} height={1880} fill="#000" opacity={0} /></g>
          <Rabbit x={1000 + 30 * c} y={720 + 60 * Math.abs(c)} s={1.1} rot={20 * c} />
          <Hand x={1000 + 20 * c} y={260 + 50 * Math.abs(c)} ang={90 + 10 * c} s={0.8} sleeve={BUNKER.pim.jacket} />
        </g>
      );
    }
    case 'rabbit-sleep': {
      const br = 8 * Math.sin(t / 8);
      return (
        <g>
          {bg(BD.mattress)}
          <path d={`M -400 ${700 - br} Q 960 ${600 - br} 2320 ${700 - br} L 2320 1500 L -400 1500 Z`} fill={BD.blanket} />
          <Rabbit x={900} y={620 - br} s={1.2} rot={-70} />
          <Hand x={1240} y={560 - br + 6 * Math.sin(t / 5)} ang={175 + 3 * Math.sin(t / 6)} s={0.9} sleeve={BUNKER.pim.jacket} />
          <Zzz x={1500} y={300} t={t} s={2} />
          <rect x={-400} y={-400} width={2720} height={1880} fill={DARK} opacity={0.35} />
          <Glow x={300} y={100} r={700} o={0.4} />
        </g>
      );
    }
    case 'fan': case 'vent-weak': {
      const speed = item === 'fan' ? 0.5 : lerp(0.4, 0.05, u);
      const a = (t * speed * 57) % 360;
      return (
        <g>
          {bg('#3A4048')}
          <circle cx={960} cy={540} r={420} fill="#22262C" stroke="#5A6068" strokeWidth={30} />
          <g transform={`rotate(${a} 960 540)`}>{[0, 72, 144, 216, 288].map((d) => <path key={d} d="M 960 540 Q 1060 380 960 160 Q 900 360 960 540" fill="#7A8088" transform={`rotate(${d} 960 540)`} />)}</g>
          <circle cx={960} cy={540} r={60} fill="#4E535B" />
          {Array.from({ length: 8 }, (_, i) => { const a2 = (i / 8) * Math.PI * 2 + 0.39; const x = 960 + 420 * Math.cos(a2); const y = 540 + 420 * Math.sin(a2); return <g key={'sc' + i}><circle cx={x} cy={y} r={16} fill="#B8BEC6" stroke="#15171B" strokeWidth={4} /><path d={`M ${x - 9} ${y} L ${x + 9} ${y}`} stroke="#15171B" strokeWidth={4} /></g>; })}
          {Array.from({ length: 9 }, (_, i) => <rect key={i} x={540} y={150 + i * 90} width={840} height={16} fill="#8A9098" stroke="#101216" strokeWidth={4} />)}
          <Dust t={t * speed * 3} seed={4} x0={500} y0={200} w={900} h={700} n={50} o={item === 'fan' ? 0.9 : lerp(0.9, 0.2, u)} />
          <rect x={-400} y={-400} width={2720} height={1880} fill={DARK} opacity={item === 'vent-weak' ? lerp(0.2, 0.5, u) : 0.2} />
        </g>
      );
    }
    case 'spoons': {
      return (
        <g>
          {bg('#8A9098')}
          <rect x={420} y={240} width={1080} height={620} rx={40} fill="#5E6A74" stroke="#3A4248" strokeWidth={8} />
          {Array.from({ length: 14 }, (_, i) => {
            const taken = t > 6 + i * 3 && i % 3 === 0;
            const j = 6 * Math.sin(t * 1.4 + i);
            return <g key={i} transform={`translate(${520 + (i % 7) * 140 + (taken ? 600 : 0)} ${360 + Math.floor(i / 7) * 260 + j - (taken ? 300 : 0)}) rotate(${-10 + (i % 3) * 8})`}><ellipse cx={0} cy={0} rx={34} ry={48} fill="#C8CED6" stroke="#5A6068" strokeWidth={5} /><rect x={-8} y={40} width={16} height={150} rx={8} fill="#C8CED6" stroke="#5A6068" strokeWidth={4} /></g>;
          })}
          <Hand x={lerp(2100, 1300, kf(t, [[2, 0], [14, 1], [24, 0.3], [34, 1]], easeOut))} y={460} ang={190} s={0.8} sleeve="#6A7A8A" />
          <Glow x={1500} y={120} r={700} o={0.5} />
        </g>
      );
    }
    case 'pancake': {
      const fl = kf(t, [[10, 0], [26, 1]], easeOut);
      const h = Math.sin(fl * Math.PI) * 380;
      return (
        <g>
          {bg('#3A3430')}
          <Glow x={960} y={700} r={700} o={0.6} />
          {[-2, -1, 0, 1, 2].map((i) => <rect key={i} x={480 + (i + 2) * 240} y={790} width={14} height={260} fill="#121214" stroke="#8A8A90" strokeWidth={4} />)}
          <rect x={360} y={815} width={1200} height={16} fill="#121214" stroke="#8A8A90" strokeWidth={4} />
          <ellipse cx={960} cy={760} rx={420} ry={110} fill="#1E1E22" stroke="#4A4A50" strokeWidth={12} />
          <ellipse cx={960} cy={752} rx={404} ry={100} fill="none" stroke="#B8B8C0" strokeWidth={5} />
          <rect x={1360} y={730} width={560} height={50} rx={20} fill="#2A2A30" />
          {[1500, 1560, 1620].map((x) => <circle key={x} cx={x} cy={755} r={9} fill="#C9CDD3" stroke="#101012" strokeWidth={3} />)}
          <g transform={`translate(960 ${740 - h}) scale(1 ${Math.cos(fl * Math.PI * 2) * 0.9 + 0.1 * Math.sign(Math.cos(fl * Math.PI * 2))})`}>
            <ellipse cx={0} cy={0} rx={300} ry={80} fill={fl > 0.5 ? '#C8853A' : '#E8C07A'} stroke="#7A4A20" strokeWidth={8} />
            {[0, 1, 2, 3].map((i) => <circle key={i} cx={-160 + i * 100} cy={-10 + (i % 2) * 18} r={14} fill="#A86A2A" opacity={0.6} />)}
          </g>
          {[0, 1, 2].map((i) => <path key={i} d={`M ${820 + i * 130} ${640 - ((t * 3 + i * 30) % 160)} q 18 -26 0 -52`} stroke="#fff" strokeWidth={8} opacity={0.3} fill="none" />)}
        </g>
      );
    }
    case 'key-give': {
      const g = kf(t, [[4, 0], [24, 1]], easeOut);
      return (
        <g>
          {bg('#4A4F58')}
          <Glow x={960} y={300} r={800} o={0.5} />
          <Hand x={lerp(300, 820, g)} y={620} ang={-10} s={1.0} sleeve={BUNKER.osei.jacket} />
          <Key x={lerp(560, 1060, g)} y={600 - 40 * Math.sin(g * Math.PI)} s={0.9} rot={lerp(-20, 10, g)} />
          <Hand x={lerp(1900, 1500, kf(t, [[10, 0], [28, 1]], easeOut))} y={720} ang={200} s={1.0} />
        </g>
      );
    }
    case 'key-turn': case 'notch': {
      const turns = item === 'key-turn' ? Math.min(10, Math.floor(t / Math.max(1, (len - 6) / 10))) : 10;
      const ang = item === 'key-turn' ? t * 22 : 8 * Math.sin(t / 3);
      return (
        <g>
          {bg('#3E4248')}
          <circle cx={960} cy={540} r={380} fill="#EDE6D6" stroke={BD.metalDark} strokeWidth={30} />
          {Array.from({ length: 14 }, (_, i) => {
            const a = (i * (360 / 14) * Math.PI) / 180;
            const lit = item === 'notch' ? i < 10 : i < turns;
            return <g key={i}><circle cx={960 + Math.sin(a) * 300} cy={540 - Math.cos(a) * 300} r={28} fill={lit ? '#F2C445' : '#C8C0B0'} stroke="#1A1820" strokeWidth={5} /><text x={960 + Math.sin(a) * 300} y={540 - Math.cos(a) * 300 + 10} textAnchor="middle" fontFamily={FONT.ui} fontWeight={800} fontSize={26} fill="#1A1820">{i + 1}</text></g>;
          })}
          {item === 'notch' ? <g opacity={clamp((t - 14) / 6)}><path d={`M 960 540 L ${960 + Math.sin((10 * 25.7 * Math.PI) / 180) * 360} ${540 - Math.cos((10 * 25.7 * Math.PI) / 180) * 360}`} stroke="#FF5A5A" strokeWidth={10} /><text x={1380} y={200} fontFamily={FONT.title} fontWeight={800} fontSize={80} fill="#FF8A3D">14 → 10</text></g> : null}
          <g transform={`rotate(${ang} 960 540)`}><Key x={960 + 120} y={540} s={0.7} rot={0} /></g>
          <Hand x={1300 + 40 * Math.cos(t / 3)} y={600 + 40 * Math.sin(t / 3)} ang={200} s={0.85} />
          {item === 'key-turn' ? <text x={960} y={1020} textAnchor="middle" fontFamily={FONT.title} fontWeight={800} fontSize={90} fill="#F6EFE3" stroke="#1A1230" strokeWidth={10} paintOrder="stroke">{turns} / 10</text> : null}
          <Glow x={1600} y={100} r={600} o={0.5} />
        </g>
      );
    }
    case 'sun-paint': {
      const k = kf(t, [[0, 0.3], [20, 1]], easeOut);
      return (
        <g transform={camT(1027, 180, kf(t, [[0, 3.2], [len, 3.6]]))}>
          <ClockWall t={t} day={100} ladder={false} sunGlow={0.6 * k + 0.2 * Math.sin(t / 3)} dark={0.05} />
        </g>
      );
    }
    case 'watch': {
      const a = (t * 6 * Math.PI) / 180;
      const m = (t * 0.6 * Math.PI) / 180;
      return (
        <g>
          {bg('#2A2830')}
          <rect x={-400} y={430} width={2720} height={220} fill="#5A4030" />
          <circle cx={960} cy={540} r={300} fill="#C8B070" stroke="#5A4A20" strokeWidth={20} />
          <circle cx={960} cy={540} r={260} fill="#F2EAD8" />
          {Array.from({ length: 12 }, (_, i) => { const b = (i * 30 * Math.PI) / 180; return <path key={i} d={`M ${960 + Math.sin(b) * 210} ${540 - Math.cos(b) * 210} L ${960 + Math.sin(b) * 240} ${540 - Math.cos(b) * 240}`} stroke="#1A1820" strokeWidth={i % 3 ? 6 : 12} />; })}
          <path d={`M 960 540 L ${960 + Math.sin(m) * 140} ${540 - Math.cos(m) * 140}`} stroke="#1A1820" strokeWidth={16} strokeLinecap="round" />
          <path d={`M 960 540 L ${960 + Math.sin(a) * 220} ${540 - Math.cos(a) * 220}`} stroke={BD.rust} strokeWidth={6} />
          <circle cx={960} cy={540} r={14} fill="#1A1820" />
          <path d="M 760 380 Q 860 300 980 300" stroke="#fff" strokeWidth={16} opacity={0.3} fill="none" />
          <clipPath id="wglint"><circle cx={960} cy={540} r={260} /></clipPath>
          <g clipPath="url(#wglint)"><rect x={((t * 18) % 1100) + 380} y={200} width={90} height={700} fill="#fff" opacity={0.28} transform={`rotate(20 960 540)`} /></g>
          <Glow x={500} y={200} r={500} o={0.4} />
          <text x={1400} y={300} fontFamily={FONT.title} fontWeight={800} fontSize={70} fill="#F6EFE3" opacity={0.6 + 0.4 * (Math.floor(t / 15) % 2)}>tick</text>
        </g>
      );
    }
    case 'scratch': case 'scratches': {
      const n = item === 'scratch' ? 12 + Math.floor(clamp((t - len * 0.5) / 8)) : 120;
      const draw = item === 'scratch' ? clamp((t - len * 0.5) / 10) : 1;
      return (
        <g>
          {bg('#5A4A3A')}
          {Array.from({ length: 12 }, (_, i) => <rect key={i} x={-400} y={-400 + i * 160} width={2720} height={6} fill="#4A3A2A" />)}
          <Glow x={960} y={540} r={800} o={0.4 + 0.1 * Math.sin(t / 4)} />
          {Array.from({ length: Math.min(n, 140) }, (_, i) => {
            const g = Math.floor(i / 5), j = i % 5;
            const x = 260 + (g % 10) * 150 + j * 22;
            const y = 260 + Math.floor(g / 10) * 200;
            return j === 4 ? <path key={i} d={`M ${x - 92} ${y + 110} L ${x + 4} ${y - 10}`} stroke="#E8DCC8" strokeWidth={8} /> : <path key={i} d={`M ${x} ${y} L ${x - 6} ${y + 120}`} stroke="#E8DCC8" strokeWidth={8} />;
          })}
          {item === 'scratch' ? <g><path d={`M 560 460 L ${560 - 6 * draw} ${460 + 120 * draw}`} stroke="#FFF6DA" strokeWidth={10} /><Hand x={t < len * 0.5 ? lerp(1500, 800, easeOut(clamp(t / (len * 0.5)))) : 600 - 6 * draw + 200} y={(t < len * 0.5 ? 380 + 30 * Math.sin(t / 5) : 420 + 120 * draw)} ang={200} s={0.8} /></g> : null}
          {item === 'scratch' ? <g transform="translate(1500 300) scale(0.5)"><circle cx={0} cy={0} r={260} fill="#F2EAD8" stroke="#C8B070" strokeWidth={30} /><path d={`M 0 0 L ${Math.sin(clamp(t / (len * 0.5)) * 4 * Math.PI) * 120} ${-Math.cos(clamp(t / (len * 0.5)) * 4 * Math.PI) * 120}`} stroke="#1A1820" strokeWidth={20} strokeLinecap="round" /></g> : <Beam t={t} x={-200} y={-200} ang={40} sw={14} o={0.35} />}
          <rect x={-400} y={-400} width={2720} height={1880} fill={DARK} opacity={0.25} />
        </g>
      );
    }
    case 'pale-hands': {
      const turn = Math.sin(t / 8);
      return (
        <g>
          {bg('#2A2C34')}
          <Glow x={960} y={-50} r={900} o={0.7} />
          <Cone d="M 900 -100 L 1020 -100 L 1500 1300 L 420 1300 Z" o={0.4} />
          <Hand x={820} y={620 + 20 * turn} ang={-60 + 12 * turn} s={1.1} skin="#8A8A90" />
          <Hand x={1100} y={640 - 20 * turn} ang={-120 - 12 * turn} s={1.1} skin="#8A8A90" />
          <rect x={-400} y={-400} width={2720} height={1880} fill="#B0B8C0" opacity={0.12} style={{ mixBlendMode: 'saturation' }} />
        </g>
      );
    }
    case 'pill-cut': {
      const half = t > len * 0.35, quarter = t > len * 0.7;
      const knife = Math.abs(Math.sin(t / 4));
      return (
        <g>
          {bg('#8A9098')}
          <rect x={460} y={300} width={1000} height={520} rx={30} fill="#C8B898" stroke="#7A6A4A" strokeWidth={8} />
          <PillShape x={960} y={560} s={3.2} cut={quarter ? 0.25 : half ? 0.5 : 1} />
          {half ? <PillShape x={1300} y={620} s={3.2} rot={20} cut={0.5} /> : null}
          <rect x={900 + (quarter ? -60 : 0)} y={180 + 200 * knife} width={30} height={400} rx={6} fill="#D8DEE6" stroke="#5A6068" strokeWidth={5} />
          <Glow x={1500} y={150} r={600} o={0.5} />
        </g>
      );
    }
    case 'pill-small': {
      return (
        <g>
          {bg('#3A3E46')}
          <Hand x={1100} y={700} ang={-90 + 4 * Math.sin(t / 5)} s={1.6} skin="#8A7A70" />
          <PillShape x={1120} y={520 + 6 * Math.sin(t / 4)} s={kf(t, [[0, 1.4], [len, 0.9]])} rot={10} />
          <text x={560} y={300} fontFamily={FONT.title} fontWeight={800} fontSize={80} fill="#F2C445" opacity={clamp((t - 10) / 6)}>smaller</text>
          <Glow x={960} y={200} r={700} o={0.4} />
        </g>
      );
    }
    case 'screen-filters': return <Screen t={t} rows={[['AIR FILTERS', '1 LEFT', true], ['SPARE PARTS', '0', true]]} hi={0} />;
    case 'screen-oxygen': {
      const v = lerp(17.2, 16.0, easeOut(u));
      return (
        <g>
          <Screen t={t} rows={[['OXYGEN', `${v.toFixed(1)}%`, true]]} hi={0} />
          <path d={`M 260 ${560} ${Array.from({ length: 30 }, (_, i) => `L ${260 + i * 48} ${560 + i * 9 + 14 * Math.sin(i + t / 3)}`).join(' ')}`} stroke="#FF6A5A" strokeWidth={10} fill="none" />
          <path d="M 1640 820 l -40 -60 l 80 0 Z" fill="#FF6A5A" transform={`translate(0 ${6 * Math.sin(t / 2)})`} />
        </g>
      );
    }
    case 'screen-food': return <Screen t={t} rows={[['FOOD STORE', '700 DAYS', true], ['PROMISED', '1000 DAYS']]} hi={0} />;
    case 'keyring': case 'key-second': {
      const sw = 14 * Math.sin(t / 4);
      return (
        <g>
          {bg(item === 'keyring' ? '#1E3A2C' : '#3A3E46')}
          {item === 'keyring' ? <Glow x={960} y={300} r={900} kind="cool" o={0.4} /> : <Glow x={960} y={200} r={800} o={0.4} />}
          <circle cx={960} cy={300} r={70} fill="none" stroke="#C9CED6" strokeWidth={18} />
          <g transform={`rotate(${sw} 960 300)`}><Key x={960 - 20} y={300 + 300} s={0.55} rot={95} /></g>
          <g transform={`rotate(${-sw * 0.7 + 18} 960 300)`}><Key x={960 + 40} y={300 + 300} s={0.55} rot={80} c="#9AA8B8" /></g>
          <Hand x={960} y={110} ang={90} s={0.8} sleeve={BUNKER.osei.jacket} />
          <g opacity={clamp((t - 12) / 6)}><circle cx={1100} cy={700} r={170} fill="none" stroke="#FF8A3D" strokeWidth={8} strokeDasharray="20 14" /></g>
        </g>
      );
    }
    case 'bottle-slide': case 'bottle-pills': case 'bottle-take': {
      const x = item === 'bottle-slide' ? lerp(300, 960, easeOut(clamp(t / 30))) : 960;
      const take = item === 'bottle-take' ? kf(t, [[4, 0], [18, 0.6], [len, 0.9]], easeOut) : 0;
      const z = item === 'bottle-pills' ? 1.8 : 1;
      return (
        <g transform={camT(960, 540, z)}>
          {bg('#5A4A3E')}
          {Array.from({ length: 6 }, (_, i) => <rect key={i} x={-400} y={200 + i * 180} width={2720} height={6} fill="#4A3C30" />)}
          <Glow x={960} y={200} r={800} o={0.5} />
          <g transform={`translate(${x + take * 300} ${560 - take * 200})`}>
            <rect x={-110} y={-200} width={220} height={320} rx={30} fill="#C88A3A" opacity={0.75} stroke="#5A3A10" strokeWidth={8} />
            <rect x={-120} y={-250} width={240} height={70} rx={14} fill="#E8E2D2" stroke="#5A5048" strokeWidth={6} />
            {[0, 1, 2, 3].map((i) => <PillShape key={i} x={-50 + (i % 2) * 90} y={20 + Math.floor(i / 2) * 60 + 3 * Math.sin(t / 3 + i)} s={0.7} rot={i * 30} />)}
            <rect x={-80} y={-150} width={160} height={70} fill="#F6EFE3" /><text x={0} y={-104} textAnchor="middle" fontFamily={FONT.ui} fontWeight={800} fontSize={30} fill="#1A1820">VIT D</text>
          </g>
          {item === 'bottle-slide' ? <Hand x={x - 260} y={600} ang={-10} s={0.9} sleeve={BUNKER.osei.jacket} /> : null}
          {item === 'bottle-take' ? <Hand x={lerp(1900, 1240, kf(t, [[0, 0], [14, 1]], easeOut)) + take * 300} y={580 - take * 200} ang={190} s={0.9} /> : null}
        </g>
      );
    }
    case 'clock-hand-set': {
      const turn = kf(t, [[4, 0], [len - 6, 1]], easeOut);
      return (
        <g transform={camT(960, 360, 1.5)}>
          <ClockWall t={t} day={lerp(1000, 0, turn)} ladder={false} dark={0.1} />
          <Hand x={960 + 260 * Math.sin(-turn * 6.28 + 6.28) + 80} y={360 - 260 * Math.cos(-turn * 6.28 + 6.28)} ang={-150} s={0.6} sleeve={BUNKER.osei.jacket} glove />
        </g>
      );
    }
    default: return null;
  }
};

// ======================================================================= kind: schematics
export type Sch =
  | 'bar1000' | 'bodyclock' | 'stretch' | 'cave1972' | 'awake36' | 'cave2021' | 'tally65' | 'team500' | 'guess160' | 'sunskin' | 'bones'
  | 'lux10000' | 'lux500' | 'eye' | 'ship' | 'activity' | 'dome' | 'o2' | 'mountain' | 'tired' | 'meals' | 'slowclock' | 'counters';
export const sch = (k: Sch, real = false, seed = 3): React.FC<ShotProps> => (sp) => (
  <Move {...sp} m={{ z: [1.0, 1.15], px: (seed % 2 ? 1 : -1) * 170, py: 40, fl: 14, seed }}>{(({ t, len }) => {
    const sw = ((t * 16 + seed * 310) % 2900) - 500;
    return (
      <g>
        <g transform={`translate(${-20 + 40 * clamp(t / Math.max(1, len))} 0) translate(960 540) scale(1.1) translate(-960 -540)`}><Schematic t={t} id={`sc${seed}`} /></g>
        <defs><pattern id={`mv${seed}`} width={200} height={200} patternUnits="userSpaceOnUse" patternTransform={`translate(${(t * 1.2) % 200} ${(t * 0.6) % 200})`}><path d="M 200 0 L 0 0 0 200" fill="none" stroke={SCH.grid} strokeWidth={4} /><circle cx={0} cy={0} r={6} fill={SCH.dim} /></pattern></defs>
        <rect x={-400} y={-400} width={2720} height={1880} fill={`url(#mv${seed})`} opacity={0.9} />
        <Dust t={t * 1.5} seed={seed} x0={0} y0={0} w={1920} h={1080} n={70} o={0.8} />
        <g transform="skewX(-12)" opacity={0.07}>{[0, 40, 80, 120].map((d) => <rect key={d} x={sw + d} y={-300} width={160 - d} height={1680} fill={SCH.glow} opacity={0.5} />)}</g>
        <g transform={`translate(${4 * Math.sin(t / 37 + seed)} ${3 * Math.sin(t / 43 + seed)}) translate(960 540) scale(${kf(t, [[0, 0.98], [len, 1.02]])}) translate(-960 -540)`}>{drawSch(k, t, len)}</g>
        {real ? <Stamp t={t} at={Math.max(10, len - 26)} /> : null}
      </g>
    );
  })(sp)}</Move>
);
const dial = (x: number, y: number, r: number, t: number, deg: number, color = SCH.line) => (
  <g>
    <DrawOn d={`M ${x} ${y} m ${-r} 0 a ${r} ${r} 0 1 0 ${2 * r} 0 a ${r} ${r} 0 1 0 ${-2 * r} 0`} t={t} dur={10} color={color} width={7} />
    <path d={`M ${x} ${y} L ${x + Math.sin((deg * Math.PI) / 180) * r * 0.8} ${y - Math.cos((deg * Math.PI) / 180) * r * 0.8}`} stroke={SCH.live} strokeWidth={10} strokeLinecap="round" />
    <circle cx={x} cy={y} r={12} fill={SCH.live} />
  </g>
);
const sun = (x: number, y: number, r: number, t: number, o = 1) => (
  <g opacity={o}>
    <circle cx={x} cy={y} r={r} fill="none" stroke={SCH.glow} strokeWidth={8} />
    {Array.from({ length: 10 }, (_, i) => { const a = i * 0.628 + t / 30; return <path key={i} d={`M ${x + Math.cos(a) * r * 1.3} ${y + Math.sin(a) * r * 1.3} L ${x + Math.cos(a) * r * 1.7} ${y + Math.sin(a) * r * 1.7}`} stroke={SCH.glow} strokeWidth={7} strokeLinecap="round" />; })}
  </g>
);
const bar = (x: number, y: number, w: number, k: number, color: string, label?: string, t = 0) => (
  <g>
    <rect x={x} y={y} width={w} height={60} rx={12} fill="none" stroke={SCH.dim} strokeWidth={5} />
    <rect x={x + 6} y={y + 6} width={Math.max(0, (w - 12) * k)} height={48} rx={8} fill={color} />
    {label ? <SchLabel x={x} y={y - 24} t={t} text={label} size={40} color={SCH.dim} anchor="start" /> : null}
  </g>
);
const drawSch = (k: Sch, t: number, len: number): React.ReactNode => {
  const u = clamp(t / Math.max(1, len - 8));
  switch (k) {
    case 'bar1000': return (
      <g>
        {bar(300, 480, 1320, 0.72 * easeOut(clamp(t / 30)), SCH.live, 'DAY', t)}
        <path d="M 1620 440 L 1620 600" stroke={SCH.glow} strokeWidth={6} />
        {sun(1620, 380, 30, t)}
        <CountUp x={300 + 1320 * 0.72 * easeOut(clamp(t / 30))} y={420} t={t} to={720} dur={30} size={70} format={num} />
        <g opacity={clamp((t - 24) / 6)}><text x={1300} y={720} textAnchor="middle" fontFamily={FONT.title} fontWeight={800} fontSize={96} fill={SCH.line}>280 TO GO</text></g>
      </g>
    );
    case 'bodyclock': return (
      <g>
        <Stick x={560} y={760} t={t} s={1.6} />
        {dial(560, 380, 110, t, t * 3)}
        {sun(1340, 380, 70, t)}
        <DrawOn d="M 1240 400 Q 960 260 690 380" t={t - 10} dur={14} color={SCH.glow} width={6} />
        <SchLabel x={1340} y={560} t={t - 6} text="SUNLIGHT" size={44} color={SCH.glow} />
        <SchLabel x={560} y={560} t={t - 12} text="BODY CLOCK" size={44} />
      </g>
    );
    case 'stretch': {
      const s = 1 + 0.6 * easeOut(u);
      return (
        <g>
          <g transform={`translate(960 460) scale(${s} 1) translate(-960 -460)`}>{dial(960, 460, 200, t, t * 2)}</g>
          {sun(1500, 240, 60, t, 1 - clamp(t / 12))}
          <path d="M 1430 170 L 1570 310" stroke="#FF5A5A" strokeWidth={10} opacity={clamp((t - 6) / 4)} />
          <SchLabel x={960} y={820} t={t - 8} text={`DAY = ${Math.round(24 + 12 * easeOut(u))} H`} size={70} color={SCH.live} />
        </g>
      );
    }
    case 'cave1972': case 'cave2021': {
      const y = k === 'cave1972' ? '1972' : '2021';
      const where = k === 'cave1972' ? 'TEXAS' : 'SPAIN';
      const x = kf(t, [[6, 520], [50, 980]], (v) => v);
      return (
        <g>
          <DrawOn d="M 140 360 L 1780 360" t={t} dur={10} color={SCH.dim} width={5} />
          <DrawOn d="M 300 360 Q 400 700 800 760 Q 1200 820 1400 640 Q 1520 520 1500 360" t={t - 4} dur={20} color={SCH.line} width={7} />
          <DrawOn d="M 560 760 Q 900 900 1260 720" t={t - 10} dur={14} color={SCH.line} width={5} />
          <g opacity={clamp((t - 10) / 6)}><Stick x={x} y={770} t={t} s={0.45} walk={t < 50 ? 1 : 0} />{k === 'cave2021' ? <g><circle cx={x + 30} cy={690} r={14} fill={SCH.glow} /><circle cx={x + 30} cy={690} r={40 + 10 * Math.sin(t / 3)} fill={SCH.glow} opacity={0.2} /></g> : null}</g>
          <CountUp x={960} y={250} t={t} to={Number(y)} dur={16} size={130} format={num} />
          <SchLabel x={1440} y={300} t={t - 10} text={where} size={48} color={SCH.dim} />
          {k === 'cave1972' ? <g opacity={clamp((t - 30) / 8)}><text x={960} y={930} textAnchor="middle" fontFamily={FONT.title} fontWeight={800} fontSize={80} fill={SCH.live}>6 MONTHS</text></g> : <SchLabel x={960} y={930} t={t - 30} text="ALONE" size={70} color={SCH.live} />}
        </g>
      );
    }
    case 'awake36': return (
      <g>
        {bar(330, 380, 1260, (36 / 48) * easeOut(clamp(t / 30)), SCH.glow, 'AWAKE 36 H', t)}
        {bar(330, 600, 1260, (12 / 48) * easeOut(clamp((t - 30) / 20)), '#7E8DA6', 'ASLEEP 12 H', t - 30)}
        <g transform={`translate(${330 + 1260 * (36 / 48) * easeOut(clamp(t / 30))} 400)`}><circle r={18} fill={SCH.live} /></g>
      </g>
    );
    case 'tally65': {
      const n = Math.min(65, Math.floor(t * 2.2));
      return (
        <g>
          {Array.from({ length: n }, (_, i) => { const g = Math.floor(i / 5), j = i % 5; const x = 300 + (g % 7) * 200 + j * 26; const y = 280 + Math.floor(g / 7) * 220; return j === 4 ? <path key={i} d={`M ${x - 110} ${y + 120} L ${x + 4} ${y - 10}`} stroke={SCH.line} strokeWidth={7} /> : <path key={i} d={`M ${x} ${y} L ${x - 6} ${y + 120}`} stroke={SCH.line} strokeWidth={7} />; })}
          <CountUp x={1620} y={360} t={t} to={65} dur={30} size={120} format={num} />
          {t > 34 ? <path d="M 1500 420 L 1740 420" stroke="#FF5A5A" strokeWidth={12} /> : null}
          <SchLabel x={1620} y={520} t={t - 34} text="STOPPED" size={48} color="#FF5A5A" />
        </g>
      );
    }
    case 'team500': {
      const d = kf(t, [[0, 0], [40, 1]], easeOut);
      return (
        <g>
          <DrawOn d="M 300 360 Q 400 700 800 760 Q 1200 820 1400 640 Q 1520 520 1500 360" t={t + 30} dur={2} color={SCH.dim} width={5} />
          {[0, 1, 2].map((i) => <Stick key={i} x={1460 - i * 60 - d * 300} y={380 + d * 300 + i * 10} t={t} s={0.4} walk={1} color={SCH.glow} />)}
          <Stick x={820} y={770} t={t} s={0.45} />
          <CountUp x={960} y={250} t={t} to={500} dur={34} size={150} format={num} />
          <SchLabel x={960} y={330} t={t - 10} text="DAYS" size={44} color={SCH.dim} />
        </g>
      );
    }
    case 'guess160': return (
      <g>
        <SchLabel x={300} y={380} t={t} text="HER GUESS" size={44} color={SCH.dim} anchor="start" />
        <rect x={300} y={410} width={1320 * (160 / 500) * easeOut(clamp(t / 24))} height={70} rx={10} fill={SCH.live} />
        <CountUp x={380 + 1320 * (160 / 500) * easeOut(clamp(t / 24))} y={470} t={t} to={160} dur={24} size={60} format={num} />
        <SchLabel x={300} y={600} t={t - 8} text="REAL" size={44} color={SCH.dim} anchor="start" />
        <rect x={300} y={630} width={1320 * easeOut(clamp((t - 8) / 28))} height={70} rx={10} fill={SCH.line} />
        <CountUp x={1700} y={690} t={t - 8} to={500} dur={28} size={60} format={num} />
      </g>
    );
    case 'sunskin': return (
      <g>
        {sun(380, 300, 70, t)}
        {[0, 1, 2].map((i) => <DrawOn key={i} d={`M ${450 + i * 20} ${360 + i * 20} L ${880 + i * 20} ${560 + i * 20}`} t={t - 4 - i * 2} dur={10} color={SCH.glow} width={6} />)}
        <DrawOn d="M 860 480 Q 960 440 1060 480 L 1060 720 Q 960 760 860 720 Z" t={t - 8} dur={12} color={SCH.line} width={7} />
        <SchLabel x={960} y={820} t={t - 12} text="SKIN" size={44} />
        <DrawOn d="M 1100 600 L 1400 600" t={t - 18} dur={8} color={SCH.live} width={7} />
        <SchLabel x={1250} y={570} t={t - 20} text="VITAMIN D" size={40} color={SCH.live} />
        <DrawOn d="M 1420 520 L 1620 660 M 1400 540 a 30 30 0 1 1 40 -40 M 1600 680 a 30 30 0 1 0 40 -40" t={t - 26} dur={10} color={SCH.line} width={9} />
        <SchLabel x={1510} y={800} t={t - 30} text="BONES" size={44} />
      </g>
    );
    case 'bones': {
      const bend = 120 * easeOut(clamp((t - 10) / 40));
      return (
        <g>
          <path d={`M 700 260 Q ${700 + bend} 540 700 820`} stroke={SCH.line} strokeWidth={36} fill="none" strokeLinecap="round" />
          <circle cx={700} cy={250} r={40} fill="none" stroke={SCH.line} strokeWidth={14} /><circle cx={700} cy={830} r={40} fill="none" stroke={SCH.line} strokeWidth={14} />
          <SchLabel x={700} y={900} t={t - 10} text="CHILD: SOFT, BENT" size={44} color={SCH.live} />
          <path d="M 1260 260 L 1260 820" stroke={SCH.line} strokeWidth={36} strokeLinecap="round" />
          {[0, 1, 2].map((i) => <circle key={i} cx={1260} cy={360 + i * 200} r={50 + 16 * Math.sin(t / 3 + i)} fill="none" stroke="#FF5A5A" strokeWidth={6} opacity={clamp((t - 30) / 8)} />)}
          <SchLabel x={1260} y={900} t={t - 30} text="ADULT: ACHING" size={44} color="#FF5A5A" />
        </g>
      );
    }
    case 'lux10000': case 'lux500': {
      const to = k === 'lux10000' ? 10000 : 500;
      const ang = k === 'lux10000' ? lerp(-80, 70, easeOut(clamp(t / 24))) : lerp(70, -60, easeOut(clamp(t / 24)));
      return (
        <g>
          {k === 'lux10000' ? sun(560, 380, 90, t) : <g><DrawOn d="M 560 260 Q 640 380 560 460 Q 480 380 560 260 Z" t={t} dur={10} color={SCH.glow} width={7} /><path d="M 520 470 L 600 470 L 590 520 L 530 520 Z" fill={SCH.dim} /></g>}
          <DrawOn d="M 940 720 A 320 320 0 0 1 1580 720" t={t} dur={10} color={SCH.line} width={7} />
          <path d={`M 1260 720 L ${1260 + Math.sin((ang * Math.PI) / 180) * 270} ${720 - Math.cos((ang * Math.PI) / 180) * 270}`} stroke={SCH.live} strokeWidth={10} strokeLinecap="round" />
          <circle cx={1260} cy={720} r={16} fill={SCH.live} />
          <CountUp x={1260} y={860} t={t} to={to} dur={24} size={110} format={(v) => Math.round(v).toLocaleString('en-US')} />
          <SchLabel x={1260} y={920} t={t - 6} text="LUX" size={44} color={SCH.dim} />
          <SchLabel x={560} y={640} t={t - 4} text={k === 'lux10000' ? 'OUTSIDE' : 'INDOORS'} size={52} />
        </g>
      );
    }
    case 'eye': {
      const blur = clamp((t - 14) / 30);
      return (
        <g>
          <DrawOn d="M 300 540 Q 560 340 820 540 Q 560 740 300 540 Z" t={t} dur={12} color={SCH.line} width={8} />
          <circle cx={560} cy={540} r={70} fill="none" stroke={SCH.line} strokeWidth={8} /><circle cx={560} cy={540} r={28} fill={SCH.line} />
          <DrawOn d="M 860 540 L 1300 540" t={t - 8} dur={10} color={SCH.dim} width={5} />
          <g filter={blur > 0.3 ? 'url(#blur10)' : blur > 0.05 ? 'url(#blur6)' : undefined}>
            <rect x={1360} y={380} width={300} height={320} rx={10} fill="none" stroke={SCH.line} strokeWidth={8} />
            <text x={1510} y={580} textAnchor="middle" fontFamily={FONT.title} fontWeight={800} fontSize={140} fill={SCH.line}>E</text>
          </g>
          <SchLabel x={960} y={860} t={t - 16} text="SHORT-SIGHTED" size={60} color={SCH.live} />
        </g>
      );
    }
    case 'ship': {
      const n = Math.round(lerp(0, 520, easeOut(clamp((t - 30) / 160))));
      return (
        <g>
          <CountUp x={480} y={220} t={t} to={2010} dur={16} size={110} format={num} />
          {[0, 1, 2].map((i) => <DrawOn key={i} d={`M ${560 + i * 300} 420 h 260 a 60 60 0 0 1 60 60 v 140 a 60 60 0 0 1 -60 60 h -260 a 60 60 0 0 1 -60 -60 v -140 a 60 60 0 0 1 60 -60 Z`} t={t - 10 - i * 6} dur={12} color={SCH.line} width={7} />)}
          {Array.from({ length: 6 }, (_, i) => <Stick key={i} x={640 + i * 140 + 20 * Math.sin(t / 10 + i)} y={660} t={t} s={0.32} walk={0.4} color={SCH.glow} />)}
          <SchLabel x={1400} y={240} t={t - 20} text="NEAR MOSCOW" size={44} color={SCH.dim} />
          <g opacity={clamp((t - 30) / 8)}><text x={960} y={900} textAnchor="middle" fontFamily={FONT.title} fontWeight={800} fontSize={110} fill={SCH.live}>{n} DAYS</text></g>
          {t > 120 ? <g opacity={clamp((t - 120) / 10)}><circle cx={1640} cy={500} r={60} fill="none" stroke="#FF8A3D" strokeWidth={8} /><SchLabel x={1640} y={620} t={t - 120} text="MARS" size={40} color="#FF8A3D" /><DrawOn d="M 1500 520 Q 1560 440 1590 480" t={t - 124} dur={10} color={SCH.dim} width={5} /></g> : null}
        </g>
      );
    }
    case 'activity': {
      const pts = Array.from({ length: 13 }, (_, i) => `${300 + i * 110} ${380 + i * i * 2.6 + 18 * Math.sin(i * 1.7)}`);
      const n = Math.max(2, Math.floor(easeOut(clamp(t / 50)) * 13));
      return (
        <g>
          <DrawOn d="M 260 300 L 260 820 L 1700 820" t={t} dur={10} color={SCH.dim} width={5} />
          <path d={`M ${pts.slice(0, n).join(' L ')}`} stroke={SCH.live} strokeWidth={10} fill="none" strokeLinejoin="round" />
          <SchLabel x={300} y={270} t={t} text="MOVING" size={40} color={SCH.dim} anchor="start" />
          <SchLabel x={1600} y={880} t={t - 6} text="MONTHS" size={40} color={SCH.dim} />
          {[0, 1, 2].map((i) => <Stick key={i} x={1300 + i * 120} y={760} t={t} s={0.32} slump={easeOut(u)} color={SCH.glow} />)}
        </g>
      );
    }
    case 'dome': return (
      <g>
        <CountUp x={480} y={220} t={t} to={1991} dur={16} size={110} format={num} />
        <DrawOn d="M 360 800 L 1560 800" t={t} dur={8} color={SCH.dim} width={5} />
        <DrawOn d="M 480 800 Q 480 380 960 360 Q 1440 380 1440 800" t={t - 6} dur={20} color={SCH.line} width={8} />
        {[0, 1, 2, 3].map((i) => <DrawOn key={i} d={`M ${600 + i * 240} 800 L ${640 + i * 200} 440`} t={t - 16} dur={14} color={SCH.dim} width={4} />)}
        {Array.from({ length: 8 }, (_, i) => <Stick key={i} x={620 + i * 95} y={790} t={t + i * 3} s={0.26} walk={0.5} color={SCH.glow} />)}
        {sun(1620, 260, 60, t)}
        <SchLabel x={1400} y={900} t={t - 20} text="ARIZONA" size={44} color={SCH.dim} />
        <g opacity={clamp((t - 60) / 10)}><text x={960} y={960} textAnchor="middle" fontFamily={FONT.title} fontWeight={800} fontSize={80} fill={SCH.live}>8 PEOPLE · 2 YEARS</text></g>
      </g>
    );
    case 'o2': {
      const v = lerp(21, 14.5, easeOut(clamp((t - 8) / Math.max(20, len - 30))));
      const ang = lerp(-60, 60, (21 - v) / 6.5);
      return (
        <g>
          <DrawOn d="M 600 720 A 360 360 0 0 1 1320 720" t={t} dur={10} color={SCH.line} width={8} />
          <path d="M 1180 470 A 360 360 0 0 1 1320 720" stroke="#FF5A5A" strokeWidth={14} fill="none" />
          <path d={`M 960 720 L ${960 + Math.sin((ang * Math.PI) / 180) * 300} ${720 - Math.cos((ang * Math.PI) / 180) * 300}`} stroke={SCH.live} strokeWidth={12} strokeLinecap="round" />
          <circle cx={960} cy={720} r={18} fill={SCH.live} />
          <text x={960} y={900} textAnchor="middle" fontFamily={FONT.title} fontWeight={800} fontSize={120} fill={v < 16 ? '#FF5A5A' : SCH.line}>{v.toFixed(1)}%</text>
          <SchLabel x={960} y={250} t={t} text="OXYGEN" size={60} color={SCH.dim} />
        </g>
      );
    }
    case 'mountain': {
      const y = kf(t, [[0, 820], [len, 420]]);
      return (
        <g>
          <DrawOn d="M 200 880 L 760 340 L 940 500 L 1180 260 L 1720 880 Z" t={t} dur={14} color={SCH.line} width={7} />
          <Stick x={lerp(500, 1140, (820 - y) / 400)} y={y + 40} t={t} s={0.4} walk={1} color={SCH.glow} />
          <SchLabel x={1400} y={300} t={t - 6} text="THIN AIR" size={52} color={SCH.live} />
        </g>
      );
    }
    case 'tired': return (
      <g>
        {[0, 1, 2].map((i) => <Stick key={i} x={560 + i * 400} y={760} t={t} s={1.1} slump={0.4 + 0.4 * Math.sin(t / 10 + i)} color={SCH.line} />)}
        {[0, 1, 2].map((i) => <g key={`z${i}`} opacity={clamp((t - 10 - i * 6) / 6)}><text x={640 + i * 400} y={480 - ((t + i * 20) % 60)} fontFamily={FONT.title} fontWeight={800} fontSize={60} fill={SCH.dim}>z</text></g>)}
        <SchLabel x={960} y={940} t={t - 8} text="TIRED · SLOW · BAD SLEEP" size={56} color={SCH.live} />
      </g>
    );
    case 'meals': {
      const step = Math.min(3, Math.floor(t / Math.max(8, (len - 20) / 4)));
      return (
        <g>
          {['BREAKFAST', 'LUNCH', 'DINNER'].map((s, i) => <g key={s} opacity={step > i ? 1 : 0.25}><circle cx={400 + i * 320} cy={460} r={100} fill="none" stroke={SCH.line} strokeWidth={8} /><SchLabel x={400 + i * 320} y={640} t={99} text={s} size={40} /></g>)}
          {dial(1440, 460, 130, t, step >= 3 ? 360 * clamp((t - (len - 20)) / 12) : 0)}
          <SchLabel x={1440} y={680} t={t - (len - 24)} text="+1 DAY" size={60} color={SCH.live} />
        </g>
      );
    }
    case 'slowclock': return (
      <g>
        {dial(560, 460, 180, t, t * 1.2)}
        <SchLabel x={560} y={720} t={t} text="SLOWER CLOCK" size={44} />
        {bar(1000, 440, 700, lerp(1, 0.6, easeOut(u)), SCH.glow, 'FOOD', t)}
        <SchLabel x={1350} y={640} t={t - 10} text="LASTS LONGER" size={52} color={SCH.live} />
      </g>
    );
    case 'counters': return (
      <g>
        <SchLabel x={620} y={320} t={t} text="THE CLOCK" size={44} color={SCH.dim} />
        <CountUp x={620} y={500} t={t} to={600} dur={20} size={150} format={num} />
        <SchLabel x={1300} y={320} t={t - 6} text="YOUR TALLY" size={44} color={SCH.dim} />
        <CountUp x={1300} y={500} t={t - 6} to={840} dur={24} size={150} color={SCH.live} format={num} />
        {t > 34 ? <g transform={`translate(960 760) scale(${backOut(clamp((t - 34) / 8))})`}><text textAnchor="middle" fontFamily={FONT.title} fontWeight={800} fontSize={110} fill="#FF5A5A">+240 DAYS</text></g> : null}
      </g>
    );
    default: return null;
  }
};

// ======================================================================= kind: high angles
export type High = 'bunks-shift' | 'bunks-rows' | 'stairs' | 'rope' | 'tally' | 'slide' | 'stare' | 'canteen-slow' | 'underbunk';
const BunkTop: React.FC<{ x: number; y: number; t: number; who: Who | null; mode: 'sleep' | 'turn' | 'stare' | 'empty'; i: number; blanket?: string }> = ({ x, y, t, who, mode, i, blanket }) => {
  const br = Math.sin(t / 7 + i * 2) * 12;
  const turn = mode === 'turn' ? kf(t, [[4 + i * 6, 0], [16 + i * 6, 1]], easeOut) : 0;
  return (
    <g>
      <rect x={x - 230} y={y - 320} width={460} height={720} rx={20} fill={BD.bunkDark} />
      <rect x={x - 205} y={y - 295} width={410} height={670} rx={16} fill={BD.mattress} />
      <rect x={x - 150} y={y - 270} width={300} height={120} rx={50} fill="#E8E2D2" />
      {who ? <Fig who={who} pose={headPose(x, y - 140, 1.5, { expr: mode === 'stare' ? 'tired' : 'tired', blink: mode === 'stare' ? 0.2 : 1, headTilt: -10 + 40 * turn + (i % 2) * 8 })} shadow={0} rimId="soft" /> : null}
      <rect x={x - 210} y={y - 110 - br} width={420} height={510 + br} rx={40} fill={blanket || [BD.blanket, '#4A6A5A', '#5A5A7A', '#6A5A4A'][i % 4]} />
    </g>
  );
};
export const high = (k: High, seed = 3): React.FC<ShotProps> => (sp) => (
  <Move {...sp} m={{ z: [1.06, 1.42], px: (seed % 2 ? 1 : -1) * 380, py: 70, fl: 14, seed }}>{(({ t, len }) => {
    const cast: Who[] = ['tavi', 'bram', 'dex', 'adult', 'kid', 'sick'];
    switch (k) {
      case 'bunks-shift': case 'bunks-rows': case 'stare': return (
        <g transform={camT(960, 540, kf(t, [[0, k === 'bunks-rows' ? 0.78 : 0.98], [len, k === 'bunks-rows' ? 0.84 : 1.04]]))}>
          {bg(BD.floor)}
          {Array.from({ length: k === 'bunks-rows' ? 24 : 15 }, (_, i) => {
            const cols = k === 'bunks-rows' ? 6 : 5;
            const sc = 0.72;
            const x = (k === 'bunks-rows' ? 0 : 160) + (i % cols) * (k === 'bunks-rows' ? 384 : 400);
            const y = (k === 'bunks-rows' ? -60 : 180) + Math.floor(i / cols) * 600 + (i % 2) * 24;
            const who = k === 'bunks-shift' ? (i % 3 === 1 ? null : cast[i % cast.length]) : cast[i % cast.length];
            return <g key={i} transform={`translate(${x} ${y}) scale(${sc}) translate(${-x} ${-y})`}><BunkTop x={x} y={y} t={t} who={who} mode={k === 'stare' ? 'stare' : k === 'bunks-shift' ? 'turn' : 'sleep'} i={i} /></g>;
          })}
          {null}
          <rect x={-400} y={-400} width={2720} height={1880} fill={DARK} opacity={0.3} />
          <Beam t={t} x={-300} y={-300} ang={42} sw={16} o={0.3} seed={seed} />
        </g>
      );
      case 'underbunk': case 'tally': {
        const dr = k === 'underbunk' ? clamp((t - len * 0.5) / 30) : 1;
        return (
          <g transform={camT(960, 540, kf(t, [[0, 1.0], [len, 1.08]]))}>
            {bg('#4A3A2E')}
            {Array.from({ length: 400 }, (_, i) => { const g = Math.floor(i / 5), j = i % 5; const x = 80 + (g % 16) * 116 + j * 16; const y = 60 + Math.floor(g / 16) * 190; if (k === 'underbunk' && i > 390 + 9 * dr) return null; return j === 4 ? <path key={i} d={`M ${x - 70} ${y + 90} L ${x + 4} ${y - 8}`} stroke="#E8DCC8" strokeWidth={6} /> : <path key={i} d={`M ${x} ${y} L ${x - 4} ${y + 96}`} stroke="#E8DCC8" strokeWidth={6} />; })}
            <Beam t={t} x={1900} y={1200} ang={-150} sw={10} o={0.4} seed={seed} />
            {k === 'underbunk' ? <g><g transform="translate(560 760) scale(0.45)"><circle r={260} fill="#F2EAD8" stroke="#C8B070" strokeWidth={30} /><path d={`M 0 0 L ${Math.sin(t / 8) * 160} ${-Math.cos(t / 8) * 160}`} stroke="#1A1820" strokeWidth={22} strokeLinecap="round" /></g><Hand x={1200 + 20 * Math.sin(t / 4)} y={820 - 30 * dr} ang={-130} s={0.9} /></g> : null}
            <rect x={-400} y={-400} width={2720} height={1880} fill={DARK} opacity={0.3} />
          </g>
        );
      }
      case 'stairs': {
        const run = (t * 7) % 260;
        return (
          <g transform={camT(960, 540, kf(t, [[0, 1.0], [len, 1.08]]))}>
            {bg('#3A3D42')}
            {Array.from({ length: 12 }, (_, i) => <rect key={i} x={360 + i * 30} y={-200 + i * 140} width={1200 - i * 60} height={140} fill={i % 2 ? '#4A4D52' : '#55585C'} />)}
            {Array.from({ length: 12 }, (_, i) => <rect key={`e${i}`} x={360 + i * 30} y={-200 + i * 140} width={1200 - i * 60} height={10} fill={BD.hazard} />)}
            <path d="M 340 -300 L 700 1500 M 1580 -300 L 1220 1500" stroke={BD.metal} strokeWidth={30} />
            {[0, 1, 2, 3].map((r) => <ShelterCrowd key={r} rows={[{ y: -100 + r * 300 + run, s: 0.9, x0: 560 + r * 30, x1: 1360 - r * 30, n: 5, back: true }] as never} t={t} seed={seed + r} react={0.6} />)}
            <ShoutArcs x={1500} y={200} t={t} s={1.2} />
            <rect x={-400} y={-400} width={2720} height={1880} fill={BD.alarm} opacity={0.12 + 0.1 * Math.max(0, Math.sin(t / 3))} style={{ mixBlendMode: 'multiply' }} />
          </g>
        );
      }
      case 'rope': return (
        <g transform={camT(960, 520, kf(t, [[0, 1.0], [len, 1.06]]))}>
          {bg(BD.floor)}
          {Array.from({ length: 7 }, (_, i) => <rect key={i} x={1300 + i * 40} y={-300 + i * 160} width={600} height={140} fill={i % 2 ? '#4A4D52' : '#55585C'} />)}
          <path d={`M 1180 -300 L 1240 ${520 + 20 * Math.sin(t / 4)} L 1180 1400`} stroke="#C8343E" strokeWidth={22} fill="none" />
          {[0, 1, 2].map((r) => <ShelterCrowd key={r} rows={[{ y: 200 + r * 320, s: 1.0, x0: 120, x1: 1060, n: 6, back: false }] as never} t={t} seed={seed + r} expr="worried" />)}
          <rect x={-400} y={-400} width={2720} height={1880} fill={DARK} opacity={0.2} />
        </g>
      );
      case 'slide': {
        const d = kf(t, [[4, 0.08], [len - 6, 1]], (v) => v);
        return (
          <g transform={camT(960, 540, kf(t, [[0, 1.0], [len, 1.06]]))}>
            {bg('#3A3D42')}
            {Array.from({ length: 10 }, (_, i) => <rect key={i} x={200 + i * 150} y={100 + i * 90} width={150} height={700} fill={i % 2 ? '#4A4D52' : '#55585C'} />)}
            <path d="M 160 120 L 1780 980 L 1780 1080 L 160 220 Z" fill={BD.mattress} stroke="#8A8270" strokeWidth={8} />
            <path d="M 160 170 L 1780 1030" stroke={BD.blanket} strokeWidth={16} />
            <Fig who="dex" pose={P({ x: lerp(300, 1600, d), y: lerp(150, 830, d), scale: 1.1, tilt: -28, legL: { a: 70, b: 0 }, legR: { a: 64, b: 0 }, armL: { a: 150, b: 10 }, armR: { a: 150, b: 10 }, expr: 'happy' })} />
            {[0, 1, 2].map((i) => <Fig key={i} who={(['kid', 'tavi', 'pim'] as Who[])[i]} pose={at(1500 + i * 120, 760 + i * 40, 0.55 * (i === 2 ? PIM_K : 1), { ...act('cheer', t, i).p })} />)}
            <ShoutArcs x={1500} y={500} t={t} s={1.2} />
          </g>
        );
      }
      case 'canteen-slow': return (
        <g transform={camT(960, 560, kf(t, [[0, 0.95], [len, 1.0]]))}>
          {bg('#7A8088')}
          {Array.from({ length: 3 }, (_, r) => <g key={r}><rect x={160} y={200 + r * 300} width={1600} height={110} rx={20} fill="#5E6A74" />{Array.from({ length: 8 }, (_, i) => <Fig key={i} who={(['adult', 'kid', 'sick', 'bram', 'tavi'] as Who[])[(i + r) % 5]} pose={headPose(260 + i * 200, 180 + r * 300, 0.9, { blink: 0.5 + 0.3 * Math.sin(t / 9 + i), expr: 'tired', headTilt: 18 + 6 * Math.sin(t / 12 + i + r) })} shadow={0} />)}</g>)}
          <rect x={-400} y={-400} width={2720} height={1880} fill={DARK} opacity={0.3} />
        </g>
      );
      default: return null;
    }
  })(sp)}</Move>
);

// ======================================================================= kind: over the shoulder
export type Ots = 'pim-bulbs' | 'bram-cards' | 'juno-clock' | 'hatch-pills' | 'pim-clockblur' | 'juno-screen' | 'osei-desk' | 'line-osei' | 'clipboard';
export const ots = (k: Ots, seed = 6): React.FC<ShotProps> => (sp) => (
  <Move {...sp} m={{ z: [1.04, 1.24], px: (seed % 2 ? -1 : 1) * 360, fl: 14, seed }}>{(({ t, len }) => {
    const back = (who: Who, x: number, y: number, s: number, extra: Partial<ReturnType<typeof P>> = {}) => (
      k === 'pim-clockblur' ? <Fig who={who} pose={at(x, y, s, { back: 1, yaw: -0.2 + 0.06 * Math.sin(t / 8), ...extra })} shadow={0} /> : <Foreground blur={6}><Fig who={who} pose={at(x, y, s, { back: 1, yaw: -0.2 + 0.06 * Math.sin(t / 8), ...extra })} shadow={0} /></Foreground>
    );
    switch (k) {
      case 'pim-bulbs': return (
        <g transform={camT(960, kf(t, [[0, 560], [len, 500]]), 1.0)}>
          {bg(BD.ceiling)}
          {Array.from({ length: 6 }, (_, i) => <rect key={i} x={-400} y={-200 + i * 180} width={2720} height={30} fill={BD.metalDark} />)}
          {[[560, 260], [1360, 300], [960, 120]].map(([x, y], i) => { const sx = x + 30 * Math.sin(t / 15 + i * 2); return <g key={i}><path d={`M ${x} -300 L ${sx} ${y - 60}`} stroke={BD.metalDark} strokeWidth={8} /><Glow x={sx} y={y} r={300} o={0.5 + 0.25 * Math.sin(t / 3 + i)} /><ellipse cx={sx} cy={y} rx={50} ry={60} fill="#FFF6DA" /></g>; })}
          <Foreground blur={6}><Fig who="pim" pose={at(1200, 1400, 2.2, { back: 1, armR: { a: kf(t, [[6, 20], [20, 150]], easeOut), b: 10 }, handR: 'point', headTilt: -10 + 4 * Math.sin(t / 6) })} shadow={0} /></Foreground>
          <g opacity={clamp((t - 30) / 8)}><text x={560} y={720} fontFamily={FONT.title} fontWeight={800} fontSize={120} fill="#F6EFE3" stroke="#1A1230" strokeWidth={10} paintOrder="stroke">?</text></g>
        </g>
      );
      case 'bram-cards': {
        const slide = kf(t, [[40, 0], [70, 1]], easeOut);
        return (
          <g transform={camT(960, 560, kf(t, [[0, 1.0], [len, 1.08]]))}>
            <SoftSet cx={960} cy={420} z={2.0} dark={0.2}><Canteen t={t} /></SoftSet>
            <rect x={-400} y={700} width={2720} height={900} fill="#5E6A74" />
            {[0, 1, 2, 3, 4].map((i) => <g key={i} transform={`translate(${700 + i * 120} ${640 + Math.abs(i - 2) * 10}) rotate(${(i - 2) * 9})`}><rect x={-80} y={-120} width={160} height={240} rx={14} fill="#F6EFE3" stroke="#1A1820" strokeWidth={6} /><text x={0} y={20} textAnchor="middle" fontFamily={FONT.title} fontWeight={800} fontSize={70} fill={i % 2 ? '#C8343E' : '#1A1820'}>{['7', 'K', '3', '9', 'Q'][i]}</text></g>)}
            <Hand x={1300} y={980 - 120 * slide} ang={-120} s={0.9} sleeve={BUNKER.bram.jacket} />
            <g transform={`translate(${1260 + 30 * slide} ${1000 - 260 * slide}) rotate(-20)`} opacity={slide > 0 ? 1 : 0}><rect x={-70} y={-100} width={140} height={200} rx={12} fill="#F6EFE3" stroke="#1A1820" strokeWidth={6} /><text x={0} y={20} textAnchor="middle" fontFamily={FONT.title} fontWeight={800} fontSize={70} fill="#1A1820">A</text></g>
            <Fig who="juno" pose={headPose(1400, 400, 2.2, { yaw: -0.4, look: -0.6, expr: t > 80 ? 'shock' : 'happy', headTilt: 4 * Math.sin(t / 5) })} shadow={0} rimId="rimL" />
            {back('bram', 520, 1450, 2.4)}
          </g>
        );
      }
      case 'juno-clock': case 'pim-clockblur': return (
        <g transform={camT(960, 420, kf(t, [[0, 1.1], [len, 1.18]]))}>
          <ClockWall t={t} day={k === 'juno-clock' ? 140 + t * 0.2 : 330} ladder={false} blur={k === 'pim-clockblur' ? (t > 20 ? 10 : 6) : 0} sunGlow={k === 'juno-clock' ? 0.4 + 0.2 * Math.sin(t / 3) : 0} />
          {k === 'juno-clock' ? <DrawOn d="M 960 360 Q 1000 180 1027 180" t={t - 10} dur={20} color="#F2C445" width={6} /> : null}
          {back(k === 'juno-clock' ? 'juno' : 'pim', 520, 1250, k === 'juno-clock' ? 2.2 : 2.4, k === 'pim-clockblur' ? { headTilt: 10 * Math.sin(t / 6) } : {})}
        </g>
      );
      case 'hatch-pills': return (
        <g transform={camT(960, 420, kf(t, [[0, 1.6], [len, 1.7]]))}>
          <Canteen t={t + 40} />
          {[0, 1, 2].map((i) => <PillShape key={i} x={880 + i * 60} y={lerp(380, 440, clamp((t - i * 10) / 10))} s={0.35} rot={i * 20} />)}
          <Hand x={lerp(960, 920, Math.sin(t / 5) * 0.5 + 0.5)} y={360} ang={90} s={0.35} sleeve="#E8E2D2" />
          {back('juno', 620, 860, 1.1)}
        </g>
      );
      case 'juno-screen': return (
        <g>
          <g transform={camT(960, 540, kf(t, [[0, 0.8], [len, 0.86]]))}><Screen t={t} rows={[['AIR FILTERS', '1 LEFT', true], ['OXYGEN', '16%', true], ['FOOD STORE', '700 DAYS', true]]} hi={Math.floor(t / 20) % 3} /></g>
          {back('juno', 300, 1500, 2.6)}
        </g>
      );
      case 'osei-desk': {
        const sl = kf(t, [[6, 0], [40, 1]], easeOut);
        return (
          <g transform={camT(960, 520, kf(t, [[0, 1.0], [len, 1.06]]))}>
            <SoftSet cx={960} cy={420} z={1.8} dark={0.25}><ControlRoom t={t} /></SoftSet>
            <rect x={-400} y={700} width={2720} height={900} fill="#5A4A3E" />
            <g transform={`translate(${lerp(1300, 900, sl)} 720)`}><rect x={-50} y={-130} width={100} height={150} rx={16} fill="#C88A3A" opacity={0.8} stroke="#5A3A10" strokeWidth={6} /><rect x={-56} y={-150} width={112} height={34} rx={8} fill="#E8E2D2" /></g>
            <Hand x={lerp(1500, 1100, sl)} y={760} ang={180} s={0.6} sleeve={BUNKER.osei.jacket} />
            <Fig who="osei" pose={at(1400, 900, 1.3, { yaw: -0.4, facing: -1, look: -0.5, expr: 'smug', ...act('talk', t).p, armR: { a: 70, b: 40 } })} shadow={0} />
            {back('juno', 420, 1400, 2.2)}
          </g>
        );
      }
      case 'line-osei': {
        const f = controlFeet(0.5, 0.7);
        return (
          <g transform={camT(1050, 440, kf(t, [[0, 1.6], [len, 1.68]]))}>
            <Canteen t={t + 90} />
            <ShelterCrowd rows={[canteenRow(0.5, 0.15, 0.4, 3, 0.5, true)]} t={t} seed={4} calm />
            <Fig who="osei" pose={at(1150, 640, 0.62, { yaw: -0.5, facing: -1, look: -0.7, ...act('nod', t).p })} />
            {back('juno', 720, 1000, 1.3)}
            {f ? null : null}
          </g>
        );
      }
      case 'clipboard': return (
        <g transform={camT(960, 540, kf(t, [[0, 1.0], [len, 1.06]]))}>
          <g transform={camT(960, 500, 1.2)}><DoorSet t={t} o={{ open: 1, light: 0.8 }} /></g>
          <Glow x={960} y={300} r={900} o={0.6} />
          <g transform={`translate(1240 ${700 + 8 * Math.sin(t / 5)}) rotate(-6)`}>
            <rect x={-260} y={-340} width={520} height={680} rx={24} fill="#8A6A48" stroke="#3A2A1A" strokeWidth={10} />
            <rect x={-220} y={-290} width={440} height={600} fill="#F6EFE3" />
            <text x={0} y={-200} textAnchor="middle" fontFamily={FONT.ui} fontWeight={800} fontSize={40} fill="#1A1820">SHELTER 12</text>
            <text x={0} y={-120} textAnchor="middle" fontFamily={FONT.title} fontWeight={800} fontSize={64} fill="#C8343E">DAY 1000</text>
            {[0, 1, 2, 3].map((i) => <rect key={i} x={-180} y={-40 + i * 70} width={360 - (i % 2) * 80} height={16} rx={6} fill="#BDB4A2" />)}
            <path d="M -160 240 l 30 30 l 60 -70" stroke="#3F8A5A" strokeWidth={14} fill="none" opacity={clamp((t - 30) / 6)} />
          </g>
          <Hand x={1500} y={900} ang={200} s={0.8} sleeve="#C88A2E" />
        </g>
      );
      default: return null;
    }
  })(sp)}</Move>
);

// ======================================================================= kind: low angles
export type Low = 'speaker' | 'machine' | 'machine-cough' | 'ladder' | 'osei-door' | 'osei-desk' | 'woman' | 'lamp' | 'cheer' | 'door-seam';
export const low = (k: Low, seed = 7): React.FC<ShotProps> => (sp) => (
  <Move {...sp} m={{ z: [1.05, 1.32], px: (seed % 2 ? 1 : -1) * 340, py: 80, fl: 14, seed }}>{(({ t, len }) => {
    switch (k) {
      case 'speaker': {
        const cr = rnd(seed, Math.floor(t / 2)) > 0.5 ? 1 : 0;
        return (
          <g transform={camT(960, kf(t, [[0, 600], [len, 560]]), 1.0)}>
            {bg(BD.wall)}
            <rect x={-400} y={-400} width={2720} height={260} fill={BD.ceiling} />
            <path d="M 960 -200 L 960 200" stroke={BD.metalDark} strokeWidth={30} />
            <g transform={`rotate(${2.5 * Math.sin(t / 14)} 960 -200)`}>
            <path d="M 760 200 L 1160 200 L 1300 520 L 620 520 Z" fill="#6A7079" stroke="#2A2D33" strokeWidth={14} />
            <ellipse cx={960} cy={520} rx={340} ry={60} fill="#1A1C20" />
            {Array.from({ length: 9 }, (_, i) => <circle key={'rv' + i} cx={790 + i * 47.5} cy={232} r={9} fill="#C9CDD3" stroke="#15171B" strokeWidth={3} />)}
            <rect x={900} y={170} width={120} height={36} rx={6} fill="#3A3E45" stroke="#15171B" strokeWidth={5} />
            {[930, 990].map((x) => <circle key={x} cx={x} cy={188} r={8} fill="#C9CDD3" stroke="#15171B" strokeWidth={3} />)}
            {[0, 1, 2].map((i) => <path key={i} d={`M ${760 - i * 90} ${620 + i * 60} Q 960 ${700 + i * 90} ${1160 + i * 90} ${620 + i * 60}`} stroke="#F6EFE3" strokeWidth={10} fill="none" opacity={cr * (0.6 - i * 0.15)} />)}
            </g>
            <Foreground blur={10}><ShelterCrowd rows={[{ y: 1320, s: 1.6, x0: 0, x1: 1920, n: 6, back: true }] as never} t={t} seed={5} /></Foreground>
            <Glow x={400} y={100} r={600} o={0.4} />
          </g>
        );
      }
      case 'machine': case 'machine-cough': {
        const cough = k === 'machine-cough' ? Math.max(0, Math.sin(t / 5)) : 0;
        const s = k === 'machine-cough' && cough > 0.9 ? shake(t, Math.floor(t / 31.4) * 31.4 + 7, 6, 8) : { x: 0, y: 0 };
        return (
          <g transform={`translate(${s.x} ${s.y}) ${camT(960, 520, kf(t, [[0, 1.0], [len, 1.06]]))}`}>
            {bg('#2E3238')}
            <rect x={360} y={160} width={1200} height={900} rx={30} fill="#5E6A46" stroke="#2A2D22" strokeWidth={14} />
            {[0, 1].map((i) => <g key={i} transform={`rotate(${t * (k === 'machine' ? 12 : 6 - 4 * cough)} ${700 + i * 520} 520)`}><circle cx={700 + i * 520} cy={520} r={200} fill="#3A3E2E" stroke="#1A1C14" strokeWidth={10} />{[0, 90, 180, 270].map((d) => <rect key={d} x={690 + i * 520} y={330} width={20} height={190} fill="#8A9070" transform={`rotate(${d} ${700 + i * 520} 520)`} />)}</g>)}
            <path d={`M 700 320 L 1220 320 M 700 720 L 1220 720`} stroke="#1A1C14" strokeWidth={22} strokeDasharray="30 20" strokeDashoffset={-t * 6} />
            <rect x={860} y={-400} width={200} height={560} fill={BD.metalDark} />
            {k === 'machine-cough' ? [0, 1, 2, 3].map((i) => { const p = ((t * 4 + i * 40) % 160) / 160; return <circle key={i} cx={960 + 40 * Math.sin(i + t / 5)} cy={140 - p * 500} r={60 + p * 160} fill="#4A4A4A" opacity={(1 - p) * 0.6 * (0.4 + cough)} />; }) : null}
            <Glow x={960} y={1000} r={700} o={0.4} />
            {k === 'machine-cough' ? <rect x={1400} y={260} width={60} height={60} rx={30} fill={BD.alarm} opacity={0.5 + 0.5 * Math.sin(t / 2)} /> : <rect x={1400} y={260} width={60} height={60} rx={30} fill={BD.screen} />}
          </g>
        );
      }
      case 'ladder': {
        const climb = kf(t, [[0, 0], [len * 0.45, 1]], easeOut);
        const fy = lerp(1220, 830, climb);
        return (
          <g transform={camT(1150, kf(t, [[0, 560], [len, 480]]), 1.0)}>
            <ClockWall t={t} day={seed > 50 ? 712 : 120} ladder dark={0.12} />
            <Fig who="juno" pose={at(1330, fy, 1.0, { back: 1, yaw: -0.2, ...(climb < 1 ? { armL: { a: 160, b: 20 * Math.sin(t / 2) }, armR: { a: 150, b: -20 * Math.sin(t / 2) }, legL: { a: 30 * Math.sin(t / 2.4), b: -40 }, legR: { a: -30 * Math.sin(t / 2.4), b: -40 } } : act('wind', t).p) })} />
            <Glow x={960} y={360} r={500} o={0.3} />
          </g>
        );
      }
      case 'osei-door': case 'osei-desk': {
        const f = controlFeet(k === 'osei-door' ? 0.3 : 0.55, 0.75);
        return (
          <g transform={camT(f.x, kf(t, [[0, f.y - 250 * f.s], [len, f.y - 270 * f.s]]), 2.1)}>
            <ControlRoom t={t + 200} />
            <Fig who="osei" pose={at(f.x, f.y, f.s * 1.05, { yaw: -0.3, facing: -1, look: -0.4, expr: 'smug', ...act(k === 'osei-door' ? 'idle' : 'talk', t).p, ...(k === 'osei-door' ? { armR: { a: 60 + 6 * Math.sin(t / 3), b: 30 } } : {}) })} />
            {k === 'osei-door' ? <g transform={`translate(${f.x + 60 * f.s} ${f.y - 180 * f.s}) rotate(${10 * Math.sin(t / 4)}) scale(${0.12 * f.s * 3})`}><Key x={0} y={0} s={1} rot={90} /></g> : null}
            <rect x={-400} y={-400} width={2720} height={1880} fill="#0A0C18" opacity={0.2} />
          </g>
        );
      }
      case 'woman': {
        const step = kf(t, [[0, 0], [len, 1]], easeOut);
        return (
          <g transform={camT(960, kf(t, [[0, 560], [len, 520]]), 1.0)}>
            <DoorSet t={t} o={{ open: 1, light: 1 }} />
            <Fig who="woman" pose={at(960, lerp(760, 960, step), lerp(1.2, 1.7, step), { ...act('clip', t).p, expr: 'neutral' })} shadow={0} />
            <rect x={-400} y={-400} width={2720} height={1880} fill="#000" opacity={0.35} style={{ mixBlendMode: 'multiply' }} />
            <Glow x={960} y={200} r={900} o={0.8} />
          </g>
        );
      }
      case 'lamp': {
        const b = Math.max(0, Math.sin(t / 3));
        return (
          <g transform={camT(960, 560, kf(t, [[0, 1.0], [len, 1.06]]))}>
            <SoftSet cx={960} cy={420} z={1.6} dark={0.35}><Storeroom t={t} /></SoftSet>
            <path d="M 700 320 Q 960 160 1220 320 L 1160 520 L 760 520 Z" fill="#C9CED6" stroke="#5A6068" strokeWidth={10} />
            <Glow x={960} y={460} r={500 + 60 * b} o={0.6 + 0.3 * clamp((t - 30) / 20)} />
            <ellipse cx={960} cy={460} rx={90} ry={60} fill="#FFF6DA" opacity={0.4 + 0.6 * clamp((t - 30) / 20)} />
            <Fig who="bram" pose={at(1360, 1200, 1.7, { yaw: -0.5, facing: -1, look: -0.4, expr: t > 60 ? 'happy' : 'neutral', armL: { a: 100 + 20 * b, b: 40 }, armR: { a: 80 + 15 * Math.sin(t / 2), b: 70 } })} />
            <Hand x={1100 + 20 * b} y={560} ang={200} s={0.5} sleeve={BUNKER.bram.jacket} />
            <g opacity={clamp((t - 70) / 8)}><text x={600} y={900} textAnchor="middle" fontFamily={FONT.title} fontWeight={800} fontSize={90} fill="#F2C445" stroke="#1A1230" strokeWidth={10} paintOrder="stroke">THE BEACH</text></g>
          </g>
        );
      }
      case 'cheer': return (
        <g transform={camT(960, 520, 1.0)}>
          {bg(BD.wall)}
          <rect x={-400} y={-400} width={2720} height={300} fill={BD.ceiling} />
          <DayClock x={1400} y={200} r={160} day={50} t={t} />
          <ShelterCrowd rows={[{ y: 1000, s: 1.4, x0: -100, x1: 2020, n: 7, back: false }, { y: 1250, s: 1.9, x0: -200, x1: 2120, n: 5, back: false }] as never} t={t} seed={8} react={0.8 + 0.2 * Math.sin(t / 2)} expr="happy" />
          {[[500, 500], [1200, 460]].map(([x, y], i) => <ShoutArcs key={i} x={x} y={y} t={t + i * 5} s={1.2} />)}
        </g>
      );
      default: return null;
    }
  })(sp)}</Move>
);
