import React from 'react';
import {
  Pose, Look, Room, makeRoom, Box, clamp, lerp, rnd, easeOut, backOut, inkLook, kidLook, joints, toWorld, standAt,
  Glow, FloorShadow, FONT, Crowd, CrowdRow, Sparkle,
} from '../../engine';
import { BrightShell, feetAt, hipOf, rowAt } from '../../engine';
import { HERO, P, Cloud, Sun, Plant, Desk, Panel, City } from './parts';

// mood-swipe-long: the cast beyond the office, the weather over a head, and the new places of the long episode
// (lift, rooftop, phone, bus and train, street, cafe, hall, home, Bea's room). Each set is a one-point room from the
// room kit in the bright-life palette; every shot sits in the template's calm Move.

// ======================================================================= more cast
export const BEA_K = 0.68; // Bea is eight: about two thirds of an adult
export const BEA = inkLook({ jacket: '#F2B53C', hairdo: 'buns', hair: '#3A2620', strings: '#E07A5F', leg: '#5A7BC4' });
export const CRANE: Look = { ...inkLook({ jacket: '#8A9099', extra: 'suit', hairdo: 'bob', hair: '#2A2630', leg: '#5E646E' }), accent: '#5E646E' };
export const ORTIZ = inkLook({ jacket: '#B5533C', hairdo: 'bob', hair: '#B9C6CE', leg: '#4A4E5E' });
export const FRIEND = inkLook({ jacket: '#3E7CC4', hairdo: 'tuft', hair: '#211F2A', leg: '#34384A' });
export const COP = inkLook({ jacket: '#2E4A7A', hat: 'cap', hatC: '#1E2E4E', leg: '#1E2E4E', strings: '#F2B53C' });
export const DRIVER = inkLook({ jacket: '#4A63A8', hat: 'cap', hatC: '#2E3448', leg: '#2E3448' });
export const BARISTA = inkLook({ jacket: '#4E8E5A', hat: 'beanie', hatC: '#2E5A3A', leg: '#34384A' });
export const BANKER = inkLook({ jacket: '#C94F7C', hairdo: 'puff', hair: '#2A1C18', leg: '#34384A' });
export const NURSE = inkLook({ jacket: '#5AB0D6', hairdo: 'buns', hair: '#2A1C18', leg: '#5AB0D6' });
export const DOCTOR = inkLook({ jacket: '#F4F1EA', hairdo: 'flat', hair: '#6A4A30', leg: '#4A4E5E', strings: '#5AB0D6' });
export const GROOM: Look = { ...inkLook({ jacket: '#2A2E3A', extra: 'suit', hairdo: 'tuft', hair: '#211F2A' }), accent: '#E07A5F' };
export const BRIDE = inkLook({ jacket: '#FBFCFD', hairdo: 'bob', hair: '#6A4A30', leg: '#FBFCFD', strings: '#FBFCFD' });

export const headOf = (p: Pose) => toWorld(p, joints(p).head);
export const handR = (p: Pose) => toWorld(p, joints(p).armR.end);
export const handL = (p: Pose) => toWorld(p, joints(p).armL.end);
export const breathe = (t: number, seed = 0) => Math.sin(t / 12 + seed) * 3.5 + Math.sin(t / 31 + 2 * seed) * 1.5;

// ======================================================================= weather over a head
export type WxKind = 'rain' | 'storm' | 'fog' | 'rainbow' | 'sun' | 'puff' | 'none';
/** The weather that floats over a person: a rain cloud, a storm, a fog, a rainbow, a sun or a small grey puff.
 *  Sized from the person's scale; `k` 0..1 grows it in (or out). */
export const Wx: React.FC<{ p: Pose; kind: WxKind; t: number; k?: number; seed?: number; dy?: number }> = ({ p, kind, t, k = 1, seed = 1, dy = 0 }) => {
  if (kind === 'none' || k <= 0) return null;
  const h = headOf(p);
  const s = p.scale;
  const y = h.y - 175 * s + dy;
  if (kind === 'sun') return <Sun x={h.x} y={y + 30 * s} s={0.9 * s * k} t={t} t0={0} pop={1} />;
  if (kind === 'rainbow') {
    return (
      <g transform={`translate(${h.x} ${y + 60 * s}) scale(${s * k})`} opacity={0.95}>
        {['#E05A5A', '#F2A03C', '#F2D33C', '#5AB86A', '#5A8AD6', '#8A5CC4'].map((c, i) => (
          <path key={i} d={`M ${-120 + i * 12} 0 A ${120 - i * 12} ${110 - i * 12} 0 0 1 ${120 - i * 12} 0`} stroke={c} strokeWidth={12} fill="none" />
        ))}
        <Sparkle x={-90} y={-40} t={t} s={0.5} />
      </g>
    );
  }
  if (kind === 'fog') {
    return (
      <g opacity={0.85 * k}>
        {[0, 1, 2].map((i) => (
          <ellipse key={i} cx={h.x + Math.sin(t / 20 + i * 2) * 20 * s + (i - 1) * 50 * s} cy={y + 50 * s + i * 18 * s} rx={90 * s} ry={24 * s} fill="#9AA6B2" stroke="#4A4E5E" strokeWidth={3 * s} />
        ))}
      </g>
    );
  }
  const big = kind === 'puff' ? 0.55 : 1.45;
  return <Cloud x={h.x} y={y} s={big * s * k} t={t} kind={kind === 'storm' ? 'storm' : 'rain'} rain={kind === 'puff' ? 0 : 0.8} bolt={kind === 'storm' && (t + seed * 13) % 40 < 3 ? 1 : 0} seed={seed} face />;
};
/** A person and their weather. */
export const Fig: React.FC<{ look: Look; p: Pose; wx?: WxKind; t: number; k?: number; seed?: number; rim?: string }> = ({ look, p, wx = 'none', t, k = 1, seed = 1, rim }) => (
  <g>
    <P look={look} pose={p} rim={rim} />
    <Wx p={p} kind={wx} t={t} k={k} seed={seed} />
  </g>
);

/** Twelve clouds stacked on a head (or fewer): n clouds, scale s, from the head up; `sag` squashes them flat. */
export const Stack: React.FC<{ p: Pose; n: number; t: number; s?: number; sag?: number; drop?: number; seed?: number; rain?: number }> = ({ p, n, t, s = 0.55, sag = 0, drop = 0, seed = 50, rain = 0 }) => {
  const h = headOf(p);
  const step = 64 * (s / 0.55) * (1 - sag * 0.45);
  return (
    <g>
      {Array.from({ length: n }).map((_, i) => {
        const sway = Math.sin(t / 10 + i * 0.5) * 3 * i * (s / 0.55);
        const y = h.y - 90 * (s / 0.55) - i * step - (i === n - 1 ? drop : 0);
        return (
          <g key={i} transform={`translate(0 0) scale(1 1)`}>
            <Cloud x={h.x + sway + (i % 2 ? 22 : -22) * (s / 0.55)} y={y} s={s} t={t} kind={i % 4 === 1 ? 'storm' : 'rain'} rain={i === 0 ? rain : 0} seed={seed + i} face={i === 0} />
          </g>
        );
      })}
    </g>
  );
};

// ======================================================================= the lift
export const LIFT = makeRoom({ x: 960, y: 520 }, { x0: 640, x1: 1280, y0: 200, y1: 840 }, 2.4);
/** The office lift from the doors: brushed steel walls, a handrail, a mirror, the button panel on the right wall,
 *  a light panel in the ceiling. `n` clouds squashed against the ceiling are drawn by the shot. */
export const Lift: React.FC<{ t: number; id?: string; floor?: string; up?: number; down?: number }> = ({ t, id = 'lf', floor = '6', up = 0, down = 0 }) => {
  const r = LIFT;
  const { Q, P: PP, back: B } = r;
  return (
    <g>
      <rect x={-1500} y={-1500} width={5000} height={4000} fill="#9AA3AE" />
      <polygon points={Q([[0, 0, 0], [1, 0, 0], [1, 0, 1.2], [0, 0, 1.2]])} fill="#E9EDF0" />
      <polygon points={Q([[0, 0, 0], [0, 0, 1.2], [0, 1, 1.2], [0, 1, 0]])} fill="#B9C2CA" />
      <polygon points={Q([[1, 0, 0], [1, 0, 1.2], [1, 1, 1.2], [1, 1, 0]])} fill="#AEB7C0" />
      <polygon points={Q([[0, 1, 0], [1, 1, 0], [1, 1, 1.2], [0, 1, 1.2]])} fill="#7E8894" />
      {Array.from({ length: 6 }).map((_, i) => { const a = PP(i / 6, 1, 0), b = PP(i / 6, 1, 1.2); return <path key={i} d={`M ${a.x} ${a.y} L ${b.x} ${b.y}`} stroke="#6E7884" strokeWidth={2} />; })}
      <rect x={B.x0} y={B.y0} width={B.x1 - B.x0} height={B.y1 - B.y0} fill="#C9D2DA" />
      {/* the mirror on the back wall and the handrail */}
      <rect x={B.x0 + 60} y={B.y0 + 70} width={B.x1 - B.x0 - 120} height={300} rx={6} fill="#DDE6EE" stroke="#8A939E" strokeWidth={5} />
      <polygon points={`${B.x0 + 120},${B.y0 + 70} ${B.x0 + 200},${B.y0 + 70} ${B.x0 + 110},${B.y0 + 370} ${B.x0 + 60},${B.y0 + 370}`} fill="#FFFFFF" opacity={0.35} />
      <rect x={B.x0 + 20} y={B.y0 + 440} width={B.x1 - B.x0 - 40} height={14} rx={7} fill="#E9EDF0" stroke="#6E7884" strokeWidth={3} />
      {[0.15, 0.85].map((v, i) => <polygon key={i} points={r.Q([[0, 0.12 + v * 0.0, 0.1 + v * 0.7], [0, 0.12, 0.1 + v * 0.7 + 0.05], [0, 0.96, 0.1 + v * 0.7 + 0.05], [0, 0.96, 0.1 + v * 0.7]])} fill="#A3ACB5" opacity={0.5} />)}
      {/* the light panel in the ceiling */}
      <polygon points={Q([[0.2, 0, 0.2], [0.8, 0, 0.2], [0.8, 0, 0.8], [0.2, 0, 0.8]])} fill="#FFFBEA" />
      <Glow x={960} y={300} r={420} o={0.3} />
      {/* the button panel and the floor display on the right wall */}
      <polygon points={Q([[1, 0.3, 0.55], [1, 0.3, 0.8], [1, 0.7, 0.8], [1, 0.7, 0.55]])} fill="#5E646E" stroke="#2A2630" strokeWidth={4} />
      {(() => {
        const u = PP(1, 0.42, 0.67), d = PP(1, 0.55, 0.67), disp = PP(1, 0.2, 0.67);
        const k = r.s(0.67);
        return (
          <g>
            <rect x={disp.x - 50 * k} y={disp.y - 26 * k} width={100 * k} height={52 * k} rx={6} fill="#14151A" />
            <text x={disp.x} y={disp.y + 14 * k} textAnchor="middle" fontFamily={FONT.ui} fontSize={36 * k} fill="#FF8A3D">{floor}</text>
            <circle cx={u.x} cy={u.y} r={24 * k} fill={up > 0 ? '#FFE27A' : '#C9D2DA'} stroke="#2A2630" strokeWidth={3} />
            <path d={`M ${u.x - 10 * k} ${u.y + 6 * k} L ${u.x} ${u.y - 8 * k} L ${u.x + 10 * k} ${u.y + 6 * k}`} stroke="#2A2630" strokeWidth={4} fill="none" />
            <circle cx={d.x} cy={d.y} r={24 * k} fill={down > 0 ? '#FFE27A' : '#C9D2DA'} stroke="#2A2630" strokeWidth={3} />
            <path d={`M ${d.x - 10 * k} ${d.y - 6 * k} L ${d.x} ${d.y + 8 * k} L ${d.x + 10 * k} ${d.y - 6 * k}`} stroke="#2A2630" strokeWidth={4} fill="none" />
            {up > 0 ? <Glow x={u.x} y={u.y} r={90 * k} o={0.5 * up} /> : null}
            {down > 0 ? <Glow x={d.x} y={d.y} r={90 * k} o={0.5 * down} /> : null}
          </g>
        );
      })()}
    </g>
  );
};
/** A lift button seen big (macro): `dir` up or down, lit by `on` 0..1, a finger at `press` 0..1. */
export const LiftButton: React.FC<{ t: number; dir: 'up' | 'down'; on: number; press?: number; hover?: number; label?: string }> = ({ t, dir, on, press = -1, hover = -1, label }) => (
  <g>
    <rect x={-200} y={-200} width={2320} height={1480} fill="#8A939E" />
    {Array.from({ length: 14 }).map((_, i) => <rect key={i} x={-200} y={-200 + i * 110} width={2320} height={3} fill="#9AA3AE" />)}
    <rect x={660} y={140} width={600} height={800} rx={30} fill="#5E646E" stroke="#2A2630" strokeWidth={8} />
    {(['up', 'down'] as const).map((d, i) => {
      const cy = 380 + i * 320;
      const lit = d === dir ? on : 0;
      return (
        <g key={d}>
          {lit > 0 ? <circle cx={960} cy={cy} r={200} fill="#FFE27A" opacity={0.25 * lit * (0.8 + 0.2 * Math.sin(t / 4))} /> : null}
          <circle cx={960} cy={cy} r={120} fill={lit > 0 ? '#FFE27A' : '#C9D2DA'} stroke="#2A2630" strokeWidth={8} />
          <path d={d === 'up' ? `M 900 ${cy + 30} L 960 ${cy - 40} L 1020 ${cy + 30}` : `M 900 ${cy - 30} L 960 ${cy + 40} L 1020 ${cy - 30}`} stroke="#2A2630" strokeWidth={16} fill="none" strokeLinecap="round" strokeLinejoin="round" />
        </g>
      );
    })}
    {label ? <text x={960} y={210} textAnchor="middle" fontFamily={FONT.ui} fontSize={48} fill="#FF8A3D">{label}</text> : null}
    {press >= 0 || hover >= 0 ? (() => {
      const ty = dir === 'up' ? 380 : 700;
      const y = hover >= 0 ? lerp(ty + 300, 540, hover) + Math.sin(t / 3) * 20 : lerp(ty + 260, ty + 40, press);
      return (
        <g transform={`translate(1060 ${y}) rotate(-20)`}>
          <path d="M 0 0 L 0 700" stroke="#121019" strokeWidth={156} strokeLinecap="round" />
          <path d="M 0 0 L 0 700" stroke={HERO.jacket} strokeWidth={136} strokeLinecap="round" />
          <ellipse cx={0} cy={-10} rx={80} ry={70} fill={HERO.hand} stroke="#121019" strokeWidth={9} />
          <rect x={-18} y={-140} width={36} height={110} rx={18} fill={HERO.hand} stroke="#121019" strokeWidth={8} />
        </g>
      );
    })() : null}
  </g>
);

// ======================================================================= the phone screen
/** A phone held big in the frame: the screen shows a caller picture or a chat. `msgs` pop in at their frames. */
export const Phone: React.FC<{ t: number; buzz?: boolean; caller?: boolean; msgs?: [string, number, boolean?][]; typing?: number; pile?: number; tilt?: number; bg?: string; name?: string }> = ({
  t, buzz = false, caller = false, msgs = [], typing = -1, pile = 0, tilt = -6, bg = '#C9D2DA', name = 'Bea',
}) => {
  const bz = buzz ? Math.sin(t * 2.4) * 6 : 0;
  return (
    <g>
      <rect x={-200} y={-200} width={2320} height={1480} fill={bg} />
      <Glow x={960} y={540} r={700} o={0.25} />
      <g transform={`translate(${960 + bz} 560) rotate(${tilt + bz * 0.3})`}>
        <rect x={-270} y={-470} width={540} height={940} rx={60} fill="#1A1A22" />
        <rect x={-246} y={-440} width={492} height={880} rx={42} fill="#F4F1EA" />
        <rect x={-60} y={-430} width={120} height={22} rx={11} fill="#1A1A22" />
        {caller ? (
          <g>
            <circle cx={0} cy={-120} r={130} fill="#FFE27A" />
            <g transform="translate(0 -120) scale(0.9)">
              <circle r={62} fill="#211F2A" />
              {name === 'Bea' ? <g><circle cx={-46} cy={-52} r={24} fill="#3A2620" /><circle cx={46} cy={-52} r={24} fill="#3A2620" /></g> : <path d="M -62 -10 Q -60 -76 0 -76 Q 60 -76 62 -10 L 50 -30 Q 0 -60 -50 -30 Z" fill="#5A3226" />}
              <ellipse cx={-20} cy={-6} rx={12} ry={14} fill="#FFFFFF" /><ellipse cx={20} cy={-6} rx={12} ry={14} fill="#FFFFFF" />
              <circle cx={-18} cy={-4} r={6} fill="#121019" /><circle cx={22} cy={-4} r={6} fill="#121019" />
              <path d="M -18 24 Q 0 38 18 24" stroke="#F6EFE3" strokeWidth={5} fill="none" strokeLinecap="round" />
            </g>
            <text x={0} y={90} textAnchor="middle" fontFamily={FONT.title} fontWeight={800} fontSize={64} fill="#2A2630">{name}</text>
            {buzz ? [0, 1, 2].map((i) => <circle key={i} cx={0} cy={-120} r={150 + ((t * 3 + i * 20) % 60)} fill="none" stroke="#F2B53C" strokeWidth={4} opacity={1 - ((t * 3 + i * 20) % 60) / 60} />) : null}
          </g>
        ) : null}
        {msgs.map(([text, at, mine], i) => {
          const k = backOut(clamp((t - at) / 8));
          if (k <= 0) return null;
          const y = -300 + i * 150;
          return (
            <g key={i} transform={`translate(${mine ? 60 : -40} ${y}) scale(${k})`}>
              <rect x={-170} y={-50} width={340} height={100} rx={40} fill={mine ? '#5A8AD6' : '#FFFFFF'} stroke="#C6BFAE" strokeWidth={3} />
              {text === 'CLOUD' ? <Cloud x={0} y={0} s={0.3} t={t} kind="rain" rain={0.6} seed={9} face /> : <text x={0} y={14} textAnchor="middle" fontFamily={FONT.title} fontWeight={700} fontSize={text.length > 16 ? 32 : 40} fill={mine ? '#FFFFFF' : '#2A2630'}>{text}</text>}
            </g>
          );
        })}
        {typing >= 0 ? (
          <g transform="translate(-60 300)">
            <rect x={-90} y={-40} width={180} height={80} rx={36} fill="#FFFFFF" stroke="#C6BFAE" strokeWidth={3} />
            {[0, 1, 2].map((i) => <circle key={i} cx={-40 + i * 40} cy={0} r={12} fill="#9AA3AE" transform={`translate(0 ${-8 * Math.max(0, Math.sin((t - i * 4) / 3))})`} />)}
          </g>
        ) : null}
        {pile > 0
          ? Array.from({ length: Math.floor(pile) }).map((_, i) => (
              <g key={i} transform={`translate(0 ${-340 + i * 96})`}>
                <rect x={-220} y={-38} width={440} height={76} rx={16} fill="#FFFFFF" stroke="#C6BFAE" strokeWidth={3} />
                <circle cx={-170} cy={0} r={22} fill={['#E07A5F', '#5A7BC4', '#4CAF6A', '#F2B53C'][i % 4]} />
                <rect x={-130} y={-14} width={220} height={12} rx={6} fill="#9AA3AE" />
                <rect x={-130} y={8} width={150} height={10} rx={5} fill="#C9D2DA" />
                <circle cx={190} cy={0} r={14} fill="#E05A5A" />
              </g>
            ))
          : null}
      </g>
    </g>
  );
};

// ======================================================================= the rooftop at dusk
/** The office roof at dusk: a warm sky, the city round it, a parapet, string lights, a little stage, the roof door
 *  on the left. Crowd rows are drawn by the shot with ROOF rows. */
export const ROOF = makeRoom({ x: 960, y: 430 }, { x0: 300, x1: 1620, y0: 120, y1: 560 }, 3.2);
export const Rooftop: React.FC<{ t: number; id?: string; across?: boolean }> = ({ t, id = 'rt', across = false }) => {
  const r = ROOF;
  const { Q, P: PP } = r;
  return (
    <g>
      <defs>
        <linearGradient id={`${id}sky`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#5A6EA8" />
          <stop offset="55%" stopColor="#F2A07A" />
          <stop offset="100%" stopColor="#FFD9A0" />
        </linearGradient>
      </defs>
      <rect x={-400} y={-400} width={2720} height={1880} fill={`url(#${id}sky)`} />
      <circle cx={1400} cy={470} r={70} fill="#FFE9B0" opacity={0.9} />
      <Glow x={1400} y={470} r={400} o={0.5} />
      {Array.from({ length: 22 }).map((_, i) => {
        const bw = 90 + rnd(3, i) * 80, bh = 120 + rnd(4, i) * 260, bx = -300 + i * 120;
        return (
          <g key={i}>
            <rect x={bx} y={560 - bh} width={bw} height={bh + 40} fill={i % 2 ? '#6A6488' : '#7A7298'} />
            {Array.from({ length: Math.floor(bh / 40) }).map((_, k) => <rect key={k} x={bx + 12} y={570 - bh + k * 40} width={bw - 24} height={8} fill="#FFE2A0" opacity={rnd(i, k) > 0.5 ? 0.8 : 0.15} />)}
          </g>
        );
      })}
      {across ? null : (
        <g>
          <polygon points={Q([[-1, 1, 0], [2, 1, 0], [2, 1, 1.4], [-1, 1, 1.4]])} fill="#B9AFA4" />
          {Array.from({ length: 10 }).map((_, i) => { const a = PP(-1 + i * 0.33, 1, 0), b = PP(-1 + i * 0.33, 1, 1.4); return <path key={i} d={`M ${a.x} ${a.y} L ${b.x} ${b.y}`} stroke="#A39A90" strokeWidth={3} />; })}
          <Box r={r} u={[-1, 2]} v={[0.86, 1]} w={[0, 0.02]} front="#CFC6BA" top="#DED6CB" />
          {/* the stage at the back, a banner of lights */}
          <Box r={r} u={[0.3, 0.7]} v={[0.88, 1]} w={[0.04, 0.16]} front="#5E4A6E" top="#7A6290" />
          <rect x={PP(0.32, 0.4, 0.05).x} y={PP(0.32, 0.4, 0.05).y} width={PP(0.68, 0.4, 0.05).x - PP(0.32, 0.4, 0.05).x} height={60} fill="#F4F1EA" stroke="#2A2630" strokeWidth={4} />
          {/* the roof door on the left, a lit doorway */}
          <polygon points={Q([[0, 0.3, 0.2], [0, 0.3, 0.42], [0, 1, 0.42], [0, 1, 0.2]])} fill="#8A8278" />
          <polygon points={Q([[0, 0.45, 0.25], [0, 0.45, 0.37], [0, 1, 0.37], [0, 1, 0.25]])} fill="#FFE9B0" />
          {[0, 1, 2, 3].map((k) => {
            const pts: string[] = [];
            for (let i = 0; i <= 20; i++) { const u = i / 20; const a = PP(lerp(-0.2, 1.2, u), 0.25 + 0.08 * Math.sin(u * Math.PI), 0.2 + k * 0.25); pts.push(`${a.x},${a.y}`); }
            return (
              <g key={k}>
                <polyline points={pts.join(' ')} stroke="#2A2630" strokeWidth={2} fill="none" />
                {pts.filter((_, i) => i % 2 === 0).map((pt, i) => { const [x, y] = pt.split(',').map(Number); return <circle key={i} cx={x} cy={y + 8} r={6 + k * 2} fill="#FFE27A" opacity={0.6 + 0.4 * Math.sin(t / 5 + i + k)} />; })}
              </g>
            );
          })}
        </g>
      )}
      <rect x={-400} y={-400} width={2720} height={1880} fill="#FF9A4A" opacity={0.06} />
    </g>
  );
};
/** The roof's crowd rows from the back (w) to the front. */
export const roofRows = (n = 4, back = true): CrowdRow[] => Array.from({ length: n }).map((_, i) => rowAt(ROOF, 0.22 + i * 0.12, -0.2, 1.2, 9 + i * 2, 0.5, back));

// ======================================================================= the bus and the train
export const CAR = makeRoom({ x: 960, y: 480 }, { x0: 760, x1: 1160, y0: 330, y1: 640 }, 6.0);
/** A carriage seen down its length: windows on both walls with the city sliding past, seats facing the aisle,
 *  poles and straps. `train` is the evening train (darker blue seats, dusk outside); else the morning bus. */
export const Carriage: React.FC<{ t: number; id?: string; train?: boolean; night?: boolean }> = ({ t, id = 'car', train = false, night = false }) => {
  const r = CAR;
  const { Q, P: PP } = r;
  const wall = night ? '#4A4566' : train ? '#D9D3E8' : '#EFE7D4';
  const sky = night ? '#141A33' : train ? '#F2B48A' : '#BFE3F2';
  const seat = night ? '#6A4E8A' : train ? '#4A63A8' : '#E8957A';
  const win = (side: 0 | 1, w0: number, w1: number, i: number) => {
    const pts = Q([[side, 0.2, w0], [side, 0.2, w1], [side, 0.55, w1], [side, 0.55, w0]]);
    return (
      <g key={`${side}${i}`}>
        <polygon points={pts} fill={sky} stroke="#6E7884" strokeWidth={5} />
        {[0, 1, 2].map((k) => {
          const ww = ((t * 0.016 * (train ? 1.4 : 1) + k * 0.33 + i * 0.13) % 1);
          const ww0 = lerp(w0, w1, ww), ww1 = Math.min(w1, ww0 + (w1 - w0) * 0.25);
          return <polygon key={k} points={Q([[side, 0.38 - k * 0.04, ww0], [side, 0.38 - k * 0.04, ww1], [side, 0.55, ww1], [side, 0.55, ww0]])} fill={night ? '#FFD27A' : train ? '#8A7AA8' : '#9AB4C8'} opacity={night ? 0.35 : 0.7} />;
        })}
        {night ? [0, 1, 2, 3, 4].map((k) => { const ww = ((t * 0.01 + k * 0.21 + i * 0.07) % 1); const a = PP(side, 0.24 + (k % 3) * 0.1, lerp(w0, w1, ww)); return <path key={`r${k}`} d={`M ${a.x} ${a.y} l ${side ? 4 : -4} ${18 * r.s(lerp(w0, w1, ww))}`} stroke="#9FB4D6" strokeWidth={3} opacity={0.7} />; }) : null}
      </g>
    );
  };
  return (
    <g>
      <rect x={-1500} y={-1500} width={5000} height={4000} fill={wall} />
      <polygon points={Q([[0, 0, 0], [1, 0, 0], [1, 0, 1.3], [0, 0, 1.3]])} fill="#F4F1EA" />
      <polygon points={Q([[0, 0, 0], [0, 0, 1.3], [0, 1, 1.3], [0, 1, 0]])} fill={wall} />
      <polygon points={Q([[1, 0, 0], [1, 0, 1.3], [1, 1, 1.3], [1, 1, 0]])} fill={wall} />
      <polygon points={Q([[0, 1, 0], [1, 1, 0], [1, 1, 1.3], [0, 1, 1.3]])} fill={train ? '#8A8FA8' : '#B9AFA4'} />
      <rect x={r.back.x0} y={r.back.y0} width={r.back.x1 - r.back.x0} height={r.back.y1 - r.back.y0} fill="#DDE6EE" stroke="#6E7884" strokeWidth={4} />
      {[0, 1].map((sd) => [0.05, 0.3, 0.55, 0.8].map((w, i) => win(sd as 0 | 1, w, w + 0.18, i)))}
      {/* the ceiling lights run down the middle */}
      {[0.1, 0.35, 0.6, 0.85].map((w, i) => <polygon key={i} points={Q([[0.4, 0, w], [0.6, 0, w], [0.6, 0, w + 0.1], [0.4, 0, w + 0.1]])} fill="#FFFBEA" />)}
      {/* seats along both walls, facing the aisle */}
      {[0, 1].map((sd) => [0.08, 0.33, 0.58, 0.83].map((w, i) => (
        <g key={`s${sd}${i}`}><Box r={r} u={sd ? [0.95, 1] : [0, 0.05]} v={[0.5, 0.78]} w={[w, w + 0.15]} front={seat} top={seat} side={seat} /><Box r={r} u={sd ? [0.84, 1] : [0, 0.16]} v={[0.76, 0.8]} w={[w, w + 0.15]} front={train ? '#5A73B8' : '#F0A58C'} top={train ? '#5A73B8' : '#F0A58C'} side={train ? '#3A5398' : '#D08A70'} /></g>
      )))}
      {/* poles */}
      {[0.25, 0.5, 0.75].map((w, i) => [0.3, 0.7].map((u) => { const a = PP(u, 0, w), b = PP(u, 1, w); return <path key={`${i}${u}`} d={`M ${a.x} ${a.y} L ${b.x} ${b.y}`} stroke="#F2B53C" strokeWidth={6 * r.s(w)} />; }))}
      <Glow x={960} y={300} r={600} o={night ? 0.32 : 0.2} />
      {night ? <rect x={-1500} y={-1500} width={5000} height={4000} fill="#141A33" opacity={0.18} /> : null}
    </g>
  );
};
/** Light from outside sweeping down the carriage (drawn over the cast): street lamps at night, building shadows by
 *  day. Each band is a slice of the car at depth w (floor, both walls, ceiling) moving back; the whole car brightens a
 *  little as a band passes the camera. Derives from t only. */
export const CarLight: React.FC<{ t: number; night?: boolean; train?: boolean }> = ({ t, night = false, train = false }) => {
  const { Q } = CAR;
  const col = night ? '#FFD98A' : '#28304A';
  const op = night ? 0.2 : train ? 0.12 : 0.1;
  const sp = night ? 0.02 : 0.015;
  const bands = [0, 1, 2].map((k) => ((t * sp + k / 3 + (night ? 0 : 0.17)) % 1) * 1.6 - 0.3);
  return (
    <g pointerEvents="none">
      {bands.map((w, k) => {
        const w0 = Math.max(-0.3, w), w1 = w + 0.06;
        if (w1 < -0.3) return null;
        const fade = clamp((1.3 - w) / 0.3) * clamp((w + 0.3) / 0.3);
        return (
          <g key={k} opacity={op * fade}>
            <polygon points={Q([[0.02, 1, w0], [0.98, 1, w0 + 0.03], [0.98, 1, w1 + 0.03], [0.02, 1, w1]])} fill={col} />
            <polygon points={Q([[0, 0.25, w0], [0, 1, w0], [0, 1, w1], [0, 0.25, w1]])} fill={col} />
            <polygon points={Q([[1, 0.25, w0 + 0.03], [1, 1, w0 + 0.03], [1, 1, w1 + 0.03], [1, 0.25, w1 + 0.03]])} fill={col} />
          </g>
        );
      })}
    </g>
  );
};
/** A passenger seated on a carriage side (sd 0 left, 1 right) at depth w: hips on the seat, facing the aisle. */
export const seatPose = (sd: 0 | 1, w: number, p: Partial<Pose> = {}): Pose => {
  const f = feetAt(CAR, sd ? 0.86 : 0.14, w, 0.62);
  const h = hipOf(f);
  const seatY = CAR.P(sd ? 0.9 : 0.1, 0.77, w).y;
  return { ...standAt(CAR.P(sd ? 0.9 : 0.1, 0.77, w).x, f.y, f.s), y: seatY - 10 * f.s, yaw: sd ? -0.6 : 0.6, legL: { a: 70, b: -80 }, legR: { a: 60, b: -70 }, armL: { a: 20, b: -40 }, armR: { a: 20, b: -40 }, ...p } as Pose;
};
