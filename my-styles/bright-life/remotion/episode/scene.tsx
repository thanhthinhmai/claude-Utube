import React from 'react';
import {
  ShotProps, Pose, Look, Room, basePose, LEG_LEN, clamp, lerp, easeOut, easeIn, backOut, camT, faceAt, standAt, walkPose, Sparkle, Glow, FONT,
} from '../../engine';
import { feetAt, HEAD } from '../../engine';
import { HERO, P, Move, Mv, Cloud, Sun, Streak, arc } from './parts';
import { headOf, handR, breathe, Wx, WxKind } from './kinds';
import { CamPath, CamModeValue, CastShadow, Light, RoomShot, Probe, VolumeDefs, applyRoomCam, autoCam, facingFrom, homeCam, keepAt, pathAt, resetRoom, rigTurn, roomCamFromCam, roomPoint, roomWorld, turnAngle, useCamMode, useVolumeId, withProbe } from '../../engine/cam';

// The shot factory of yawn-sleep (from mood-swipe-long), with yawns, sleepers and the yawn ring: a shot is a set, a frame, a cast (each with a place, an act, a face and the
// weather over the head) and a few effects. Shots that need more draw their own extra layer.

type Expr = Pose['expr'];
export type Act =
  | 'idle' | 'walk' | 'swipe' | 'wave' | 'cheer' | 'sag' | 'type' | 'talk' | 'point' | 'sip' | 'knock' | 'strain'
  | 'read' | 'fold' | 'sit' | 'laugh' | 'shrug' | 'clap' | 'kneel' | 'run' | 'hold' | 'dance' | 'look' | 'raise'
  | 'yawn' | 'phone' | 'cover' | 'crawl' | 'stretch';
export type Who = {
  look: Look;
  at?: [number, number]; // (u, w) on the set's floor
  xy?: [number, number, number]; // or feet (x, y) and scale
  k?: number; // body size on the room floor (0.5 adult)
  to?: [number, number]; // walk to (u, w)
  act?: Act;
  at0?: number; // when the act's beat lands (frames)
  face?: [number, Expr][];
  wx?: WxKind;
  wxOut?: number; // the weather is swiped off at this frame (flies to screen-right)
  sunAt?: number; // a small sun pops in at this frame
  wxIn?: number; // the weather grows in from this frame
  yaw?: number;
  facing?: 1 | -1;
  back?: boolean;
  p?: Partial<Pose>;
  seed?: number;
  behind?: boolean; // drawn first, behind every prop of the set
  base?: Pose; // a ready base pose (a seated passenger)
  sleepAt?: number; // drops asleep at this frame (eyes shut, head slumps, arms go limp, Z's rise)
  asleep?: boolean; // asleep for the whole shot
  wakeAt?: number; // wakes up at this frame (and yawns if wakeYawn)
  wakeYawn?: boolean;
  yawTo?: [number, number, number]; // turn: yaw goes to [0] from frame [1] over [2] frames
  slump?: 'fwd' | 'side' | 'back' | 'desk' | 'lean'; // how the sleeper slumps ('desk': face down on the desk; 'lean': onto the shoulder on the left)
};
export type Fx =
  | { k: 'streak'; at: number; a: [number, number]; b: [number, number]; bulge?: number; w?: number }
  | { k: 'notes'; who: number; from?: number }
  | { k: 'sparkle'; who: number; from?: number }
  | { k: 'drops'; who: number }
  | { k: 'confetti'; from: number }
  | { k: 'label'; x: number; y: number; text: string; from: number; size?: number; color?: string }
  | { k: 'tint'; color: string; o: number }
  | { k: 'vignette'; o?: number }
  | { k: 'ring'; who: number; at: number; n?: number; size?: number } // the yawn ring rolls out of who's mouth at frame `at`
  | { k: 'zz'; x: number; y: number; from?: number; s?: number };
export type SetFC = React.FC<{ t: number; id: string; v?: string; near?: boolean }>;
export type Prop = { y: number; node: React.ReactNode };
export type SetDef = { room?: Room; Bg: SetFC; Near?: SetFC; props?: (t: number, v?: string) => Prop[]; k?: number };
export type Spec = {
  set: SetDef;
  v?: string; // the set's variant
  cam?: [number, number, number]; // look at (x, y) at zoom z
  on?: [number, number, number?]; // or frame cast[i]: their body at screen scale z (close-up 3, medium 1.6), centre dy below the head
  m?: Mv;
  dof?: number; // blur the set behind the cast
  cast?: Who[];
  fx?: Fx[];
  under?: (t: number, len: number, ps: Pose[]) => React.ReactNode; // drawn after the set, before the cast
  over?: (t: number, len: number, ps: Pose[]) => React.ReactNode; // drawn after the cast, inside the camera
  top?: (t: number, len: number, ps: Pose[]) => React.ReactNode; // drawn over everything (screen space)
  path?: { path: CamPath; t0: number }; // specs/065: the camera-first path of the scene this shot is a window of
  cam3?: false; // specs/065: keep this shot on the old 2D camera even when the film has the 3D camera on
};

const arm = (a: number, b: number) => ({ a, b });
/** The act's pose over time: small life all the time, the beat at `at0`. */
export const actPose = (act: Act, t: number, len: number, at0: number, seed: number): Partial<Pose> => {
  const b = breathe(t, seed);
  const u = clamp((t - at0) / 10);
  const ue = easeOut(u);
  switch (act) {
    case 'swipe': {
      const s = clamp((t - at0) / 8);
      return { armR: arm(lerp(30, 150, easeOut(clamp((t - at0 + 10) / 10))) - (s > 0 ? 110 * easeOut(s) : 0), lerp(-30, 10, s)), headTilt: b, tilt: s > 0 && s < 1 ? 6 : 0 };
    }
    case 'wave': return { armR: arm(150 + Math.sin(t / 3.5) * 22, 30), headTilt: b };
    case 'cheer': return { armL: arm(lerp(20, 155, backOut(u)) + Math.sin(t / 4) * 6, 20), armR: arm(lerp(20, 155, backOut(u)) + Math.sin(t / 4 + 1) * 6, 20), squash: u > 0 && u < 1 ? -0.05 : 0, headTilt: b };
    case 'sag': return { armL: arm(8, -10), armR: arm(8, -10), headTilt: 10 + b, tilt: 3, squash: 0.05 + Math.sin(t / 12) * 0.01 };
    case 'type': { const ty = Math.sin(t / 3 + seed) * 8; return { armL: arm(30 + ty, -70), armR: arm(30 - ty, -70), headTilt: b, look: Math.sin(t / 40 + seed) * 0.4 }; }
    case 'talk': return { armR: arm(50 + Math.sin(t / 6 + seed) * 25, -60 + Math.sin(t / 5) * 20), armL: arm(20, -20), headTilt: Math.sin(t / 7 + seed) * 4 };
    case 'point': return { armR: arm(lerp(20, 95, ue) + Math.sin(t / 5 + seed) * 8 * ue, lerp(-20, 0, ue)), handR: 'point', headTilt: b, tilt: Math.sin(t / 9 + seed) * 2 };
    case 'sip': { const s = 0.5 + 0.5 * Math.sin(t / 16 + seed); return { armR: arm(lerp(40, 115, s), lerp(-100, -150, s)), headTilt: b - s * 4 }; }
    case 'knock': return { legL: arm(6 + Math.sin(t * 1.6) * 6, 0), legR: arm(-6 - Math.sin(t * 1.6) * 6, 0), armL: arm(14, -20), armR: arm(14, -20), headTilt: Math.sin(t * 1.3) * 2 };
    case 'strain': return { armL: arm(160, 20), armR: arm(160, 20), squash: 0.07 + Math.sin(t / 2) * 0.012, headTilt: Math.sin(t * 2) * 2 };
    case 'read': { const pg = Math.max(0, Math.sin(t / 9 + seed)); return { armR: arm(40 + pg * 30, -120 + pg * 40), armL: arm(30, -100), headTilt: 8 + b, look: Math.sin(t / 15 + seed) * 0.3 }; }
    case 'fold': return { armL: arm(40, -130), armR: arm(40, -130), headTilt: b, tilt: Math.sin(t / 14 + seed) * 2.5, look: Math.sin(t / 25 + seed) * 0.35 };
    case 'sit': return { legL: arm(80 + Math.sin(t / 11 + seed) * 6, -85), legR: arm(70, -80), armL: arm(20 + Math.sin(t / 13 + seed) * 8, -40), armR: arm(20, -40), headTilt: b, look: Math.sin(t / 27 + seed) * 0.35 };
    case 'laugh': return { armL: arm(30, -60), armR: arm(30 + Math.sin(t / 2.5) * 10, -70), headTilt: -6 + Math.sin(t / 2.5) * 4, squash: Math.sin(t / 2.5) * 0.02 };
    case 'shrug': return { armL: arm(lerp(10, 60, ue), lerp(-10, -90, ue)), armR: arm(lerp(10, 60, ue), lerp(-10, -90, ue)), headTilt: lerp(0, 8, ue) };
    case 'clap': { const c = Math.abs(Math.sin(t / 3)); return { armL: arm(60, -60 - c * 40), armR: arm(60, -60 - c * 40), headTilt: b }; }
    case 'kneel': return { legL: arm(85, -150), legR: arm(-10, -10), armR: arm(lerp(20, 80, ue), lerp(-20, -40, ue)), headTilt: b };
    case 'hold': return { armL: arm(50 + Math.sin(t / 12 + seed) * 6, -80), armR: arm(50 + Math.sin(t / 12 + seed) * 6, -80), headTilt: b, tilt: Math.sin(t / 15 + seed) * 2 };
    case 'dance': return { armL: arm(130 + Math.sin(t / 3) * 30, 30), armR: arm(130 - Math.sin(t / 3) * 30, 30), tilt: Math.sin(t / 3) * 8, squash: Math.abs(Math.sin(t / 3)) * 0.04 };
    case 'raise': return { armR: arm(lerp(20, 150, backOut(u)) + Math.sin(t / 4 + seed) * 10 * u, lerp(-30, 20, u)), headTilt: b, tilt: Math.sin(t / 8 + seed) * 2.5 * u };
    case 'look': return { headTilt: -12 + b, look: Math.sin(t / 22 + seed) * 0.45, tilt: Math.sin(t / 16 + seed) * 2 };
    case 'yawn': case 'stretch': {
      // a yawn: wind up (shoulders rise), the big stretch with the head back, hold, settle
      const y = yawnK(t, at0);
      return { armL: arm(lerp(12, 168, y), lerp(-14, 22, y)), armR: arm(lerp(12, 168, y), lerp(-14, 22, y)), headTilt: lerp(b, -16, y), squash: -0.05 * y, ...(act === 'yawn' && y > 0.35 ? { expr: 'tired' as Expr, blink: 1 } : {}) };
    }
    case 'phone': return { armR: arm(150, -150), handR: 'open', armL: arm(30 + Math.sin(t / 5) * 25, -50), headTilt: Math.sin(t / 4 + seed) * 5 };
    case 'cover': return { armR: arm(150 + Math.sin(t / 3) * 3, -158), armL: arm(40 + Math.sin(t / 7) * 10, -120), headTilt: 6 + b, tilt: Math.sin(t / 10) * 3 };
    case 'crawl': return { tilt: 60, armL: arm(160 + Math.sin(t / 3) * 20, 0), armR: arm(160 - Math.sin(t / 3) * 20, 0), legL: arm(70, -100), legR: arm(70, -100), squash: 0.05 };
    default: return { headTilt: b, look: Math.sin(t / 30 + seed) * 0.4, tilt: Math.sin(t / 17 + seed) * 2, armL: arm(10 + Math.sin(t / 20 + seed) * 7, -12), armR: arm(10 + Math.sin(t / 23 + 2 * seed) * 5, -12) };
  }
};

/** How far into a yawn we are (0..1): wind-up 6 frames, open 10, hold 14, settle 10. */
export const yawnK = (t: number, at0: number) => {
  const u = t - at0;
  if (u < -6 || u > 34) return 0;
  if (u < 0) return 0.25 * easeOut((u + 6) / 6);
  if (u < 10) return lerp(0.25, 1, easeOut(u / 10));
  if (u < 24) return 1 + Math.sin(u) * 0.02;
  return lerp(1, 0, easeIn((u - 24) / 10));
};
/** Asleep amount 0..1 for a person at t (drops over 6 frames with a little overshoot, wakes over 8). */
export const sleepK = (w: Who, t: number) => {
  let k = w.asleep ? 1 : w.sleepAt !== undefined ? backOut(clamp((t - w.sleepAt) / 7)) : 0;
  if (w.wakeAt !== undefined && t >= w.wakeAt) k = Math.min(k, 1 - easeOut(clamp((t - w.wakeAt) / 8)));
  return k;
};
const sleepPose = (w: Who, k: number, t: number, seed: number): Partial<Pose> => {
  if (k <= 0) return {};
  const sl = w.slump ?? 'fwd';
  const br = Math.sin(t / 16 + seed) * 3;
  const tilt = sl === 'fwd' ? 22 : sl === 'side' ? 26 : sl === 'desk' ? 34 : sl === 'lean' ? -30 : -18;
  return { expr: 'tired', blink: k > 0.5 ? 1 : 0, headTilt: tilt * Math.min(1, k) + br, armL: arm(6, -6), armR: arm(6, -6), tilt: (sl === 'side' ? 8 : sl === 'desk' ? 26 : sl === 'lean' ? -14 : 4) * Math.min(1, k), squash: 0.03 * Math.min(1, k) + Math.sin(t / 16 + seed) * 0.015 };
};
/** The waking yawn of a sleeper (frames after wakeAt). */
const wakeYawnPose = (w: Who, t: number): Partial<Pose> => {
  if (!w.wakeYawn || w.wakeAt === undefined) return {};
  const y = yawnK(t, w.wakeAt + 10);
  if (y <= 0) return {};
  return { armL: arm(lerp(12, 160, y), lerp(-14, 22, y)), armR: arm(lerp(12, 160, y), lerp(-14, 22, y)), headTilt: -14 * y, ...(y > 0.35 ? { expr: 'tired' as Expr, blink: 1 } : {}) };
};

const place = (sp: Spec, w: Who, t: number, len: number, i: number): Pose => {
  const seed = w.seed ?? i + 1;
  const act = w.act ?? 'idle';
  const fa = w.face ? faceAt(t, w.face) : { expr: 'neutral' as Expr, blink: 0 };
  const ap = actPose(act, t, len, w.at0 ?? Math.round(len * 0.4), seed);
  const sk = sleepK(w, t);
  const extra = { ...ap, ...fa, ...(ap.expr ? { expr: ap.expr, blink: ap.blink ?? 0 } : {}), ...(w.yaw !== undefined ? { yaw: w.yawTo ? lerp(w.yaw, w.yawTo[0], easeOut(clamp((t - w.yawTo[1]) / w.yawTo[2]))) : w.yaw } : {}), ...(w.back ? { back: 1 } : {}), ...(w.p ?? {}), ...sleepPose(w, sk, t, seed), ...wakeYawnPose(w, t) };
  const r = sp.set.room;
  const k = w.k ?? sp.set.k ?? 0.5;
  if ((act === 'walk' || act === 'run') && r && w.at && w.to) {
    const q = easeOut(clamp(t / Math.max(1, len)) * 0.9 + 0.1 * clamp(t / len));
    const u = lerp(w.at[0], w.to[0], q), ww = lerp(w.at[1], w.to[1], q);
    const f = feetAt(r, u, ww, k);
    const dir = w.to[0] >= w.at[0] ? 1 : -1;
    const p = walkPose(f.x, t / (act === 'run' ? 2 : 3.2), f.y, f.s, { ...fa, ...(w.p ?? {}) }, dir as 1 | -1);
    return act === 'run' ? { ...p, tilt: 10 * dir, armL: arm(70, -90), armR: arm(70, -90) } : p;
  }
  if (w.base) return { ...w.base, ...extra } as Pose;
  let fx: number, fy: number, s: number;
  if (w.xy) [fx, fy, s] = w.xy;
  else if (r && w.at) { const f = feetAt(r, w.at[0], w.at[1], k); fx = f.x; fy = f.y; s = f.s; }
  else { fx = 960; fy = 980; s = 1; }
  return { ...standAt(fx, fy, s), facing: w.facing ?? 1, ...extra } as Pose;
};

/** One person and the weather over them, as a depth item. */
type Vol = { id: string; light: Light; camYaw: number };
const personNode = (w: Who, i: number, p: Pose, t: number, vol?: Vol | null) => {
  const out = w.wxOut !== undefined ? clamp((t - w.wxOut) / 12) : 0;
  const grow = w.wxIn !== undefined ? easeOut(clamp((t - w.wxIn) / 10)) : 1;
  const h = headOf(p);
  return (
    <g key={`p${i}`}>
      {vol ? (
        <>
          <CastShadow id={vol.id} x={p.x} feetY={feetY(p)} scale={p.scale} light={vol.light} camYaw={vol.camYaw} />
          <P look={w.look} pose={p} shadow={0} rim={vol.id} />
        </>
      ) : <P look={w.look} pose={p} />}
      {w.wx && w.wx !== 'none' && out < 1 ? (
        <g transform={`translate(${easeIn(out) * 1500} ${-out * 260})`} opacity={1 - out * 0.3}>
          <Wx p={p} kind={w.wx} t={t} k={grow} seed={w.seed ?? i + 1} />
        </g>
      ) : null}
      {w.sunAt !== undefined ? <Sun x={h.x} y={h.y - 170 * p.scale} s={0.8 * p.scale} t={t} t0={w.sunAt} pop={9} /> : null}
      {!p.back && yawnOpen(w, t) > 0 ? <YawnMouth p={p} k={yawnOpen(w, t)} /> : null}
      {sleepK(w, t) > 0.6 ? <Zz x={h.x + 60 * p.scale} y={h.y - 70 * p.scale} t={t - (w.sleepAt ?? 0)} s={p.scale} seed={w.seed ?? i} /> : null}
    </g>
  );
};
const feetY = (p: Pose) => p.y + LEG_LEN * p.scale;
/** How wide the mouth is open in a yawn right now (the hero's acted yawn or a sleeper's waking yawn). */
const yawnOpen = (w: Who, t: number) => {
  const a = w.act === 'yawn' ? yawnK(t, w.at0 ?? 0) : 0;
  const b = w.wakeYawn && w.wakeAt !== undefined ? yawnK(t, w.wakeAt + 10) : 0;
  const k = Math.max(a, b);
  return k > 0.3 ? (k - 0.3) / 0.7 : 0;
};
/** A big yawning mouth drawn in the head's own frame (same transforms as the rig's head). */
export const YawnMouth: React.FC<{ p: Pose; k: number }> = ({ p, k }) => (
  <g transform={`translate(${p.x} ${p.y}) scale(${p.scale}) rotate(${p.spin} 0 -90) rotate(${p.tilt}) rotate(${p.headTilt} 0 ${HEAD.y + 40}) translate(${p.yaw * 30} 0) scale(${1 - 0.28 * Math.abs(p.yaw)} 1)`}>
    <ellipse cx={0} cy={HEAD.y + 26} rx={14 + 10 * k} ry={8 + 22 * k} fill="#4A1624" stroke="#F4F1EA" strokeWidth={4.5} />
    <ellipse cx={0} cy={HEAD.y + 26 + 12 * k} rx={9 + 5 * k} ry={4 + 6 * k} fill="#E0707A" />
  </g>
);
/** Three Z's floating up from a sleeper, looping. */
export const Zz: React.FC<{ x: number; y: number; t: number; s?: number; seed?: number }> = ({ x, y, t, s = 1, seed = 0 }) => (
  <g>
    {[0, 1, 2].map((j) => {
      const ph = (((t + j * 16 + seed * 7) % 48) + 48) % 48 / 48;
      const fs = (34 + j * 10) * s * (0.6 + 0.4 * ph);
      return <text key={j} x={x + ph * 70 * s + Math.sin(ph * 6 + j) * 10 * s} y={y - ph * 140 * s} fontFamily={FONT.title} fontWeight={800} fontSize={fs} fill="#E8E2FF" stroke="#2A2630" strokeWidth={5 * s} paintOrder="stroke" opacity={Math.min(1, ph * 4) * (1 - ph)}>Z</text>;
    })}
  </g>
);
/** The yawn ring: soft lavender rings rolling out from a point, then fading. */
export const YawnRing: React.FC<{ x: number; y: number; t: number; at: number; n?: number; size?: number }> = ({ x, y, t, at, n = 3, size = 900 }) => (
  <g>
    {Array.from({ length: n }).map((_, j) => {
      const u = (t - at - j * 5) / 22;
      if (u <= 0 || u >= 1) return null;
      const r = easeOut(u) * size;
      return <g key={j} opacity={(1 - u) * 0.85}><ellipse cx={x} cy={y} rx={r} ry={r * 0.62} fill="none" stroke="#C9B8FF" strokeWidth={26 * (1 - u) + 4} /><ellipse cx={x} cy={y} rx={r} ry={r * 0.62} fill="#C9B8FF" opacity={0.12} /></g>;
    })}
  </g>
);

const Effects: React.FC<{ fx: Fx[]; t: number; ps: Pose[] }> = ({ fx, t, ps }) => (
  <g>
    {fx.map((e, i) => {
      if (e.k === 'streak') return <Streak key={i} pts={arc(e.a[0], e.a[1], e.b[0], e.b[1], e.bulge ?? -120)} t={t} t0={e.at} dur={8} w={e.w ?? 26} />;
      if (e.k === 'notes' || e.k === 'sparkle' || e.k === 'drops') {
        const p = ps[e.who];
        if (!p) return null;
        const h = headOf(p);
        const from = 'from' in e && e.from !== undefined ? e.from : 0;
        if (t < from) return null;
        if (e.k === 'sparkle') return <g key={i}>{[0, 1, 2, 3].map((j) => <Sparkle key={j} x={h.x + Math.cos(j * 1.7) * 150 * p.scale} y={h.y + Math.sin(j * 1.7) * 120 * p.scale} t={t + j * 7} s={0.7 * p.scale} />)}</g>;
        if (e.k === 'drops') return <g key={i}>{[0, 1, 2, 3, 4].map((j) => { const ph = ((t * 2 + j * 11) % 30) / 30; return <path key={j} d={`M ${h.x - 50 * p.scale + j * 25 * p.scale} ${h.y - 30 * p.scale + ph * 160 * p.scale} l 0 ${16 * p.scale}`} stroke="#6FA8DC" strokeWidth={5 * p.scale} strokeLinecap="round" opacity={1 - ph} />; })}</g>;
        return (
          <g key={i}>
            {[0, 1, 2].map((j) => {
              const ph = ((t - from + j * 12) % 36) / 36;
              const x = h.x + 80 * p.scale + ph * 120 * p.scale + Math.sin(ph * 6 + j) * 20;
              const y = h.y - 40 * p.scale - ph * 200 * p.scale;
              return <text key={j} x={x} y={y} fontFamily={FONT.title} fontSize={70 * p.scale} fill="#2A2630" opacity={1 - ph}>{j % 2 ? '♫' : '♪'}</text>;
            })}
          </g>
        );
      }
      if (e.k === 'confetti') {
        if (t < e.from) return null;
        return <g key={i}>{Array.from({ length: 50 }).map((_, j) => { const x = (j * 173) % 1920, y = ((t - e.from) * (6 + (j % 5)) + j * 37) % 1200 - 100; return <rect key={j} x={x + Math.sin(t / 6 + j) * 20} y={y} width={16} height={9} fill={['#E05A5A', '#F2B53C', '#5AB86A', '#5A8AD6', '#C94F7C'][j % 5]} transform={`rotate(${t * 6 + j * 40} ${x} ${y})`} />; })}</g>;
      }
      if (e.k === 'label') {
        const k = backOut(clamp((t - e.from) / 9));
        if (k <= 0) return null;
        return (
          <g key={i} transform={`translate(${e.x} ${e.y}) scale(${k})`}>
            <text textAnchor="middle" fontFamily={FONT.title} fontWeight={800} fontSize={e.size ?? 64} stroke="#2A2630" strokeWidth={10} strokeLinejoin="round" fill="#2A2630">{e.text}</text>
            <text textAnchor="middle" fontFamily={FONT.title} fontWeight={800} fontSize={e.size ?? 64} fill={e.color ?? '#FFF3C4'}>{e.text}</text>
          </g>
        );
      }
      if (e.k === 'ring') { const p = ps[e.who]; if (!p) return null; const h = headOf(p); return <YawnRing key={i} x={h.x} y={h.y + 20 * p.scale} t={t} at={e.at} n={e.n} size={e.size ?? 900 * Math.max(0.6, p.scale)} />; }
      if (e.k === 'zz') return t >= (e.from ?? 0) ? <Zz key={i} x={e.x} y={e.y} t={t} s={e.s ?? 1} /> : null;
      if (e.k === 'tint') return <rect key={i} x={-400} y={-400} width={2720} height={1880} fill={e.color} opacity={e.o} />;
      return null;
    })}
  </g>
);

// ======================================================================= the 3D camera (specs/065)
// With withCam(...) in index.tsx, a shot in a room is filmed by a camera standing in the room: either the scene's
// camera-first path (sp.path), or the automatic move (sideways and a little forward, sized by the room's depth, the
// subject kept where the 2D framing put it). The room is drawn through the moved camera, so near things slide past
// far ones. Without withCam (or with cam3: false) the shot is drawn exactly as before.
type Plan = { ps: Pose[]; cam?: [number, number, number]; shot: RoomShot | null; pan: { x: number; y: number } };
const PROBE_MODE: CamModeValue = { on: true, auto: true, volume: true, light: { az: 300, el: 40 } };
const planShot = (sp: Spec, t: number, len: number, f: number, mode: CamModeValue): Plan => {
  const room = sp.set.room;
  if (room) resetRoom(room);
  let ps = (sp.cast ?? []).map((w, i) => place(sp, w, t, len, i));
  let cam = sp.cam;
  if (!cam && sp.on) {
    const p = ps[sp.on[0]];
    // with the 3D camera the framing follows the head the way an operator does, a little behind: the head's place
    // averaged over 25 frames round this one, so a head slumping asleep in a few frames does not swing the frame
    // round (camcheck cam_jump); a steady walk is followed exactly. Without it, as before.
    let h = headOf(p);
    if (mode.on && room && sp.cam3 !== false) {
      const w = (sp.cast ?? [])[sp.on[0]];
      let x = 0, y = 0, n = 0;
      for (let k = -12; k <= 12; k += 3) {
        const q = headOf(place(sp, w, Math.min(Math.max(t + k, 0), len - 1), len, sp.on[0]));
        x += q.x; y += q.y; n++;
      }
      h = { x: x / n, y: y / n };
    }
    const sc = p.scale;
    cam = [h.x, h.y + (sp.on[2] ?? 60) * sc, sp.on[1] / sc];
  }
  let shot: RoomShot | null = null;
  let pan = { x: 0, y: 0 };
  if (mode.on && room && sp.cam3 !== false && (sp.path || mode.auto)) {
    const rw = roomWorld(room, { personK: sp.set.k ?? 0.5 });
    if (sp.path) {
      const m = roomCamFromCam(rw, pathAt(sp.path.path, sp.path.t0 + t));
      shot = applyRoomCam(rw, m.c, m.cz, m.turn);
    } else {
      const si = sp.on ? sp.on[0] : 0;
      const wOf = (w: Who | undefined) => Math.max(w?.at?.[1] ?? 0.5, w?.to?.[1] ?? 0);
      const wS = sp.cast?.[si]?.at?.[1] ?? 0.5;
      let iN = -1, wN = wS;
      (sp.cast ?? []).forEach((w, i) => { if (i !== si && wOf(w) > wN + 0.05) { wN = wOf(w); iN = i; } });
      const pS = cam ? { x: cam[0], y: cam[1] } : ps[si] ? headOf(ps[si]) : { x: 960, y: 540 };
      // the drift's side and size are set by where things stand at the shot's first frame: a person walking past
      // the subject must not flip the drift mid-shot (camcheck cam_jump)
      const ps0 = (sp.cast ?? []).map((w, i) => place(sp, w, 0, len, i));
      const x0 = sp.cam ? sp.cam[0] : ps0[si] ? headOf(ps0[si]).x : pS.x;
      const near = iN >= 0 && ps0[iN] ? { w: wN, x: ps0[iN].x } : null;
      const a = autoCam(rw, { zoom: cam ? cam[2] : 1, subjectW: wS, near, subjectX: x0, t, len, f });
      shot = applyRoomCam(rw, a.c, a.cz);
      pan = keepAt(shot, pS, wS);
    }
    ps = (sp.cast ?? []).map((w, i) => place(sp, w, t, len, i));
    // people turn with the camera (US4): the author's yaw is what the home camera sees; the moved camera sees the
    // same facing from its own place. Walkers, sleepers and fixed poses keep their drawn angle.
    const home = homeCam(rw);
    const cam3 = shot.cam;
    ps = ps.map((p, i) => {
      const w = (sp.cast ?? [])[i];
      if (!p || !w?.at || w.base || w.xy || w.act === 'walk' || w.act === 'run' || sleepK(w, t) > 0) return p;
      const at = roomPoint(rw, w.at[0], 1, w.at[1]);
      const r = rigTurn(turnAngle(cam3, at, facingFrom(home, at, p.yaw ?? 0, !!p.back)));
      return { ...p, yaw: r.yaw, back: r.back };
    });
  }
  return { ps, cam, shot, pan };
};

/** What the review board and the checks see of a room shot at one frame (pure; specs/065 probe). */
const probeOf = (sp: Spec) => (t: number, len: number, f: number, mode: CamModeValue = PROBE_MODE): Probe | null => {
  const room = sp.set.room;
  if (!room || sp.cam3 === false) return null;
  const rw = roomWorld(room, { personK: sp.set.k ?? 0.5 });
  const pl = planShot(sp, t, len, f, mode);
  const home = homeCam(rw);
  const base = pl.shot ? pl.shot.cam : home;
  // the 2D framing on top (look at a point, zoom) narrows the lens and turns the aim a little
  const fz = pl.cam ? pl.cam[2] : 1;
  const ax = pl.cam ? pl.cam[0] - pl.pan.x : 960, ay = pl.cam ? pl.cam[1] - pl.pan.y : 540;
  const cam3 = { ...base, fov: (2 * Math.atan(Math.tan((base.fov * Math.PI) / 360) / fz) * 180) / Math.PI,
    yaw: base.yaw + (Math.atan2(ax - 960, rw.fpx) * 180) / Math.PI, pitch: base.pitch + (Math.atan2(540 - ay, rw.fpx) * 180) / Math.PI };
  const cards = (sp.cast ?? []).flatMap((w, i) => {
    if (!w.at) return [];
    const q = (w.act === 'walk' || w.act === 'run') && w.to ? easeOut(clamp(t / Math.max(1, len)) * 0.9 + 0.1 * clamp(t / len)) : 0;
    const u = w.to ? lerp(w.at[0], w.to[0], q) : w.at[0], ww = w.to ? lerp(w.at[1], w.to[1], q) : w.at[1];
    const at = roomPoint(rw, u, 1, ww);
    const p = pl.ps[i];
    return [{ i, at, facing: facingFrom(home, at, w.yaw ?? 0, !!w.back), h: (1.7 * (w.k ?? sp.set.k ?? 0.5)) / 0.5, yaw: p?.yaw ?? 0, back: p?.back ? 1 : 0 }];
  });
  const lo = roomPoint(rw, 0, 1, 1), hi = roomPoint(rw, 1, 0, 0);
  resetRoom(room);
  return { cam: cam3, set: { kind: 'room', box: [[lo[0], 0, lo[2]], [hi[0], hi[1], hi[2]]] }, cards, subject: sp.on ? sp.on[0] : 0, room: { turn: 0 } };
};

/** Make a shot from a spec. */
export const mk = (sp: Spec): React.FC<ShotProps> => withProbe(({ t, len, f }: ShotProps) => {
  const mode = useCamMode();
  const volId = useVolumeId();
  const { ps, cam, shot, pan } = planShot(sp, t, len, f, mode);
  const vol: Vol | null = mode.on && mode.volume ? { id: volId, light: mode.light, camYaw: shot ? shot.cam.yaw : 0 } : null;
  const depthT = shot ? `translate(${pan.x.toFixed(2)} ${pan.y.toFixed(2)}) ${shot.T}` : '';
  // close-up life: the people framed close shift their weight and rock their heads a little (the camera keeps its
  // aim from the still pose, so the person moves inside the frame, not the frame)
  const zoomK = sp.on ? clamp((sp.on[1] - 1.3) / 1.2) : cam ? clamp((cam[2] - 1.3) / 1.0) : 0;
  if (zoomK > 0) {
    ps.forEach((p, i) => {
      if (!p) return;
      const sd = (sp.cast?.[i]?.seed ?? i) * 1.7;
      ps[i] = { ...p, x: p.x + Math.sin(t / 26 + sd) * 9 * p.scale * zoomK, headTilt: (p.headTilt ?? 0) + Math.sin(t / 15 + sd) * 4 * zoomK, tilt: (p.tilt ?? 0) + Math.sin(t / 19 + sd) * 2 * zoomK };
    });
  }
  const Bg = sp.set.Bg;
  const Near = sp.set.Near;
  const id = `s${Math.round(Math.abs((cam?.[0] ?? 0) * 7 + (cam?.[2] ?? 1) * 1000)) % 99999}`;
  const set = <Bg t={t} id={id} v={sp.v} />;
  const fxs = (sp.fx ?? []).filter((e) => e.k !== 'tint' && e.k !== 'vignette' && e.k !== 'label');
  const tints = (sp.fx ?? []).filter((e) => e.k === 'tint' || e.k === 'label');
  const inner = (
    <g>
      {sp.dof ? <g filter={`url(#blur${sp.dof})`}>{set}</g> : set}
      {sp.under ? sp.under(t, len, ps) : null}
      {[...(sp.set.props ? sp.set.props(t, sp.v) : []), ...(sp.cast ?? []).map((w, i) => ({ y: feetY(ps[i]) + (w.behind ? -1000 : 0), node: personNode(w, i, ps[i], t, vol) }))]
        .sort((a, b) => a.y - b.y)
        .map((it, i) => <React.Fragment key={i}>{it.node}</React.Fragment>)}
      {Near ? <Near t={t} id={id} v={sp.v} near /> : null}
      {sp.over ? sp.over(t, len, ps) : null}
      <Effects fx={fxs} t={t} ps={ps} />
    </g>
  );
  return (
    <g>
      {vol ? <VolumeDefs id={vol.id} light={vol.light} camYaw={vol.camYaw} /> : null}
      <Move t={t} len={len} f={f} m={depthT ? { ...(sp.m ?? { z: [1.02, 1.1], seed: 3 }), px: 0, py: 0 } : sp.m ?? { z: [1.02, 1.1], seed: 3 }}>
        {cam ? <g transform={camT(cam[0], cam[1], cam[2])}>{depthT ? <g transform={depthT}>{inner}</g> : inner}</g> : depthT ? <g transform={depthT}>{inner}</g> : inner}
      </Move>
      <Effects fx={tints} t={t} ps={ps} />
      {sp.top ? sp.top(t, len, ps) : null}
    </g>
  );
}, probeOf(sp));

/** A full-frame layer shot (a macro, a phone, a schematic) inside the calm camera. */
export const flat = (draw: (t: number, len: number) => React.ReactNode, m: Mv = { z: [1.0, 1.06], fl: 5, seed: 7 }): React.FC<ShotProps> => ({ t, len, f }) => (
  <Move t={t} len={len} f={f} m={m}>{draw(t, len)}</Move>
);

export { HERO, Glow, Cloud, Sun, lerp, clamp, easeOut, backOut, basePose, handR };
