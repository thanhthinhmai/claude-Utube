// specs/086: numbers of the stage kit for test_stagekit.py: arms in 200 poses, two who join in one card, a thing handed over.
import { arm, boneFor, falls, STRETCH } from '../../tools/remotion/kit/stage/arms';
import * as K from '../../tools/remotion/kit/stage/index';
const out: any = {};

// ---- 200 arms: where the drawn hand is, and the gaps of the sleeve
let seed = 7;
const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
out.arms = Array.from({ length: 200 }, (_, i) => {
  const sd = i % 2 ? 1 : -1, s: [number, number] = [31 * sd, -176], a = rnd() * 2 * Math.PI, d = 14 + rnd() * 105, t: [number, number] = [s[0] + d * Math.cos(a), s[1] + d * Math.sin(a)];
  const bone = boneFor(s, t), q = arm(s, t, '#888888', { bone, bend: falls(s, t, bone, sd) >= 0 ? 1 : -1, kind: 'hold' });
  const line = q.line;
  const steps = line.slice(1).map((p, j) => Math.hypot(p[0] - line[j][0], p[1] - line[j][1]));
  return { miss: Math.hypot(q.wrist[0] - t[0], q.wrist[1] - t[1]), start: Math.hypot(line[0][0] - s[0], line[0][1] - s[1]), end: Math.hypot(line.at(-1)![0] - t[0], line.at(-1)![1] - t[1]),
    step: Math.max(...steps), bone, stretched: bone > STRETCH, d };
});

// ---- two who hug: the farther one is redrawn on the nearer card
const who = { coat: '#888888', dark: '#666666', leg: '#444444', shoe: '#222222', hat: () => '', hair: '#333333', kind: 'jacket' } as any;
const place = { id: 'x', props: { jar: { r: 0.11, h: 0.24 }, dish: { r: 0.2, h: 0.2, rim: [0.25, 0.03] } }, surfaces: { floor: { z: 0, x: [-9, 9], y: [-9, 9] } }, spots: {}, light: {} } as any;
const cam = (t: number) => K.two([-0.5, -0.9], [0.5, -0.9], 2.7 - 0.1 * t, { look: 1.1 });
const px = (c: any, p: number[]) => { const q = p.map((v, i) => v - c.pos[i]), r = c.R.map((z: number[]) => z[0] * q[0] + z[1] * q[1] + z[2] * q[2]), F = (c.lens / 36) * 1920; return [960 - (F * r[0]) / r[2], 540 + (F * r[1]) / r[2]]; };
const order = ['b.legs', 'a.legs', 'b.armL', 'b.handL', 'b.body', 'a.armR', 'a.handR', 'b.head', 'a.body', 'b.armR', 'b.handR', 'a.head', 'a.armL', 'a.handL'];
const hug = new K.Solver({ cast: { a: who, b: who }, place, words: [], frames: 60, fps: 30, def: { place: 'x', cam, touch: [{ who: ['a', 'b'], from: 1, to: 1.5, order }],
  cast: { a: (t: number) => K.act({ at: [0.14, -0.95], look: 'b', body: 'b' }, K.hug('b', Math.min(1, t))), b: (t: number) => K.act({ at: [-0.3, -0.8], look: 'a', body: 'a' }, K.hug('a', Math.min(1, t))) } } as any } as any);
out.join = [29, 30, 31, 45, 46].map((i) => {
  const { row, cards } = hug.frame(i) as any, g = cards.find((c: any) => c.name === 'a+b');
  if (!g) return { i, group: false };
  let worst = 0;
  const A = row.figs[row.groups[0].anchor];
  for (const n of ['a', 'b']) {
    const f = row.figs[n];
    const of: any = { head: ['head'], mouth: ['head'], hip: ['body', 'legs'], footL: ['legs'], footR: ['legs'], shoulderL: ['armL', 'body'], shoulderR: ['armR', 'body'], elbowL: ['armL'], elbowR: ['armR'], handL: ['handL', 'armL'], handR: ['handR', 'armR'] };
    for (const j of Object.keys(f.joints)) for (const l of of[j]) {
      const M = K.carried(row.cam.pos, f.pos, A.pos, ...K.layerAt(f.joints, l));
      const own = px(row.cam, f.world[j]), one = px(row.cam, K.on(row.cam.pos, A.pos, M[0] * f.joints[j][0] + M[2] * f.joints[j][1] + M[4], M[1] * f.joints[j][0] + M[3] * f.joints[j][1] + M[5]));
      if (own[1] < 0 || own[1] > 1080) continue;
      worst = Math.max(worst, Math.hypot(own[0] - one[0], own[1] - one[1]));
    }
  }
  return { i, group: true, worst };
});

// ---- a jar goes from hand to hand
const P: any = [0, -0.6, 1.0];
const give = new K.Solver({ cast: { a: who, b: who }, place, words: [], frames: 75, fps: 30, def: { place: 'x', cam: () => K.still([0, -3.4, 1.4], [0, 0, 1], { lens: 34 }),
  cast: { a: (t: number) => K.act({ at: [-0.42, -0.6], look: 'b', body: 'b' }, K.reachOut(t, 'R', P, -2, 1.4)), b: (t: number) => K.act({ at: [0.42, -0.6], look: 'a', body: 'a' }, K.reachOut(t, 'L', P, 0.5)) },
  props: { jar: (t: number, w: any) => K.passed(t, w, 1.1, ['a', 'R'], ['b', 'L']) } } as any } as any);
const at = Array.from({ length: 75 }, (_, i) => (give.frame(i) as any).row.props.jar);
out.give = { step: Math.max(...at.slice(1).map((p, i) => Math.hypot(...p.at.map((v: number, k: number) => v - at[i].at[k])))), by: [...new Set(at.map((p) => p.by))] };
// ---- a dish: both hands are on its rim, one at the side and one under the front
const dish = new K.Solver({ cast: { a: who }, place, words: [], frames: 30, fps: 30, def: { place: 'x', cam: () => K.still([0.4, -3, 1.4], [0, 0, 1], { lens: 34 }),
  cast: { a: () => K.act({ at: [0, 0] }, K.carry('dish', 'plate', 'left', 'front')) }, props: { dish: () => ({ at: [0, -0.3, 0.9] }) } } as any } as any);
const dr = (dish.frame(5) as any).row, df = dr.figs.a, dc = dr.cam;
out.dish = { rim: ['L', 'R'].map((s) => Math.hypot(df.holds[s].pt[0], df.holds[s].pt[1] + 0.3)), z: ['L', 'R'].map((s) => df.holds[s].pt[2] - 0.9),
  miss: Math.max(...['L', 'R'].map((s) => { const a = px(dc, df.world['hand' + s]), b = px(dc, df.holds[s].pt); return Math.hypot(a[0] - b[0], a[1] - b[1]); })), kinds: [K.carry('dish', 'plate').R!.kind, K.carry('dish', 'plate', 'left', 'front').R!.kind] };
// ---- a piece is lifted off the table to the mouth while the other hand stays there: it comes back with its hand, in front of it
const lift = new K.Solver({ cast: { a: who }, place, words: [], frames: 30, fps: 30, def: { place: 'x', cam: () => K.still([0, -3, 1.4], [0, 0, 1], { lens: 34 }),
  cast: { a: (t: number) => K.act({ at: [0, 0.6] }, { L: { to: { world: [-0.36, 0.2, 0.83] }, kind: 'rest' }, R: { kind: 'pinch', to: { from: { world: [0.13, -0.16, 0.9] }, to: [61, -202], k: K.clamp((t - 0.2) / 0.5), lift: true } } } as any) },
  props: { jar: (_: number, w: any) => w.inHand('a', 'R', { push: 0.1 }) } } as any } as any);
const lf = Array.from({ length: 30 }, (_, i) => lift.frame(i) as any), pushed = (f: any, n: string) => f.cards.find((c: any) => c.name === n)?.push ?? 0;
out.lift = { step: Math.max(...lf.slice(1).map((f, i) => Math.abs(f.row.props.jar.at[1] - lf[i].row.props.jar.at[1]))), left: Math.min(...lf.map((f) => pushed(f, 'a-a'))), right: [pushed(lf[0], 'a-aR'), pushed(lf[29], 'a-aR')] };
console.log(JSON.stringify(out));
