import { act, gesture, listen, over, stage } from '../../../engine/stage2';
const A = [0.55, -0.75] as [number, number], B = [-0.9, -0.55] as [number, number];
export default stage({
  place: 'kitchen', voice: 'lead',
  cam: (t, w) => over(w, B, A, { side: -1, back: 1.15 - 0.05 * t, focus: 'lead' }),
  cast: {
    lead: (t) => act({ at: A, look: 'gran', body: 'gran', face: { mk: 'smile' } }, gesture(t, 'R', 0.5, 1.6)),
    gran: (t) => act({ at: B }, listen(t, 'lead', { mood: 'warm', nods: [1.2] })),
  },
  props: { jar: (_, w) => w.put('table', 0.3, -0.2) },
});
