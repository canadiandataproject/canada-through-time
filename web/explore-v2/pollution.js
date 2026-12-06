// Pollution: what industrial facilities report releasing to the air, from the National Pollutant Release Inventory
// (Environment and Climate Change Canada), built by pipeline/ingest_pollution.py. Five pollutants, 2002–2025.
// Facility self-reports above thresholds: not all pollution, and who must report changes over time. Both said on screen.
const { Deck, OrbitView, GeoJsonLayer, ScatterplotLayer, TextLayer } = window.deck;
const BASE = document.documentElement.dataset.base || '..';
const J = u => window.__DATA?.[u] ? Promise.resolve(window.__DATA[u]) : fetch(u.replace(/^\.\.\//, BASE + '/')).then(r => { if (!r.ok) throw new Error(u); return r.json(); });
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const T = window.T || ((e) => e), FR = window.LANG === 'fr', LOC = FR ? 'fr-CA' : 'en-CA';
const NUM = (n, d = 0) => n.toLocaleString(LOC, { minimumFractionDigits: d, maximumFractionDigits: d });
const NAME = FR ? { NL: 'Terre-Neuve-et-Labrador', PE: 'Île-du-Prince-Édouard', NS: 'Nouvelle-Écosse', NB: 'Nouveau-Brunswick', QC: 'Québec', ON: 'Ontario', MB: 'Manitoba', SK: 'Saskatchewan', AB: 'Alberta', BC: 'Colombie-Britannique', YT: 'Yukon', NT: 'Territoires du Nord-Ouest', NU: 'Nunavut' }
  : { NL: 'Newfoundland and Labrador', PE: 'Prince Edward Island', NS: 'Nova Scotia', NB: 'New Brunswick', QC: 'Quebec', ON: 'Ontario', MB: 'Manitoba', SK: 'Saskatchewan', AB: 'Alberta', BC: 'British Columbia', YT: 'Yukon', NT: 'Northwest Territories', NU: 'Nunavut' };
const WHAT = { so2: T('Mostly from burning fuel with sulphur in it and from smelting ore. Causes acid rain; irritates lungs.', 'Surtout de la combustion de carburants soufrés et de la fonte du minerai. Cause les pluies acides; irrite les poumons.'),
  nox: T('From burning fuel in engines, turbines, boilers and furnaces. Helps form smog and fine particles.', 'Combustion dans les moteurs, turbines, chaudières et fours. Contribue au smog et aux particules fines.'),
  pm25: T('Particles small enough to reach deep into the lungs: dust, smoke and soot.', 'Particules assez fines pour atteindre le fond des poumons : poussière, fumée et suie.'),
  hg: T('A metal that builds up in fish and in the people who eat them.', 'Un métal qui s’accumule dans les poissons et chez ceux qui les mangent.'),
  pb: T('A metal that harms children’s brain development; mostly from smelters.', 'Un métal nuisible au développement du cerveau des enfants; surtout des fonderies.') };

let D, F = {}, PROV, LAKES, el, deckI, ready, PAL, view;
const S = { k: 'so2', y: null, sel: null };
const css = n => getComputedStyle(document.body).getPropertyValue(n).trim();
const hex = (h, f = '#888888') => { h = (h || f).replace('#', ''); if (h.length === 3) h = h.split('').map(c => c + c).join(''); return [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16)); };
const PAL_DARK = () => { const [r, g, b] = hex(css('--land')); return r * 0.299 + g * 0.587 + b * 0.114 < 128; };
function pal() {
  PAL = { land: hex(css('--land')), line: hex(css('--boundary')), water: hex(css('--ocean')), ink: hex(css('--ink-1')), ink2: hex(css('--ink-2')), halo: hex(css('--halo')), acc: hex(css('--accent')),
    // eight sectors, one fixed set that reads on both themes (no orange): blue, magenta, green, violet, teal, olive, slate, grey
    s: (document.body.classList.contains('dark') || PAL_DARK() ? ['#7FA4FF', '#F07AB4', '#4FD1A5', '#B89BFF', '#4CC9DB', '#B9C96A', '#9AA7BD', '#C9D1DD'] : ['#2F5FE0', '#C42B78', '#13896A', '#7A4FCC', '#0F8597', '#6B7D1F', '#5B6679', '#9099A8']).map(h => hex(h)) };
}
const SUB = () => D.substances.find(s => s.key === S.k);
const YI = () => D.years.indexOf(S.y);
const UNIT = u => u === 'kg' ? 'kg' : T('tonnes', 'tonnes');
const AMT = (v, u) => u === 'kg' ? `${NUM(v, v < 10 ? 1 : 0)} kg` : v >= 1000 ? `${NUM(v)} t` : `${NUM(v, v < 10 ? 1 : 0)} t`;
const load = k => F[k] ||= J(`../data/pollution/${k}.json`).then(d => (F[k] = Promise.resolve(d), d));

function build() {
  el = document.createElement('section'); el.id = 'po'; el.className = 'nbx'; el.hidden = true; el.setAttribute('aria-label', T('Air pollution from industry', 'Pollution de l’air par l’industrie'));
  el.innerHTML = `<header class="nbx-top"><button class="nbx-back" aria-label="${T('Back to the national map', 'Retour à la carte nationale')}">← Canada</button>
    <div class="nbx-title"><span class="kick">${T('Environment · National Pollutant Release Inventory', 'Environnement · Inventaire national des rejets de polluants')}</span><h1>${T('What industry puts in the air', 'Ce que l’industrie rejette dans l’air')}</h1></div>
    <div id="po-modes" role="tablist"></div></header>
  <aside id="po-side" class="nbx-side"></aside>
  <div id="po-map" class="nbx-map" aria-label="${T('Map of reported releases to air', 'Carte des rejets déclarés dans l’air')}"></div>
  <div id="po-legend" class="nbx-legend"></div>
  <div id="po-time" class="nbx-time fi-time"></div>
  <aside id="po-detail" class="nbx-detail"></aside>
  <div id="po-tip" class="nbx-tip" role="tooltip"></div>`;
  document.body.appendChild(el);
  el.querySelector('.nbx-back').onclick = close;
  el.addEventListener('click', async e => {
    const m = e.target.closest('[data-pok]'); if (m) { S.k = m.dataset.pok; S.sel = null; await load(S.k); render(); return; }
    const b = e.target.closest('[data-poy]'); if (b) { S.y = +b.dataset.poy; render(); return; }
    const f = e.target.closest('[data-pof]'); if (f) { S.sel = +f.dataset.pof; fly(D.facilities[S.sel]); render(); return; }
    if (e.target.closest('[data-poclear]')) { S.sel = null; render(); }
  });
  addEventListener('keydown', e => { if (el.hidden) return; if (e.key === 'Escape') { if (S.sel != null) { S.sel = null; render(); } else close(); }
    if ((e.key === 'ArrowLeft' || e.key === 'ArrowRight') && !/INPUT|SELECT|TEXTAREA/.test(document.activeElement?.tagName || '')) { const i = YI() + (e.key === 'ArrowLeft' ? -1 : 1); if (i >= 0 && i < D.years.length) { S.y = D.years[i]; render(); } } });
  addEventListener('resize', () => { if (!el.hidden) fit(); });
}

const B = [3600, 700, 9150, 4300];
function homeView() { const box = el.querySelector('#po-map').getBoundingClientRect(); const w = box.width || innerWidth, h = (box.height || innerHeight) - 120;
  const z = Math.log2(Math.min(w / (B[2] - B[0]), h / (B[3] - B[1])) * 0.98);
  return { target: [(B[0] + B[2]) / 2, (B[1] + B[3]) / 2 - 60 / 2 ** z, 0], zoom: z, rotationX: 90, rotationOrbit: 0, minZoom: z - 0.5, maxZoom: z + 8 }; }
function fit() { if (!deckI) return; view = homeView(); deckI.setProps({ viewState: view }); }
function fly(f) { if (f[0] == null) return; const h = homeView(); view = { ...view, target: [f[0], f[1], 0], zoom: h.zoom + 3, transitionDuration: 900 }; deckI.setProps({ viewState: view }); }

function modes() { const m = el.querySelector('#po-modes'); m.innerHTML = D.substances.map(s => `<button data-pok="${s.key}" role="tab" aria-selected="${s.key === S.k}" class="${s.key === S.k ? 'on' : ''}">${FR ? s.fr : s.en}</button>`).join('');
  const on = m.querySelector('.on'); if (on && m.scrollWidth > m.clientWidth) m.scrollLeft = on.offsetLeft - 16; }   // phone: keep the chosen pollutant in view
function strip() {
  const s = SUB(), mx = Math.max(...s.total), n = D.years.length;
  el.querySelector('#po-time').innerHTML = `<span class="mi-st">${T(`${FR ? s.fr : s.en} reported released to air each year, Canada`, `${FR ? s.fr : s.en} déclarés rejetés dans l’air chaque année, Canada`)}</span>
    <div class="fi-bars" role="group" aria-label="${T('Choose a year', 'Choisissez une année')}">${D.years.map((y, i) => `<button data-poy="${y}" class="${y === S.y ? 'on' : ''}" style="--h:${(s.total[i] / mx * 100).toFixed(1)}%" aria-label="${y}: ${AMT(s.total[i], s.unit)}"><i></i></button>`).join('')}</div>
    <div class="fi-ax">${D.years.map((y, i) => y % 5 === 0 ? `<span style="left:${((i + 0.5) / n * 100).toFixed(2)}%">${y}</span>` : '').join('')}</div>`;
}
const src = () => `<p class="src">${T(`Source: Environment and Climate Change Canada, National Pollutant Release Inventory, bulk data 1993–${D.years.at(-1)} (Open Government Licence – Canada). Releases to air only, as facilities report them. Sector groups are this project’s.`,
  `Source : Environnement et Changement climatique Canada, Inventaire national des rejets de polluants, données en vrac 1993–${D.years.at(-1)} (Licence du gouvernement ouvert – Canada). Rejets dans l’air seulement, tels que déclarés par les installations. Regroupements de secteurs : ceux du projet.`)}</p>`;
function bars(rows, fmt, cols) { const mx = Math.max(1e-9, ...rows.map(r => r[1])); return `<div class="fi-prov">${rows.map(([l, v], i) => `<div><span>${l}</span><b style="--w:${(v / mx * 100).toFixed(1)}%${cols ? `;background:rgb(${cols[i]})` : ''}"></b><em>${fmt(v)}</em></div>`).join('')}</div>`; }
async function side() {
  const s = SUB(), i = YI(), d = await load(S.k), rows = d.rows[i], tot = s.total[i], t0 = s.total[0], u = s.unit;
  const prov = {}, sec = {}; for (const [fi, v] of rows) { const f = D.facilities[fi]; const p = D.provinces[f[5]] || '?'; prov[p] = (prov[p] || 0) + v; sec[f[6]] = (sec[f[6]] || 0) + v; }
  const pr = Object.entries(prov).filter(([p]) => NAME[p]).sort((a, b) => b[1] - a[1]).slice(0, 8);
  const sc = Object.entries(sec).sort((a, b) => b[1] - a[1]);
  const top = rows.slice(0, 10), share = top.slice(0, 10).reduce((a, r) => a + r[1], 0) / (tot || 1);
  const ch = (tot - t0) / t0;
  el.querySelector('#po-side').innerHTML = `<h2>${S.y}</h2>
    <div class="big"><b>${AMT(tot, u)}</b><span>${T(`of ${(FR ? s.fr : s.en).toLowerCase()} reported released to air by ${NUM(s.n[i])} facilities`, `de ${(FR ? s.fr : s.en).toLowerCase()} déclarés rejetés dans l’air par ${NUM(s.n[i])} installations`)}</span></div>
    ${i ? `<p class="rng">${T(`${ch < 0 ? `${NUM(Math.round(-ch * 100))}% less` : `${NUM(Math.round(ch * 100))}% more`} than in ${D.years[0]} (${AMT(t0, u)} from ${NUM(s.n[0])} facilities).`, `${ch < 0 ? `${NUM(Math.round(-ch * 100))} % de moins` : `${NUM(Math.round(ch * 100))} % de plus`} qu’en ${D.years[0]} (${AMT(t0, u)} de ${NUM(s.n[0])} installations).`)}</p>` : ''}
    <p class="q">${WHAT[S.k]}</p>
    <h4>${T('The ten biggest emitters', 'Les dix plus grands émetteurs')} <small>${T(`${NUM(Math.round(share * 100))}% of the total`, `${NUM(Math.round(share * 100))} % du total`)}</small></h4>
    <div class="wa-list po-list">${top.map(([fi, v]) => { const f = D.facilities[fi]; return `<button data-pof="${fi}" class="${S.sel === fi ? 'on' : ''}"><span>${esc(f[2] || f[3])}<i>${esc(f[3])}${f[4] ? ' · ' + esc(f[4]) : ''}${NAME[D.provinces[f[5]]] ? ', ' + D.provinces[f[5]] : ''}</i></span><b>${AMT(v, u)}</b></button>`; }).join('')}</div>
    <h4>${T('By industry', 'Par secteur')}</h4>${bars(sc.map(([k, v]) => [FR ? D.sectors[k][2] : D.sectors[k][1], v]), v => AMT(v, u), sc.map(([k]) => PAL.s[k]))}
    <h4>${T('By province and territory', 'Par province et territoire')}</h4>${bars(pr.map(([p, v]) => [NAME[p], v]), v => AMT(v, u))}
    <p class="def">${T('These are reports from industrial facilities above set thresholds. Cars, homes, farms, wildfires and small sources are not in it, so this is not all the pollution in the air. Who has to report has changed over the years (more oil and gas sites, for one), so totals across years mix real change with changes in reporting.', 'Ce sont des déclarations d’installations industrielles au-dessus de seuils fixés. Les véhicules, maisons, fermes, feux de forêt et petites sources n’y sont pas : ce n’est pas toute la pollution de l’air. Les règles de déclaration ont changé au fil des ans (plus de sites pétroliers et gaziers, par exemple) : les totaux d’une année à l’autre mêlent vrais changements et changements de déclaration.')}</p>` + src();
}
async function detail() {
  const box = el.querySelector('#po-detail');
  if (S.sel == null) { box.innerHTML = `<h3>${T('Tap a facility', 'Touchez une installation')}</h3><p class="hint">${T('Each dot is one facility; its size is what it reported releasing that year, and its colour is its industry. Tap the bars below the map, or use ← →, to change the year.', 'Chaque point est une installation; sa taille est ce qu’elle a déclaré rejeter cette année-là, sa couleur son secteur. Touchez les barres sous la carte, ou utilisez ← →, pour changer d’année.')}</p>`; return; }
  const f = D.facilities[S.sel], s = SUB(), d = await load(S.k);
  const ser = d.rows.map(r => (r.find(p => p[0] === S.sel) || [0, null])[1]), mx = Math.max(1e-9, ...ser.map(v => v || 0));
  const cur = ser[YI()];
  box.innerHTML = `<div class="dt-h"><div><span class="kick">${esc(f[4])}${NAME[D.provinces[f[5]]] ? ', ' + NAME[D.provinces[f[5]]] : ''} · ${FR ? D.sectors[f[6]][2] : D.sectors[f[6]][1]}</span><h3>${esc(f[2] || f[3])}</h3></div><button data-poclear aria-label="${T('Close', 'Fermer')}">×</button></div>
    <div class="dt-pop"><b>${cur == null ? T('not reported', 'non déclaré') : AMT(cur, s.unit)}</b> ${T(`of ${(FR ? s.fr : s.en).toLowerCase()} in ${S.y}`, `de ${(FR ? s.fr : s.en).toLowerCase()} en ${S.y}`)}</div>
    <div class="po-spark" aria-label="${T('Reported each year', 'Déclaré chaque année')}">${ser.map((v, i) => `<i class="${v == null ? 'z' : ''}${D.years[i] === S.y ? ' on' : ''}" style="--h:${v == null ? 0 : Math.max(2, v / mx * 100).toFixed(1)}%" title="${D.years[i]}: ${v == null ? T('not reported', 'non déclaré') : AMT(v, s.unit)}"></i>`).join('')}</div>
    <div class="po-ax"><span>${D.years[0]}</span><span>${D.years.at(-1)}</span></div>
    <dl class="wa-dl"><dt>${T('Company', 'Entreprise')}</dt><dd>${esc(f[3])}</dd><dt>${T('NPRI number', 'Numéro INRP')}</dt><dd>${f[7]}</dd></dl>
    <p class="def">${T('A gap is a year with no report of this pollutant: the facility was below the threshold, closed, or did not report. It is not a zero.', 'Un trou est une année sans déclaration de ce polluant : installation sous le seuil, fermée ou non déclarante. Ce n’est pas un zéro.')}</p>`;
}
function legend() {
  const s = SUB();
  el.querySelector('#po-legend').innerHTML = `<div class="lg-t">${FR ? s.fr : s.en}, ${S.y}</div>
    <div class="lg2">${D.sectors.map((x, k) => `<span><i class="dot" style="background:rgb(${PAL.s[k]})"></i>${FR ? x[2] : x[1]}</span>`).join('')}</div><div class="lg-n">${T('Dot size: amount released', 'Taille : quantité rejetée')}</div>`;
}
async function layers() {
  const d = await load(S.k), rows = d.rows[YI()].filter(r => D.facilities[r[0]][0] != null), mx = Math.max(1e-9, ...d.rows.flat().map(r => r[1])), key = [S.k, S.y, S.sel, PAL.acc.join()].join('|');
  const rad = v => 2 + 30 * Math.sqrt(v / mx);
  const sel = S.sel != null ? D.facilities[S.sel] : null;
  return [new GeoJsonLayer({ id: 'land', data: PROV, filled: true, stroked: true, getFillColor: [...PAL.land, 255], getLineColor: [...PAL.line, 110], lineWidthUnits: 'pixels', getLineWidth: 0.8, updateTriggers: { getFillColor: key, getLineColor: key } }),
    new GeoJsonLayer({ id: 'lakes', data: LAKES, filled: true, stroked: false, getFillColor: [...PAL.water, 255], updateTriggers: { getFillColor: key } }),
    new ScatterplotLayer({ id: 'fac', data: [...rows].reverse(), pickable: true, getPosition: r => [D.facilities[r[0]][0], D.facilities[r[0]][1], 0], radiusUnits: 'pixels', getRadius: r => rad(r[1]),
      getFillColor: r => [...PAL.s[D.facilities[r[0]][6]], S.sel === r[0] ? 255 : 170], stroked: true, getLineColor: r => S.sel === r[0] ? [...PAL.ink, 255] : [...PAL.halo, 200], lineWidthUnits: 'pixels', getLineWidth: r => S.sel === r[0] ? 2.5 : 0.7,
      parameters: { depthTest: false }, updateTriggers: { getFillColor: key, getLineColor: key, getLineWidth: key, getRadius: key } }),
    ...(sel && sel[0] != null ? [new TextLayer({ id: 'po-lab', data: [sel], getPosition: f => [f[0], f[1], 0], getText: f => f[2] || f[3], getSize: 13, getColor: [...PAL.ink, 255], getPixelOffset: [0, -18],
      fontFamily: (css('--font-ui').split(',')[0].replace(/"/g, '').trim() || 'sans-serif'), fontWeight: 600, outlineWidth: 5, outlineColor: [...PAL.halo, 235], fontSettings: { sdf: true }, characterSet: 'auto', parameters: { depthTest: false } })] : [])];
}
function tip({ object: r, x, y }) {
  const t = el.querySelector('#po-tip'); if (!r) { t.style.display = 'none'; return; }
  const f = D.facilities[r[0]]; t.innerHTML = `<b>${esc(f[2] || f[3])}</b><span>${AMT(r[1], SUB().unit)} · ${esc(f[4])}</span>`;
  t.style.display = 'block'; t.style.left = x + 14 + 'px'; t.style.top = y + 14 + 'px';
}
async function render() { pal(); modes(); strip(); legend(); await Promise.all([side(), detail()]); deckI.setProps({ layers: await layers() }); el.querySelector('#po-map').style.background = `rgb(${PAL.water})`; writeHash(); }
function writeHash() { const h = `#po=${S.k}/${S.y}`; if (location.hash !== h) history.replaceState(null, '', h); }
function readHash() { const h = decodeURIComponent(location.hash); if (!h.startsWith('#po=')) return; const [k, y] = h.slice(4).split('/'); if (D.substances.some(s => s.key === k)) S.k = k; if (D.years.includes(+y)) S.y = +y; }
let prevHash = '';
async function open(opts = {}) {
  if (!el) build();
  if (!location.hash.startsWith('#po=')) prevHash = location.hash;
  el.hidden = false; document.body.classList.add('nb-on');
  if (!ready) ready = Promise.all([J('../data/pollution/index.json'), J('../data/provinces.geojson'), J('../data/lakes.geojson')]).then(([d, p, l]) => {
    D = d; const km = fc => { const c = x => typeof x[0] === 'number' ? [x[0] / 1e3, x[1] / 1e3] : x.map(c); return { ...fc, features: fc.features.map(f => ({ ...f, geometry: { ...f.geometry, coordinates: c(f.geometry.coordinates) } })) }; };
    PROV = km(p); LAKES = km(l); });
  await ready; if (S.y == null) S.y = D.years.at(-1); readHash(); if (opts.k) S.k = opts.k; await load(S.k);
  if (!deckI) deckI = new Deck({ parent: el.querySelector('#po-map'), views: new OrbitView({ orbitAxis: 'Z', fovy: 30 }), controller: { doubleClickZoom: true, dragRotate: false }, viewState: homeView(),
    onViewStateChange: ({ viewState }) => { view = { ...viewState, target: [Math.max(B[0], Math.min(B[2], viewState.target[0])), Math.max(B[1] - 300, Math.min(B[3], viewState.target[1])), 0] }; deckI.setProps({ viewState: view }); },
    getCursor: ({ isHovering }) => isHovering ? 'pointer' : 'grab', onHover: tip, onClick: info => { if (!info.object) return; S.sel = info.object[0]; render(); }, style: { position: 'absolute', inset: 0 } });
  (window.__decks ||= {}).po = deckI; window.MAPBTNS?.(el.querySelector('#po-map'), () => deckI, fit);
  await render(); requestAnimationFrame(fit);
}
function close() { el.hidden = true; document.body.classList.remove('nb-on'); history.replaceState(null, '', prevHash || location.pathname + location.search); dispatchEvent(new Event('nb-close')); }
window.POLLUTION = { open, close, get state() { return S; }, get data() { return D; } };
if (location.hash.startsWith('#po=')) open();
