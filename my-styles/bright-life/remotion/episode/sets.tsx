import React from 'react';
import { makeRoom, Box, clamp, lerp, rnd, easeOut, easeIn, Glow, FONT, FloorShadow, inkLook, Look, Pose, standAt } from '../../engine';
import { P } from './parts';

// yawn-sleep: the new places and people. The night bus (outside, the cab, the mirror), the cinema, the building site,
// the yard with the dog, and the inserts (calendar, clock, speedometer, phone video, Mr. Dorn's card).

// ======================================================================= the cast added for this film
/** Mr. Dorn: a long charcoal coat, flat black hair, an orange accent (his earplugs). Tall: draw him at k 0.56. */
export const DORN: Look = { ...inkLook({ jacket: '#5E636E', extra: 'suit', hairdo: 'flat', hair: '#17141A', leg: '#3A3D46' }), accent: '#F28C3A' };
export const MUM = inkLook({ jacket: '#8A5A6A', hairdo: 'bob', hair: '#5A3226', leg: '#4A4E5E' });
export const GRAN = inkLook({ jacket: '#7A8A5A', hairdo: 'bob', hair: '#D8D8E0', leg: '#4A4E5E', strings: '#E9C46A' });
export const BUILDER = inkLook({ jacket: '#E8862E', hat: 'cap', hatC: '#F2C12E', leg: '#3A4A6A', strings: '#F4F1EA' });
export const CLIENT: Look = { ...inkLook({ jacket: '#3A2E2E', extra: 'suit', hairdo: 'none', leg: '#2A2626' }), accent: '#D23C3C' };
export const THIEF = inkLook({ jacket: '#2E3242', hat: 'beanie', hatC: '#1E2030', leg: '#24283A' });
export const TALKER = inkLook({ jacket: '#B5533C', hairdo: 'puff', hair: '#2A1C18', leg: '#34384A' });

// ======================================================================= the bus from outside, at night in the rain
/** The last bus seen side-on, driving screen-left to right along a wet night road: lit windows with heads in them,
 *  spray from the wheels, street lights sliding past. `x` where the bus is (0..1 across), `spd` how fast the world slides. */
export const BusExt: React.FC<{ t: number; x?: number; spd?: number; heads?: number; day?: boolean; sign?: string }> = ({ t, x = 0.5, spd = 1, heads = 1, day = false, sign }) => {
  const bx = lerp(-200, 1100, x);
  const by = 520;
  const bob = Math.sin(t / 3) * 2;
  return (
    <g>
      <defs>
        <linearGradient id={day ? "bxday" : "bxsky"} x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor={day ? "#8CC8EE" : "#0E1228"} /><stop offset="100%" stopColor={day ? "#E8F4FA" : "#2E3462"} /></linearGradient>
      </defs>
      <rect x={-200} y={-200} width={2320} height={1480} fill={day ? "url(#bxday)" : "url(#bxsky)"} />
      {/* the city behind: dark blocks with lit windows */}
      {Array.from({ length: 16 }).map((_, i) => {
        const w = 140 + rnd(1, i) * 80, h = 220 + rnd(2, i) * 260;
        const xx = ((i * 150 - t * 0.6 * spd) % 2400 + 2400) % 2400 - 240;
        return (
          <g key={i}>
            <rect x={xx} y={560 - h} width={w} height={h + 40} fill={day ? ['#C9B8A8', '#B5C4CE', '#D8C9A8'][i % 3] : ['#232848', '#2A2F52', '#1E2240'][i % 3]} />
            {Array.from({ length: Math.floor(h / 46) }).map((__, k) => [0, 1, 2].map((c) => rnd(i * 7 + k, c) > 0.45 ? <rect key={`${k}${c}`} x={xx + 16 + c * (w - 32) / 3} y={560 - h + 20 + k * 46} width={(w - 60) / 3} height={20} fill={day ? "#8AA8BE" : "#FFD27A"} opacity={0.75} /> : null))}
          </g>
        );
      })}
      {/* street lights sliding past, with their pools */}
      {Array.from({ length: 5 }).map((_, i) => {
        const xx = ((i * 520 - t * 9 * spd) % 2600 + 2600) % 2600 - 300;
        return <g key={i}><path d={`M ${xx} 900 L ${xx} 330 Q ${xx} 300 ${xx + 40} 300`} stroke="#3A3F55" strokeWidth={12} fill="none" /><circle cx={xx + 46} cy={306} r={14} fill={day ? "#D8DCE0" : "#FFE9A8"} />{day ? null : <Glow x={xx + 46} y={320} r={220} o={0.45} />}</g>;
      })}
      {/* the wet road with reflections */}
      <rect x={-200} y={770} width={2320} height={600} fill={day ? "#7A7E8E" : "#2A2C3E"} />
      <rect x={-200} y={770} width={2320} height={10} fill="#4A4E66" />
      {Array.from({ length: 9 }).map((_, i) => { const xx = ((i * 300 - t * 14 * spd) % 2700 + 2700) % 2700 - 300; return <rect key={i} x={xx} y={930} width={150} height={12} fill="#E8E2C8" opacity={0.7} />; })}
      {day ? null : <rect x={bx - 40} y={790} width={760} height={70} fill="#FFD27A" opacity={0.12} />}
      {/* the bus */}
      <g transform={`translate(${bx} ${by + bob})`}>
        <rect x={0} y={0} width={680} height={250} rx={28} fill="#E8B23A" stroke="#121019" strokeWidth={8} />
        <rect x={0} y={200} width={680} height={50} rx={12} fill="#C98E22" />
        {Array.from({ length: 6 }).map((_, i) => (
          <g key={i}>
            <rect x={30 + i * 100} y={30} width={84} height={100} rx={10} fill="#FFE7A8" stroke="#121019" strokeWidth={5} />
            {heads > 0 && i > 0 ? <circle cx={72 + i * 100} cy={98 + (heads < 1 ? (1 - heads) * 18 : 0)} r={22} fill="#1A1820" /> : null}
          </g>
        ))}
        <rect x={630} y={30} width={44} height={150} rx={8} fill="#BFE3F2" stroke="#121019" strokeWidth={5} />
        <rect x={20} y={-30} width={200} height={34} rx={6} fill="#121019" />
        <text x={120} y={-6} textAnchor="middle" fontFamily={FONT.ui} fontSize={22} fill="#FF8A3D">{sign ?? (day ? "CITY 12" : "LAST BUS")}</text>
        <circle cx={670} cy={200} r={14} fill="#FFF6D0" />
        {day ? null : <Glow x={720} y={210} r={260} o={0.5} />}
        {[130, 540].map((wx, i) => <g key={i}><circle cx={wx} cy={252} r={52} fill="#1A1820" /><circle cx={wx} cy={252} r={22} fill="#6E7884" transform={`rotate(${t * 20} ${wx} 252)`} /></g>)}
        {/* spray off the wheels */}
        {spd > 0 && !day ? Array.from({ length: 10 }).map((_, i) => { const ph = ((t * 2 + i * 7) % 20) / 20; return <circle key={i} cx={100 - ph * 140 + (i % 2) * 410} cy={290 - Math.sin(ph * Math.PI) * 40} r={8 + ph * 12} fill="#C9D2DA" opacity={0.6 * (1 - ph)} />; }) : null}
      </g>
      {/* the rain */}
      {day ? null : Array.from({ length: 90 }).map((_, i) => { const ph = ((t * 22 + rnd(3, i) * 1300) % 1300); return <path key={i} d={`M ${rnd(4, i) * 2100 - 80} ${ph - 160} l -10 34`} stroke="#9FB4D6" strokeWidth={3} opacity={0.55} />; })}
    </g>
  );
};

// ======================================================================= the driver's cab, from behind his shoulder
/** The windscreen at night in the rain (wipers sweeping, dashes rushing at us, oncoming lights), the wheel, the dash
 *  glow and the mirror. `lid` 0..1 closes the driver's eyes in the mirror. Draw the driver (back) after this. */
export const Cab: React.FC<{ t: number; lid?: number; spd?: number }> = ({ t, lid = 0, spd = 1 }) => {
  const wip = Math.sin(t / 9) * 0.5 + 0.5;
  return (
    <g>
      <rect x={-200} y={-200} width={2320} height={1480} fill="#191B2C" />
      {/* the windscreen */}
      <path d="M 120 120 L 1800 120 L 1880 760 L 40 760 Z" fill="#141A33" stroke="#0E0F18" strokeWidth={16} />
      <polygon points="960,330 40,760 1880,760" fill="#2A2C3E" />
      {Array.from({ length: 7 }).map((_, i) => { const q = ((t * 0.035 * spd + i / 7) % 1); const y = lerp(340, 780, q * q); const w = lerp(4, 70, q * q); return <rect key={i} x={960 - w / 2} y={y} width={w} height={lerp(6, 60, q * q)} fill="#E8E2C8" opacity={0.85} />; })}
      {/* oncoming headlights now and then */}
      {(() => { const q = ((t * 0.012) % 1); if (q > 0.6) return null; const qq = q / 0.6; return <g><circle cx={lerp(990, 1500, qq * qq)} cy={lerp(340, 560, qq * qq)} r={lerp(4, 40, qq * qq)} fill="#FFF6D0" /><Glow x={lerp(990, 1500, qq * qq)} y={lerp(340, 560, qq * qq)} r={lerp(30, 300, qq * qq)} o={0.6} /></g>; })()}
      {/* far city lights */}
      {Array.from({ length: 30 }).map((_, i) => <circle key={i} cx={200 + rnd(7, i) * 1500} cy={300 + rnd(8, i) * 40} r={3 + rnd(9, i) * 3} fill="#FFD27A" opacity={0.7} />)}
      {/* rain beads on the glass */}
      {Array.from({ length: 50 }).map((_, i) => { const x = 140 + rnd(10, i) * 1640, y = 140 + rnd(11, i) * 600; const swept = Math.abs(x / 1920 - wip) < 0.08; return swept ? null : <ellipse key={i} cx={x} cy={y + ((t * 0.8 + i * 13) % 30)} rx={5} ry={8} fill="#9FB4D6" opacity={0.6} />; })}
      {/* two wipers */}
      {[520, 1300].map((px, i) => <path key={i} d={`M ${px} 770 L ${px + Math.cos(Math.PI * (0.92 - wip * 0.75)) * 640} ${770 - Math.sin(Math.PI * (0.92 - wip * 0.75)) * 640}`} stroke="#0E0F18" strokeWidth={14} strokeLinecap="round" />)}
      {/* the dash */}
      <rect x={-200} y={760} width={2320} height={520} fill="#2A2C3A" />
      <rect x={-200} y={760} width={2320} height={14} fill="#3E4256" />
      <Glow x={1300} y={860} r={260} o={0.35} />
      <circle cx={1300} cy={880} r={70} fill="#0E0F18" stroke="#4A5070" strokeWidth={6} />
      <path d={`M 1300 880 L ${1300 + Math.cos(Math.PI * 0.35) * -56} ${880 - Math.sin(Math.PI * 0.35) * 56}`} stroke="#FF8A3D" strokeWidth={6} strokeLinecap="round" />
      {/* the mirror at the top centre, the driver's eyes in it */}
      <Mirror x={960} y={170} s={0.55} t={t} lid={lid} />
    </g>
  );
};

/** The rear-view mirror with the driver's eyes in it (dark skin, white eyes). `lid` 0..1 droops the lids; `look` turns the eyes. */
export const Mirror: React.FC<{ x: number; y: number; s?: number; t: number; lid?: number; look?: number }> = ({ x, y, s = 1, t, lid = 0, look = 0 }) => {
  const bl = (t % 90) < 3 ? 1 : 0;
  const L = Math.max(lid, bl);
  return (
    <g transform={`translate(${x} ${y}) scale(${s})`}>
      <path d="M 0 -120 L 0 -200" stroke="#0E0F18" strokeWidth={20} />
      <rect x={-380} y={-120} width={760} height={240} rx={60} fill="#0E0F18" />
      <rect x={-350} y={-95} width={700} height={190} rx={44} fill="#3A3550" />
      <rect x={-350} y={-95} width={700} height={190} rx={44} fill="#8A7AA8" opacity={0.25} />
      <rect x={-350} y={-20} width={700} height={115} rx={10} fill="#26232F" />
      {[-110, 110].map((ex, i) => (
        <g key={i}>
          <ellipse cx={ex} cy={20} rx={60} ry={42 * (1 - L * 0.92)} fill="#F6EFE3" />
          {L < 0.85 ? <circle cx={ex + look * 22} cy={24} r={22 * (1 - L * 0.5)} fill="#121019" /> : null}
          <path d={`M ${ex - 66} ${20 - 42 * (1 - L)} Q ${ex} ${20 - 58 * (1 - L) - 6} ${ex + 66} ${20 - 42 * (1 - L)}`} stroke="#121019" strokeWidth={10} fill="none" strokeLinecap="round" />
          <path d={`M ${ex - 50} ${-50} L ${ex + 50} ${-44 + (i ? -6 : 6)}`} stroke="#121019" strokeWidth={12} strokeLinecap="round" />
        </g>
      ))}
      <ellipse cx={-220} cy={-60} rx={90} ry={14} fill="#FFFFFF" opacity={0.18} />
    </g>
  );
};

/** A speedometer seen big: the needle eases to `kmh` (the dial is in mph: 0..120). */
export const Speedo: React.FC<{ t: number; v?: number }> = ({ t, v = 60 }) => {
  const nv = v + Math.sin(t / 5) * 1.5 + Math.sin(t * 1.3) * 0.6;
  const a = Math.PI * (1.2 - (nv / 120) * 1.4);
  return (
    <g>
      <rect x={-200} y={-200} width={2320} height={1480} fill="#15161F" />
      <Glow x={960} y={560} r={600} o={0.3} />
      {/* street lamps passing: orange light washes over the dashboard */}
      {[0, 1].map((k) => { const u = ((t + k * 24) % 48) / 48; const x = lerp(2400, -900, u); return <polygon key={k} points={`${x},-200 ${x + 500},-200 ${x + 200},1300 ${x - 300},1300`} fill="#FFB25A" opacity={0.13 * Math.sin(u * Math.PI)} />; })}
      <circle cx={960} cy={600} r={420} fill="#0E0F18" stroke="#3E4256" strokeWidth={20} />
      {Array.from({ length: 13 }).map((_, i) => { const aa = Math.PI * (1.2 - (i / 12) * 1.4); return <g key={i}><path d={`M ${960 + Math.cos(aa) * 340} ${600 - Math.sin(aa) * 340} L ${960 + Math.cos(aa) * 390} ${600 - Math.sin(aa) * 390}`} stroke="#E8E2C8" strokeWidth={i % 2 ? 6 : 12} />{i % 2 === 0 ? <text x={960 + Math.cos(aa) * 280} y={612 - Math.sin(aa) * 280} textAnchor="middle" fontFamily={FONT.ui} fontSize={44} fill="#E8E2C8">{i * 10}</text> : null}</g>; })}
      <path d={`M 960 600 L ${960 + Math.cos(a) * 360} ${600 - Math.sin(a) * 360}`} stroke="#FF8A3D" strokeWidth={16} strokeLinecap="round" />
      <circle cx={960} cy={600} r={34} fill="#FF8A3D" />
      <text x={960} y={820} textAnchor="middle" fontFamily={FONT.ui} fontSize={52} fill="#9FA6C0">MPH</text>
    </g>
  );
};

// ======================================================================= inserts
/** A desk calendar whose pages flip backwards (the rewind): from day `from` back to day `to` over the shot. */
export const Calendar: React.FC<{ t: number; len: number; from?: number; to?: number; month?: string }> = ({ t, len, from = 21, to = 7, month = 'MARCH' }) => {
  const q = clamp((t - 4) / Math.max(1, len - 12));
  const d = Math.round(lerp(from, to, easeOut(q)));
  const flip = (t * 0.7) % 1;
  return (
    <g>
      <rect x={-200} y={-200} width={2320} height={1480} fill="#EFE7D4" />
      <rect x={-200} y={760} width={2320} height={600} fill="#C99A6A" />
      <Glow x={700} y={300} r={700} o={0.25} />
      <ellipse cx={960} cy={900} rx={520} ry={40} fill="#000" opacity={0.15} />
      <rect x={520} y={200} width={880} height={700} rx={30} fill="#F1EEE6" stroke="#2A2630" strokeWidth={10} />
      <rect x={520} y={200} width={880} height={170} rx={30} fill="#E05A5A" stroke="#2A2630" strokeWidth={10} />
      <text x={960} y={318} textAnchor="middle" fontFamily={FONT.title} fontWeight={800} fontSize={90} fill="#FBFCFD">{month}</text>
      <text x={960} y={760} textAnchor="middle" fontFamily={FONT.title} fontWeight={800} fontSize={340} fill="#2A2630">{d}</text>
      {q < 1 ? <path d={`M 520 ${370 + flip * 30} Q 960 ${370 - 200 * (1 - flip)} 1400 ${370 + flip * 30}`} fill="#F1EEE6" stroke="#2A2630" strokeWidth={6} opacity={1 - flip} /> : null}
      {[640, 1280].map((x, i) => <rect key={i} x={x - 16} y={170} width={32} height={70} rx={14} fill="#6E7884" stroke="#2A2630" strokeWidth={6} />)}
    </g>
  );
};

/** A big wall clock: the hands sweep from `h0` to `h1` hours over the shot (minute hand spins). */
export const Clock: React.FC<{ t: number; len: number; h0: number; h1: number; wall?: string; night?: boolean; bare?: boolean }> = ({ t, len, h0, h1, wall = '#EFE7D4', night = false, bare = false }) => {
  const q = easeOut(clamp((t - 3) / Math.max(1, len - 6)));
  const h = lerp(h0, h1, q);
  const mA = (h % 1) * 360, hA = (h % 12) * 30;
  return (
    <g>
      {bare ? null : <rect x={-200} y={-200} width={2320} height={1480} fill={night ? '#2A2E4A' : wall} />}
      {bare ? null : <Glow x={900} y={420} r={700} o={night ? 0.12 : 0.25} />}
      {bare ? null : <ellipse cx={980} cy={1000} rx={360} ry={30} fill="#000" opacity={0.08} />}
      {/* time passing: the window's light slides across the wall */}
      {bare ? null : <g opacity={night ? 0.12 : 0.3}>{[0, 1].map((k) => { const x = lerp(-900, 2300, (t / Math.max(1, len)) * 0.8 + k * 0.22); return <polygon key={k} points={`${x},-200 ${x + 360},-200 ${x + 160},1300 ${x - 200},1300`} fill={night ? '#9FB4D6' : '#FFFBEA'} />; })}</g>}
      <circle cx={960} cy={540} r={400} fill="#FBFCFD" stroke="#2A2630" strokeWidth={22} />
      {Array.from({ length: 12 }).map((_, i) => <path key={i} d={`M ${960 + Math.sin((i * Math.PI) / 6) * 330} ${540 - Math.cos((i * Math.PI) / 6) * 330} L ${960 + Math.sin((i * Math.PI) / 6) * 370} ${540 - Math.cos((i * Math.PI) / 6) * 370}`} stroke="#2A2630" strokeWidth={i % 3 ? 10 : 22} strokeLinecap="round" />)}
      <path d={`M 960 540 L ${960 + Math.sin((hA * Math.PI) / 180) * 200} ${540 - Math.cos((hA * Math.PI) / 180) * 200}`} stroke="#2A2630" strokeWidth={30} strokeLinecap="round" />
      <path d={`M 960 540 L ${960 + Math.sin((mA * Math.PI) / 180) * 300} ${540 - Math.cos((mA * Math.PI) / 180) * 300}`} stroke="#E05A5A" strokeWidth={16} strokeLinecap="round" />
      {(() => { const sA = t * 18; return <path d={`M 960 540 L ${960 + Math.sin((sA * Math.PI) / 180) * 340} ${540 - Math.cos((sA * Math.PI) / 180) * 340}`} stroke="#E2A93B" strokeWidth={6} strokeLinecap="round" />; })()}
      <circle cx={960} cy={540} r={30} fill="#2A2630" />
    </g>
  );
};

/** A phone held big, playing the viral clip: a doorway, a robber asleep hugging a bag, a mustard back; a views counter. */
export const PhoneVideo: React.FC<{ t: number; views?: number; comments?: number; face?: boolean }> = ({ t, views = 0, comments = 0, face = false }) => {
  const tilt = Math.sin(t / 30) * 3 + Math.sin(t / 13) * 1;
  const bob = Math.sin(t / 17) * 18;
  return (
    <g>
      <rect x={-200} y={-200} width={2320} height={1480} fill="#3A3550" />
      <Glow x={960 + Math.sin(t / 40) * 200} y={540} r={700} o={0.35} />
      <g transform={`translate(${Math.sin(t / 29) * 24} ${bob}) rotate(${tilt} 960 540)`}>
        <rect x={640} y={40} width={640} height={1040} rx={70} fill="#14151A" stroke="#2A2630" strokeWidth={10} />
        <rect x={670} y={110} width={580} height={900} rx={30} fill="#F4F1EA" />
        {/* the clip */}
        <rect x={670} y={150} width={580} height={420} fill="#CFE0C8" />
        <rect x={830} y={180} width={260} height={390} fill="#8A5A3E" stroke="#2A2630" strokeWidth={6} />
        <rect x={850} y={200} width={220} height={370} fill="#3A2E2A" />
        <g transform="translate(960 520) scale(0.42)">
          <ellipse cx={0} cy={60} rx={160} ry={30} fill="#000" opacity={0.2} />
          <rect x={-110} y={-120} width={220} height={170} rx={60} fill="#2E3242" stroke="#121019" strokeWidth={8} />
          <circle cx={0} cy={-180} r={72} fill="#1E2030" stroke="#121019" strokeWidth={8} />
          <path d="M -30 -180 Q -18 -172 -6 -180 M 6 -180 Q 18 -172 30 -180" stroke="#F6EFE3" strokeWidth={8} fill="none" />
          <rect x={-60} y={-60} width={120} height={90} rx={14} fill="#E07A5F" stroke="#121019" strokeWidth={8} />
          {[0, 1, 2].map((j) => { const ph = ((t + j * 16) % 48) / 48; return <text key={j} x={80 + ph * 60} y={-240 - ph * 120} fontFamily={FONT.title} fontWeight={800} fontSize={60 + j * 16} fill="#E8E2FF" stroke="#2A2630" strokeWidth={6} paintOrder="stroke" opacity={Math.min(1, ph * 4) * (1 - ph)}>Z</text>; })}
        </g>
        {face ? null : <g transform="translate(1160 520) scale(0.4)"><rect x={-90} y={-130} width={180} height={190} rx={60} fill="#E2A93B" stroke="#121019" strokeWidth={8} /><circle cx={0} cy={-190} r={70} fill="#211F2A" stroke="#121019" strokeWidth={8} /></g>}
        <circle cx={960} cy={360} r={44} fill="#000" opacity={0.35} />
        <path d="M 946 338 L 946 382 L 984 360 Z" fill="#FFFFFF" opacity={0.8} />
        <rect x={670} y={560} width={580 * clamp(t / 90)} height={8} fill="#E05A5A" />
        {/* the counter and comments */}
        <text x={700} y={640} fontFamily={FONT.ui} fontSize={40} fill="#2A2630">{Math.round(views).toLocaleString('en-US')} views</text>
        {Array.from({ length: Math.floor(comments) }).map((_, i) => (
          <g key={i} transform={`translate(700 ${690 + i * 90})`} opacity={clamp(comments - i)}>
            <circle cx={30} cy={30} r={28} fill={['#5A7BC4', '#C94F7C', '#4CAF6A', '#E2A93B'][i % 4]} />
            <rect x={76} y={10} width={360 - (i % 3) * 60} height={18} rx={9} fill="#C9C2B4" />
            <rect x={76} y={38} width={240 - (i % 2) * 50} height={14} rx={7} fill="#DDD6C8" />
            <text x={480} y={46} fontFamily={FONT.title} fontSize={40}>{['💤', '🛏️', '😴', '🦸'][i % 4]}</text>
          </g>
        ))}
      </g>
    </g>
  );
};

/** Mr. Dorn's small white card held big: `side` front (DORN) or back (the time of the last bus, in pencil). */
export const Card: React.FC<{ t: number; side?: 'front' | 'back'; hand?: boolean }> = ({ t, side = 'front', hand = true }) => {
  const turn = Math.sin(t / 25) * 4;
  // the back is shown by turning the card over in the hand over the first frames
  const fl = side === 'back' ? easeOut(clamp((t - 4) / 14)) : 0;
  const sx = side === 'back' ? Math.abs(Math.cos(fl * Math.PI)) : 1;
  const showBack = side === 'back' && fl > 0.5;
  return (
    <g>
      <rect x={-200} y={-200} width={2320} height={1480} fill="#2A2E4A" />
      <Glow x={960 + Math.sin(t / 35) * 160} y={500} r={720} o={0.3} />
      <g transform={`translate(${Math.sin(t / 21) * 30} ${Math.sin(t / 15) * 20 + (1 - easeOut(clamp(t / 14))) * 120}) rotate(${-4 + turn} 960 540)`}>
        {hand ? <g><path d="M 1700 1300 L 1240 760" stroke="#121019" strokeWidth={250} strokeLinecap="round" /><path d="M 1700 1300 L 1240 760" stroke="#E2A93B" strokeWidth={226} strokeLinecap="round" /><ellipse cx={1220} cy={720} rx={110} ry={90} fill="#211F2A" stroke="#121019" strokeWidth={10} /></g> : null}
        <g transform={`translate(960 0) scale(${Math.max(0.02, sx)} 1) translate(-960 0)`}>
        <rect x={500} y={330} width={920} height={500} rx={18} fill="#FBFCFD" stroke="#2A2630" strokeWidth={8} />
        <rect x={500} y={330} width={920} height={500} rx={18} fill="#EFE7D4" opacity={0.4} />
        {!showBack ? (
          <text x={960} y={620} textAnchor="middle" fontFamily={FONT.title} fontWeight={800} fontSize={170} letterSpacing={30} fill="#2A2630">DORN</text>
        ) : (
          <g>
            <text x={960} y={560} textAnchor="middle" fontFamily={FONT.ui} fontSize={120} fill="#6E7884" transform="rotate(-3 960 560)">00:00</text>
            <text x={960} y={690} textAnchor="middle" fontFamily={FONT.ui} fontSize={70} fill="#6E7884" transform="rotate(-3 960 690)">last bus</text>
          </g>
        )}
        </g>
        <Glow x={1300} y={420} r={200} o={0.15} />
      </g>
    </g>
  );
};

// ======================================================================= the cinema
export const CINEMA = makeRoom({ x: 960, y: 420 }, { x0: 300, x1: 1620, y0: 90, y1: 600 }, 3.2);
/** The cinema from behind the audience: a big glowing screen on the back wall (a film of a rocket and stars), dark red
 *  walls with wall lights, an exit sign. `v` 'end' ends the film (credits rolling). Seats are props (cinemaSeats). */
export const Cinema: React.FC<{ t: number; id: string; v?: string }> = ({ t, id, v }) => {
  const r = CINEMA;
  const B = r.back;
  const sx0 = B.x0 + 90, sx1 = B.x1 - 90, sy0 = B.y0 + 40, sy1 = B.y1 - 150;
  const end = v === 'end';
  return (
    <g>
      <rect x={-600} y={-600} width={3120} height={2280} fill="#2A1A24" />
      <polygon points={r.Q([[0, 0, 0], [1, 0, 0], [1, 0, 1.3], [0, 0, 1.3]])} fill="#1E1420" />
      <polygon points={r.Q([[0, 0, 0], [0, 0, 1.3], [0, 1, 1.3], [0, 1, 0]])} fill="#4A2A36" />
      <polygon points={r.Q([[1, 0, 0], [1, 0, 1.3], [1, 1, 1.3], [1, 1, 0]])} fill="#4A2A36" />
      <polygon points={r.Q([[0, 1, 0], [1, 1, 0], [1, 1, 1.3], [0, 1, 1.3]])} fill="#3A2430" />
      <rect x={B.x0} y={B.y0} width={B.x1 - B.x0} height={B.y1 - B.y0} fill="#241620" />
      {/* the screen and its glow */}
      <Glow x={960} y={(sy0 + sy1) / 2} r={900} o={0.35} />
      <rect x={sx0} y={sy0} width={sx1 - sx0} height={sy1 - sy0} fill={end ? '#0E0F18' : '#2A4A8A'} stroke="#0E0F18" strokeWidth={10} />
      {end ? Array.from({ length: 8 }).map((_, i) => <rect key={i} x={960 - 120 + (i % 2) * 40} y={sy1 - ((t * 2 + i * 50) % (sy1 - sy0))} width={240 - (i % 3) * 40} height={10} fill="#E8E2C8" opacity={0.7} />) : (
        <g>
          {Array.from({ length: 30 }).map((_, i) => <circle key={i} cx={sx0 + rnd(12, i) * (sx1 - sx0)} cy={sy0 + rnd(13, i) * (sy1 - sy0)} r={2 + rnd(14, i) * 3} fill="#FFFFFF" opacity={0.5 + 0.5 * Math.sin(t / 5 + i)} />)}
          <g transform={`translate(${lerp(sx0 + 200, sx1 - 200, (t * 0.01) % 1)} ${(sy0 + sy1) / 2 + Math.sin(t / 10) * 30}) rotate(30)`}>
            <path d="M 0 -70 Q 30 -30 30 30 L -30 30 Q -30 -30 0 -70 Z" fill="#F4F1EA" stroke="#121019" strokeWidth={5} />
            <path d="M -20 30 L 0 70 L 20 30 Z" fill="#FF8A3D" />
          </g>
        </g>
      )}
      {/* wall lights and the exit sign */}
      {[0.3, 0.7].map((w, i) => [0, 1].map((u) => { const p = r.P(u, 0.35, w); return <g key={`${i}${u}`}><rect x={p.x - 12} y={p.y - 20} width={24} height={40} rx={8} fill="#FFD9A0" /><Glow x={p.x} y={p.y} r={120} o={0.35} /></g>; }))}
      {(() => { const p = r.P(1, 0.15, 0.15); return <g><rect x={p.x - 70} y={p.y - 24} width={140} height={48} rx={6} fill="#2E9C5A" /><text x={p.x} y={p.y + 12} textAnchor="middle" fontFamily={FONT.ui} fontSize={30} fill="#F4F1EA">EXIT</text></g>; })()}
    </g>
  );
};
/** A row of cinema seats at depth w: the seat backs as a prop in front of whoever sits in them (sorted by depth). */
export const cinemaSeats = (ws: number[]): { y: number; node: React.ReactNode }[] =>
  ws.map((w) => ({
    y: CINEMA.P(0.5, 1, w + 0.02).y,
    node: (
      <g key={w}>
        <Box r={CINEMA} u={[0.04, 0.96]} v={[0.8, 1]} w={[w, w + 0.06]} front="#7A2A3A" top="#9A3A4A" side="#5A1E2A" />
        {Array.from({ length: 9 }).map((_, i) => <Box key={i} r={CINEMA} u={[0.06 + i * 0.1, 0.14 + i * 0.1]} v={[0.66, 0.82]} w={[w + 0.05, w + 0.07]} front="#9A3A4A" top="#B04A5A" side="#6A2232" />)}
      </g>
    ),
  }));
/** A person seated in the cinema, seen from behind (back to us), at seat u in row w. */
export const cinemaSeat = (u: number, w: number, p: Partial<Pose> = {}): Pose => {
  const f = CINEMA.P(u, 0.8, w + 0.08);
  const s = CINEMA.s(w + 0.08) * 0.5;
  return { ...standAt(f.x, f.y - 20 * s, s), back: 1, legL: { a: 80, b: -85 }, legR: { a: 70, b: -80 }, armL: { a: 20, b: -40 }, armR: { a: 20, b: -40 }, ...p } as Pose;
};

/** The audience from the screen: rows of faces lit blue by the film, in the dark; a pure layer for the reverse shot.
 *  `sleep` 0..1 sends them to sleep row by row (heads drop, Z's). The hero sits in row 2, seat 4 (mustard). */
export const Audience: React.FC<{ t: number; sleep?: number; heroAwake?: boolean; looks: Look[]; hero: Look; talker?: Look; talk?: number }> = ({ t, sleep = 0, heroAwake = true, looks, hero, talker, talk = 0 }) => {
  const rows = [{ y: 520, s: 0.5, n: 9 }, { y: 760, s: 0.66, n: 7 }, { y: 1060, s: 0.86, n: 5 }];
  return (
    <g>
      <rect x={-200} y={-200} width={2320} height={1480} fill="#1A1220" />
      <rect x={-200} y={-200} width={2320} height={500} fill="#241620" />
      {(() => { return <g><rect x={1500} y={80} width={150} height={52} rx={6} fill="#2E9C5A" /><text x={1575} y={118} textAnchor="middle" fontFamily={FONT.ui} fontSize={30} fill="#F4F1EA">EXIT</text></g>; })()}
      {rows.map((row, ri) => (
        <g key={ri}>
          {Array.from({ length: row.n }).map((_, i) => {
            const x = 960 + (i - (row.n - 1) / 2) * (1700 / row.n);
            const isHero = ri === 1 && i === 3;
            const isTalker = !!talker && ri === 0 && i === 3;
            const L = isHero ? hero : isTalker ? talker! : looks[(i + ri * 3) % looks.length];
            const k = clamp(sleep * 3 - ri * 0.6 - rnd(ri, i) * 0.6);
            const asleep = !(isHero && heroAwake) && k > 0.5;
            const pose: Pose = { ...standAt(x, row.y + 40 * row.s, row.s), legL: { a: 80, b: -85 }, legR: { a: 70, b: -80 }, armL: { a: 20, b: -40 }, armR: isTalker && !asleep ? { a: 60 + Math.sin(t / 3) * 30, b: -70 } : { a: 20, b: -40 }, expr: asleep ? 'tired' : isTalker ? 'happy' : isHero ? (talk > 0 ? 'tired' : 'neutral') : 'neutral', blink: asleep ? 1 : 0, headTilt: asleep ? 20 + Math.sin(t / 16 + i) * 2 : Math.sin(t / 20 + i) * 2, look: isHero ? -0.5 : 0 } as Pose;
            return (
              <g key={i}>
                <P look={L} pose={pose} shadow={0} rim="soft" />
                {asleep ? (() => { const hx = x + 50 * row.s, hy = row.y - 200 * row.s; return [0, 1].map((j) => { const ph = ((t + j * 20 + i * 9) % 40) / 40; return <text key={j} x={hx + ph * 50 * row.s} y={hy - ph * 110 * row.s} fontFamily={FONT.title} fontWeight={800} fontSize={(30 + j * 10) * row.s} fill="#E8E2FF" stroke="#2A2630" strokeWidth={4} paintOrder="stroke" opacity={Math.min(1, ph * 4) * (1 - ph)}>Z</text>; }); })() : null}
              </g>
            );
          })}
          <rect x={-200} y={row.y + 30 * row.s} width={2320} height={140 * row.s} fill="#7A2A3A" />
          <rect x={-200} y={row.y + 30 * row.s} width={2320} height={14 * row.s} fill="#9A3A4A" />
        </g>
      ))}
      <rect x={-200} y={-200} width={2320} height={1480} fill="#4A6AD6" opacity={0.12 + 0.04 * Math.sin(t / 7)} />
      <Glow x={960} y={-100} r={1200} o={0.25} />
    </g>
  );
};

// ======================================================================= the building site below the office
export const SITE = makeRoom({ x: 960, y: 430 }, { x0: 360, x1: 1560, y0: 120, y1: 600 }, 3.4);
/** A building site seen from across the road: a hoarding, a crane against the morning sky, scaffolding, a pile of sand
 *  at the middle (u 0.5, w 0.4), cones, a cement mixer, a jackhammer. `drill` 0..1 shakes dust off the jackhammer. */
export const Site: React.FC<{ t: number; id: string; v?: string }> = ({ t, id, v }) => {
  const r = SITE;
  const quiet = v === 'quiet';
  return (
    <g>
      <defs><linearGradient id={`${id}sk`} x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#8FCBF0" /><stop offset="100%" stopColor="#FFF0D0" /></linearGradient></defs>
      <rect x={-600} y={-600} width={3120} height={2280} fill={`url(#${id}sk)`} />
      <circle cx={1500} cy={200} r={70} fill="#FFE9A8" /><Glow x={1500} y={200} r={360} o={0.5} />
      {/* city behind and a crane */}
      {Array.from({ length: 9 }).map((_, i) => <rect key={i} x={200 + i * 180} y={260 - rnd(5, i) * 160} width={160} height={400} fill={['#C9D8E4', '#A9BED0', '#B8C8D8'][i % 3]} />)}
      <path d="M 520 520 L 520 60 L 1240 60 M 520 60 L 460 60 M 520 130 L 1240 60" stroke="#E2A93B" strokeWidth={16} fill="none" />
      <path d={`M ${1100 + Math.sin(t / 30) * 20} 60 L ${1100 + Math.sin(t / 30) * 20} 260`} stroke="#3A3F4E" strokeWidth={4} />
      <rect x={1070 + Math.sin(t / 30) * 20} y={260} width={60} height={30} fill="#5A7BC4" stroke="#2A2630" strokeWidth={3} />
      {/* ground */}
      <polygon points={r.Q([[-0.6, 1, 0], [1.6, 1, 0], [1.6, 1, 1.2], [-0.6, 1, 1.2]])} fill="#C9B48A" />
      {/* scaffolding on a half-built wall at the back */}
      <polygon points={r.Q([[0.1, 0.2, 0], [0.9, 0.2, 0], [0.9, 1, 0], [0.1, 1, 0]])} fill="#D8C2A8" stroke="#2A2630" strokeWidth={4} />
      {Array.from({ length: 8 }).map((_, i) => <polygon key={i} points={r.Q([[0.1, 0.2 + i * 0.1, 0], [0.9, 0.2 + i * 0.1, 0], [0.9, 0.22 + i * 0.1, 0], [0.1, 0.22 + i * 0.1, 0]])} fill="#B9A288" />)}
      {[0.1, 0.3, 0.5, 0.7, 0.9].map((u, i) => { const a = r.P(u, 0.15, 0.04), b = r.P(u, 1, 0.04); return <path key={i} d={`M ${a.x} ${a.y} L ${b.x} ${b.y}`} stroke="#6E7884" strokeWidth={8} />; })}
      {[0.35, 0.65].map((vv, i) => { const a = r.P(0.08, vv, 0.04), b = r.P(0.92, vv, 0.04); return <path key={i} d={`M ${a.x} ${a.y} L ${b.x} ${b.y}`} stroke="#6E7884" strokeWidth={8} />; })}
      {/* the sand pile */}
      {(() => { const a = r.P(0.3, 1, 0.42), b = r.P(0.7, 1, 0.42), c = r.P(0.5, 0.78, 0.42); return <g><ellipse cx={(a.x + b.x) / 2} cy={a.y + 6} rx={(b.x - a.x) * 0.55} ry={24} fill="#000" opacity={0.15} /><path d={`M ${a.x} ${a.y} Q ${c.x - 80} ${c.y} ${c.x} ${c.y} Q ${c.x + 80} ${c.y} ${b.x} ${b.y} Z`} fill="#E8C98A" stroke="#2A2630" strokeWidth={4} /></g>; })()}
      {/* a cement mixer and cones */}
      {(() => { const p = r.P(0.88, 1, 0.3), k = r.s(0.3); return <g><ellipse cx={p.x} cy={p.y} rx={90 * k} ry={14 * k} fill="#000" opacity={0.15} /><ellipse cx={p.x} cy={p.y - 110 * k} rx={80 * k} ry={70 * k} fill="#E05A5A" stroke="#2A2630" strokeWidth={4} transform={`rotate(${quiet ? -20 : -20 + t * 6} ${p.x} ${p.y - 110 * k})`} /><rect x={p.x - 60 * k} y={p.y - 50 * k} width={120 * k} height={50 * k} fill="#6E7884" stroke="#2A2630" strokeWidth={3} /></g>; })()}
      {[0.08, 0.16, 0.92].map((u, i) => { const p = r.P(u, 1, 0.75), k = r.s(0.75); return <g key={i}><path d={`M ${p.x - 30 * k} ${p.y} L ${p.x} ${p.y - 80 * k} L ${p.x + 30 * k} ${p.y} Z`} fill="#FF8A3D" stroke="#2A2630" strokeWidth={3} /><rect x={p.x - 18 * k} y={p.y - 50 * k} width={36 * k} height={10 * k} fill="#F4F1EA" /></g>; })}
      {/* the hoarding in front */}
      <polygon points={r.Q([[-0.4, 0.86, 1.05], [1.4, 0.86, 1.05], [1.4, 1, 1.05], [-0.4, 1, 1.05]])} fill="#F2C12E" stroke="#2A2630" strokeWidth={4} />
      {Array.from({ length: 12 }).map((_, i) => <polygon key={i} points={r.Q([[-0.4 + i * 0.15, 0.86, 1.05], [-0.33 + i * 0.15, 0.86, 1.05], [-0.38 + i * 0.15, 1, 1.05], [-0.45 + i * 0.15, 1, 1.05]])} fill="#2A2630" />)}
    </g>
  );
};
/** A jackhammer in a builder's hands (drawn at the hands); `on` shakes it and throws dust. */
export const Jackhammer: React.FC<{ x: number; y: number; s: number; t: number; on: number }> = ({ x, y, s, t, on }) => {
  const j = on ? Math.sin(t * 3.1) * 5 * s : 0;
  return (
    <g transform={`translate(${x + j} ${y})`}>
      <rect x={-50 * s} y={-10 * s} width={100 * s} height={18 * s} rx={8 * s} fill="#2A2630" />
      <rect x={-22 * s} y={0} width={44 * s} height={150 * s} rx={8 * s} fill="#E05A5A" stroke="#2A2630" strokeWidth={4} />
      <rect x={-6 * s} y={150 * s} width={12 * s} height={70 * s} fill="#6E7884" />
      {on ? Array.from({ length: 6 }).map((_, i) => { const ph = ((t * 2 + i * 7) % 20) / 20; return <circle key={i} cx={(i % 2 ? 1 : -1) * ph * 90 * s} cy={220 * s - ph * 60 * s} r={(10 + ph * 18) * s} fill="#E8D8B8" opacity={0.7 * (1 - ph)} />; }) : null}
    </g>
  );
};

// ======================================================================= the yard and the dog at 3 am
/** The neighbour's yard at night under the moon: a fence, a kennel, a washing line, the hero's lit window at the left. */
export const Yard: React.FC<{ t: number; v?: string }> = ({ t, v }) => (
  <g>
    <rect x={-200} y={-200} width={2320} height={1480} fill="#141A33" />
    <circle cx={1500} cy={180} r={80} fill="#F4F1EA" /><Glow x={1500} y={180} r={320} o={0.35} />
    {Array.from({ length: 30 }).map((_, i) => <circle key={i} cx={rnd(20, i) * 1920} cy={rnd(21, i) * 400} r={2} fill="#FFFFFF" opacity={0.4 + 0.4 * Math.sin(t / 9 + i)} />)}
    <rect x={-200} y={560} width={2320} height={800} fill="#2E4A3A" />
    {Array.from({ length: 22 }).map((_, i) => <rect key={i} x={-180 + i * 100} y={420} width={84} height={200} rx={8} fill="#6A5A4A" stroke="#2A2630" strokeWidth={4} />)}
    <rect x={-200} y={470} width={2320} height={20} fill="#5A4A3A" />
    {/* the house wall and the hero's window */}
    <rect x={-200} y={-200} width={520} height={900} fill="#3A3F55" />
    <rect x={60} y={160} width={220} height={260} fill={v === 'open' ? '#FFD27A' : '#E8C27A'} stroke="#121019" strokeWidth={8} />
    <Glow x={170} y={290} r={260} o={0.5} />
    {/* the kennel */}
    <g transform="translate(1180 760)">
      <ellipse cx={0} cy={20} rx={190} ry={26} fill="#000" opacity={0.3} />
      <path d="M -160 20 L -160 -140 L 0 -250 L 160 -140 L 160 20 Z" fill="#B5533C" stroke="#121019" strokeWidth={8} />
      <path d="M -60 20 L -60 -70 Q 0 -130 60 -70 L 60 20 Z" fill="#14121A" />
    </g>
    <path d="M 500 260 Q 1000 320 1700 250" stroke="#B9C6CE" strokeWidth={4} fill="none" />
    {[700, 900, 1300].map((x, i) => <rect key={i} x={x} y={280 + i * 6} width={90} height={110} fill={['#E07A5F', '#5A7BC4', '#F4F1EA'][i]} transform={`rotate(${Math.sin(t / 20 + i) * 4} ${x + 45} ${290 + i * 6})`} />)}
    <rect x={-200} y={-200} width={2320} height={1480} fill="#141A33" opacity={0.18} />
  </g>
);
/** A scruffy dog: `bark` 0..1 opens its mouth and lifts its head, `sleep` 0..1 lays it down with its eyes shut. */
export const Dog: React.FC<{ x: number; y: number; s?: number; t: number; bark?: number; sleep?: number }> = ({ x, y, s = 1, t, bark = 0, sleep = 0 }) => {
  const b = bark > 0 ? Math.abs(Math.sin(t / 2.2)) * bark : 0;
  const lay = easeOut(sleep);
  const tail = sleep > 0.5 ? Math.sin(t / 25) * 4 : Math.sin(t / 2.5) * 25;
  return (
    <g transform={`translate(${x} ${y}) scale(${s})`}>
      <ellipse cx={0} cy={10} rx={150} ry={20} fill="#000" opacity={0.25} />
      <g transform={`translate(0 ${lay * 50}) scale(1 ${1 - lay * 0.35})`}>
        {[-80, -40, 50, 90].map((lx, i) => <rect key={i} x={lx - 12} y={-60} width={24} height={70 * (1 - lay * 0.6)} rx={10} fill="#C9A06A" stroke="#121019" strokeWidth={6} />)}
        <path d={`M 110 -90 Q ${150 + tail} -150 ${170 + tail} -130`} stroke="#C9A06A" strokeWidth={20} strokeLinecap="round" fill="none" />
        <ellipse cx={0} cy={-90} rx={130} ry={60} fill="#C9A06A" stroke="#121019" strokeWidth={7} />
        <ellipse cx={20} cy={-80} rx={60} ry={30} fill="#E2C08A" />
      </g>
      <g transform={`translate(${-130} ${-150 + lay * 110 - b * 20}) rotate(${-b * 18 + lay * 20})`}>
        <ellipse cx={0} cy={0} rx={70} ry={60} fill="#C9A06A" stroke="#121019" strokeWidth={7} />
        <ellipse cx={-56} cy={14} rx={36} ry={26 + b * 6} fill="#E2C08A" stroke="#121019" strokeWidth={6} />
        <circle cx={-84} cy={4} r={11} fill="#121019" />
        <path d="M 30 -40 Q 60 -10 40 40" fill="#8A5A3E" stroke="#121019" strokeWidth={6} />
        {lay > 0.5 ? <path d="M -30 -14 Q -18 -6 -6 -14" stroke="#121019" strokeWidth={6} fill="none" strokeLinecap="round" /> : <circle cx={-18} cy={-14} r={9} fill="#121019" />}
        {b > 0.2 ? <ellipse cx={-62} cy={38} rx={22} ry={16 * b} fill="#4A1624" stroke="#121019" strokeWidth={5} /> : null}
      </g>
      {b > 0.4 ? [0, 1, 2].map((i) => <path key={i} d={`M ${-230 - i * 26} ${-180 + i * 30} l -40 ${-20 + i * 20}`} stroke="#F4F1EA" strokeWidth={8} strokeLinecap="round" opacity={b} />) : null}
    </g>
  );
};

/** A bus stop at night: the pole, the sign with LAST BUS 00:00 and a little shelter; a prop at (x, y) scale s. */
export const BusStop: React.FC<{ x: number; y: number; s?: number; t: number }> = ({ x, y, s = 1, t }) => (
  <g transform={`translate(${x} ${y}) scale(${s})`}>
    <ellipse cx={0} cy={6} rx={140} ry={18} fill="#000" opacity={0.25} />
    <rect x={-8} y={-420} width={16} height={420} fill="#3A3F4E" />
    <circle cx={0} cy={-440} r={60} fill="#E8B23A" stroke="#121019" strokeWidth={8} />
    <text x={0} y={-428} textAnchor="middle" fontFamily={FONT.title} fontWeight={800} fontSize={40} fill="#121019">BUS</text>
    <rect x={-110} y={-350} width={220} height={110} rx={10} fill="#121019" />
    <text x={0} y={-305} textAnchor="middle" fontFamily={FONT.ui} fontSize={30} fill="#FF8A3D">BUS STOP</text>
    <text x={0} y={-262} textAnchor="middle" fontFamily={FONT.ui} fontSize={40} fill="#FF8A3D" opacity={0.7 + 0.3 * Math.sin(t / 4)}>00:00</text>
    <Glow x={0} y={-300} r={180} o={0.35} />
  </g>
);

export { FloorShadow, easeIn };
