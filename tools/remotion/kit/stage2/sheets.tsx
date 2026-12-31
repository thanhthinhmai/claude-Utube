// specs/092: the Design sheets of the second flat cast (engine/stage2), drawn by the code that draws the film.
import React from 'react';
import { Label, SheetPage } from '../design';
import type { Who } from './people';
import { Layer, figure, resting, sideOf } from './figure';
import type { Face } from '../stage/face';
import { reset } from '../stage/draw';

const Svg: React.FC<{ svg: string; x: number; y: number; s: number }> = ({ svg, x, y, s }) => (
  <g transform={`translate(${x} ${y}) scale(${s})`} dangerouslySetInnerHTML={{ __html: svg }} />
);

/** One figure standing as it does when it does nothing, with its own face; the ids start with n, so two figures of a sheet never share one. */
function stand(w: Who, yaw: number, face: Face, n: string): string {
  reset();
  const back = Math.abs(yaw) > 100, tw = back ? 0 : Math.min(1, Math.abs(yaw) / 57), d = yaw < 0 ? -1 : 1, side = sideOf(tw, back) > 0.5;
  const k_ = w.size ?? 1, at = resting(back ? { ...w, idle: 'hang' } : w, tw, d, back), on = (h: typeof at.L) => ({ ...h, at: [h.at[0] * k_, h.at[1] * k_] as [number, number] });   // a hand is given on the card, after the size
  const L = figure(w, { hands: { L: on(at.L), R: on(at.R) }, twist: tw, d, back, face: { yaw, ...face } }).layers;
  const far: Layer[] = d < 0 ? ['armL', 'handL'] : ['armR', 'handR'], near: Layer[] = d < 0 ? ['armR', 'handR'] : ['armL', 'handL'], all: Layer[] = ['armL', 'handL', 'armR', 'handR'];
  const order: Layer[] = back ? [...all, 'legs', 'body', 'head'] : side ? [...far, 'legs', 'body', 'head', ...near] : ['legs', 'body', 'head', ...all];
  return order.map((k) => L[k]).join('').replace(/id="([^"]+)"/g, `id="${n}$1"`).replace(/url\(#([^)]+)\)/g, `url(#${n}$1)`);
}

export const StageLineup: React.FC<{ cast: Record<string, Who>; s?: number }> = ({ cast, s = 2.6 }) => {
  const names = Object.keys(cast), gap = 1760 / Math.max(1, names.length), k = Math.min(s, gap / 130);
  return (
    <SheetPage title="Cast line-up" floor={960}>
      {names.map((n, i) => <g key={n}><Svg svg={stand(cast[n], 0, {}, `a${i}`)} x={80 + gap * (i + 0.5)} y={960} s={k} /><Label x={80 + gap * (i + 0.5)} y={1020} t={n} /></g>)}
    </SheetPage>
  );
};

/** Front, three quarters, both profiles, from behind. */
export const StageTurn: React.FC<{ name: string; who: Who; s?: number }> = ({ name, who, s = 2.5 }) => (
  <SheetPage title={`${name}: turnaround`} floor={960}>
    {([['front', 0], ['three quarters', 30], ['right', 57], ['left', -57], ['back', 180]] as [string, number][]).map(([lab, yaw], i) => (
      <g key={lab}><Svg svg={stand(who, yaw, {}, `t${i}`)} x={80 + 352 * (i + 0.5)} y={960} s={s} /><Label x={80 + 352 * (i + 0.5)} y={1020} t={lab} /></g>
    ))}
  </SheetPage>
);

/** The mouths the scenes use, head and shoulders. */
export const StageFaces: React.FC<{ name: string; who: Who; faces: string[] }> = ({ name, who, faces }) => {
  const per = Math.min(5, Math.max(1, faces.length)), rows = Math.ceil(faces.length / per), gap = 1760 / per, h = 980 / rows, s = Math.min(3.4, h / 150, gap / 130);
  return (
    <SheetPage title={`${name}: expressions`}>
      <defs><clipPath id="bust"><rect x={-90} y={-330} width={180} height={175} /></clipPath></defs>
      {faces.map((mk, i) => {
        const x = 80 + gap * ((i % per) + 0.5), y = 64 + h * Math.floor(i / per) + h / 2 - 20;
        return (
          <g key={mk}>
            <g transform={`translate(${x} ${y + 240 * s}) scale(${s})`} clipPath="url(#bust)" dangerouslySetInnerHTML={{ __html: stand(who, 20, { mk, ma: 0.8 }, `f${i}`) }} />
            <Label x={x} y={y + h / 2 - 6} t={mk} />
          </g>
        );
      })}
    </SheetPage>
  );
};
