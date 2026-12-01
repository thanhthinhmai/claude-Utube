import React from 'react';
import { Hero, ShotProps, INK, standAt, camT, clamp, lerp, easeOut, SchoolExt, Snowfall, BrightClass, CLASS2, feetAt } from '../../engine';

// A slow push that runs the whole shot.
const push = (t: number, len: number, cx: number, cy: number, z0: number, z1: number) =>
  camT(cx, cy, lerp(z0, z1, 0.5 * clamp(t / len) + 0.5 * easeOut(clamp(t / len))));

// ---------- S1: the school in the snow ----------
export const S1: React.FC<ShotProps> = ({ t, len }) => (
  <g>
    <g transform={push(t, len, 900, 520, 1.04, 1.18)}>
      <SchoolExt t={t} drift={0.25} />
    </g>
    <Snowfall t={t} n={160} wind={1.2} />
  </g>
);

// ---------- S2: the hero in the classroom, a wave ----------
export const S2: React.FC<ShotProps> = ({ t, len }) => {
  const f = feetAt(CLASS2, 0.5, 0.6);
  const wave = Math.sin(t / 4) * 20;
  return (
    <g transform={push(t, len, 960, 560, 1.04, 1.12)}>
      <BrightClass t={t} board="HELLO" />
      <Hero look={INK.hero} pose={standAt(f.x, f.y, f.s, { armR: { a: 150 + wave, b: 30 } })} rimId="soft" shadow={0.5} />
    </g>
  );
};
