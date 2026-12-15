// specs/065: people and props as cards standing in the set. The camera places them (feet on the floor point, size by
// distance) and turns them: the angle between where a person faces and the line to the camera picks the rig's yaw
// (-1 profile facing screen-left, 0 front, 1 profile facing screen-right) and back (seen from behind).
import { Cam3, P3, basis, project } from './cam3d';

const RAD = Math.PI / 180;
type Pt = { x: number; y: number };

/** The horizontal unit vector from a card to the camera, and the one at right angles to it on the camera's right. */
const lineOfSight = (cam: Cam3, at: P3) => {
  const { r } = basis(cam);
  const dx = cam.pos[0] - at[0], dz = cam.pos[2] - at[2];
  const n = Math.hypot(dx, dz) || 1;
  const v: P3 = [dx / n, 0, dz / n];
  let rp: P3 = [v[2], 0, -v[0]];
  if (rp[0] * r[0] + rp[2] * r[2] < 0) rp = [-rp[0], 0, -rp[2]];
  return { v, rp };
};

/** The signed angle (degrees) of a facing direction against the line from the card to the camera; + = the person
 * looks toward screen-right. 0 = straight at the camera, +-180 = straight away. Facing: 0 = +z, 90 = +x. */
export const turnAngle = (cam: Cam3, at: P3, facing: number) => {
  const F: P3 = [Math.sin(facing * RAD), 0, Math.cos(facing * RAD)];
  const { v, rp } = lineOfSight(cam, at);
  return Math.atan2(F[0] * rp[0] + F[2] * rp[2], F[0] * v[0] + F[2] * v[2]) / RAD;
};

/** The world facing that, seen from camera `home`, gives the rig yaw `yaw0` (and back). */
export const facingFrom = (home: Cam3, at: P3, yaw0: number, back = false) => {
  const a = (back ? Math.sign(yaw0 || 1) * (180 - Math.min(1, Math.abs(yaw0)) * 90) : Math.max(-1, Math.min(1, yaw0)) * 90) * RAD;
  const { v, rp } = lineOfSight(home, at);
  const F = [Math.cos(a) * v[0] + Math.sin(a) * rp[0], Math.cos(a) * v[2] + Math.sin(a) * rp[2]];
  return Math.atan2(F[0], F[1]) / RAD;
};

/** Rig yaw and back for a turn angle (degrees). */
export const rigTurn = (a: number) => {
  const A = Math.abs(a);
  if (A <= 90) return { yaw: Math.max(-1, Math.min(1, a / 90)), back: 0 };
  return { yaw: Math.sign(a) * Math.max(0, Math.min(1, (180 - A) / 90)), back: 1 };
};

export type CardPose = { x: number; feetY: number; scale: number; depth: number; yaw: number; back: number; a: number };

/** A card at floor point `at` (meters) facing `facing` (degrees, 0 = +z) through camera cam. `h` is its height in
 * meters and `px` the drawn height in px at scale 1, so scale = k * h / px. Null behind the near limit. */
export const cardPose = (cam: Cam3, at: P3, facing: number, o: { h?: number; px?: number; flip?: { at: number; t: number; to: number } } = {}): CardPose | null => {
  const s = project(cam, at);
  if (!s) return null;
  const h = o.h ?? 1.6;
  const px = o.px ?? 560;
  const a = turnAngle(cam, at, facing);
  let { yaw, back } = rigTurn(a);
  if (o.flip) back = o.flip.t >= o.flip.at ? o.flip.to : 1 - o.flip.to;
  return { x: s.x, feetY: s.y, scale: (s.k * h) / px, depth: s.d, yaw, back, a };
};

/** The one frame of a shot where a card turns between front and back (null if it does not): the first frame whose
 * turn angle crosses 90 degrees; `to` is the side after it. */
export const flipFrame = (camAt: (t: number) => Cam3, at: P3, facing: number, len: number) => {
  let was = Math.abs(turnAngle(camAt(0), at, facing)) > 90;
  for (let t = 1; t < len; t++) {
    const now = Math.abs(turnAngle(camAt(t), at, facing)) > 90;
    if (now !== was) return { at: t, to: now ? 1 : 0 };
    was = now;
  }
  return null;
};

/** Screen offsets of a point p in px from a card's feet (for hands and props), unused fields allowed. */
export type CardScreen = Pt & { scale: number };
