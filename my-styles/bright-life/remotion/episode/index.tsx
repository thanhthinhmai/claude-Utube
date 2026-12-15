import React from 'react';
import { defineEpisode, Timeline, ShotProps } from '../../engine';
import { withCam } from '../../engine/cam';
import timeline from './timeline.json';
import * as SHOTS from './shots';

// "What if every time you yawned, everyone around you fell asleep?" The bright office, the night bus, the glossy-ink cast.
const shots = Object.fromEntries(Object.entries(SHOTS).filter(([k]) => /^S\d+$/.test(k))) as Record<string, React.FC<ShotProps>>;
const ep = { timeline: timeline as Timeline, shots, bg: '#EFE7D4' };
export const yawnSleep = defineEpisode('YawnSleep', ep);
// specs/065: the 3D camera (rooms filmed by a camera standing in them). Delete this line for the old 2D camera.
withCam(yawnSleep, ep, { auto: true, volume: true, light: { az: 300, el: 40 } });
