// specs/065 US3: the camera board (composition <Id>Cam), after the one-take demo's panels: 1 the camera path from
// above, 2 the 3D layout seen from behind the film camera, 3 the finished film, 4 the shot strip, the camera height
// over time and the lens. Everything comes from the shots' probes (the same numbers the film is drawn with), so it
// works for any film with withCam: rooms, world sets, people as cards.
import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import type { EpisodeProps } from '../episode';
import { addCamExtra } from './mode';
import { camData } from './data';
import { basis, P3 } from './cam3d';

const FONT = "'DejaVu Sans', 'Noto Sans', sans-serif";
const C = { bg: '#0A0D13', panel: '#10151E', grid: '#1A2230', text: '#E8EDF5', dim: '#8792A3', cam: '#F0A040', card: '#4FD1FF', set: '#5E7A3A', floor: '#2A2116' };
const PALETTE = ['#4FA3E0', '#5FC08F', '#E0A04A', '#C77DD6', '#E06A6A', '#4FD1C5', '#D6C24F', '#8F9BE0'];
const W = 930;
const H = 490;
const RAD = Math.PI / 180;

type Card = { i: number; at: P3; facing: number; h: number; yaw: number; back: number };
type Fr = { f: number; shot: string; cam: { pos: P3; yaw: number; pitch: number; fov: number; focus: number }; set: { kind: string; box: [P3, P3] }; cards: Card[] };
type Data = { total: number; fps: number; shots: Record<string, { first: number; n: number; probe: boolean; path?: { keys: { t: number; pos: P3 }[]; t0: number } | null }>; frames: Fr[] };

const fmt = (v: number, n = 1) => v.toFixed(n).replace('.', ',');
const CACHE = new WeakMap<EpisodeProps, Data>();
const dataOf = (p: EpisodeProps): Data => {
  let d = CACHE.get(p);
  if (!d) { d = camData(p) as unknown as Data; CACHE.set(p, d); }
  return d;
};

// ---------- panel frame ----------
const Panel: React.FC<{ x: number; y: number; title: string; sub: string; children: React.ReactNode }> = ({ x, y, title, sub, children }) => (
  <div style={{ position: 'absolute', left: x, top: y, width: W, height: H + 36 }}>
    <div style={{ fontFamily: FONT, color: C.text, fontSize: 19, fontWeight: 700, letterSpacing: 1 }}>
      {title}
      <span style={{ fontWeight: 400, color: C.dim, fontSize: 14, marginLeft: 14, letterSpacing: 0 }}>{sub}</span>
    </div>
    <div style={{ position: 'absolute', top: 34, left: 0, width: W, height: H, background: C.panel, borderRadius: 8, overflow: 'hidden', border: '1px solid #1F2836' }}>{children}</div>
  </div>
);

const Badge: React.FC<{ fr: Fr; fps: number; color: string; name: string; text: string }> = ({ fr, fps, color, name, text }) => (
  <g fontFamily={FONT}>
    <rect x={0} y={0} width={W} height={52} fill={C.panel} opacity={0.85} />
    <text x={16} y={22} fill={C.text} fontSize={17} fontWeight={700}>{fmt(fr.f / fps, 2)}s</text>
    <rect x={92} y={6} width={200} height={22} rx={4} fill={color} />
    <text x={100} y={22} fill="#0A0D13" fontSize={13} fontWeight={700}>{name}</text>
    <text x={16} y={44} fill={C.dim} fontSize={13}>{text}</text>
  </g>
);

// ---------- 1: from above (z to the right, x down: the camera looks right at yaw 0) ----------
const MapPanel: React.FC<{ d: Data; fr: Fr; color: (s: string) => string; name: string }> = ({ d, fr, color, name }) => {
  const shotFr = d.frames.filter((a) => a.shot === fr.shot);
  // fit the cameras and the people of the whole film, plus a margin, inside the box of the set
  const xs: number[] = [], zs: number[] = [];
  d.frames.forEach((a) => { xs.push(a.cam.pos[0]); zs.push(a.cam.pos[2]); a.cards.forEach((c) => { xs.push(c.at[0]); zs.push(c.at[2]); }); });
  const [x0, x1, z0, z1] = [Math.min(...xs) - 2, Math.max(...xs) + 2, Math.min(...zs) - 2, Math.max(...zs) + 3];
  const ms = Math.min((W - 40) / (z1 - z0), (H - 90) / (x1 - x0));
  const mx = (z: number) => 20 + (z - z0) * ms;
  const my = (x: number) => 70 + (x - x0) * ms;
  const pathD = (list: Fr[]) => list.map((a, i) => `${i ? 'L' : 'M'} ${mx(a.cam.pos[2]).toFixed(1)} ${my(a.cam.pos[0]).toFixed(1)}`).join(' ');
  const c = fr.cam;
  const cx = mx(c.pos[2]), cy = my(c.pos[0]);
  const yaw = c.yaw * RAD;
  const half = (c.fov * RAD) / 2;
  const L = Math.max(1.2, Math.min(c.focus, 12));
  // yaw 0 looks +z (right on the map); + turns toward +x (down on the map)
  const tip = (a: number, l: number) => `${(cx + Math.cos(a) * l * ms).toFixed(1)} ${(cy + Math.sin(a) * l * ms).toFixed(1)}`;
  const box = fr.set.box;
  const bx0 = Math.min(box[0][0], box[1][0]), bx1 = Math.max(box[0][0], box[1][0]), bz0 = Math.min(box[0][2], box[1][2]), bz1 = Math.max(box[0][2], box[1][2]);
  const keys = d.shots[fr.shot]?.path?.keys ?? [];
  const step = Math.pow(10, Math.floor(Math.log10(Math.max(1, 120 / ms)))) * (ms > 60 ? 1 : 2);
  return (
    <svg width={W} height={H}>
      {Array.from({ length: Math.ceil((z1 - z0) / step) + 1 }).map((_, i) => <line key={`z${i}`} x1={mx(Math.ceil(z0 / step) * step + i * step)} y1={52} x2={mx(Math.ceil(z0 / step) * step + i * step)} y2={H} stroke={C.grid} />)}
      {Array.from({ length: Math.ceil((x1 - x0) / step) + 1 }).map((_, i) => <line key={`x${i}`} x1={0} y1={my(Math.ceil(x0 / step) * step + i * step)} x2={W} y2={my(Math.ceil(x0 / step) * step + i * step)} stroke={C.grid} />)}
      <rect x={mx(bz0)} y={my(bx0)} width={(bz1 - bz0) * ms} height={(bx1 - bx0) * ms} fill="none" stroke={C.set} strokeWidth={2} strokeDasharray={fr.set.kind === 'room' ? undefined : '8 6'} />
      {fr.set.kind === 'room' ? <line x1={mx(bz0)} y1={my(bx0)} x2={mx(bz0)} y2={my(bx1)} stroke={C.panel} strokeWidth={4} /> : null}
      {Object.keys(d.shots).filter((k) => k !== fr.shot && d.shots[k].probe).map((k) => (
        <path key={k} d={pathD(d.frames.filter((a) => a.shot === k))} stroke={color(k)} strokeWidth={1.5} fill="none" opacity={0.25} />
      ))}
      <path d={`M ${cx} ${cy} L ${tip(yaw - half, L)} L ${tip(yaw + half, L)} Z`} fill={C.cam} opacity={0.2} />
      <path d={`M ${tip(yaw - half, L + 4)} L ${cx} ${cy} L ${tip(yaw + half, L + 4)}`} stroke={C.cam} strokeWidth={1.2} strokeDasharray="5 5" fill="none" opacity={0.7} />
      <path d={`M ${tip(yaw - half, L)} L ${tip(yaw + half, L)}`} stroke={C.cam} strokeWidth={2} />
      <path d={pathD(shotFr.filter((a) => a.f >= fr.f))} stroke={color(fr.shot)} strokeWidth={2.5} fill="none" strokeDasharray="6 6" opacity={0.8} />
      <path d={pathD(shotFr.filter((a) => a.f <= fr.f))} stroke={color(fr.shot)} strokeWidth={3.5} fill="none" />
      {keys.map((k, i) => <circle key={i} cx={mx(k.pos[2])} cy={my(k.pos[0])} r={4} fill="none" stroke={C.text} strokeWidth={1.5} opacity={0.7} />)}
      {fr.cards.map((cd) => {
        const px = mx(cd.at[2]), py = my(cd.at[0]);
        // facing 0 = +z (right on the map), 90 = +x (down)
        return (
          <g key={cd.i}>
            <circle cx={px} cy={py} r={6} fill={C.card} />
            <line x1={px} y1={py} x2={px + Math.cos(cd.facing * RAD) * 26} y2={py + Math.sin(cd.facing * RAD) * 26} stroke={C.card} strokeWidth={3} />
            <text x={px + 10} y={py - 10} fill={C.card} fontSize={13} fontFamily={FONT}>{`thẻ ${cd.i}${cd.back ? ' · lưng' : ''}`}</text>
          </g>
        );
      })}
      <rect x={cx - 7} y={cy - 7} width={14} height={14} fill={C.cam} transform={`rotate(${c.yaw} ${cx} ${cy})`} />
      <line x1={18} y1={H - 18} x2={18 + ms} y2={H - 18} stroke={C.dim} strokeWidth={2} />
      <text x={24 + ms} y={H - 13} fill={C.dim} fontSize={13} fontFamily={FONT}>1 m</text>
      <Badge fr={fr} fps={d.fps} color={color(fr.shot)} name={name} text={`máy ${fmt(c.pos[0])} m ngang · ${fmt(c.pos[2])} m vào sâu · hướng ${fmt(c.yaw, 0)}° · ○ điểm khoá`} />
    </svg>
  );
};

// ---------- 2: the 3D layout, seen by a camera behind, left of and above the film camera ----------
const LayoutPanel: React.FC<{ d: Data; fr: Fr; color: (s: string) => string; name: string }> = ({ d, fr, color, name }) => {
  const c = fr.cam;
  const fh: P3 = [Math.sin(c.yaw * RAD), 0, Math.cos(c.yaw * RAD)];
  const rh: P3 = [Math.cos(c.yaw * RAD), 0, -Math.sin(c.yaw * RAD)];
  const O: P3 = [c.pos[0] - fh[0] * 4.2 - rh[0] * 2.6, c.pos[1] + 2.4, c.pos[2] - fh[2] * 4.2 - rh[2] * 2.6];
  const T: P3 = [c.pos[0] + fh[0] * 5.5, c.pos[1] - 0.6, c.pos[2] + fh[2] * 5.5];
  const look = { yaw: Math.atan2(T[0] - O[0], T[2] - O[2]) / RAD, pitch: Math.atan2(T[1] - O[1], Math.hypot(T[0] - O[0], T[2] - O[2])) / RAD };
  const { r, u, f } = basis({ pos: O, ...look, fov: 70, focus: 5 });
  const FO = 600;
  const view = (p: P3): P3 => { const q = [p[0] - O[0], p[1] - O[1], p[2] - O[2]]; return [q[0] * r[0] + q[1] * r[1] + q[2] * r[2], q[0] * u[0] + q[1] * u[1] + q[2] * u[2], q[0] * f[0] + q[1] * f[1] + q[2] * f[2]]; };
  const scr = (q: P3) => ({ x: W / 2 + (FO * q[0]) / q[2], y: H / 2 + 30 - (FO * q[1]) / q[2] });
  const proj = (p: P3) => { const q = view(p); return q[2] < 0.2 ? null : scr(q); };
  const seg = (a: P3, b: P3, key: string, stroke: string, sw = 1, dash?: string) => {
    let qa = view(a), qb = view(b);
    if (qa[2] < 0.2 && qb[2] < 0.2) return null;
    const cut = (p: P3, q: P3): P3 => { const t = (0.2 - p[2]) / (q[2] - p[2]); return [p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, 0.2]; };
    if (qa[2] < 0.2) qa = cut(qa, qb);
    if (qb[2] < 0.2) qb = cut(qb, qa);
    const A = scr(qa), B = scr(qb);
    return <line key={key} x1={A.x} y1={A.y} x2={B.x} y2={B.y} stroke={stroke} strokeWidth={sw} strokeDasharray={dash} />;
  };
  const lines: React.ReactNode[] = [];
  // floor grid round the camera and the people (1 m)
  const gx = Math.round(c.pos[0]), gz = Math.round(c.pos[2]);
  for (let i = -8; i <= 8; i++) {
    lines.push(seg([gx + i, 0, gz - 6], [gx + i, 0, gz + 16], `gx${i}`, '#3A2E1E'));
  }
  for (let i = -6; i <= 16; i++) lines.push(seg([gx - 8, 0, gz + i], [gx + 8, 0, gz + i], `gz${i}`, '#3A2E1E'));
  // the set's box (rooms: floor, back and side walls; world sets: the floor outline)
  const b = fr.set.box;
  const lo: P3 = [Math.min(b[0][0], b[1][0]), Math.min(b[0][1], b[1][1]), Math.min(b[0][2], b[1][2])];
  const hi: P3 = [Math.max(b[0][0], b[1][0]), Math.max(b[0][1], b[1][1]), Math.max(b[0][2], b[1][2])];
  const corners = (y: number): P3[] => [[lo[0], y, lo[2]], [hi[0], y, lo[2]], [hi[0], y, hi[2]], [lo[0], y, hi[2]]];
  const fl = corners(0), tp = corners(hi[1]);
  const room = fr.set.kind === 'room';
  [[1, 2], [2, 3], [3, 0], ...(room ? [] : [[0, 1]])].forEach(([i, j], k) => lines.push(seg(fl[i], fl[j], `f${k}`, C.set, 2)));
  if (room) {
    [[1, 2], [2, 3], [3, 0]].forEach(([i, j], k) => lines.push(seg(tp[i], tp[j], `t${k}`, C.set, 1.2, '6 5')));
    [1, 2, 3, 0].forEach((i) => lines.push(seg(fl[i], tp[i], `v${i}`, C.set, 1.2, '6 5')));
  }
  // the people: upright cards turned to the film camera
  const cards = fr.cards.map((cd, k) => {
    const v = [c.pos[0] - cd.at[0], c.pos[2] - cd.at[2]];
    const n = Math.hypot(v[0], v[1]) || 1;
    const side: P3 = [-v[1] / n, 0, v[0] / n];
    const w = cd.h * 0.22;
    const q = [[-w, 0], [w, 0], [w, cd.h], [-w, cd.h]].map(([s, y]) => proj([cd.at[0] + side[0] * s, y, cd.at[2] + side[2] * s]));
    if (q.some((p) => !p)) return null;
    const pts = q as { x: number; y: number }[];
    return (
      <g key={`c${cd.i}`}>
        <polygon points={pts.map((p) => `${p.x},${p.y}`).join(' ')} fill={C.card} opacity={0.18} stroke={C.card} strokeWidth={2} />
        <text x={pts[3].x} y={pts[3].y - 8 - k * 16} fill={C.card} fontSize={13} fontFamily={FONT}>{`thẻ ${cd.i}`}</text>
      </g>
    );
  });
  // the film camera: its path in this shot and its frustum out to the focus
  const { r: cr, u: cu, f: cf } = basis(c);
  const L = Math.max(1, Math.min(c.focus, 6));
  const th = Math.tan((c.fov * RAD) / 2), tv = th * (9 / 16);
  const fc = [[-1, 1], [1, 1], [1, -1], [-1, -1]].map(([sx, sy]) => proj([0, 1, 2].map((k) => c.pos[k] + (cf[k] + cr[k] * sx * th + cu[k] * sy * tv) * L) as P3));
  const pc = proj(c.pos);
  const shotFr = d.frames.filter((a) => a.shot === fr.shot);
  const pathOf = (list: Fr[]) => {
    let s = '', pen = false;
    list.forEach((a) => { const p = proj(a.cam.pos); if (!p) { pen = false; return; } s += `${pen ? 'L' : 'M'} ${p.x.toFixed(1)} ${p.y.toFixed(1)} `; pen = true; });
    return s;
  };
  return (
    <svg width={W} height={H}>
      <rect width={W} height={H} fill="#141A22" />
      {lines}
      {cards}
      <path d={pathOf(shotFr.filter((a) => a.f >= fr.f))} stroke={color(fr.shot)} strokeWidth={2.5} fill="none" strokeDasharray="7 6" />
      <path d={pathOf(shotFr.filter((a) => a.f <= fr.f))} stroke={color(fr.shot)} strokeWidth={4} fill="none" />
      {pc && fc.every((p) => p) ? (
        <g>
          <polygon points={(fc as { x: number; y: number }[]).map((p) => `${p.x},${p.y}`).join(' ')} fill={C.cam} opacity={0.12} stroke={C.cam} strokeWidth={2} />
          {(fc as { x: number; y: number }[]).map((p, i) => <line key={i} x1={pc.x} y1={pc.y} x2={p.x} y2={p.y} stroke={C.cam} strokeWidth={1.6} strokeDasharray="6 5" />)}
          <circle cx={pc.x} cy={pc.y} r={7} fill={C.cam} stroke="#3A2400" strokeWidth={2} />
        </g>
      ) : null}
      <Badge fr={fr} fps={d.fps} color={color(fr.shot)} name={name} text="bối cảnh đứng yên · máy quay đi trong không gian · người là thẻ đứng trên sàn" />
    </svg>
  );
};

// ---------- 4: the shot strip, the camera height over the film, the lens ----------
const TimePanel: React.FC<{ d: Data; fr: Fr | null; f: number; color: (s: string) => string; name: string; segs: { shot: string; a: number; b: number }[] }> = ({ d, fr, f, color, name, segs }) => {
  const x0 = 60, x1 = W - 30;
  const tx = (q: number) => x0 + ((x1 - x0) * q) / Math.max(1, d.total);
  const ymax = Math.max(2, Math.ceil(Math.max(...d.frames.map((a) => a.cam.pos[1]), 1) + 0.5));
  const gy0 = 430, gy1 = 200;
  const hy = (y: number) => gy0 + ((gy1 - gy0) * y) / ymax;
  const c = fr?.cam;
  return (
    <svg width={W} height={H} fontFamily={FONT}>
      <text x={24} y={44} fill={C.text} fontSize={24} fontWeight={700}>{name}</text>
      {c ? (
        <>
          <text x={24} y={80} fill={C.cam} fontSize={20}>{`ống ${fmt(c.fov, 0)}° · cao ${fmt(c.pos[1], 2)} m · nét ${fmt(c.focus)} m`}</text>
          <text x={24} y={108} fill={C.dim} fontSize={15}>{`ngửa ${fmt(c.pitch, 0)}° · quay ${fmt(c.yaw, 0)}° · ${fmt(f / d.fps, 2)} s / ${fmt(d.total / d.fps, 1)} s`}</text>
        </>
      ) : <text x={24} y={80} fill={C.dim} fontSize={18}>shot này không dùng máy 3D</text>}
      {segs.map((sg) => (
        <g key={`${sg.shot}${sg.a}`}>
          <rect x={tx(sg.a)} y={130} width={Math.max(1, tx(sg.b) - tx(sg.a) - 2)} height={34} rx={4} fill={color(sg.shot)} opacity={fr && sg.shot === fr.shot ? 1 : 0.4} />
          {tx(sg.b) - tx(sg.a) > 34 ? <text x={tx(sg.a) + 6} y={152} fill="#0A0D13" fontSize={13} fontWeight={700}>{sg.shot}</text> : null}
        </g>
      ))}
      {Array.from({ length: ymax + 1 }).map((_, m) => (
        <g key={m}>
          <line x1={x0} y1={hy(m)} x2={x1} y2={hy(m)} stroke={C.grid} />
          <text x={x0 - 40} y={hy(m) + 5} fill={C.dim} fontSize={13}>{m} m</text>
        </g>
      ))}
      {Object.keys(d.shots).filter((k) => d.shots[k].probe).map((k) => (
        <path key={k} d={d.frames.filter((a) => a.shot === k).map((a, i) => `${i ? 'L' : 'M'} ${tx(a.f).toFixed(1)} ${hy(a.cam.pos[1]).toFixed(1)}`).join(' ')} stroke={color(k)} strokeWidth={3} fill="none" />
      ))}
      <line x1={tx(f)} y1={124} x2={tx(f)} y2={gy0 + 6} stroke="#FFFFFF" strokeWidth={2} />
      {c ? <circle cx={tx(f)} cy={hy(c.pos[1])} r={6} fill="#FFFFFF" /> : null}
      <text x={x0} y={gy0 + 34} fill={C.dim} fontSize={14}>độ cao máy theo thời gian · mỗi màu một shot</text>
    </svg>
  );
};

/** The board: four panels, the film itself in the third. */
const Board: React.FC<{ p: EpisodeProps; Film: React.FC }> = ({ p, Film }) => {
  const f = useCurrentFrame();
  const d = dataOf(p);
  const segs = p.timeline.segments;
  const order = Array.from(new Set(segs.map((s) => s.shot)));
  const color = (s: string) => PALETTE[order.indexOf(s) % PALETTE.length];
  const seg = segs.find((s) => f >= s.a && f < s.b) ?? segs[segs.length - 1];
  const info = p.timeline.shots?.find((s) => s.id === seg.shot);
  const name = `${seg.shot}${info?.size ? ` · ${info.size}` : ''}`;
  const fr = d.frames.find((a) => a.f === f) ?? null;
  const s = 871 / 1920;
  return (
    <AbsoluteFill style={{ backgroundColor: C.bg }}>
      <Panel x={20} y={10} title="1 · ĐƯỜNG MÁY" sub="nhìn từ trên · đường máy · khung nhìn · người">
        {fr ? <MapPanel d={d} fr={fr} color={color} name={name} /> : <svg width={W} height={H} />}
      </Panel>
      <Panel x={970} y={10} title="2 · BỐ CỤC 3D" sub="máy quay phim trong bối cảnh, nhìn từ sau lưng">
        {fr ? <LayoutPanel d={d} fr={fr} color={color} name={name} /> : <svg width={W} height={H} />}
      </Panel>
      <Panel x={20} y={546} title="3 · PHIM" sub="đúng khung của phim">
        <div style={{ position: 'absolute', left: (W - 871) / 2, top: 0, width: 1920, height: 1080, transform: `scale(${s})`, transformOrigin: '0 0' }}>
          <Film />
        </div>
      </Panel>
      <Panel x={970} y={546} title="4 · DÒNG THỜI GIAN" sub="các shot · độ cao máy · thông số ống kính">
        <TimePanel d={d} fr={fr} f={f} color={color} name={name} segs={segs} />
      </Panel>
    </AbsoluteFill>
  );
};

addCamExtra((def, p) => ({ Cam: () => <Board p={p} Film={def.Main} />, camTotal: p.timeline.total }));
