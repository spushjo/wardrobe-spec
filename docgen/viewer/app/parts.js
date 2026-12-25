/* Materials: white board, wood décor, metal. Every one can be washed with painter's-tape blue and shows the laser line. */
const Look = (() => {
  const laser = { value: new THREE.Vector2(D.base * MM, 0) };                 // height, brightness
  const laserColor = { value: new THREE.Color(COLOR.laser) };
  function patch(m) {
    const tint = m.userData.tint = { value: new THREE.Vector4(0, 0, 0, 0) };
    m.onBeforeCompile = s => {
      s.uniforms.uTint = tint; s.uniforms.uLaser = laser; s.uniforms.uLaserColor = laserColor;
      s.vertexShader = 'varying vec3 vRoom; varying float vFlat;\n' + s.vertexShader.replace('#include <project_vertex>',
        '#include <project_vertex>\n vRoom = (modelMatrix * vec4(transformed, 1.)).xyz; vFlat = abs(normalize(mat3(modelMatrix) * objectNormal).y);');
      s.fragmentShader = 'varying vec3 vRoom; varying float vFlat; uniform vec4 uTint; uniform vec2 uLaser; uniform vec3 uLaserColor;\n' + s.fragmentShader
        .replace('#include <color_fragment>', '#include <color_fragment>\n diffuseColor.rgb = mix(diffuseColor.rgb, uTint.rgb, uTint.a);')
        .replace('#include <opaque_fragment>', `#include <opaque_fragment>
          float ld = abs(vRoom.y - uLaser.x), lw = max(fwidth(vRoom.y) * 1.1, 0.0016);
          float beam = (smoothstep(lw * 1.7, lw * 0.6, ld) + 0.34 * exp(-ld * ld / 0.0006)) * uLaser.y * step(vFlat, 0.5);
          gl_FragColor.rgb = mix(gl_FragColor.rgb, uLaserColor, clamp(beam, 0., 1.));`);
    };
    m.customProgramCacheKey = () => 'room';
    return m;
  }
  function wood() {
    const c = document.createElement('canvas'), w = c.width = 512, h = c.height = 1024, g = c.getContext('2d'), r = dice(7);
    g.fillStyle = '#b79a78'; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 26; i++) {                                              // broad bands
      const x = r() * w, b = 14 + r() * 60;
      const q = g.createLinearGradient(x - b, 0, x + b, 0), a = 0.05 + r() * 0.1, k = r() < 0.5 ? '92,66,44' : '222,198,166';
      q.addColorStop(0, `rgba(${k},0)`); q.addColorStop(0.5, `rgba(${k},${a})`); q.addColorStop(1, `rgba(${k},0)`);
      g.fillStyle = q; g.fillRect(x - b, 0, 2 * b, h);
    }
    for (let i = 0; i < 520; i++) {                                             // pores
      const x = r() * w, y = r() * h, l = 40 + r() * 300;
      g.strokeStyle = `rgba(${r() < 0.7 ? '84,58,38' : '232,212,184'},${0.05 + r() * 0.15})`; g.lineWidth = 0.6 + r() * 1.1;
      for (const o of [0, -h]) { g.beginPath(); g.moveTo(x, y + o); g.bezierCurveTo(x + r() * 3, y + o + l / 3, x - r() * 3, y + o + l * 0.66, x + r() * 2 - 1, y + o + l); g.stroke(); }
    }
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4;
    return t;
  }
  const grain = wood();
  const make = {
    board: () => patch(new THREE.MeshStandardMaterial({ color: COLOR.board, roughness: 0.62, metalness: 0 })),
    kromka: () => patch(new THREE.MeshStandardMaterial({ color: COLOR.edge, roughness: 0.5, metalness: 0 })),
    hdf: () => patch(new THREE.MeshStandardMaterial({ color: '#eef0ec', roughness: 0.7, metalness: 0 })),
    wood: () => patch(new THREE.MeshStandardMaterial({ map: grain, color: '#ffffff', roughness: 0.58, metalness: 0 })),
    alu: () => patch(new THREE.MeshStandardMaterial({ color: '#c3c8ca', roughness: 0.34, metalness: 0.75, envMapIntensity: 2.6 })),
  };
  for (const k in make) { const f = make[k]; make[k] = () => { const m = Object.assign(f(), { polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1 }); m.userData.kind = k; return m; }; }
  return { patch, make, laser };
})();

/* ---------------------------------------------------------------- geometry */
const Geo = {
  /* box around the origin; wood grain runs up */
  box(sx, sy, sz, seed = 0) {
    const g = new THREE.BoxGeometry(sx, sy, sz), p = g.attributes.position, n = g.attributes.normal, u = g.attributes.uv, r = dice(seed + 1), ou = r(), ov = r();
    for (let i = 0; i < p.count; i++) u.setXY(i, (Math.abs(n.getX(i)) > 0.5 ? p.getZ(i) : p.getX(i)) / 0.62 + ou, (Math.abs(n.getY(i)) > 0.5 ? p.getZ(i) : p.getY(i)) / 1.5 + ov);
    return g;
  },
  /* outline of a box; lip: a second line where the thick front edging ends */
  frame(sx, sy, sz, lip = 0) {
    const a = sx / 2, b = sy / 2, c = sz / 2, v = [];
    const ring = z => { for (const [x0, y0, x1, y1] of [[-a, -b, a, -b], [a, -b, a, b], [a, b, -a, b], [-a, b, -a, -b]]) v.push(x0, y0, z, x1, y1, z); };
    ring(-c); ring(c);
    for (const [x, y] of [[-a, -b], [a, -b], [a, b], [-a, b]]) v.push(x, y, -c, x, y, c);
    if (lip) ring(c - lip);
    return new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(v, 3));
  },
  /* a profile of the maker cut to length: its section (a, b) is swept along t. to: where a, b and t point in the part's own frame, and where they start */
  bar(sec, len, to) {
    const path = l => new THREE.Shape(l.map(([a, b]) => new THREE.Vector2(a * MM, b * MM))), [skin, ...hollow] = sec.loops.map(path);
    skin.holes = hollow;
    const g = new THREE.ExtrudeGeometry(skin, { depth: len, bevelEnabled: false }).applyMatrix4(to);
    return to.determinant() < 0 ? flip(g) : g;
  },
  /* its lines: the section at both ends, and only the corners that are seen as an edge along the bar */
  barLines(sec, len, to) {
    const v = [], put = ([a, b], t) => v.push(...new THREE.Vector3(a * MM, b * MM, t).applyMatrix4(to).toArray());
    for (const l of sec.wire) l.forEach((q, i) => { for (const t of [0, len]) { put(q, t); put(l[(i + 1) % l.length], t); } });
    for (const q of sec.ridge) { put(q, 0); put(q, len); }
    return new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(v, 3));
  },
};
/* a: 1 to the right, -1 to the left, 0 forward; the length runs up, or along the room if the section lies in depth and height */
const barTo = (a, x, y, z) => { const v = (...q) => new THREE.Vector3(...q); return (a ? new THREE.Matrix4().makeBasis(v(a, 0, 0), v(0, 0, 1), v(0, 1, 0)) : new THREE.Matrix4().makeBasis(v(0, 0, 1), v(0, 1, 0), v(1, 0, 0))).setPosition(x, y, z); };
const boxMid = b => V((b[0][0] + b[0][1]) / 2, (b[1][0] + b[1][1]) / 2, (b[2][0] + b[2][1]) / 2);
const boxSize = b => [(b[0][1] - b[0][0]) * MM, (b[2][1] - b[2][0]) * MM, (b[1][1] - b[1][0]) * MM];
const boxPoints = b => [0, 1].flatMap(i => [0, 1].flatMap(j => [0, 1].map(k => V(b[0][i], b[1][j], b[2][k]))));

/* ---------------------------------------------------------------- items: everything that can be tapped */
const items = new Map();
const holeMat = new THREE.MeshBasicMaterial({ vertexColors: true, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1 });

function addItem(o) {
  const it = Object.assign({ grp: new THREE.Group(), mats: [], home: boxMid(o.box), off: new THREE.Vector3(), boom: new THREE.Vector3(), fill: 1, edge: 0.55, tint: 0, step: 1, solid: [], edges: [], own: false }, o);
  it.grp.position.copy(it.home);
  items.set(it.id, it);
  return it;
}
function addMesh(it, geo, mat, at = null, host = it.grp) {
  const m = new THREE.Mesh(geo, mat);
  if (at) m.position.copy(at);
  m.castShadow = m.receiveShadow = true;
  m.userData.item = it.id; m.frustumCulled = false;
  Object.assign(mat, { transparent: true, depthWrite: false });                 // drawn on its own only while half transparent, otherwise by Batch
  if (!it.mats.includes(mat)) it.mats.push(mat);
  host.add(m);
  it.solid.push({ geo, at, kind: mat.userData.kind, slide: host === it.slide });
  return m;
}
const addLines = (it, geo, at = null) => { it.edges.push({ geo, at }); };

/* a point of the room that belongs to a part: where it is now that the part has been moved, turned or cut short */
const carry = (it, v) => v.sub(it.home).multiply(it.grp.scale).applyQuaternion(it.grp.quaternion).add(it.grp.position);

/* point of a part's own frame (length, width, thickness) in the room */
const local = (i, L, W, T) => [0, 1, 2].map(k => i.O[k] + i.e[0][k] * L + i.e[1][k] * W + i.e[2][k] * T);
const dirOf = (i, d) => { const e = i.e['LWT'.indexOf(d[1])], s = d[0] === '+' ? 1 : -1; return e.map(v => v * s); };

/* drilled holes as dark discs on the surface: they show which way round the part goes */
function drilled(it, list) {
  const pos = [], col = [], shade = { dark: new THREE.Color('#41494d'), rim: new THREE.Color('#8d9596') };
  for (const [p, n, r, look, lift] of list) {
    const c = shade[look];
    const N = V3(n).normalize(), U = Math.abs(N.y) > 0.5 ? new THREE.Vector3(1, 0, 0) : new THREE.Vector3(0, 1, 0), W = N.clone().cross(U), q = V3(p).sub(it.home).addScaledVector(N, lift);
    for (let i = 0; i < 14; i++) for (const a of [null, i, i + 1]) {
      const v = q.clone();
      if (a !== null) v.addScaledVector(U, Math.cos(a / 7 * Math.PI) * r * MM).addScaledVector(W, Math.sin(a / 7 * Math.PI) * r * MM);
      pos.push(v.x, v.y, v.z); col.push(c.r, c.g, c.b);
    }
  }
  if (!pos.length) return;
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)).setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  it.holes = g;
}
function holes(it, inst, part) {
  const list = [];
  for (const [L, W, T, d, dia, head, through] of part.holes) {
    const p = local(inst, L, W, T), dir = dirOf(inst, d), back = dir.map(v => -v);
    if (head) list.push([p, back, head / 2, 'rim', 0.00015]);
    list.push([p, back, dia / 2, 'dark', head ? 0.0003 : 0.00015]);
    if (through) list.push([p.map((v, k) => v + dir[k] * part.T), dir, dia / 2, 'dark', 0.00015]);
  }
  drilled(it, list);
}

function buildParts() {
  let seed = 0;
  // where things go in the exploded view: outwards from the middle, shelves apart from each other
  const order = { 'Б-01': 0, 'С-01': 2, 'С-02': 4, 'С-03': 6, 'Б-02': 8 };
  const wide = k => (k - 4) * 0.165;
  for (const i of D.inst) {
    const part = D.parts[i.no], [sx, sy, sz] = boxSize(i.box);
    const it = addItem({ id: i.id, no: i.no, kind: i.place, box: i.box, inst: i, step: i.step, sec: i.sec, lev: i.lev, where: i.where, fast: i.fast });
    const lip = part.edges['перед'] === P.e_main ? P.e_main * MM : 0;
    const kind = part.decor ? 'wood' : i.place === 'back' ? 'hdf' : 'board';
    if (lip) {
      addMesh(it, Geo.box(sx, sy, sz - lip, ++seed), Look.make[kind](), new THREE.Vector3(0, 0, -lip / 2));
      addMesh(it, Geo.box(sx, sy, lip, seed), Look.make[part.decor || /в цвет декора/.test(part.material) ? 'wood' : 'kromka'](), new THREE.Vector3(0, 0, sz / 2 - lip / 2));
    } else addMesh(it, Geo.box(sx, sy, sz, ++seed), Look.make[kind]());
    addLines(it, Geo.frame(sx, sy, sz, lip));
    holes(it, i, part);
    const b = it.boom;
    if (i.place === 'back') b.set(wide(2 * i.sec - 1), 0, -0.42);
    else if (i.place === 'vertical') b.set(wide(order[i.id]), 0, 0);
    else {
      b.set(wide(2 * i.sec - 1), 0.05 * i.lev, 0.1);
      if (i.place === 'support') b.set(b.x, 0.05 * (i.lev - 0.5), 0.36);
      if (i.place === 'strip') { const s = D.inst.find(j => j.id === i.of); b.y += (i.box[2][0] < s.box[2][0] ? -1 : 1) * 0.055; b.z += (i.box[1][0] + i.box[1][1]) / 2 > (s.box[1][0] + s.box[1][1]) / 2 + 5 ? 0.09 : 0; }
    }
  }
  // tracks
  for (const [id, key, step] of [['Н-01', 'top', D.key.top], ['Н-02', 'bottom', D.key.bottom]]) {
    const t = D.tracks[key], it = addItem({ id, no: id, kind: 'track', box: t.box, step, where: key === 'top' ? 'под потолком, между Б-01 и Б-02' : 'на полу, между Б-01 и Б-02', fast: t.fast });
    const len = boxSize(t.box)[0], to = barTo(0, -len / 2, -it.home.y, -it.home.z);
    addMesh(it, Geo.bar(t, len, to), Look.make.alu());
    addLines(it, Geo.barLines(t, len, to));
    it.boom.set(0, key === 'top' ? 0.2 : 0, key === 'top' ? 0.6 : 0.85);
  }
  // pull-out rods: a fixed rail and a carriage
  for (const r of D.rods) {
    const it = addItem({ id: r.id, no: 'Ш-01', kind: 'rod', box: r.box, step: r.step, sec: r.sec, where: r.where, fast: r.fast, x: r.x });
    const [sx, sy, sz] = boxSize(r.box), alu = Look.make.alu(), rail = sy * 0.16, bar = sy * 0.18;
    it.slide = new THREE.Group();
    it.grp.add(it.slide);
    const b1 = [sx, rail, sz];                                                  // the rail is as wide as its row of screws needs
    addMesh(it, new THREE.BoxGeometry(...b1), alu, new THREE.Vector3(0, sy / 2 - rail / 2, 0));
    addLines(it, Geo.frame(...b1), new THREE.Vector3(0, sy / 2 - rail / 2, 0));
    addMesh(it, new THREE.BoxGeometry(sx * 0.4, rail * 0.6, sz * 0.96), alu, new THREE.Vector3(0, sy / 2 - rail * 1.3, 0), it.slide);
    addMesh(it, new THREE.CylinderGeometry(bar / 2, bar / 2, sz * 0.97, 20).rotateX(Math.PI / 2), alu, new THREE.Vector3(0, -sy / 2 + bar / 2, sz * 0.015), it.slide);
    for (const z of [-sz / 2 + 0.016, sz / 2 - 0.014]) addMesh(it, new THREE.BoxGeometry(bar * 0.5, sy - rail * 1.6 - bar * 0.5, 0.01), alu, new THREE.Vector3(0, -rail * 0.55 + bar * 0.2, z), it.slide);
    addMesh(it, new THREE.CylinderGeometry(bar * 0.85, bar * 0.85, 0.006, 24).rotateX(Math.PI / 2), alu, new THREE.Vector3(0, -sy / 2 + bar * 0.85, sz / 2 - 0.003), it.slide);
    it.boom.set(wide(2 * r.sec - 1), -0.2, 0.34);
  }
  // doors: profiles with the maker's sections, panels, the holes that the workshop drills
  D.doors.list.forEach((d, n) => {
    D.doors.pieces.forEach((q, k) => {
      const box = [q.box[0].map(v => v + d.x), q.box[1].map(v => v + d.y[0]), q.box[2].map(v => v + d.z)];
      const it = addItem({ id: `Дверь ${d.no}/${k}`, no: q.no, kind: 'door', door: n, box, step: d.lane === 0 ? D.key.rear : D.key.front, where: `дверь ${d.no}, ${q.name}`, fast: D.doors.words[q.no] || [] });
      const [sx, sy, sz] = boxSize(box);
      if (!q.sec) { addMesh(it, Geo.box(sx, sy, sz, 100 + n * 10 + k), Look.make.wood()); addLines(it, Geo.frame(sx, sy, sz)); }
      else {                                                                    // both uprights are cut from one bar; the right one is the left one seen in a mirror
        const sec = D.leaf.sections[q.sec], way = q.sec !== 'vert' ? 0 : q.box[0][0] ? 1 : -1, len = way ? sy : sx, to = barTo(way, way < 0 ? sx / 2 : -sx / 2, -sy / 2, -sz / 2);
        addMesh(it, Geo.bar(sec, len, to), Look.make.alu());
        addLines(it, Geo.barLines(sec, len, to));
        const edge = way < 0 ? box[0][1] : box[0][0];                           // walls are counted from the panel side of the profile
        drilled(it, D.doors.holes.filter(h => h[0] === q.no).flatMap(([, y, z, big, small]) => [[P.wall_out[1], way, big], [P.wall_in[0], -way, small]].map(([a, n, dia]) => [[edge + way * a, box[1][0] + y, box[2][0] + z], [n, 0, 0], dia / 2, 'dark', 0.00015])));
      }
      const mx = (q.box[0][0] + q.box[0][1]) / 2 / P.door_w - 0.5, mz = (q.box[2][0] + q.box[2][1]) / 2 / P.door_h;
      it.boom.set((n - 1.5) * 0.26 + mx * 0.1 * (q.sec === 'vert' ? 1.6 : 0), mz * 0.22, 1.85 + (d.lane ? 0.22 : 0) + (q.no === 'Д-01' ? 0.12 : 0));
    });
  });
}
/* a mirrored profile turns its triangles inside out: swap two corners of each */
function flip(g) {
  for (const a of Object.values(g.attributes)) for (let i = 0; i < a.count; i += 3) for (let k = 0; k < a.itemSize; k++) {
    const p = i * a.itemSize + k, q = p + a.itemSize, t = a.array[p]; a.array[p] = a.array[q]; a.array[q] = t;
  }
  return g;
}

/* ---------------------------------------------------------------- fasteners: drawn by Batch, each with a row of its own */
const Fast = (() => {
  const X = new THREE.Vector3(1, 0, 0), kinds = {};
  const turned = (prof, sides = 10) => new THREE.LatheGeometry(prof.map(([t, r]) => new THREE.Vector2(Math.max(r, 0.05) * MM, t * MM)), sides).rotateZ(-Math.PI / 2);   // axis +X = driving direction
  /* the same screw with a smooth body instead of the thread: from further away nobody can tell */
  function plain(prof) {
    const a = prof.findIndex(([, r], i) => i && r < prof[i - 1][1] && prof.slice(i).some(q => q[1] > r)), body = prof.slice(a, -1), r = (Math.min(...body.map(q => q[1])) + Math.max(...body.map(q => q[1]))) / 2;
    return a < 0 ? prof : [...prof.slice(0, a), [body[0][0], r], [body[body.length - 1][0], r], prof[prof.length - 1]];
  }
  const screw = (L, r, head) => turned([[-0.6, 0.05], [-0.6, head], [0.3, head], [head - r + 0.3, r], [L - 3, r], [L, 0.1]]);
  const rod = (r, a, b, sides = 12) => new THREE.CylinderGeometry(r * MM, r * MM, (b - a) * MM, sides).rotateZ(Math.PI / 2).translate((a + b) / 2 * MM, 0, 0);
  const wheel = (r, w) => new THREE.CylinderGeometry(r * MM, r * MM, w * MM, 22).rotateX(Math.PI / 2);
  function join(list) {
    const g = list.map(q => q.index ? q.toNonIndexed() : q), out = new THREE.BufferGeometry();
    for (const k of ['position', 'normal']) out.setAttribute(k, new THREE.Float32BufferAttribute(g.flatMap(q => [...q.attributes[k].array]), 3));
    return out;
  }
  function geometry(k, near) {
    const l = P.br_leg * MM, w = P.br_w * MM, t = P.br_t * MM;
    switch (k) {
      case 'конфирмат': { const q = D.shape.confirmat.map(([a, r], i) => [i ? a : -0.4, r]); return near ? turned(q, 14) : turned(plain(q)); }
      case 'полкодержатель': return join([rod(P.pin_d / 2, -P.pin_out, P.pin_head_t + 7.5, 14), rod(P.pin_head / 2 - 0.5, P.pin_head_t - 1, P.pin_head_t, 14)]);          // the collar lies in its pocket
      case 'уголок для полок': case 'уголок к стене':                              // corner at the origin, legs along X and Y
        return join([new THREE.BoxGeometry(l, t, w).translate(l / 2, t / 2, 0), new THREE.BoxGeometry(t, l, w).translate(t / 2, l / 2, 0)]);
      case 'саморез': case 'rodscr': return screw(P.scr_L, P.scr_d / 2, 3.4);
      case 'дюбель': return join([screw(P.br_an_scr_L, P.br_an_scr_d / 2, 5.7), rod(P.br_an_d / 2, 0, P.br_an_L)]);
      case 'дюбель Б-01': return join([screw(P.an_L + 3, 2.6, 5.6), rod(P.an_d / 2, 0, P.an_L)]);
      case 'trackdow': return screw(P.tr_an_L, P.tr_an_d / 2, 5);
      case 'cap': case 'capb': return join([new THREE.CylinderGeometry(6.4 * MM, 6.4 * MM, 1.6 * MM, 20).rotateZ(Math.PI / 2).translate(-0.9 * MM, 0, 0)]);
      case 'stop': case 'stopu': return new THREE.BoxGeometry(22 * MM, 6 * MM, 7 * MM);
      case 'dset': case 'dmid': return screw(P.as_L, P.as_d / 2, P.as_head / 2);
      case 'dadj': return screw(P.roll_body[0] * 0.35, P.as_d / 2, P.as_head / 2);
      // rollers are symbols: the maker gives no drawing of them. X towards the middle of the door, Y up
      case 'dlow': { const [l, w, h] = P.roll_body.map(v => v * MM); return join([new THREE.BoxGeometry(l, h, w).translate(l / 2, h / 2, 0), wheel(13, 5).translate(l - 14 * MM, -1 * MM, 0), new THREE.CylinderGeometry(w * 0.4, w * 0.4, 7 * MM, 10).translate(l * 0.4, h + 3 * MM, 0)]); }
      case 'dup': return join([new THREE.BoxGeometry(24 * MM, 3 * MM, 12 * MM).translate(0, 1.5 * MM, 0), ...[-1, 1].map(s => new THREE.BoxGeometry(2 * MM, 18 * MM, 2.4 * MM).translate(-3 * MM, -9 * MM, s * 4.4 * MM)), wheel(8, 5).translate(6 * MM, 11 * MM, 0), new THREE.BoxGeometry(6 * MM, 9 * MM, 6 * MM).translate(6 * MM, 7 * MM, 0)]);
      case 'clip': return new THREE.BoxGeometry(6 * MM, 6 * MM, 18 * MM);
    }
  }
  const looks = { zinc: { color: '#aeb4b8', roughness: 0.32, metalness: 0.7 }, pin: { color: '#c8cdd0', roughness: 0.3, metalness: 0.7 }, cap: { color: '#ffffff', roughness: 0.5 }, stop: { color: '#3a4146', roughness: 0.6 } };
  const lookOf = { 'полкодержатель': 'pin', dlow: 'stop', dup: 'stop', cap: 'cap', capb: 'cap', stop: 'stop', stopu: 'stop' };
  const list = D.fast.map((f, i) => ({ ...f, i, at: V3(f.p), dir: V3(f.d).normalize(), out: 0, on: 1, tint: 0, big: 1, was: {} }));
  const m4 = new THREE.Matrix4(), pos = new THREE.Vector3(), one = new THREE.Vector3(), zero = new THREE.Vector3();
  function build() {
    const groups = {};
    let detail = null;
    for (const f of list) {
      const geo = kinds[f.kind] ||= geometry(f.kind), look = lookOf[f.kind] || 'zinc', dark = f.kind.startsWith('уголок');      // only brackets throw a shadow anyone could see
      const twice = f.kind === 'конфирмат', near = twice ? detail ||= geometry(f.kind, true) : geo;
      (groups[look + dark + twice] ||= { look: { envMapIntensity: 2.2, ...looks[look] }, dark, twice, list: [] }).list.push({ geo, near, f });
      f.q = f.d1 ? new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(V3(f.d1).normalize(), V3(f.d2).normalize(), V3(f.d1).normalize().cross(V3(f.d2).normalize())))
        : new THREE.Quaternion().setFromUnitVectors(X, f.dir);
      f.carrier = items.get((f.of || f.hosts)[0]) || null;
      f.dark = dark;
    }
    return Object.values(groups);
  }
  /* where the fastener is now: carried by its part, drawn out along its own axis */
  function where(f, v = pos) { v.copy(f.at).addScaledVector(f.dir, -f.out); return !f.carrier ? v : f.leaf ? carry(f.carrier, v) : v.add(f.carrier.off); }
  /* its middle, for the ring around it */
  function centre(f) { const g = kinds[f.kind]; g.boundingBox || g.computeBoundingBox(); return g.boundingBox.getCenter(new THREE.Vector3()).applyQuaternion(f.q).add(where(f, new THREE.Vector3())); }
  const turned2 = new THREE.Quaternion();
  /* writes what has changed; true: shadows have to be drawn again */
  function update() {
    const hot = S.focus === null ? null : list[S.focus].kind;                   // close up it is seen through the panels
    let shade = false;
    for (const f of list) {
      const on = f.on * f.big, c = f.carrier ? f.carrier.off : zero, z = f.was, h = f.kind === hot ? 1 : 0, r = f.leaf ? f.carrier.grp.quaternion : null;      // rollers lean together with their door
      if (z.on === on && z.tint === f.tint && z.hot === h && (!on || (z.out === f.out && z.x === c.x && z.y === c.y && z.z === c.z && (!r || (z.a === r.x && z.b === r.z))))) continue;
      z.on = on; z.tint = f.tint; z.hot = h; z.out = f.out; z.x = c.x; z.y = c.y; z.z = c.z; if (r) { z.a = r.x; z.b = r.z; }
      Batch.put(f.bone, m4.compose(where(f), r ? turned2.multiplyQuaternions(r, f.q) : f.q, one.setScalar(on || 1)).elements, f.tint, on ? 1 : 0, h);
      if (f.dark) shade = true;
    }
    return shade;
  }
  return { list, build, update, where, centre };
})();
