// specs/065 US4: people read as round, not flat. With the 3D camera on, each person gets a lit side and a shaded side
// from the set's main light, and a soft shadow on the floor away from it. The person stays the 2D rig: the shading is
// an SVG filter on the rig's body group (the rig applies `filter=url(#rimId)` in its own scale-1 frame), so every
// length below is in rig units and the look does not change with the person's size, the zoom or the render scale.
//
// The shading is a bevel: the person's alpha, blurred, is sampled a little toward the light and a little away from it;
// where the two differ is an edge, lit when it faces the light and shaded when it faces away. Thin limbs get a lit and a
// shaded edge too. The filter also keeps the soft drop shadow of the flat look, cast away from the light.
import React from 'react';
import type { Light } from './mode';

const RAD = Math.PI / 180;

/** The set's main light as seen by a camera turned `camYaw` degrees: `x` = toward screen-right (-1..1), `up` (0..1),
 * `back` = from behind the subject (+) or from the camera side (-), and `sx, sy` the unit direction toward the light
 * on screen (y down). Compass: az is where the light comes FROM, 0 = +z, 90 = +x (mode.tsx). */
export const lightOnScreen = (light: Light, camYaw = 0) => {
  const rel = (light.az - camYaw) * RAD;
  const ce = Math.cos(light.el * RAD);
  const x = ce * Math.sin(rel);
  const up = Math.sin(light.el * RAD);
  const back = ce * Math.cos(rel);
  const n = Math.hypot(x, up) || 1;
  return { x, up, back, sx: x / n, sy: -up / n };
};

/** rim: a thin coloured edge outside the silhouette on the light's side and a soft glow round it (like the kit's
 * rimR/rimL), for backlit scenes, in the same filter pass (nesting a second filter costs the GPU a second surface). */
export type VolumeRim = { color: string; glow?: string; glowO?: number };
export type VolumeLook = { blur?: number; reach?: number; gain?: number; shade?: string; shadeO?: number; lit?: string; litO?: number; rim?: VolumeRim | null };
const LOOK: Required<VolumeLook> = { blur: 22, reach: 20, gain: 2.2, shade: '#2E2A4A', shadeO: 0.42, lit: '#FFF2D8', litO: 0.26, rim: null };

const r2 = (v: number) => Math.round(v * 100) / 100;

/** The volume filter (and the floor-shadow blur) of one shot, once per frame inside the SVG. Pass `id` to the rig as
 * its rim filter: <P rim={id} shadow={0} />, and draw <CastShadow> under the person. */
export const VolumeDefs: React.FC<{ id: string; light: Light; camYaw?: number; look?: VolumeLook }> = ({ id, light, camYaw = 0, look }) => {
  const L = { ...LOOK, ...(look ?? {}) };
  const s = lightOnScreen(light, camYaw);
  const dx = r2(s.sx * L.reach), dy = r2(s.sy * L.reach);
  return (
    <defs>
      <filter id={id} x="-40%" y="-40%" width="180%" height="180%" colorInterpolationFilters="sRGB">
        <feGaussianBlur in="SourceAlpha" stdDeviation={L.blur} result="b" />
        {/* toward: the blurred alpha one reach toward the light; away: one reach away from it */}
        <feOffset in="b" dx={-dx} dy={-dy} result="toward" />
        <feOffset in="b" dx={dx} dy={dy} result="away" />
        <feComposite in="away" in2="toward" operator="arithmetic" k2={L.gain} k3={-L.gain} result="lit0" />
        <feComposite in="toward" in2="away" operator="arithmetic" k2={L.gain} k3={-L.gain} result="shade0" />
        <feComposite in="lit0" in2="SourceAlpha" operator="in" result="litM" />
        <feComposite in="shade0" in2="SourceAlpha" operator="in" result="shadeM" />
        <feFlood floodColor={L.lit} floodOpacity={L.litO} result="litC" />
        <feComposite in="litC" in2="litM" operator="in" result="lit" />
        <feFlood floodColor={L.shade} floodOpacity={L.shadeO} result="shadeC" />
        <feComposite in="shadeC" in2="shadeM" operator="in" result="shade" />
        {/* the soft drop shadow of the flat look (kit "soft"), cast away from the light */}
        <feGaussianBlur in="SourceAlpha" stdDeviation={5} result="db" />
        <feOffset in="db" dx={r2(-s.sx * 6)} dy={r2(Math.max(3, -s.sy * 6))} result="do" />
        <feFlood floodColor="#2A2630" floodOpacity={0.22} result="dc" />
        <feComposite in="dc" in2="do" operator="in" result="drop" />
        {L.rim ? (
          <>
            <feGaussianBlur in="SourceAlpha" stdDeviation={1.8} result="rb" />
            <feOffset in="rb" dx={r2(s.sx * 4)} dy={r2(Math.min(-1, s.sy * 4))} result="ro" />
            <feFlood floodColor={L.rim.color} floodOpacity={1} result="rc" />
            <feComposite in="rc" in2="ro" operator="in" result="rim" />
            <feGaussianBlur in="SourceAlpha" stdDeviation={14} result="gb" />
            <feFlood floodColor={L.rim.glow ?? L.rim.color} floodOpacity={L.rim.glowO ?? 0.35} result="gc" />
            <feComposite in="gc" in2="gb" operator="in" result="glow" />
          </>
        ) : null}
        <feMerge>
          {L.rim ? <feMergeNode in="glow" /> : null}
          {L.rim ? <feMergeNode in="rim" /> : null}
          <feMergeNode in="drop" />
          <feMergeNode in="SourceGraphic" />
          <feMergeNode in="shade" />
          <feMergeNode in="lit" />
        </feMerge>
      </filter>
      <filter id={`${id}-floor`} x="-50%" y="-200%" width="200%" height="500%">
        <feGaussianBlur stdDeviation={6} />
      </filter>
    </defs>
  );
};

/** A person's floor shadow: the contact shadow under the feet (as the rig draws it) and a longer soft shadow on the
 * floor away from the light, foreshortened by `fore` (how much of the floor the camera sees: ~0.3 at eye height).
 * `scale` is the rig's scale (378 px tall at 1). */
export const CastShadow: React.FC<{ id: string; x: number; feetY: number; scale: number; light: Light; camYaw?: number; fore?: number; o?: number }> = ({ id, x, feetY, scale, light, camYaw = 0, fore = 0.3, o = 1 }) => {
  const s = lightOnScreen(light, camYaw);
  const len = (378 * scale * 0.55) / Math.tan(Math.max(15, light.el) * RAD);
  // on the floor: away from the light sideways, toward the camera (down the screen) when the light is behind
  const vx = -s.x * len;
  const vy = s.back * len * fore;
  const cx = x + vx / 2, cy = feetY + 10 * scale + vy / 2;
  const rx = Math.hypot(vx, vy) / 2 + 40 * scale;
  const ang = (Math.atan2(vy, vx || 1e-6) * 180) / Math.PI;
  return (
    <g>
      <ellipse cx={x} cy={feetY + 10 * scale} rx={70 * scale} ry={12 * scale} fill="#000" opacity={0.1125 * o} />
      <ellipse cx={r2(cx)} cy={r2(cy)} rx={r2(rx)} ry={r2(16 * scale)} fill="#2A2630" opacity={0.16 * o}
        transform={`rotate(${r2(ang)} ${r2(cx)} ${r2(cy)})`} filter={`url(#${id}-floor)`} />
    </g>
  );
};

/** A filter id safe for url(#…) from React's useId. */
export const useVolumeId = (prefix = 'vol') => `${prefix}${React.useId().replace(/[^a-zA-Z0-9]/g, '')}`;
