import type { Who } from '../../../engine/stage2';
import { bun, workcap } from '../../../engine/stage2';
// Two people must differ in build, hair, cut and how their hands rest, not only in colour (specs/092).
export const CAST: Record<string, Who> = {
  lead: { build: 'slim', cut: 'coverall', sleeve: 'rib', coat: '#f2b632', leg: '#f2b632', shoe: '#8a4f36', hat: workcap('#c8503f', '#a23c36', '#6b3a2a'), hair: '#6b3a2a', trim: '#2f9c94' },
  gran: { build: 'round', cut: 'cardigan', coat: '#8d5a9e', leg: '#5b4a7a', shoe: '#4a3a5a', hat: bun('#c9c6d8'), hair: '#c9c6d8', inner: '#fbe3cf', glasses: true, brow: '#8d86a8', idle: 'front' },
};
