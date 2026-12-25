// specs/082 research R3: the markup of one Remotion frame (React on the server) → one standalone SVG for fframes.
// <div> → <g> (background rect, CSS transform about the frame centre, opacity, blend, CSS filter); the Player's own
// wrapper divs are dropped; nested <svg> stay. specs/084: a div placed in pixels (left, top, width, height, border,
// background, clip) is a box of its own, and a div with a font size is one line of text with <span>s (the 3D camera
// board, kit/cam/board.tsx). Anything else HTML stops the frame with what it is (FR-005).
const LAYOUT = new Set(['position', 'inset', 'top', 'left', 'right', 'bottom', 'width', 'height', 'display',
  'flex-direction', 'pointer-events', 'overflow', 'z-index', 'box-sizing']);
const PLAIN = new Set(['background-color', 'transform', 'opacity', 'mix-blend-mode', 'filter', 'transform-origin']);
const BOX = new Set([...PLAIN, 'background', 'border', 'border-radius']);
const TEXT = new Set(['font-family', 'color', 'font-size', 'font-weight', 'letter-spacing', 'margin-left']);
const COLOR = /^(#[0-9a-f]{3,8}|[a-z]+|rgba?\([^)]*\))$/i;
const px = (v) => (/^-?[\d.]+(px)?$/.test(v ?? '') ? parseFloat(v) : null);

export class Unsupported extends Error {
  constructor(element, property) {
    super(`${element}${property ? ` ${property}` : ''} cannot be drawn by fframes`);
    this.unsupported = { element, property: property || null };
  }
}

const style = (attrs) => {
  const m = /\sstyle="([^"]*)"/.exec(attrs);
  const out = {};
  for (const part of (m ? m[1] : '').replace(/&quot;/g, '"').replace(/&#x27;/g, "'").split(';')) {
    const i = part.indexOf(':');
    if (i > 0) out[part.slice(0, i).trim().toLowerCase()] = part.slice(i + 1).trim();
  }
  return out;
};

const num = (v) => parseFloat(String(v).replace(/px|deg/g, ''));

export function cssTransform(t, W, H, topLeft = false) {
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
  if (topLeft) return parts.join(' ');
  // CSS transform-origin defaults to the box centre; W, H are the size of the div's box
  return `translate(${W / 2} ${H / 2}) ${parts.join(' ')} translate(${-W / 2} ${-H / 2})`;
}

// One line of text: the div's own text and <span>s after it (no other element inside).
function textLine(s, inner) {
  const font = (st) => {
    const bad = Object.keys(st).find((k) => !TEXT.has(k) && !LAYOUT.has(k));
    if (bad) throw new Unsupported('text', `style ${bad}`);
    const a = [['font-family', 'font-family'], ['color', 'fill'], ['font-size', 'font-size'], ['font-weight', 'font-weight'],
      ['letter-spacing', 'letter-spacing']].filter(([k]) => st[k] !== undefined)
      .map(([k, n]) => `${n}="${/size|spacing/.test(k) ? num(st[k]) : st[k].replace(/"/g, "'")}"`);
    if (st['margin-left']) a.push(`dx="${num(st['margin-left'])}"`);
    return a.join(' ');
  };
  const body = inner.replace(/<span\b([^>]*)>([^<]*)<\/span>/g, (m, a, t) => `\u0001tspan ${font(style(a))}\u0002${t}\u0001/tspan\u0002`);
  if (/<[a-zA-Z/]/.test(body)) throw new Unsupported('text', 'with an element that is not a <span>');
  const y = +(num(s['font-size']) * 0.93).toFixed(2);          // first baseline of a line of normal height
  return `<text x="0" y="${y}" ${font(s)}>${body.replace(/\u0001/g, '<').replace(/\u0002/g, '>')}</text>`;
}

/** A div placed in pixels inside its parent: {g, W, H} with its own origin and size. */
function boxToG(s, box, clip) {
  const bad = Object.keys(s).find((k) => !LAYOUT.has(k) && !BOX.has(k));
  if (bad) throw new Unsupported('div', `style ${bad}`);
  const [x, y] = [px(s.left) ?? 0, px(s.top) ?? 0];
  const [W, H] = [px(s.width) ?? box.W, px(s.height) ?? box.H];
  const origin = s['transform-origin'];
  const topLeft = /^0(px)?( 0(px)?)?$|^(top left|left top)$/.test(origin ?? '');
  if (origin && !topLeft && !/^(50% 50%|center|center center)$/.test(origin)) throw new Unsupported('div', `transform-origin ${origin}`);
  const b = /^([\d.]+)px solid (.+)$/.exec(s.border ?? '');
  if (s.border && !b) throw new Unsupported('div', `border ${s.border}`);
  const bw = b ? parseFloat(b[1]) : 0;
  const bg = s['background-color'] ?? s.background;
  if (bg && !COLOR.test(bg)) throw new Unsupported('div', `background ${bg.slice(0, 30)}`);
  const r = px(s['border-radius']) ?? 0;
  const t = `translate(${x} ${y})` + (s.transform && s.transform !== 'none' ? ` ${cssTransform(s.transform, W, H, topLeft)}` : '');
  const st = [];
  if (s['mix-blend-mode'] && s['mix-blend-mode'] !== 'normal') st.push(`mix-blend-mode:${s['mix-blend-mode']}`);
  if (s.filter && s.filter !== 'none') st.push(`filter:${s.filter.replace(/"/g, "'")}`);
  let g = `<g transform="${t}"${s.opacity ? ` opacity="${s.opacity}"` : ''}${st.length ? ` style="${st.join(';')}"` : ''}>`;
  if (bg || b) {
    g += `<rect x="${bw / 2}" y="${bw / 2}" width="${W - bw}" height="${H - bw}" rx="${r}" fill="${bg || 'none'}"`
      + (b ? ` stroke="${b[2]}" stroke-width="${bw}"` : '') + '/>';
  }
  const [iw, ih] = [W - 2 * bw, H - 2 * bw];                 // the border is inside the box (border-box), as in Chrome
  let close = '</g>';
  if (s.overflow === 'hidden') {
    const id = `ffbox${clip.n++}`;
    g += `<clipPath id="${id}"><rect width="${iw}" height="${ih}" rx="${r}"/></clipPath>`;
    g += `<g transform="translate(${bw} ${bw})" clip-path="url(#${id})">`;
    close += '</g>';
  } else if (bw) {
    g += `<g transform="translate(${bw} ${bw})">`;
    close += '</g>';
  }
  return { g, W: iw, H: ih, close };
}

function divToG(attrs, box, clip) {
  const s = style(attrs);
  const { W, H } = box;
  if (s.position === 'relative' || /__remotion-player/.test(attrs)) return { g: '<g>', W, H, close: '</g>' };
  if (s.position === 'absolute' && (px(s.left) || px(s.top) || px(s.width) || px(s.height))) return boxToG(s, box, clip);
  const extra = Object.keys(s).filter((k) => !LAYOUT.has(k) && !PLAIN.has(k));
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
  return { g: `<g${a.length ? ' ' + a.join(' ') : ''}>${rect}`, W, H, close: '</g>' };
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
  const clip = { n: 0 };
  const stack = [{ W, H }];                                 // the open divs' boxes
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
    if (close) { out.push(stack.pop().close); continue; }
    const s = style(attrs);
    if (s['font-size'] && s.position !== 'absolute') {
      const end = markup.indexOf('</div>', last);
      out.push(textLine(s, markup.slice(last, end)));
      last = re.lastIndex = end + 6;
      continue;
    }
    const d = divToG(attrs, stack[stack.length - 1], clip);
    stack.push(d);
    out.push(d.g);
  }
  const tail = markup.slice(last);
  if (tail.trim()) throw new Unsupported('text', JSON.stringify(tail.trim().slice(0, 30)));
  const body = out.join('').replace(/&nbsp;/g, '&#160;');
  return `<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">${body}</svg>`;
}
