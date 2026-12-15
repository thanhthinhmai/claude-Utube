// specs/065: the 3D camera is switched on per film with withCam(def, props, options) in index.tsx. Without it
// nothing changes (old films). Shots read the options with useCamMode().
import React, { createContext, useContext } from 'react';
import type { EpisodeDef, EpisodeProps } from '../episode';

export type Light = { az: number; el: number }; // az: compass degrees the light comes FROM (0 = +z, 90 = +x)
export type CamOpts = { auto?: boolean; volume?: boolean; light?: Light; board?: boolean };
export type CamModeValue = { on: boolean; auto: boolean; volume: boolean; light: Light };

const OFF: CamModeValue = { on: false, auto: false, volume: false, light: { az: 300, el: 40 } };
const Ctx = createContext<CamModeValue>(OFF);

export const useCamMode = () => useContext(Ctx);
export const CamModeProvider: React.FC<{ value: CamModeValue; children: React.ReactNode }> = ({ value, children }) => (
  <Ctx.Provider value={value}>{children}</Ctx.Provider>
);

export const camModeOf = (o: CamOpts = {}): CamModeValue => ({
  on: true,
  auto: o.auto ?? true,
  volume: o.volume ?? true,
  light: o.light ?? OFF.light,
});

export type CamEpisodeDef = EpisodeDef & { camMode?: CamModeValue; Cam?: React.FC; CamData?: React.FC; CamEdge?: React.FC; camTotal?: number };
type Extra = (def: EpisodeDef, p: EpisodeProps, mode: CamModeValue) => Partial<CamEpisodeDef>;
const EXTRAS: Extra[] = [];
/** The board and data compositions register here (board.tsx), so mode.tsx stays small. */
export const addCamExtra = (x: Extra) => { EXTRAS.push(x); };

/** Switch the 3D camera on for an episode, in place (stage.py needs `export const x = defineEpisode(` as it is):
 *   const ep = { timeline, shots, bg };
 *   export const film = defineEpisode('Film', ep);
 *   withCam(film, ep, { auto: true });          // delete this line to switch the camera off */
export const withCam = (def: EpisodeDef, p: EpisodeProps, o: CamOpts = {}): CamEpisodeDef => {
  const out = def as CamEpisodeDef;
  const mode = camModeOf(o);
  const Main = def.Main;
  out.camMode = mode;
  const Board = def.Board;
  out.Main = () => <CamModeProvider value={mode}><Main /></CamModeProvider>;
  out.Board = () => <CamModeProvider value={mode}><Board /></CamModeProvider>;
  if (o.board !== false) EXTRAS.forEach((x) => Object.assign(out, x(def, p, mode)));
  return out;
};
