// specs/076 US1: the Design step of a Remotion film: model sheets (cast, sets, props) drawn with the film's own code.
// A film declares them in episode/design.tsx (`export const DESIGN: Sheet[]`); the stage wraps the episode with
// withDesign() so Root registers <Id>Design (frame i = sheet i). Sheets are pure: no time, no random.
// This file is not counted in any film's kit hash (sheets never draw in shots), so editing it never re-renders video.
import React from 'react';
import { Board, ShotProps, Timeline } from './episode';
import type { Expr, Pose } from './rig';

export type SheetGroup = 'cast' | 'sets' | 'props';
export type Sheet = {
  id: string; // D1, D2 … unique, in order
  group: SheetGroup;
  name: string; // shown on the app
  item: string; // the cast, set or prop code name it shows ('*' for a line-up)
  variant?: string; // day, night, dark, front, three_quarter, side, expressions, lineup
  t?: number; // the clock the sheet is drawn at (default 0)
  C: React.FC<ShotProps>;
};

/** Draw one person: x, y = feet on the floor, s = scale, p = pose overrides (yaw, expr, facing…). */
export type DrawWho = (x: number, y: number, s: number, p?: Partial<Pose>) => React.ReactNode;

const INK = '#2A2630';
export const SHEET_BG = '#EFE7D4';

export const Label: React.FC<{ x: number; y: number; t: string; s?: number; fill?: string }> = ({ x, y, t, s = 30, fill = INK }) => (
  <text x={x} y={y} textAnchor="middle" fontFamily="sans-serif" fontWeight={700} fontSize={s} fill={fill}>{t}</text>
);

/** A sheet page: plain paper, a title band on top, a floor line. */
export const SheetPage: React.FC<{ title: string; bg?: string; floor?: number; children: React.ReactNode }> = ({ title, bg = SHEET_BG, floor, children }) => (
  <svg viewBox="0 0 1920 1080" width="100%" height="100%">
    <rect width={1920} height={1080} fill={bg} />
    {floor ? <line x1={40} x2={1880} y1={floor} y2={floor} stroke="#B9AE98" strokeWidth={3} /> : null}
    {children}
    <rect x={0} y={0} width={1920} height={64} fill={INK} opacity={0.82} />
    <Label x={960} y={44} t={title} s={32} fill="#FFF" />
  </svg>
);

/** Every character side by side at their real heights. */
export const CastLineup: React.FC<{ cast: { name: string; draw: DrawWho; s?: number }[]; title?: string; floor?: number }> = ({ cast, title = 'CAST LINE-UP: heights and colours side by side', floor = 960 }) => {
  const gap = 1760 / Math.max(1, cast.length);
  return (
    <SheetPage title={title} floor={floor}>
      {cast.map((c, i) => {
        const x = 80 + gap * (i + 0.5);
        return <g key={c.name}>{c.draw(x, floor, c.s ?? 1)}<Label x={x} y={floor + 60} t={c.name} /></g>;
      })}
    </SheetPage>
  );
};

/** One character turned: front, three-quarter, side (yaw 0, 0.5, 1) and from behind. */
export const CastTurn: React.FC<{ name: string; draw: DrawWho; s?: number; floor?: number; back?: boolean }> = ({ name, draw, s = 1.6, floor = 940, back = true }) => {
  const views: [string, Partial<Pose>][] = [['front', { yaw: 0 }], ['three-quarter', { yaw: 0.5 }], ['side', { yaw: 1 }]];
  if (back) views.push(['back', { back: 1 }]);
  const gap = 1760 / views.length;
  return (
    <SheetPage title={`${name}: turnaround`} floor={floor}>
      {views.map(([lab, p], i) => <g key={lab}>{draw(80 + gap * (i + 0.5), floor, s, p)}<Label x={80 + gap * (i + 0.5)} y={floor + 60} t={lab} /></g>)}
    </SheetPage>
  );
};

/** The expressions the script uses, one head and shoulders each. */
export const ExprRow: React.FC<{ name: string; draw: DrawWho; faces: Expr[]; s?: number }> = ({ name, draw, faces, s = 1.3 }) => {
  const per = Math.min(5, Math.max(1, faces.length));
  const rows = Math.ceil(faces.length / per);
  const gap = 1760 / per;
  const rowH = 980 / rows;
  return (
    <SheetPage title={`${name}: expressions`}>
      {faces.map((e, i) => {
        const x = 80 + gap * ((i % per) + 0.5);
        const y = 64 + rowH * (Math.floor(i / per) + 1) - 50;
        return <g key={e}>{draw(x, y, s / rows, { expr: e, blink: 0 })}<Label x={x} y={y + 40} t={e} /></g>;
      })}
    </SheetPage>
  );
};

/** One set, full frame, as the film draws it, with its name and how many shots use it. */
export const SetPlate: React.FC<{ name: string; uses?: number; children: React.ReactNode }> = ({ name, uses, children }) => (
  <svg viewBox="0 0 1920 1080" width="100%" height="100%">
    <rect width={1920} height={1080} fill={SHEET_BG} />
    {children}
    <rect x={0} y={0} width={1920} height={64} fill={INK} opacity={0.82} />
    <Label x={960} y={44} t={uses ? `${name} · ${uses} shots` : name} s={32} fill="#FFF" />
  </svg>
);

/** A reference hand (an open adult palm, 190 px long at scale 1) to show a prop's size. */
export const RefHand: React.FC<{ x: number; y: number; s?: number }> = ({ x, y, s = 1 }) => (
  <g transform={`translate(${x} ${y}) scale(${s})`} fill="#F1C9A5" stroke="#121019" strokeWidth={4} strokeLinejoin="round">
    <rect x={-48} y={-10} width={96} height={100} rx={36} />
    {[-36, -12, 12, 36].map((fx, i) => <rect key={i} x={fx - 10} y={-90 + Math.abs(fx) * 0.6} width={20} height={92 - Math.abs(fx) * 0.6} rx={10} />)}
    <rect x={40} y={10} width={20} height={64} rx={10} transform="rotate(-35 50 42)" />
  </g>
);

/** A prop at the film's scale next to a hand at the same scale; draw(x, y, s) draws the prop centred on x, y. */
export const PropSheet: React.FC<{ name: string; uses?: number; draw: (x: number, y: number, s: number) => React.ReactNode; s?: number; hand?: number }> = ({ name, uses, draw, s = 1, hand = 1 }) => (
  <SheetPage title={uses ? `${name} · ${uses} shots` : name} floor={900}>
    {draw(760, 560, s * 2.2)}
    <RefHand x={1260} y={600} s={hand * s * 2.2} />
    <Label x={760} y={980} t={`${name} (×2.2)`} />
    <Label x={1260} y={980} t="hand, same scale" />
  </SheetPage>
);

/** The episode with its design sheets: Root registers <Id>Design, one frame per sheet, drawn like the storyboard. */
export const withDesign = <E extends { id: string }>(ep: E, sheets: Sheet[]) => {
  const tl = {
    slug: ep.id, title: ep.id, fps: 30, total: Math.max(1, sheets.length), segments: [], fx: [], audio: {},
    shots: sheets.map((s, i) => ({ id: s.id, size: 'WS', key: s.t ?? 0, len: 30, first: i })),
  } as unknown as Timeline;
  const map = Object.fromEntries(sheets.map((s) => [s.id, s.C])) as Record<string, React.FC<ShotProps>>;
  return { ...ep, designCount: sheets.length, Design: () => <Board timeline={tl} shots={map} bg={SHEET_BG} /> };
};
