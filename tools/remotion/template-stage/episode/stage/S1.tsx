import { act, arrives, holdFrom, dolly, listen, stage, walk, during } from '../../../engine/stage2';
const go = { from: [2.3, -0.75], to: [0.75, -0.75], v: 1.0, then: 'gran' } as any, T = arrives(go);
export default stage({
  place: 'kitchen',
  cam: (t) => dolly(t, 3.2, { from: [0.2, -4.4, 1.55], to: [0.1, -3.7, 1.45], look: [0.1, 0, 0.95], lens: 34 }),
  cast: {
    lead: (t) => act(walk(t, go), holdFrom(t, 'jar', -1, T + 0.5)),
    gran: (t) => act({ at: [-0.9, -0.55] }, listen(t, 'lead', { mood: 'warm', nods: [T + 0.2] })),
  },
  props: { jar: (t, w) => { const p = w.pose('lead').at, k = Math.min(1, Math.max(0, (t - T) / 0.4)), s = k * k * (3 - 2 * k), x = p[0] - 0.3, y = p[1] - 0.24; const end = w.put('table', 0.3, -0.2);
    return k >= 1 ? end : { at: [x + (end.at[0] - x) * s, y + (end.at[1] - y) * s, 0.78 + (end.at[2] - 0.78) * s + 0.05 * Math.sin(Math.PI * s)], by: 'lead' }; } },
});
