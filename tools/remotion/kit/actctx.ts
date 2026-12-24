// specs/072: the acting context, in its own module so rig.tsx and acting.tsx can both read it without a cycle.
import React from 'react';

export type Word = { w: string; s: number; e: number; p?: string };
export type ShotWord = { w: string; f0: number; f1: number; emph: boolean; n: number; i: number };
export type KeyMark = { word?: string; frame: number; what?: string; n?: number; who?: string };
export type SpeakMark = { who: string; from: number; to: number };
export type ActingData = {
  fps: number;
  shots: { id: string; first: number; len: number }[];
  words: Word[];
  keys?: Record<string, KeyMark[]>;
  speak?: Record<string, SpeakMark[]>;
  narration?: 'off' | 'hero';
  hero?: string;
};
/** What a shot renders inside: the film's data, the shot id, its clock t (shot frames) and the absolute frame F. */
export type ActingFrame = { d: ActingData; shot: string; t: number; F: number; words: ShotWord[]; seq?: { n: number } };
// specs/082: `seq` numbers the Heroes of one frame in render order (React renders a shot's subtree depth-first, the same
// way in Chrome and in Node). It replaces React.useId as the seed of an unnamed Hero: a client id counts every
// component mounted in the tab so far, a server id is something else again, and neither is the same on both paths.

export const ActingContext = React.createContext<ActingFrame | null>(null);

// A render-scoped copy for plain helpers that cannot use hooks (a film's poseOf): the shot wrapper sets it while it
// renders, and React renders a shot's subtree depth-first right after, one frame at a time per tab (research R1).
let CUR: ActingFrame | null = null;
export const setCur = (v: ActingFrame | null) => {
  CUR = v;
};
export const getCur = () => CUR;
