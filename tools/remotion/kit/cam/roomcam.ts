// specs/065: the 3D camera for rooms made with makeRoom (research R5, R6), with no redrawing.
// A makeRoom room is a pinhole picture of a box: the camera looks straight at the back wall from vp, the back wall
// is at depth 1 and the front at 1/S (in back-wall units). So the room is a real box, and a real camera can move in
// it: across and up by c (px at the back wall, screen axes) and forward by cz (a part of the back wall's distance).
// applyRoomCam swaps the room's P, Q, s and vp for that camera while one shot draws; everything the sets draw with
// r.P / r.Q / feetAt, and the kit Box culling (which reads r.vp), follows. The set is drawn under the back-wall
// transform T, so things painted at fixed points of the back wall move with it. resetRoom puts the room back.
import type { Room } from '../room';
import { Cam3, fPx, P3 } from './cam3d';

type Pt = { x: number; y: number };
type Fns = { P: Room['P']; Q: Room['Q']; s: Room['s']; vp: Pt };
const ORIG = new WeakMap<Room, Fns>();

export type RoomWorld = {
  room: Room;
  width: number; // back wall width, m
  S: number;
  fpx: number; // focal length (px) of the home camera
  pxPerM: number; // px per meter at the back wall
  Db: number; // back wall distance from the home camera, m
  hCam: number; // home camera height above the floor, m
  turnMax: number; // degrees a converted room may turn
};

const HOME_FOV = 50;
const WORLDS = new WeakMap<Room, RoomWorld>();

const RIG_PX = 378; // the kit rig standing at scale 1, head top to feet (px)

/** The one declaration that makes an old room usable by the 3D camera: the back wall's width in meters, or the body
 * scale people have on its floor (set k, 0.5 = adult), from which the width follows (a person is 1.7 m). */
export const roomWorld = (room: Room, o: { width?: number; personK?: number } = {}): RoomWorld => {
  const had = WORLDS.get(room);
  if (had && o.width === undefined && o.personK === undefined) return had;
  const wpx0 = room.back.x1 - room.back.x0;
  const width = o.width ?? (o.personK ? (wpx0 * 1.7) / (RIG_PX * o.personK) : had?.width ?? 6);
  if (had && had.width === width) return had;
  const fpx = fPx({ fov: HOME_FOV });
  const wpx = room.back.x1 - room.back.x0;
  const pxPerM = wpx / width;
  const S = 1 / origOf(room).s(0) * origOf(room).s(1);
  const rw: RoomWorld = { room, width, S, fpx, pxPerM, Db: (fpx * width) / wpx, hCam: (room.back.y1 - origOf(room).vp.y) / pxPerM, turnMax: 10 };
  WORLDS.set(room, rw);
  return rw;
};

const origOf = (r: Room): Fns => {
  let o = ORIG.get(r);
  if (!o) { o = { P: r.P, Q: r.Q, s: r.s, vp: r.vp }; ORIG.set(r, o); }
  return o;
};

/** Put the room back as makeRoom made it (call at the start of every shot that draws it). */
export const resetRoom = (r: Room) => {
  const o = origOf(r);
  Object.assign(r, { P: o.P, Q: o.Q, s: o.s, vp: o.vp });
  return o;
};

/** A room point (u, v, w) in meters: x across from the home camera's axis, y up from the floor, z from the camera. */
export const roomPoint = (rw: RoomWorld, u: number, v: number, w: number): P3 => {
  const o = origOf(rw.room);
  const b = rw.room.back;
  const z = rw.Db * (1 / o.s(w));
  return [((b.x0 + (b.x1 - b.x0) * u) - o.vp.x) / rw.pxPerM, rw.hCam - ((b.y0 + (b.y1 - b.y0) * v) - o.vp.y) / rw.pxPerM, z];
};

export type RoomShot = { T: string; moved: (p: Pt, w: number) => Pt; cam: Cam3; c: Pt; cz: number };

/** Film the room from a moved camera. c: px at the back wall (screen axes); cz: part of the back wall distance;
 * turn (degrees, at most turnMax) is a pan of f tan(angle). */
export const applyRoomCam = (rw: RoomWorld, c: Pt, cz: number, turn: { yaw?: number; pitch?: number } = {}): RoomShot => {
  const r = rw.room;
  const o = resetRoom(r);
  const vp = o.vp;
  const P = (u: number, v: number, w: number) => {
    const p = o.P(u, v, w);
    const z = 1 / o.s(w);
    const m = (1 - cz) / (z - cz);
    return { x: vp.x + ((p.x - vp.x) * z - c.x) * m + c.x, y: vp.y + ((p.y - vp.y) * z - c.y) * m + c.y };
  };
  const s = (w: number) => (1 - cz) / (1 / o.s(w) - cz);
  const Q = (a: [number, number, number][]) => a.map(([u, v, w]) => { const q = P(u, v, w); return `${q.x.toFixed(1)},${q.y.toFixed(1)}`; }).join(' ');
  Object.assign(r, { P, s, Q, vp: { x: vp.x + c.x, y: vp.y + c.y } });
  const kb = 1 / (1 - cz);
  const yaw = Math.max(-rw.turnMax, Math.min(rw.turnMax, turn.yaw ?? 0));
  const pitch = Math.max(-rw.turnMax, Math.min(rw.turnMax, turn.pitch ?? 0));
  const tx = -rw.fpx * Math.tan((yaw * Math.PI) / 180);
  const ty = rw.fpx * Math.tan((pitch * Math.PI) / 180);
  const moved = (p: Pt, w: number) => {
    const z = 1 / o.s(w);
    return { x: vp.x + ((p.x - vp.x) * z - c.x) / (z - cz) + tx, y: vp.y + ((p.y - vp.y) * z - c.y) / (z - cz) + ty };
  };
  const T = `translate(${(vp.x - kb * c.x + tx).toFixed(2)} ${(vp.y - kb * c.y + ty).toFixed(2)}) scale(${kb.toFixed(5)}) translate(${-vp.x} ${-vp.y})`;
  const cam: Cam3 = { pos: [c.x / rw.pxPerM, rw.hCam - c.y / rw.pxPerM, cz * rw.Db], yaw, pitch, fov: HOME_FOV, focus: rw.Db * 0.6 };
  return { T, moved, cam, c, cz };
};

/** A camera in meters mapped onto the room (position across, up, forward; a small turn). */
export const roomCamFromCam = (rw: RoomWorld, cam: Cam3) => ({
  c: { x: cam.pos[0] * rw.pxPerM, y: (rw.hCam - cam.pos[1]) * rw.pxPerM },
  cz: cam.pos[2] / rw.Db,
  turn: { yaw: cam.yaw, pitch: cam.pitch },
});

/** The home camera of the room, in meters. */
export const homeCam = (rw: RoomWorld): Cam3 => ({ pos: [0, rw.hCam, 0], yaw: 0, pitch: 0, fov: HOME_FOV, focus: rw.Db * 0.6 });

/** The automatic move (research R6): sideways through the room and a little forward, sized by the room's depth so the
 * nearest person slides at most ~200 px past the subject and grows at most ~10 %, ending away from the subject. */
export const autoCam = (
  rw: RoomWorld,
  o: { zoom: number; subjectW: number; near?: { w: number; x: number } | null; subjectX: number; t: number; len: number; f: number },
) => {
  const s = origOf(rw.room).s;
  const u = 1 - Math.pow(1 - Math.max(0, Math.min(1, o.t / Math.max(1, o.len))), 1.5);
  const zS = 1 / s(o.subjectW);
  const zN = 1 / s(Math.max(o.near?.w ?? o.subjectW, o.subjectW));
  const zoom = Math.max(1, o.zoom);
  // exact budget: the near card's screen x against the subject's, from the shot's start (c = -A, no push) to its end
  // (c = +A, full push), is |dR - A (g0 + g1)| at worst; keep it at 200 px (the push spreads near things outward too)
  const czMax = Math.min(0.05, 0.09 * zN);
  const vpx = origOf(rw.room).vp.x;
  const nx = o.near ? o.near.x : vpx;
  const R = (cz: number) => vpx + ((nx - vpx) * zN) / (zN - cz) - (vpx + ((o.subjectX - vpx) * zS) / (zS - cz));
  const g = (cz: number) => 1 / (zN - cz) - 1 / (zS - cz);
  const dR = Math.abs(R(czMax) - R(0));
  const gk = Math.max(g(0) + g(czMax), 2 * Math.abs(1 / zS - 1), 0.6); // the back wall slides against the subject too
  const A = Math.min(130 / Math.sqrt(zoom), Math.max(30, 200 / zoom - dR) / gk);
  const side = o.near ? Math.sign(o.near.x - o.subjectX) : 0;
  const dir = side ? -side : Math.floor((o.f - o.t) / 11) % 2 ? 1 : -1;
  return { c: { x: dir * A * (2 * u - 1), y: 0 }, cz: czMax * u };
};

/** The pan that keeps screen point p (at room depth w) where it was before the move. */
export const keepAt = (shot: RoomShot, p: Pt, w: number) => {
  const q = shot.moved(p, w);
  return { x: p.x - q.x, y: p.y - q.y };
};
