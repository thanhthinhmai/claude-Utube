import React from 'react';
import {
  Hero, Look, Pose, HEAD, LEG_LEN, inkLook, kidLook, standAt, Crowd, CrowdRow,
  makeRoom, Room, Box, S3, pts, RoomShell, FloorShadow, Pendant, pendantLight, WallLight, WallClock,
  Glow, LightVeil, Dust, Cone, DuskSky, Sun, Haze, Skyline, Rays,
  rnd, clamp, lerp, easeOut, FONT,
} from '../../engine';

// "bunker-days": the cast and sets of a long What If told inside a shelter under the ground.
// Our own pack: the kit's rig, room builder and What If light are unchanged; only costumes, accessories, sets and the
// palette are new. Lit the What If way: muted mid-dark rooms, every light comes from a lamp you can see (caged bulbs,
// a serving hatch, screens, a red alarm), LightVeil holes at each lamp, the glows again on top, dust in the beams.

// ---------- palette ----------
export const BD = {
  wall: '#4A5159', side: '#3D434A', dado: '#3E5A50', dadoSide: '#334A42', floor: '#33363B', floorLine: '#26282C',
  ceiling: '#1F2227', hazard: '#E0A93A', hazardDark: '#26232A', rust: '#B5533C', metal: '#6A7079', metalDark: '#4E535B',
  bunk: '#3F5F7A', bunkDark: '#2F4A60', mattress: '#C9C0AE', blanket: '#7A4A52', crate: '#8A6A48', crateDark: '#6E5238',
  screen: '#7FE0B0', alarm: '#FF4A3A', bulb: '#FFE2A8',
};

// ---------- the cast ----------
// Six of our own, glossy-ink heads with white eyes (the kit's ink option). Identity = a hair or hat shell + a garment
// colour + one accessory. The hero wears teal (never yellow) and a rust beanie.
export const BUNKER = {
  /** Juno, the hero: teal hoodie, rust beanie. */
  juno: inkLook({ jacket: '#2FA8A0', hat: 'beanie', hatC: '#C8553D' }),
  /** Tavi, Juno's friend, runs the radio: purple jacket, buns, a headset. */
  tavi: inkLook({ jacket: '#7A5CC4', hairdo: 'buns', hair: '#3A2620', strings: '#E9C46A' }),
  /** Old Bram, keeper of the stores: grey cardigan, white hair, round glasses, a key ring. */
  bram: inkLook({ jacket: '#7C766A', hairdo: 'flat', hair: '#D8D4CC', leg: '#3A3A44', strings: '#7C766A' }),
  /** Director Osei, runs the shelter: navy uniform, combed-back hair, a red armband, a clipboard. */
  osei: inkLook({ jacket: '#2E3A55', extra: 'suit', hair: '#1E1820', leg: '#232A3E' }),
  /** Dex, the engineer: olive overalls, an orange hard hat. */
  dex: inkLook({ jacket: '#5E6E46', leg: '#4C5A38', strings: '#5E6E46' }),
  /** Pim, Juno's little brother (draw at about 0.68 of the others): coral hoodie, a puff of hair. */
  pim: inkLook({ jacket: '#E07A62', hairdo: 'puff', hair: '#4A3020' }),
};
export type BunkerName = keyof typeof BUNKER;
/** Which accessories each one wears (drawn by <Person>). */
export const GEAR: Record<BunkerName, Gear[]> = {
  juno: [], tavi: ['headset'], bram: ['roundGlasses', 'keys'], osei: ['armband'], dex: ['hardhat'], pim: [],
};
export const NAMES: Record<BunkerName, string> = { juno: 'JUNO', tavi: 'TAVI', bram: 'BRAM', osei: 'OSEI', dex: 'DEX', pim: 'PIM' };
/** Kid scale for Pim relative to the others. */
export const PIM_K = 0.68;

/** The head goes grey (dread, sick) or red (anger, embarrassment); 0..1 blends it in. */
export const mood = (look: Look, kind: 'grey' | 'red', k = 1): Look => {
  if (k <= 0) return look;
  const to = kind === 'grey' ? '#8D929B' : '#C8343E';
  const mix = (a: string, b: string) => {
    const p = (h: string) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
    const A = p(a), B = p(b);
    return `#${A.map((v, i) => Math.round(lerp(v, B[i], k)).toString(16).padStart(2, '0')).join('')}`;
  };
  const skin = mix(look.skin, to);
  return { ...look, skin, hand: skin, limb: skin, skinShade: mix(look.skinShade, to) };
};

// ---------- accessories ----------
export type Gear = 'headset' | 'roundGlasses' | 'keys' | 'armband' | 'hardhat' | 'clipboard';

/** The rig's head space: the same transforms the rig uses for the head, so a hat or glasses stays on through turns,
 *  tilts, squash and tumbles. `face` adds the face's slide toward the facing direction. */
const HeadSpace: React.FC<{ pose: Pose; face?: boolean; children: React.ReactNode }> = ({ pose, face, children }) => {
  const ay = Math.min(1, Math.abs(pose.yaw));
  return (
    <g transform={`translate(${pose.x} ${pose.y}) scale(${pose.scale}) rotate(${pose.spin} 0 -90)`}>
      <g transform={`translate(0 ${LEG_LEN}) scale(${1 + 0.6 * pose.squash} ${1 - pose.squash}) translate(0 ${-LEG_LEN})`}>
        <g transform={`rotate(${pose.tilt}) rotate(${pose.headTilt} 0 ${HEAD.y + 40})`}>
          <g transform={face ? `translate(${pose.yaw * 30} 0) scale(${1 - 0.28 * ay} 1)` : `translate(${-pose.yaw * 14} 0)`}>{children}</g>
        </g>
      </g>
    </g>
  );
};
/** Torso space (for things on the chest or arm). */
const BodySpace: React.FC<{ pose: Pose; children: React.ReactNode }> = ({ pose, children }) => (
  <g transform={`translate(${pose.x} ${pose.y}) scale(${pose.scale}) rotate(${pose.spin} 0 -90)`}>
    <g transform={`translate(0 ${LEG_LEN}) scale(${1 + 0.6 * pose.squash} ${1 - pose.squash}) translate(0 ${-LEG_LEN})`}>
      <g transform={`rotate(${pose.tilt}) translate(${pose.yaw * 6} 0)`}>{children}</g>
    </g>
  </g>
);

const LINE = '#121019';
export const GearOn: React.FC<{ pose: Pose; gear: Gear[] }> = ({ pose, gear }) => {
  const y = HEAD.y;
  const back = !!pose.back;
  return (
    <g>
      {gear.includes('hardhat') ? (
        <HeadSpace pose={pose}>
          <path d={`M -66 ${y - 14} Q -68 ${y - 92} 0 ${y - 94} Q 68 ${y - 92} 66 ${y - 14} Z`} fill="#E8833A" stroke={LINE} strokeWidth={4} />
          <path d={`M -8 ${y - 92} L -8 ${y - 20} M 8 ${y - 92} L 8 ${y - 20}`} stroke="#C96A26" strokeWidth={6} />
          <path d={`M -80 ${y - 10} Q 0 ${y - 30} 80 ${y - 10} L 80 ${y - 2} Q 0 ${y - 20} -80 ${y - 2} Z`} fill="#E8833A" stroke={LINE} strokeWidth={4} />
          <path d={`M -44 ${y - 74} Q -20 ${y - 88} 6 ${y - 88}`} stroke="#FFFFFF" strokeWidth={5} opacity={0.45} fill="none" strokeLinecap="round" />
        </HeadSpace>
      ) : null}
      {gear.includes('headset') ? (
        <HeadSpace pose={pose}>
          <path d={`M -66 ${y + 4} Q -70 ${y - 86} 0 ${y - 88} Q 70 ${y - 86} 66 ${y + 4}`} stroke="#2A2A33" strokeWidth={9} fill="none" />
          {[-1, 1].map((s) => (Math.abs(pose.yaw) > 0.7 && Math.sign(pose.yaw) === -s ? null : (
            <rect key={s} x={s * 66 - 14} y={y - 16} width={28} height={40} rx={12} fill="#3A3A46" stroke={LINE} strokeWidth={4} />
          )))}
          {back ? null : <path d={`M 66 ${y + 18} Q 54 ${y + 52} 18 ${y + 50}`} stroke="#2A2A33" strokeWidth={5} fill="none" strokeLinecap="round" />}
          {back ? null : <circle cx={16} cy={y + 50} r={7} fill="#2A2A33" />}
        </HeadSpace>
      ) : null}
      {gear.includes('roundGlasses') && !back ? (
        <HeadSpace pose={pose} face>
          {[-21, 21].map((cx) => <circle key={cx} cx={cx} cy={y - 4} r={19} fill="none" stroke="#F4F1EA" strokeWidth={4.5} />)}
          <path d={`M -3 ${y - 6} Q 0 ${y - 10} 3 ${y - 6}`} stroke="#F4F1EA" strokeWidth={4} fill="none" />
        </HeadSpace>
      ) : null}
      {gear.includes('armband') ? (
        <BodySpace pose={pose}>
          <rect x={-56} y={-96} width={22} height={16} rx={3} fill="#C8343E" stroke={LINE} strokeWidth={3} transform={`rotate(${-pose.armL.a * 0.3} -45 -100)`} />
          {back ? null : <circle cx={20} cy={-78} r={7} fill="#E9C46A" stroke={LINE} strokeWidth={2.5} />}
        </BodySpace>
      ) : null}
      {gear.includes('keys') && !back ? (
        <BodySpace pose={pose}>
          <path d="M 26 -20 Q 30 -6 26 6" stroke="#B8BEC4" strokeWidth={3} fill="none" />
          <circle cx={26} cy={10} r={8} fill="none" stroke="#C9B48A" strokeWidth={4} />
          <rect x={22} y={16} width={6} height={16} rx={2} fill="#C9B48A" />
          <rect x={30} y={14} width={5} height={13} rx={2} fill="#B8BEC4" />
        </BodySpace>
      ) : null}
    </g>
  );
};

/** One of the cast, by name, with their accessories. `moodKind` + `moodK` tint the head. */
export const Person: React.FC<{ who: BunkerName; pose: Pose; shadow?: number; rimId?: string; moodKind?: 'grey' | 'red'; moodK?: number; extra?: Gear[] }> = ({
  who, pose, shadow = 0.5, rimId = 'soft', moodKind, moodK = 0, extra = [],
}) => {
  const look = moodKind ? mood(BUNKER[who], moodKind, moodK) : BUNKER[who];
  return (
    <g>
      <Hero look={look} pose={pose} shadow={shadow} rimId={rimId} />
      <GearOn pose={pose} gear={[...GEAR[who], ...extra]} />
      {who === 'osei' && !pose.back ? <Clipboard pose={pose} /> : null}
    </g>
  );
};

/** Osei's clipboard, held in the left hand. */
const Clipboard: React.FC<{ pose: Pose }> = ({ pose }) => (
  <BodySpace pose={pose}>
    {(() => {
      const r = (pose.armL.a * Math.PI) / 180;
      const hx = -42 - Math.sin(r) * 110;
      const hy = -108 + Math.cos(r) * 110;
      return (
        <g transform={`translate(${hx} ${hy}) rotate(-8)`}>
          <rect x={-26} y={-44} width={52} height={70} rx={4} fill="#9A7A52" stroke={LINE} strokeWidth={3} />
          <rect x={-20} y={-36} width={40} height={56} fill="#F4F1EA" />
          {[0, 1, 2, 3].map((k) => <rect key={k} x={-15} y={-28 + k * 12} width={30 - (k % 2) * 8} height={4} fill="#8A8E96" />)}
          <rect x={-10} y={-50} width={20} height={10} rx={3} fill="#B8BEC4" stroke={LINE} strokeWidth={2} />
        </g>
      );
    })()}
  </BodySpace>
);

/** A shelter crowd: the kit's crowd (6–12 hues, breathing and glancing on their own), the same seed = the same faces. */
export const ShelterCrowd: React.FC<{ rows: CrowdRow[]; t: number; seed?: number; react?: number; calm?: boolean; sleep?: boolean; expr?: Pose['expr']; skip?: (x: number, row: number) => boolean }> = (p) => (
  <Crowd {...p} />
);
export { kidLook, standAt };

// ---------- inner-state marks ----------
/** Purple worry rings round the head (dread building). */
export const WorryRings: React.FC<{ x: number; y: number; t: number; s?: number }> = ({ x, y, t, s = 1 }) => (
  <g>
    {[0, 1, 2].map((i) => {
      const k = ((t / 24 + i / 3) % 1);
      return <ellipse key={i} cx={x} cy={y} rx={(70 + 70 * k) * s} ry={(26 + 26 * k) * s} fill="none" stroke="#9A6AD6" strokeWidth={6 * s} opacity={0.8 * (1 - k)} />;
    })}
  </g>
);
/** Shout arcs out of the mouth side (dir 1 = right). */
export const ShoutArcs: React.FC<{ x: number; y: number; t: number; dir?: 1 | -1; s?: number; color?: string }> = ({ x, y, t, dir = 1, s = 1, color = '#F4F1EA' }) => (
  <g>
    {[0, 1, 2].map((i) => {
      const k = clamp(t / 6 - i * 0.25);
      const r = (30 + i * 26) * s;
      return <path key={i} d={`M ${x + dir * r * 0.7} ${y - r * 0.7} Q ${x + dir * r * 1.05} ${y} ${x + dir * r * 0.7} ${y + r * 0.7}`} stroke={color} strokeWidth={7 * s} fill="none" strokeLinecap="round" opacity={k} />;
    })}
  </g>
);
/** Z's rising (asleep). */
export const Zzz: React.FC<{ x: number; y: number; t: number; s?: number }> = ({ x, y, t, s = 1 }) => (
  <g fontFamily={FONT.ui} fontWeight={800} fill="#CFE0FF">
    {[0, 1, 2].map((i) => {
      const k = (t / 50 + i / 3) % 1;
      return <text key={i} x={x + 30 * k * s + i * 6} y={y - 90 * k * s} fontSize={(26 + 22 * k) * s} opacity={Math.sin(k * Math.PI)}>Z</text>;
    })}
  </g>
);
/** Blue tear drops falling from both eyes (head centre x, eye line y, scale s). */
export const Tears: React.FC<{ x: number; y: number; t: number; s?: number }> = ({ x, y, t, s = 1 }) => (
  <g>
    {[-1, 1].map((sd) => {
      const k = (t / 14 + (sd > 0 ? 0.5 : 0)) % 1;
      const px = x + sd * 24 * s;
      const py = y + (18 + 60 * k) * s;
      return <path key={sd} d={`M ${px} ${py - 12 * s} Q ${px + 9 * s} ${py + 2 * s} ${px} ${py + 8 * s} Q ${px - 9 * s} ${py + 2 * s} ${px} ${py - 12 * s} Z`} fill="#6FB6FF" opacity={1 - k} />;
    })}
  </g>
);
/** A ring flash behind the head (a realisation). */
export const RingFlash: React.FC<{ x: number; y: number; t: number; s?: number }> = ({ x, y, t, s = 1 }) => {
  const k = easeOut(clamp(t / 10));
  return <circle cx={x} cy={y} r={(60 + 140 * k) * s} fill="none" stroke="#FFF1C8" strokeWidth={14 * s * (1 - k) + 1} opacity={1 - k} />;
};
/** Where a pose's head centre is in world space (for marks). */
export const headAt = (p: Pose) => ({ x: p.x + Math.sin((p.tilt * Math.PI) / 180) * -HEAD.y * p.scale, y: p.y + HEAD.y * p.scale, s: p.scale });

// ---------- shared set pieces ----------
const hz = (r: Room, u0: number, u1: number, v0: number, v1: number, w: number, n = 8) => {
  // hazard stripes on a back-wall band
  const out: React.ReactNode[] = [<polygon key="b" points={r.Q([[u0, v0, w], [u1, v0, w], [u1, v1, w], [u0, v1, w]])} fill={BD.hazard} />];
  for (let i = 0; i < n; i++) {
    const a = u0 + ((u1 - u0) * i) / n;
    const d = (u1 - u0) / n / 2;
    out.push(<polygon key={i} points={r.Q([[a, v0, w], [a + d, v0, w], [a + d * 0.4, v1, w], [a - d * 0.6, v1, w]].map(([u, v, ww]) => [Math.max(u0, Math.min(u1, u)), v, ww]) as [number, number, number][])} fill={BD.hazardDark} />);
  }
  return out;
};

/** Painted shell: concrete wall above an olive dado, a rust pipe pair along the ceiling line, a dark floor grid. */
export const BunkerShell: React.FC<{ r: Room; id: string; dadoV?: number; pipes?: boolean }> = ({ r, id, dadoV = 0.6, pipes = true }) => {
  const { Q } = r;
  return (
    <g>
      <RoomShell r={r} id={id} floor="tiles" wall={BD.wall} side={BD.side} floorC={BD.floor} ceiling={BD.ceiling} lines={BD.floorLine} />
      <polygon points={Q([[0, dadoV, 0], [1, dadoV, 0], [1, 0.965, 0], [0, 0.965, 0]])} fill={BD.dado} />
      <polygon points={Q([[0, dadoV, 0], [0, dadoV, 1], [0, 0.965, 1], [0, 0.965, 0]])} fill={BD.dadoSide} />
      <polygon points={Q([[1, dadoV, 0], [1, dadoV, 1], [1, 0.965, 1], [1, 0.965, 0]])} fill={BD.dadoSide} />
      <polygon points={Q([[0, dadoV - 0.012, 0], [1, dadoV - 0.012, 0], [1, dadoV, 0], [0, dadoV, 0]])} fill={BD.rust} opacity={0.8} />
      {pipes
        ? [0.05, 0.1].map((v, i) => (
            <g key={i}>
              <polygon points={Q([[0, v, 0], [1, v, 0], [1, v + 0.022, 0], [0, v + 0.022, 0]])} fill={i ? BD.rust : BD.metal} />
              <polygon points={Q([[0, v, 0], [0, v, 1], [0, v + 0.022, 1], [0, v + 0.022, 0]])} fill={i ? '#94442F' : BD.metalDark} />
              <polygon points={Q([[1, v, 0], [1, v, 1], [1, v + 0.022, 1], [1, v + 0.022, 0]])} fill={i ? '#94442F' : BD.metalDark} />
            </g>
          ))
        : null}
    </g>
  );
};

/** A caged work lamp hanging over the floor point (u, w): wire, cage, bulb, cone and glow. */
export const CageLamp: React.FC<{ r: Room; u: number; w: number; v?: number; t: number; on?: number; cone?: number }> = ({ r, u, w, v = 0.22, t, on = 1, cone = 0.3 }) => {
  const top = r.P(u, 0, w);
  const b = r.P(u, v, w);
  const k = r.s(w) / r.s(0.42);
  const flick = on * (0.92 + 0.08 * Math.sin(t * 0.9 + u * 40));
  return (
    <g transform={`rotate(${Math.sin(t / 30 + u * 7) * 1.0} ${top.x} ${top.y})`}>
      <path d={`M ${top.x} ${top.y} L ${b.x} ${b.y - 26 * k}`} stroke="#121014" strokeWidth={3} />
      <rect x={b.x - 10 * k} y={b.y - 30 * k} width={20 * k} height={10 * k} fill="#2A2830" />
      <ellipse cx={b.x} cy={b.y - 4 * k} rx={13 * k} ry={17 * k} fill={on > 0.1 ? BD.bulb : '#5A5650'} />
      {[-10, -3, 4, 11].map((dx) => <path key={dx} d={`M ${b.x + dx * k} ${b.y - 20 * k} Q ${b.x + dx * 1.7 * k} ${b.y - 2 * k} ${b.x + dx * k} ${b.y + 14 * k}`} stroke="#2A2830" strokeWidth={2.5} fill="none" />)}
      {on > 0.1 ? <Cone d={`M ${b.x - 16 * k} ${b.y + 10 * k} L ${b.x + 16 * k} ${b.y + 10 * k} L ${b.x + 230 * k} ${b.y + 520 * k} L ${b.x - 230 * k} ${b.y + 520 * k} Z`} o={cone * flick} /> : null}
      {on > 0.1 ? <Glow x={b.x} y={b.y} r={200 * k} o={0.6 * flick} /> : null}
    </g>
  );
};
export const cageLight = (r: Room, u: number, w: number, v = 0.22): [number, number, number] => {
  const b = r.P(u, v, w);
  return [b.x, b.y + 30, 440 * (r.s(w) / r.s(0.42))];
};

/** A steel door with hazard stripes round it on the back wall (u0..u1), optional little lit window. */
const BulkDoor: React.FC<{ r: Room; u0: number; u1: number; v0?: number; lit?: boolean }> = ({ r, u0, u1, v0 = 0.36, lit = true }) => {
  const { Q, P } = r;
  const m = 0.018;
  const a = P(u0 + 0.05, v0 + 0.08, 0);
  const b = P(u1 - 0.05, v0 + 0.2, 0);
  return (
    <g>
      {hz(r, u0 - m, u1 + m, v0 - 0.035, 1, 0, 10)}
      <polygon points={Q([[u0, v0, 0], [u1, v0, 0], [u1, 1, 0], [u0, 1, 0]])} fill={BD.metalDark} />
      <polygon points={Q([[u0 + 0.01, v0 + 0.01, 0], [u1 - 0.01, v0 + 0.01, 0], [u1 - 0.01, 0.99, 0], [u0 + 0.01, 0.99, 0]])} fill={BD.metal} />
      <rect x={a.x} y={a.y} width={b.x - a.x} height={b.y - a.y} rx={6} fill={lit ? '#2E3E4A' : '#1E2228'} stroke="#2A2830" strokeWidth={4} />
      {lit ? <rect x={a.x + 4} y={a.y + 4} width={(b.x - a.x) * 0.35} height={b.y - a.y - 8} fill="#7FB4D6" opacity={0.35} /> : null}
      {(() => {
        const h = P(u1 - 0.035, 0.68, 0);
        return <rect x={h.x - 6} y={h.y - 22} width={12} height={44} rx={5} fill="#2A2830" />;
      })()}
    </g>
  );
};

/** A small framed notice on the back wall (our own signs: arrows, a number, bars). */
const Notice: React.FC<{ x: number; y: number; w: number; text?: string; color?: string }> = ({ x, y, w, text, color = '#C8343E' }) => (
  <g>
    <rect x={x} y={y} width={w} height={w * 0.7} fill="#D8D2C2" stroke="#2A2830" strokeWidth={4} />
    <rect x={x + 6} y={y + 6} width={w * 0.3} height={w * 0.7 - 12} fill={color} />
    {[0, 1, 2].map((k) => <rect key={k} x={x + w * 0.42} y={y + 12 + k * w * 0.16} width={w * (0.48 - k * 0.1)} height={w * 0.07} fill="#4A4E56" />)}
    {text ? <text x={x + w * 0.18} y={y + w * 0.47} textAnchor="middle" fontFamily={FONT.ui} fontWeight={800} fontSize={w * 0.26} fill="#F4F1EA">{text}</text> : null}
  </g>
);

/** A vent grille on the back wall. */
const Vent: React.FC<{ x: number; y: number; w: number; h: number; t: number }> = ({ x, y, w, h, t }) => (
  <g>
    <rect x={x} y={y} width={w} height={h} rx={4} fill="#2C3036" stroke="#1E2024" strokeWidth={4} />
    {Array.from({ length: 6 }).map((_, i) => <rect key={i} x={x + 6} y={y + 6 + i * ((h - 12) / 6)} width={w - 12} height={(h - 12) / 12} fill="#4A5058" />)}
    <path d={`M ${x + w + 4} ${y + h * 0.3} q 14 ${Math.sin(t / 6) * 6} 28 0`} stroke="#9AA3AE" strokeWidth={2} opacity={0.4} fill="none" />
  </g>
);

/** Lights out: the room sinks to near-black navy (k 0..1). */
export const Blackout: React.FC<{ k: number }> = ({ k }) =>
  k > 0 ? <rect x={-1500} y={-1500} width={5000} height={4500} fill="#03050C" opacity={0.86 * k} /> : null;
/** Juno's dark sight: the dark lifts to a cold teal picture with bright edges (k 0..1). Draw it over a dark set. */
export const DarkSight: React.FC<{ k: number; t: number }> = ({ k, t }) =>
  k > 0 ? (
    <g>
      <rect x={-1500} y={-1500} width={5000} height={4500} fill="#2FA8A0" opacity={0.12 * k} style={{ mixBlendMode: 'screen' }} />
      <rect x={-1500} y={-1500} width={5000} height={4500} fill="#0A2A30" opacity={0.25 * k} style={{ mixBlendMode: 'multiply' }} />
      {Array.from({ length: 6 }).map((_, i) => <rect key={i} x={-1500} y={((t * 9 + i * 190) % 1300) - 100} width={5000} height={2} fill="#9FF0E8" opacity={0.08 * k} />)}
    </g>
  ) : null;
const RedVeil: React.FC<{ k: number }> = ({ k }) =>
  k > 0 ? <rect x={-1500} y={-1500} width={5000} height={4500} fill="#5A0010" opacity={0.4 * k} style={{ mixBlendMode: 'multiply' }} /> : null;
const NightVeil: React.FC<{ k: number }> = ({ k }) =>
  k > 0 ? <rect x={-1500} y={-1500} width={5000} height={4500} fill="#0E1838" opacity={0.55 * k} style={{ mixBlendMode: 'multiply' }} /> : null;

// ---------- set 1: the bunk dorm ----------
// Triple bunks along both side walls running into depth, lockers and the door on the back wall, two caged lamps down
// the aisle. Characters stand in the aisle (u 0.35–0.65) or sit on a bottom bunk with bunkSit(). `night` dims it to
// one lamp and a cool wash; sleepers lie in the bunks.
export const DORM = makeRoom({ x: 960, y: 470 }, { x0: 700, x1: 1220, y0: 330, y1: 640 }, 4.2);
const BUNK_W = [0.06, 0.31, 0.56]; // bunk back edges in depth, far to near (each bunk is 0.18 deep)
export const bunkSit = (side: -1 | 1, i: number) => {
  const r = DORM;
  const u = side < 0 ? 0.14 : 0.86;
  const w = BUNK_W[i] + 0.1;
  const p = r.P(u, 0.84, w);
  return { x: p.x, y: p.y, s: (0.5 * (r.back.y1 - r.back.y0) * r.s(w)) / 378 };
};
const Bunk: React.FC<{ side: -1 | 1; w0: number; t: number; sleepers?: number; seed: number }> = ({ side, w0, t, sleepers = 0, seed }) => {
  const r = DORM;
  const u0 = side < 0 ? 0 : 0.76;
  const u1 = side < 0 ? 0.24 : 1;
  const w1 = w0 + 0.18;
  const levels = [0.84, 0.56, 0.28];
  const post = (u: number, w: number) => {
    const a = r.P(u, 0.05, w);
    const b = r.P(u, 1, w);
    const k = r.s(w);
    return <rect key={`${u}-${w}`} x={a.x - 4 * k} y={a.y} width={8 * k} height={b.y - a.y} fill={BD.bunkDark} />;
  };
  const inner = side < 0 ? u1 : u0;
  return (
    <g>
      <FloorShadow r={r} u={[u0, u1]} w={[w0, w1]} o={0.4} />
      {post(inner, w0)}
      {levels.map((v, i) => {
        const sleeping = i < sleepers && rnd(seed, i) < 0.8;
        return (
          <g key={i}>
            <Box r={r} u={[u0, u1]} v={[v, v + 0.035]} w={[w0, w1]} front={BD.bunk} side={BD.bunkDark} top={BD.mattress} />
            <polygon points={r.Q([[u0, v - 0.025, w0 + 0.02], [u1, v - 0.025, w0 + 0.02], [u1, v, w0 + 0.02], [u0, v, w0 + 0.02]].map(([u, vv, w]) => [u, vv, w]) as [number, number, number][])} fill={BD.mattress} />
            {/* pillow at the back end, a blanket folded or over a sleeper */}
            <polygon points={r.Q([[u0 + 0.02, v - 0.04, w0 + 0.01], [u1 - 0.02, v - 0.04, w0 + 0.01], [u1 - 0.02, v - 0.01, w0 + 0.04], [u0 + 0.02, v - 0.01, w0 + 0.04]])} fill="#E8E2D2" />
            {sleeping ? (
              <g>
                <polygon points={r.Q([[u0 + 0.01, v - 0.06, w0 + 0.05], [u1 - 0.01, v - 0.06, w0 + 0.05], [u1 - 0.01, v - 0.01, w1 - 0.01], [u0 + 0.01, v - 0.01, w1 - 0.01]])} fill={[BD.blanket, '#4A6A5A', '#5A5A7A'][i % 3]} />
                {(() => {
                  const h = r.P((u0 + u1) / 2, v - 0.035, w0 + 0.035);
                  const k = r.s(w0 + 0.035);
                  return <circle cx={h.x} cy={h.y - 13 * k + Math.sin(t / 20 + seed + i) * 1.2 * k} r={13 * k} fill="#211F2A" />;
                })()}
              </g>
            ) : (
              <polygon points={r.Q([[u0 + 0.01, v - 0.03, w1 - 0.06], [u1 - 0.01, v - 0.03, w1 - 0.06], [u1 - 0.01, v - 0.005, w1 - 0.01], [u0 + 0.01, v - 0.005, w1 - 0.01]])} fill={[BD.blanket, '#4A6A5A', '#5A5A7A'][(i + seed) % 3]} />
            )}
          </g>
        );
      })}
      {post(inner, w1)}
      {/* a ladder at the near end */}
      {(() => {
        const a = r.P(inner, 0.28, w1 - 0.02);
        const b = r.P(inner, 0.84, w1 - 0.02);
        const k = r.s(w1);
        return (
          <g stroke={BD.metal} strokeWidth={4 * k}>
            {[0.3, 0.45, 0.6, 0.75].map((f) => <path key={f} d={`M ${a.x - side * 0} ${lerp(a.y, b.y, f)} L ${a.x + side * -18 * k} ${lerp(a.y, b.y, f)}`} />)}
          </g>
        );
      })()}
    </g>
  );
};
export const Dorm: React.FC<{ t: number; id?: string; night?: number; sleepers?: number; veil?: number; red?: number; lit?: number; sight?: number }> = ({ t, id = 'dorm', night = 0, sleepers = 0, veil = 0.5, red = 0, lit = 1, sight = 0 }) => {
  const r = DORM;
  const B = r.back;
  const lamps: [number, number][] = [[0.5, 0.3], [0.5, 0.75]];
  return (
    <g>
      <BunkerShell r={r} id={id} dadoV={0.62} />
      {/* back wall: lockers, the door, a clock, a notice */}
      {[0, 1, 2].map((i) => (
        <g key={i}>
          <Box r={r} u={[0.04 + i * 0.075, 0.11 + i * 0.075]} v={[0.42, 1]} w={[0, 0.06]} front={['#5E7468', '#6A6E78', '#5E7468'][i]} side="#3E4A44" />
          {(() => {
            const p = r.P(0.075 + i * 0.075, 0.5, 0.06);
            return <g>{[0, 1, 2].map((k) => <rect key={k} x={p.x - 14} y={p.y + k * 8} width={28} height={3} fill="#2E3632" />)}<rect x={p.x + 10} y={p.y + 44} width={5} height={16} rx={2} fill="#C9B48A" /></g>;
          })()}
        </g>
      ))}
      <BulkDoor r={r} u0={0.42} u1={0.62} v0={0.3} />
      <WallClock x={r.P(0.8, 0.22, 0).x} y={r.P(0.8, 0.22, 0).y} r={22} t={t} />
      <Notice x={r.P(0.74, 0.4, 0).x} y={r.P(0.74, 0.4, 0).y} w={64} text="B2" color="#3E7CC4" />
      {/* bunks, far first */}
      {BUNK_W.map((w, i) => (
        <g key={w}>
          <Bunk side={-1} w0={w} t={t} sleepers={sleepers} seed={i * 3 + 1} />
          <Bunk side={1} w0={w} t={t} sleepers={sleepers} seed={i * 3 + 2} />
        </g>
      ))}
      {lamps.map(([u, w], i) => <CageLamp key={i} r={r} u={u} w={w} t={t} on={(night > 0.5 && i === 1 ? 0 : 1) * lit} />)}
      {/* a reading lamp on a bottom bunk (the warm spot at night) */}
      {(() => {
        const p = r.P(0.2, 0.84, 0.66);
        return <g><rect x={p.x - 8} y={p.y - 36} width={16} height={34} fill="#2A2830" /><path d={`M ${p.x - 18} ${p.y - 36} L ${p.x + 18} ${p.y - 36} L ${p.x + 10} ${p.y - 58} L ${p.x - 10} ${p.y - 58} Z`} fill="#F2C08A" /><Glow x={p.x} y={p.y - 44} r={170} o={0.55} /></g>;
      })()}
      <LightVeil id={`${id}veil`} lights={[...lamps.filter((_, i) => !(night > 0.5 && i === 1)).map(([u, w]) => cageLight(r, u, w)), [r.P(0.2, 0.84, 0.66).x, r.P(0.2, 0.84, 0.66).y - 44, 260]]} o={veil + 0.25 * night} />
      {lamps.map(([u, w], i) => (night > 0.5 && i === 1 ? null : <Glow key={`g${i}`} x={cageLight(r, u, w)[0]} y={cageLight(r, u, w)[1] - 30} r={220} o={0.3} />))}
      <Dust t={t} seed={41} x0={B.x0 + 40} y0={B.y0 + 40} w={B.x1 - B.x0 - 80} h={520} n={30} />
      <Blackout k={(1 - lit) * (1 - 0.75 * sight)} />
      <DarkSight k={sight} t={t} />
      <NightVeil k={night * (1 - 0.9 * sight)} />
      <RedVeil k={red} />
    </g>
  );
};

// ---------- set 2: the canteen ----------
// Long steel tables running toward the camera, a serving hatch with warm light in the back wall, the soup pot, a
// menu board with today's ration, two caged lamps. Crowd rows go behind the tables (rowAt-style on CANTEEN).
export const CANTEEN = makeRoom({ x: 960, y: 450 }, { x0: 440, x1: 1480, y0: 250, y1: 660 }, 3.6);
export const canteenRow = (w: number, u0: number, u1: number, n: number, k = 0.5, back = false): CrowdRow => {
  const r = CANTEEN;
  const a = r.P(u0, 1, w);
  const b = r.P(u1, 1, w);
  return { y: a.y, s: (k * (r.back.y1 - r.back.y0) * r.s(w)) / 378, x0: a.x, x1: b.x, n, back };
};
export const canteenFeet = (u: number, w: number, k = 0.5) => {
  const r = CANTEEN;
  const p = r.P(u, 1, w);
  return { x: p.x, y: p.y, s: (k * (r.back.y1 - r.back.y0) * r.s(w)) / 378 };
};
export const CANTEEN_TABLES = [0.16, 0.44, 0.72];
/** One long table (draw it after the people behind it): top at v 0.8, u0..u0+0.12, from w0 to w1. */
export const CanteenTable: React.FC<{ u0: number; w0?: number; w1?: number; trays?: boolean; seed?: number }> = ({ u0, w0 = 0.2, w1 = 1.05, trays = true, seed = 1 }) => {
  const r = CANTEEN;
  return (
    <g>
      <FloorShadow r={r} u={[u0, u0 + 0.12]} w={[w0, w1]} o={0.35} />
      <Box r={r} u={[u0, u0 + 0.12]} v={[0.8, 0.83]} w={[w0, w1]} front="#8E959E" side="#6A7079" top="#B8BEC6" rim />
      {trays
        ? [0.3, 0.48, 0.66, 0.84].map((w, k) => (rnd(seed, k) < 0.75 ? (
            <g key={k}>
              <polygon points={r.Q([[u0 + 0.015, 0.8, w], [u0 + 0.055, 0.8, w], [u0 + 0.055, 0.8, w + 0.06], [u0 + 0.015, 0.8, w + 0.06]])} fill="#5E6E8A" />
              {(() => {
                const c = r.P(u0 + 0.035, 0.8, w + 0.03);
                const k2 = r.s(w);
                return <ellipse cx={c.x} cy={c.y} rx={10 * k2} ry={4 * k2} fill="#C98E58" />;
              })()}
            </g>
          ) : null))
        : null}
    </g>
  );
};
export const Canteen: React.FC<{ t: number; id?: string; veil?: number; red?: number; tables?: boolean; hatch?: number; lit?: number; sight?: number; clock?: number }> = ({ t, id = 'can', veil = 0.5, red = 0, tables = false, hatch = 1, lit = 1, sight = 0, clock = 0 }) => {
  const r = CANTEEN;
  const { P, Q } = r;
  const lamps: [number, number][] = [[0.3, 0.45], [0.7, 0.45]];
  const hx0 = 0.36, hx1 = 0.64;
  const ha = P(hx0, 0.42, 0);
  const hb = P(hx1, 0.7, 0);
  return (
    <g>
      <BunkerShell r={r} id={id} dadoV={0.66} />
      {/* the serving hatch: a warm lit kitchen behind, a steel counter, the big pot */}
      <rect x={ha.x} y={ha.y} width={hb.x - ha.x} height={hb.y - ha.y} fill="#6A4A36" />
      <rect x={ha.x} y={ha.y} width={hb.x - ha.x} height={hb.y - ha.y} fill="url(#g3warm)" opacity={0.5 * hatch} />
      {[0, 1, 2, 3, 4].map((k) => <rect key={k} x={ha.x + 20 + k * ((hb.x - ha.x - 40) / 5)} y={ha.y + 24} width={30} height={40 + (k % 2) * 16} rx={4} fill={['#C98E58', '#9FB49A', '#D9C69A'][k % 3]} opacity={0.75} />)}
      <polygon points={Q([[hx0 - 0.02, 0.4, 0], [hx1 + 0.02, 0.4, 0], [hx1 + 0.02, 0.42, 0], [hx0 - 0.02, 0.42, 0]])} fill={BD.metalDark} />
      <Box r={r} u={[hx0 - 0.03, hx1 + 0.03]} v={[0.7, 1]} w={[0, 0.07]} front={BD.metal} side={BD.metalDark} top="#9AA3AE" rim />
      {(() => {
        const p = P(0.47, 0.7, 0.035);
        return (
          <g>
            <path d={`M ${p.x - 46} ${p.y} L ${p.x - 40} ${p.y - 60} L ${p.x + 40} ${p.y - 60} L ${p.x + 46} ${p.y} Z`} fill="#9AA3AE" stroke="#4E535B" strokeWidth={3} />
            <ellipse cx={p.x} cy={p.y - 60} rx={42} ry={8} fill="#B5533C" />
            {[0, 1, 2].map((i) => {
              const k = (t / 40 + i / 3) % 1;
              return <path key={i} d={`M ${p.x - 18 + i * 18} ${p.y - 70 - 80 * k} q 8 -14 0 -28`} stroke="#E8E2D2" strokeWidth={4} fill="none" opacity={0.5 * Math.sin(k * Math.PI)} strokeLinecap="round" />;
            })}
          </g>
        );
      })()}
      <Glow x={(ha.x + hb.x) / 2} y={(ha.y + hb.y) / 2} r={300} o={0.45 * hatch} />
      {/* menu board: today's ration (our own words) */}
      {(() => {
        const a = P(0.7, 0.2, 0);
        const b = P(0.92, 0.5, 0);
        return (
          <g>
            <rect x={a.x} y={a.y} width={b.x - a.x} height={b.y - a.y} fill="#2C3A34" stroke="#6A4E40" strokeWidth={8} />
            <text x={(a.x + b.x) / 2} y={a.y + 34} textAnchor="middle" fontFamily={FONT.ui} fontWeight={800} fontSize={24} fill="#E8E2D2">TODAY</text>
            {['SOUP x1', 'BREAD x1', 'WATER x2'].map((s, k) => <text key={k} x={a.x + 16} y={a.y + 66 + k * 26} fontFamily={FONT.ui} fontSize={19} fill="#CFE0C8">{s}</text>)}
          </g>
        );
      })()}
      {/* the one wall clock everyone reads the day from, over the hatch */}
      <WallClock x={P(0.5, 0.2, 0).x} y={P(0.5, 0.2, 0).y} r={30} t={clock} />
      <Vent x={P(0.1, 0.18, 0).x} y={P(0.1, 0.18, 0).y} w={110} h={64} t={t} />
      <Notice x={P(0.12, 0.42, 0).x} y={P(0.12, 0.42, 0).y} w={70} text="C" color="#3F8A5A" />
      {/* stacked water drums by the hatch */}
      {[0, 1].map((i) => <Box key={i} r={r} u={[0.67 + i * 0.07, 0.73 + i * 0.07]} v={[0.76, 1]} w={[0.02, 0.08]} front="#3E6E9A" side="#2E567A" top="#4E7EAA" />)}
      {tables ? CANTEEN_TABLES.map((u, i) => <CanteenTable key={i} u0={u} seed={i + 1} />) : null}
      {lamps.map(([u, w], i) => <CageLamp key={i} r={r} u={u} w={w} t={t + i * 9} v={0.18} on={lit} />)}
      <LightVeil id={`${id}veil`} lights={[...lamps.map(([u, w]) => cageLight(r, u, w, 0.18)), [(ha.x + hb.x) / 2, (ha.y + hb.y) / 2, 420]]} o={veil} />
      {lamps.map(([u, w], i) => <Glow key={`g${i}`} x={cageLight(r, u, w, 0.18)[0]} y={cageLight(r, u, w, 0.18)[1] - 30} r={240} o={0.3} />)}
      <Dust t={t} seed={52} x0={ha.x - 100} y0={ha.y} w={hb.x - ha.x + 200} h={420} n={34} />
      <Blackout k={(1 - lit) * (1 - 0.75 * sight)} />
      <DarkSight k={sight} t={t} />
      <RedVeil k={red} />
    </g>
  );
};

// ---------- set 3: the storeroom ----------
// Tall shelving runs down both sides into the dark, cans and crates in colour, one bare bulb and a torch-lit end;
// a step ladder and a clipboard on a nail. Characters stand in the aisle (u 0.4–0.6).
export const STORE = makeRoom({ x: 960, y: 480 }, { x0: 800, x1: 1120, y0: 360, y1: 600 }, 6);
const CAN_C = ['#C98E58', '#B5533C', '#9FB49A', '#D9C69A', '#6E8EB0', '#E0A93A', '#8A6A9A'];
const Rack: React.FC<{ side: -1 | 1; seed: number; empty?: number }> = ({ side, seed, empty = 0 }) => {
  const r = STORE;
  const u0 = side < 0 ? 0 : 0.8;
  const u1 = side < 0 ? 0.2 : 1;
  const face = side < 0 ? u1 : u0;
  const shelves = [0.18, 0.38, 0.58, 0.78, 0.98];
  const items: React.ReactNode[] = [];
  shelves.forEach((v, si) => {
    for (let k = 0; k < 14; k++) {
      const w = 0.02 + k * 0.075;
      if (rnd(seed + si, k) < empty) continue;
      const crate = rnd(seed * 3 + si, k) < 0.3;
      const p = r.P(face, v, w);
      const q = r.P(face, v, w + 0.06);
      const ks = r.s(w);
      const h = (crate ? 0.14 : 0.1 + rnd(seed, k + si) * 0.04) * (r.back.y1 - r.back.y0) * ks;
      const x0 = Math.min(p.x, q.x), x1 = Math.max(p.x, q.x);
      items.push(crate
        ? <g key={`${si}-${k}`}><rect x={x0} y={p.y - h} width={x1 - x0} height={h} fill={BD.crate} stroke={BD.crateDark} strokeWidth={2} /><path d={`M ${x0} ${p.y - h} L ${x1} ${p.y}`} stroke={BD.crateDark} strokeWidth={2} /></g>
        : <g key={`${si}-${k}`}>{[0, 1, 2].map((c) => <rect key={c} x={x0 + (c * (x1 - x0)) / 3 + 1} y={p.y - h} width={Math.max(0.5, (x1 - x0) / 3 - 2)} height={h} rx={2} fill={CAN_C[(k + si * 2 + c) % CAN_C.length]} />)}<rect x={x0} y={p.y - h * 0.6} width={x1 - x0} height={h * 0.18} fill="#F4F1EA" opacity={0.55} /></g>);
    }
  });
  return (
    <g>
      <polygon points={r.Q([[face, 0.05, 0], [face, 0.05, 1.1], [face, 1, 1.1], [face, 1, 0]])} fill="#2A2D33" />
      {items}
      {shelves.map((v) => <polygon key={v} points={r.Q([[face, v, 0], [face, v, 1.1], [face, v + 0.02, 1.1], [face, v + 0.02, 0]])} fill="#C86A3A" />)}
      {[0, 0.25, 0.5, 0.75, 1].map((w) => {
        const a = r.P(face, 0.05, w);
        const b = r.P(face, 1, w);
        return <rect key={w} x={a.x - 4 * r.s(w)} y={a.y} width={8 * r.s(w)} height={b.y - a.y} fill="#4E5A6A" />;
      })}
    </g>
  );
};
export const Storeroom: React.FC<{ t: number; id?: string; veil?: number; empty?: number; torch?: number; red?: number; lit?: number; sight?: number }> = ({ t, id = 'sto', veil = 0.55, empty = 0.1, torch = 0, red = 0, lit = 1, sight = 0 }) => {
  const r = STORE;
  const B = r.back;
  return (
    <g>
      <BunkerShell r={r} id={id} dadoV={0.6} pipes={false} />
      <BulkDoor r={r} u0={0.3} u1={0.7} v0={0.25} lit={false} />
      <Rack side={-1} seed={3} empty={empty} />
      <Rack side={1} seed={7} empty={empty} />
      {/* a step ladder and a crate in the aisle */}
      {(() => {
        const a = r.P(0.68, 0.55, 0.62);
        const b = r.P(0.74, 1, 0.66);
        return <g stroke="#B8BEC4" strokeWidth={6} strokeLinecap="round"><path d={`M ${a.x} ${a.y} L ${b.x - 30} ${b.y} M ${a.x + 8} ${a.y} L ${b.x + 10} ${b.y}`} />{[0.3, 0.55, 0.8].map((f) => <path key={f} d={`M ${lerp(a.x, b.x - 30, f)} ${lerp(a.y, b.y, f)} L ${lerp(a.x + 8, b.x + 10, f)} ${lerp(a.y, b.y, f)}`} />)}</g>;
      })()}
      <Box r={r} u={[0.24, 0.38]} v={[0.84, 1]} w={[0.7, 0.8]} front={BD.crate} side={BD.crateDark} top="#A07A50" />
      <CageLamp r={r} u={0.5} w={0.5} v={0.15} t={t} cone={0.35} on={lit} />
      {torch > 0 ? <Cone d="M 960 1100 L 1000 1100 L 1300 400 L 700 400 Z" o={0.4 * torch} /> : null}
      <LightVeil id={`${id}veil`} lights={[cageLight(r, 0.5, 0.5, 0.15), ...(torch > 0 ? [[980, 600, 420] as [number, number, number]] : [])]} o={veil} />
      <Glow x={cageLight(r, 0.5, 0.5, 0.15)[0]} y={cageLight(r, 0.5, 0.5, 0.15)[1] - 30} r={260} o={0.35 * lit} />
      <Dust t={t} seed={63} x0={B.x0 - 200} y0={B.y0 - 100} w={B.x1 - B.x0 + 400} h={520} n={40} />
      <Blackout k={(1 - lit) * (1 - 0.75 * sight)} />
      <DarkSight k={sight} t={t} />
      <RedVeil k={red} />
    </g>
  );
};

// ---------- set 4: the control room ----------
// A wall of panels with dials, screens and switches, a big lever, a periscope coming down through the ceiling, a
// desk with the radio. `alarm` pulses a red beacon over the door and washes the room.
export const CONTROL = makeRoom({ x: 960, y: 460 }, { x0: 460, x1: 1460, y0: 250, y1: 680 }, 3.4);
export const controlFeet = (u: number, w: number, k = 0.52) => {
  const r = CONTROL;
  const p = r.P(u, 1, w);
  return { x: p.x, y: p.y, s: (k * (r.back.y1 - r.back.y0) * r.s(w)) / 378 };
};
const Dialx: React.FC<{ x: number; y: number; r: number; p: number }> = ({ x, y, r, p }) => {
  const a = (-130 + 260 * p) * (Math.PI / 180);
  return (
    <g>
      <circle cx={x} cy={y} r={r} fill="#E8E2D2" stroke="#2A2830" strokeWidth={4} />
      <path d={`M ${x + Math.cos(-130 * Math.PI / 180 + 4.0) * r * 0.8} ${y + Math.sin(-130 * Math.PI / 180 + 4.0) * r * 0.8} A ${r * 0.8} ${r * 0.8} 0 0 1 ${x + r * 0.75} ${y + r * 0.3}`} stroke="#C8343E" strokeWidth={4} fill="none" opacity={0.7} />
      <path d={`M ${x} ${y} L ${x + Math.sin(a) * r * 0.8} ${y - Math.cos(a) * r * 0.8}`} stroke="#2A2830" strokeWidth={4} strokeLinecap="round" />
      <circle cx={x} cy={y} r={4} fill="#2A2830" />
    </g>
  );
};
export const ControlRoom: React.FC<{ t: number; id?: string; veil?: number; alarm?: number; lever?: number; gauge?: number; lit?: number; sight?: number; screens?: number }> = ({ t, id = 'ctl', veil = 0.5, alarm = 0, lever = 0, gauge = 0.4, lit = 1, sight = 0, screens = 1 }) => {
  const r = CONTROL;
  const { P, Q } = r;
  const pulse = alarm * (0.5 + 0.5 * Math.sin(t / 3));
  const pa = P(0.06, 0.26, 0);
  const pb = P(0.94, 0.7, 0);
  const W = pb.x - pa.x;
  const H = pb.y - pa.y;
  return (
    <g>
      <BunkerShell r={r} id={id} dadoV={0.7} />
      {/* the panel wall */}
      <rect x={pa.x} y={pa.y} width={W} height={H} fill="#5A6470" stroke="#2A2D33" strokeWidth={6} />
      {[0, 1, 2, 3].map((i) => <rect key={i} x={pa.x + 10 + i * (W / 4)} y={pa.y + 10} width={W / 4 - 20} height={H - 20} fill="#4E5864" stroke="#3A424C" strokeWidth={3} />)}
      {/* screens */}
      {[0, 1].map((i) => {
        const x = pa.x + 30 + i * (W / 4);
        const y = pa.y + 26;
        const w = W / 4 - 60;
        const h = H * 0.42;
        return (
          <g key={i}>
            <rect x={x} y={y} width={w} height={h} rx={8} fill="#123028" stroke="#1E2024" strokeWidth={5} />
            {screens < 1 ? <rect x={x} y={y} width={w} height={h} rx={8} fill="#05080A" opacity={1 - screens} /> : null}
            {i === 0
              ? <path d={Array.from({ length: 24 }).map((_, k) => `${k ? 'L' : 'M'} ${x + 10 + k * ((w - 20) / 23)} ${y + h * 0.55 + Math.sin(k * 0.9 + t / 5) * h * 0.18}`).join(' ')} stroke={BD.screen} strokeWidth={3} fill="none" />
              : <g>{[0, 1, 2].map((k) => <circle key={k} cx={x + w / 2} cy={y + h / 2} r={(k + 1) * h * 0.14} fill="none" stroke={BD.screen} strokeWidth={2} opacity={0.6} />)}<path d={`M ${x + w / 2} ${y + h / 2} L ${x + w / 2 + Math.cos(t / 12) * h * 0.42} ${y + h / 2 + Math.sin(t / 12) * h * 0.42}`} stroke={BD.screen} strokeWidth={3} /></g>}
            <rect x={x} y={y} width={w} height={h} rx={8} fill={BD.screen} opacity={0.08} />
          </g>
        );
      })}
      {/* dials and switches */}
      {[0, 1, 2].map((k) => <Dialx key={k} x={pa.x + W * 0.56 + k * 62} y={pa.y + H * 0.22} r={26} p={k === 1 ? gauge : 0.3 + 0.1 * k + 0.04 * Math.sin(t / 9 + k)} />)}
      {Array.from({ length: 10 }).map((_, k) => (
        <g key={k}>
          <rect x={pa.x + W * 0.53 + (k % 5) * 40} y={pa.y + H * 0.52 + Math.floor(k / 5) * 46} width={22} height={34} rx={4} fill="#2A2D33" />
          <rect x={pa.x + W * 0.53 + (k % 5) * 40 + 5} y={pa.y + H * 0.52 + Math.floor(k / 5) * 46 + (rnd(5, k) < 0.5 ? 4 : 16)} width={12} height={14} rx={3} fill="#D8D2C2" />
          <circle cx={pa.x + W * 0.53 + (k % 5) * 40 + 11} cy={pa.y + H * 0.52 + Math.floor(k / 5) * 46 - 8} r={4} fill={rnd(7, k) < 0.6 ? '#4CFF7A' : '#FF8A3D'} opacity={0.6 + 0.4 * Math.sin(t / 4 + k)} />
        </g>
      ))}
      {/* the big lever on the right panel */}
      {(() => {
        const bx = pa.x + W * 0.88;
        const by = pa.y + H * 0.7;
        const ang = -35 + 70 * lever;
        return (
          <g>
            {hz(r, 0.83, 0.93, 0.5, 0.53, 0, 5)}
            <rect x={bx - 40} y={by - 14} width={80} height={28} rx={6} fill="#2A2D33" />
            <g transform={`rotate(${ang} ${bx} ${by})`}>
              <rect x={bx - 7} y={by - 120} width={14} height={120} rx={6} fill="#B8BEC4" stroke="#2A2830" strokeWidth={3} />
              <circle cx={bx} cy={by - 124} r={18} fill="#C8343E" stroke="#2A2830" strokeWidth={4} />
            </g>
          </g>
        );
      })()}
      {/* desk with the radio */}
      <FloorShadow r={r} u={[0.18, 0.62]} w={[0.22, 0.38]} />
      <Box r={r} u={[0.18, 0.62]} v={[0.76, 1]} w={[0.22, 0.38]} front="#5E5A54" side="#4A4640" top="#7A746A" rim />
      {(() => {
        const p = P(0.3, 0.76, 0.3);
        const k = r.s(0.3);
        return (
          <g>
            <rect x={p.x - 60 * k} y={p.y - 46 * k} width={120 * k} height={46 * k} rx={6} fill="#3A4A3E" stroke="#1E2024" strokeWidth={3} />
            <rect x={p.x - 50 * k} y={p.y - 38 * k} width={50 * k} height={18 * k} fill="#E9C46A" opacity={0.8} />
            {[0, 1].map((i) => <circle key={i} cx={p.x + (18 + i * 26) * k} cy={p.y - 24 * k} r={9 * k} fill="#1E2024" />)}
            <path d={`M ${p.x + 50 * k} ${p.y - 46 * k} L ${p.x + 70 * k} ${p.y - 120 * k}`} stroke="#1E2024" strokeWidth={3} />
          </g>
        );
      })()}
      {/* periscope */}
      {(() => {
        const a = P(0.76, 0, 0.5);
        const b = P(0.76, 0.5, 0.5);
        const k = r.s(0.5);
        return (
          <g>
            <rect x={a.x - 14 * k} y={a.y - 200} width={28 * k} height={b.y - a.y + 200} fill={BD.metal} />
            <rect x={b.x - 40 * k} y={b.y - 10} width={80 * k} height={40 * k} rx={8} fill={BD.metalDark} stroke="#1E2024" strokeWidth={3} />
            <rect x={b.x - 60 * k} y={b.y + 4} width={20 * k} height={10 * k} fill="#2A2D33" /><rect x={b.x + 40 * k} y={b.y + 4} width={20 * k} height={10 * k} fill="#2A2D33" />
          </g>
        );
      })()}
      {/* red beacon over the door on the left wall */}
      {(() => {
        const p = P(0, 0.2, 0.6);
        return (
          <g>
            <rect x={p.x - 14} y={p.y - 8} width={28} height={18} fill="#2A2830" />
            <ellipse cx={p.x} cy={p.y - 14} rx={16} ry={14} fill={alarm > 0 ? BD.alarm : '#6A2A2A'} opacity={alarm > 0 ? 0.5 + 0.5 * pulse : 1} />
            {alarm > 0 ? <Glow x={p.x} y={p.y - 14} r={360} kind="red" o={0.8 * pulse} /> : null}
          </g>
        );
      })()}
      <CageLamp r={r} u={0.42} w={0.5} t={t} v={0.16} on={lit} />
      <LightVeil id={`${id}veil`} lights={[cageLight(r, 0.42, 0.5, 0.16), [pa.x + W * 0.25, pa.y + H * 0.25, 360]]} o={veil} />
      <Glow x={cageLight(r, 0.42, 0.5, 0.16)[0]} y={cageLight(r, 0.42, 0.5, 0.16)[1] - 30} r={240} o={0.3 * lit} />
      <Glow x={pa.x + W * 0.25} y={pa.y + H * 0.25} r={300} kind="cool" o={0.25} />
      <Dust t={t} seed={74} x0={pa.x} y0={pa.y} w={W} h={500} n={26} />
      <Blackout k={(1 - lit) * (1 - 0.75 * sight)} />
      <DarkSight k={sight} t={t} />
      <RedVeil k={pulse * 0.8} />
      {alarm > 0 ? <rect x={-1500} y={-1500} width={5000} height={4500} fill="#FF3A22" opacity={0.16 * pulse} style={{ mixBlendMode: 'screen' }} /> : null}
    </g>
  );
};

// ---------- set 5: the surface ----------
// Outside, at dusk: the hatch in a concrete pad with a hazard ring, a dead tree, a bent fence, a road sign, the far
// town's skyline under the low sun. `open` lifts the hatch lid; a character climbs out with hatchFeet().
export const HATCH = { x: 960, y: 820 };
export const hatchFeet = (rise: number) => ({ x: HATCH.x, y: HATCH.y + 260 * (1 - rise), s: 0.62 });
export const Surface: React.FC<{ t: number; id?: string; open?: number; red?: number; ash?: number }> = ({ t, id = 'sur', open = 0, red = 0, ash = 0.5 }) => {
  const hy = 600;
  return (
    <g>
      <DuskSky id={`${id}sky`} horizonY={hy} red={red} />
      <Sun x={1380} y={hy - 40} r={70} t={t} red={red} />
      <Skyline y={hy + 4} seed={9} color="#2E2440" h={120} />
      <Haze y={hy - 120} h={240} o={0.4} />
      {/* the ground: dry earth in two tones, a cracked road going off right */}
      <rect x={-400} y={hy} width={2720} height={900} fill="#5A4A48" />
      <path d={`M -400 ${hy + 60} Q 600 ${hy + 30} 2320 ${hy + 80} L 2320 1500 L -400 1500 Z`} fill="#4A3C3C" />
      <path d={`M 1100 ${hy} L 1300 ${hy} L 2320 1100 L 1500 1100 Z`} fill="#3A3436" />
      {[0, 1, 2, 3].map((i) => <path key={i} d={`M ${1210 + i * 60} ${hy + 30 + i * 120} l 22 40`} stroke="#E0C890" strokeWidth={6} opacity={0.5} />)}
      {/* a bent fence and a sign */}
      {Array.from({ length: 9 }).map((_, i) => {
        const x = 120 + i * 90;
        const lean = Math.sin(i * 1.7) * 8;
        return <path key={i} d={`M ${x} ${hy + 40} l ${lean} -90`} stroke="#2A2228" strokeWidth={6} />;
      })}
      <path d={`M 120 ${hy - 20} Q 480 ${hy - 4} 840 ${hy - 30}`} stroke="#2A2228" strokeWidth={3} fill="none" />
      <path d={`M 120 ${hy + 10} Q 480 ${hy + 24} 840 ${hy}`} stroke="#2A2228" strokeWidth={3} fill="none" />
      <g transform={`rotate(-6 1560 ${hy + 60})`}>
        <rect x={1554} y={hy - 120} width={12} height={190} fill="#2A2228" />
        <rect x={1500} y={hy - 150} width={120} height={70} rx={6} fill="#3F8A5A" stroke="#1E2024" strokeWidth={4} />
        <text x={1560} y={hy - 106} textAnchor="middle" fontFamily={FONT.ui} fontWeight={800} fontSize={30} fill="#F4F1EA">12</text>
      </g>
      {/* a dead tree on the left */}
      <path d={`M 300 ${hy + 120} L 320 ${hy - 160} M 316 ${hy - 60} L 250 ${hy - 150} M 318 ${hy - 110} L 400 ${hy - 200} M 320 ${hy - 160} L 300 ${hy - 230}`} stroke="#1E1820" strokeWidth={14} strokeLinecap="round" />
      {/* the concrete pad and the hatch */}
      <ellipse cx={HATCH.x} cy={HATCH.y + 10} rx={330} ry={86} fill="#000" opacity={0.3} />
      <ellipse cx={HATCH.x} cy={HATCH.y} rx={320} ry={80} fill="#7A7670" />
      <ellipse cx={HATCH.x} cy={HATCH.y} rx={200} ry={52} fill={BD.hazard} />
      {Array.from({ length: 16 }).map((_, i) => {
        const a0 = (i / 16) * Math.PI * 2;
        const a1 = a0 + Math.PI / 16;
        const P2 = (a: number, k: number) => `${HATCH.x + Math.cos(a) * 200 * k} ${HATCH.y + Math.sin(a) * 52 * k}`;
        return <path key={i} d={`M ${P2(a0, 1)} L ${P2(a1, 1)} L ${P2(a1, 0.8)} L ${P2(a0, 0.8)} Z`} fill={BD.hazardDark} />;
      })}
      <ellipse cx={HATCH.x} cy={HATCH.y} rx={150} ry={38} fill="#0E0C12" />
      {open > 0 ? <ellipse cx={HATCH.x} cy={HATCH.y + 6} rx={120} ry={26} fill="url(#g3warm)" opacity={0.6 * open} /> : null}
      {/* the lid swings up on its hinge at the back */}
      <g transform={`translate(${HATCH.x} ${HATCH.y - 38}) scale(1 ${1 - 1.9 * easeOut(clamp(open))}) translate(${-HATCH.x} ${-(HATCH.y - 38)})`}>
        <ellipse cx={HATCH.x} cy={HATCH.y} rx={150} ry={38} fill={BD.metal} stroke="#2A2830" strokeWidth={4} />
        <ellipse cx={HATCH.x} cy={HATCH.y} rx={50} ry={13} fill="none" stroke="#2A2830" strokeWidth={8} />
      </g>
      <Rays x={1380} y={hy - 40} t={t} len={900} n={10} o={0.12 * (1 - red)} />
      <Dust t={t} seed={85} x0={0} y0={200} w={1920} h={800} n={Math.round(60 * ash)} o={0.5} />
      <RedVeil k={red * 0.5} />
    </g>
  );
};

// ---------- a dark stage for the cast sheet ----------
export const Stage: React.FC<{ t: number; id?: string }> = ({ t, id = 'stage' }) => (
  <g>
    <rect x={-400} y={-400} width={2720} height={1880} fill="#262A31" />
    <rect x={-400} y={760} width={2720} height={900} fill="#1C1F24" />
    <Cone d="M 900 -40 L 1020 -40 L 1700 900 L 220 900 Z" o={0.35} />
    <Glow x={960} y={40} r={420} o={0.45} />
    <LightVeil id={`${id}veil`} lights={[[960, 500, 900]]} o={0.45} />
    <Dust t={t} seed={95} x0={300} y0={100} w={1320} h={700} n={30} />
  </g>
);
