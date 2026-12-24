/* All parts of the wardrobe in a few draw calls. The triangles of every part are joined into one mesh per material; where a
   part or a fastener stands, whether it is shown, how blue it is and how strong its edges are lives in a small table (a
   texture), one row for each, read by the vertex shader. Moving a door rewrites a few rows. Parts that are fading in or
   out are drawn by a second pass as a fine changing grain, which needs no sorting. Only the panels around a fastener shown
   close up, which stay half transparent, are drawn as meshes of their own. */
const Batch = (() => {
  const COLS = 4;                                                               // three rows of the matrix, then [blue, how much is shown, edges (fastener: seen through panels), holes]
  const FULL = 0.985, NONE = 0.015, DARK = 0.6;                                 // drawn whole above, not at all below; throws a shadow from here on
  let data = null, tex = null, dirty = false, moved = false, fading = 0;
  const grain = { value: 0 }, fades = [], detailed = [];
  const table = { value: null }, meshes = [];
  const READ = 'attribute float bone; uniform highp sampler2D uBones;\n';
  const FETCH = `void main() {
    int bi = int(bone + 0.5);
    vec4 b0 = texelFetch(uBones, ivec2(0, bi), 0), b1 = texelFetch(uBones, ivec2(1, bi), 0), b2 = texelFetch(uBones, ivec2(2, bi), 0), b3 = texelFetch(uBones, ivec2(3, bi), 0);`;
  /* hidden: what sends the corner of a triangle off the screen, so that nothing of it is drawn */
  const place = (s, hidden) => {
    s.uniforms.uBones = table;
    s.vertexShader = READ + s.vertexShader.replace('void main() {', FETCH)
      .replace('#include <beginnormal_vertex>', 'vec3 objectNormal = vec3(dot(b0.xyz, normal), dot(b1.xyz, normal), dot(b2.xyz, normal));')
      .replace('#include <begin_vertex>', 'vec4 bp = vec4(position, 1.); vec3 transformed = vec3(dot(b0, bp), dot(b1, bp), dot(b2, bp));')
      .replace('#include <project_vertex>', `#include <project_vertex>\n if (${hidden}) gl_Position = vec4(2., 2., 2., 1.);`);
  };
  function material(kind, fade) {
    const m = Look.make[kind](), was = m.onBeforeCompile;
    m.onBeforeCompile = s => {
      was(s); place(s, fade ? `b3.y <= ${NONE} || b3.y > ${FULL}` : `b3.y <= ${FULL}`);
      s.vertexShader = 'varying float vBlue, vFill;\n' + s.vertexShader.replace('vec4 bp =', 'vBlue = b3.x; vFill = b3.y; vec4 bp =');
      s.fragmentShader = 'varying float vBlue, vFill;\n' + s.fragmentShader.replace('uTint.rgb, uTint.a)', 'uTint.rgb, vBlue)');
      if (fade) {
        s.uniforms.uGrain = grain;
        s.fragmentShader = 'uniform float uGrain;\n' + s.fragmentShader.replace('void main() {', 'void main() {\n if (fract(52.9829189 * fract(dot(gl_FragCoord.xy + uGrain, vec2(0.06711056, 0.00583715)))) >= vFill) discard;');
      }
    };
    m.customProgramCacheKey = () => fade ? 'joined fading' : 'joined';
    const c = new THREE.Color(COLOR.tape); m.userData.tint.value.set(c.r, c.g, c.b, 0);
    return m;
  }
  function fastener(look) {
    const m = new THREE.MeshStandardMaterial(look), blue = { value: new THREE.Color(COLOR.tape).multiplyScalar(1.5) };
    m.onBeforeCompile = s => {
      place(s, 'b3.y < 0.5'); s.uniforms.uBlue = blue;
      s.vertexShader = 'varying float vBlue;\n' + s.vertexShader.replace('vec4 bp =', 'vBlue = b3.x; vec4 bp =').replace('if (b3.y', 'if (b3.z > 0.5) gl_Position.z = gl_Position.z * 0.02 - gl_Position.w * 0.97;\n if (b3.y');
      s.fragmentShader = 'varying float vBlue; uniform vec3 uBlue;\n' + s.fragmentShader.replace('#include <color_fragment>', '#include <color_fragment>\n diffuseColor.rgb *= mix(vec3(1.), uBlue, vBlue);');
    };
    m.customProgramCacheKey = () => 'joined fasteners';
    return m;
  }
  /* joins [{ geo, at, bone }]; at: shift inside the part */
  function join(list, attrs) {
    const n = list.reduce((s, q) => s + q.geo.attributes.position.count, 0), out = new THREE.BufferGeometry(), bone = new Float32Array(n), idx = [];
    const size = { position: 3, normal: 3, uv: 2, color: 3 }, arr = Object.fromEntries(attrs.map(k => [k, new Float32Array(n * size[k])]));
    let o = 0;
    for (const { geo, at, bone: b } of list) {
      const c = geo.attributes.position.count;
      for (const k of attrs) if (geo.attributes[k]) arr[k].set(geo.attributes[k].array.subarray(0, c * size[k]), o * size[k]);
      if (at) for (let i = o; i < o + c; i++) { arr.position[i * 3] += at.x; arr.position[i * 3 + 1] += at.y; arr.position[i * 3 + 2] += at.z; }
      bone.fill(b, o, o + c);
      if (geo.index) for (const i of geo.index.array) idx.push(i + o); else for (let i = 0; i < c; i++) idx.push(i + o);
      o += c;
    }
    for (const k of attrs) out.setAttribute(k, new THREE.BufferAttribute(arr[k], size[k]));
    out.setAttribute('bone', new THREE.BufferAttribute(bone, 1));
    out.setIndex(new THREE.BufferAttribute(n > 65535 ? new Uint32Array(idx) : new Uint16Array(idx), 1));
    return out;
  }
  /* doors first: what they hide is then skipped by the graphics card before it is coloured */
  const ORDER = ['wood', 'alu', 'roller', 'kromka', 'board', 'hdf'];
  function build(fast) {
    let n = 0;
    const kinds = {}, lines = [], holes = [];
    for (const it of items.values()) {
      it.bone = n++; if (it.slide) it.bone2 = n++;
      for (const q of it.solid) (kinds[q.kind] ||= []).push({ geo: q.geo, at: q.at, bone: q.slide ? it.bone2 : it.bone });
      for (const q of it.edges) lines.push({ geo: q.geo, at: q.at, bone: it.bone });
      if (it.holes) holes.push({ geo: it.holes, bone: it.bone });
    }
    for (const f of Fast.list) f.bone = n++;
    data = new Float32Array(n * COLS * 4);
    tex = table.value = new THREE.DataTexture(data, COLS, n, THREE.RGBAFormat, THREE.FloatType);
    tex.minFilter = tex.magFilter = THREE.NearestFilter; tex.needsUpdate = true;
    const depth = new THREE.MeshDepthMaterial();
    depth.onBeforeCompile = s => place(s, `b3.y < ${DARK}`); depth.customProgramCacheKey = () => 'joined shadow';
    const add = (o, order) => { o.frustumCulled = false; o.matrixAutoUpdate = false; o.renderOrder = order; Stage.scene.add(o); meshes.push(o); return o; };
    for (const k of Object.keys(kinds)) {
      const m = add(new THREE.Mesh(join(kinds[k], ['position', 'normal', 'uv']), material(k)), ORDER.indexOf(k) * 0.01);
      m.castShadow = m.receiveShadow = true; m.customDepthMaterial = depth; m.userData.kind = k;
      const f = add(new THREE.Mesh(m.geometry, material(k, true)), m.renderOrder);
      f.receiveShadow = true; f.userData.kind = 'fade'; fades.push(f);
    }
    for (const q of fast) {
      const mat = fastener(q.look), one = k => {
        const m = add(new THREE.Mesh(join(q.list.map(o => ({ geo: o[k], bone: o.f.bone })), ['position', 'normal']), mat), 0.1);
        m.receiveShadow = true; m.castShadow = q.dark; m.customDepthMaterial = depth; m.userData.kind = 'fast';
        return m;
      };
      const far = one('geo');
      if (q.twice) detailed.push([far, one('near')]);
    }
    const hm = holeMat.clone();
    hm.onBeforeCompile = s => place(s, 'b3.w < 0.5'); hm.customProgramCacheKey = () => 'joined holes';
    add(new THREE.Mesh(join(holes, ['position', 'color']), hm), 0).userData.kind = 'holes';
    const lm = new THREE.LineBasicMaterial({ color: '#2b343a', transparent: true });
    lm.onBeforeCompile = s => {
      place(s, 'b3.z < 0.01');
      s.vertexShader = 'varying float vEdge;\n' + s.vertexShader.replace('vec4 bp =', 'vEdge = b3.z; vec4 bp =');
      s.fragmentShader = 'varying float vEdge;\n' + s.fragmentShader.replace('#include <color_fragment>', '#include <color_fragment>\n diffuseColor.a *= vEdge;');
    };
    lm.customProgramCacheKey = () => 'joined lines';
    add(new THREE.LineSegments(join(lines, ['position']), lm), 2).userData.kind = 'lines';
  }
  const m4 = new THREE.Matrix4(), one = new THREE.Vector3(1, 1, 1);
  function row(b, pos, quat, dz, tint, fill, edge, hole) {
    const e = m4.compose(pos, quat, one).elements, o = b * COLS * 4, d = data;
    let x = e[12], y = e[13], z = e[14];
    if (dz) { x += e[8] * dz; y += e[9] * dz; z += e[10] * dz; }
    // Float32Array rounds: compare with the rounded value, or every row would look changed
    const f = Math.fround;
    if (d[o + 3] !== f(x) || d[o + 7] !== f(y) || d[o + 11] !== f(z) || d[o + 1] !== f(e[4]) || d[o + 6] !== f(e[9]) || d[o] !== f(e[0]) || (d[o + 13] >= DARK) !== (fill >= DARK)) {
      d[o] = e[0]; d[o + 1] = e[4]; d[o + 2] = e[8]; d[o + 3] = x; d[o + 4] = e[1]; d[o + 5] = e[5]; d[o + 6] = e[9]; d[o + 7] = y; d[o + 8] = e[2]; d[o + 9] = e[6]; d[o + 10] = e[10]; d[o + 11] = z;
      dirty = moved = true;
    }
    if (d[o + 12] !== f(tint) || d[o + 13] !== f(fill) || d[o + 14] !== f(edge) || d[o + 15] !== hole) { d[o + 12] = tint; d[o + 13] = fill; d[o + 14] = edge; d[o + 15] = hole; dirty = true; }
    if (fill > NONE && fill <= FULL) fading++;
  }
  /* writes one part and remembers whether anything really moved */
  function set(it, fill, hole) {
    row(it.bone, it.grp.position, it.grp.quaternion, 0, it.tint, fill, it.edge, hole);
    if (it.slide) row(it.bone2, it.grp.position, it.grp.quaternion, it.slide.position.z, it.tint, fill, it.edge, 0);
  }
  /* writes one fastener */
  function put(b, e, tint, on, hot) {
    const o = b * COLS * 4;
    for (let r = 0; r < 3; r++) for (let c = 0; c < 4; c++) data[o + r * 4 + c] = e[c * 4 + r];
    data[o + 12] = tint; data[o + 13] = on; data[o + 14] = hot; dirty = true;
  }
  /* threads on the screws only when they can be seen */
  function detail(on) { for (const [far, near] of detailed) if (near.visible !== on || far.visible === on) { near.visible = on; far.visible = !on; } }
  /* sends the table to the graphics card if it changed; true when shadows have to be drawn again */
  function sync() {
    if (dirty) { tex.needsUpdate = true; dirty = false; }
    const m = moved, v = fading > 0;
    if (fades[0].visible !== v) for (const f of fades) f.visible = v;
    grain.value = (grain.value + 5.588238) % 64;
    moved = false; fading = 0;
    return m;
  }
  return { build, set, put, sync, detail, meshes, fades, FULL, NONE, DARK, get data() { return data; }, COLS };
})();
