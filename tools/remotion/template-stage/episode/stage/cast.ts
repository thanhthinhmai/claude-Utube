import type { Who } from '../../../engine/stage';
import { cap, sunhat } from '../../../engine/stage';
export const CAST: Record<string, Who> = {
  lead: { coat: '#f2b632', dark: '#d8952a', leg: '#4d5a94', shoe: '#8a4f36', scarf: '#2f9c94', hat: cap('#c8503f', '#a23c36'), hair: '#6b3a2a', kind: 'jacket', buttons: 2 },
  gran: { coat: '#8d5a9e', dark: '#74468a', leg: '#5b4a7a', shoe: '#4a3a5a', hat: sunhat(), hair: '#c9c6d8', glasses: true, kind: 'dress', scarf: '#e98a5c', brow: '#8d86a8' },
};
