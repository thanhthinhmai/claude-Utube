import React from 'react';
import { loadFont } from '@remotion/google-fonts/BricolageGrotesque';
import { defineEpisode, Timeline, LookDef, HudChip, ShotProps } from '../../engine';
import timeline from './timeline.json';
import * as SHOTS from './shots';
import { SILVER } from './parts';

// The title face with its Vietnamese glyphs (the kit loads the latin subset only).
loadFont('normal', { weights: ['600', '700', '800'], subsets: ['latin', 'vietnamese'] });

// The power's look, NGỦ HỘ: the picture cools toward silver-blue, a soft silver edge breathes, the chip blinks.
const nguLook: LookDef = {
  grade: (lv) => `saturate(${1 - 0.22 * lv}) hue-rotate(${12 * lv}deg) brightness(${1 + 0.03 * lv})`,
  Overlay: ({ f }) => {
    const pulse = 0.22 + 0.16 * Math.sin(f / 6);
    return (
      <g>
        <rect x={14} y={14} width={1892} height={1052} rx={36} fill="none" stroke={SILVER} strokeWidth={10} opacity={pulse} style={{ filter: `drop-shadow(0 0 22px ${SILVER})` }} />
        <HudChip f={f} label="NGỦ HỘ" icon="dot" />
      </g>
    );
  },
};

// Every exported S<n> of shots.tsx; shots not drawn yet render empty (and fail the self-check).
const shots = Object.fromEntries(Object.entries(SHOTS).filter(([k]) => /^S\d+$/.test(k))) as Record<string, React.FC<ShotProps>>;

export const nguHo = defineEpisode('NguHo', {
  timeline: timeline as Timeline,
  shots,
  looks: { ngu: nguLook },
});
