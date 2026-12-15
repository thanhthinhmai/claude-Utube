// specs/065: what a 3D-camera shot tells the review board and the checks about one frame (pure, no drawing).
import type React from 'react';
import type { Cam3, P3 } from './cam3d';

export type ProbeCard = { i: number; at: P3; facing: number; h: number; yaw: number; back: number };
export type ProbeSet =
  | { kind: 'room'; name?: string; box: [P3, P3] }
  | { kind: 'world'; box: [P3, P3]; walls?: [P3, P3][] };
export type Probe = {
  cam: Cam3;
  set: ProbeSet;
  cards: ProbeCard[];
  subject?: number;
  path?: { keys: { t: number; pos: P3 }[]; t0: number };
  room?: { name?: string; turn: number };
};
export type ProbeFn = (t: number, len: number, f: number) => Probe | null;
type ShotFC = React.FC<{ t: number; len: number; f: number }>;
export type ProbedShot = ShotFC & { probe?: ProbeFn };

/** Attach a probe to a shot component (returns the same component). */
export const withProbe = <S extends ShotFC>(shot: S, probe: ProbeFn): S & { probe: ProbeFn } => Object.assign(shot, { probe });
