// specs/065: the CamData composition (one frame). It asks every shot's probe about every frame of the timeline and
// logs camera.json (contracts/camera-json.md) to the browser console in chunks, which render.mjs (job "camdata")
// joins and writes. Pure: no drawing, no state. And CamEdge: the film drawn on a key colour without grade, grain or
// vignette, so camcheck finds empty background at the frame edges without mistaking dark corners for it.
import React, { useEffect } from 'react';
import { Episode } from '../episode';
import type { EpisodeProps, Seg } from '../episode';
import { addCamExtra, CamModeProvider } from './mode';
import type { ProbeFn } from './probe';

const CHUNK = 60000; // characters per console line (contract: at most 64 KB)
const r4 = (_k: string, v: unknown) => (typeof v === 'number' ? Math.round(v * 1e4) / 1e4 : v);
const clockAt = (s: Seg, f: number) => (s.t1 - s.t0 === s.b - s.a ? s.t0 + (f - s.a) : s.t0 + ((s.t1 - s.t0) * (f - s.a)) / (s.b - s.a));

/** camera.json for an episode (without film and film_hash: the CLI adds them). */
export const camData = (p: EpisodeProps) => {
  const tl = p.timeline;
  const shots: Record<string, { first: number; n: number; len: number; probe: boolean; path?: unknown; room?: string | null }> = {};
  const frames: unknown[] = [];
  for (const seg of tl.segments) {
    const info = tl.shots?.find((s) => s.id === seg.shot);
    const len = info?.len ?? seg.b - seg.a;
    const probe = (p.shots[seg.shot] as unknown as { probe?: ProbeFn } | undefined)?.probe;
    const row = (shots[seg.shot] = shots[seg.shot] ?? { first: seg.a, n: seg.b - seg.a, len, probe: !!probe });
    if (!probe) continue;
    for (let f = seg.a; f < seg.b; f++) {
      const pr = probe(clockAt(seg, f), len, f);
      if (!pr) continue;
      if (row.path === undefined) row.path = pr.path ?? null;
      if (row.room === undefined) row.room = pr.room?.name ?? (pr.set.kind === 'room' ? pr.set.name ?? null : null);
      const { path: _p, ...rest } = pr;
      frames.push({ f, shot: seg.shot, ...rest });
    }
  }
  return { fps: (tl as { fps?: number }).fps ?? 30, total: tl.total, shots, frames };
};

const CamDataFrame: React.FC<{ p: EpisodeProps }> = ({ p }) => {
  useEffect(() => {
    const text = JSON.stringify(camData(p), r4);
    const n = Math.max(1, Math.ceil(text.length / CHUNK));
    for (let i = 0; i < n; i++) console.log(JSON.stringify({ camdata: i, n, part: text.slice(i * CHUNK, (i + 1) * CHUNK) }));
  }, [p]);
  return <div style={{ width: '100%', height: '100%', background: '#000' }} />;
};

export const EDGE_KEY = '#FF00FF';

addCamExtra((_def, p, mode) => ({
  CamData: () => <CamDataFrame p={p} />,
  CamEdge: () => <CamModeProvider value={mode}><Episode {...p} looks={{}} grain={false} vignette={false} bg={EDGE_KEY} /></CamModeProvider>,
}));
