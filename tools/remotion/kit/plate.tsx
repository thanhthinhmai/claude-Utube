import React from 'react';
import { cancelRender, continueRender, delayRender, staticFile } from 'remotion';

// specs/085: a Blender background of the film (episode/plates.ts, written by `remotion plates`) and the place of a
// metre in it. Shots import this file directly ('../../engine/plate'), not through the kit's index, so films without
// plates keep their kit hash.

export type PlateCam = { loc: number[]; R: number[][]; F: number };
/** src: one picture (still) or one per tick of the shot's clock, the first at t = from. over: how much wider than the
 *  frame the picture is, for pushes and pans. */
export type PlateView = { id: string; src: string[]; w: number; h: number; over: number; from: number; cams: PlateCam[]; sha: string };

const index = (v: PlateView, t: number) => {
  if (v.src.length === 1) return 0;
  const i = Math.round(t) - v.from;
  if (!(i >= 0 && i < v.src.length))
    throw new Error(`plate ${v.id} has no picture for t = ${t} (it has ${v.from}..${v.from + v.src.length - 1}): run remotion plates, or keep t inside`);
  return i;
};

/** Where the point (x, y, z), in metres of the Blender set, is in the frame at the shot's clock t; s = pixels per metre there. */
export function at(v: PlateView, t: number, x: number, y: number, z = 0): { x: number; y: number; s: number } {
  const c = v.cams[index(v, t)];
  const d = [x - c.loc[0], y - c.loc[1], z - c.loc[2]];
  const [cx, cy, cz] = c.R.map((r) => r[0] * d[0] + r[1] * d[1] + r[2] * d[2]);
  if (cz > -0.01) throw new Error(`plate ${v.id}: the point (${x}, ${y}, ${z}) is behind the camera at t = ${t}`);
  const s = c.F / -cz;
  return { x: v.w / v.over / 2 + s * cx, y: v.h / v.over / 2 - s * cy, s };
}

/** The picture at the shot's clock t, centred on the frame, with the drawn things over it. Inside an <svg>. */
export const Plate: React.FC<{ view: PlateView; t: number; children?: React.ReactNode }> = ({ view, t, children }) => {
  const href = staticFile(view.src[index(view, t)]);
  const wait = React.useRef<number | null>(null);
  const go = () => {
    if (wait.current !== null) continueRender(wait.current);
    wait.current = null;
  };
  // Chrome takes the frame when React is done, the picture may still be loading: hold the frame. Not run by fframes.
  React.useLayoutEffect(() => {
    wait.current = delayRender(`plate ${view.id}`);
    return go;
  }, [href]);
  return (
    <g>
      <image key={href} href={href} x={(view.w / view.over - view.w) / 2} y={(view.h / view.over - view.h) / 2} width={view.w}
        height={view.h} onLoad={go} onError={() => cancelRender(new Error(`plate ${view.id}: ${href} cannot be read`))} />
      {children}
    </g>
  );
};
