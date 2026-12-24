// specs/072 acting v2. Not exported from kit/index.ts: films import '../../engine/acting', and this file (with
// actface.ts, actctx.ts and the `act`-marked lines of rig.tsx) counts in the kit hash only for films importing it
// (film.uses_acting), so old films keep their hash and draw exactly as before.
import React from 'react';
import { ActingContext, ActingData, ActingFrame, KeyMark, SpeakMark, Word, setCur, getCur } from './actctx';
import { accentAt, hash, lookName, shiftAt, shotWords } from './actface';
import { LEG_LEN, Pose } from './rig';
import type { EpisodeProps, ShotProps } from './episode';

export * from './actface';
export type { ActingData, KeyMark, SpeakMark, Word, ActingFrame } from './actctx';

/** Turn acting on for an episode: every shot renders inside the acting context (frame, words, marks). */
export const withActing = (
  ep: EpisodeProps,
  data: { words: Word[]; keys?: Record<string, KeyMark[]>; speak?: Record<string, SpeakMark[]>; narration?: 'off' | 'hero'; hero?: string },
): EpisodeProps => {
  const tl = ep.timeline;
  const d: ActingData = { fps: tl.fps || 30, shots: tl.shots.map((s) => ({ id: s.id, first: s.first, len: s.len })), ...data };
  const shots = Object.fromEntries(
    Object.entries(ep.shots).map(([id, S]) => {
      const W: React.FC<ShotProps> = (p) => {
        const v: ActingFrame = { d, shot: id, t: p.t, F: p.f, words: shotWords(d, id), seq: { n: 0 } };
        setCur(v);
        return (
          <ActingContext.Provider value={v}>
            <S {...p} />
          </ActingContext.Provider>
        );
      };
      W.displayName = `Acting(${id})`;
      return [id, W];
    }),
  );
  return { ...ep, shots };
};

/** Body life for film helpers that also place props (so the props follow): a slow weight shift with the feet kept
 *  planted, and the accent around keyed actions of this character (keys[shot][].who). Without acting: the same pose. */
export const liven = (pose: Pose, t: number, o: { seed?: number; look?: object; size?: number } = {}): Pose => {
  const c = getCur();
  if (!c || pose.still) return pose;
  const name = pose.who ?? lookName(o.look as object);
  const seed = name ? hash(name) : hash(`s${o.seed ?? 1}`);
  const k = (o.size ?? 1) * (pose.scale < 0.6 ? 0.5 : 1);
  const out: Pose = { ...pose, who: name ?? pose.who };
  const seated = (pose.legL?.b ?? 0) < -45 || (pose.legR?.b ?? 0) < -45;
  if (!pose.walking && !seated) {
    const w = shiftAt(c.F, seed, c.d.fps);
    const dl = w.dl * k;
    const da = (Math.asin(Math.max(-0.5, Math.min(0.5, dl / LEG_LEN))) * 180) / Math.PI;
    out.x = pose.x + dl * pose.scale;
    out.legL = { a: pose.legL.a - da, b: pose.legL.b };
    out.legR = { a: pose.legR.a - da, b: pose.legR.b };
    out.tilt = pose.tilt + w.tilt * k - dl * 0.12;
  }
  if (name) {
    const ks = (c.d.keys?.[c.shot] ?? []).filter((m) => m.who === name).map((m) => m.frame);
    if (ks.length) {
      const a = accentAt(t, ks) * (o.size ?? 1);
      out.squash = (out.squash ?? 0) + 0.035 * a;
      out.tilt = out.tilt - 2 * pose.facing * a;
    }
  }
  return out;
};

/** The acting frame of the shot being rendered (null without acting). */
export const useActingFrame = () => React.useContext(ActingContext);
