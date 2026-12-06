// Storms: Atlantic hurricanes and tropical storms that came within 100 km of Canada's land (NOAA HURDAT2, 1851–2025),
// built by pipeline/ingest_storms.py. Tracks are NOAA's six-hourly centre positions; colour and width follow NOAA's
// status and maximum wind. The 100 km rule is this project's, said on screen; landfalls are NOAA's own records.
const { Deck, OrbitView, GeoJsonLayer, LineLayer, PathLayer, TextLayer } = window.deck;
const BASE = document.documentElement.dataset.base || '..';
const J = u => window.__DATA?.[u] ? Promise.resolve(window.__DATA[u]) : fetch(u.replace(/^\.\.\//, BASE + '/')).then(r => { if (!r.ok) throw new Error(u); return r.json(); });
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const T = window.T || ((e) => e), FR = window.LANG === 'fr', LOC = FR ? 'fr-CA' : 'en-CA';
const NUM = n => n.toLocaleString(LOC);
const KMH = kt => Math.round(kt * 1.852 / 5) * 5;   // knots to km/h, to the nearest 5
const NAME = FR ? { NL: 'Terre-Neuve-et-Labrador', PE: 'Île-du-Prince-Édouard', NS: 'Nouvelle-Écosse', NB: 'Nouveau-Brunswick', QC: 'Québec', ON: 'Ontario', MB: 'Manitoba', SK: 'Saskatchewan', AB: 'Alberta', BC: 'Colombie-Britannique', YT: 'Yukon', NT: 'T.N.-O.', NU: 'Nunavut' }
  : { NL: 'Newfoundland and Labrador', PE: 'Prince Edward Island', NS: 'Nova Scotia', NB: 'New Brunswick', QC: 'Quebec', ON: 'Ontario', MB: 'Manitoba', SK: 'Saskatchewan', AB: 'Alberta', BC: 'British Columbia', YT: 'Yukon', NT: 'N.W.T.', NU: 'Nunavut' };
const MON = FR ? ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juill.', 'août', 'sept.', 'oct.', 'nov.', 'déc.'] : ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const DATE = d => FR ? `${+d.slice(6, 8)} ${MON[+d.slice(4, 6) - 1]} ${d.slice(0, 4)}` : `${MON[+d.slice(4, 6) - 1]} ${+d.slice(6, 8)}, ${d.slice(0, 4)}`;
// NOAA status codes, grouped for colour
const ST = { HU: T('hurricane', 'ouragan'), TS: T('tropical storm', 'tempête tropicale'), TD: T('tropical depression', 'dépression tropicale'), EX: T('post-tropical', 'post-tropical'),
  SS: T('subtropical storm', 'tempête subtropicale'), SD: T('subtropical depression', 'dépression subtropicale'), LO: T('low', 'dépression'), WV: T('tropical wave', 'onde tropicale'), DB: T('disturbance', 'perturbation') };
const GRP = st => st === 'HU' ? 'hu' : st === 'TS' || st === 'SS' ? 'ts' : st === 'EX' ? 'ex' : 'lo';

let D, LAND, OTHER, LAKES, el, deckI, ready, PAL, view, segs = [];
const S = { y: null, sel: null, since: 1950 };
const css = n => getComputedStyle(document.body).getPropertyValue(n).trim();
const hex = h => { h = h.replace('#', ''); if (h.length === 3) h = h.split('').map(c => c + c).join(''); return [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16)); };
function pal() { PAL = { land: hex(css('--land')), dim: hex(css('--land-dim')), line: hex(css('--boundary')), water: hex(css('--ocean')), ink: hex(css('--ink-1')), ink3: hex(css('--ink-3')), halo: hex(css('--halo')),
  hu: hex(css('--warm-4')), ts: hex(css('--warm-2')), ex: hex(css('--cat-1')), lo: hex(css('--neutral')) }; }
const yi = y => y - D.years[0];
const shownStorms = () => D.storms.filter(s => S.y ? s.year === S.y : s.year >= S.since);

function build() {
  el = document.createElement('section'); el.id = 'hu'; el.className = 'nbx'; el.hidden = true; el.setAttribute('aria-label', T('Storms that reached Canada', 'Tempêtes qui ont atteint le Canada'));
  el.innerHTML = `<header class="nbx-top"><button class="nbx-back" aria-label="${T('Back to the national map', 'Retour à la carte nationale')}">← Canada</button>
    <div class="nbx-title"><span class="kick">${T('Climate and land · NOAA hurricane database', 'Climat et territoire · base de données des ouragans de la NOAA')}</span><h1>${T('Storms that reached Canada', 'Les tempêtes qui ont atteint le Canada')}</h1></div>
    <div id="hu-modes" role="tablist"></div></header>
  <aside id="hu-side" class="nbx-side"></aside>
  <div id="hu-map" class="nbx-map" aria-label="${T('Map of storm tracks near Canada', 'Carte des trajectoires de tempêtes près du Canada')}"></div>
  <div id="hu-legend" class="nbx-legend"></div>
  <div id="hu-time" class="nbx-time fi-time"></div>
  <aside id="hu-detail" class="nbx-detail"></aside>
  <div id="hu-tip" class="nbx-tip" role="tooltip"></div>`;
  document.body.appendChild(el);
  el.querySelector('.nbx-back').onclick = close;
  el.addEventListener('click', e => {
    const m = e.target.closest('[data-husince]'); if (m) { S.since = +m.dataset.husince; S.y = null; S.sel = null; render(); return; }
    const b = e.target.closest('[data-huy]'); if (b) { const y = +b.dataset.huy; S.y = S.y === y ? null : y; S.sel = null; render(); return; }
    const g = e.target.closest('[data-huid]'); if (g) { S.sel = D.storms.find(s => s.id === g.dataset.huid) || null; if (S.sel && S.sel.year < S.since && !S.y) S.since = 1851; render(); return; }
    if (e.target.closest('[data-huclear]')) { S.sel = null; render(); }
  });
  addEventListener('keydown', e => { if (el.hidden) return; if (e.key === 'Escape') { if (S.sel) { S.sel = null; render(); } else if (S.y) { S.y = null; render(); } else close(); } });
  addEventListener('resize', () => { if (!el.hidden) fit(); });
}
const MODES = [[1950, T('Since 1950', 'Depuis 1950')], [1851, T('Since 1851', 'Depuis 1851')]];

const B = [6650, 150, 9950, 3050];   // km: the Great Lakes to the open Atlantic east of Newfoundland, Cape Cod to Labrador
function homeView() { const box = el.querySelector('#hu-map').getBoundingClientRect(); const w = box.width || innerWidth, h = (box.height || innerHeight) - 120;
  const z = Math.log2(Math.min(w / (B[2] - B[0]), h / (B[3] - B[1])) * 0.98);
  return { target: [(B[0] + B[2]) / 2, (B[1] + B[3]) / 2 - 60 / 2 ** z, 0], zoom: z, rotationX: 90, rotationOrbit: 0, minZoom: z - 0.6, maxZoom: z + 6 }; }
function fit() { if (!deckI) return; view = homeView(); deckI.setProps({ viewState: view }); }

function modes() { el.querySelector('#hu-modes').innerHTML = MODES.map(([k, l]) => `<button data-husince="${k}" role="tab" aria-selected="${!S.y && S.since === k}" class="${!S.y && S.since === k ? 'on' : ''}">${l}</button>`).join(''); }
function strip() {
  const t = el.querySelector('#hu-time'), ys = D.years.filter(y => y >= S.since || y === S.y), mx = Math.max(...ys.map(y => D.n_by_year[yi(y)]), 1), n = ys.length;
  t.innerHTML = `<div class="fi-bars" role="group" aria-label="${T('Storms that reached Canada each year; choose a year', 'Tempêtes qui ont atteint le Canada chaque année; choisissez une année')}">${ys.map(y => `<button data-huy="${y}" class="${y === S.y ? 'on' : ''}" style="--h:${(D.n_by_year[yi(y)] / mx * 100).toFixed(1)}%" title="${y}: ${D.n_by_year[yi(y)]}" aria-label="${y}: ${D.n_by_year[yi(y)]}"><i></i></button>`).join('')}</div>
    <div class="fi-ax hu-ax">${[ys[0], ...[1875, 1900, 1925, 1950, 1975, 2000].filter(y => y > ys[0] + 6 && y < ys.at(-1) - 6), ys.at(-1)].map(y => `<span style="left:${((ys.indexOf(y) + 0.5) / n * 100).toFixed(2)}%">${y}</span>`).join('')}</div>`;
}
function side() {
  const box = el.querySelector('#hu-side'), L = shownStorms(), from = S.y || S.since, hu = L.filter(s => s.near.st === 'HU'), lf = L.filter(s => s.landfall.length);
  const byP = {}; for (const s of L) byP[s.near.g] = (byP[s.near.g] || 0) + 1; const prov = Object.entries(byP).sort((a, b) => b[1] - a[1]), pm = prov[0]?.[1] || 1;
  const low = L.filter(s => s.near_min_mb).sort((a, b) => a.near_min_mb - b.near_min_mb).slice(0, 6);
  const row = s => `<button data-huid="${s.id}" class="${S.sel === s ? 'on' : ''}"><span>${esc(s.name || T('Unnamed', 'Sans nom'))} <i>${s.year} · ${NAME[s.near.g]}</i></span><b>${s.near_min_mb} mb</b></button>`;
  const dec = []; for (let d0 = Math.floor(from / 10) * 10; d0 <= D.years.at(-1); d0 += 10) { const ys = D.years.filter(y => y >= Math.max(d0, from) && y < d0 + 10); if (ys.length) dec.push([d0, ys.reduce((a, y) => a + D.n_by_year[yi(y)], 0), ys.length]); }
  const dm = Math.max(...dec.map(d => d[1]), 1);
  box.innerHTML = `<h2>${S.y ? `${S.y}: ${L.length} ${L.length === 1 ? T('storm', 'tempête') : T('storms', 'tempêtes')}` : T(`${NUM(L.length)} storms since ${from}`, `${NUM(L.length)} tempêtes depuis ${from}`)}</h2>
    <p class="q">${T(`Atlantic hurricanes and tropical storms whose centre came within ${D.near_km} km of Canada’s land.`, `Ouragans et tempêtes tropicales de l’Atlantique dont le centre est passé à moins de ${D.near_km} km des terres du Canada.`)}</p>
    <div class="hu-nums"><div><b>${NUM(hu.length)}</b><span>${T('still hurricanes when they got here', 'encore des ouragans en arrivant ici')}</span></div><div><b>${NUM(lf.length)}</b><span>${T('made landfall (NOAA records)', 'ont touché terre (relevés de la NOAA)')}</span></div></div>
    ${!S.y && dec.length > 1 ? `<h4>${T('Per decade', 'Par décennie')}</h4><div class="fi-dec">${dec.map(([d0, n, k]) => `<div><span>${d0}s${k < 10 ? `<i>${T(` (${k} yrs)`, ` (${k} ans)`)}</i>` : ''}</span><b style="--w:${(n / dm * 100).toFixed(1)}%"></b><em>${n}</em></div>`).join('')}</div>` : ''}
    ${low.length ? `<h4>${T('Deepest near Canada', 'Les plus creuses près du Canada')} <small>${T('lowest central pressure within 100 km; lower is stronger', 'pression centrale la plus basse à moins de 100 km; plus bas = plus fort')}</small></h4><div class="wa-list">${low.map(row).join('')}</div>` : ''}
    <h4>${T('Where they came closest', 'Où elles se sont le plus approchées')} <small>${T('province nearest the storm at its strongest here', 'province la plus proche de la tempête à son plus fort ici')}</small></h4>
    <div class="fi-prov">${prov.slice(0, 7).map(([g, n]) => `<div><span>${NAME[g]}</span><b style="--w:${(n / pm * 100).toFixed(1)}%"></b><em>${n}</em></div>`).join('')}</div>
    <p class="src">${T(`Source: NOAA National Hurricane Center, Atlantic hurricane database HURDAT2 (1851–2025 file of Sep 23, 2026; public domain). Counted when any six-hourly centre position was within ${D.near_km} km of Canada’s land (this project’s rule, not an official count). Strength is the storm’s maximum sustained wind at its centre, not what any one place felt. Before weather satellites (about 1966) storms far from ships and coasts were often missed.`,
      `Source : National Hurricane Center de la NOAA, base de données HURDAT2 des ouragans de l’Atlantique (fichier 1851–2025 du 23 sept. 2026; domaine public). Comptée quand une position du centre (aux six heures) était à moins de ${D.near_km} km des terres du Canada (règle de ce projet, pas un décompte officiel). La force est le vent maximal soutenu au centre, pas ce qu’un lieu a ressenti. Avant les satellites météo (vers 1966), des tempêtes loin des navires et des côtes étaient souvent manquées.`)}</p>`;
}
function detail() {
  const box = el.querySelector('#hu-detail'), s = S.sel;
  if (!s) { box.innerHTML = `<h3>${T('Tap a storm', 'Touchez une tempête')}</h3><p class="hint">${T('Each line is one storm’s path, coloured by what it was at that point: hurricane, tropical storm or post-tropical. Tap a bar below the map to see one year.', 'Chaque ligne est la trajectoire d’une tempête, colorée selon ce qu’elle était à ce point : ouragan, tempête tropicale ou post-tropicale. Touchez une barre sous la carte pour voir une année.')}</p>`; return; }
  const n = s.near, over = n.km === 0;
  box.innerHTML = `<div class="dt-h"><div><span class="kick">${s.year} · ${NAME[n.g]}</span><h3>${esc(s.name || T('Unnamed storm', 'Tempête sans nom'))}</h3></div><button data-huclear aria-label="${T('Close', 'Fermer')}">×</button></div>
    <div class="dt-pop"><b>${KMH(n.kt)} km/h</b> ${T(`winds at its strongest near Canada (${ST[n.st] || n.st})`, `de vents à son plus fort près du Canada (${ST[n.st] || n.st})`)}</div>
    <dl class="wa-dl"><dt>${T('When', 'Quand')}</dt><dd>${DATE(n.date)}</dd>
      <dt>${T('Closest to land', 'Distance des terres')}</dt><dd>${over ? T('its centre passed over land', 'son centre est passé au-dessus des terres') : `${n.km} km`}</dd>
      ${s.near_min_mb ? `<dt>${T('Lowest pressure here', 'Pression la plus basse ici')}</dt><dd>${s.near_min_mb} mb</dd>` : ''}
      <dt>${T('NOAA landfall', 'Arrivée sur terre (NOAA)')}</dt><dd>${s.landfall.length ? s.landfall.map(l => `${DATE(l.date)}, ${NAME[l.g]} · ${ST[l.st] || l.st}, ${KMH(l.kt)} km/h`).join('<br>') : T('none recorded in Canada', 'aucune enregistrée au Canada')}</dd>
      <dt>${T('Peak, anywhere', 'Sommet, n’importe où')}</dt><dd>${ST[s.peak_st] || s.peak_st}, ${KMH(s.peak_kt)} km/h</dd>
      <dt>${T('Lifetime', 'Durée de vie')}</dt><dd>${DATE(s.start)} – ${DATE(s.end)}</dd></dl>`;
}
function legend() {
  el.querySelector('#hu-legend').innerHTML = `<div class="lg-t">${T('What the storm was at each point', 'Ce qu’était la tempête à chaque point')}</div>
    <div class="lg2">${[['hu', T('hurricane', 'ouragan')], ['ts', T('tropical storm', 'tempête tropicale')], ['ex', T('post-tropical', 'post-tropicale')], ['lo', T('weaker', 'plus faible')]].map(([k, l]) => `<span><i style="background:rgb(${PAL[k]})"></i>${l}</span>`).join('')}</div>
    <div class="lg-n">${T('Thicker line = stronger wind. Thin outline = 100 km from Canada’s land.', 'Ligne plus épaisse = vent plus fort. Contour fin = 100 km des terres du Canada.')}</div>`;
}
function buildSegs() { segs = []; for (const s of D.storms) for (let i = 1; i < s.track.length; i++) { const a = s.track[i - 1], b = s.track[i]; if (Math.hypot(a[0] - b[0], a[1] - b[1]) > 900) continue; segs.push({ s, a, b }); } }
function layers() {
  const L = shownStorms(), on = new Set(L), key = [S.y, S.since, S.sel && S.sel.id, PAL.hu.join()].join('|');
  const data = segs.filter(g => on.has(g.s)), hi = S.sel, w = kt => Math.max(0.7, Math.min(4.5, (kt - 20) / 22 + 0.7)) * (S.y || hi ? 1.3 : 1);
  const col = g => [...PAL[GRP(D.status_codes[g.b[2]])], hi ? (g.s === hi ? 255 : 30) : S.y ? 235 : (S.since < 1950 ? 55 : 75)];
  return [new GeoJsonLayer({ id: 'other', data: OTHER, filled: true, stroked: false, getFillColor: [...PAL.dim, 255], updateTriggers: { getFillColor: key } }),
    new GeoJsonLayer({ id: 'land', data: LAND, filled: true, stroked: true, getFillColor: [...PAL.land, 255], getLineColor: [...PAL.line, 110], lineWidthUnits: 'pixels', getLineWidth: 0.8, updateTriggers: { getFillColor: key } }),
    new GeoJsonLayer({ id: 'lakes', data: LAKES, filled: true, stroked: false, getFillColor: [...PAL.water, 255], updateTriggers: { getFillColor: key } }),
    new PathLayer({ id: 'zone', data: D.zone, getPath: r => r, getColor: [...PAL.ink3, 160], getWidth: 1.2, widthUnits: 'pixels', parameters: { depthTest: false }, updateTriggers: { getColor: key } }),
    new LineLayer({ id: 'tracks', data: data.filter(g => g.s !== hi), pickable: true, getSourcePosition: g => [g.a[0], g.a[1], 0], getTargetPosition: g => [g.b[0], g.b[1], 0], getColor: col,
      getWidth: g => w(g.b[3]), widthUnits: 'pixels', parameters: { depthTest: false }, updateTriggers: { getColor: key } }),
    ...(hi ? [new LineLayer({ id: 'sel', data: data.filter(g => g.s === hi), pickable: true, getSourcePosition: g => [g.a[0], g.a[1], 0], getTargetPosition: g => [g.b[0], g.b[1], 0], getColor: col,
      getWidth: g => w(g.b[3]) + 1.5, widthUnits: 'pixels', parameters: { depthTest: false }, updateTriggers: { getColor: key } }),
      new TextLayer({ id: 'sel-lab', data: [hi], getPosition: s => { const t = s.track.reduce((b, p) => (p[3] >= b[3] ? p : b)); return [t[0], t[1], 0]; }, getText: s => `${s.name || T('Unnamed', 'Sans nom')} ${s.year}`, getSize: 14, getColor: [...PAL.ink, 255], getPixelOffset: [0, -16],
        fontFamily: (css('--font-ui').split(',')[0].replace(/"/g, '').trim() || 'sans-serif'), fontWeight: 700, outlineWidth: 5, outlineColor: [...PAL.halo, 235], fontSettings: { sdf: true }, characterSet: 'auto', parameters: { depthTest: false } })] : [])];
}
function tip({ object, x, y }) {
  const t = el.querySelector('#hu-tip'); if (!object) { t.style.display = 'none'; return; }
  const s = object.s; t.innerHTML = `<b>${esc(s.name || T('Unnamed', 'Sans nom'))} · ${s.year}</b><span>${ST[D.status_codes[object.b[2]]] || ''}, ${KMH(object.b[3])} km/h</span>`;
  t.style.display = 'block'; t.style.left = x + 14 + 'px'; t.style.top = y + 14 + 'px';
}
function render() { pal(); modes(); strip(); side(); detail(); legend(); deckI.setProps({ layers: layers() }); el.querySelector('#hu-map').style.background = `rgb(${PAL.water})`; writeHash(); }
function writeHash() { const h = `#hu=${S.sel ? S.sel.id : S.y || S.since}`; if (location.hash !== h) history.replaceState(null, '', h); }
function readHash() { const h = decodeURIComponent(location.hash); if (!h.startsWith('#hu=')) return; const v = h.slice(4).split('/')[0];
  if (/^AL\d{6}$/.test(v)) { S.sel = D.storms.find(s => s.id === v) || null; if (S.sel && S.sel.year < 1950) S.since = 1851; }
  else if (+v === 1851 || +v === 1950) { S.since = +v; S.y = null; } else if (D.years.includes(+v)) S.y = +v; }
let prevHash = '';
async function open() {
  if (!el) build();
  if (!location.hash.startsWith('#hu=')) prevHash = location.hash;
  el.hidden = false; document.body.classList.add('nb-on');
  if (!ready) ready = Promise.all([J('../data/storms/hurdat2.json'), J('../data/provinces.geojson'), J('../data/lakes.geojson'), J('../data/context_countries.geojson')]).then(([d, p, l, c]) => {
    D = d; const km = fc => { const f = x => typeof x[0] === 'number' ? [x[0] / 1e3, x[1] / 1e3] : x.map(f); return { ...fc, features: fc.features.map(q => ({ ...q, geometry: { ...q.geometry, coordinates: f(q.geometry.coordinates) } })) }; };
    LAND = km(p); LAKES = km(l); OTHER = km(c); buildSegs(); });
  await ready; readHash();
  if (!deckI) deckI = new Deck({ parent: el.querySelector('#hu-map'), views: new OrbitView({ orbitAxis: 'Z', fovy: 30 }), controller: { doubleClickZoom: true, dragRotate: false }, viewState: homeView(),
    onViewStateChange: ({ viewState }) => { view = { ...viewState, target: [Math.max(B[0], Math.min(B[2], viewState.target[0])), Math.max(B[1], Math.min(B[3], viewState.target[1])), 0] }; deckI.setProps({ viewState: view }); },
    getCursor: ({ isHovering }) => isHovering ? 'pointer' : 'grab', onHover: tip, pickingRadius: 6,
    onClick: info => { if (!info.object) { if (S.sel) { S.sel = null; render(); } return; } S.sel = info.object.s; render(); }, style: { position: 'absolute', inset: 0 } });
  (window.__decks ||= {}).hu = deckI; window.MAPBTNS?.(el.querySelector('#hu-map'), () => deckI, fit);
  render(); requestAnimationFrame(fit);
}
function close() { el.hidden = true; document.body.classList.remove('nb-on'); history.replaceState(null, '', prevHash || location.pathname + location.search); dispatchEvent(new Event('nb-close')); }
window.STORMS = { open, close, get state() { return S; }, get data() { return D; } };
if (location.hash.startsWith('#hu=')) open();
