/* Browser half of verify3d.py: opens the page with the network off, does one job, prints what it saw as JSON.
   node verify3d.cjs JOB FILE SHOTS   (the module «playwright» is looked up through NODE_PATH) */
const pw = require('playwright'), path = require('path');
const [job, file, shots] = process.argv.slice(2);
const SIZE = { phone: { width: 390, height: 844 }, small: { width: 360, height: 640 }, land: { width: 844, height: 390 }, desk: { width: 1280, height: 800 }, tablet: { width: 820, height: 1180 } };
const born = Date.now(), out = { job, console: [], requests: [], checks: [], data: {}, shots: [] };
const check = (name, ok, got = '') => out.checks.push([name, !!ok, typeof got === 'string' ? got : JSON.stringify(got)]);

async function open(engine, size, { speed = 1, hash = '', calm = false, init = null } = {}) {
  const opt = engine === 'chromium' ? { args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] } : {};
  const touch = size !== 'desk', b = await pw[engine].launch(opt);
  const c = await b.newContext({ viewport: SIZE[size], deviceScaleFactor: touch ? 2 : 1, offline: true, reducedMotion: calm ? 'reduce' : 'no-preference', hasTouch: touch, ...(engine === 'firefox' ? {} : { isMobile: touch }) });
  const p = await c.newPage();
  p.on('console', m => out.console.push(`${m.type()}: ${m.text()}`.slice(0, 400)));
  p.on('pageerror', e => out.console.push(`error: ${e.message} ${(e.stack || '').slice(0, 300)}`));
  p.on('request', r => { if (!/^(file|data|blob):/.test(r.url())) out.requests.push(r.url().slice(0, 200)); });
  // the same animation code, with the clock of the page running faster
  if (speed !== 1) await p.addInitScript(k => { const raf = requestAnimationFrame.bind(window); window.requestAnimationFrame = f => raf(t => f(t * k)); }, speed);
  if (init) await p.addInitScript(init);
  const t0 = Date.now();
  await p.goto('file:///' + encodeURI(file.replace(/\\/g, '/')) + hash);
  await p.waitForFunction(() => window.model, null, { timeout: 20000 });
  out.data.load ??= Date.now() - t0;
  p.close2 = () => b.close();
  return p;
}
/* waits until nothing moves */
const settle = p => p.evaluate(() => new Promise(done => {
  const M = window.model, end = Date.now() + 25000; let still = 0;
  const f = () => { still = M.Stage.resting && !(M.S.plan && M.S.t < M.S.plan.end) ? still + 1 : 0; still < 3 && Date.now() < end ? setTimeout(f, 30) : done(); };
  setTimeout(f, 40);
}));
async function shot(p, name) { await settle(p); await snap(p, name); }
async function snap(p, name) { const f = path.join(shots, name + '.png'); await p.screenshot({ path: f }); out.shots.push(name); }
const state = p => p.evaluate(() => { const { S, D, Doors, Stage, UI } = model; return { doors: [...S.doors], rods: { ...S.rods }, sel: S.sel, iso: S.iso, mode: S.mode, step: S.step, dims: S.dims, explode: S.explode, focus: S.focus, kind: S.kind, page: UI.page, cam: { th: Stage.cam.th, el: Stage.cam.el, size: Stage.cam.size, t: Stage.cam.t.toArray() }, free: D.sections.map(s => Doors.free(s.no)) }; });
/* a point on the screen where this part is really in front */
const spot = (p, id) => p.evaluate(id => {
  const { items, UI, Stage } = model, it = items.get(id), b = it.box;
  for (const u of [0.5, 0.3, 0.7, 0.15, 0.85]) for (const v of [0.5, 0.3, 0.7, 0.9, 0.1]) for (const w of [1, 0.5, 0]) {
    const q = model.V(b[0][0] + (b[0][1] - b[0][0]) * u, b[1][0] + (b[1][1] - b[1][0]) * w, b[2][0] + (b[2][1] - b[2][0]) * v).add(it.off), s = Stage.project(q);
    if (document.elementFromPoint(s[0], s[1])?.id === 'view' && UI.pick(s[0], s[1]) === id) return [s[0], s[1]];
  }
  return null;
}, id);
const doorAt = (p, no) => p.locator(`#pills [data-door="${no}"]`).boundingBox().then(b => b && [b.x + b.width / 2, b.y + b.height / 2]);
const rules = (s, D) => {                                                         // doors stay between the side panels and never overlap on one track
  const bad = [];
  s.doors.forEach((x, i) => { if (x < D.lo - 0.01 || x > D.hi - D.w + 0.01) bad.push(`door ${i + 1} at ${x}`); });
  D.lanes.forEach((a, i) => D.lanes.forEach((b, k) => { if (k > i && a === b && Math.abs(s.doors[i] - s.doors[k]) < D.w - 0.01) bad.push(`doors ${i + 1} and ${k + 1} overlap`); }));
  return bad;
};
const doorData = p => p.evaluate(() => ({ lo: model.D.doors.lo, hi: model.D.doors.hi, w: model.D.P.door_w, lanes: model.D.doors.list.map(d => d.lane) }));

/* fingers, through the browser's own input */
async function fingers(p) {
  const cdp = await p.context().newCDPSession(p), send = (type, pts) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: pts.map(([x, y], id) => ({ x, y, id })) });
  return async (from, to, n = 14) => {                                            // from, to: a point for every finger
    await send('touchStart', from);
    for (let i = 1; i <= n; i++) { await send('touchMove', from.map((a, k) => [a[0] + (to[k][0] - a[0]) * i / n, a[1] + (to[k][1] - a[1]) * i / n])); await p.waitForTimeout(16); }
    await p.waitForTimeout(90);
    await send('touchEnd', []);
    await p.waitForTimeout(60);
  };
}

const JOBS = {
  /* everything that can be read without looking: geometry, texts, cards */
  async model() {
    const p = await open('chromium', 'desk', { calm: true });                      // «reduce motion» on: every step stands finished at once
    Object.assign(out.data, await p.evaluate(async () => {
      const { S, D, items, Fast, Batch, UI, Stage } = model, wait = () => new Promise(r => { let k = 0; const f = () => { k = Stage.resting ? k + 1 : 0; k < 3 ? requestAnimationFrame(f) : r(); }; Stage.touch(); requestAnimationFrame(f); }), txt = (s, r = document) => r.querySelector(s)?.textContent.replace(/\s+/g, ' ').trim() ?? '';
      const r = { boxes: {}, discs: {}, fast: [], cards: {}, steps: [], where: {} };
      const flat = e => e.textContent.replace(/\s+/g, ' ').trim(), one = li => [flat(li.querySelector('a')), li.querySelector('a').getAttribute('href'), flat(li.querySelector('small'))];
      const goods = (q, from = document) => [...from.querySelectorAll(`${q} .goods li`)].map(one);
      r.costs = { button: txt('#costs') }; document.querySelector('#costs').click();
      Object.assign(r.costs, { total: txt('#total'), stages: [...document.querySelectorAll('#panel h3')].map(flat), rows: [...document.querySelectorAll('#panel .goods li')].map(li => ({ id: li.dataset.good, buy: one(li), em: flat(li.querySelector('em')) })) });
      document.querySelector('#panel .tag .icon').click(); document.querySelector('#find').click();
      r.hardware = [...document.querySelectorAll('.list.fix > li')].map(li => [li.querySelector('span').firstChild.textContent, flat(li.querySelector('em')), [...li.querySelectorAll('.goods li')].map(one)]);
      document.querySelector('#panel .search button').click();
      S.dims = true; await wait();
      // read back what is sent to the graphics card: joined triangles, each moved by its part's row of the table
      const T = Batch.data, W = Batch.COLS * 4, owner = {}, drawn = (a, i, b) => { const x = a.getX(i), y = a.getY(i), z = a.getZ(i), o = b * W; return [0, 2, 1].map(k => (T[o + k * 4] * x + T[o + k * 4 + 1] * y + T[o + k * 4 + 2] * z + T[o + k * 4 + 3]) * 1000); };
      for (const it of items.values()) { owner[it.bone] = it.id; if (it.slide) owner[it.bone2] = it.id; r.boxes[it.id] = [[1e9, 1e9, 1e9], [-1e9, -1e9, -1e9]]; r.where[it.id] = { no: it.no, step: it.step }; }
      for (const m of Batch.meshes) {
        const { position, bone } = m.geometry.attributes, kind = m.userData.kind;
        if (kind === 'holes') { const sets = {}; for (let i = 0; i < position.count; i += 3) (sets[owner[bone.getX(i)]] ||= new Set()).add(drawn(position, i, bone.getX(i)).map(c => c.toFixed(1)).join()); for (const [id, v] of Object.entries(sets)) r.discs[id] = [...v].map(q => q.split(',').map(Number)); }
        if (['holes', 'lines', 'fade', 'fast'].includes(kind)) continue;
        for (let i = 0; i < position.count; i++) { const [lo, hi] = r.boxes[owner[bone.getX(i)]]; drawn(position, i, bone.getX(i)).forEach((c, k) => { lo[k] = Math.min(lo[k], c); hi[k] = Math.max(hi[k], c); }); }
      }
      r.fast = Fast.list.map(f => ({ kind: f.kind, at: [3, 11, 7].map(k => T[f.bone * W + k] * 1000), hosts: f.hosts, step: f.step, shop: !!f.shop }));
      const read = () => model.Overlay.log.filter(o => o.real !== undefined);
      r.order = txt('h1'); r.seen = read(); document.querySelector('#nodoors').click(); await wait(); await wait(); r.seen.push(...read());       // doors shut, then without doors
      for (const it of items.values()) if (!r.cards[it.no]) {
        UI.select(it.id);
        r.cards[it.no] = { no: txt('#no'), name: txt('#name'), size: txt('#size'), edges: [...document.querySelectorAll('#edges li')].map(e => e.textContent.trim()), edgesText: txt('#edges'), fix: txt('#fixings'), step: txt('.card') && it.step, cost: txt('#cost'), buy: goods('.card') };
      }
      const words = no => {
        const on = Fast.list.filter(f => f.step === no && !f.shop && T[f.bone * W + 13] > 0.5), n = {}; on.forEach(f => { n[f.kind] = (n[f.kind] || 0) + 1; });
        return { title: txt('#title'), meta: ['#who', '#parts', '#fast', '#extra'].map(q => txt(q)).filter(Boolean).join(' '), tools: txt('#tools'), items: [...document.querySelectorAll('.do li')].map(e => e.textContent.replace(/\s+/g, ' ')), check: txt('#check'), stop: txt('#stop'), mistake: txt('#mistake'),
          head: document.title, form: [...document.querySelectorAll('#form .form label')].map(e => e.textContent), fast: n, names: Object.fromEntries([...document.querySelectorAll('#fast button')].map(b => [b.dataset.kind, b.textContent])),
          visible: [...items.values()].filter(i => T[i.bone * W + 13] > 0.5).map(i => i.id), dims: model.Overlay.log.filter(o => o.real !== undefined).map(o => o.text) };
      };
      for (const s of D.steps) { UI.setStep(s.no); S.t = S.plan.end; await wait(); r.steps.push({ ...words(s.no), given: s.dims.length }); }
      r.leaf = [];
      for (const [i, s] of D.leaf.steps.entries()) {
        UI.setLeaf(i + 1); S.t = S.plan.end; await wait(); await wait();
        const w = words(s.no), parts = {}; for (const id of w.visible) parts[items.get(id).no] = (parts[items.get(id).no] || 0) + 1;
        r.leaf.push({ ...w, meta: ['#who', '#parts', '#fast'].map(q => txt(q)).filter(Boolean).join(' '), extra: txt('#extra'), parts, norms: [...document.querySelectorAll('.norms dt')].map(e => [flat(e), flat(e.nextElementSibling)]) });
        if (s.no === 'Д3') { document.querySelector('[data-view=front]').click(); await wait(); r.heights = words(s.no).dims; }
      }
      return r;
    }));
    await p.close2();
  },

  /* a phone in the hand: every gesture goes through the touch screen */
  async phone() {
    const p = await open('chromium', 'phone'), move = await fingers(p), D = await doorData(p);
    await shot(p, 'phone-overview');
    let a = await state(p), b;
    await move([[190, 180]], [[90, 210]]); await settle(p); b = await state(p);
    check('one finger turns the wardrobe', b.cam.th > a.cam.th + 0.2 && Math.abs(b.cam.size - a.cam.size) < 1e-6, [a.cam.th, b.cam.th]);
    a = b; await move([[150, 220], [210, 260]], [[90, 180], [270, 300]]); await settle(p); b = await state(p);
    check('two fingers apart bring it closer', b.cam.size < a.cam.size * 0.6, [a.cam.size, b.cam.size]);
    a = b; await move([[150, 220], [210, 260]], [[200, 260], [260, 300]]); await settle(p); b = await state(p);
    check('two fingers together move it', Math.abs(b.cam.size / a.cam.size - 1) < 0.05 && Math.hypot(...b.cam.t.map((v, i) => v - a.cam.t[i])) > 0.1, b.cam.t);
    for (const [v, th, el] of [['front', 0, 0], ['side', 90, 0], ['top', 0, 90], ['iso', 30, 11]]) {
      await p.tap(`#views [data-view=${v}]`); await settle(p); b = await state(p);
      check(`button «${v}» looks from there`, Math.abs(Math.sin(b.cam.th - th * Math.PI / 180)) < 1e-6 && Math.abs(b.cam.el - el * Math.PI / 180) < 1e-6, [b.cam.th, b.cam.el]);
      if (v !== 'iso') { if (!b.dims) await p.tap('#dims'); await shot(p, `phone-view-${v}`); }
    }
    await p.tap('#dims'); await settle(p); check('dimensions switch off', !(await state(p)).dims && !(await p.evaluate(() => model.Overlay.log.length)));
    // doors by finger
    for (const [no, dx] of [[1, 260], [1, -380], [4, -260], [2, 330], [3, -300]]) {
      const at = await doorAt(p, no); await move([at], [[Math.max(4, Math.min(386, at[0] + dx)), at[1]]]); b = await state(p);
      check(`door ${no} dragged by ${dx}: stays inside its limits`, !rules(b, D).length, rules(b, D));
    }
    await p.tap('.facade button[data-sec="3"]'); await settle(p); b = await state(p);
    out.data.phoneOpen3 = b.free[2]; await shot(p, 'phone-section-3-open');
    await p.locator('#pills .rod:not([hidden])').first().tap(); await settle(p); b = await state(p);
    check('rod 3 comes out by a tap', b.rods[3] === 1, b.rods); await shot(p, 'phone-rod-out');
    { const at = await doorAt(p, 4); await move([at], [[8, at[1]]]); b = await state(p); check('a pulled-out rod stops the doors', b.free[2] > 0 && b.rods[3] === 1 && await p.evaluate(() => { const r = model.D.rods.find(q => q.sec === 3).box[0]; return model.S.doors.every(x => x + model.D.P.door_w <= r[0] + 0.01 || x >= r[1] - 0.01); }), b.doors); }
    // tap a part inside the open section
    await p.tap('#nodoors'); await settle(p); await shot(p, 'phone-no-doors');
    let at = await spot(p, 'П-03/1.6'); check('П-03 can be tapped', at, at); if (at) await p.touchscreen.tap(...at); await settle(p); b = await state(p);
    check('a tap opens the card of that part', b.sel === 'П-03/1.6' && await p.textContent('#no') === 'П-03', b.sel); await shot(p, 'phone-part-card');
    await p.tap('#iso'); await settle(p); check('the part stands alone', (await state(p)).iso); await shot(p, 'phone-part-alone');
    await p.tap('#iso'); await settle(p); await p.tap('#panel .tag .icon'); await settle(p); check('the card closes', !(await state(p)).sel);
    await p.tap('#costs'); await settle(p); check('«Смета материалов» opens: a price and a link for every product', await p.evaluate(() => { const li = [...document.querySelectorAll('#panel .goods li')]; return li.length === Object.keys(model.D.shop.goods).length && li.every(e => /^https:/.test(e.querySelector('a').href) && e.textContent.includes('₽')); }));
    check('nothing sticks out sideways there', await p.evaluate(() => document.querySelector('#panel').scrollWidth <= document.querySelector('#panel').clientWidth)); await shot(p, 'phone-costs');
    await p.tap('#panel .tag .icon'); await settle(p); check('and closes', !(await p.locator('#total').count()));
    // search
    await p.tap('#find'); await p.fill('.search input', 'c-02'); check('search «c-02» in Latin letters finds С-02 only', (await p.locator('#found button b').allTextContents()).join() === 'С-02', await p.locator('#found button b').allTextContents()); await shot(p, 'phone-search');
    for (const [q, w] of [['п3', 'П-03'], ['П-05', 'П-05'], ['ш01', 'Ш-01'], ['Б02', 'Б-02'], ['д-4', 'Д-04']]) { await p.fill('.search input', q); const got = (await p.locator('#found button b').allTextContents()).join(); check(`search «${q}» finds ${w}`, got === w, got); }
    await p.fill('.search input', 'щ-99'); check('search says when there is no such part', (await p.textContent('#panel')).includes('нет')); 
    await p.fill('.search input', 'п-05'); await p.tap('#found button'); await settle(p); check('a found part is shown', (await state(p)).sel?.startsWith('П-05')); await shot(p, 'phone-search-result');
    await p.tap('#find'); await p.fill('.search input', 'конфирмат'); await p.tap('.list.fix button'); await settle(p); check('a fastener is shown in all its places', (await state(p)).kind === 'конфирмат'); await shot(p, 'phone-all-confirmats');
    await p.close2();
  },

  /* the steps by touch: tape, buttons, folding, a fastener, the form */
  async steps() {
    const p = await open('chromium', 'phone'), move = await fingers(p); let b;
    await p.tap('.seg [data-mode=step]'); await settle(p); check('«Сборка» opens step 1', (await state(p)).step === 1);
    await p.tap('#bar .main'); check('the button goes to the next step', (await state(p)).step === 2);
    await p.waitForTimeout(500); const t = await p.locator('#tape').boundingBox(), y = t.y + t.height / 2;
    await move([[330, y]], [[130, y]], 20); await p.waitForTimeout(400); b = await state(p); check('dragging the tape by four divisions moves four steps', b.step === 6, b.step);
    await p.touchscreen.tap(t.x + t.width / 2 + 100, y); await p.waitForTimeout(400); check('a tap on the tape opens that step', (await state(p)).step === 8, (await state(p)).step);
    await p.waitForTimeout(1500); await snap(p, 'phone-step-08-moving'); await settle(p);
    await p.tap('#fast button'); await settle(p); b = await state(p); check('a fastener opens close up', b.focus !== null); await shot(p, 'phone-fastener');
    await p.locator('#cap .row button').nth(1).tap(); await settle(p); check('the next one follows', (await state(p)).focus !== b.focus);
    await p.locator('#cap .row button').nth(2).tap(); await settle(p); check('the close-up closes', (await state(p)).focus === null);
    await p.tap('#parts .pn'); await settle(p); check('a number in the text shows its part', (await state(p)).sel === 'П-06/1.1', (await state(p)).sel);
    await p.tap('#panel .tag .icon'); await settle(p);
    const g = await p.locator('#grip').boundingBox(); await move([[195, g.y + 9]], [[195, g.y + 160]]); await settle(p); check('the text folds down', await p.evaluate(() => document.body.classList.contains('peek'))); await shot(p, 'phone-step-08-folded');
    await p.tap('#grip'); await settle(p);
    await p.tap('.path button'); await settle(p); check('the list holds every step', await p.locator('.list.steps button').count() === await p.evaluate(() => model.D.steps.length)); await shot(p, 'phone-all-steps');
    await p.locator('.list.steps button').nth(33).tap(); await settle(p); check('the list opens a step', (await state(p)).step === 34);
    const lost = await p.evaluate(() => model.D.steps[33].dims.filter(d => d.name && !model.Overlay.log.some(o => o.text === d.name)).map(d => d.name)); check('every size of the form is shown on the picture', !lost.length, lost);
    const f = p.locator('#form input'); for (const [i, v] of ['2571', '2569,5', '2570', '1002', '1003', '1001', '1002', '1004', '1458', '1457', '1460', '1459', '1461', '3548', '3553'].entries()) await f.nth(i).fill(v);
    const res = await p.locator('#form output b').allTextContents(); check('the form counts the smallest sizes and the difference', res.join('|') === '2569,5|1001|1457|5', res); check('a difference above the limit turns red', await p.locator('#form output.bad').count() === 1);
    await p.locator('#form').scrollIntoViewIfNeeded(); await p.evaluate(() => document.querySelector('#form').scrollIntoView()); await shot(p, 'phone-form');
    await p.tap('#ok'); await p.reload(); await p.waitForFunction(() => window.model); b = await state(p); check('after a reload: the same step, the tick and the typed sizes', b.step === 34 && await p.getAttribute('#ok', 'aria-pressed') !== null && await p.locator('#form input').first().inputValue() === '2571', b.step);
    await p.tap('#draft'); await settle(p); check('the notice about draft sizes opens', (await p.textContent('#panel')).includes('номинальные')); await shot(p, 'phone-draft');
    await p.close2();
  },

  /* the door that the workshop puts together, by touch */
  async door() {
    const p = await open('chromium', 'phone', { speed: 2.2 }), move = await fingers(p); let a, b;
    const leaf = () => p.evaluate(() => ({ n: model.S.leaf, mode: model.S.mode, shown: [...model.items.values()].filter(i => i.fill > 0.5).map(i => i.id), room: model.S.gone, hash: location.hash }));
    await p.tap('.seg [data-mode=door]'); await settle(p); b = await leaf(); check('«Дверь» opens step Д1 with samples only', b.mode === 'door' && b.n === 1 && b.shown.length === 5 && b.hash === '#door=1', b);
    check('the wardrobe is out of the picture', b.shown.every(id => id.startsWith('Дверь 2/')) && b.room === 1, b);
    check('the tape of the site steps is hidden', !(await p.locator('#tape').isVisible())); await shot(p, 'phone-door-1');
    for (let i = 2; i <= 9; i++) {
      await p.tap('#bar .main'); await p.waitForTimeout(320); if (i === 4 || i === 7) await snap(p, `phone-door-${i}-moving`); await settle(p); b = await leaf();
      const lost = await p.evaluate(() => { const s = model.D.leaf.steps[model.S.leaf - 1], t = model.Overlay.log.map(o => o.text); return [...new Set(s.dims.map(d => d.pre || ''))].filter(k => !t.some(x => x.startsWith(k) && /\d$/.test(x))); });
      check(`the button goes to step Д${i}, played to its end, sizes stand`, b.n === i && !lost.length && (await p.textContent('#title')).startsWith(`Шаг Д${i}.`), [b.n, lost]); await shot(p, `phone-door-${i}`);
    }
    a = await state(p); await move([[190, 180]], [[90, 210]]); await settle(p); b = await state(p); check('one finger turns the door', b.cam.th > a.cam.th + 0.2, [a.cam.th, b.cam.th]);
    await p.locator('.leafs button').nth(6).tap(); await settle(p); check('the row of numbers opens a step', (await leaf()).n === 7);
    await p.tap('#fast button'); await settle(p); check('a roller opens close up', (await state(p)).focus !== null && (await p.textContent('#cap')).includes('1 из 2'), await p.textContent('#cap')); await shot(p, 'phone-door-roller');
    await p.locator('#cap .row button').nth(1).tap(); await settle(p); check('the second one follows', (await p.textContent('#cap')).includes('2 из 2')); await p.locator('#cap .row button').nth(2).tap(); await settle(p);
    await p.locator('.leafs button').nth(3).tap(); await settle(p); await p.tap('#parts .pn'); await settle(p); check('a number in the text shows its part on this door', (await state(p)).sel === 'Дверь 2/2', (await state(p)).sel); await shot(p, 'phone-door-card');
    await p.tap('#panel .tag .icon'); await settle(p); await p.locator('#ok').scrollIntoViewIfNeeded(); await p.tap('#ok'); await p.reload(); await p.waitForFunction(() => window.model); await settle(p); b = await leaf();
    check('after a reload: the same step and its tick, the ticks of the site steps untouched', b.mode === 'door' && b.n === 4 && await p.getAttribute('#ok', 'aria-pressed') !== null && await p.evaluate(() => !Object.keys(localStorage).some(k => k.endsWith('/done'))), b);
    check('nothing sticks out sideways', await p.evaluate(() => document.querySelector('#panel').scrollWidth <= document.querySelector('#panel').clientWidth));
    await p.tap('.seg [data-mode=view]'); await settle(p); b = await leaf(); check('«Обзор» brings the wardrobe back', b.shown.length === await p.evaluate(() => model.items.size) && b.room === 0, [b.shown.length, b.room]);
    await p.evaluate(() => model.UI.select('Дверь 3/3')); await settle(p); await p.locator('#toleaf').scrollIntoViewIfNeeded(); await p.tap('#toleaf'); await settle(p); check('the card of a door part leads to the step where it is put in', (await leaf()).n === 4 && (await leaf()).mode === 'door', await leaf());
    await p.close2();
  },

  /* desktop with a mouse */
  async desktop() {
    const p = await open('chromium', 'desk'), D = await doorData(p); let a, b;
    if (!(await state(p)).dims) await p.click('#dims'); await shot(p, 'desktop-overview');
    a = await state(p); await p.mouse.move(800, 600); await p.mouse.down(); await p.mouse.move(650, 560, { steps: 8 }); await p.waitForTimeout(80); await p.mouse.up(); await settle(p); b = await state(p); check('the mouse turns the wardrobe', b.cam.th > a.cam.th + 0.3);
    a = b; await p.mouse.move(800, 300); await p.mouse.wheel(0, -400); await settle(p); b = await state(p); check('the wheel brings it closer', b.cam.size < a.cam.size * 0.95);
    a = b; await p.mouse.down({ button: 'right' }); await p.mouse.move(900, 360, { steps: 6 }); await p.mouse.up({ button: 'right' }); await settle(p); b = await state(p); check('the right button moves it', b.cam.th === a.cam.th && b.cam.t[0] !== a.cam.t[0]);
    await p.click('#views [data-view=iso]'); await settle(p);
    out.data.drag = [];
    for (const [no, dx] of [[1, 900], [1, -900], [2, 900], [4, -900], [3, -900], [3, 900], [2, -900], [4, 900]]) {   // to the very end, both ways
      const at = await doorAt(p, no); await p.mouse.move(...at); await p.mouse.down(); await p.mouse.move(at[0] + dx, at[1], { steps: 12 }); await p.mouse.up(); b = await state(p);
      check(`door ${no} pulled to the ${dx > 0 ? 'right' : 'left'} end: limits hold`, !rules(b, D).length, rules(b, D)); out.data.drag.push([no, dx, b.doors]);
    }
    await shot(p, 'desktop-doors-dragged');
    out.data.open = [];
    for (const s of [1, 2, 3, 4]) { await p.click(`.facade button[data-sec="${s}"]`); await settle(p); b = await state(p); out.data.open.push([b.free[s - 1], b.doors, await p.textContent(`.facade button[data-sec="${s}"] span`)]); check(`section ${s} opened: limits hold`, !rules(b, D).length); await shot(p, `desktop-section-${s}`); }
    for (const s of [3, 4]) { await p.click(`[data-rod="${s}"]`); await settle(p); b = await state(p); check(`rod ${s} comes out, and every rod that is out has its section open`, b.rods[s] === 1 && (await p.evaluate(() => model.D.rods.every(r => model.S.rods[r.sec] < 0.02 || model.Doors.free(r.sec) >= model.D.sections[r.sec - 1].L - 0.5))), [b.rods, b.free]); }
    await shot(p, 'desktop-rod-4');
    await p.locator('.row.two .btn').first().click(); await settle(p); b = await state(p); check('«Закрыть двери» puts the rods back and shuts all sections', b.free.every(v => v < 0.5) && !b.rods[3] && !b.rods[4], [b.rods, b.free]);
    const r = await p.locator('#explode').boundingBox();
    for (const [k, name] of [[0.45, 'half'], [0.985, 'full']]) { await p.mouse.click(r.x + r.width * k, r.y + r.height / 2); await p.waitForTimeout(500); await shot(p, `desktop-exploded-${name}`); }
    check('the slider takes the wardrobe apart', (await state(p)).explode > 0.9, (await state(p)).explode);
    await p.locator('.row.two .btn').first().click(); await settle(p); check('closing the doors puts it together again', (await state(p)).explode === 0);
    await p.click('#nodoors'); await settle(p); await shot(p, 'desktop-no-doors');
    const at = await spot(p, 'С-02'); if (at) await p.mouse.click(...at); await settle(p); check('a click opens the card', (await state(p)).sel === 'С-02', (await state(p)).sel); await shot(p, 'desktop-part-card');
    await p.click('#iso'); await settle(p); await shot(p, 'desktop-part-alone');
    await p.keyboard.press('Escape'); await settle(p); check('Esc returns', !(await state(p)).sel && !(await state(p)).iso);
    await p.close2();
  },

  /* other screens and other engines */
  async screens() {
    for (const s of ['land', 'small', 'tablet']) { const p = await open('chromium', s, { speed: 2 }); await shot(p, `${s}-overview`); await p.evaluate(() => model.UI.setStep(8)); await shot(p, `${s}-step-08`); await p.evaluate(() => model.UI.setLeaf(1)); await shot(p, `${s}-door-1`); const over = await p.evaluate(() => [...document.querySelectorAll('#top > *, #bar > *, #views')].filter(e => { const r = e.getBoundingClientRect(); return r.width && (r.right > innerWidth + 1 || r.left < -1 || r.bottom > innerHeight + 1); }).map(e => e.id || e.className)); check(`${s}: nothing leaves the screen`, !over.length, over); await p.close2(); }
  },
  /* what makes a phone stutter, counted, not timed: so the answer does not depend on how busy this computer is */
  async speed() {
    const p = await open('chromium', 'phone', { init: () => {
      const n = window.__n = {}, add = k => { n[k] = (n[k] || 0) + 1; }, wrap = (o, k, name) => { const f = o[k]; o[k] = function (...q) { add(name); return f.apply(this, q); }; };
      const G = WebGL2RenderingContext.prototype;
      for (const k of ['drawArrays', 'drawElements', 'drawArraysInstanced', 'drawElementsInstanced']) wrap(G, k, 'draws');
      wrap(G, 'linkProgram', 'shaders');
      for (const k of ['texImage2D', 'texStorage2D', 'renderbufferStorage', 'renderbufferStorageMultisample']) wrap(G, k, 'pictures');
      for (const k of ['bufferData', 'bufferSubData']) wrap(G, k, 'buffers');
      wrap(Element.prototype, 'getBoundingClientRect', 'layouts');
      const raf = requestAnimationFrame.bind(window); window.requestAnimationFrame = f => raf(t => { const was = n.draws || 0; f(t); if ((n.draws || 0) > was) add('frames'); });
    } }), move = await fingers(p);
    await settle(p);
    const take = () => p.evaluate(() => { const r = { ...__n }; for (const k in __n) delete __n[k]; return r; }), first = await take();
    check('shaders are compiled before the first picture', first.shaders > 10, first);
    await move([[190, 200]], [[80, 230]], 30); const t = await take();
    check('a finger turning the wardrobe: under 32 draw calls a frame', t.frames > 5 && t.draws / t.frames < 32, t);
    check('and the page is not measured again', !t.layouts, t);
    await p.evaluate(() => model.UI.setLeaf(9)); await settle(p); await take(); await move([[190, 200]], [[80, 230]], 30); const q = await take();
    check('a finger turning the door: under 32 draw calls a frame, nothing uploaded', q.frames > 5 && q.draws / q.frames < 32 && !q.buffers && !q.pictures && !q.layouts, q);
    await p.evaluate(() => model.UI.setMode('view')); await settle(p); await take();
    const acts = [['step 8', () => model.UI.setStep(8)], ['a close-up', () => document.querySelector('#fast button').click()], ['step 3', () => model.UI.setStep(3)], ['step 33', () => model.UI.setStep(33)], ['step 37', () => model.UI.setStep(37)], ['door step 4', () => model.UI.setLeaf(4)], ['door step 3', () => model.UI.setLeaf(3)], ['door step 7', () => model.UI.setLeaf(7)], ['a roller close up', () => document.querySelector('#fast button').click()], ['the overview', () => model.UI.setMode('view')],
      ['a section', () => document.querySelector('.facade button[data-sec="3"]').click()], ['a rod', () => document.querySelector('[data-rod="3"]').click()], ['no doors', () => document.querySelector('#nodoors').click()], ['a part alone', () => { model.UI.select('С-02'); model.UI.isolate(true); }], ['back', () => { model.UI.isolate(false); model.UI.setMode('step'); model.UI.setMode('view'); }], ['taken apart', () => { const e = document.querySelector('#explode'); e.value = 100; e.dispatchEvent(new Event('input')); }]];
    for (const [name, f] of acts) { await p.evaluate(f); await settle(p); const r = await take(); check(`${name}: nothing is compiled, allocated or uploaded on the way`, r.frames > 0 && !r.shaders && !r.pictures && !r.buffers && r.draws / r.frames < 45, r); }
    await p.close2();
  },
  /* the picture under a moving finger is the picture that stays: every frame is kept and compared pixel by pixel. The page gets
     its own clock, so that it takes neither a busy computer for a slow device nor the other way round; a slow one is faster
     with fewer pixels, so moving frames have fewer there and the still picture is sharper; light and shadows are the same there too */
  async still() {
    for (const [name, size, slow] of [['phone', 'phone'], ['desk', 'desk'], ['slow phone', 'phone', true], ['slow desk', 'desk', true]]) {
      const ms = slow ? '(window.model?.Stage.level ? 40 : 100)' : 16.7, p = await open('chromium', size, { init: `{ const raf = requestAnimationFrame.bind(window); let real = 0, t = 0; window.requestAnimationFrame = f => raf(now => { if (now !== real) { real = now; t += ${ms}; } f(t); }); }` });
      await settle(p);
      await p.evaluate(() => {
        const { gl, scene, cam } = model.Stage, was = gl.render, light = () => { const r = []; scene.traverse(o => { if (o.isLight) r.push(o.position.toArray(), o.intensity, o.castShadow); }); return JSON.stringify(r); };
        let held = false, now; window.__f = [];
        gl.render = function (s, c) {
          const map = s === scene && s.children.some(o => o.isLight && o.shadow?.needsUpdate);
          was.call(this, s, c);
          if (s === scene) now = { map, held, light: light(), at: JSON.stringify([cam.th, cam.el, cam.size, cam.t.toArray()]), wide: this.getRenderTarget().width };
          else if (this.getRenderTarget() === null) window.__f.push({ ...now, pic: this.domElement.toDataURL() });
        };
        addEventListener('pointerdown', () => { held = true; }, true); addEventListener('pointerup', () => { held = false; }, true);
      });
      if (size === 'desk') { await p.mouse.move(800, 600); await p.mouse.down(); await p.mouse.move(650, 560, { steps: 14 }); await p.waitForTimeout(300); await p.mouse.up(); }
      else await (await fingers(p))([[190, 200]], [[90, 230]], 14);
      await p.waitForTimeout(1500);
      const r = await p.evaluate(() => {
        const f = window.__f, under = f.filter(x => x.held), later = f.filter(x => !x.held), end = under.at(-1);
        return { under: under.length, later: later.length, views: new Set(under.map(x => x.at)).size, lights: new Set(f.map(x => x.light)).size, shadows: f.filter(x => x.map).length, moved: later.filter(x => x.at !== end?.at).length, other: later.filter(x => x.pic !== end?.pic).length, wide: [end?.wide, later.at(-1)?.wide], level: model.Stage.level };
      });
      check(`${name}: frames were drawn under the finger, one more after it, then none`, r.under > 5 && r.views > 5 && r.later === 1, r);
      check(`${name}: the light is the same in all of them`, r.lights === 1, r);
      check(`${name}: shadows are not drawn again while only the camera moves`, !r.shadows, r);
      if (slow) check(`${name}: moving frames have fewer pixels, the still picture is full size`, !r.moved && r.level > 0 && r.wide[0] < r.wide[1], r);
      else check(`${name}: the last picture under the finger is the picture that stays, to the pixel`, !r.moved && !r.other && !r.level, r);
      await p.close2();
    }
  },
  async webkit() { await engine('webkit', 'phone'); },
  async firefox() { await engine('firefox', 'desk'); },
};
async function engine(name, size) {
  const p = await open(name, size); const press = s => size === 'desk' ? p.click(s) : p.tap(s);
  check('3D works', await p.evaluate(() => model.Stage.ok)); await shot(p, `${name}-overview`);
  await press('.facade button[data-sec="2"]'); await settle(p); const b = await state(p); check('section 2 opens', b.free[1] >= await p.evaluate(() => model.D.sections[1].L) - 0.5, b.free);
  await press('#nodoors'); await settle(p); const at = await spot(p, 'П-03/1.6'); if (at) await (size === 'desk' ? p.mouse.click(...at) : p.touchscreen.tap(...at)); await settle(p); check('a tap opens the card', (await state(p)).sel === 'П-03/1.6', (await state(p)).sel);
  await p.evaluate(() => model.UI.setStep(11)); await shot(p, `${name}-step-11`);
  check('dimensions are drawn', await p.evaluate(() => model.Overlay.log.filter(o => o.real).length > 2));
  await p.close2();
}
/* pictures of all steps: played to the end, then photographed */
for (const size of ['phone', 'desk']) for (const [k, a, b] of [[1, 1, 14], [2, 15, 28], [3, 29, 41]]) JOBS[`${size}${k}`] = async () => {
  const p = await open('chromium', size, { speed: 2.2 }), n = await p.evaluate(() => model.D.steps.length);
  for (let i = a; i <= Math.min(k === 3 ? n : b, n); i++) { await p.evaluate(i => model.UI.setStep(i), i); await shot(p, `${size}-step-${String(i).padStart(2, '0')}`); check(`step ${i} played to its end`, await p.evaluate(i => model.S.step === i && model.S.t === model.S.plan.end, i)); }
  await p.close2();
};
JOBS.desk4 = async () => {
  const p = await open('chromium', 'desk', { speed: 2.2 });
  for (let i = 1; i <= 9; i++) { await p.evaluate(i => model.UI.setLeaf(i), i); await shot(p, `desk-door-${i}`); check(`step Д${i} played to its end`, await p.evaluate(i => model.S.leaf === i && model.S.t === model.S.plan.end, i)); }
  await p.close2();
};
JOBS[job]().catch(e => out.checks.push([`job «${job}» finished`, false, String(e.message).slice(0, 700)])).finally(() => { out.ms = Date.now() - born; process.stdout.write(JSON.stringify(out)); process.exit(0); });
