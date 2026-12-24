/* Renderer, light, room and camera. Draws only when something changes, and a frame is always drawn the same way, whether the
   camera moves or stands: the light never changes and nothing settles afterwards. Shadows belong to the parts, so they are
   drawn again only when a part has moved. On an ordinary computer screen every pixel is sampled four times, so that thin
   edges do not break up and shimmer in a turn; on a phone, where that would take four times as long as the wardrobe itself
   and pixels are tiny, edges are smoothed on the way to the screen. */
const Stage = (() => {
  const canvas = $('#view');
  let gl = null;
  try {
    gl = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, powerPreference: 'high-performance' });
  } catch { document.body.classList.add('no3d'); }
  const scene = new THREE.Scene();
  // the edge of a shadow is blurred the same way everywhere: the library turns the pattern from pixel to pixel of the screen, and edges crawl when the camera moves
  THREE.ShaderChunk.shadowmap_pars_fragment = THREE.ShaderChunk.shadowmap_pars_fragment.replaceAll('interleavedGradientNoise( gl_FragCoord.xy ) * PI2', '0.6');
  const camera = new THREE.PerspectiveCamera(26, 1, 0.1, 100);
  const W = P.W * MM, H = P.H * MM, DP = P.D * MM;
  const mid = new THREE.Vector3(W / 2, H / 2, DP / 2);

  // ---- light: a lamp in front, above and to the right, which throws the shadows; soft light from the left without any
  const hemi = new THREE.HemisphereLight(0xffffff, 0xb9bfbd, 1.15);
  const key = new THREE.DirectionalLight(0xfffaf2, 1.75), sky = new THREE.DirectionalLight(0xf2f7ff, 0.92);
  for (const [l, ...dir] of [[key, 0.55, 0.78, 1], [sky, -0.35, 0.55, 1]]) {
    l.target.position.copy(mid);
    l.position.copy(mid).addScaledVector(new THREE.Vector3(...dir).normalize(), 7);
    scene.add(l, l.target);
  }
  key.castShadow = true; key.shadow.autoUpdate = false;
  key.shadow.mapSize.set(2048, 2048);
  Object.assign(key.shadow.camera, { left: -2.9, right: 2.9, top: 2.5, bottom: -2.5, near: 0.5, far: 14 });
  key.shadow.bias = -0.0005; key.shadow.normalBias = 0.006;
  scene.add(hemi);

  // ---- room: planes that fade out and are seen only from their front side
  const room = new THREE.Group();
  scene.add(room);
  const roomMats = [];
  function plane(origin, u, v, nu, nv, alpha, color, laser) {
    const pos = [], col = [], nor = [], idx = [], c = new THREE.Color(color), n = u.clone().cross(v).normalize();
    for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) {
      const q = origin.clone().addScaledVector(u, i / nu).addScaledVector(v, j / nv);
      pos.push(q.x, q.y, q.z); nor.push(n.x, n.y, n.z); col.push(c.r, c.g, c.b, alpha(q));
      if (i < nu && j < nv) { const a = j * (nu + 1) + i, b = a + nu + 1; idx.push(a, a + 1, b + 1, a, b + 1, b); }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
    g.setAttribute('color', new THREE.Float32BufferAttribute(col, 4));
    g.setIndex(idx);
    const flat = laser === 'flat';
    const m = new THREE[flat ? 'MeshBasicMaterial' : 'MeshStandardMaterial']({ vertexColors: true, transparent: true, polygonOffset: true, polygonOffsetFactor: 2, polygonOffsetUnits: 2, ...(flat ? {} : { roughness: 0.95, metalness: 0 }) });
    if (laser === true) Look.patch(m);
    roomMats.push(m);
    const mesh = new THREE.Mesh(g, m);
    mesh.receiveShadow = true;
    mesh.renderOrder = -1;
    room.add(mesh);
    return mesh;
  }
  const fade = (d, a, b) => 1 - ease(clamp((d - a) / (b - a)));
  function buildRoom() {
    const X = v => new THREE.Vector3(v, 0, 0), Y = v => new THREE.Vector3(0, v, 0), Z = v => new THREE.Vector3(0, 0, v);
    const front = 2.3, side = 1.5;
    plane(new THREE.Vector3(0, 0, front), X(W + side), Z(-front), 30, 26, q => fade(q.x, W + 0.15, W + side) * fade(q.z, DP + 0.25, front), '#c3c9c6');
    plane(new THREE.Vector3(0, 0, 0), X(W + side), Y(H), 30, 2, q => fade(q.x, W + 0.15, W + side), '#d5dad7', true);
    plane(new THREE.Vector3(0, 0, front), Z(-front), Y(H), 26, 2, q => fade(q.z, DP + 0.1, front * 0.8), '#b4bab8', true);
    plane(new THREE.Vector3(0, H, 0), X(W + side), Z(front), 30, 26, q => fade(q.x, W + 0.15, W + side) * fade(q.z, DP + 0.1, front * 0.8), '#c4cbc9', 'flat');
  }

  // ---- picture: drawn aside, then brought to the screen with smooth edges
  // a slow device draws moving frames with fewer pixels, the still picture is always full size; the first step down on a computer gives up the four samples instead
  const LEVELS = { phone: [1, 0.75, 0.56], computer: [1, 1, 0.75] }, SIZES = 3;
  let live = [], show, quadCam, quadScene;
  if (gl) {
    gl.setClearColor(COLOR.plaster, 1);
    gl.shadowMap.enabled = true;
    gl.shadowMap.type = THREE.PCFShadowMap;
    const pm = new THREE.PMREMGenerator(gl);
    scene.environment = pm.fromScene(new THREE.RoomEnvironment(), 0.04).texture;
    scene.environmentIntensity = 0.32;
    pm.dispose();
    const type = gl.extensions.has('EXT_color_buffer_float') || gl.extensions.has('EXT_color_buffer_half_float') ? THREE.HalfFloatType : THREE.UnsignedByteType;
    live = Array.from({ length: SIZES }, () => new THREE.WebGLRenderTarget(4, 4, { type, magFilter: THREE.LinearFilter, minFilter: THREE.LinearFilter }));
    gl.debug.checkShaderErrors = false;                                         // asking for the compiler's log stops the page until it has finished
    show = new THREE.ShaderMaterial({ uniforms: { a: { value: null }, px: { value: new THREE.Vector2() } }, depthTest: false, depthWrite: false, blending: THREE.NoBlending, toneMapped: false,
      vertexShader: 'varying vec2 u; void main(){ u = uv; gl_Position = vec4(position.xy, 0., 1.); }',
      fragmentShader: `varying vec2 u; uniform sampler2D a; uniform vec2 px;
        float hash(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
        vec3 tone(vec3 c){
          float m = max(c.r, max(c.g, c.b)), s = 0.78;
          if (m > s) c *= (1. - (1. - s) * (1. - s) / (m + 1. - 2. * s)) / m;
          return mix(c * 12.92, 1.055 * pow(max(c, 0.0), vec3(1. / 2.4)) - 0.055, step(0.0031308, c));
        }
        vec3 at(vec2 p){ return texture2D(a, p).rgb; }
        float luma(vec3 c){ return sqrt(dot(c, vec3(0.299, 0.587, 0.114))); }              // close enough to what the eye sees, and cheap
        vec3 smoothed(){                                                          // FXAA
          vec3 c = at(u);
          float m = luma(c), nw = luma(at(u - px)), se = luma(at(u + px)), ne = luma(at(u + vec2(px.x, -px.y))), sw = luma(at(u + vec2(-px.x, px.y)));
          float lo = min(m, min(min(nw, ne), min(sw, se))), hi = max(m, max(max(nw, ne), max(sw, se)));
          if (hi - lo < max(0.03, hi * 0.06)) return c;
          vec2 d = vec2(sw + se - nw - ne, nw + sw - ne - se);
          d = clamp(d / (min(abs(d.x), abs(d.y)) + max((nw + ne + sw + se) * 0.03125, 0.0078125)), -8., 8.) * px;
          vec3 near = 0.5 * (at(u - d / 6.) + at(u + d / 6.)), far = near * 0.5 + 0.25 * (at(u - d * 0.5) + at(u + d * 0.5));
          float f = luma(far);
          return f < lo || f > hi ? near : far;
        }
        void main(){
          gl_FragColor = vec4(tone(smoothed()) + (hash(gl_FragCoord.xy) - 0.5) / 255., 1.);
        }` });
    quadCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), show);
    quad.frustumCulled = false;
    quadScene = new THREE.Scene();
    quadScene.add(quad);
  }
  function paint(target) {
    gl.setRenderTarget(target); gl.render(scene, camera);
    show.uniforms.a.value = target.texture; show.uniforms.px.value.set(...(target.samples ? [0, 0] : [1 / target.width, 1 / target.height]));      // zero: nothing left to smooth
    gl.setRenderTarget(null); gl.render(quadScene, quadCam);
  }

  // ---- camera: target, azimuth (0 = front, + = from the right), elevation, visible height, lens
  const cam = { t: mid.clone(), th: 32 * RAD, el: 18 * RAD, size: 3.6, fov: 26 };
  const LENS = 26, FLAT = 1.2;
  let vw = 2, vh = 2, free = { l: 0, t: 0, r: 0, b: 0 };
  const cx = () => (free.l + vw - free.r) / 2, cy = () => (free.t + vh - free.b) / 2;
  const axes = (th, el) => ({
    dir: new THREE.Vector3(Math.sin(th) * Math.cos(el), Math.sin(el), Math.cos(th) * Math.cos(el)),
    up: new THREE.Vector3(-Math.sin(th) * Math.sin(el), Math.cos(el), -Math.cos(th) * Math.sin(el)),
    right: new THREE.Vector3(Math.cos(th), 0, -Math.sin(th)) });
  const eye = new THREE.Matrix4();
  function place() {
    const a = axes(cam.th, cam.el), dist = cam.size / 2 / Math.tan(cam.fov * RAD / 2);
    camera.fov = cam.fov; camera.aspect = vw / vh;
    camera.near = Math.max(0.03, dist - 6.5); camera.far = dist + 8;
    camera.up.copy(a.up);
    camera.position.copy(cam.t).addScaledVector(a.dir, dist);
    camera.lookAt(cam.t);
    camera.setViewOffset(vw, vh, vw / 2 - cx(), vh / 2 - cy(), vw, vh);
    camera.updateMatrixWorld();
    eye.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
  }
  /* point of the room -> pixel of the screen, and depth */
  function project(v) {
    const e = eye.elements, { x, y, z } = v, w = e[3] * x + e[7] * y + e[11] * z + e[15];
    return [((e[0] * x + e[4] * y + e[8] * z + e[12]) / w + 1) / 2 * vw, (1 - (e[1] * x + e[5] * y + e[9] * z + e[13]) / w) / 2 * vh, (e[2] * x + e[6] * y + e[10] * z + e[14]) / w];
  }
  /* smallest view that holds all points inside the part of the screen not covered by panels */
  function fit(points, th, el, fov = LENS, pad = 0.1) {
    const a = axes(th, el), fw = Math.max(80, vw - free.l - free.r), fh = Math.max(80, vh - free.t - free.b), tan = Math.tan(fov * RAD / 2), c = points.length;
    const tv = tan * fh / vh * (1 - pad), tu = tan * fw / vh * (1 - pad), q = new Float64Array(c * 3);
    let x = 0, y = 0, z = 0, dist = 1;                                          // the target, counted along the camera's own axes
    points.forEach((p, i) => { x += q[i * 3] = p.dot(a.right); y += q[i * 3 + 1] = p.dot(a.up); z += q[i * 3 + 2] = p.dot(a.dir); });
    x /= c; y /= c; z /= c;
    for (let k = 0; k < 8; k++) {
      let l = 0, r = 0, d = 0, u = 0;
      for (let i = 0; i < q.length; i += 3) {
        const px = (q[i] - x) / tu, py = (q[i + 1] - y) / tv, pz = q[i + 2] - z;
        r = Math.max(r, pz + px); l = Math.max(l, pz - px); u = Math.max(u, pz + py); d = Math.max(d, pz - py);
      }
      x += (r - l) / 2 * tu; y += (u - d) / 2 * tv;
      dist = Math.max((r + l) / 2, (u + d) / 2, 0.05);
    }
    return { t: a.right.multiplyScalar(x).addScaledVector(a.up, y).addScaledVector(a.dir, z), th, el, fov, size: 2 * dist * tan };
  }
  let fly = null;
  function go(to, ms = 750) {
    let d = (to.th - cam.th) % (2 * Math.PI);
    if (d > Math.PI) d -= 2 * Math.PI; if (d < -Math.PI) d += 2 * Math.PI;
    fly = { from: { ...cam, t: cam.t.clone() }, to: { ...to, th: cam.th + d }, at: 0, ms: calm ? 1 : ms };
    spin.x = spin.y = 0;
    look();
  }
  /* the same, but for a target that keeps changing under the finger: the camera runs after it */
  function follow(to) { go(to); if (!calm) fly.after = true; }
  const spin = { x: 0, y: 0 };
  function moveCamera(dt) {
    if (fly && fly.after) {
      const b = fly.to, k = 1 - Math.exp(-dt / 110);
      cam.t.lerp(b.t, k); cam.th = lerp(cam.th, b.th, k); cam.el = lerp(cam.el, b.el, k); cam.size *= Math.pow(b.size / cam.size, k); cam.fov *= Math.pow(b.fov / cam.fov, k);
      if (cam.t.distanceTo(b.t) + Math.abs(cam.th - b.th) + Math.abs(cam.el - b.el) + Math.abs(cam.size / b.size - 1) + Math.abs(cam.fov / b.fov - 1) < 0.001) { cam.t.copy(b.t); cam.th = b.th; cam.el = b.el; cam.size = b.size; cam.fov = b.fov; fly = null; }
      return true;
    }
    if (fly) {
      fly.at += dt;
      const k = ease(clamp(fly.at / fly.ms)), a = fly.from, b = fly.to;
      cam.t.lerpVectors(a.t, b.t, k);
      cam.th = lerp(a.th, b.th, k); cam.el = lerp(a.el, b.el, k);
      cam.size = Math.exp(lerp(Math.log(a.size), Math.log(b.size), k));
      cam.fov = Math.exp(lerp(Math.log(a.fov), Math.log(b.fov), k));
      if (fly.at >= fly.ms) fly = null;
      return true;
    }
    if (Math.abs(spin.x) + Math.abs(spin.y) > 0.00002) {
      turn(spin.x * dt, spin.y * dt);
      const f = Math.exp(-dt / 160); spin.x *= f; spin.y *= f;
      return true;
    }
    return false;
  }
  function turn(dx, dy) { cam.th -= dx; cam.el = clamp(cam.el + dy, -80 * RAD, 90 * RAD); if (cam.fov < LENS) cam.fov = Math.min(LENS, cam.fov * 1.25); }
  function pan(dx, dy) {
    const a = axes(cam.th, cam.el), k = cam.size / vh;
    cam.t.addScaledVector(a.right, -dx * k).addScaledVector(a.up, dy * k);
    cam.t.x = clamp(cam.t.x, -1, W + 1); cam.t.y = clamp(cam.t.y, -0.6, H + 0.6); cam.t.z = clamp(cam.t.z, -0.8, 2.4);
  }
  function zoom(f, px = cx(), py = cy()) {
    const s = clamp(cam.size * f, 0.1, 11), k = 1 - s / cam.size;
    pan(-(px - cx()) * k, -(py - cy()) * k);
    cam.size = s;
  }

  // ---- drawing
  const tickers = [], held = new Set();
  let after = () => {}, ready = !gl, want = false, asleep = true, worked = false, last = 0, due = true, stale = true, moved = false;
  function wake() { if (!want) { want = true; requestAnimationFrame(frame); } }
  function look() { due = true; wake(); }                                       // the camera has moved
  function touch() { stale = true; look(); }                                    // something in the picture has changed
  function shade() { key.shadow.needsUpdate = true; }                           // something that throws a shadow has moved

  /* how many pixels a moving frame gets: fewer when frames keep coming late, all of them again if that did not help */
  let level = 0, late = [], before = 0, settled = false, skip = 0;
  const middle = n => [...late.slice(-n)].sort((a, b) => a - b)[n >> 1];        // the middle one: a single long frame is not a slow phone
  function pace(ms) {
    if (settled || skip-- > 0) return;
    late.push(ms);
    const n = late.length, crawl = n >= 4 && middle(4) > 60;
    if (n < 14 && !crawl) return;
    const now = middle(crawl ? 4 : 12);
    if (before && now > before * 0.88) { level = 0; settled = true; return; }
    if (now > 23 && level < SIZES - 1) { before = now; level = crawl ? SIZES - 1 : level + 1; late = []; skip = 3; return; }      // the first frames after a change still wait for the old ones
    before = 0;
    if (n > 60) late = late.slice(-14);
  }
  function frame(now) {
    want = false;
    if (!ready) return;
    const gap = asleep ? 16.7 : now - last || 16.7, dt = Math.min(50, gap);       // the first frame after a rest starts from the beginning, however long the rest was
    last = now;
    let moving = moveCamera(dt), changed = stale;
    stale = false;
    for (const f of tickers) if (f(dt, changed)) changed = moving = true;
    const busy = moving || held.size > 0;
    if (moving || changed || (moved && !busy)) due = true;                      // one more frame after everything has stopped: sizes and handles come back
    if (worked && busy && !asleep) pace(gap);                                   // how long the last drawn frame kept the next one waiting
    worked = busy && due;
    if (due) {
      place(); after();
      if (gl) paint(live[busy ? level : 0]);
      due = false; moved = busy;
    }
    asleep = !busy;
    if (busy) wake();                                                           // under a finger the loop keeps running, but draws only when something has changed
  }
  /* fingers on the screen */
  const press = e => { if (e.isPrimary) held.clear(); held.add(e.pointerId); }, lift = e => { if (held.delete(e.pointerId)) wake(); };
  addEventListener('pointerdown', press, { capture: true, passive: true });
  for (const t of ['pointerup', 'pointercancel']) addEventListener(t, lift, { capture: true, passive: true });
  for (const t of ['blur', 'contextmenu']) addEventListener(t, () => { if (held.size) { held.clear(); wake(); } });      // the system took the finger over

  /* Everything that can ever be drawn is drawn once before the first picture, so that no step has to wait for a shader.
     all(true) puts it into the scene, all(false) takes it out again. */
  async function open(all) {
    if (gl) {
      all(true); place(); shade();
      gl.setRenderTarget(live[0]);                                              // shaders for a picture drawn aside differ from those for the screen
      if (gl.extensions.has('KHR_parallel_shader_compile')) await gl.compileAsync(scene, camera).catch(() => {});      // otherwise they are compiled by the frame below
      place(); live.forEach(paint);
      all(false); shade();
    }
    ready = true; touch();
  }
  function resize() {
    vw = innerWidth; vh = innerHeight;
    if (gl) {
      // four samples a pixel cost 8 ms at 1920 × 1080 on a graphics chip without its own memory; larger screens get none, and never more than four million pixels
      const dpr = devicePixelRatio || 1, most = Math.sqrt(4.2e6 / (vw * vh)), four = dpr < 2 && vw * vh * dpr * dpr < 2.6e6;
      const fine = four ? dpr : Math.min(2, Math.max(0.75, most)), k = LEVELS[four ? 'computer' : 'phone'];
      gl.setPixelRatio(Math.min(dpr, 2, Math.max(1, most))); gl.setSize(vw, vh, false);
      live.forEach((t, i) => {
        const n = four && !i ? 4 : 0;
        if (t.samples !== n) { t.dispose(); t.samples = n; }
        t.setSize(Math.round(vw * fine * k[i]), Math.round(vh * fine * k[i]));
      });
      level = before = skip = 0; late = []; settled = false;
    }
    look();
  }
  canvas.addEventListener('webglcontextlost', e => e.preventDefault());
  canvas.addEventListener('webglcontextrestored', () => { shade(); touch(); });
  return {
    scene, camera, cam, room, roomMats, canvas, LENS, FLAT, tickers, buildRoom, fit, go, follow, look, touch, shade, turn, pan, zoom, spin, resize, place, project, open,
    get ok() { return !!gl; }, get vw() { return vw; }, get vh() { return vh; }, get free() { return free; }, get flying() { return !!fly; }, get gl() { return gl; }, get level() { return level; },
    setFree(f) { free = f; look(); }, onDraw(f) { after = f; }, stop() { fly = null; spin.x = spin.y = 0; },
    get resting() { return ready && !moved && !due; },
  };
})();
