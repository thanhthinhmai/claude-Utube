// specs/086: one stage scene: who stands where, what is held, how the camera moves, as functions of the scene's own
// clock (seconds from 0). solve() turns a frame into data the checks read (metres, joints, holds) and the drawing of
// every card. No clock of the machine, no unseeded random number: the same scene always gives the same frames.
import type { Side, Layer, Body, Figure, Foot, Go } from './figure';
import { figure, resting, shoulderX, sideOf } from './figure';
import type { Who } from './people';
import type { HandKind, Shape } from './hand';
import { SHAPES, between } from './hand';
import { glideElbow } from './arm';
import type { Face } from '../stage/face';
import { U, V2, V3, clamp, deg, f, lerp, rad, reset, sm } from '../stage/draw';

// ---------------------------------------------------------------- what a scene file says
export type Focus = string | number | { from: string | number; to: string | number; k: number };
export type Cam = { pos: V3; look: V3; lens: number; /** who (or how many metres) is sharp; nothing = everything. */ focus?: Focus; fstop?: number };
/** A thing of the set: where its origin is. on = the surface it stands on; by = who has it in the hand; fly = it falls or
 *  is thrown; state = what the next scene must keep ("full", "open"). */
export type Placement = { at: V3; turn?: number; tip?: number; on?: string; by?: string; fly?: boolean; state?: string; /** Set by inHand(): between the fingers of this hand. */ hand?: Side };
export type Joint = 'head' | 'mouth' | 'chest' | 'handL' | 'handR' | 'shoulderL' | 'shoulderR';
/** Where a hand goes: a place on the body (the figure's own units, the same for a child), a grip of a thing, a point of the set, somebody's joint, or on the
 *  way from one to another. */
export type Target = V2 | { /** Where this hand is when it does nothing. */ home: Side } | { prop: string; grip: string; add?: V3 } | { world: V3 } | { who: string; part: Joint; add?: V2 } | { from: Target; to: Target; k: number; /** the hand leaves the table: it comes back to its owner's depth on the way */ lift?: boolean }
  /** An arm stretched toward somebody, a thing or a point (reach 0..1). */
  | { toward: string | V3; reach?: number };
/** A name, a point of the set, an angle on the picture (0 at us, + right, 180 away), or on the way from one to another. */
export type Gaze = string | V3 | number | { from: Gaze; to: Gaze; k: number };
export type HandPose = { to: Target; kind?: HandKind; ang?: number; bend?: number; flip?: number; /** The thing in the hand is drawn between the fingers and the thumb: metres its thumb stands before the arm. */ split?: number; /** On its way to or from a thing it holds from behind: the sleeve stays behind that thing. */ behind?: boolean };
/** The hands whose sleeve is behind what they hold. */
export const REAR = ['wrap', 'plate', 'under'];
export type Pose = {
  at: V3 | V2;
  /** What the head turns to. */
  look?: Gaze;
  /** What the chest turns to when it is not the same. */
  body?: Gaze;
  face?: Face; L?: HandPose; R?: HandPose; feet?: [Foot, Foot]; tilt?: number; lean?: number; drop?: number; sq?: number; hx?: number; hy?: number;
  sit?: boolean; sc?: number; /** Nothing moves by itself: a deliberate freeze. */ still?: boolean; /** The mouth stays as the face says. */ mute?: boolean; /** 0 = the body does not go with its hands. */ follow?: number;
  /** Set by walk(): metres a second and the phase of the step. */
  gait?: { v: number; phase: number; dir: V2; /** 0 standing … 1 walking: the first and the last half step. */ mix?: number; /** The foot that steps first when starting and stays when stopping. */ lead?: 0 | 1 };
  /** Drawn over the clothes, under the arms (a sling, a bag): SVG in the figure's units. */
  wear?: string;
};
export type Touch = { who: string[]; from: number; to: number; order: string[]; /** Small things drawn flat into the group. */ flat?: Record<string, (t: number, w: World) => { svg: string; at: { who: string; part: Joint }; turn?: number } > };
export type Air = { svg: string; at: V3; /** Metres toward the camera. */ push?: number };
export type Event = { t: number; kind: string; at?: V3; who?: string };
export type SceneDef = {
  place: string; variant?: string; time?: string;
  cam: (t: number, w: World) => Cam;
  cast: Record<string, (t: number, w: World) => Pose>;
  props?: Record<string, (t: number, w: World) => Placement | null>;
  touch?: Touch[]; air?: (t: number, w: World) => Air[]; events?: Event[];
  /** Who speaks the words of this shot: one name, or [from, to, name] in seconds. Nobody = a narrator. */
  voice?: string | [number, number, string][];
  /** The square a card covers, in units: left, top, side. */
  region?: V3;
};
/** The scene of one shot; its file is episode/stage/<shot>.tsx and exports this as default. */
export const stage = (d: SceneDef): SceneDef => d;

// ---------------------------------------------------------------- the place, as its set script declares it
export type Grip = { at: V3; /** How far the hand is before this point, toward the camera (metres). */ front?: number };
export type PlaceProp = { grips?: Record<string, V3 | Grip>; /** Radius of a round thing: gives the grips left, right, front, top by itself. */ r?: number; h?: number; /** A plate under it: the radius and height of its rim, where hands hold it. */ rim?: [number, number] };
export type Place = { props: Record<string, PlaceProp>; surfaces: Record<string, { z: number; x: V2; y: V2 }>; spots: Record<string, V3>; light: { tint?: V3 } };
export type Word = { w: string; a: number; b: number; who?: string };

// ---------------------------------------------------------------- geometry
const sub = (a: V3, b: V3): V3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
/** Where a point of the set is on a figure's card (units), seen from this camera, and how far before the card it is. */
export function onto(cam: V3, pos: V3, pt: V3): { p: V2; off: number } {
  const ax = cam[0] - pos[0], ay = cam[1] - pos[1], n = Math.hypot(ax, ay), nx = ax / n, ny = ay / n, d = sub(pt, cam);
  const depth = -(d[0] * nx + d[1] * ny), k = n / depth;
  if (!(depth > 0.02)) throw new Error('a hand is sent to a point behind the camera');
  const q: V3 = [cam[0] + k * d[0], cam[1] + k * d[1], cam[2] + k * d[2]];
  return { p: [((q[0] - pos[0]) * -ny + (q[1] - pos[1]) * nx) / U, -(q[2] - pos[2]) / U], off: n - depth };
}
/** The point of the set at (x, y) of a figure's card, brought `push` metres toward the lens along its ray. */
export function on(cam: V3, pos: V3, x: number, y: number, push = 0): V3 {
  const ax = cam[0] - pos[0], ay = cam[1] - pos[1], n = Math.hypot(ax, ay), nx = ax / n, ny = ay / n, q = 1 - push / n;
  const p: V3 = [pos[0] - ny * x * U, pos[1] + nx * x * U, pos[2] - y * U];
  return [0, 1, 2].map((i) => cam[i] + (p[i] - cam[i]) * q) as V3;
}
/** What somebody wears or is at (x, y) of their card, drawn on the card of another who stands elsewhere, so that the lens sees
 *  no difference: the SVG matrix. Two cards face the lens from two places, so every layer gets the one that is right where it is. */
export function carried(cam: V3, from: V3, to: V3, [x, y]: V2 = [0, -140], ends: V2[] = [], q = 40): number[] {
  const o = (i: number, j: number) => onto(cam, to, on(cam, from, x + i * q, y + j * q)).p, m = o(0, 0), [a, b, c, d] = [o(-1, 0), o(1, 0), o(0, -1), o(0, 1)];
  const ex = [(b[0] - a[0]) / (2 * q), (b[1] - a[1]) / (2 * q)], ey = [(d[0] - c[0]) / (2 * q), (d[1] - c[1]) / (2 * q)];
  const M = [...ex, ...ey, m[0] - ex[0] * x - ey[0] * y, m[1] - ex[1] * x - ey[1] * y];
  for (const e of ends) {                                      // what is left over is shared between the middle and the ends
    const w = onto(cam, to, on(cam, from, e[0], e[1])).p;
    m[0] += (w[0] - (ex[0] * e[0] + ey[0] * e[1] + M[4])) / 2 / ends.length; m[1] += (w[1] - (ex[1] * e[0] + ey[1] * e[1] + M[5])) / 2 / ends.length;
  }
  return [...ex, ...ey, m[0] - ex[0] * x - ey[0] * y, m[1] - ex[1] * x - ey[1] * y].map((v) => Math.round(v * 1e5) / 1e5);
}
/** Where the matrix of a layer is taken: its middle, its ends. */
export const layerAt = (J: Record<string, V2>, l: Layer): [V2, V2[]] => {
  const s = l.slice(-1), mid = (a: V2, b: V2) => lerp(a, b, 0.5) as V2;
  if (l === 'head') return [J.mouth ? mid(J.head, J.mouth) : J.head, []];
  if (l === 'legs') return [mid(J.hip, mid(J.footL, J.footR)), []];
  if (l === 'body') return [lerp(mid(J.shoulderL, J.shoulderR), J.hip, 0.35) as V2, [J.shoulderL, J.shoulderR, J.hip]];
  return l.startsWith('hand') ? [J[l], []] : [mid(J[`shoulder${s}`], J[`hand${s}`]), [J[`shoulder${s}`], J[`hand${s}`]]];
};
/** A point in the picture: pixels of 1920 × 1080 and its depth. */
export function project(c: Cam, p: V3, W = 1920, H = 1080): { x: number; y: number; z: number } {
  const m = matrix(c), d = sub(p, c.pos), F = (c.lens / 36) * Math.max(W, H);
  const [cx, cy, cz] = m.map((r) => r[0] * d[0] + r[1] * d[1] + r[2] * d[2]);
  return { x: W / 2 + (F * cx) / -cz, y: H / 2 - (F * cy) / -cz, z: -cz };
}
/** World → camera, as Blender's to_track_quat('-Z', 'Y'): x right, y up, −z ahead. */
export function matrix(c: Cam): V3[] {
  const l = (v: V3): V3 => { const n = Math.hypot(...v) || 1; return [v[0] / n, v[1] / n, v[2] / n]; };
  const x = (a: V3, b: V3): V3 => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const z = l(sub(c.pos, c.look)), r = l(x([0, 0, 1], z)), u = x(z, r);
  return [r, u, z];
}
/** The angle on the picture of somebody at pos who looks at tgt: 0 at us, + to the right, 180 away. */
export function yawTo(cam: V3, pos: V3, tgt: V3): number {
  const a = Math.atan2(tgt[1] - pos[1], tgt[0] - pos[0]) - Math.atan2(cam[1] - pos[1], cam[0] - pos[0]);
  return deg(Math.atan2(Math.sin(a), Math.cos(a)));
}
/** Turned further than this from us, somebody is seen from behind: two who hug side by side stay in profile. */
const BACK = 115;
/** The reference never goes past its profile: a turn away from us stops at 57 until the back is seen. */
const soft = (y: number, back: boolean) => back ? clamp(y, -180, 180) : (Math.sign(y) * 57 * (1 - Math.exp((-Math.abs(y) / 57) * 1.25))) / 0.87;
const seed = (s: string) => [...s].reduce((a, c) => (a * 31 + c.charCodeAt(0)) >>> 0, 7);

// ---------------------------------------------------------------- one frame
export type Card = { name: string; svg: string; pos: V3; push: number; shadow: boolean; seen: boolean; feet: { at: V3; sc: number }[] };
export type FigRow = { fingers: { L: V2[]; R: V2[] }; pos: V3; sc: number; yaw: number; view: 'front' | 'back'; heading: number; look?: string; joints: Record<string, V2>; world: Record<string, V3>; bone: { L: number; R: number };
  holds: { L?: Hold; R?: Hold }; /** The points of the set the hands are sent to. */ reach: { L?: V3; R?: V3 }; lid: number; mk: string; ma: number; feet: V2[]; planted: boolean[]; still: boolean; sit: boolean; layers: string[]; /** Metres a second when a walk moves them, else 0. */ go: number; /** A short mark of what is worn over the clothes. */ wear: number };
export type Hold = { prop: string; grip: string; pt: V3 };
export type Row = { i: number; t: number; cam: { pos: V3; look: V3; lens: number; focus: number | null; fstop: number; R: V3[] }; figs: Record<string, FigRow>; props: Record<string, Required<Pick<Placement, 'at' | 'turn' | 'tip'>> & Placement>;
  groups: { who: string[]; anchor: string }[]; speaker: string | null };
export type Drawn = { row: Row; cards: Card[] };

/** What a scene's functions may ask about the frame they are in. Asking in a circle is an error that names the circle. */
export interface World {
  t: number; dur: number; place: Place; words: Word[];
  spot(name: string): V3;
  /** A place on a surface: put('table', x, y) → a placement. */
  put(surface: string, x: number, y: number, more?: Partial<Placement>): Placement;
  prop(name: string): Placement;
  grip(prop: string, grip: string): V3;
  pose(who: string): Pose;
  /** A joint of somebody, as a point of the set. */
  at(who: string, part?: Joint): V3;
  /** Something small between the fingers of a hand that is not sent to the thing itself. */
  inHand(who: string, side: Side, o?: { reach?: number; push?: number; state?: string }): Placement;
  cam(): Cam;
}

export type Input = { def: SceneDef; cast: Record<string, Who>; place: Place; words: Word[]; frames: number; fps: number };
const HEADZ = 240 * U;
/** A hand that has not left yet is as its owner keeps it. */
const kindOf = (h: HandPose | undefined, own: HandKind): HandKind => !h ? own : h.kind === 'rest' && !Array.isArray(h.to) && 'from' in h.to && !Array.isArray(h.to.from) && 'home' in h.to.from ? own : h.kind ?? 'fist';
/** Seconds the fingers take from one shape to another: 9 frames at 25. */
export const FINGERS = 0.36;

export class Solver {
  private bends = new Map<string, number>();
  private side = new Map<string, number[]>();
  private elbow = new Map<string, V2[]>();
  private wrist = new Map<string, { ang: number; shape: Shape }[]>();
  private go = new Map<string, Go[]>();
  private backs = new Map<string, boolean[]>();
  private ready = false;
  constructor(readonly q: Input) {
    for (const n of Object.keys(q.def.cast)) if (!q.cast[n]) throw new Error(`"${n}" is not in episode/stage/cast.ts (there: ${Object.keys(q.cast).join(', ')})`);
  }

  /** Who speaks at t, by the words of the film. */
  speaker(t: number): string | null {
    const v = this.q.def.voice, w = this.q.words.find((x) => t >= x.a - 0.02 && t <= x.b);
    if (!w) return null;
    if (w.who) return w.who;
    return typeof v === 'string' ? v : v?.find(([a, b]) => (w.a + w.b) / 2 >= a && (w.a + w.b) / 2 < b)?.[2] ?? null;
  }
  mouth(who: string, t: number, rest?: string): { mk?: string; ma?: number } {
    if (this.speaker(t) !== who) return rest ? { mk: rest } : {};
    const x = this.q.words.find((w) => t >= w.a - 0.02 && t <= w.b)!, n = Math.max(1, Math.round((x.b - x.a) / 0.15));
    const v = Math.abs(Math.sin((Math.PI * (t - x.a) * n) / Math.max(0.12, x.b - x.a)));
    return { mk: /[oôơuưóòọỏõốồộổỗớờợởỡúùụủũứừựửữ]/i.test(x.w) ? 'talko' : 'talka', ma: 0.3 + 0.7 * v };
  }

  private world(t: number): World & { figureCam: () => Cam } {
    const q = this.q, memo = new Map<string, any>(), busy: string[] = [];
    const once = <T,>(k: string, fn: () => T): T => {
      if (memo.has(k)) return memo.get(k);
      if (busy.includes(k)) throw new Error(`${[...busy.slice(busy.indexOf(k)), k].join(' → ')}: each waits for the other; give one of them a fixed place`);
      busy.push(k);
      const v = fn();
      busy.pop();
      memo.set(k, v);
      return v;
    };
    const get = <T,>(o: Record<string, T> | undefined, n: string, what: string): T => {
      if (!o || !(n in o)) throw new Error(`no ${what} "${n}" (there: ${Object.keys(o ?? {}).join(', ') || 'none'})`);
      return o[n];
    };
    const v3 = (p: V3 | V2): V3 => [p[0], p[1], p[2] ?? 0];
    const w: World = {
      t, dur: q.frames / q.fps, place: q.place, words: q.words,
      spot: (n) => get(q.place.spots, n, `spot in ${q.def.place}`),
      put: (s, x, y, more) => ({ at: [x, y, get(q.place.surfaces, s, `surface in ${q.def.place}`).z], on: s, ...more }),
      prop: (n) => once(`prop ${n}`, () => {
        const p = get(q.def.props, n, 'thing in this scene')(t, w);
        if (!p) throw new Error(`${n} is not there at ${f(t)} s`);
        return p;
      }),
      grip: (n, gr) => once(`grip ${n}.${gr}`, () => gripOf(q.place, w, n, gr).pt),
      pose: (n) => once(`pose ${n}`, () => get(q.def.cast, n, 'person in this scene')(t, w)),
      at: (n, part = 'head') => {
        const p = w.pose(n), a = v3(p.at), sc = (p.sc ?? 1) * (q.cast[n].size ?? 1);
        if (part === 'head') return [a[0], a[1], a[2] + (HEADZ - (p.drop ?? 0) * U) * sc];
        if (part === 'chest') return [a[0], a[1], a[2] + (150 * U - (p.drop ?? 0) * U) * sc];
        const j = this.fig(n, t, w).fig.joints[part];
        return on(w.cam().pos, a, j[0], j[1], 0);
      },
      inHand: (n, side, o = {}) => {
        const r = this.fig(n, t, w), j = r.fig.joints[`hand${side}`], a = rad(r.fig.ang[side]), d = (o.reach ?? 17) + 5, c = w.cam().pos, pos = v3(w.pose(n).at);
        const at = on(c, pos, j[0] + d * Math.cos(a), j[1] + d * Math.sin(a), r.deep[side] + (o.push ?? 0.03));
        return { at, turn: Math.atan2(c[0] - pos[0], -(c[1] - pos[1])), tip: a, by: n, state: o.state, hand: side };
      },
      cam: () => once('cam', () => q.def.cam(t, w)),
    };
    return Object.assign(w, { figureCam: w.cam });
  }

  private figs = new WeakMap<World, Map<string, ReturnType<Solver['solveFig']>>>();
  private fig(n: string, t: number, w: World) {
    let m = this.figs.get(w);
    if (!m) this.figs.set(w, (m = new Map()));
    if (!m.has(n)) m.set(n, this.solveFig(n, t, w));
    return m.get(n)!;
  }

  private target(tg: Target, w: World, n: string, pos: V3, z: number, out = 0): { p: V2; off: number; deep?: number; back: number; hold?: Hold; pt?: V3 } {
    const cam = w.cam().pos;
    if (Array.isArray(tg)) return { p: [tg[0] * z, tg[1] * z], off: 0, back: 0 };
    if ('from' in tg) {
      if (tg.k === 0) return this.target(tg.from, w, n, pos, z, out);
      if (tg.k === 1) return this.target(tg.to, w, n, pos, z, out);
      const a = this.target(tg.from, w, n, pos, z, out), b = this.target(tg.to, w, n, pos, z, out), v: V2 = [b.p[0] - a.p[0], b.p[1] - a.p[1]];
      // a hand swings from the shoulder: its way is bowed outward and down
      const s = -v[1] * out + v[0] * 0.5 >= 0 ? 1 : -1, bow = 0.14 * s * Math.sin(Math.PI * clamp(tg.k)), p = lerp(a.p, b.p, tg.k);
      const deep = lerp(a.deep ?? a.off, b.deep ?? b.off, clamp(tg.k));
      return { p: [p[0] - v[1] * bow, p[1] + v[0] * bow], off: tg.lift ? deep : Math.max(a.off, b.off), deep, back: Math.min(a.back || 9, b.back || 9) % 9 };
    }
    if ('toward' in tg || 'home' in tg) throw new Error('toward: solved by the figure');
    if ('world' in tg) { const o = onto(cam, pos, tg.world); return { p: o.p, off: o.off > 0.05 ? o.off : 0, back: 0, pt: tg.world }; }
    if ('who' in tg) {
      const o = onto(cam, pos, w.at(tg.who, tg.part));
      return { p: [o.p[0] + (tg.add?.[0] ?? 0) * z, o.p[1] + (tg.add?.[1] ?? 0) * z], off: o.off > 0.05 ? o.off + 0.03 : 0, back: 0 };
    }
    const G = gripOf(this.q.place, w, tg.prop, tg.grip), pt = G.pt.map((v, i) => v + (tg.add?.[i] ?? 0)) as V3, o = onto(cam, pos, pt);
    const off = o.off + G.front;
    return { p: o.p, off: off > 0.05 ? off : 0, back: Math.max(0, o.off - G.r - 0.015), hold: { prop: tg.prop, grip: tg.grip, pt } };
  }

  private solveFig(n: string, t: number, w: World) {
    const q = this.q, who = q.cast[n], P = w.pose(n), pos: V3 = [P.at[0], P.at[1], P.at[2] ?? 0], cam = w.cam().pos, i = Math.round(t * q.fps), s = seed(n);
    const point = (l: string | V3): V3 => typeof l !== 'string' ? l : l === 'camera' ? cam : l in q.def.cast ? w.at(l) : q.def.props && l in q.def.props ? w.prop(l).at : w.spot(l);
    const pt = (l: Gaze | undefined): number | undefined => {
      if (l === undefined || typeof l === 'number') return l;
      if (typeof l === 'string' || Array.isArray(l)) return yawTo(cam, pos, point(l));
      const a = pt(l.from)!, b = pt(l.to)!, d = ((((b - a) % 360) + 540) % 360) - 180, y = a + d * clamp(l.k);
      return ((((y + 180) % 360) + 360) % 360) - 180;
    };
    const headY = pt(P.look) ?? pt(P.body) ?? 0, bodyY = pt(P.body) ?? headY, ay = Math.abs(bodyY), back = this.backs.get(n)?.[i] ?? ay > BACK, d = bodyY >= 0 ? 1 : -1;
    const life = P.still ? 0 : 1, lf = life * (Math.sin(t * 2.3 + s) + 0.5 * Math.sin(t * 3.9 + 2 * s)), breath = life * 0.8 * Math.sin(t * 1.9 + s * 0.7);
    const face: Face = { ...(P.face ?? {}) };
    if (typeof P.look !== 'number' || P.face?.yaw === undefined) face.yaw = P.face?.yaw ?? (typeof P.look === 'number' ? headY : soft(headY, Math.abs(headY) > (back ? BACK - 10 : BACK + 20)));
    face.cr = (P.tilt ?? 0) + lf + (P.lean ?? 0) * 0.5;
    if (!P.mute) Object.assign(face, this.mouth(n, t, P.face?.mk));
    const gap = 2.3 + (s % 17) / 10, blink = ((t + (s % 23) / 10) % gap) * q.fps < 3 && !P.still;
    if (blink && !face.lids) face.lid = 1;
    const sc = P.sc ?? 1, size = sc * (who.size ?? 1), ln = rad(P.lean ?? 0) * 0.8, idle = (a: number, x: number, y: number): V2 => {   // arms that hang: not a mirror, they breathe, and go with the body
      const q: V2 = [x + 1.2 * life * Math.sin(t * 1.5 + a), y + 1.1 * life * Math.sin(t * 1.9 + 1.7 * a)];
      return [(q[0] + 45 * Math.sin(ln)) * size, q[1] * size];
    };
    const own = resting(who, clamp((back ? 180 - ay : ay) / 75), d, back), ease = P.gait ? { L: { at: own.L.at, kind: 'rest' as HandKind, ang: undefined }, R: { at: own.R.at, kind: 'rest' as HandKind, ang: undefined } } : own, rest: Record<Side, V2> = { L: idle(s, ...ease.L.at), R: idle(s + 2.1, ...ease.R.at) };
    let feet = P.feet, drop = P.drop ?? 0;
    const planted = [true, true];
    if (P.gait && !feet) {
      const g_ = steps(P.gait.phase, P.gait.v, P.gait.dir, cam, pos, size, ay);
      const m = P.gait.mix ?? 1, tw = clamp((back ? 180 - ay : ay) / 75), st = 15 * (tw > 0.3 ? d : 1) * (1 - 0.3 * tw);   // how cast.ts stands them
      // One foot at a time, and lifted: the leading foot starts first, and stands still while the other is brought beside it.
      const go = (k: number) => sm(clamp(k === (P.gait!.lead ?? 0) ? 2 * m : 2 * m - 1));
      feet = g_.feet.map((x, k) => {
        const c = go(k), a = (k ? 1 : -1) * st, up = Math.sin(Math.PI * c) * Math.min(9, 0.35 * Math.abs(x[0] - a));
        return c >= 1 ? x : [lerp(a, x[0], c), x[1] * c - up, x[2] * c, 1];
      }) as [Foot, Foot];
      drop += g_.drop * m;
      for (const k of [0, 1]) planted[k] = go(k) >= 1 ? g_.planted[k] : go(k) <= 0;
      const sw = g_.swing * m;
      // one arm forward, the other back, against the legs; the one in front is bent and higher
      const arm_ = (x: number, fw: number): V2 => [(lerp(x, x * 0.72, g_.side * m) + 21 * fw * d * g_.side) * size, (-86 - 13 * Math.max(0, fw) - 3 * Math.abs(fw)) * size];
      // seen from the side an arm is a pendulum: it swings from its shoulder, all but straight, a little bent when it comes forward
      const sx = (sd: number) => shoulderX(who, sd, tw, d, sideOf(tw, back)), hang_ = (sd: number, fw: number): V2 => {
        const a = rad(7 + 9 * fw) * d, l = 90 - 1.5 * Math.max(0, fw), q = arm_(sd * 48, fw), x = sx(sd);
        return g_.side ? [(x + l * Math.sin(a) + 45 * Math.sin(ln)) * size, (-177 + drop + l * Math.cos(a)) * size] : q;
      };
      rest.L = lerp(rest.L, hang_(-1, -sw), m); rest.R = lerp(rest.R, hang_(1, sw), m);
    }
    if (P.sit && !feet) { drop += 14; feet = ay > 25 && !back ? [[-4, 0, 0], [22, 0, 0]] : [[-19, 0, 0], [19, 0, 0]]; }
    const aim = (tg: Target, sd: Side): Target => {
      if (Array.isArray(tg)) return tg;
      if ('home' in tg) return [rest[tg.home][0] / size, rest[tg.home][1] / size];
      if ('from' in tg) return { ...tg, from: aim(tg.from, sd), to: aim(tg.to, sd) };
      if (!('toward' in tg)) return tg;
      const s0: V2 = [(sd === 'L' ? -31 : 31) * size, (-176 + drop) * size], o = onto(cam, pos, point(tg.toward)).p, m = Math.hypot(o[0] - s0[0], o[1] - s0[1]) || 1, l = Math.min(m, 92 * (tg.reach ?? 1) * size);
      return [(s0[0] + ((o[0] - s0[0]) / m) * l) / size, (s0[1] + ((o[1] - s0[1]) / m) * l) / size];
    };
    const hold: FigRow['holds'] = {}, reach: FigRow['reach'] = {}, off: Record<Side, number> = { L: 0, R: 0 }, deep: Record<Side, number> = { L: 0, R: 0 }, bk: Record<Side, number> = { L: 0, R: 0 }, H: any = {};
    for (const sd of ['L', 'R'] as Side[]) {
      const h = P[sd], r = h ? this.target(aim(h.to, sd), w, n, pos, size, sd === 'L' ? -1 : 1) : { p: rest[sd], off: 0, deep: 0, back: 0, hold: undefined, pt: undefined };
      if (r.hold) hold[sd] = r.hold;
      if (r.pt) reach[sd] = r.pt;
      off[sd] = r.off; deep[sd] = r.deep ?? r.off; bk[sd] = h?.behind || REAR.includes(h?.kind ?? '') ? r.back : 0;
      const wr = this.wrist.get(n + sd)?.[i];
      H[sd] = { at: r.p, kind: kindOf(h, ease[sd].kind), ang: wr?.ang ?? h?.ang ?? (h ? undefined : ease[sd].ang), bend: h?.bend, shape: wr?.shape, split: !!h?.split };
    }
    const body: Body = { sc, twist: clamp((back ? 180 - ay : ay) / 75), d, back, feet, hands: H, face, tilt: (P.tilt ?? 0) + lf, hx: P.hx, hy: P.hy, sq: (P.sq ?? 0) + breath, lean: P.lean, drop, sit: P.sit, go: this.go.get(n)?.[i],
      bends: { L: this.side.get(n + 'L')?.[i], R: this.side.get(n + 'R')?.[i] }, elbows: { L: this.elbow.get(n + 'L')?.[i], R: this.elbow.get(n + 'R')?.[i] } };
    const fig = figure(who, body);
    const far: Side | undefined = sideOf(body.twist!, back) > 0.5 ? (d < 0 ? 'L' : 'R') : undefined;   // the arm behind the body
    return { fig, far, pos, hold, reach, off, deep, bk, P, face, bodyY, headY, back, size, feet: feet ?? null, planted, ease };
  }

  /** Passes before the first frame: every elbow keeps one side (a change turns over some frames, the bones keep their length),
   *  the hand hangs behind its arm, and the fingers go from shape to shape. */
  private prepare() {
    const { frames: N, fps } = this.q, sum = new Map<string, number>(), names = Object.keys(this.q.def.cast);
    const each = (fn: (i: number, n: string, r: ReturnType<Solver['solveFig']>) => void, step: number) => {
      for (let i = 0; i < N; i += step) { const w = this.world(i / fps); for (const n of names) fn(i, n, this.fig(n, i / fps, w)); }
    };
    each((i, n, r) => {                                          // who passes by does not flip to their back and again: 20° between the two
      if (!this.backs.has(n)) this.backs.set(n, []);
      const b = this.backs.get(n)!, y = Math.abs(r.bodyY), was = b[i - 1];
      b[i] = was === undefined ? y > BACK : y > (was ? BACK - 10 : BACK + 20);
    }, 1);
    // the body goes with its hands: the shoulder first, the chest two frames later, the head last and the other way
    const busy = new Map<string, { L: V2; R: V2; still: boolean }[]>();
    each((i, n, r) => {
      if (!busy.has(n)) busy.set(n, []);
      const off = (s: Side): V2 => { const p = r.fig.joints[`hand${s}`], e = r.ease[s].at; return r.P[s] && !r.P.gait ? [p[0] / r.size - e[0], p[1] / r.size - e[1]] : [0, 0]; };
      busy.get(n)![i] = { L: off('L'), R: off('R'), still: !!r.P.still || r.P.follow === 0 };
    }, 1);
    for (const [n, b] of busy) {
      const wave = (fn: (x: (typeof b)[number]) => number, late: number, w_: number) => b.map((_, i) => { let W = 0, x = 0; for (let j = -9; j <= 9; j++) { const g_ = Math.exp(-((j / w_) ** 2) / 2), q = b[clamp(i - late + j, 0, N - 1)]; W += g_; x += g_ * (q.still ? 0 : fn(q)); } return x / W; });
      const sx = (s: Side, late: number) => wave((q) => clamp(q[s][0] / 90, -1, 1), late, 1.6), sy = (s: Side, late: number) => wave((q) => clamp(-q[s][1] / 100, -0.3, 1), late, 1.6);
      const X = { L: sx('L', -1), R: sx('R', -1) }, Y = { L: sy('L', -1), R: sy('R', -1) }, lean = wave((q) => clamp((q.L[0] + q.R[0]) / 110, -1, 1), 1, 2), up = wave((q) => clamp(-(q.L[1] + q.R[1]) / 160, -0.4, 1), 1, 2), late = wave((q) => clamp((q.L[0] + q.R[0]) / 110, -1, 1), 3, 2.4);
      this.go.set(n, b.map((_, i) => ({ lean: 4.5 * lean[i], sq: 2.4 * up[i], tilt: -4 * late[i], hx: 2.5 * late[i], sh: { L: [5 * X.L[i], -5 * Y.L[i]], R: [5 * X.R[i], -5 * Y.R[i]] } })));
    }
    each((_, n, r) => { for (const s of ['L', 'R'] as Side[]) { const k = n + s + (r.P[s] ? '+' : ''); sum.set(k, (sum.get(k) ?? 0) + r.fig.falls[s]); } }, 2);   // an arm that hangs by itself: a gesture later on changes no frame before it
    for (const [k, v] of sum) this.bends.set(k, v >= 0 ? 1 : -1);
    type Raw = { walks: boolean; side: number; ang: number; at: V2; kind: HandKind; free: boolean };
    const raw = new Map<string, Raw[]>(), put = (i: number, n: string, r: ReturnType<Solver['solveFig']>) => {
      for (const s of ['L', 'R'] as Side[]) {
        const k = n + s, h = r.P[s], p = r.fig.joints[`hand${s}`];
        if (!raw.has(k)) raw.set(k, []);
        raw.get(k)![i] = { walks: !!r.P.gait, side: h?.bend ?? (r.far ? Math.sign(r.fig.falls[s]) || 1 : undefined) ?? this.bends.get(k + (h ? '+' : '')) ?? 1, ang: r.fig.ang[s], at: [p[0] / r.size, p[1] / r.size], kind: kindOf(h, r.ease[s].kind), free: !r.hold[s] && !r.reach[s] && !REAR.includes(h?.kind ?? '') };
      }
    };
    const blur = (v: number[], sg: number) => v.map((_, i) => {
      let W = 0, x = 0;
      for (let j = Math.max(0, i - 6); j <= Math.min(N - 1, i + 6); j++) { const g_ = Math.exp(-(((j - i) / sg) ** 2) / 2); W += g_; x += g_ * v[j]; }
      return x / W;
    });
    each(put, 1);
    for (const [k, r] of raw) this.side.set(k, blur(r.map((x) => clamp(x.side, -1, 1)), 1.9));
    const way = new Map<string, { e: V2[]; tip: V2[]; bone: number[] }>();
    each((i, n, r) => {
      for (const s of ['L', 'R'] as Side[]) {
        const k = n + s, J = r.fig.joints, e = J[`elbow${s}`], h = J[`shoulder${s}`];
        if (!way.has(k)) way.set(k, { e: [], tip: [], bone: [] });
        const w_ = way.get(k)!;
        w_.e[i] = [(e[0] - h[0]) / r.size, (e[1] - h[1]) / r.size]; w_.tip[i] = r.fig.tips[s]; w_.bone[i] = r.fig.bone[s];
      }
    }, 1);
    for (const [k, w_] of way) this.elbow.set(k, glideElbow(w_.e, w_.tip, w_.bone, this.side.get(k)!));
    raw.clear();
    each(put, 1);                                                // again: the forearm lies as the smoothed elbow has it
    const wrists = new Map<string, { ang: number; shape: Shape }[]>();
    for (const [k, r] of raw) {
      const un: number[] = [];
      r.forEach((x, i) => un.push(i ? un[i - 1] + ((((x.ang - un[i - 1]) % 360) + 540) % 360) - 180 : x.ang));
      const base = blur(un, 1.5);
      let th = 0, dv = 0, at = -99, from: Shape = SHAPES[r[0].kind], now = from;
      wrists.set(k, r.map((x, i) => {
        const p = r[Math.max(0, i - 2)].at, a = rad(base[i]), v: V2 = [(x.at[0] - p[0]) / 2, (x.at[1] - p[1]) / 2];
        const drag = x.free ? clamp((-v[1] * Math.cos(a) + v[0] * Math.sin(a)) * 3, x.walks ? -10 : -32, x.walks ? 10 : 32) : 0;
        dv = (dv + (drag - th) * 0.3) * 0.58; th += dv;          // it hangs back, comes after, and swings a little past
        if (i && x.kind !== r[i - 1].kind) { from = now; at = i; }   // from where the fingers are, not from a whole shape
        now = between(from, SHAPES[x.kind], Math.min(1, (i - at + 1) / Math.max(4, Math.round(FINGERS * fps))));
        return { ang: base[i] + (x.free ? th : 0), shape: now };
      }));
    }
    for (const [k, v] of wrists) this.wrist.set(k, v);
    this.ready = true;
  }

  frame(i: number): Drawn {
    if (!this.ready) this.prepare();
    const { def, fps, place } = this.q, t = i / fps, w = this.world(t), c = w.cam();
    reset(place.light.tint ?? [1, 1, 1]);
    const names = Object.keys(def.cast), cards: Card[] = [], rows: Record<string, FigRow> = {}, groups: Row['groups'] = [], spk = this.speaker(t);
    const F = Object.fromEntries(names.map((n) => [n, this.fig(n, t, w)]));
    const dist = (p: V3) => Math.hypot(p[0] - c.pos[0], p[1] - c.pos[1]);
    const inGroup = new Set<string>();
    for (const tc of def.touch ?? []) {
      if (t < tc.from - 1e-6 || t > tc.to + 1e-6) continue;
      const anchor = [...tc.who].sort((a, b) => dist(F[a].pos) - dist(F[b].pos))[0], A = F[anchor], flat = Object.fromEntries(Object.entries(tc.flat ?? {}).map(([k, fn]) => [k, fn(t, w)]));
      const need = new Set([...tc.who.flatMap((n) => LAYERS.map((l) => `${n}.${l}`)), ...Object.keys(flat)]);
      if (new Set(tc.order).size !== tc.order.length) throw new Error(`touch ${tc.who.join(' + ')}: a layer is named twice in order`);
      for (const o of tc.order) if (!need.delete(o)) throw new Error(`touch ${tc.who.join(' + ')}: order names ${o}, which is no layer of theirs`);
      if (need.size) throw new Error(`touch ${tc.who.join(' + ')}: order leaves out ${[...need].join(', ')}`);
      const place_ = (n: string, at: V2, ends: V2[] = []) => carried(c.pos, F[n].pos, A.pos, at, ends);
      const svg = tc.order.map((o) => {
        if (o in flat) { const x = flat[o], j = jointOf(F[x.at.who].fig, x.at.part), T = place_(x.at.who, j); return `<g transform="matrix(${T.join(' ')}) translate(${f(j[0])} ${f(j[1])}) rotate(${f(x.turn ?? 0)}) scale(${F[x.at.who].size.toFixed(4)})">${x.svg}</g>`; }
        const [n, l] = o.split('.'), T = place_(n, ...layerAt(F[n].fig.joints, l as Layer)), wear = l === 'body' && F[n].P.wear ? `<g transform="scale(${F[n].size.toFixed(4)})">${F[n].P.wear}</g>` : '';
        const palm = /^hand/.test(l) ? F[n].fig.palms[l.slice(-1) as Side] ?? '' : '';
        return n === anchor ? palm + F[n].fig.layers[l as Layer] + wear : `<g transform="matrix(${T.join(' ')})">${palm}${F[n].fig.layers[l as Layer]}${wear}</g>`;
      }).join('');
      cards.push({ name: tc.who.join('+'), svg, pos: A.pos, push: 0, shadow: false, seen: true, feet: [] });
      tc.who.forEach((n) => inGroup.add(n));
      groups.push({ who: tc.who, anchor });
    }
    for (const n of names) {
      const r = F[n], L = r.fig.layers, order: Layer[] = r.back ? ['legs', 'armL', 'handL', 'armR', 'handR', 'body', 'head'] : r.far ? [`arm${r.far}`, `hand${r.far}`, 'legs', 'body', 'head', ...(r.far === 'L' ? ['armR', 'handR'] : ['armL', 'handL']) as Layer[]] : ['legs', 'body', 'head', 'armL', 'handL', 'armR', 'handR'];
      const lifts = (s: Side) => !!(r.P[s]?.to as { lift?: boolean } | undefined)?.lift;   // a hand on its way up does not share the depth of the one on the table
      const put = (l: Layer): 'base' | 'mid' | 'front' | 'L' | 'R' => {
        const s = l.slice(-1) as Side;
        if (!/^(arm|hand)/.test(l) || !r.off[s] || l === `arm${r.far}`) return 'base';
        return l.startsWith('arm') && r.bk[s] ? 'mid' : lifts(s) ? s : 'front';
      };
      const wear = r.P.wear ? `<g transform="scale(${r.size.toFixed(4)})">${r.P.wear}</g>` : '';
      const draw = (k: string) => order.filter((l) => put(l) === k).map((l) => (cut(l) || L[l]) + (l === 'body' ? wear : '')).join('');
      const own = inGroup.has(n), cut = (l: Layer) => (/^hand/.test(l) && r.fig.palms[l.slice(-1) as Side]) || '', whole = order.map((l) => cut(l) + L[l]).join('');
      const feet = [{ at: r.pos, sc: r.size }];
      if (own) cards.push({ name: n, svg: whole, pos: r.pos, push: 0, shadow: true, seen: false, feet });
      else {
        cards.push({ name: n, svg: draw('base'), pos: r.pos, push: 0, shadow: true, seen: true, feet });
        const mid = draw('mid'), front = draw('front'), n0 = dist(r.pos) - 0.12;
        if (mid) cards.push({ name: `${n}-m`, svg: mid, pos: r.pos, push: Math.min(n0, Math.max(0.02, ...(['L', 'R'] as Side[]).map((s) => r.bk[s]))), shadow: false, seen: true, feet: [] });
        for (const s of ['L', 'R'] as Side[]) if (cut(`hand${s}`)) cards.push({ name: `${n}-t${s}`, svg: L[`hand${s}`], pos: r.pos, push: Math.min(n0, r.off[s] + (r.P[s]!.split as number)), shadow: false, seen: true, feet: [] });
        if (front) cards.push({ name: `${n}-a`, svg: front, pos: r.pos, push: Math.min(n0, Math.max(lifts('L') ? 0 : r.off.L, lifts('R') ? 0 : r.off.R)), shadow: false, seen: true, feet: [] });
        for (const s of ['L', 'R'] as Side[]) if (draw(s)) cards.push({ name: `${n}-a${s}`, svg: draw(s), pos: r.pos, push: Math.min(n0, r.off[s]), shadow: false, seen: true, feet: [] });
      }
      const a = Math.atan2(c.pos[1] - r.pos[1], c.pos[0] - r.pos[0]) + rad(r.bodyY), J = r.fig.joints;
      rows[n] = { pos: r.pos, sc: r.size, yaw: r.headY, view: r.back ? 'back' : 'front', heading: deg(Math.atan2(Math.sin(a), Math.cos(a))), look: typeof r.P.look === 'string' ? r.P.look : undefined,
        joints: J, fingers: r.fig.fingers, world: Object.fromEntries(Object.entries(J).map(([k, v]) => [k, on(c.pos, r.pos, v[0], v[1])])), bone: r.fig.bone, holds: r.hold, reach: r.reach, lid: r.face.lid ?? 0.5, mk: r.face.mk ?? 'flat', ma: r.face.ma ?? 1,
        feet: [J.footL, J.footR], planted: r.planted, still: !!r.P.still, sit: !!r.P.sit, go: r.P.gait?.v ?? 0, wear: r.P.wear ? seed(r.P.wear) : 0, layers: own ? [] : LAYERS.map((l) => `${l}:${put(l)}`) };
    }
    for (const [k, a] of (def.air?.(t, w) ?? []).entries()) if (a.svg) cards.push({ name: `_${k}`, svg: a.svg, pos: a.at, push: (a.push ?? 0.07) + 0.0015 * k, shadow: false, seen: true, feet: [] });
    const props: Row['props'] = {};
    for (const n of Object.keys(def.props ?? {})) { const p = def.props![n](t, w); if (p) props[n] = { ...p, at: p.at, turn: p.turn ?? 0, tip: p.tip ?? 0 }; }
    let focus: number | null = null;
    const sharp = (o: string | number): number => { if (typeof o === 'number') return o; const z = matrix(c)[2], d = sub(o in def.cast ? w.at(o) : w.prop(o).at, c.pos); return -(d[0] * z[0] + d[1] * z[1] + d[2] * z[2]) * 0.94; };
    if (c.focus !== undefined) focus = typeof c.focus === 'object' ? lerp(sharp(c.focus.from), sharp(c.focus.to), sm(c.focus.k)) : sharp(c.focus);
    return { row: { i, t, cam: { pos: c.pos, look: c.look, lens: c.lens, focus, fstop: c.fstop ?? 2.6, R: matrix(c) }, figs: rows, props, groups, speaker: spk }, cards };
  }
}
/** The chest is no joint of the skeleton: between the head and the hip. */
const jointOf = (g_: Figure, p: Joint): V2 => p === 'chest' ? lerp(g_.joints.head, g_.joints.hip, 0.58) : g_.joints[p];
const LAYERS: Layer[] = ['legs', 'body', 'head', 'armL', 'handL', 'armR', 'handR'];

/** A grip of a thing as a point of the set, how far before it the hand is, and the thing's radius. */
function gripOf(place: Place, w: World, name: string, gr: string): { pt: V3; front: number; r: number } {
  const spec = place.props[name];
  if (!spec) throw new Error(`the place has no thing "${name}" (PROPS of its set: ${Object.keys(place.props).join(', ') || 'none'})`);
  const p = w.prop(name), r = spec.r ?? 0, h = spec.h ?? 2 * r, own = spec.grips?.[gr];
  let l: V3 | null = null, front = r + 0.03;
  if (own) { l = Array.isArray(own) ? own : own.at; if (!Array.isArray(own) && own.front !== undefined) front = own.front; }
  else if (r) {
    const c = w.cam().pos, a = Math.atan2(c[1] - p.at[1], c[0] - p.at[0]) - (p.turn ?? 0), side = (q: number): V3 => [r * Math.cos(a + q), r * Math.sin(a + q), h * 0.38];
    if (spec.rim && ['left', 'right', 'front'].includes(gr)) {   // a plate: held by its rim
      const [R, z] = spec.rim, q = gr === 'front' ? 0 : gr === 'right' ? Math.PI / 2 : -Math.PI / 2;
      l = [R * Math.cos(a + q), R * Math.sin(a + q), z]; front = gr === 'front' ? 0.03 : R + 0.02;
    }
    else if (gr === 'left' || gr === 'right') { l = side(gr === 'right' ? Math.PI / 2 : -Math.PI / 2); front = r + 0.02; }
    else if (gr === 'front') { l = side(0); front = 0.03; }
    else if (gr === 'top') { l = [0, 0, h + 0.05]; }
    else if (gr === 'in') { l = [0, 0, h + 0.02]; front = 0; }
  }
  if (!l) throw new Error(`${name} has no grip "${gr}" (there: ${[...Object.keys(spec.grips ?? {}), ...(r ? ['left', 'right', 'front', 'top', 'in'] : [])].join(', ')})`);
  const b = p.tip ?? 0, a = p.turn ?? 0, x = l[0] * Math.cos(b) + l[2] * Math.sin(b), z = -l[0] * Math.sin(b) + l[2] * Math.cos(b);
  return { pt: [p.at[0] + x * Math.cos(a) - l[1] * Math.sin(a), p.at[1] + x * Math.sin(a) + l[1] * Math.cos(a), p.at[2] + z], front, r };
}

/** Two feet of a walk: a planted foot goes back on the card exactly as fast as the body goes on. */
export const STANCE = 0.6;
function steps(phase: number, v: number, dir: V2, cam: V3, pos: V3, size: number, ay: number) {
  const n = Math.hypot(cam[0] - pos[0], cam[1] - pos[1]) || 1, nx = (cam[0] - pos[0]) / n, ny = (cam[1] - pos[1]) / n;
  const lat = Math.abs(dir[0] * -ny + dir[1] * nx), cyc = cycle(v), L = ((v * lat) / U / size) * STANCE * cyc, side = ay > 22 && ay < 158 ? 1 : 0, feet: Foot[] = [], planted: boolean[] = [];
  const amp = clamp(v / 0.9, 0.35, 1.3);
  for (const o of [0, 0.5]) {
    const p = (((phase + o) % 1) + 1) % 1, S = (x: number) => { x = clamp(x); return x * x * (3 - 2 * x); };
    planted.push(p < STANCE * 0.75);
    if (p < STANCE) { const q = p / STANCE; feet.push([L / 2 - L * q, -7 * amp * S((q - 0.75) / 0.25), side * (-14 * (1 - S(q / 0.15)) + 26 * S((q - 0.75) / 0.25)) * amp, S((q - 0.7) / 0.3)]); }
    else { const q = (p - STANCE) / (1 - STANCE); feet.push([-L / 2 + L * S(q), (-7 * (1 - q) - 20 * Math.sin(Math.PI * q)) * amp, side * (26 + 14 * Math.sin(Math.PI * q) - 40 * S(q)) * amp, 1 - S((q - 0.7) / 0.3)]); }
  }
  if (!side) { feet[0] = [-14 + feet[0][0] * 0.4, feet[0][1], 0]; feet[1] = [14 + feet[1][0] * 0.4, feet[1][1], 0]; }
  return { feet: feet as [Foot, Foot], planted, drop: 1.6 * amp * (1 + Math.cos(4 * Math.PI * phase)), swing: Math.cos(2 * Math.PI * phase) * amp, side };
}
/** Seconds of two steps: quicker walkers step quicker. */
export const cycle = (v: number) => clamp(0.98 - 0.2 * v, 0.46, 0.98);
