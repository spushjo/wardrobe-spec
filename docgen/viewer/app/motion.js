/* What is shown and where: one state, one function that turns it into positions. */
const S = {
  mode: 'view', step: 0, t: 0, plan: null,
  explode: 0, doors: D.doors.list.map(d => d.x), doorsOn: 1, rods: Object.fromEntries(D.rods.map(r => [r.sec, 0])),
  dims: false, sel: null, all: null, iso: false, kind: null, focus: null, wedge: 0, plumb: 0, tilt: 0,
};
const stepNow = () => S.mode === 'step' ? D.steps[S.step - 1] : null;

/* ---------------------------------------------------------------- tweens */
const Tween = (() => {
  const run = new Map();
  Stage.tickers.push(dt => {
    if (!run.size) return false;
    for (const [k, w] of [...run]) {
      w.at += dt;
      const u = clamp(w.at / w.ms);
      w.set(lerp(w.from, w.to, w.ease(u)));
      if (u >= 1) { run.delete(k); w.done && w.done(); }
    }
    return true;
  });
  return {
    to(k, from, to, ms, set, done, e = ease) { run.delete(k); if (calm) ms = 1; run.set(k, { from, to, ms, set, done, ease: e, at: 0 }); Stage.touch(); },
    stop(k) { run.delete(k); }, has: k => run.has(k), clear() { run.clear(); },
  };
})();

/* ---------------------------------------------------------------- doors on two tracks */
const Doors = (() => {
  const { lo, hi, list, open } = D.doors, w = P.door_w, home = list.map(d => d.x);
  const mates = i => list.map((d, k) => k).filter(k => list[k].lane === list[i].lane).sort((a, b) => S.doors[a] - S.doors[b]);
  /* a pulled-out rod stands in the way of every door */
  const posts = () => D.rods.filter(r => S.rods[r.sec] > 0.02).map(r => [r.box[0][0], r.box[0][1]]);
  function room(i) {
    let a = lo, b = hi - w;
    for (const [p, q] of posts()) { if (S.doors[i] + w / 2 < (p + q) / 2) b = Math.min(b, p - w); else a = Math.max(a, q); }
    return [a, b];
  }
  /* moves one door; doors on the same track push each other and stop at the side panels */
  function slide(i, x) {
    const row = mates(i), at = row.indexOf(i), before = row.slice(0, at), after = row.slice(at + 1);
    let [a, b] = room(i);
    let edge = null;
    for (const k of [...before]) { const r = room(k)[0]; edge = Math.max(edge === null ? r : edge + w, r); }
    if (edge !== null) a = Math.max(a, edge + w);
    edge = null;
    for (const k of [...after].reverse()) { const r = room(k)[1]; edge = Math.min(edge === null ? r : edge - w, r); }
    if (edge !== null) b = Math.min(b, edge - w);
    S.doors[i] = clamp(x, a, b);
    let e = S.doors[i];
    for (const k of [...before].reverse()) { S.doors[k] = Math.min(S.doors[k], e - w); e = S.doors[k]; }
    e = S.doors[i] + w;
    for (const k of after) { S.doors[k] = Math.max(S.doors[k], e); e = S.doors[k] + w; }
    Stage.touch();
  }
  /* widest free window of a section */
  function free(sec, xs = S.doors) {
    const { x, L } = D.sections[sec - 1];
    let best = 0, at = x;
    for (const [a, b] of xs.map(v => [v, v + w]).sort((p, q) => p[0] - q[0])) { if (b <= x || a >= x + L) continue; best = Math.max(best, a - at); at = Math.max(at, b); }
    return Math.max(best, x + L - at, 0);
  }
  function move(to, ms = 900, done) {
    const from = [...S.doors];
    Tween.to('doors', 0, 1, ms, k => { S.doors = from.map((v, i) => lerp(v, to[i], k)); UI.doors(); }, done);
  }
  return { slide, free, move, home, openFor: s => open[s].x, w, lo, hi };
})();

/* ---------------------------------------------------------------- pull-out rods */
const Rods = {
  set(sec, on, done) {
    const run = () => Tween.to('rod' + sec, S.rods[sec], on ? 1 : 0, 700, v => { S.rods[sec] = v; UI.doors(); }, done);
    if (!on || S.doorsOn < 0.5 || Doors.free(sec) >= D.sections[sec - 1].L - 0.5) return run();
    const other = D.rods.find(r => r.sec !== sec && S.rods[r.sec] > 0.02);
    const go = () => Doors.move(Doors.openFor(sec), 900, run);
    UI.toast(`Двери сдвинуты: штанга выходит только из открытой секции ${sec}`);
    other ? Rods.set(other.sec, false, go) : go();
  },
  get any() { return Object.values(S.rods).some(v => v > 0.02); },
};

/* ---------------------------------------------------------------- the plan of a step: acts one after another */
function planStep(no) {
  const s = D.steps[no - 1], K = D.key, acts = [], f = Fast.list.filter(q => q.step === no && !q.shop);
  let at = 250;
  const act = (o, ms, gap = 0) => { acts.push({ ...o, t0: at, ms }); at += ms + gap; };
  const of = (...k) => f.filter(q => k.includes(q.kind));
  const drive = (rows, each = 110, ms = 480) => { if (rows.length) { acts.push({ fast: rows, t0: at, ms, each }); at += ms + each * (rows.length - 1) + 160; } };
  const place = p => s.new.filter(i => items.get(i).kind === p);
  const group = i => [i, ...D.inst.filter(j => j.of === i).map(j => j.id)];
  const brackets = rows => rows.flatMap(b => [b, ...f.filter(q => (q.kind === 'саморез' || q.kind === 'дюбель') && String(q.of || q.hosts) === String(b.hosts) && q.at.distanceTo(b.at) < 0.03)]);

  if (no === K.mark) act({}, 1500);                                             // the lines are drawn by Overlay
  for (const i of place('back')) act({ items: [i], how: 'push' }, 800, -250);
  for (const i of place('vertical')) act({ items: [i], how: 'raise' }, 2300, 100);
  const wall = of('уголок к стене'), rank = { 'пол': 0, 'потолок': 1, 'задняя стена': 2 };
  if (wall.length) drive(brackets(wall.sort((a, b) => rank[a.to] - rank[b.to] || a.p[2] - b.p[2])), 130);
  drive(of('полкодержатель').sort((a, b) => a.p[2] - b.p[2] || b.p[1] - a.p[1]), 90);
  // middle row first, then the lower, then the upper: as the text says
  const midZ = [...new Set(of('дюбель Б-01').map(q => q.p[2]))].sort((a, b) => a - b)[1];
  drive(of('дюбель Б-01').sort((a, b) => (b.p[2] === midZ) - (a.p[2] === midZ) || a.p[2] - b.p[2]), 200, 650);
  const feet = of('уголок для полок').filter(q => items.get(q.hosts[0]).kind === 'support'), ends = of('уголок для полок').filter(q => !feet.includes(q));
  for (const i of place('support')) act({ items: [i], how: 'push' }, 800, 80);
  drive(brackets(feet));
  if (items.get(s.new[0])?.sec === 4) {                                         // section 4: brackets first, the shelf lies down on them
    const all = brackets(ends), shelf = q => q.kind === 'саморез' && items.get(q.hosts[0]).kind === 'shelf';
    drive(all.filter(q => !shelf(q)));
    for (const i of place('shelf')) act({ items: group(i), how: 'shelf' }, 1500, 60);
    drive(all.filter(shelf));
  } else {
    for (const i of place('shelf')) { act({ items: group(i), how: 'shelf' }, 1500, 60); drive(of('конфирмат').filter(q => q.hosts.includes(i)), 160); }
    drive(brackets(ends));
  }
  if (no === K.rods) {
    for (const r of D.rods) act({ items: [r.id], how: 'up' }, 700, 30);
    drive(of('rodscr'), 70);
    act({ run: u => D.rods.forEach(r => { S.rods[r.sec] = Math.sin(Math.PI * clamp(u)); }) }, 2200);
  }
  if (no === K.caps) drive([...of('cap'), ...of('capb')], 16, 300);
  if (no === K.top) {                                                           // the upper stops go in first: later the ends cannot be reached
    acts.push({ fast: of('stopu'), t0: at + 250, ms: 480, each: 160 });
    act({ items: ['Н-01'], how: 'fit' }, 2100, 60);
    drive(of('trackdow'), 130);
  }
  if (no === K.bottom) {                                                        // stops first, while the ends can still be reached; then the track, then its corner close up
    acts.push({ fast: of('stop'), t0: at + 500, ms: 480, each: 160 });
    act({ items: ['Н-02'], how: 'lay' }, 2700, 150);
    act({ look: true }, 950);
  }
  const door = n => [...items.values()].filter(q => q.door === n - 1).map(q => q.id);
  if (no === K.plumb) {
    act({ items: door(1), how: 'hang' }, 1600, 200);
    act({ run: u => { S.plumb = 1 - ease(u); } }, 1500, 300);
    act({ run: u => { S.doors[0] = lerp(Doors.lo, Doors.hi - Doors.w, ease(u)); } }, 1500, 300);
  }
  if (no === K.rear || no === K.front) for (const n of D.doors.list.filter(d => d.lane === (no === K.rear ? 0 : 1)).map(d => d.no)) act({ items: door(n), how: 'hang' }, 1700, 120);
  if (no === K.adjust) act({ run: u => { S.wedge = 1 - ease(clamp(u * 1.25 - 0.2)); } }, 2600);
  if (no === K.final) {
    drive(of('clip'), 45, 320);
    const stops = [Doors.home, ...[1, 2, 3, 4].map(Doors.openFor), Doors.home];
    for (let i = 1; i < stops.length; i++) act({ run: u => { if (u > 0) S.doors = stops[i].map((v, k) => lerp(stops[i - 1][k], v, ease(clamp(u)))); }, say: i < 5 ? i : 0 }, 1100, i < 5 ? 750 : 0);
  }
  return { acts, end: at + 100 };
}

function startStep(no) {
  S.plan = planStep(no); S.t = 0; S.wedge = no === D.key.adjust ? 1 : 0; S.plumb = no === D.key.plumb ? 1 : 0;
  S.doors = [...Doors.home]; for (const k in S.rods) S.rods[k] = 0;
  Tween.clear();
  if (calm) S.t = S.plan.end;
  Stage.touch();
}

/* ---------------------------------------------------------------- from state to picture */
const start = (it, how, u) => {                                                 // offset (m) and turn of a part on its way in
  const e = ease(u), r = { x: 0, y: 0, z: 0, rot: 0, lean: 0 };
  if (how === 'push') r.z = 0.66 * (1 - e);
  if (how === 'lay') r.z = 0.5 * (1 - ease(clamp((u - 0.6) / 0.4)));
  if (how === 'fit') { const k = 1 - ease(clamp((u - 0.45) / 0.55)); r.y = -0.52 * k; r.z = 0.05 * k; }
  if (how === 'up') { r.y = -0.52 * (1 - e); r.z = 0.05 * (1 - e); }
  if (how === 'shelf') { r.z = 0.72 * (1 - ease(clamp(u / 0.72))); r.y = D.lift * MM * (1 - ease(clamp((u - 0.7) / 0.3))); }
  if (how === 'raise') { r.rot = (1 - ease(clamp(u / 0.55))) * (it.id === 'Б-02' ? 1 : -1); r.z = 0.95 * (1 - ease(clamp((u - 0.5) / 0.5))); }
  if (how === 'hang') { r.z = 0.8 * (1 - ease(clamp(u / 0.5))); r.lean = 1 - ease(clamp((u - 0.45) / 0.35)); r.y = 0.014 * (1 - ease(clamp((u - 0.8) / 0.2))); }
  return r;
};
const blue = new THREE.Color(COLOR.tape);

let settling = true;
/* does nothing while only the camera moves; true: something is still on its way */
function pose(dt, changed = true) {
  if (!changed && !settling && !(S.plan && S.t < S.plan.end)) return false;
  const st = stepNow(), n = st ? st.no : 1e9, K = D.key, how = new Map();
  if (st) {
    if (S.t < S.plan.end) S.t = Math.min(S.plan.end, S.t + dt);
    for (const a of S.plan.acts) {
      const u = (S.t - a.t0) / a.ms;
      if (a.items) for (const i of a.items) how.set(i, { how: a.how, u });
      if (a.run && u > 0 && !(u > 1 && a.over === S.plan)) { a.run(clamp(u)); if (u >= 1) a.over = S.plan; }
      if (a.look && u > 0 && a.seen !== S.plan) { a.seen = S.plan; UI.again(); }
      if (a.say !== undefined && u > 0 && u < 1.6) UI.saying(a.say);
    }
  }
  let moving = !!st && S.t < S.plan.end, shade = false;
  const e = S.explode, boom = ease(clamp(e)) * 1.0, sel = S.sel && items.get(S.sel);
  const seen = i => st ? (i.kind === 'door' ? (n >= i.step || (n === K.plumb && i.door === 0)) : i.step <= n) : true;
  const slope = 0.05;                                                           // how far a tilted door is shown leaning, m
  for (const it of items.values()) {
    const a = how.get(it.id), on = seen(it) && (!a || a.u > 0), isNew = st && (it.step === n || a || (n === K.adjust && it.door === 3) || (n === K.plumb && it.id === 'Н-02'));
    let fill = 1, edge = 0.5, tint = 0;
    if (it.kind === 'door') { fill = edge = S.mode === 'view' ? S.doorsOn : 1; edge *= 0.5; }
    if (isNew) { tint = 0.9; edge = 0.95; }
    if (!on) fill = edge = 0;
    else if (S.iso && sel) { const me = it === sel; fill = me ? 1 : 0; edge = me ? 0.95 : 0.1; tint = 0; }
    else if (S.focus !== null) { const f = Fast.list[S.focus], me = (f.of || f.hosts).includes(it.id) || f.shelf === it.id; fill = !me ? 0 : (f.of || f.hosts)[0] === it.id ? 0.6 : 0.95; edge = me ? 0.95 : 0.12; tint = 0; }
    else if (S.kind) { fill = 0; edge = 0.24; }
    else if (it === sel) { tint = 0.9; edge = 1; }
    else if (S.all && it.no === S.all) { tint = 0.9; edge = 0.9; }
    const k = dt > 900 ? 1 : 1 - Math.exp(-dt / 85), quick = a && a.u > 0 && a.u < 1;
    const near = (c, t) => { const v = c + (t - c) * (quick ? Math.max(k, 0.35) : k); if (Math.abs(v - t) < 0.006) return t; moving = true; return v; };
    it.fill = near(it.fill, fill); it.edge = near(it.edge, edge); it.tint = near(it.tint, tint);

    // position
    it.off.copy(it.boom).multiplyScalar(boom);
    it.grp.rotation.set(0, 0, 0);
    if (it.kind === 'door') it.off.x += (S.doors[it.door] - D.doors.list[it.door].x) * MM;
    if (it.slide) it.slide.position.z = S.rods[it.sec] * P.rod_travel * MM;
    if (a && a.u < 1) {
      const r = start(it, a.how, clamp(a.u));
      it.off.x += r.x; it.off.y += r.y; it.off.z += r.z;
      if (r.rot) {                                                              // raised over its lower end, which stays on the floor
        const [sx, sy] = boxSize(it.box), ang = r.rot * Math.PI / 2, px = -Math.sign(r.rot) * sx / 2, py = -sy / 2, c = Math.cos(ang), s = Math.sin(ang);
        it.grp.rotation.z = ang;
        it.off.x += px - (px * c - py * s); it.off.y += py - (px * s + py * c);
      }
      if (r.lean) leanDoor(it, r.lean * 0.1);
    }
    if (S.plumb && n === K.plumb) { if (it.door === 0 && !(a && a.u < 1)) leanDoor(it, S.plumb * slope); if (it.id === 'Н-02') it.off.z += S.plumb * slope; }
    if (S.wedge && n === K.adjust && it.door === 3) {                            // turned in its own plane: the wedge at Б-02 is exaggerated
      const c = wedgeAt(), ang = -S.wedge * 0.012, d = it.home.clone().sub(c);
      it.grp.rotation.z = ang; it.off.x += d.x * Math.cos(ang) - d.y * Math.sin(ang) - d.x - 0.012 * S.wedge; it.off.y += d.x * Math.sin(ang) + d.y * Math.cos(ang) - d.y;
    }
    it.grp.position.copy(it.home).add(it.off);

    // looks: drawn by Batch, or by its own meshes if it stays half transparent
    const own = S.focus !== null && fill > Batch.NONE && it.fill > Batch.NONE && it.fill <= Batch.FULL;
    if (own !== it.own) { it.own = own; Stage.scene[own ? 'add' : 'remove'](it.grp); shade = true; }
    if (own) {
      for (const m of it.mats) { m.opacity = it.fill; m.userData.tint.value.set(blue.r, blue.g, blue.b, it.tint); }
      const dark = it.fill >= Batch.DARK;
      if (dark !== it.dark) { it.dark = dark; it.grp.traverse(m => { m.castShadow = dark; }); }
      if (dark) shade = true;
    }
    Batch.set(it, own ? 0 : it.fill, it.fill > 0.5 ? 1 : 0);
  }

  // fasteners
  const flight = new Map();
  if (st) for (const a of S.plan.acts) if (a.fast) a.fast.forEach((f, i) => flight.set(f.i, clamp((S.t - a.t0 - i * a.each) / a.ms, -1, 1)));
  for (const f of Fast.list) {
    const u = flight.get(f.i), mine = st && f.step === n && !f.shop;
    let on = st ? (f.step < n || (f.step === n && (f.shop ? 1 : u > 0))) : 1, out = 0;
    if (f.to && !f.d1 && !mine && e < 0.01) on = 0;                            // dowels vanish into the wall once they are in
    if (u !== undefined && u > 0 && u < 1) out = (1 - ease(u)) * (f.kind.startsWith('уголок') ? 0.07 : 0.13);
    out += boom * (f.shop ? 0.05 : 0.1);
    if (S.iso && sel) { const near = f.hosts.includes(sel.id) || (f.of || []).includes(sel.id) || f.shelf === sel.id; on = on && near ? 1 : 0; out += near ? 0.045 : 0; }
    if (S.focus !== null) { const g = Fast.list[S.focus]; on = on && f.at.distanceTo(g.at) < 0.2 ? 1 : 0; }
    if (S.kind) on = f.kind === S.kind ? 1 : 0;
    if (st && f.carrier && how.has(f.carrier.id) && how.get(f.carrier.id).u <= 0) on = 0;
    f.on = on ? 1 : 0; f.out = out; f.tint = mine || S.kind || S.focus === f.i ? 1 : 0; f.big = S.kind ? 1.6 : 1;
  }
  if (Fast.update()) shade = true;
  if (Batch.sync()) shade = true;
  if (shade) Stage.shade();

  // room
  const gone = Math.max(ease(clamp(e * 2.6)), S.iso ? 1 : 0, S.kind ? 0.75 : 0);
  S.gone = S.gone === undefined ? gone : lerp(S.gone, gone, dt > 900 ? 1 : 1 - Math.exp(-dt / 110));
  if (Math.abs(S.gone - gone) > 0.01) moving = true; else S.gone = gone;
  Stage.roomMats.forEach((m, i) => { m.opacity = i === 0 ? 1 : 1 - S.gone; m.visible = m.opacity > 0.02; });
  const beam = st && n < K.top && !S.iso && S.focus === null ? 1 : 0;
  Look.laser.value.y = lerp(Look.laser.value.y, beam, dt > 900 ? 1 : 1 - Math.exp(-dt / 85));
  if (Math.abs(Look.laser.value.y - beam) > 0.01) moving = true; else Look.laser.value.y = beam;
  glueGroup.visible = !!st && n === K.back;
  return settling = moving;
}
/* a door hangs from its top: the lower end stands further out */
function leanDoor(it, d) {
  const top = (D.doors.list[0].z + P.door_h) * MM, h = P.door_h * MM, ang = -Math.asin(d / h), z0 = (D.doors.list[it.door].y[0] + D.doors.list[it.door].y[1]) / 2 * MM;
  const y = it.home.y - top, z = it.home.z - z0;
  it.grp.rotation.x = ang;
  it.off.y += y * Math.cos(ang) - z * Math.sin(ang) - y; it.off.z += y * Math.sin(ang) + z * Math.cos(ang) - z;
}
const wedgeAt = () => { const d = D.doors.list[3]; return V(d.x + P.door_w, d.y[0], d.z); };

/* adhesive on the wall behind the back sheets */
const glueGroup = new THREE.Group();
function buildGlue() {
  const m = new THREE.MeshStandardMaterial({ color: '#8f8a78', roughness: 0.9 });
  for (const [x, id] of D.glue) {
    const [, y, z] = items.get(id).inst.box, w = new THREE.Mesh(new THREE.BoxGeometry(0.009, (z[1] - z[0]) * MM * 0.97, 0.002), m);
    w.position.copy(V(x, y[0] + 1, (z[0] + z[1]) / 2)); glueGroup.add(w);
  }
  Stage.scene.add(glueGroup);
}

/* ---------------------------------------------------------------- where the camera stands */
const VIEWS = { iso: [30, 11, Stage.LENS], front: [0, 0, Stage.FLAT], side: [90, 0, Stage.FLAT], top: [0, 90, Stage.FLAT] };
const allBox = [[0, P.W], [0, P.D], [0, P.H]];
function whole(e) {
  const pts = boxPoints(allBox);
  if (e > 0.01) for (const it of items.values()) if (it.kind !== 'door' || S.doorsOn > 0.5) for (const q of it.corners ||= boxPoints(it.box)) pts.push(q.clone().addScaledVector(it.boom, ease(e)));
  return pts;
}
function lookView(name, ms, e = S.explode, go = Stage.go) {
  const [t0, l0, fov] = VIEWS[name], k = name === 'iso' ? ease(e) : 0, th = t0 + 13 * k, el = l0 + 9 * k;      // taken apart, it is seen from further round: the doors no longer hide the inside
  let pts = whole(e);
  if (S.iso && S.sel) pts = isoPoints();
  go(Stage.fit(pts, th * RAD, el * RAD, fov, S.dims ? 0.24 : 0.1), ms);
}
const isoPoints = () => boxPoints(items.get(S.sel).box).map(q => q.add(items.get(S.sel).boom.clone().multiplyScalar(ease(S.explode))));
function lookItem(id) {
  const it = items.get(id), sz = boxSize(it.box), flat = sz[1] < sz[0] * 0.4;
  Stage.go(Stage.fit(isoPoints(), (it.id === 'Б-02' ? -38 : 34) * RAD, (flat ? 30 : 14) * RAD, Stage.LENS, 0.26));
}
function lookFast(f) {
  const d = f.d, th = d[0] < 0 ? 38 : d[0] > 0 ? -38 : 24, el = d[2] > 0 ? -24 : 24, r = 0.078, c = f.at;
  const pts = [-1, 1].flatMap(a => [-1, 1].flatMap(b => [-1, 1].map(k => c.clone().add(new THREE.Vector3(a * r, b * r, k * r * 0.6)))));
  Stage.go(Stage.fit(pts, th * RAD, el * RAD, Stage.LENS, 0.05));
}
function lookStep(no, ms = 900) {
  const s = D.steps[no - 1], K = D.key;
  let box = allBox.map(a => [...a]), th = 32, el = 13, pad = 0.12;
  const news = s.new.map(i => items.get(i)), shelf = news.find(i => i.kind === 'shelf'), up = news.find(i => i.kind === 'vertical');
  const sec = i => D.sections[i - 1], near = (a, b) => [a, b];
  if (shelf) {
    const q = sec(shelf.sec), z0 = Math.min(...news.map(i => i.box[2][0])), z1 = Math.max(...news.map(i => i.box[2][1]));
    box = [near(q.x - 60, q.x + q.L + 90), [0, P.D], [Math.max(0, z0 - 230), Math.min(P.H, z1 + 330)]];
    if (s.do.some(t => t.includes('базовой горизонтали'))) box[2] = [Math.min(box[2][0], D.base - 60), Math.max(box[2][1], D.base + 60)];
    if (shelf.sec === 4) { th = -14; el = 12; } else if (shelf.lev === (shelf.sec < 3 ? 6 : 3)) el = -4;
    pad = 0.1;
  } else if (up || s.fast.some(f => f[0] === 'уголок к стене')) {
    const id = up ? up.id : [...items.values()].filter(i => i.kind === 'vertical' && i.step < no).pop().id, k = D.verticals.findIndex(v => v[0] === id), x = D.verticals[k][1];
    box = [near(k ? D.verticals[k - 1][1][0] - 30 : 0, x[1] + (id === 'Б-02' ? 20 : 420)), [0, P.D], [0, P.H]];
    th = id === 'Б-02' ? -34 : 38;
  } else if (no === K.dowels) { box = [[0, 520], [0, P.D], [0, P.H]]; th = 44; }
  else if (s.fast.some(f => f[0] === 'полкодержатель')) {
    const f = Fast.list.filter(q => q.step === no), x = f[0].p[0];
    box = [near(x - 60, x + 520), [0, P.D], [0, P.H]]; th = 42;
  } else if (no === K.mark || no === K.back) { th = 18; el = 8; }
  else if (no === K.rods) { box = [near(sec(3).x - 40, P.W), [0, P.D + 200], [D.rods[0].box[2][0] - 420, P.H - 260]]; th = 26; el = -3; }
  else if (no === K.caps) { th = 26; el = 24; pad = 0.14; }
  else if (no === K.form) { th = 0; el = 0; pad = 0.12; }
  else if (no === K.top) { th = 24; el = -6; }
  else if (no === K.adjust) { box = [near(D.doors.list[3].x - 200, P.W + 60), [0, P.D], [0, P.H]]; th = 10; el = 3; }
  else if (no === K.bottom && S.plan.acts.some(a => a.look && S.t >= a.t0)) {    // the corner at Б-02: how far the track stands back
    box = [near(P.W - 190, P.W + 100), [P.D - 110, P.D + 20], [0, 120]]; th = 32; el = 36;
  }
  else if (no >= K.bottom) { th = 24; el = 14; }
  const pts = boxPoints(box);
  if (!shelf && S.dims) for (const d of s.dims) for (const q of [d.a, d.b]) pts.push(V3(q).add(V3(d.off)));      // sizes stay on the screen too
  if (no === K.top) pts.push(V(0, P.D, P.H + 230), V(P.W, P.D, P.H + 230));                                      // room for the numbers above the track
  Stage.go(Stage.fit(pts, th * RAD, el * RAD, no === K.form ? Stage.FLAT : Stage.LENS, pad), ms);
}
