import { defineEpisode, Timeline } from '../../engine';
import timeline from './timeline.json';
import { S1, S2 } from './shots';

// The starter film of `sh bin/studio remotion new` (specs/044): two shots, four seconds, no sound yet.
export const starter = defineEpisode('Starter', {
  timeline: timeline as Timeline,
  shots: { S1, S2 },
  bg: '#EFE7D4',
});
