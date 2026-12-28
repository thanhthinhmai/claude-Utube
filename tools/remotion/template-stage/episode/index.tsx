import { defineEpisode, Timeline } from '../../engine';
import { withActing } from '../../engine/acting';
import timeline from './timeline.json';
import words from './words.json';
import E from './episode.json';
import { S1, S2 } from './shots';

// The starter film of `sh bin/studio remotion new --look stage` (specs/087): flat characters in a 3D set, two scenes, no sound yet.
// specs/072: acting v2 is on (mouths on the words, blinks, darts, brows, breath, accents on keys); words.json is
// empty until the voice step writes it. Remove withActing(…) to draw the characters exactly as before.
const ep = (E as any);
export const starter = defineEpisode('Starter', withActing({
  timeline: timeline as Timeline,
  shots: { S1, S2 },
  bg: '#EFE7D4',
}, { words: words as any, keys: ep.keys, speak: ep.speak, narration: ep.acting?.narration ?? 'off', hero: ep.acting?.hero }));
