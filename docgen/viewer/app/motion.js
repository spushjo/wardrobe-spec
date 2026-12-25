/* What is shown and where: one state, one function that turns it into positions. */
const S = {
  mode: 'view', step: 0, leaf: 0, t: 0, plan: null,
  explode: 0, doors: D.doors.list.map(d => d.x), doorsOn: 1, rods: Object.fromEntries(D.rods.map(r => [r.sec, 0])),
  dims: false, sel: null, all: null, iso: false, kind: null, focus: null, wedge: 0, plumb: 0, turned: 1,
};
const stepNow = () => S.mode === 'step' ? D.steps[S.step - 1] : null;
const leafNow = () => S.mode === 'door' ? D.leaf.steps[S.leaf - 1] : null;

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
  if (no === K.check) act({ items: door(D.leaf.door + 1), how: 'in' }, 1300);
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

/* ---------------------------------------------------------------- one door, put together in the workshop: steps Д1…Д9 */
const Leaf = (() => {
  let own = null;
  const all = () => own ||= [...items.values()].filter(q => q.door === D.leaf.door), of = no => all().filter(q => q.no === no), post = it => it.no === 'Д-02' || it.no === 'Д-06';
  const ROW = ['Д-04', 'Д-05', 'Д-03', 'Д-02'], GAP = 0.09, BARS = ['Д-02', 'Д-06', 'Д-03', 'Д-04', 'Д-05', 'Д-05'];
  const joins = no => post({ no }) ? 5 : 4;                                     // the step in which a part gets its place in the door
  /* where a part lies in a step: shift (m), turn round the upright (rad), how much of its length is left; null: not needed yet */
  function place(n, it) {
    const r = { x: 0, y: 0, z: 0, turn: 0, sx: 1, sy: 1 }, [lx, ly] = boxSize(it.box), h = it.home, mid = (of('Д-02')[0].home.x + of('Д-06')[0].home.x) / 2, floor = V(0, 0, D.doors.list[it.door].z).y, k = of(it.no).indexOf(it);
    if (n === 1) {                                                              // samples sawn off the bars stand two by two with their ends to the viewer
      if (k) return null;
      const chip = it.no === 'Д-01', i = chip ? 0 : ROW.indexOf(it.no), host = of(ROW[0])[0];
      if (i < 0) return null;
      if (post(it)) r.sy = D.leaf.probe * MM / ly; else r.sx = D.leaf.probe * MM / lx;
      if (chip) r.sy = 0.05;
      r.x = mid - (i > 1 ? 0.19 : 0) - h.x;
      r.y = floor + (chip ? (it.box[2][0] - host.box[2][0]) * MM : 0) + ly * r.sy / 2 - h.y;
      r.z = -GAP * (i % 2 + (i > 1 ? 0.95 : 0));
      return r;
    }
    if (n === 2) {                                                              // the bars of one door, sawn to length
      if (it.no === 'Д-01') return null;
      if (post(it)) r.x = mid - 0.36 + (it.no === 'Д-06' ? 0.07 : 0) - h.x;
      else { r.x = mid + 0.1 - h.x; r.y = (P.door_h / 2 * MM) + 0.13 * (1.5 - (it.no === 'Д-05' ? 2 + k : BARS.indexOf(it.no) - 2)) - h.y; }
      return r;
    }
    if (n === 3) {                                                              // both uprights with the edge that is drilled to the viewer
      if (!post(it)) return null;
      const way = it.no === 'Д-02' ? -1 : 1;
      r.turn = -way * S.turned * Math.PI / 2; r.x = lerp(0, mid + way * 0.075 - h.x, S.turned);
      return r;
    }
    return n < joins(it.no) ? null : r;
  }
  function plan(n) {
    const acts = [], key = `Д${n}`, f = Fast.list.filter(q => q.step === key && q.carrier.door === D.leaf.door);
    let at = 250;
    const act = (o, ms, gap = 0) => { acts.push({ ...o, t0: at, ms }); at += ms + gap; }, put = (it, how, ms = 700, gap = 60) => act({ items: [it.id], how }, ms, gap);
    const drive = (rows, each, ms = 520) => { if (rows.length) { acts.push({ fast: rows, t0: at, ms, each }); at += ms + each * (rows.length - 1) + 200; } };
    const kind = k => f.filter(q => q.kind === k).sort((a, b) => a.p[2] - b.p[2] || a.p[0] - b.p[0]), parts = no => of(no).sort((a, b) => a.box[2][0] - b.box[2][0]);
    if (n === 1) { for (const no of ROW) put(of(no)[0], 'set', 420, -120); at += 250; put(of('Д-01')[0], 'set', 900); }
    if (n === 2) for (const it of ['Д-02', 'Д-06', 'Д-03', 'Д-04', 'Д-05'].flatMap(parts)) put(it, 'in', 620, -220);
    if (n === 3) { act({ run: u => { S.turned = ease(u); } }, 1100, 150); act({ drill: true }, 900, 900); act({ look: true }, 950); }
    if (n === 4) { const board = parts('Д-01'), rail = parts('Д-05'); put(board[0], 'in'); put(of('Д-04')[0], 'under'); board.slice(1).forEach((b, i) => { put(rail[i], 'over'); put(b, 'over'); }); put(of('Д-03')[0], 'over'); act({ look: true }, 950); }
    if (n === 5) { put(of('Д-02')[0], 'left', 1100); put(of('Д-06')[0], 'right', 1100); }
    if (n === 6) { const set = kind('dset'), low = set.slice(0, 2); drive([...low, ...kind('dmid'), ...set.slice(2)], 260); }
    if (n === 7) { drive(kind('dlow'), 350, 900); drive(kind('dadj'), 300, 700); }
    if (n === 8) drive(kind('dup'), 350, 900);
    if (n === 9) act({}, 300);
    return { acts, end: Math.max(at, ...acts.map(a => a.t0 + a.ms)) + 100 };
  }
  function begin(n) {
    S.plan = plan(n); S.t = 0; S.turned = n === 3 ? 0 : 1; S.wedge = S.plumb = 0; S.doors = [...Doors.home]; for (const k in S.rods) S.rods[k] = 0;
    Tween.clear();
    if (calm) S.t = S.plan.end;
    Stage.touch();
  }
  const drilled = () => S.leaf > 3 || (S.leaf === 3 && S.t >= S.plan.acts.find(a => a.drill).t0 + 450);
  /* corners of a part where the step puts it */
  function points(n) {
    return all().flatMap(it => { const r = place(n, it); return r ? (it.corners ||= boxPoints(it.box)).map(q => moved(q.clone(), it, r)) : []; });
  }
  const UP = new THREE.Vector3(0, 1, 0);
  const moved = (q, it, r) => { q.sub(it.home); q.x *= r.sx; q.y *= r.sy; return q.applyAxisAngle(UP, r.turn).add(it.home).add(new THREE.Vector3(r.x, r.y, r.z)); };
  const near = () => S.plan.acts.some(a => a.look && S.t >= a.t0);
  function look(n, ms = 900) {
    const d = D.doors.list[D.leaf.door], corner = (z0, z1) => boxPoints([[d.x + P.door_w - 130, d.x + P.door_w + 45], d.y, [d.z + z0, d.z + z1]]);
    let [th, el, pad] = { 1: [66, 33, 0.14], 2: [12, 6, 0.12], 3: [0, 4, 0.14], 4: [20, 9, 0.12], 5: [20, 9, 0.12], 6: [8, 4, 0.12], 7: [34, -24, 0.06], 8: [34, 26, 0.06], 9: [22, 10, 0.12] }[n], pts = points(n);
    if (n === 7) pts = corner(-45, 85); else if (n === 8) pts = corner(P.door_h - 95, P.door_h + 40);
    else if (n === 4 && near()) { const [x, y, z] = of('Д-05')[0].box; pts = boxPoints([[x[0] - 25, x[0] + 75], y, [z[0] - 40, z[1] + 45]]); th = -46; el = -12; pad = 0.06; }      // where the panel sticks out, and the channel for the screw
    else if (near()) { const y = Math.min(...pts.map(q => q.y)); pts = pts.filter(q => q.y < y + 0.001).flatMap(q => [q, q.clone().setY(y + 0.1)]); el = 12; pad = 0.2; }
    else if (S.dims) for (const s of leafNow().dims) { const it = items.get(s.on), r = place(n, it); if (r) for (const q of [s.a, s.b]) pts.push(moved(V3(q).add(V3(s.off)), it, r)); }
    Stage.go(Stage.fit(pts, th * RAD, el * RAD, Stage.LENS, pad), ms);
  }
  /* the picture of a step; the wardrobe and the other doors are gone */
  function pose(dt) {
    const n = S.leaf, how = advance(dt), sel = S.sel && items.get(S.sel), soft = softly(dt);
    let moving = S.t < S.plan.end, shade = false;
    for (const it of items.values()) {
      const r = it.door === D.leaf.door ? place(n, it) : null, a = how.get(it.id), on = r && (!a || a.u > 0), busy = a && a.u > 0 && a.u < 1;
      let fill = on ? 1 : 0, edge = on ? 0.5 : 0, tint = 0;
      if (on && S.focus !== null) { const f = Fast.list[S.focus], me = f.hosts.includes(it.id); fill = !me ? 0 : f.hosts[0] === it.id ? 0.6 : 0.95; edge = me ? 0.95 : 0.12; }
      else if (on && (it === sel || (S.all && it.no === S.all))) { tint = 0.9; edge = 1; }
      else if (on && (busy || (n === 5 && post(it) && a.u > 0))) { tint = 0.9; edge = 0.95; }
      it.fill = soft(it.fill, fill, busy); it.edge = soft(it.edge, edge, busy); it.tint = soft(it.tint, tint, busy);
      if (it.slide) it.slide.position.z = 0;
      it.off.set(0, 0, 0); it.grp.rotation.set(0, 0, 0); it.grp.scale.set(1, 1, 1);
      if (r) {
        it.off.set(r.x, r.y, r.z); it.grp.rotation.y = r.turn; it.grp.scale.set(r.sx, r.sy, 1);
        if (a && a.u < 1) { const q = start(it, a.how, clamp(a.u)); it.off.x += q.x; it.off.y += q.y; it.off.z += q.z; }
      }
      it.grp.position.copy(it.home).add(it.off);
      if (show(it, it.fill > 0.5 && drilled() ? 1 : 0, fill)) shade = true;
    }
    const flight = flights();
    for (const f of Fast.list) {
      const u = flight.get(f.i), k = f.leaf ? +f.step.slice(1) : 1e9, mine = k === n;
      let on = f.leaf && f.carrier.door === D.leaf.door && (k < n || (mine && u > 0)) ? 1 : 0;
      if (S.focus !== null && f.at.distanceTo(Fast.list[S.focus].at) > 0.2) on = 0;
      f.on = on; f.out = u > 0 && u < 1 ? (1 - ease(u)) * 0.13 : 0; f.tint = mine || S.focus === f.i ? 1 : 0; f.big = 1;
    }
    redraw(shade);
    return air(dt, 1, 0) || moving || soft.moving;
  }
  return { all, of, place, begin, look, points, pose, joins, post };
})();

/* ---------------------------------------------------------------- from state to picture */
const start = (it, how, u) => {                                                 // offset (m) and turn of a part on its way in
  const e = ease(u), r = { x: 0, y: 0, z: 0, rot: 0, lean: 0 };
  if (how === 'push') r.z = 0.66 * (1 - e);
  if (how === 'in') r.z = 0.6 * (1 - e);
  if (how === 'set') r.y = 0.07 * (1 - e);
  if (how === 'over') r.y = 0.28 * (1 - e);
  if (how === 'under') r.y = -0.28 * (1 - e);
  if (how === 'left') r.x = -0.3 * (1 - e);
  if (how === 'right') r.x = 0.3 * (1 - e);
  if (how === 'lay') r.z = 0.5 * (1 - ease(clamp((u - 0.6) / 0.4)));
  if (how === 'fit') { const k = 1 - ease(clamp((u - 0.45) / 0.55)); r.y = -0.52 * k; r.z = 0.05 * k; }
  if (how === 'up') { r.y = -0.52 * (1 - e); r.z = 0.05 * (1 - e); }
  if (how === 'shelf') { r.z = 0.72 * (1 - ease(clamp(u / 0.72))); r.y = D.lift * MM * (1 - ease(clamp((u - 0.7) / 0.3))); }
  if (how === 'raise') { r.rot = (1 - ease(clamp(u / 0.55))) * (it.id === 'Б-02' ? 1 : -1); r.z = 0.95 * (1 - ease(clamp((u - 0.5) / 0.5))); }
  if (how === 'hang') { r.z = 0.8 * (1 - ease(clamp(u / 0.5))); r.lean = 1 - ease(clamp((u - 0.45) / 0.35)); r.y = 0.014 * (1 - ease(clamp((u - 0.8) / 0.2))); }
  return r;
};
const blue = new THREE.Color(COLOR.tape);

/* runs the clock of a step on; for every part that is on its way: how, and how far */
function advance(dt) {
  const how = new Map();
  if (S.t < S.plan.end) S.t = Math.min(S.plan.end, S.t + dt);
  for (const a of S.plan.acts) {
    const u = (S.t - a.t0) / a.ms;
    if (a.items) for (const i of a.items) how.set(i, { how: a.how, u });
    if (a.run && u > 0 && !(u > 1 && a.over === S.plan)) { a.run(clamp(u)); if (u >= 1) a.over = S.plan; }
    if (a.look && u > 0 && a.seen !== S.plan) { a.seen = S.plan; UI.again(); }
    if (a.say !== undefined && u > 0 && u < 1.6) UI.saying(a.say);
  }
  return how;
}
/* the same for fasteners */
function flights() {
  const m = new Map();
  for (const a of S.plan.acts) if (a.fast) a.fast.forEach((f, i) => m.set(f.i, clamp((S.t - a.t0 - i * a.each) / a.ms, -1, 1)));
  return m;
}
/* brings a value closer to where it should be; .moving: not there yet */
function softly(dt) {
  const k = dt > 900 ? 1 : 1 - Math.exp(-dt / 85), f = (c, t, quick) => { const v = c + (t - c) * (quick ? Math.max(k, 0.35) : k); if (Math.abs(v - t) < 0.006) return t; f.moving = true; return v; };
  f.moving = false;
  return f;
}
/* looks of a part: drawn by Batch, or by its own meshes if it stays half transparent; true: shadows have changed */
function show(it, hole, fill) {
  const own = S.focus !== null && fill > Batch.NONE && it.fill > Batch.NONE && it.fill <= Batch.FULL;
  let shade = false;
  if (own !== it.own) { it.own = own; Stage.scene[own ? 'add' : 'remove'](it.grp); shade = true; }
  if (own) {
    for (const m of it.mats) { m.opacity = it.fill; m.userData.tint.value.set(blue.r, blue.g, blue.b, it.tint); }
    const dark = it.fill >= Batch.DARK;
    if (dark !== it.dark) { it.dark = dark; it.grp.traverse(m => { m.castShadow = dark; }); }
    if (dark) shade = true;
  }
  Batch.set(it, own ? 0 : it.fill, hole);
  return shade;
}
function redraw(shade) { const f = Fast.update(), b = Batch.sync(); if (shade || f || b) Stage.shade(); }
/* the room fades out and in, the laser goes on and off; true: still on its way */
function air(dt, gone, beam) {
  let moving = false;
  S.gone = S.gone === undefined ? gone : lerp(S.gone, gone, dt > 900 ? 1 : 1 - Math.exp(-dt / 110));
  if (Math.abs(S.gone - gone) > 0.01) moving = true; else S.gone = gone;
  Stage.roomMats.forEach((m, i) => { m.opacity = i === 0 ? 1 : 1 - S.gone; m.visible = m.opacity > 0.02; });
  Look.laser.value.y = lerp(Look.laser.value.y, beam, dt > 900 ? 1 : 1 - Math.exp(-dt / 85));
  if (Math.abs(Look.laser.value.y - beam) > 0.01) moving = true; else Look.laser.value.y = beam;
  return moving;
}

let settling = true;
/* does nothing while only the camera moves; true: something is still on its way */
function pose(dt, changed = true) {
  if (!changed && !settling && !(S.plan && S.t < S.plan.end)) return false;
  if (S.mode === 'door') { glueGroup.visible = false; return settling = Leaf.pose(dt); }
  const st = stepNow(), n = st ? st.no : 1e9, K = D.key, how = st ? advance(dt) : new Map(), soft = softly(dt);
  let moving = !!st && S.t < S.plan.end, shade = false;
  const e = S.explode, boom = ease(clamp(e)) * 1.0, sel = S.sel && items.get(S.sel);
  const seen = i => st ? (i.kind === 'door' ? (n >= i.step || (n === K.plumb && i.door === 0) || (n === K.check && i.door === D.leaf.door)) : i.step <= n) : true;
  const slope = 0.05;                                                           // how far a tilted door is shown leaning, m
  for (const it of items.values()) {
    const a = how.get(it.id), on = seen(it) && (!a || a.u > 0), isNew = st && n !== K.check && (it.step === n || a || (n === K.adjust && it.door === 3) || (n === K.plumb && it.id === 'Н-02'));
    let fill = 1, edge = 0.5, tint = 0;
    if (it.kind === 'door') { fill = edge = S.mode === 'view' ? S.doorsOn : 1; edge *= 0.5; }
    if (isNew) { tint = 0.9; edge = 0.95; }
    if (!on) fill = edge = 0;
    else if (S.iso && sel) { const me = it === sel; fill = me ? 1 : 0; edge = me ? 0.95 : 0.1; tint = 0; }
    else if (S.focus !== null) { const f = Fast.list[S.focus], me = (f.of || f.hosts).includes(it.id) || f.shelf === it.id; fill = !me ? 0 : (f.of || f.hosts)[0] === it.id ? 0.6 : 0.95; edge = me ? 0.95 : 0.12; tint = 0; }
    else if (S.kind) { fill = 0; edge = 0.24; }
    else if (it === sel) { tint = 0.9; edge = 1; }
    else if (S.all && it.no === S.all) { tint = 0.9; edge = 0.9; }
    const quick = a && a.u > 0 && a.u < 1;
    it.fill = soft(it.fill, fill, quick); it.edge = soft(it.edge, edge, quick); it.tint = soft(it.tint, tint, quick);

    // position
    it.off.copy(it.boom).multiplyScalar(boom);
    it.grp.rotation.set(0, 0, 0); it.grp.scale.set(1, 1, 1);
    if (it.kind === 'door') { it.off.x += (S.doors[it.door] - D.doors.list[it.door].x) * MM; if (n === K.check) it.off.z += D.leaf.stand * MM; }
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

    if (show(it, it.fill > 0.5 ? 1 : 0, fill)) shade = true;
  }

  // fasteners
  const flight = st ? flights() : new Map();
  for (const f of Fast.list) {
    if (f.leaf) { f.on = f.kind !== 'dset' && f.kind !== 'dmid' && f.kind !== 'dadj' && f.carrier.fill > 0.5 && S.focus === null && !S.kind ? 1 : 0; f.out = f.tint = 0; f.big = 1; continue; }      // the door comes with its rollers; its screws are inside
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
  redraw(shade);

  // room
  const gone = Math.max(ease(clamp(e * 2.6)), S.iso ? 1 : 0, S.kind ? 0.75 : 0);
  if (air(dt, gone, st && n <= K.form && !S.iso && S.focus === null ? 1 : 0)) moving = true;
  glueGroup.visible = !!st && n === K.back;
  return settling = moving || soft.moving;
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
  let pts = S.mode === 'door' ? Leaf.points(S.leaf) : whole(e);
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
  else if (no === K.check) { const d = D.doors.list[D.leaf.door]; box = [near(d.x - 420, d.x + P.door_w + 420), [P.D - 200, P.D + D.leaf.stand], [0, P.H - 60]]; th = 20; el = 9; }
  else if (no >= K.bottom) { th = 24; el = 14; }
  const pts = boxPoints(box);
  if (!shelf && S.dims) for (const d of s.dims) for (const q of [d.a, d.b]) pts.push(V3(q).add(V3(d.off)));      // sizes stay on the screen too
  if (no === K.top) pts.push(V(0, P.D, P.H + 230), V(P.W, P.D, P.H + 230));                                      // room for the numbers above the track
  Stage.go(Stage.fit(pts, th * RAD, el * RAD, no === K.form ? Stage.FLAT : Stage.LENS, pad), ms);
}
