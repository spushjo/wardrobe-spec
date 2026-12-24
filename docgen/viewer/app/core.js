'use strict';
/* Data and small helpers. All sizes come from D, written by docgen/model3d.py. Numbers in these files are looks and
   timing only: colours, pixels, milliseconds, how far a part flies in before it lands. */
const D = JSON.parse(document.getElementById('data').textContent);
const P = D.P, MM = 0.001;
const $ = (s, r = document) => r.querySelector(s);
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const lerp = (a, b, k) => a + (b - a) * k;
const ease = k => k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
const RAD = Math.PI / 180;
/* room (X right, Y forward, Z up, mm) -> scene (x right, y up, z towards the viewer, m) */
const V = (x, y, z) => new THREE.Vector3(x * MM, z * MM, y * MM);
const V3 = a => V(a[0], a[1], a[2]);
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

/* 17.5 -> «17,5»: the same rule as num() in canvas.py */
function fmt(v, d = 1) {
  let s = (Math.round(v * 10 ** d + 1e-7) / 10 ** d).toFixed(d);
  if (s.includes('.')) s = s.replace(/0+$/, '').replace(/\.$/, '');
  return s.replace('.', ',').replace('-', '−');
}
const cap1 = s => s.charAt(0).toUpperCase() + s.slice(1);

/* What the assembler ticked and typed survives a reload; a browser may forbid storage for local files. */
const store = {
  key: `${D.about.product}/${D.about.issue}/`,
  get(k, dflt) { try { const v = localStorage.getItem(this.key + k); return v === null ? dflt : JSON.parse(v); } catch { return dflt; } },
  set(k, v) { try { localStorage.setItem(this.key + k, JSON.stringify(v)); } catch { /* works without */ } },
};

function el(tag, attrs = {}, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === null || v === undefined || v === false) continue;
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (k === 'class') e.className = v;
    else e.setAttribute(k, v === true ? '' : v);
  }
  for (const c of kids.flat(3)) if (c !== null && c !== undefined && c !== false) e.append(c);
  return e;
}

/* seeded, so that the wood looks the same on every phone */
function dice(seed) {
  let a = seed >>> 0;
  return () => { a = (a + 0x6D2B79F5) >>> 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

/* each colour is a tool on site and means one thing */
const COLOR = { ink: '#1f262b', plaster: '#dbe0df', tape: '#1560d4', laser: '#00a651', board: '#f6f6f2', edge: '#e4e6e1', rule: '#ffd21a' };
