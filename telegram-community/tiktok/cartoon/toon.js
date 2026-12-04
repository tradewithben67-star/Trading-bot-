// Gemeinsame Zeichentrick-Bibliothek (Figuren + Requisiten) für cartoon.html und die Spots (spot.html).
const O = '#1d1b26';
let UID = 0;
const cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const seg = (t, a, b) => cl((t - a) / (b - a));
const eio = (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
const eo = (x) => 1 - Math.pow(1 - x, 3);
const back = (x) => { if (x <= 0) return 0; if (x >= 1) return 1; const c1 = 1.9, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); };
const L = (a, b, p) => a + (b - a) * p;
const f2 = (n) => Math.round(n * 10) / 10;
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const pp = (t, a, d = 0.4) => back(seg(t, a, a + d));
function rng(seed) { return () => { seed |= 0; seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const hx = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
const mix = (a, b, p) => { const A = hx(a), B = hx(b); return '#' + A.map((v, i) => Math.round(L(v, B[i], cl(p))).toString(16).padStart(2, '0')).join(''); };
const shade = (c, p) => mix(c, '#000000', p);
const G = (tr, inner, op = 1) => `<g transform="${tr}"${op < 1 ? ` opacity="${Math.max(0, op).toFixed(3)}"` : ''}>${inner}</g>`;
function T(x, y, s, size, o = {}) {
  const { font = 'Fredoka', fill = O, anchor = 'middle', weight = 600, stroke = '', sw = 0, ls = 0, op = 1, rot = 0 } = o;
  return `<text x="${f2(x)}" y="${f2(y)}" font-family="${font}" font-size="${size}" font-weight="${weight}" fill="${fill}" text-anchor="${anchor}"${stroke ? ` stroke="${stroke}" stroke-width="${sw}" paint-order="stroke" stroke-linejoin="round"` : ''}${ls ? ` letter-spacing="${ls}"` : ''}${op < 1 ? ` opacity="${Math.max(0, op).toFixed(3)}"` : ''}${rot ? ` transform="rotate(${rot} ${f2(x)} ${f2(y)})"` : ''}>${esc(s)}</text>`;
}
const line = (x1, y1, x2, y2, col, w) => `<line x1="${f2(x1)}" y1="${f2(y1)}" x2="${f2(x2)}" y2="${f2(y2)}" stroke="${O}" stroke-width="${w + 13}" stroke-linecap="round"/><line x1="${f2(x1)}" y1="${f2(y1)}" x2="${f2(x2)}" y2="${f2(y2)}" stroke="${col}" stroke-width="${w}" stroke-linecap="round"/>`;

// ─────────────────────────────────────────────────────────────
//  Figur (Füße bei 0,0). Arme/Beine: Winkel in Grad, 0 = hängt runter, positiv = nach außen
// ─────────────────────────────────────────────────────────────
function toon(o) {
  const c = Object.assign({ x: 0, y: 0, s: 1, age: 'adult', mood: 'smile', armL: 8, armR: 8, legL: 0, legR: 0, skin: '#f2c29b', hair: '#3b2416', hs: 'spiky', cap: '#c0392b',
    shirt: '#e5484d', pants: '#2e3350', shoe: O, look: 0, lookY: 0, blink: false, rot: 0, glasses: false, beard: false, logo: '', stripes: '', blush: false, hood: false,
    flush: 0, tears: -1, tired: false, armLen: 1, holdR: '', holdL: '', front: '', backpack: false, tie: '', glow: '' }, o);
  const P = { kid: { leg: 72, body: 108, head: 82, bw: 112 }, teen: { leg: 112, body: 150, head: 76, bw: 124 }, adult: { leg: 124, body: 168, head: 74, bw: 136 } }[c.age];
  const hip = -P.leg, top = hip - P.body, shY = top + 26, hy = top - P.head + 16, r = P.head, bw = P.bw;
  const end = (x1, y1, len, ang) => { const a = (ang * Math.PI) / 180; return [x1 - Math.sin(a) * len, y1 + Math.cos(a) * len]; };
  let s = c.shadow === false ? '' : `<ellipse cx="0" cy="8" rx="${f2(bw * 0.82)}" ry="16" fill="#000" opacity=".22"/>`;
  if (c.backpack) s += `<rect x="${-bw / 2 - 26}" y="${top + 16}" width="${bw + 52}" height="${f2(P.body * 0.78)}" rx="30" fill="#2f7d5b" stroke="${O}" stroke-width="7"/>`;
  for (const [sx, ang] of [[-24, c.legL], [24, -c.legR]]) {
    const [x2, y2] = end(sx, hip, P.leg * 0.9, ang);
    s += line(sx, hip, x2, y2, c.pants, 32) + `<ellipse cx="${f2(x2 + (sx < 0 ? -12 : 12))}" cy="${f2(y2 + 4)}" rx="31" ry="17" fill="${c.shoe}" stroke="${O}" stroke-width="6"/>`;
  }
  s += `<rect x="${-bw / 2}" y="${top}" width="${bw}" height="${P.body + 16}" rx="${f2(bw * 0.34)}" fill="${c.shirt}" stroke="${O}" stroke-width="7"/>`;
  if (c.stripes) for (const k of [0.34, 0.6]) s += `<rect x="${-bw / 2 + 5}" y="${f2(top + P.body * k)}" width="${bw - 10}" height="16" fill="${c.stripes}"/>`;
  { const bid = 'b' + UID++; s += `<defs><clipPath id="${bid}"><rect x="${-bw / 2 + 3.5}" y="${top + 3.5}" width="${bw - 7}" height="${P.body + 9}" rx="${f2(bw * 0.32)}"/></clipPath></defs><g clip-path="url(#${bid})"><rect x="${f2(bw * 0.18)}" y="${top}" width="${bw}" height="${P.body + 16}" fill="#140c24" opacity=".22"/><rect x="${f2(-bw / 2)}" y="${top}" width="${f2(bw * 0.14)}" height="${P.body + 16}" fill="#fff" opacity=".1"/></g>`; }
  if (c.tie) s += `<polygon points="0,${top + 8} -13,${top + 32} 0,${f2(top + P.body * 0.72)} 13,${top + 32}" fill="${c.tie}" stroke="${O}" stroke-width="5" stroke-linejoin="round"/>`;
  if (c.hood) s += `<line x1="-16" y1="${top + 34}" x2="-18" y2="${top + 82}" stroke="#d9d9de" stroke-width="5" stroke-linecap="round"/><line x1="16" y1="${top + 34}" x2="18" y2="${top + 82}" stroke="#d9d9de" stroke-width="5" stroke-linecap="round"/>`;
  if (c.logo) s += T(0, top + P.body * 0.66, c.logo, 46, { font: 'Bangers', fill: '#f2c14e', weight: 400, ls: 2 });
  if (c.backpack) for (const sx of [-1, 1]) s += line(sx * bw * 0.3, top + 8, sx * bw * 0.28, top + P.body * 0.72, '#2f7d5b', 10);
  s += c.front;
  const al = P.body * 0.78 * c.armLen;
  const [lx, ly] = end(-bw / 2 + 12, shY, al, c.armL), [rx, ry] = end(bw / 2 - 12, shY, al, -c.armR);
  s += line(-bw / 2 + 12, shY, lx, ly, c.shirt, 28) + line(bw / 2 - 12, shY, rx, ry, c.shirt, 28);
  s += `<circle cx="${f2(lx)}" cy="${f2(ly)}" r="19" fill="${c.skin}" stroke="${O}" stroke-width="6"/><circle cx="${f2(rx)}" cy="${f2(ry)}" r="19" fill="${c.skin}" stroke="${O}" stroke-width="6"/>`;
  if (c.holdR) s += G(`translate(${f2(rx)},${f2(ry)})`, c.holdR);
  if (c.holdL) s += G(`translate(${f2(lx)},${f2(ly)})`, c.holdL);
  if (c.hood) s += `<ellipse cx="0" cy="${top + 4}" rx="${f2(bw * 0.44)}" ry="30" fill="${shade(c.shirt, 0.25)}" stroke="${O}" stroke-width="6"/>`;
  // Kopf
  let h = `<rect x="-17" y="${top - 26}" width="34" height="34" fill="${c.skin}" stroke="${O}" stroke-width="6"/>`;
  if (c.hs === 'long') h += `<ellipse cx="0" cy="${f2(hy + r * 0.35)}" rx="${f2(r * 1.16)}" ry="${f2(r * 1.12)}" fill="${c.hair}" stroke="${O}" stroke-width="7"/>`;
  for (const sx of [-1, 1]) h += `<circle cx="${f2(sx * r * 0.98)}" cy="${hy + 8}" r="17" fill="${c.skin}" stroke="${O}" stroke-width="6"/>`;
  h += `<circle cx="0" cy="${hy}" r="${r}" fill="${c.skin}" stroke="${O}" stroke-width="7"/>`;
  { const hid = 'h' + UID++; h += `<defs><clipPath id="${hid}"><circle cx="0" cy="${hy}" r="${r - 3.5}"/></clipPath></defs><g clip-path="url(#${hid})"><path d="M${f2(r * 0.2)},${f2(hy - r)} Q${f2(r * 0.74)},${hy} ${f2(r * 0.2)},${f2(hy + r)} L${f2(r * 1.2)},${f2(hy + r)} L${f2(r * 1.2)},${f2(hy - r)} Z" fill="#2a1840" opacity=".17"/></g>`; }
  if (c.flush > 0) h += `<circle cx="0" cy="${hy}" r="${r - 4}" fill="#ff3b3b" opacity="${(c.flush * 0.5).toFixed(3)}"/>`;
  if (c.glow) h += `<circle cx="0" cy="${hy}" r="${r - 4}" fill="${c.glow}" opacity=".16"/>`;
  // Haare
  if (c.hs === 'spiky') {
    const pts = []; const N = 12;
    for (let k = 0; k <= N; k++) { const a = ((196 + (148 * k) / N) * Math.PI) / 180; const rad = k % 2 ? r * 1.32 : r * 1.02; pts.push(`${f2(Math.cos(a) * rad)},${f2(hy + Math.sin(a) * rad)}`); }
    h += `<path d="M${pts[0]} L${pts.slice(1).join(' L')} Q${f2(r * 0.45)},${f2(hy - r * 0.22)} 0,${f2(hy - r * 0.4)} Q${f2(-r * 0.55)},${f2(hy - r * 0.18)} ${pts[0]} Z" fill="${c.hair}" stroke="${O}" stroke-width="7" stroke-linejoin="round"/>`;
    h += `<path d="M${f2(-r * 0.55)},${f2(hy - r * 0.8)} Q${f2(-r * 0.1)},${f2(hy - r * 1.05)} ${f2(r * 0.38)},${f2(hy - r * 0.88)}" stroke="#fff" stroke-opacity=".3" stroke-width="8" fill="none" stroke-linecap="round"/>`;
  } else if (c.hs === 'short' || c.hs === 'bun' || c.hs === 'long') {
    h += `<path d="M${f2(-r * 1.03)},${hy - 4} A${r * 1.04} ${r * 1.04} 0 0 1 ${f2(r * 1.03)},${hy - 4} Q${f2(r * 0.55)},${f2(hy - r * 0.42)} 0,${f2(hy - r * 0.5)} Q${f2(-r * 0.55)},${f2(hy - r * 0.42)} ${f2(-r * 1.03)},${hy - 4} Z" fill="${c.hair}" stroke="${O}" stroke-width="7" stroke-linejoin="round"/>`;
    if (c.hs === 'bun') h += `<circle cx="0" cy="${f2(hy - r * 1.08)}" r="${f2(r * 0.38)}" fill="${c.hair}" stroke="${O}" stroke-width="7"/>`;
  } else if (c.hs === 'cap') {
    h += `<path d="M${f2(-r * 1.02)},${f2(hy - r * 0.12)} A${r} ${r} 0 0 1 ${f2(r * 1.02)},${f2(hy - r * 0.12)} Z" fill="${c.cap}" stroke="${O}" stroke-width="7" stroke-linejoin="round"/>`;
    h += `<ellipse cx="${f2(-r * 0.55)}" cy="${f2(hy - r * 0.12)}" rx="${f2(r * 0.8)}" ry="${f2(r * 0.17)}" fill="${shade(c.cap, 0.2)}" stroke="${O}" stroke-width="6"/>`;
  }
  // Gesicht
  const ex = r * 0.36, ey = hy + r * 0.06, my = hy + r * 0.5;
  const M = {
    smile: { b: [0, 0], m: 'smile' }, grin: { b: [-5, -5], m: 'grin' }, laugh: { b: [-8, -8], m: 'grin', closed: 'happy' }, sad: { b: [-10, 4], m: 'sad' },
    wow: { b: [-14, -14], m: 'o' }, shock: { b: [-16, -16], m: 'O', big: true }, angry: { b: [12, -6], m: 'frown' }, focus: { b: [7, 0], m: 'flat' },
    smirk: { b: [0, 0], m: 'smirk', rb: -10 }, det: { b: [8, -4], m: 'smirk' }, stars: { b: [-14, -14], m: 'grin', stars: true }, cry: { b: [-10, 4], m: 'cry', closed: 'sad' },
  }[c.mood] || { b: [0, 0], m: 'smile' };
  if (c.beard) h += `<path d="M${f2(-r * 0.92)},${f2(hy + r * 0.05)} Q${f2(-r * 0.85)},${f2(hy + r * 1.05)} 0,${f2(hy + r * 1.1)} Q${f2(r * 0.85)},${f2(hy + r * 1.05)} ${f2(r * 0.92)},${f2(hy + r * 0.05)} Q${f2(r * 0.5)},${f2(hy + r * 0.62)} 0,${f2(hy + r * 0.6)} Q${f2(-r * 0.5)},${f2(hy + r * 0.62)} ${f2(-r * 0.92)},${f2(hy + r * 0.05)} Z" fill="${c.hair}" stroke="${O}" stroke-width="6" stroke-linejoin="round"/>`;
  for (const sx of [-1, 1]) {
    const x = sx * ex;
    if (c.blink || M.closed) h += `<path d="M${f2(x - 14)},${f2(ey)} Q${f2(x)},${f2(ey + (M.closed === 'happy' ? -14 : 7))} ${f2(x + 14)},${f2(ey)}" stroke="${O}" stroke-width="6" fill="none" stroke-linecap="round"/>`;
    else if (M.stars) h += star(x, ey, 22, '#ffd43b');
    else {
      const k = M.big ? 1.25 : 1;
      h += `<ellipse cx="${f2(x)}" cy="${f2(ey)}" rx="${f2(14 * k)}" ry="${f2(18 * k)}" fill="#fff" stroke="${O}" stroke-width="5"/><circle cx="${f2(x + c.look * 5)}" cy="${f2(ey + 2 + c.lookY * 6)}" r="${M.big ? 6 : 8}" fill="${O}"/><circle cx="${f2(x + c.look * 5 + 3)}" cy="${f2(ey - 2 + c.lookY * 6)}" r="2.5" fill="#fff"/>`;
    }
    if (c.tired) h += `<path d="M${f2(x - 13)},${f2(ey + 24)} Q${f2(x)},${f2(ey + 32)} ${f2(x + 13)},${f2(ey + 24)}" stroke="#8a5aa0" stroke-width="4" fill="none" stroke-linecap="round"/>`;
    const [bi, bo] = M.b; const raise = sx > 0 && M.rb ? M.rb : 0;
    h += `<line x1="${f2(x - sx * 13)}" y1="${f2(ey - 30 + bi + raise)}" x2="${f2(x + sx * 15)}" y2="${f2(ey - 30 + bo + raise)}" stroke="${O}" stroke-width="7" stroke-linecap="round"/>`;
    if (c.glasses) h += `<circle cx="${f2(x)}" cy="${f2(ey)}" r="25" fill="#ffffff" fill-opacity=".12" stroke="${O}" stroke-width="5"/>`;
    if (c.blush) h += `<circle cx="${f2(sx * r * 0.58)}" cy="${f2(hy + r * 0.32)}" r="12" fill="#ff8fa3" opacity=".55"/>`;
  }
  if (c.glasses) h += `<line x1="${f2(-ex + 25)}" y1="${f2(ey)}" x2="${f2(ex - 25)}" y2="${f2(ey)}" stroke="${O}" stroke-width="5"/>`;
  h += `<path d="M-7,${f2(hy + r * 0.2)} Q0,${f2(hy + r * 0.3)} 8,${f2(hy + r * 0.18)}" stroke="${O}" stroke-width="4" fill="none" stroke-linecap="round"/>`;
  const mouth = {
    smile: `<path d="M-22,${f2(my - 6)} Q0,${f2(my + 16)} 22,${f2(my - 6)}" stroke="${O}" stroke-width="6" fill="none" stroke-linecap="round"/>`,
    grin: `<path d="M-30,${f2(my - 10)} Q0,${f2(my + 32)} 30,${f2(my - 10)} Z" fill="#6b1d2a" stroke="${O}" stroke-width="5" stroke-linejoin="round"/><path d="M-25,${f2(my - 8)} L25,${f2(my - 8)} L21,${f2(my)} L-21,${f2(my)} Z" fill="#fff"/>`,
    sad: `<path d="M-20,${f2(my + 8)} Q0,${f2(my - 10)} 20,${f2(my + 8)}" stroke="${O}" stroke-width="6" fill="none" stroke-linecap="round"/>`,
    cry: `<path d="M-22,${f2(my + 10)} Q0,${f2(my - 14)} 22,${f2(my + 10)} Z" fill="#6b1d2a" stroke="${O}" stroke-width="5" stroke-linejoin="round"/>`,
    o: `<ellipse cx="0" cy="${f2(my + 4)}" rx="10" ry="13" fill="#6b1d2a" stroke="${O}" stroke-width="5"/>`,
    O: `<ellipse cx="0" cy="${f2(my + 6)}" rx="16" ry="22" fill="#6b1d2a" stroke="${O}" stroke-width="5"/>`,
    frown: `<path d="M-22,${f2(my + 8)} Q0,${f2(my - 6)} 22,${f2(my + 8)}" stroke="${O}" stroke-width="7" fill="none" stroke-linecap="round"/>`,
    flat: `<line x1="-15" y1="${f2(my + 2)}" x2="15" y2="${f2(my + 2)}" stroke="${O}" stroke-width="6" stroke-linecap="round"/>`,
    smirk: `<path d="M-20,${f2(my + 2)} Q6,${f2(my + 13)} 25,${f2(my - 7)}" stroke="${O}" stroke-width="6" fill="none" stroke-linecap="round"/>`,
  }[M.m];
  h += mouth;
  if (c.tears >= 0) for (const sx of [-1, 1]) for (let k = 0; k < 3; k++) {
    const ph = (c.tears + k / 3) % 1, x = sx * (ex + 6), y = ey + 22 + ph * 90;
    h += `<path d="M${f2(x)},${f2(y - 12)} Q${f2(x + 9)},${f2(y + 2)} ${f2(x)},${f2(y + 7)} Q${f2(x - 9)},${f2(y + 2)} ${f2(x)},${f2(y - 12)} Z" fill="#74c0fc" stroke="${O}" stroke-width="3" opacity="${(1 - ph).toFixed(2)}"/>`;
  }
  return G(`translate(${f2(c.x)},${f2(c.y)}) rotate(${f2(c.rot)}) scale(${c.s})`, s + h);
}
const BEN = { hs: 'spiky', hair: '#3b2416', skin: '#f2c29b' };
const benKid = (o) => toon({ ...BEN, age: 'kid', shirt: '#e5484d', stripes: '#ffd166', pants: '#2f5fb3', blush: true, ...o });
const benTeen = (o) => toon({ ...BEN, age: 'teen', shirt: '#5f6577', hood: true, pants: '#2e3350', ...o });
const benAdult = (o) => toon({ ...BEN, age: 'adult', shirt: '#17161d', hood: true, logo: 'GTB', pants: '#23232b', shoe: '#e9b949', ...o });

// ─────────────────────────────────────────────────────────────
//  Requisiten
// ─────────────────────────────────────────────────────────────
function star(x, y, r, col, rot = 0) {
  const p = []; for (let i = 0; i < 10; i++) { const a = ((i * 36 - 90 + rot) * Math.PI) / 180, rr = i % 2 ? r * 0.45 : r; p.push(`${f2(x + Math.cos(a) * rr)},${f2(y + Math.sin(a) * rr)}`); }
  return `<polygon points="${p.join(' ')}" fill="${col}" stroke="${O}" stroke-width="4" stroke-linejoin="round"/>`;
}
function burst(x, y, r, col, txt, size, rot = 0, txtCol = '#e03131', sc = 1, op = 1) {
  if (sc <= 0.01 || op <= 0) return '';
  const pts = []; const n = 14;
  for (let i = 0; i < 2 * n; i++) { const a = (i * Math.PI) / n; const rr = i % 2 ? r * 0.64 : r * (0.92 + 0.16 * (((i * 37) % 7) / 7)); pts.push(`${f2(Math.cos(a) * rr)},${f2(Math.sin(a) * rr)}`); }
  return G(`translate(${f2(x)},${f2(y)}) rotate(${rot}) scale(${f2(sc * 100) / 100})`, `<polygon points="${pts.join(' ')}" fill="${col}" stroke="${O}" stroke-width="8" stroke-linejoin="round"/>` + T(0, size * 0.36, txt, size, { font: 'Bangers', fill: txtCol, weight: 400, stroke: '#fff', sw: 8, ls: 2 }), op);
}
function rays(cx, cy, rot, col, op, n = 16, R = 1800) {
  let s = '';
  for (let i = 0; i < n; i++) { const a1 = (i / n) * 360 + rot, a2 = a1 + 180 / n; const p = (a) => `${f2(cx + Math.cos((a * Math.PI) / 180) * R)},${f2(cy + Math.sin((a * Math.PI) / 180) * R)}`; s += `<polygon points="${cx},${cy} ${p(a1)} ${p(a2)}"/>`; }
  return `<g fill="${col}" opacity="${op}">${s}</g>`;
}
function cloud(x, y, s, col = '#fff', op = 1) {
  const c = [[0, 0, 60], [-62, 16, 44], [62, 16, 48], [-26, -30, 46], [32, -28, 42]];
  return G(`translate(${f2(x)},${f2(y)}) scale(${s})`, c.map(([cx, cy, r]) => `<circle cx="${cx}" cy="${cy}" r="${r + 6}" fill="${O}"/>`).join('') + c.map(([cx, cy, r]) => `<circle cx="${cx}" cy="${cy}" r="${r}" fill="${col}"/>`).join(''), op);
}
function room(wall, floor, fy) {
  let s = `<rect width="1080" height="1920" fill="${wall}"/><rect y="${fy}" width="1080" height="${1920 - fy}" fill="${floor}"/>`;
  for (let i = 1; i < 9; i++) { const y = fy + i * i * 12; s += `<line x1="0" x2="1080" y1="${y}" y2="${y}" stroke="${shade(floor, 0.15)}" stroke-width="4"/>`; }
  return s + `<rect x="-10" y="${fy - 26}" width="1100" height="30" fill="${shade(wall, 0.22)}" stroke="${O}" stroke-width="6"/>`;
}
function bubble(x, y, w, h, txt, size, tx, ty, op = 1, sc = 1) {
  if (op <= 0 || sc <= 0.01) return '';
  const tail = (st) => `<polygon points="${f2(x - 24)},${f2(y + h / 2 - 6)} ${f2(x + 24)},${f2(y + h / 2 - 6)} ${f2(tx)},${f2(ty)}" fill="#fff"${st ? ` stroke="${O}" stroke-width="7" stroke-linejoin="round"` : ''}/>`;
  const inner = tail(true) + `<rect x="${f2(x - w / 2)}" y="${f2(y - h / 2)}" width="${w}" height="${h}" rx="40" fill="#fff" stroke="${O}" stroke-width="7"/>` + tail(false) + T(x, y + size * 0.36, txt, size, { weight: 600 });
  return G(`translate(${f2(x)},${f2(y)}) scale(${sc}) translate(${f2(-x)},${f2(-y)})`, inner, op);
}
function candles(x, y, w, h, n, seed, trend, prog = 1, off = 0, bg = '') {
  const R = rng(seed); const all = []; let p = 50;
  for (let i = 0; i < n + 400; i++) { const o = p, c = o + (R() - 0.5 + trend) * 9; all.push([o, c, Math.max(o, c) + R() * 4, Math.min(o, c) - R() * 4]); p = c; }
  const data = all.slice(off, off + n); const vis = Math.floor(prog * n);
  if (!vis) return bg;
  const lo = Math.min(...data.map((d) => d[3])), hi = Math.max(...data.map((d) => d[2])); const Y = (v) => y + h - ((v - lo) / (hi - lo || 1)) * h;
  const cw = w / n; let s = bg;
  for (let i = 0; i < vis; i++) {
    const [o, c, hh, ll] = data[i]; const col = c >= o ? '#3ee0a1' : '#ff6b6b'; const cx = x + cw * (i + 0.5);
    s += `<line x1="${f2(cx)}" x2="${f2(cx)}" y1="${f2(Y(hh))}" y2="${f2(Y(ll))}" stroke="${col}" stroke-width="2.5"/><rect x="${f2(cx - cw * 0.32)}" y="${f2(Math.min(Y(o), Y(c)))}" width="${f2(cw * 0.64)}" height="${f2(Math.max(3, Math.abs(Y(o) - Y(c))))}" fill="${col}"/>`;
  }
  return s;
}
function sheet(x, y, rot, grade, s = 1) {
  return G(`translate(${f2(x)},${f2(y)}) rotate(${f2(rot)}) scale(${s})`, `<rect x="-78" y="-100" width="156" height="200" rx="6" fill="#fffdf5" stroke="${O}" stroke-width="6"/>` +
    [-56, -30, -4, 22, 48, 74].map((yy) => `<line x1="-58" x2="${yy < -20 ? 10 : 58}" y1="${yy}" y2="${yy}" stroke="#adb5bd" stroke-width="4"/>`).join('') +
    `<circle cx="38" cy="-52" r="34" fill="none" stroke="#e03131" stroke-width="6"/>` + T(38, -34, grade, 50, { font: 'Patrick Hand', fill: '#e03131', weight: 400 }));
}
function lightbulb(x, y, sc, rot) {
  if (sc <= 0.01) return '';
  let r = ''; for (let i = 0; i < 10; i++) { const a = ((i * 36 + rot) * Math.PI) / 180; r += `<line x1="${f2(Math.cos(a) * 82)}" y1="${f2(Math.sin(a) * 82)}" x2="${f2(Math.cos(a) * 118)}" y2="${f2(Math.sin(a) * 118)}" stroke="#ffd43b" stroke-width="9" stroke-linecap="round"/>`; }
  return G(`translate(${f2(x)},${f2(y)}) scale(${f2(sc * 100) / 100})`, `<circle r="110" fill="#ffd43b" opacity=".22"/>` + r + `<path d="M-46,10 A60 60 0 1 1 46,10 Q30,30 28,52 L-28,52 Q-30,30 -46,10 Z" fill="#fff3a8" stroke="${O}" stroke-width="7" stroke-linejoin="round"/><rect x="-28" y="52" width="56" height="30" rx="6" fill="#adb5bd" stroke="${O}" stroke-width="6"/><path d="M-14,30 L-6,0 L6,20 L14,-8" stroke="#f08c00" stroke-width="5" fill="none"/>`);
}
function chapter(t, num, title) {
  const p = pp(t, 0.12, 0.45); if (p <= 0.01) return '';
  const w = Math.max(420, title.length * 34 + 110);
  return G(`translate(540,196) scale(${f2(p * 100) / 100}) rotate(-2)`, `<rect x="${-w / 2 + 10}" y="-66" width="${w}" height="140" rx="24" fill="#000" opacity=".35"/><rect x="${-w / 2}" y="-76" width="${w}" height="140" rx="24" fill="${O}" stroke="#ffd43b" stroke-width="5"/>` +
    T(0, -28, `KAPITEL ${num}`, 30, { fill: '#f7d98b', weight: 700, ls: 7 }) + T(0, 40, title, 66, { font: 'Bangers', fill: '#fff', weight: 400, ls: 3 }));
}
function caption(t, list) {
  if (!window.SHOW_CAPTIONS) return '';
  let cur = null, t0 = 0; for (const [tt, l] of list) if (t >= tt) { cur = l; t0 = tt; }
  if (!cur) return '';
  const r0 = CUR.inv(t0), rt = CUR.real;
  let left = Math.floor((rt - r0) * 30);
  const lines = cur.map((s) => { const v = s.slice(0, Math.max(0, left)); left -= s.length; return v; });
  const p = eo(seg(rt, r0, r0 + 0.25)); const hgt = 64 + cur.length * 66, y0 = 1610;
  return G(`translate(0,${f2((1 - p) * 40)})`, `<rect x="72" y="${y0 + 12}" width="960" height="${hgt}" rx="30" fill="${O}" opacity=".55"/><rect x="58" y="${y0}" width="960" height="${hgt}" rx="30" fill="#fff7df" stroke="${O}" stroke-width="7"/>` +
    lines.map((s, i) => T(102, y0 + 80 + i * 66, s, 50, { anchor: 'start', weight: 600 })).join(''), p);
}
const shakeT = (t, a, d, amp) => (t > a && t < a + d ? Math.sin(t * 73) * amp * (1 - (t - a) / d) : 0);
