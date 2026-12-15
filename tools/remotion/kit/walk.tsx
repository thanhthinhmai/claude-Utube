import { joints, Pose } from './rig';

// specs/068: the front walk of the reference channel. Not exported from kit/index.ts: films import
// '../../engine/walk', and this file counts in the kit hash only for films importing it (film.uses_walk), so adding
// it does not force full re-renders of other films.

/**
 * A walk facing the camera (toward it, away, or sideways while facing us), the way the reference draws it: a step is
 * one leg tilting out into an A while the other stays straight, then the other side; legs never cross and stay
 * straight (no knee lift, the feet stay on the ground); about `period` frames a step; the hips sway a little toward
 * the standing leg. Gives leg angles, the hip offset `x` to ADD to the walker's position, tilt and headTilt; no arms
 * (they keep their own action). `speed` 0..1 eases the steps out to a planted stance.
 */
export type FrontWalk = { facing?: 1 | -1; speed?: number; period?: number; amp?: number; stance?: number; scale?: number };
export const frontWalk = (t: number, o: FrontWalk = {}): Pick<Pose, 'x' | 'legL' | 'legR' | 'tilt' | 'headTilt'> => {
  const { facing = 1, speed = 1, period = 10, amp = 11, stance = 3, scale = 1 } = o;
  const sp = Math.max(0, Math.min(1, speed));
  const s = Math.sin((Math.PI * t) / period);
  const outL = stance + amp * sp * Math.max(0, s);
  const outR = stance + amp * sp * Math.max(0, -s);
  // joints() places a leg's foot at x = facing·sin(a): outward is -a for the left leg, +a for the right, times facing
  return {
    x: -3 * scale * sp * s,                       // the hips go over the standing leg (the one not tilting out)
    legL: { a: -outL * facing, b: 0 },
    legR: { a: outR * facing, b: 0 },
    tilt: -1.5 * sp * s,
    headTilt: 1 * sp * s,
  };
};

/** True when a pose's feet cross or stack (the left foot is not left of the right one). */
export const feetCrossed = (pose: Pose): boolean => {
  const j = joints(pose);
  return j.legL.end.x >= j.legR.end.x;
};

/**
 * The reference's standing pose, for a whole film at its one draw point (e.g. the film's `P` wrapper around Hero):
 * a straight leg that points inward or up to `stance`+3° outward is set to `stance` degrees outward, so the feet stand
 * about a foot apart instead of touching; the shoes point outward (`toes`). Bent legs (b ≠ 0: kicks, sitting, knees
 * up) and legs spread wide on purpose are left alone; the change fades out as a knee bends (|b| 0→10) as a leg goes
 * from 8° to 12° inward and from `stance`+3° to `stance`+6° outward, so animated legs never jump. Profile poses (|yaw| > 0.5) only get the shoes.
 */
export const standFront = (p: Pose, stance = 3): Pose => {
  const fix = (l: Pose['legL'], side: 1 | -1): Pose['legL'] => {
    if (Math.abs(p.yaw) > 0.5) return l;
    const out = side * p.facing * l.a;                       // + = outward (basePose's 5/-5 is inward facing 1, outward facing -1)
    const wb = Math.max(0, 1 - Math.abs(l.b) / 10);
    const wo = Math.max(0, Math.min(1, (out + 12) / 4, (stance + 6 - out) / 3));
    const w = wb * wo;
    return w > 0 ? { ...l, a: l.a + w * (side * p.facing * stance - l.a) } : l;
  };
  return { ...p, legL: fix(p.legL, -1), legR: fix(p.legR, 1), toes: p.toes ?? 1 };
};
