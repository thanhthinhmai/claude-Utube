// specs/082 research R3: the markup of one Remotion frame (React on the server) → one standalone SVG for fframes.
// <div> → <g> (background rect, CSS transform about the frame centre, opacity, blend, CSS filter); the Player's own
// wrapper divs are dropped; nested <svg> stay. Anything else HTML stops the frame with what it is (FR-005).
const LAYOUT = new Set(['position', 'inset', 'top', 'left', 'right', 'bottom', 'width', 'height', 'display',
  'flex-direction', 'pointer-events', 'overflow', 'z-index', 'box-sizing']);

export class Unsupported extends Error {
  constructor(element, property) {
    super(`${element}${property ? ` ${property}` : ''} cannot be drawn by fframes`);
    this.unsupported = { element, property: property || null };
  }
}

const style = (attrs) => {
  const m = /\sstyle="([^"]*)"/.exec(attrs);
  const out = {};
  for (const part of (m ? m[1] : '').replace(/&quot;/g, '"').split(';')) {
    const i = part.indexOf(':');
    if (i > 0) out[part.slice(0, i).trim().toLowerCase()] = part.slice(i + 1).trim();
  }
  return out;
};

const num = (v) => parseFloat(String(v).replace(/px|deg/g, ''));

export function cssTransform(t, W, H) {
  const parts = [];
  for (const [, fn, args] of t.matchAll(/([a-zA-Z0-9]+)\(([^)]*)\)/g)) {
    const a = args.split(/[\s,]+/).filter(Boolean).map(num);
    if (fn === 'translate') parts.push(`translate(${a[0]} ${a[1] ?? 0})`);
    else if (fn === 'translateX') parts.push(`translate(${a[0]} 0)`);
    else if (fn === 'translateY') parts.push(`translate(0 ${a[0]})`);
    else if (fn === 'scale') parts.push(`scale(${a[0]} ${a[1] ?? a[0]})`);
    else if (fn === 'rotate') parts.push(`rotate(${a[0]})`);
    else throw new Unsupported('div', `transform ${fn}()`);
  }
  // CSS transform-origin defaults to the box centre; the boxes here are the whole frame
  return `translate(${W / 2} ${H / 2}) ${parts.join(' ')} translate(${-W / 2} ${-H / 2})`;
}

function divToG(attrs, W, H) {
  const s = style(attrs);
  if (s.position === 'relative' || /__remotion-player/.test(attrs)) return { g: '<g>', wrapper: true };
  const extra = Object.keys(s).filter((k) => !LAYOUT.has(k) && !['background-color', 'transform', 'opacity',
    'mix-blend-mode', 'filter', 'transform-origin'].includes(k));
  if (extra.length) throw new Unsupported('div', `style ${extra[0]}`);
  if (s['transform-origin'] && !/^(50% 50%|center|center center)$/.test(s['transform-origin'])) {
    throw new Unsupported('div', `transform-origin ${s['transform-origin']}`);
  }
  const a = [];
  if (s.transform && s.transform !== 'none') a.push(`transform="${cssTransform(s.transform, W, H)}"`);
  if (s.opacity !== undefined && s.opacity !== '') a.push(`opacity="${s.opacity}"`);
  const st = [];
  if (s['mix-blend-mode'] && s['mix-blend-mode'] !== 'normal') st.push(`mix-blend-mode:${s['mix-blend-mode']}`);
  if (s.filter && s.filter !== 'none') st.push(`filter:${s.filter.replace(/"/g, "'")}`);
  if (st.length) a.push(`style="${st.join(';')}"`);
  const bg = s['background-color'];
  const rect = bg && !bg.startsWith('var(') && bg !== 'transparent' ? `<rect width="${W}" height="${H}" fill="${bg}"/>` : '';
  return { g: `<g${a.length ? ' ' + a.join(' ') : ''}>${rect}` };
}

// The end of the <svg> element that opens at `at` (nested svg counted).
function svgEnd(markup, at) {
  let depth = 0;
  const re = /<(\/?)svg\b[^>]*>/g;
  re.lastIndex = at;
  for (let m; (m = re.exec(markup));) {
    if (m[1]) { if (--depth === 0) return re.lastIndex; }
    else if (!m[0].endsWith('/>')) depth++;
    else if (depth === 0) return re.lastIndex;
  }
  throw new Unsupported('<svg>', 'not closed');
}

// research R5: fframes lightens feDropShadow in linearRGB; sRGB matches Chrome (46 dB vs 33.5 dB)
function fixSvg(chunk) {
  if (chunk.includes('<foreignObject')) throw new Unsupported('<foreignObject>');
  if (!chunk.includes('<feDropShadow')) return chunk;
  return chunk.replace(/<filter\b([^>]*)>([\s\S]*?)<\/filter>/g, (m, a, inner) =>
    inner.includes('<feDropShadow') && !a.includes('color-interpolation-filters')
      ? `<filter${a} color-interpolation-filters="sRGB">${inner}</filter>` : m);
}

export function toSvg(markup, W, H) {
  const out = [];
  let last = 0;
  const re = /<(\/?)([a-zA-Z][a-zA-Z0-9:-]*)([^>]*)>/g;     // only tags outside <svg> are scanned
  for (let m; (m = re.exec(markup));) {
    const text = markup.slice(last, m.index);
    if (text.trim()) throw new Unsupported('text', JSON.stringify(text.trim().slice(0, 30)));
    const [, close, tag, attrs] = m;
    if (tag === 'svg' && !close) {
      const end = svgEnd(markup, m.index);
      out.push(fixSvg(markup.slice(m.index, end)));
      last = re.lastIndex = end;
      continue;
    }
    last = re.lastIndex;
    if (tag === 'audio' || tag === 'source') continue;       // sound is mixed on its own (research R8)
    if (tag !== 'div') throw new Unsupported(`<${tag}>`);
    out.push(close ? '</g>' : divToG(attrs, W, H).g);
  }
  const tail = markup.slice(last);
  if (tail.trim()) throw new Unsupported('text', JSON.stringify(tail.trim().slice(0, 30)));
  const body = out.join('').replace(/&nbsp;/g, '&#160;');
  return `<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">${body}</svg>`;
}
