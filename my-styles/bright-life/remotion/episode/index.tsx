import React from 'react';
import { defineEpisode, Timeline, ShotProps } from '../../engine';
import timeline from './timeline.json';
import * as SHOTS from './shots';

// "What if every time you yawned, everyone around you fell asleep?" The bright office, the night bus, the glossy-ink cast.
const shots = Object.fromEntries(Object.entries(SHOTS).filter(([k]) => /^S\d+$/.test(k))) as Record<string, React.FC<ShotProps>>;
export const yawnSleep = defineEpisode('YawnSleep', {
  timeline: timeline as Timeline,
  shots,
  bg: '#EFE7D4',
});
