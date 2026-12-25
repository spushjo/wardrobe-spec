/* Panels, buttons, touch. */
const UI = (() => {
  const body = document.body, panel = $('#panel'), bar = $('#bar'), tape = $('#tape'), run = $('#run'), capBox = $('#cap'), note = $('#note');
  const icon = d => { const t = document.createElement('template'); t.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true">${d}</svg>`; return t.content.firstChild; };
  const I = { down: '<path d="M12 4v15M5 12l7 7 7-7"/>', up: '<path d="M12 20V5M5 12l7-7 7 7"/>', left: '<path d="M15 5l-7 7 7 7"/>', right: '<path d="M9 5l7 7-7 7"/>', close: '<path d="M6 6l12 12M18 6L6 18"/>', again: '<path d="M5 12a7 7 0 1 0 2.4-5.3M5 4v4h4"/>', ok: '<path d="M5 13l4.5 4.5L19 7"/>' };
  let page = 'main', relook = null, done = new Set(store.get('done', [])), made = new Set(store.get('made', [])), form = store.get('form', {}), show = { view: false, step: true, door: true };
  Object.defineProperty(S, 'dims', { get: () => show[S.mode], set: v => { show[S.mode] = v; } });

  // ---------------------------------------------------------------- text of the instruction, untouched; part numbers become buttons
  const pnRe = new RegExp(`(${Object.keys(D.parts).join('|')})|\\*\\*(.+?)\\*\\*`, 'g');
  function rich(t) {
    const out = []; let at = 0;
    for (const m of t.matchAll(pnRe)) {
      out.push(t.slice(at, m.index));
      at = m.index + m[0].length;
      const tail = t.slice(at).match(/^[.,;:)»]+/)?.[0];                        // a full stop never starts a line on its own
      const v = m[1] ? pn(m[1]) : el('b', {}, rich(m[2]));
      out.push(tail ? el('span', { class: 'nb' }, v, tail) : v);
      at += tail ? tail.length : 0;
    }
    return [...out, t.slice(at)].filter(v => v !== '');
  }
  const pn = no => el('button', { class: 'pn', onclick: () => pickNo(no), title: `${no}: показать` }, no);

  /* a number may belong to many pieces: take the one this step is about */
  function pieces(no) { return [...items.values()].filter(i => i.no === no); }
  function pickNo(no, all = false) {
    const list = pieces(no), n = S.mode === 'step' ? S.step : 1e9;
    if (S.mode === 'door') {                                                    // the door on the table first, whatever else has this number
      const on = Leaf.of(no).filter(i => Leaf.place(S.leaf, i));
      if (on.length) return select(on[0].id, all || on.length > 1);
      setMode('view');
    }
    const it = list.find(i => i.step === n) || [...list].reverse().find(i => i.step <= n) || list[0];
    if (!it) return;
    if (it.step > n) setMode('view');
    if (it.kind === 'door' && S.mode === 'view' && S.doorsOn < 0.5) setDoors(true);
    select(it.id, all);
  }

  // ---------------------------------------------------------------- selecting and showing one part alone
  function select(id, all = false) {
    clearFocus(false);
    S.sel = id; S.all = all && pieces(items.get(id).no).length > 1 ? items.get(id).no : null; S.kind = null;
    page = 'part';
    if (S.iso) { const it = items.get(id); look(() => lookItem(it.id)); }
    render(); Stage.touch();
  }
  function unselect() { const was = S.iso; S.sel = S.all = null; S.iso = false; page = 'main'; render(); if (was) home(); Stage.touch(); }
  function isolate(on) { S.iso = on; S.all = null; on ? look(() => lookItem(S.sel)) : home(); render(); Stage.touch(); }
  function look(f) { relook = f; f(); }
  const home = ms => look(() => S.mode === 'step' ? lookStep(S.step, ms) : S.mode === 'door' ? Leaf.look(S.leaf, ms) : lookView(viewName || 'iso', ms));
  let viewName = 'iso';

  // ---------------------------------------------------------------- one fastener close up
  let row = [];
  function focusKind(kind) { const now = S.mode === 'door' ? leafNow().no : S.step; row = Fast.list.filter(f => f.kind === kind && f.step === now && !f.shop && (!f.leaf || f.carrier.door === D.leaf.door)); showFast(0); }
  function showFast(i) {
    const f = row[(i + row.length) % row.length], k = row.indexOf(f), no = q => items.get(q)?.no || q, h = f.hosts.map(no);
    S.focus = f.i; S.sel = null; S.t = S.plan ? S.plan.end : 0;
    const text = { 'конфирмат': () => `через ${h[0]} в ${h[1]}`, 'полкодержатель': () => `в ${h[0]}, под ${no(f.shelf)}`, 'уголок для полок': () => `${h[0]} и ${h[1]}`, 'уголок к стене': () => `${h[0]} и ${f.to}`, 'саморез': () => `в ${h[0]}`,
      'дюбель': () => `${h[0]}: ${f.to}`, 'дюбель Б-01': () => `через ${h[0]}: ${f.to}`, cap: () => `на ${h[0]}`, capb: () => `на ${h[0]}`, rodscr: () => `${h[0]} к ${h[1]}`, stop: () => 'в дорожке Н-02', stopu: () => 'в канале Н-01', clip: () => `на ${h[0]}, дверь ${items.get(f.hosts[0]).door + 1}`,
      dset: () => `через ${h[0]} в ${h[1]}`, dmid: () => `через ${h[0]} в ${h[1]}`, dadj: () => `в ${h[0]}, самое нижнее отверстие`, dlow: () => `в ${h[0]}, снизу`, dup: () => `в ${h[0]}, сверху` }[f.kind]();
    capBox.replaceChildren(el('p', {}, el('b', {}, cap1(D.names[f.kind])), text),
      el('div', { class: 'row' }, el('button', { 'aria-label': 'Предыдущий', onclick: () => showFast(k - 1) }, icon(I.left)), el('span', { style: 'align-self:center;white-space:nowrap' }, `${k + 1} из ${row.length}`),
        el('button', { 'aria-label': 'Следующий', onclick: () => showFast(k + 1) }, icon(I.right)), el('button', { onclick: () => clearFocus(true) }, 'Закрыть')));
    capBox.hidden = false; layout();
    look(() => lookFast(f)); Stage.touch();
  }
  function clearFocus(back) { if (S.focus === null) return; S.focus = null; capBox.hidden = true; layout(); if (back) home(); Stage.touch(); }

  // ---------------------------------------------------------------- modes and steps
  function setMode(m, quiet) {
    if (S.mode === m && !quiet) { if (page !== 'main') { S.iso = false; unselect(); } return; }
    clearFocus(false); Tween.clear();
    S.mode = m; S.sel = S.all = S.kind = null; S.iso = false; page = 'main';
    if (m === 'view') { S.plan = null; S.explode = 0; S.wedge = S.plumb = 0; S.doors = [...Doors.home]; for (const k in S.rods) S.rods[k] = 0; viewName = 'iso'; say(''); }
    else if (m === 'step') { S.explode = 0; S.doorsOn = 1; viewName = null; startStep(S.step ||= store.get('step', 1)); tapeTo(S.step); }
    else { S.explode = 0; S.doorsOn = 1; viewName = null; say(''); Leaf.begin(S.leaf ||= store.get('leaf', 1)); }
    body.dataset.mode = m;
    render(); layout(); home(quiet ? 1 : 900); Stage.touch();                    // parts, not only the camera: the other picture has other parts
    location.hash !== hash() && history.replaceState(null, '', hash());
  }
  const hash = () => S.mode === 'step' ? `#step=${S.step}` : S.mode === 'door' ? `#door=${S.leaf}` : '#';
  const go = n => S.mode === 'door' ? setLeaf(n) : setStep(n), now = () => S.mode === 'door' ? S.leaf : S.step;
  function setLeaf(n) {
    n = clamp(n, 1, D.leaf.steps.length);
    clearFocus(false); say('');
    S.leaf = n; S.sel = S.all = S.kind = null; S.iso = false; page = 'main'; viewName = null;
    store.set('leaf', n);
    if (S.mode !== 'door') return setMode('door');
    Leaf.begin(n); render(); panel.scrollTop = 0; home();
    history.replaceState(null, '', hash());
  }
  function setStep(n) {
    n = clamp(n, 1, D.steps.length);
    clearFocus(false); say('');
    S.step = n; S.sel = S.all = S.kind = null; S.iso = false; page = 'main'; viewName = null;
    store.set('step', n);
    if (S.mode !== 'step') return setMode('step');
    startStep(n); render(); panel.scrollTop = 0; home();
    tapeTo(n);
    history.replaceState(null, '', hash());
  }

  // ---------------------------------------------------------------- tape
  const CM = 50, BLOCK = 92, at = [];                                         // a printed block opens each visit
  let tx = 0, rolling = 0;                                                    // the browser moves the tape by itself, whatever the picture is busy with
  const putTape = (x, ms = 0) => { tx = x; rolling = performance.now() + ms; run.style.transition = ms ? `transform ${ms}ms cubic-bezier(.33,1,.68,1)` : 'none'; run.style.transform = `translate3d(${x}px,0,0)`; };
  const tapeTo = n => putTape(-at[n - 1], calm ? 0 : 320);
  const stepAt = x => at.reduce((b, v, i) => Math.abs(v - x) < Math.abs(at[b] - x) ? i : b, 0) + 1;
  function buildTape() {
    let x = 0;
    for (const s of D.steps) {
      const v = D.about.visits.find(q => q[0] === s.no);
      if (v) { run.append(el('i', { style: `width:${BLOCK}px` }, v[2].split('.')[0])); x += BLOCK; }
      run.append(el('b', { class: s.no % 10 === 0 ? 'ten' : null }, s.no)); at.push(x + CM / 2); x += CM;
    }
    tape.setAttribute('aria-valuemax', D.steps.length);
    let d = null;
    tape.addEventListener('pointerdown', e => { tape.setPointerCapture(e.pointerId); if (performance.now() < rolling) putTape(new DOMMatrixReadOnly(getComputedStyle(run).transform).m41); d = { x: e.clientX, x0: tx, t: e.timeStamp, v: 0, lx: e.clientX, far: 0, n: S.step }; });
    tape.addEventListener('pointermove', e => {
      if (!d) return;
      const dt = Math.max(1, e.timeStamp - d.t); d.v = lerp(d.v, (e.clientX - d.lx) / dt, 0.4); d.t = e.timeStamp; d.lx = e.clientX; d.far = Math.max(d.far, Math.abs(e.clientX - d.x));
      putTape(clamp(d.x0 + e.clientX - d.x, -at[at.length - 1] - 30, 30 - at[0]));
      const n = stepAt(-tx); if (n !== d.n) mark(d.n = n);
    });
    const up = e => {
      if (!d) return;
      const mid = Stage.free.l + (Stage.vw - Stage.free.l) / 2, tap = d.far < 7;
      const n = stepAt(tap ? -tx + e.clientX - mid : -tx - (e.timeStamp - d.t < 60 ? d.v * 130 : 0));
      d = null;
      tapeTo(n); if (n !== S.step) setStep(n); else mark(n);
    };
    tape.addEventListener('pointerup', up); tape.addEventListener('pointercancel', up);
    tape.addEventListener('wheel', e => { e.preventDefault(); const k = Math.abs(e.deltaX) > Math.abs(e.deltaY) ? e.deltaX : e.deltaY; if (Math.abs(k) > 12 && performance.now() > rolling) setStep(S.step + Math.sign(k)); }, { passive: false });
    tape.addEventListener('keydown', e => { const k = { Home: 1, End: D.steps.length }[e.key]; if (k) { setStep(k); e.preventDefault(); } });
  }
  function mark(n) {
    tape.setAttribute('aria-valuenow', n); tape.setAttribute('aria-valuetext', `Шаг ${n}. ${D.steps[n - 1].title}`);
  }
  const ticks = () => run.querySelectorAll('b').forEach((b, i) => b.classList.toggle('done', done.has(i + 1)));

  // ---------------------------------------------------------------- panels
  function render() {
    for (const b of document.querySelectorAll('.seg button')) b.setAttribute('aria-pressed', b.dataset.mode === S.mode);
    $('#dims').setAttribute('aria-pressed', S.dims);
    for (const b of document.querySelectorAll('#views [data-view]')) b.setAttribute('aria-pressed', b.dataset.view === viewName);
    const was = panel.scrollTop, key = page + S.mode + now() + S.sel, same = panel.dataset.page === key;
    bar.replaceChildren(); live = null;
    panel.replaceChildren(...{ main: { step: stepPanel, door: leafPanel, view: viewPanel }[S.mode], part: partPanel, find: findPanel, steps: stepsPanel, draft: draftPanel, costs: costsPanel }[page]());
    panel.dataset.page = key;
    panel.scrollTop = same ? was : 0;
    if (S.mode === 'step') { mark(S.step); ticks(); }
    layout();
  }

  function viewPanel() {
    const last = store.get('step', 0);
    bar.replaceChildren(el('button', { class: 'btn main grow', onclick: () => setStep(last || 1) }, last > 1 ? `Продолжить сборку: шаг ${last}` : 'Начать сборку'));
    const secs = D.sections.map(s => el('button', { style: `flex-grow:${s.L}`, 'data-sec': s.no, 'aria-label': `Открыть секцию ${s.no}`, onclick: () => openSection(s.no) }, el('i'), el('b', {}, s.no), el('span', {})));
    const facade = el('div', { class: 'facade' }, secs), rows = D.doors.list.map(d => el('i', { class: d.lane ? 'f' : 'r', style: `width:${Doors.w / (Doors.hi - Doors.lo) * 100}%` }, d.no)), lanes = el('div', { class: 'lanes', 'aria-hidden': 'true' }, rows);
    const rods = D.rods.map(r => el('button', { class: 'btn', 'data-rod': r.sec, onclick: () => Rods.set(r.sec, S.rods[r.sec] < 0.5) }, `Штанга, секция ${r.sec}`));
    const range = el('input', { type: 'range', min: 0, max: 100, step: 'any', value: S.explode * 100, id: 'explode', 'aria-label': 'Разнести детали', oninput: e => { S.explode = e.target.value / 100; e.target.style.setProperty('--v', e.target.value + '%'); if (relook) lookView(viewName || 'iso', 0, S.explode, Stage.follow); Stage.touch(); } });
    range.style.setProperty('--v', S.explode * 100 + '%');
    live = { secs, rows, rods, was: new Map(), read: -1e9 };
    doors();
    return [el('h1', {}, rich(D.about.order)),
      el('p', { class: 'sub' }, 'Нажмите секцию, чтобы открыть её'), facade, lanes,
      el('div', { class: 'row two' }, el('button', { class: 'btn', onclick: closeDoors }, 'Закрыть двери'), el('button', { class: 'btn', id: 'nodoors', 'aria-pressed': S.doorsOn < 0.5, onclick: () => setDoors(S.doorsOn < 0.5) }, 'Без дверей'),
        rods),
      el('label', { class: 'slide' }, 'Разнести детали', range),
      el('button', { class: 'btn', id: 'costs', style: 'width:100%;margin-top:8px', onclick: () => { page = 'costs'; render(); } }, `Смета материалов: ${D.shop.total} ₽`),
      D.about.status ? el('div', { class: 'box stop' }, el('b', {}, 'Черновые размеры. '), D.about.status) : null,
      el('p', { class: 'sub', style: 'margin-top:14px' }, `Изделие ${D.about.product}. ${D.about.issue}`)].filter(Boolean);
  }
  /* live numbers: how far each section is open. Runs with every movement of a door, so it writes only what has changed */
  let live = null, readTimer = 0;
  function doors() {
    if (!live) return;
    const now = performance.now(), read = now - live.read > 90;                 // words ten times a second: nobody reads faster, and each change makes the browser lay the page out
    clearTimeout(readTimer);
    if (read) live.read = now; else readTimer = setTimeout(doors, 100);
    const put = (e, k, v, f) => { const id = live.was.get(e) || {}; if (id[k] !== v) { id[k] = v; live.was.set(e, id); f(v); } };
    live.secs.forEach((b, i) => {
      const s = D.sections[i], f = S.doorsOn < 0.5 ? s.L : Doors.free(s.no);
      put(b, 'open', (f / s.L).toFixed(3), v => { b.firstChild.style.transform = `scaleY(${v})`; });
      if (!read) return;
      put(b, 'all', f > s.L - 0.5, v => { b.classList.toggle('open', v); });
      put(b, 'text', f < 0.5 ? 'закрыта' : f > s.L - 0.5 ? `вся, ${fmt(s.L)}` : `${fmt(f, 0)} из ${fmt(s.L)}`, v => { b.lastChild.textContent = v; });
    });
    live.rows.forEach((e, i) => {
      put(e, 'at', ((S.doors[i] - Doors.lo) / Doors.w * 100).toFixed(2), v => { e.style.transform = `translateX(${v}%)`; });
      put(e, 'dim', S.doorsOn < 0.5, v => { e.style.opacity = v ? 0.25 : 1; });
    });
    for (const b of live.rods) put(b, 'out', S.rods[b.dataset.rod] > 0.5, v => { b.setAttribute('aria-pressed', v); });
  }
  const flat = () => { if (S.explode > 0) { Tween.to('explode', S.explode, 0, 400, v => { S.explode = v; const r = $('#explode'); if (r) { r.value = v * 100; r.style.setProperty('--v', v * 100 + '%'); } }); if (relook) lookView(viewName || 'iso', 750, 0); } };
  function withRodsIn(keep, f) { const out = D.rods.filter(r => r.sec !== keep && S.rods[r.sec] > 0.02); if (!out.length) return f(); out.forEach((r, i) => Rods.set(r.sec, false, i ? null : f)); }
  function openSection(s) { flat(); setDoors(true); withRodsIn(s, () => Doors.move(Doors.openFor(s))); }
  function closeDoors() { flat(); setDoors(true); withRodsIn(null, () => Doors.move(Doors.home)); }
  function setDoors(on) { Tween.to('doorsOn', S.doorsOn, on ? 1 : 0, 350, v => { S.doorsOn = v; doors(); }); $('#nodoors')?.setAttribute('aria-pressed', !on); }

  function stepPanel() {
    const s = D.steps[S.step - 1];
    walk(s.no, D.steps.length, s.no + 1);
    return [el('div', { class: 'path' }, el('button', { onclick: () => { page = 'steps'; render(); } }, 'Все шаги'), el('span', {}, s.where.join(', '))), ...words(s, done, 'done', s.no)];
  }
  /* the same for the door that the workshop puts together */
  function leafPanel() {
    const s = leafNow(), n = S.leaf;
    walk(n, D.leaf.steps.length, D.leaf.steps[n]?.no);
    return [el('div', { class: 'leafs', role: 'group', 'aria-label': 'Шаги сборки двери' }, D.leaf.steps.map((q, i) => el('button', { class: made.has(i + 1) ? 'done' : null, 'aria-current': i + 1 === n ? 'step' : null, 'aria-label': `Шаг ${q.no}. ${q.title}`, onclick: () => setLeaf(i + 1) }, q.no))),
      el('p', { class: 'sub', id: 'whose' }, 'Собирает цех. На экране дверь стоит лицом к вам, на столе она лежит лицом вверх.'), ...words(s, made, 'made', n)];
  }
  function walk(n, last, next) {
    bar.replaceChildren(el('button', { class: 'btn', disabled: n === 1, onclick: () => go(n - 1), 'aria-label': 'Предыдущий шаг' }, icon(I.left)),
      el('button', { class: 'btn', onclick: replay }, icon(I.again), 'Повторить'),
      n === last ? el('button', { class: 'btn main grow', onclick: () => setMode('view') }, 'К обзору') : el('button', { class: 'btn main grow', onclick: () => go(n + 1) }, `К шагу ${next}`, icon(I.right)));
  }
  /* text of a step; ticks: where its mark is kept */
  function words(s, ticks, key, n) {
    const ok = ticks.has(n);
    const fast = s.fast.map(([k, name, q], i) => { const t = `${name} (${q} шт.)`, end = i < s.fast.length - 1 ? ',' : '.'; return [' ', D.fast.some(f => f.kind === k && f.step === s.no) ? t.length < 36 ? el('span', { class: 'nb' }, el('button', { class: 'fs', 'data-kind': k, onclick: () => focusKind(k) }, t), end) : el('button', { class: 'fs', 'data-kind': k, onclick: () => focusKind(k) }, t + end) : t + end]; });      // a long name takes the comma with it, or the comma would start a line
    const extra = s.extra && s.extra.split(/^(Материал:|Крепёж:)/).filter(Boolean);
    return [el('h2', { id: 'title' }, `Шаг ${s.no}. ${s.title}`),
      el('div', { class: 'facts' },
        el('p', { id: 'who' }, el('b', {}, 'Сборщиков:'), ` ${s.people}.`),
        s.parts ? el('p', { id: 'parts' }, el('b', {}, 'Детали:'), ' ', rich(s.parts + '.')) : null,
        s.fast.length ? el('p', { id: 'fast' }, el('b', {}, 'Крепёж:'), fast) : null,
        extra ? el('p', { id: 'extra' }, extra.length > 1 ? [el('b', {}, extra[0]), rich(extra[1])] : rich(s.extra)) : null,
        el('p', { id: 'tools' }, el('b', {}, 'Инструмент:'), ` ${s.tools}.`)),
      el('ol', { class: 'do' }, s.do.map(t => el('li', {}, rich(t)))),
      s.form ? formBlock(s) : null,
      s.norms?.length ? el('dl', { class: 'norms' }, s.norms.map(([a, b]) => [el('dt', {}, rich(a)), el('dd', {}, b)])) : null,
      el('div', { class: 'box check' }, el('p', { id: 'check' }, el('b', {}, 'Контроль:'), ' ', rich(s.check)),
        el('button', { class: 'btn', id: 'ok', 'aria-pressed': ok, onclick: () => { ok ? ticks.delete(n) : ticks.add(n); store.set(key, [...ticks]); render(); } }, ok ? icon(I.ok) : null, ok ? 'Контроль сошёлся' : 'Отметить: сошлось')),
      s.stop ? el('div', { class: 'box stop' }, el('p', { id: 'stop' }, el('b', {}, 'Стоп:'), ' ', rich(s.stop))) : null,
      s.mistake ? el('div', { class: 'box warn' }, el('p', { id: 'mistake' }, el('b', {}, 'Частая ошибка:'), ' ', rich(s.mistake))) : null].filter(Boolean);
  }
  function replay() { clearFocus(false); S.sel = null; S.iso = false; viewName = null; S.mode === 'door' ? Leaf.begin(S.leaf) : startStep(S.step); say(''); home(); render(); }

  /* measurements of the opening, kept on this phone */
  function formBlock(s) {
    const out = [];
    for (let i = 0; i < s.form.length; i += 2) {
      const [name, ...heads] = s.form[i], vals = s.form[i + 1].slice(1), diff = heads.includes('Разница'), keys = heads.filter(h => h && !['Наименьшая', 'Разница', 'Норма'].includes(h));
      const res = el('b', {}), box = el('output', {}, diff ? `Разница, ${vals[vals.length - 1]}` : 'Наименьшая', res);
      const sum = () => {
        const v = keys.map(k => parseFloat(String(form[k] || '').replace(',', '.'))).filter(q => q > 0), full = v.length === keys.length;
        res.textContent = !full ? '—' : fmt(diff ? Math.abs(v[0] - v[1]) : Math.min(...v));
        box.classList.toggle('bad', diff && full && Math.abs(v[0] - v[1]) > P.tol_diag);
      };
      out.push(el('h3', {}, `${name}, мм`), el('div', { class: 'form' }, keys.map(k => el('label', {}, k, el('input', { inputmode: 'decimal', autocomplete: 'off', value: form[k] || '', oninput: e => { form[k] = e.target.value; store.set('form', form); sum(); } }))), box));
      sum();
    }
    return el('div', { id: 'form' }, out);
  }

  function stepsPanel() {
    const go = s => el('li', {}, el('button', { 'aria-current': s.no === S.step ? 'step' : null, onclick: () => { page = 'main'; setStep(s.no); } }, el('b', {}, s.no), el('span', {}, s.title), done.has(s.no) ? icon(I.ok) : ''));
    return [head(`Готово ${done.size} из ${D.steps.length}`), ...D.about.visits.flatMap(([a, b, name]) => {
      const out = [el('h3', {}, name)]; let where = null, ul = null;
      for (const s of D.steps.slice(a - 1, b)) { const w = s.where[s.where.length - 1]; if (w !== where) { where = w; out.push(el('p', { class: 'sub' }, cap1(w))); out.push(ul = el('ul', { class: 'list steps' })); } ul.append(go(s)); }
      return out;
    })];
  }
  const head = t => el('div', { class: 'tag' }, el('h2', {}, t), el('button', { class: 'icon', 'aria-label': 'Закрыть', onclick: () => { S.kind = null; page = 'main'; render(); Stage.touch(); } }, icon(I.close)));

  function draftPanel() { return [head('Черновые размеры'), el('p', { style: 'margin-top:10px' }, D.about.status)]; }

  // ---------------------------------------------------------------- prices: the lines of «Смета»
  const buy = id => { const g = D.shop.goods[id]; return [el('a', { href: g.url, target: '_blank', rel: 'noopener noreferrer' }, g.name), el('small', {}, `${g.price} ₽ / ${g.unit} · ${g.shop}${g.art === '—' ? '' : `, арт. ${g.art}`}`)]; };
  const goods = ids => el('ul', { class: 'goods' }, ids.map(id => el('li', { 'data-good': id }, buy(id))));
  function costsPanel() {
    return [head('Смета материалов'), el('p', { class: 'big', id: 'total' }, `${D.shop.total} ₽`),
      el('p', { class: 'sub' }, `Цены с карточек товаров на ${D.shop.date}, Челябинск. Без работ и доставки. Ссылки открываются только с интернетом.`),
      ...D.shop.stages.flatMap(([name, sum, ids]) => [el('h3', {}, `${name}: ${sum} ₽`), el('ul', { class: 'goods' }, ids.map(id => {
        const g = D.shop.goods[id], more = [g.instead && `вместо ${g.instead}`, g.note].filter(Boolean).join('; ');
        return el('li', { 'data-good': id }, buy(id), el('em', {}, `${g.buy}: ${g.sum} ₽`), more ? el('small', {}, cap1(more)) : null);
      }))])];
  }

  function partPanel() {
    const it = items.get(S.sel), q = D.parts[it.no], list = S.mode === 'door' ? Leaf.of(it.no).filter(i => Leaf.place(S.leaf, i)) : pieces(it.no), k = list.indexOf(it);
    const size = q.W ? `${fmt(q.L)} × ${fmt(q.W)} × ${fmt(q.T)}` : fmt(q.L);
    const edges = Object.entries(q.edges).filter(([, v]) => v), bare = Object.entries(q.edges).filter(([, v]) => !v).map(([n]) => n);
    const turn = d => select(list[(k + d + list.length) % list.length].id, !!S.all);
    const dl = el('dl', { class: 'card' }), add = (t, ...v) => dl.append(el('dt', {}, t), el('dd', {}, v));
    dl.append(el('dt', {}, q.W ? 'Размер' : 'Длина'), el('dd', { class: 'big', id: 'size' }, (it.no === 'Ш-01' ? 'до ' : '') + size));
    if (q.W && q.cut_W !== q.W) add('Раскрой', `${fmt(q.cut_L)} × ${fmt(q.cut_W)}, без кромки ${fmt(P.e_main)}`);
    if (it.inst) add('Кромка', edges.length ? el('ul', { id: 'edges' }, edges.map(([n, v]) => el('li', {}, el('i', { class: v >= 1 ? 'k2' : 'k04' }), `${n} — ${fmt(v)} мм`)), bare.length ? el('li', {}, `${bare.join(', ')} — без кромки`) : null) : el('span', { id: 'edges' }, 'нет'));
    if (it.no === 'Д-01') add('Кромка', el('span', { id: 'edges' }, 'нет: торцы закрыты профилем'));
    if (it.fast.length) add('Крепёж', el('ul', { id: 'fixings' }, it.fast.map(([n, c, w]) => el('li', {}, `${n}, ${c} шт.`, w ? `: ${w}` : ''))));
    else add('Крепёж', el('span', { id: 'fixings' }, it.kind === 'door' ? 'держат профили и рамки' : it.kind === 'back' ? 'монтажный клей' : 'нет'));
    add('Материал', q.material + (q.decor ? '. Код декора ещё не выбран, рисунок условный' : '') + (it.kind === 'door' && it.no !== 'Д-01' || it.kind === 'track' ? '. Сечение снято с чертежа каталога' : it.kind === 'rod' ? '. Форма штанги условная' : ''));
    add('Цена', el('b', { id: 'cost' }, `${q.cost} ₽ за штуку`), it.kind === 'rod' ? '' : ', материал вместе с обрезками');
    add('Купить', goods(q.goods));
    if (q.kg) add('Вес', `до ${q.kg} кг` + (D.inst.some(i => i.of === it.id) ? ' вместе с рёбрами' : ''));
    if (it.kind === 'door') { const k = Leaf.joins(it.no); add('Сборка', el('button', { class: 'fs', id: 'toleaf', onclick: () => setLeaf(k) }, `в цехе, шаг ${D.leaf.steps[k - 1].no}`)); add('Дверь', `до ${D.doors.kg} кг`); }
    add('Надпись', `${D.about.product} / ${it.no}, ${q.mark}`);
    return [el('div', { class: 'tag' }, el('strong', { id: 'no' }, it.no), el('h2', { id: 'name' }, q.name), el('button', { class: 'icon', 'aria-label': 'Закрыть', onclick: unselect }, icon(I.close))),
      el('div', { class: 'turn' }, list.length > 1 ? el('button', { 'aria-label': 'Предыдущая', onclick: () => turn(-1) }, icon(I.left)) : null,
        el('p', { style: list.length > 1 ? '' : 'padding:9px' }, cap1(it.where), list.length > 1 ? el('small', { style: 'display:block' }, `${k + 1} из ${list.length} одинаковых`) : null),
        list.length > 1 ? el('button', { 'aria-label': 'Следующая', onclick: () => turn(1) }, icon(I.right)) : null),
      el('div', { class: 'row', style: 'margin-top:10px' }, S.mode === 'door' ? el('button', { class: 'btn main grow', onclick: () => { setMode('view'); select(it.id); } }, 'Показать в шкафу') : el('button', { class: 'btn main grow', id: 'iso', onclick: () => isolate(!S.iso) }, S.iso ? 'Вернуть в шкаф' : 'Показать отдельно'),
        el('button', { class: 'btn', onclick: () => setStep(it.step) }, `Шаг ${it.step}`)), dl];
  }

  // ---------------------------------------------------------------- search
  let query = '';
  const same = { b: 'б', c: 'с', s: 'с', p: 'п', n: 'п', h: 'н', z: 'з', d: 'д', '—': '-', '–': '-' };
  function norm(t) { t = t.toLowerCase().replace(/ё/g, 'е'); const m = t.match(/\/\s*(.+)$/); return m ? m[1] : t; }
  function matches(no, name) {
    const t = norm(query).trim();
    if (!t) return true;
    const key = [...t].map(c => same[c] || c).join('').match(/^([а-я])\s*-?\s*0*(\d*)$/);
    if (key) return norm(no).startsWith(key[1]) && (!key[2] || String(parseInt(no.split('-')[1], 10)) === key[2]);
    if (/^\d+$/.test(t)) return no.split('-')[1]?.endsWith(t.replace(/^0+/, '')) || false;
    return norm(name).includes(t);
  }
  function findPanel() {
    const box = el('div', {}), fill = () => {
      const parts = Object.values(D.parts).filter(q => matches(q.no, q.name)), hw = D.hardware.filter(h => h.kind && h.kind !== 'rod' && matches('', h.name));
      box.replaceChildren(...[
        parts.length ? el('ul', { class: 'list', id: 'found' }, parts.map(q => el('li', {}, el('button', { onclick: () => pickNo(q.no, true) }, el('b', {}, q.no), el('span', {}, q.name, el('small', {}, q.W ? `${fmt(q.L)} × ${fmt(q.W)} × ${fmt(q.T)}` : fmt(q.L))), el('em', {}, `${q.qty} шт.`))))) : null,
        hw.length ? el('h3', {}, 'Крепёж') : null,
        hw.length ? el('ul', { class: 'list fix' }, hw.map(h => el('li', {}, el('button', { onclick: () => showKind(h) }, el('span', {}, h.name, el('small', {}, `шаги ${h.steps.join(', ')}`)), el('em', {}, `${h.qty} шт.`)), goods(h.goods)))) : null,
        parts.length || hw.length ? null : el('p', { class: 'sub' }, `Детали «${query}» в этом шкафу нет. Номер — буква и две цифры, например П-01.`)].filter(Boolean));
    };
    const input = el('input', { type: 'search', placeholder: 'Номер детали, например П-03', 'aria-label': 'Номер детали или название', autocomplete: 'off', autocapitalize: 'off', spellcheck: 'false', value: query, oninput: e => { query = e.target.value; fill(); }, onkeydown: e => { if (e.key === 'Enter') { box.querySelector('#found button')?.click(); e.target.blur(); } } });
    fill();
    setTimeout(() => page === 'find' && !S.kind && input.focus({ preventScroll: true }));
    return [el('div', { class: 'search' }, input, el('button', { class: 'icon', 'aria-label': 'Закрыть поиск', onclick: () => { query = ''; S.kind = null; page = 'main'; render(); home(); Stage.touch(); } }, icon(I.close))), box];
  }
  /* all pieces of one fastener in the whole wardrobe */
  function showKind(h) {
    if (S.mode !== 'view') setMode('view');
    page = 'find'; S.kind = h.kind; S.sel = S.all = null; render();
    body.classList.add('peek'); layout(); look(() => lookView('iso'));
    toast(`${h.name}: ${h.qty} шт., шаги ${h.steps.join(', ')}`);
  }

  // ---------------------------------------------------------------- messages
  let noteTimer = 0, said = null;
  function say(t) { clearTimeout(noteTimer); if (!t) said = null; note.replaceChildren(...(t ? [el('span', {}, t)] : [])); }
  function toast(t) { say(t); noteTimer = setTimeout(() => say(''), 4200); }
  function saying(sec) { if (said === sec) return; said = sec; say(sec ? `Секция ${sec}: открыто ${fmt(Doors.free(sec, Doors.openFor(sec)))} из ${fmt(D.sections[sec - 1].L)}` : ''); }

  // ---------------------------------------------------------------- handles on the doors and rods
  const pillBox = $('#pills'), dp = [], rp = [];
  function buildPills() {
    D.doors.list.forEach((d, i) => {
      const b = el('button', { 'aria-label': `Дверь ${d.no}: сдвинуть`, 'data-door': d.no }, icon(I.left), String(d.no), icon(I.right));
      let g = null;
      b.addEventListener('pointerdown', e => { b.setPointerCapture(e.pointerId); Tween.stop('doors'); const a = Stage.project(V(S.doors[i], P.D, P.H / 2)), c = Stage.project(V(S.doors[i] + 1000, P.D, P.H / 2)); g = { x: e.clientX, y: e.clientY, ux: (c[0] - a[0]) / 1000, uy: (c[1] - a[1]) / 1000, x0: S.doors[i] }; });
      b.addEventListener('pointermove', e => { if (!g) return; const k = g.ux * g.ux + g.uy * g.uy; Doors.slide(i, g.x0 + ((e.clientX - g.x) * g.ux + (e.clientY - g.y) * g.uy) / Math.max(k, 1e-4)); doors(); });
      for (const t of ['pointerup', 'pointercancel']) b.addEventListener(t, () => { g = null; });
      b.addEventListener('keydown', e => { const k = { ArrowLeft: -60, ArrowRight: 60 }[e.key]; if (k) { Doors.slide(i, S.doors[i] + k); doors(); e.preventDefault(); e.stopPropagation(); } });
      pillBox.append(b); dp.push(b);
    });
    for (const r of D.rods) { const b = el('button', { class: 'rod', onclick: () => Rods.set(r.sec, S.rods[r.sec] < 0.5) }); pillBox.append(b); rp.push([r, b]); }
  }
  let spots = [], fixed = [];                                                 // where the handles and the buttons over the picture stand, for the labels to keep clear of
  function putPill(b, on, at, up, side) {
    if (b.hidden === on) b.hidden = !on;
    if (!on) return;
    const p = Stage.project(at);
    b.style.transform = `translate(${p[0].toFixed(1)}px,${p[1].toFixed(1)}px)`;
    spots.push([p[0] - side, p[1] - up, p[0] + side, p[1] + up]);
  }
  function pills() {
    const front = Math.sin(Stage.cam.th) < 0.93 && Math.cos(Stage.cam.th) > 0.15 && Stage.cam.el < 1.2, plain = !S.iso && !S.kind && S.focus === null && S.explode < 0.01 && !Stage.flying;
    const doorsLive = front && plain && ((S.mode === 'view' && S.doorsOn > 0.9) || (S.mode === 'step' && S.step === D.key.final && S.t >= S.plan.end));
    spots = [];
    dp.forEach((b, i) => { const d = D.doors.list[i]; putPill(b, doorsLive, doorsLive && V(S.doors[i] + P.door_w / 2, d.y[1], P.H * (d.lane ? 0.36 : 0.54)), 23, 33); });
    for (const [r, b] of rp) {
      const on = front && plain && S.mode === 'view' && (S.doorsOn < 0.5 || Doors.free(r.sec) > D.sections[r.sec - 1].L - 1);
      const out = S.rods[r.sec] > 0.5, name = `${out ? 'Задвинуть' : 'Выдвинуть'} штангу, секция ${r.sec}`;
      if (on && b.title !== name) { b.title = name; b.setAttribute('aria-label', name); b.replaceChildren(icon(out ? I.up : I.down)); }
      putPill(b, on, on && V(r.x, r.box[1][1] + S.rods[r.sec] * P.rod_travel, r.box[2][0] - 110), 23, 23);
    }
  }
  const reserve = taken => { taken.push(...fixed, ...spots); };

  // ---------------------------------------------------------------- layout: which part of the screen is free for the picture
  function layout() {
    const wide = getComputedStyle($('#grip')).display === 'none', vh = innerHeight, peek = body.classList.contains('peek');
    let h = 0;
    if (!wide) {
      const full = page === 'main' && S.mode === 'view' ? 0.47 : 0.46;
      h = peek ? 18 + peekHeight() + bar.offsetHeight : Math.round(vh * full);
      body.style.setProperty('--panel', h + 'px');
    } else body.style.setProperty('--panel', '0px');
    $('#grip').setAttribute('aria-label', peek ? 'Развернуть текст' : 'Свернуть текст');
    const tapeH = S.mode === 'step' ? tape.offsetHeight : 0, side = wide ? $('#sheet').offsetWidth : 0;
    const f = { l: side, r: wide ? 96 : 66, t: (wide ? 14 : $('#top').offsetHeight + 4) + capBox.offsetHeight, b: (wide ? 0 : h) + tapeH + (wide ? 14 : 8) }, o = Stage.free;
    fixed = [$('#views'), ...$('#top').children, capBox].filter(e => !e.hidden).map(e => e.getBoundingClientRect()).map(r => [r.left - 2, r.top - 2, r.right + 2, r.bottom + 2]);
    if (f.l !== o.l || f.r !== o.r || f.t !== o.t || f.b !== o.b) { Stage.setFree(f); if (relook && booted) relook(); }
  }
  const peekHeight = () => { const t = panel.querySelector('h1, h2'), q = panel.getBoundingClientRect(); return t ? Math.min(150, t.getBoundingClientRect().bottom - q.top + panel.scrollTop + 12) : 60; };
  function buildGrip() {
    let g = null;
    const grip = $('#grip');
    grip.addEventListener('pointerdown', e => { grip.setPointerCapture(e.pointerId); g = { y: e.clientY }; });
    grip.addEventListener('pointerup', e => { if (!g) return; const d = e.clientY - g.y; g = null; const p = body.classList.contains('peek'); fold(Math.abs(d) < 8 ? !p : d > 0); });
    grip.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { fold(!body.classList.contains('peek')); e.preventDefault(); } });
  }
  function fold(on) { body.classList.toggle('peek', on); panel.scrollTop = 0; layout(); }

  // ---------------------------------------------------------------- touch and mouse on the picture
  function buildTouch() {
    const c = Stage.canvas, on = new Map();
    let g = null, lastTap = 0;
    const two = () => { const [a, b] = [...on.values()]; return { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2, d: Math.hypot(a.x - b.x, a.y - b.y) }; };
    const free = () => { relook = null; if (viewName) { viewName = null; for (const b of document.querySelectorAll('#views [data-view]')) b.setAttribute('aria-pressed', 'false'); } };
    c.addEventListener('pointerdown', e => {
      c.setPointerCapture(e.pointerId); on.set(e.pointerId, { x: e.clientX, y: e.clientY });
      Stage.stop();
      g = on.size === 1 ? { x: e.clientX, y: e.clientY, t: e.timeStamp, far: 0, pan: e.button === 2 || e.button === 1 || e.shiftKey, vx: 0, vy: 0, lt: e.timeStamp } : { ...two(), far: 99, multi: true };
    });
    c.addEventListener('pointermove', e => {
      const p = on.get(e.pointerId);
      if (!p || !g) return;
      const dx = e.clientX - p.x, dy = e.clientY - p.y;
      p.x = e.clientX; p.y = e.clientY;
      if (on.size >= 2) { const n = two(); free(); Stage.pan(n.x - g.x, n.y - g.y); if (n.d > 10 && g.d > 10) Stage.zoom(g.d / n.d, n.x, n.y); Object.assign(g, n); Stage.look(); return; }
      if (g.multi) return;
      g.far = Math.max(g.far, Math.hypot(e.clientX - g.x, e.clientY - g.y));
      if (g.far < 7) return;
      free();
      if (g.pan) Stage.pan(dx, dy);
      else { const dt = Math.max(1, e.timeStamp - g.lt); g.vx = lerp(g.vx, dx * 0.0062 / dt, 0.5); g.vy = lerp(g.vy, dy * 0.0062 / dt, 0.5); g.lt = e.timeStamp; Stage.turn(dx * 0.0062, dy * 0.0062); }
      Stage.look();
    });
    const up = e => {
      if (!on.delete(e.pointerId) || !g) return;
      if (on.size) { g = { ...[...on.values()][0], far: 99, multi: on.size > 1, t: 0, vx: 0, vy: 0, lt: e.timeStamp }; if (on.size > 1) Object.assign(g, two()); return; }
      if (e.type === 'pointerup' && g.far < 7 && e.timeStamp - g.t < 450 && !g.pan) {
        if (e.timeStamp - lastTap < 300) { Stage.zoom(0.55, e.clientX, e.clientY); free(); Stage.look(); lastTap = 0; } else { lastTap = e.timeStamp; tap(e.clientX, e.clientY); }
      } else if (!g.pan && !g.multi && e.timeStamp - g.lt < 50 && !calm) { Stage.spin.x = g.vx; Stage.spin.y = g.vy; Stage.look(); }
      g = null;
    };
    c.addEventListener('pointerup', up); c.addEventListener('pointercancel', up);
    c.addEventListener('contextmenu', e => e.preventDefault());
    c.addEventListener('wheel', e => { e.preventDefault(); Stage.stop(); free(); Stage.zoom(Math.exp(clamp(e.deltaY, -120, 120) * 0.0016), e.clientX, e.clientY); Stage.look(); }, { passive: false });
  }
  const ray = new THREE.Raycaster();
  function pick(x, y) {
    ray.setFromCamera(new THREE.Vector2(x / Stage.vw * 2 - 1, 1 - y / Stage.vh * 2), Stage.camera);
    const meshes = [];
    for (const it of items.values()) if (it.fill > 0.3) { it.grp.updateMatrixWorld(true); it.grp.traverse(m => { if (m.isMesh && m.userData.item) meshes.push(m); }); }
    return ray.intersectObjects(meshes, false)[0]?.object.userData.item || null;
  }
  function tap(x, y) {
    if (S.focus !== null) return clearFocus(true);
    if (S.kind) return;
    const id = pick(x, y);
    if (id === S.sel || (!id && S.iso)) return;
    id ? select(id) : S.sel ? unselect() : null;
  }

  // ---------------------------------------------------------------- start
  function buildViews() {
    const cube = f => `<path class="face" d="${f}"/><path d="M4 7l9-4 9 4v10l-9 4-9-4zM4 7l9 4 9-4M13 11v10"/>`;
    const pic = { iso: '<path d="M4 7l9-4 9 4v10l-9 4-9-4zM4 7l9 4 9-4M13 11v10"/>', front: cube('M4 7l9 4v10l-9-4z'), side: cube('M22 7l-9 4v10l9-4z'), top: cube('M4 7l9-4 9 4-9 4z') };
    const svg = d => { const t = document.createElement('template'); t.innerHTML = `<svg viewBox="0 0 26 24" aria-hidden="true">${d}</svg>`; return t.content.firstChild; };
    for (const [k, t] of [['iso', 'Объём'], ['front', 'Спереди'], ['side', 'Справа'], ['top', 'Сверху']])
      $('#views').append(el('button', { 'data-view': k, onclick: () => { clearFocus(false); viewName = k; look(() => lookView(k)); render(); } }, svg(pic[k]), t));
    $('#views').append(el('button', { id: 'dims', onclick: () => { S.dims = !S.dims; if (relook && S.mode === 'view') relook(); render(); Stage.touch(); } }, svg('<path d="M3 5v14M23 5v14M4 12h18M8 8.5L4 12l4 3.5M18 8.5l4 3.5-4 3.5"/>'), 'Размеры'));
  }
  let booted = false;
  function boot() {
    buildViews(); buildTape(); buildPills(); buildGrip(); buildTouch();
    for (const b of document.querySelectorAll('.seg button')) b.addEventListener('click', () => setMode(b.dataset.mode));
    $('#find').addEventListener('click', () => { clearFocus(false); S.iso = false; S.sel = S.all = null; page = 'find'; body.classList.remove('peek'); render(); Stage.touch(); });
    if (D.about.status) { $('#draft').hidden = false; $('#draft').addEventListener('click', () => { page = 'draft'; S.sel = null; S.iso = false; body.classList.remove('peek'); render(); Stage.touch(); }); }
    if (!Stage.ok) $('#fail').hidden = false;
    addEventListener('keydown', e => {
      if (e.target.matches('input') || e.ctrlKey || e.metaKey || e.altKey) return;
      const k = e.key;
      if (S.mode !== 'view' && (k === 'ArrowRight' || k === 'ArrowLeft')) { go(now() + (k === 'ArrowRight' ? 1 : -1)); e.preventDefault(); }
      else if (k === 'Escape') S.focus !== null ? clearFocus(true) : S.sel ? unselect() : page !== 'main' && (page = 'main', S.kind = null, render(), Stage.touch());
      else if (k === '/') { $('#find').click(); e.preventDefault(); }
      else if ('1234'.includes(k)) $('#views').children[k - 1].click();
    });
    let last = [0, 0];
    const size = () => { if (last[0] === innerWidth && last[1] === innerHeight) return; last = [innerWidth, innerHeight]; Stage.resize(); Overlay.resize(); layout(); if (booted && relook) relook(); };
    addEventListener('resize', size); size();
    addEventListener('hashchange', route);
    const m = route(true);
    if (!m) setMode('view', true);
    putTape(-at[(S.step || 1) - 1]);
    booted = true;
  }
  function route(first) {
    const m = location.hash.match(/^#step=(\d+)$/), d = location.hash.match(/^#door=(\d+)$/), q = decodeURIComponent(location.hash).match(/^#part=(.+)$/);
    if (m && +m[1] !== (S.mode === 'step' ? S.step : 0)) { S.step = clamp(+m[1], 1, D.steps.length); S.mode === 'step' && first !== true ? setStep(S.step) : setMode('step', first === true); return true; }
    if (d && +d[1] !== (S.mode === 'door' ? S.leaf : 0)) { S.leaf = clamp(+d[1], 1, D.leaf.steps.length); S.mode === 'door' && first !== true ? setLeaf(S.leaf) : setMode('door', first === true); return true; }
    if (q && D.parts[q[1]]) { if (first === true) setMode('view', true); pickNo(q[1], true); return true; }
    return false;
  }
  return { boot, toast, saying, again: () => relook && relook(), doors, pills, reserve, layout, select, pick, setStep, setLeaf, setMode, isolate, get page() { return page; } };
})();

/* ---------------------------------------------------------------- go */
Stage.buildRoom();
buildParts();
Batch.build(Fast.build());
buildGlue();
Stage.tickers.push(pose);
Stage.onDraw(() => { Batch.detail(S.focus !== null || Stage.cam.size < 0.8); Overlay.draw(); });
UI.boot();
pose(1000);
Stage.open(on => {
  for (const it of items.values()) if (!it.own) Stage.scene[on ? 'add' : 'remove'](it.grp);
  if (on) for (const m of [glueGroup, ...Batch.meshes, ...Stage.roomMats]) m.visible = true;
});
document.fonts.load('700 16px Sofia', 'Шаг 1').then(() => document.fonts.load('400 16px Golos', 'Шаг 1')).then(() => { Overlay.resize(); UI.layout(); Stage.look(); });
/* for docgen/verify3d.py: the page's own state, read-only use */
window.model = { D, S, items, Fast, Batch, Stage, Doors, Overlay, UI, V };
