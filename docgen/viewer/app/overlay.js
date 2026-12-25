/* Dimensions, part tags and markers, drawn over the 3D picture. A dimension prints the distance between its two points. */
const Overlay = (() => {
  const canvas = $('#ink'), g = canvas.getContext('2d');
  const NUMS = '"Sofia", "Golos", sans-serif';
  const widths = new Map();
  const textWidth = t => { const k = g.font + t; let w = widths.get(k); if (w === undefined) widths.set(k, w = g.measureText(t).width); return w; };
  let inked = true;
  let taken = [], ratio = 1, log = [], top = [];                                // top: labels, painted last so that no line crosses them
  const hit = r => taken.some(q => r[0] < q[2] && r[2] > q[0] && r[1] < q[3] && r[3] > q[1]);
  const shown = (x, y) => x > Stage.free.l - 30 && x < Stage.vw - Stage.free.r + 30 && y > Stage.free.t - 30 && y < Stage.vh - Stage.free.b + 30;
  function resize() {
    widths.clear();
    ratio = Math.min(devicePixelRatio || 1, 2);
    canvas.width = Math.round(Stage.vw * ratio); canvas.height = Math.round(Stage.vh * ratio);
  }
  function line(a, b, w, color, dash) { g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); g.lineWidth = w; g.strokeStyle = color; g.setLineDash(dash || []); g.stroke(); g.setLineDash([]); }
  function head(p, ang, color, len = 8) {
    g.beginPath(); g.moveTo(p[0], p[1]);
    g.lineTo(p[0] - Math.cos(ang - 0.2) * len, p[1] - Math.sin(ang - 0.2) * len); g.lineTo(p[0] - Math.cos(ang + 0.2) * len, p[1] - Math.sin(ang + 0.2) * len);
    g.closePath(); g.fillStyle = color; g.fill();
  }
  function plate(text, x, y, o) {
    g.font = `${o.weight || 700} ${o.size || 15}px ${NUMS}`;
    const w = textWidth(text) + (o.px || 5) * 2, h = (o.size || 15) + (o.py || 5), r = [x - w / 2, y - h / 2, x + w / 2, y + h / 2];
    if (!o.force && hit([r[0] - 1, r[1] - 1, r[2] + 1, r[3] + 1])) return null;
    if (!shown(x, y)) return null;
    taken.push(r);
    const font = g.font;
    top.push(() => {
      g.beginPath(); g.roundRect(r[0], r[1], w, h, o.round ?? 3);
      if (o.back) { g.fillStyle = o.back; g.fill(); }
      if (o.rim) { g.lineWidth = 1.2; g.strokeStyle = o.rim; g.stroke(); }
      g.font = font; g.fillStyle = o.color; g.textAlign = 'center'; g.textBaseline = 'middle';
      g.fillText(text, x, y + 1);
    });
    log.push(text);
    return r;
  }
  const STYLE = {
    'габарит': { w: 1.8, color: COLOR.ink, plate: { back: COLOR.ink, color: '#fff', size: 16 } },
    'просвет': { w: 1.2, color: COLOR.ink, plate: { back: '#fff', color: COLOR.ink, rim: '#9aa4a8', size: 15 } },
    'размер': { w: 1.1, color: '#48535a', plate: { back: 'rgba(236,240,239,.94)', color: COLOR.ink, size: 14, weight: 600 } },
    'шаг': { w: 1.1, color: '#48535a', plate: { back: 'rgba(236,240,239,.94)', color: COLOR.ink, size: 14, weight: 600 } },
    'луч': { w: 1.8, color: '#008a45', plate: { back: '#fff', color: '#00713a', rim: '#00a651', size: 15 } },
    'замер': { w: 2, color: COLOR.tape, plate: { back: COLOR.tape, color: '#fff', size: 16 } },
  };
  function dim(d, few) {                                                        // few: the only size of a step, shown however short its line is
    const st = STYLE[d.kind], a0 = V3(d.a), b0 = V3(d.b), off = V3(d.off), a1 = a0.clone().add(off), b1 = b0.clone().add(off), real = a0.distanceTo(b0) / MM;
    if (d.on) for (const q of [a0, b0, a1, b1]) carry(items.get(d.on), q);      // goes with its part
    const A = Stage.project(a1), B = Stage.project(b1), len = Math.hypot(B[0] - A[0], B[1] - A[1]);
    if (len < (few ? 4 : 15) || A[2] > 1 || B[2] > 1) return;
    if (d.kind === 'луч' && !(shown(...A) && shown(...B))) return;
    const text = d.name || (d.kind === 'шаг' ? 'шаг ' : '') + (d.pre || '') + fmt(real, d.d ?? 1);
    g.font = `${st.plate.weight || 700} ${st.plate.size}px ${NUMS}`;
    const tw = textWidth(text) + 12, ang = Math.atan2(B[1] - A[1], B[0] - A[0]), along = Math.abs(Math.cos(ang)) * tw + Math.abs(Math.sin(ang)) * (st.plate.size + 6);
    // the number stands in the middle of its line; if that place is taken it moves along the line, or to its other side
    const on = k => [lerp(A[0], B[0], k), lerp(A[1], B[1], k)], spots = [];
    if (d.name) for (const k of [d.dash ? 0.24 : 'аб'.includes(d.name[0]) ? 0.5 : 0.3, 0.36, 0.17, 0.42, 0.6, 0.67, 0.8]) spots.push(on(k));   // a size of the form must never drop out
    else {
      if (len >= along + 16) for (const k of [0.5, 0.62, 0.38, 0.74, 0.26, 0.86, 0.14]) if (Math.min(k, 1 - k) * len > along / 2 + 9) spots.push(on(k));
      const nx = -Math.sin(ang), ny = Math.cos(ang), s = ny > 0 || (Math.abs(ny) < 0.2 && nx < 0) ? -1 : 1, h = Math.abs(nx) * tw / 2 + Math.abs(ny) * 11 + 5, [x, y] = on(0.5);
      for (const q of [s, -s]) spots.push([x + nx * q * h, y + ny * q * h]);
      if (few) for (const v of [21, -21, 42, -42]) for (const q of [s, -s]) spots.push([x + nx * q * h, y + ny * q * h + v]);
    }
    const mark = log.length, spot = spots.find(([x, y]) => shown(x, y) && !hit([x - tw / 2, y - 11, x + tw / 2, y + 11]));
    if (!spot) return;
    if (off.lengthSq() > 0) { const a = Stage.project(a0), b = Stage.project(b0); line(a, A, 0.8, '#7c868b'); line(b, B, 0.8, '#7c868b'); }
    line(A, B, st.w, st.color, d.dash ? [7, 5] : null);
    const small = len < 26;
    if (small) for (const q of [A, B]) { g.beginPath(); g.arc(q[0], q[1], 2.2, 0, 7); g.fillStyle = st.color; g.fill(); }
    else { head(A, ang + Math.PI, st.color); head(B, ang, st.color); }
    plate(text, ...spot, { ...st.plate });
    if (log.length > mark) log[mark] = { text, kind: d.kind, real };
  }
  /* outline of a box, front edges only */
  function outline(it, w, color) {
    const b = it.box, c = [0, 1].flatMap(i => [0, 1].flatMap(j => [0, 1].map(k => Stage.project(carry(it, V(b[0][i], b[1][j], b[2][k]))))));
    const at = (i, j, k) => c[i * 4 + j * 2 + k], p = Stage.camera.position, q = it.grp.position, [sx, sy, sz] = boxSize(b).map(v => v / 2);
    const f = { x0: p.x < q.x - sx, x1: p.x > q.x + sx, y0: p.z < q.z - sz, y1: p.z > q.z + sz, z0: p.y < q.y - sy, z1: p.y > q.y + sy };
    for (let i = 0; i < 2; i++) for (let j = 0; j < 2; j++) {
      if (f['x' + i] || f['y' + j]) line(at(i, j, 0), at(i, j, 1), w, color);
      if (f['x' + i] || f['z' + j]) line(at(i, 0, j), at(i, 1, j), w, color);
      if (f['y' + i] || f['z' + j]) line(at(0, i, j), at(1, i, j), w, color);
    }
  }
  /* edging of a part taken out on its own: a thick line for 2 mm, a thin one for 0.4 */
  function kromka(it) {
    const part = D.parts[it.no], i = it.inst, k = part.edges;
    if (!i) return;
    const shift = it.grp.position.clone().sub(it.home), q = (L, W) => Stage.project(V3(local(i, L, W, part.T / 2)).add(shift));
    const face = { 'перед': 'W0', 'зад': 'W1', 'верх': 'L1', 'низ': 'L0', 'левый торец': 'L0', 'правый торец': 'L1', 'к полке': 'W0', 'свободная кромка': 'W1' };
    for (const [name, mm] of Object.entries(k)) {
      if (!mm) continue;
      const s = face[name], e = s[1] === '1', seg = s[0] === 'W' ? [q(0, e ? part.W : 0), q(part.L, e ? part.W : 0)] : [q(e ? part.L : 0, 0), q(e ? part.L : 0, part.W)];
      line(...seg, mm >= 1 ? 6 : 2.4, COLOR.tape);
      if (mm >= 1) plate(`кромка ${fmt(mm)}`, lerp(seg[0][0], seg[1][0], 0.72), lerp(seg[0][1], seg[1][1], 0.72), { back: COLOR.tape, color: '#fff', size: 14 });
    }
  }
  /* sizes of a part taken out on its own */
  function partDims(it) {
    const shift = it.grp.position.clone().sub(it.home), b = it.box, mm = v => [v.x / MM, v.z / MM, v.y / MM], s = mm(shift);
    const pt = (x, y, z) => [x + s[0], y + s[1], z + s[2]], big = Math.max(...b.map(v => v[1] - v[0])), o = Math.max(26, big * 0.05);
    const L = it.no === 'Ш-01' || !it.inst;
    const add = (a, c, off) => dim({ kind: 'габарит', a, b: c, off });
    add(pt(b[0][0], b[1][1], b[2][0]), pt(b[0][1], b[1][1], b[2][0]), [0, 0, -o]);
    add(pt(b[0][1], b[1][1], b[2][0]), pt(b[0][1], b[1][1], b[2][1]), [o, 0, 0]);
    add(pt(b[0][1], b[1][0], b[2][0]), pt(b[0][1], b[1][1], b[2][0]), [o, 0, 0]);
    if (L) return;
    // rows of holes, measured from the end the workshop measures from
    const part = D.parts[it.no], rows = new Map();
    for (const [l, w, , d, dia] of part.holes) if (d[1] === 'T') rows.set(`${dia}/${l}`, [l, dia]);
    for (const [l, dia] of [...rows.values()].sort((a, c) => a[0] - c[0])) {
      const bolt = dia > P.pin_d, W = bolt ? 0 : part.W, q = Stage.project(V3(local(it.inst, l, W, part.T)).add(shift)), c = Stage.project(V3(local(it.inst, l, part.W / 2, part.T)).add(shift));
      const dx = q[0] - c[0], dy = q[1] - c[1], n = Math.hypot(dx, dy) || 1, r = plate(fmt(l), q[0] + dx / n * 24, q[1] + dy / n * 18, { back: 'rgba(236,240,239,.94)', color: bolt ? COLOR.ink : '#5b666c', size: 13, weight: 600 });
      if (r) line(q, [q[0] + dx / n * 9, q[1] + dy / n * 9], 1, '#48535a');
    }
  }
  function marking() {                                                          // step 1: lines on the wall
    const u = clamp(S.t / 1500), H = P.H;
    const wall = (x, k) => { const a = Stage.project(V(x, 2, 0)), b = Stage.project(V(x, 2, H * ease(clamp(k)))), f = Stage.project(V(x, P.D, 0)); line(a, b, 2.4, COLOR.tape); if (k > 0.2) line(a, f, 2.4, COLOR.tape); return b; };
    const zero = wall(0, u * 4);
    if (u > 0.3) plate('нуль', zero[0] + 24, Stage.project(V(0, 2, H * 0.86))[1], { back: '#fff', color: COLOR.tape, rim: COLOR.tape, size: 14 });
    D.verticals.slice(1).forEach(([id, x], i) => {
      const k = u * 4 - 0.7 * (i + 1);
      if (k <= 0) return;
      wall(x[0], k);
      if (k < 0.8) return;
      const p = Stage.project(V(x[0], 2, H * 0.86));
      for (const [dx, z] of [[26, 0.86], [-26, 0.86], [26, 0.42], [-26, 0.42]]) if (plate(id, p[0] + dx, Stage.project(V(x[0], 2, H * z))[1], { back: COLOR.tape, color: '#fff', size: 15 })) break;
      for (const z of [0.92, 0.6]) { const c = Stage.project(V(x[0] + 46, 2, H * z)), r = 5; line([c[0] - r, c[1] - r], [c[0] + r, c[1] + r], 2, COLOR.tape); line([c[0] - r, c[1] + r], [c[0] + r, c[1] - r], 2, COLOR.tape); }
    });
  }
  function draw() {
    const st = stepNow(), leaf = leafNow(), sel = S.sel && items.get(S.sel), busy = Stage.flying;
    const any = st || leaf || sel || S.all || S.focus !== null || (S.dims && !busy && S.explode < 0.01);
    if (any || inked) { g.setTransform(ratio, 0, 0, ratio, 0, 0); g.clearRect(0, 0, Stage.vw, Stage.vh); }
    if (!!any !== inked) { inked = !!any; canvas.style.visibility = inked ? '' : 'hidden'; }      // an empty sheet costs nothing
    taken = []; log = []; top = [];
    UI.pills();
    if (!any) return;
    UI.reserve(taken);
    if (S.iso && sel) { outline(sel, 1.8, COLOR.ink); kromka(sel); partDims(sel); }
    else if (S.focus !== null) focusTag();
    else if (leaf) door(leaf, sel, busy);
    else {
      if (sel) { outline(sel, 2.4, COLOR.ink); const c = Stage.project(sel.grp.position); plate(sel.no, c[0], c[1], { back: COLOR.ink, color: '#fff', size: 17, force: true }); }
      if (S.all) for (const it of items.values()) if (it.no === S.all && it !== sel) { const c = Stage.project(it.grp.position); plate(it.no, c[0], c[1], { back: COLOR.tape, color: '#fff', size: 14 }); }
      if (st) {
        if (st.no === D.key.mark) marking();
        st.no === D.key.caps ? caps() : markers(st);
        const done = S.t >= S.plan.end;
        for (const id of st.new) { const it = items.get(id); if (it.kind === 'strip' || it === sel || it.edge < 0.4) continue; for (const k of [0.62, 0.8, 0.36, 0.5]) { const c = tagSpot(it, k); if (plate(it.no, c[0], c[1], { back: COLOR.tape, color: '#fff', size: 17, rim: '#fff' })) break; } }
        for (const d of D.doors.list) { const it = items.get(`Дверь ${d.no}/0`); if (it.tint > 0.4 && !sel) { const c = Stage.project(V(S.doors[d.no - 1] + P.door_w / 2, d.y[1], P.H * 0.53).add(it.off).sub(V(S.doors[d.no - 1] - d.x, 0, 0))); plate(`дверь ${d.no}`, c[0], c[1], { back: COLOR.tape, color: '#fff', size: 17, rim: '#fff' }); } }
        for (const id of ['Н-01', 'Н-02']) { const it = items.get(id); if (it.tint > 0.4 && it !== sel) for (const k of [0.5, 0.8, 0.94]) { const c = Stage.project(V(lerp(...it.box[0], k), P.D, 0).setY(0).setZ(0).add(it.grp.position.clone().setX(0))); if (plate(id, c[0], c[1], { back: COLOR.tape, color: '#fff', size: 17 })) break; } }
        if (st.no === D.key.check) { const it = items.get(`Дверь ${D.leaf.door + 1}/0`), c = Stage.project(carry(it, V3([D.doors.list[D.leaf.door].x + P.door_w / 2, it.box[1][1], P.H * 0.13]))); if (it.edge > 0.2) plate(`дверь ${D.leaf.door + 1} из ${D.doors.list.length}`, c[0], c[1], { back: COLOR.tape, color: '#fff', size: 17, rim: '#fff' }); }
        if (st.no === D.key.rods) for (const r of D.rods) { const c = Stage.project(items.get(r.id).grp.position); if (items.get(r.id).edge > 0.4) plate('Ш-01', c[0], c[1], { back: COLOR.tape, color: '#fff', size: 15 }); }
        if (done && !busy) { if (S.dims) st.dims.forEach(d => dim(d, st.dims.length === 1)); }
      }
      if (S.mode === 'view' && S.dims && !busy && S.explode < 0.01) for (const d of D.dims) {
        if (d.door ? S.doorsOn > 0.5 && S.doors.every((v, i) => Math.abs(v - Doors.home[i]) < 1) : !d.sec || S.doorsOn < 0.5 || Doors.free(d.sec) > D.sections[d.sec - 1].L * 0.98) dim(d);
      }
    }
    top.forEach(f => f());
  }
  /* a tag sits where the part is wide enough and away from the middle, where dimensions run */
  const tagSpot = (it, k) => { const b = it.box, v = it.kind === 'vertical' ? V((b[0][0] + b[0][1]) / 2, b[1][1], lerp(b[2][0], b[2][1], k + 0.1)) : it.kind === 'back' ? V((b[0][0] + b[0][1]) / 2, b[1][1], lerp(b[2][0], b[2][1], k)) : it.kind === 'shelf' ? V(lerp(b[0][0], b[0][1], k), b[1][1], (b[2][0] + b[2][1]) / 2) : V((b[0][0] + b[0][1]) / 2, b[1][1], lerp(b[2][0], b[2][1], k - 0.1)); return Stage.project(carry(it, v)); };
  /* one door on the workshop's table */
  function door(s, sel, busy) {
    markers(s);
    if (sel && sel.edge > 0.4) { outline(sel, 2.4, COLOR.ink); const c = Stage.project(sel.grp.position); plate(sel.no, c[0], c[1], { back: COLOR.ink, color: '#fff', size: 17, force: true }); }
    const n = S.leaf, still = S.t >= S.plan.end && !busy, close = Stage.vh / (Stage.cam.size * 1000) > 0.6;   // more than 0.6 px per mm: only the lower end is in the picture
    if (still && S.dims) s.dims.forEach(d => dim(d, true));
    if (still && S.dims && n === 3) heights();
    for (const it of Leaf.all()) {
      if (it === sel || it.edge < 0.4 || n > 5 || (n === 5 && !Leaf.post(it))) continue;
      const b = it.box, long = Leaf.post(it) ? 2 : it.no === 'Д-01' ? null : 0, p = k => { const q = b.map(v => (v[0] + v[1]) / 2); q[1] = b[1][1]; if (long !== null) q[long] = lerp(...b[long], k); if (n === 3) q[2] = b[2][0] + (close ? 70 : P.door_h * k); if (n === 4 && close) { q[0] = b[0][0] + 55; if (long === null) q[2] = b[2][it.id.endsWith('/6') ? 1 : 0] + (it.id.endsWith('/6') ? -22 : 22); } return carry(it, V3(q)); };
      for (const k of n === 1 ? [1] : [0.5, 0.64, 0.36, 0.78]) {
        const c = Stage.project(p(k));
        if (n === 1) { const low = Stage.project(carry(it, V(b[0][1], (b[1][0] + b[1][1]) / 2, b[2][0]))); c[0] = low[0]; c[1] = low[1] + 20; if (it.no === 'Д-01') continue; }
        if (plate(it.no, c[0], c[1], { back: COLOR.tape, color: '#fff', size: 17, rim: '#fff' })) break;
      }
    }
  }
  /* heights of the holes: one column of numbers between the uprights, for both at once */
  function heights() {
    const [a, b] = ['Д-02', 'Д-06'].map(no => Leaf.of(no)[0]), rows = D.doors.holes.filter(h => h[0] === 'Д-02').map(([, y, z]) => ({ z, ends: [a, b].map(it => Stage.project(carry(it, V(it === a ? it.box[0][0] : it.box[0][1], it.box[1][0] + y, it.box[2][0] + z)))) }));
    const on = rows.filter(r => r.ends.every(q => shown(...q))).sort((p, q) => q.z - p.z), x = r => (r.ends[0][0] + r.ends[1][0]) / 2, at = on.map(r => (r.ends[0][1] + r.ends[1][1]) / 2);
    for (let k = 0; k < 40; k++) for (let i = 1; i < at.length; i++) { const d = 23 - (at[i] - at[i - 1]); if (d > 0) { at[i - 1] -= d / 2; at[i] += d / 2; } }
    on.forEach((r, i) => {
      for (const q of r.ends) { line(q, [x(r), at[i]], 1, '#48535a'); g.beginPath(); g.arc(q[0], q[1], 2.6, 0, 7); g.fillStyle = COLOR.ink; g.fill(); }
      if (plate(fmt(r.z), x(r), at[i], { ...STYLE['размер'].plate, back: '#fff', rim: '#9aa4a8', force: true })) log[log.length - 1] = { text: fmt(r.z), kind: 'размер', real: r.z };
    });
  }
  function markers(st) {
    const v = new THREE.Vector3(), seen = [];
    for (const f of Fast.list) {
      if (f.step !== st.no || (f.leaf && f.carrier.door !== D.leaf.door) || f.shop || !f.on || f.kind === 'саморез' || f.kind === 'дюбель' || f.kind === 'rodscr' || f.kind === 'cap' || f.kind === 'capb') continue;
      const p = Stage.project(Fast.where(f, v));
      if (seen.some(q => Math.hypot(q[0] - p[0], q[1] - p[1]) < 7)) continue;
      seen.push(p);
      g.beginPath(); g.arc(p[0], p[1], 4.6, 0, 7); g.fillStyle = '#fff'; g.fill(); g.lineWidth = 2.6; g.strokeStyle = COLOR.tape; g.stroke();
      taken.push([p[0] - 6, p[1] - 6, p[0] + 6, p[1] + 6]);
    }
  }
  /* step with the caps: a dot on every cap that can be seen from here, and the gap over the right side panel */
  function caps() {
    const v = new THREE.Vector3(), from = Stage.camera.position, walls = [];
    for (const it of items.values()) if (it.fill > 0.015) { const s = it.half ||= boxSize(it.box).map(q => q / 2), p = it.grp.position; walls.push([p.x - s[0], p.x + s[0], p.y - s[1], p.y + s[1], p.z - s[2], p.z + s[2]]); }
    const hidden = to => {                                                      // does a part stand between the eye and this point
      const dx = to.x - from.x, dy = to.y - from.y, dz = to.z - from.z;
      return walls.some(w => {
        const a = (w[0] - from.x) / dx, b = (w[1] - from.x) / dx, c = (w[2] - from.y) / dy, d = (w[3] - from.y) / dy, e = (w[4] - from.z) / dz, f = (w[5] - from.z) / dz;
        const near = Math.max(Math.min(a, b), Math.min(c, d), Math.min(e, f)), far = Math.min(Math.max(a, b), Math.max(c, d), Math.max(e, f));
        return near < far && far > 0 && near < 1;
      });
    };
    for (const f of Fast.list) {
      if (f.kind !== 'cap' && f.kind !== 'capb' || !f.on) continue;
      Fast.where(f, v).addScaledVector(f.dir, -0.003);
      if ((v.x - from.x) * f.dir.x + (v.y - from.y) * f.dir.y + (v.z - from.z) * f.dir.z <= 0 || hidden(v)) continue;
      const p = Stage.project(v);
      g.beginPath(); g.arc(p[0], p[1], 3.6, 0, 7); g.fillStyle = COLOR.tape; g.fill(); g.lineWidth = 1.2; g.strokeStyle = '#fff'; g.stroke();
    }
    const [x, y, z] = items.get('Б-02').box, a = Stage.project(V(x[0], y[1], P.H)), b = Stage.project(V(x[0], y[0], P.H));
    line(a, b, 3, COLOR.tape);
    plate(`зазор ${fmt(P.H - z[1])}`, a[0] + 8, a[1] - 18, { back: COLOR.tape, color: '#fff', size: 15 });
  }
  function focusTag() {
    const f = Fast.list[S.focus], v = Stage.project(Fast.centre(f));
    taken.push([v[0] - 24, v[1] - 24, v[0] + 24, v[1] + 24]);
    for (const id of new Set([...(f.of || f.hosts), f.shelf].filter(i => items.get(i)?.edge > 0.3))) {
      const it = items.get(id), b = it.box, c = f.p, wide = [0, 1, 2].filter(k => b[k][1] - b[k][0] > 100);      // the tag stands on the part, close to the joint
      for (const [m, n] of [[45, 45], [-45, -45], [45, -45], [-45, 45], [70, 0], [-70, 0], [0, 70], [0, -70]]) {
        const q = [...c]; q[wide[0]] += m; if (wide.length > 1) q[wide[1]] += n;
        if (q.some((x, k) => x < b[k][0] - 20 || x > b[k][1] + 20)) continue;
        const p = Stage.project(V3(q.map((x, k) => clamp(x, ...b[k]))).add(it.off));
        if (plate(it.no, p[0], p[1], { back: COLOR.ink, color: '#fff', size: 16 })) break;
      }
    }
    g.beginPath(); g.arc(v[0], v[1], 30, 0, 7); g.lineWidth = 2.4; g.strokeStyle = COLOR.tape; g.stroke();
  }
  return { draw, resize, get log() { return log; } };
})();
