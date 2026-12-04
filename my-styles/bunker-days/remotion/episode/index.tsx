import { defineEpisode, Timeline } from '../../engine';
import timeline from './timeline.json';
import * as SHOTS from './shots';

// "What if you had to live underground for a thousand days?" (template bunker-days).
const shots = Object.fromEntries(Object.entries(SHOTS).filter(([k]) => /^S\d+$/.test(k))) as Record<string, React.FC<any>>;
export const thousandDays = defineEpisode('ThousandDays', {
  timeline: timeline as Timeline,
  shots,
  bg: '#1C1F24',
});
