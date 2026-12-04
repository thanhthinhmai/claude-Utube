import { defineEpisode, Timeline } from '../../engine';
import timeline from './timeline.json';
import * as SHOTS from './shots';

// bunker-days pack: the show reel of the cast and sets (one shot per item).
const shots = Object.fromEntries(Object.entries(SHOTS).filter(([k]) => /^S\d+$/.test(k))) as Record<string, React.FC<any>>;
export const starter = defineEpisode('Starter', {
  timeline: timeline as Timeline,
  shots,
  bg: '#1C1F24',
});
