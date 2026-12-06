// Wildfires: the Canadian National Fire Database (agency fire points), built by pipeline/ingest_fires.py.
// Each large fire (200 ha or more, 1959 on) is drawn as a circle with the fire's real area, at the point where it was
// reported; a fire's true shape is not a circle and spreads away from that point (said on screen). Totals use every fire.
const { Deck, OrbitView, GeoJsonLayer, ScatterplotLayer, TextLayer } = window.deck;
const BASE = document.documentElement.dataset.base || '..';
const J = u => window.__DATA?.[u] ? Promise.resolve(window.__DATA[u]) : fetch(u.replace(/^\.\.\//, BASE + '/')).then(r => { if (!r.ok) throw new Error(u); return r.json(); });
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const T = window.T || ((e) => e), FR = window.LANG === 'fr', LOC = FR ? 'fr-CA' : 'en-CA';
const NUM = (n, d = 0) => n.toLocaleString(LOC, { minimumFractionDigits: d, maximumFractionDigits: d });
const PCT = v => Math.round(v * 100) + (FR ? ' %' : '%');
const MHA = ha => ha >= 1e6 ? T(`${NUM(ha / 1e6, ha >= 1e7 ? 1 : 2)} million ha`, `${NUM(ha / 1e6, ha >= 1e7 ? 1 : 2)} millions d’ha`) : `${NUM(Math.round(ha / 1000) * 1000)} ha`;
const HA = ha => ha >= 1e6 ? MHA(ha) : `${NUM(Math.round(ha))} ha`;
const PT = ['NL', 'PE', 'NS', 'NB', 'QC', 'ON', 'MB', 'SK', 'AB', 'BC', 'YT', 'NT', 'NU'];
const NAME = FR ? { NL: 'Terre-Neuve-et-Labrador', PE: 'Île-du-Prince-Édouard', NS: 'Nouvelle-Écosse', NB: 'Nouveau-Brunswick', QC: 'Québec', ON: 'Ontario', MB: 'Manitoba', SK: 'Saskatchewan', AB: 'Alberta', BC: 'Colombie-Britannique', YT: 'Yukon', NT: 'Territoires du Nord-Ouest', NU: 'Nunavut' }
  : { NL: 'Newfoundland and Labrador', PE: 'Prince Edward Island', NS: 'Nova Scotia', NB: 'New Brunswick', QC: 'Quebec', ON: 'Ontario', MB: 'Manitoba', SK: 'Saskatchewan', AB: 'Alberta', BC: 'British Columbia', YT: 'Yukon', NT: 'Northwest Territories', NU: 'Nunavut' };
const MON = FR ? ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juill.', 'août', 'sept.', 'oct.', 'nov.', 'déc.'] : ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const CAUSE = [T('lightning', 'foudre'), T('people', 'activité humaine'), T('unknown cause', 'cause inconnue')];

let D, PROV, LAKES, el, deckI, ready, PAL, view, timer = null, byYear = {};
const S = { y: null, all: false, sel: null, playing: false };
const css = n => getComputedStyle(document.body).getPropertyValue(n).trim();
const hex = h => { h = h.replace('#', ''); if (h.length === 3) h = h.split('').map(c => c + c).join(''); return [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16)); };
function pal() { PAL = { land: hex(css('--land')), line: hex(css('--boundary')), water: hex(css('--ocean')), ink: hex(css('--ink-1')), ink3: hex(css('--ink-3')), halo: hex(css('--halo')), acc: hex(css('--accent')),
  c0: hex(css('--warm-4')), c1: hex(css('--cat-1')), c2: hex(css('--neutral')) }; }
const cc = c => PAL['c' + c];
const yi = y => y - D.first_year;

function build() {
  el = document.createElement('section'); el.id = 'fi'; el.className = 'nbx'; el.hidden = true; el.setAttribute('aria-label', T('Wildfires', 'Feux de forêt'));
  el.innerHTML = `<header class="nbx-top"><button class="nbx-back" aria-label="${T('Back to the national map', 'Retour à la carte nationale')}">← Canada</button>
    <div class="nbx-title"><span class="kick">${T('Climate and land · National Fire Database', 'Climat et territoire · Base nationale de données sur les feux')}</span><h1>${T('Where Canada burns', 'Où brûle le Canada')}</h1></div>
    <div id="fi-modes" role="tablist"></div></header>
  <aside id="fi-side" class="nbx-side"></aside>
  <div id="fi-map" class="nbx-map" aria-label="${T('Map of large wildfires in Canada', 'Carte des grands feux de forêt au Canada')}"></div>
  <div id="fi-legend" class="nbx-legend"></div>
  <div id="fi-time" class="nbx-time fi-time"></div>
  <aside id="fi-detail" class="nbx-detail"></aside>
  <div id="fi-tip" class="nbx-tip" role="tooltip"></div>`;
  document.body.appendChild(el);
  el.querySelector('.nbx-back').onclick = close;
  el.addEventListener('click', e => {
    const m = e.target.closest('[data-fimode]'); if (m) { S.all = m.dataset.fimode === 'all'; S.sel = null; stop(); render(); return; }
    const b = e.target.closest('[data-fiy]'); if (b) { S.y = +b.dataset.fiy; S.all = false; S.sel = null; stop(); render(); return; }
    if (e.target.closest('[data-fiplay]')) { togglePlay(); return; }
    const f = e.target.closest('[data-figo]'); if (f) { const k = D.fires[+f.dataset.figo]; S.sel = k; fly(k); render(); return; }
    if (e.target.closest('[data-ficlear]')) { S.sel = null; render(); }
  });
  addEventListener('keydown', e => { if (el.hidden) return; if (e.key === 'Escape') { if (S.sel) { S.sel = null; render(); } else close(); }
    if (!S.all && (e.key === 'ArrowLeft' || e.key === 'ArrowRight') && !/INPUT|SELECT|TEXTAREA/.test(document.activeElement?.tagName || '')) { S.y = Math.max(D.first_year, Math.min(D.last_year, S.y + (e.key === 'ArrowLeft' ? -1 : 1))); S.sel = null; render(); } });
  addEventListener('resize', () => { if (!el.hidden) fit(); });
}
const MODES = [['year', T('Year by year', 'Année par année')], ['all', T('Every year at once', 'Toutes les années')]];
function stop() { S.playing = false; clearInterval(timer); }
function togglePlay() { if (S.playing) { stop(); render(); return; } S.all = false; S.sel = null; S.playing = true; if (S.y >= D.last_year) S.y = D.first_year;
  timer = setInterval(() => { if (S.y >= D.last_year) { stop(); render(); return; } S.y++; render(); }, 420); render(); }

const B = [3750, 700, 9150, 3650];
function homeView() { const box = el.querySelector('#fi-map').getBoundingClientRect(); const w = box.width || innerWidth, h = (box.height || innerHeight) - 120;
  const z = Math.log2(Math.min(w / (B[2] - B[0]), h / (B[3] - B[1])) * 0.98);
  return { target: [(B[0] + B[2]) / 2, (B[1] + B[3]) / 2 - 60 / 2 ** z, 0], zoom: z, rotationX: 90, rotationOrbit: 0, minZoom: z - 0.5, maxZoom: z + 7 }; }
function fit() { if (!deckI) return; view = homeView(); deckI.setProps({ viewState: view }); }
function fly(f) { const h = homeView(); view = { ...view, target: [f[0], f[1], 0], zoom: h.zoom + 2, transitionDuration: 900 }; deckI.setProps({ viewState: view }); }

function modes() { el.querySelector('#fi-modes').innerHTML = MODES.map(([k, l]) => `<button data-fimode="${k}" role="tab" aria-selected="${(k === 'all') === S.all}" class="${(k === 'all') === S.all ? 'on' : ''}">${l}</button>`).join(''); }
// the year strip: one bar per year, the chart is also the time control
function strip() {
  const t = el.querySelector('#fi-time'), mx = Math.max(...D.area_ha), n = D.years.length;
  t.innerHTML = `<button data-fiplay class="play" aria-label="${S.playing ? T('Pause', 'Pause') : T('Play from 1959', 'Lecture depuis 1959')}">${S.playing ? '❚❚' : '▶'}</button>
    <div class="fi-bars" role="group" aria-label="${T('Area burned each year; choose a year', 'Superficie brûlée chaque année; choisissez une année')}">${D.years.map((y, i) => `<button data-fiy="${y}" class="${!S.all && y === S.y ? 'on' : ''}${y === 2023 ? ' rec' : ''}" style="--h:${(D.area_ha[i] / mx * 100).toFixed(1)}%" title="${y}: ${HA(D.area_ha[i])}" aria-label="${y}: ${HA(D.area_ha[i])}"><i></i></button>`).join('')}</div>
    <div class="fi-ax"><span>${D.first_year}</span><span>1980</span><span>2000</span><span class="fi-2020">2020</span><span>${D.last_year}</span></div>`;
  const ax = t.querySelector('.fi-ax'); [...ax.children].forEach((s, k) => { const y = [D.first_year, 1980, 2000, 2020, D.last_year][k]; s.style.left = (yi(y) + 0.5) / n * 100 + '%'; });
}
function side() {
  const box = el.querySelector('#fi-side');
  if (S.all) {
    const dec = []; for (let d0 = 1960; d0 <= D.last_year; d0 += 10) { const ys = D.years.filter(y => y >= d0 && y < d0 + 10); if (ys.length) dec.push([d0, ys.reduce((s, y) => s + D.area_ha[yi(y)], 0) / ys.length, ys.length]); }
    const mx = Math.max(...dec.map(d => d[1])), since = D.years.filter(y => y >= 1990), byc = [0, 1, 2].map(c => since.reduce((s, y) => s + D.area_by_cause[yi(y)][c], 0)), tot = byc[0] + byc[1] + byc[2];
    box.innerHTML = `<h2>${T(`${NUM(D.fires.length)} large fires since ${D.first_year}`, `${NUM(D.fires.length)} grands feux depuis ${D.first_year}`)}</h2>
      <p class="q">${T('Every fire of 200 ha or more, drawn at its real size. The boreal forest, from the Yukon to Labrador, is where Canada burns.', 'Chaque feu de 200 ha ou plus, à sa taille réelle. La forêt boréale, du Yukon au Labrador, est l’endroit où brûle le Canada.')}</p>
      <h4>${T('Average area burned per year, by decade', 'Superficie brûlée moyenne par année, par décennie')}</h4>
      <div class="fi-dec">${dec.map(([d0, v, n]) => `<div><span>${d0}s${n < 10 ? `<i>${T(` (${n} yrs)`, ` (${n} ans)`)}</i>` : ''}</span><b style="--w:${(v / mx * 100).toFixed(1)}%"></b><em>${MHA(v)}</em></div>`).join('')}</div>
      <p class="def">${T('Early decades miss some fires, especially small and remote northern ones, so compare them with care.', 'Les premières décennies omettent des feux, surtout petits et éloignés dans le Nord : comparez-les avec prudence.')}</p>
      <h4>${T('What starts them (area burned since 1990)', 'Ce qui les allume (superficie brûlée depuis 1990)')}</h4>
      <div class="fi-cause">${[0, 1, 2].map(c => `<i style="flex:${byc[c]};background:rgb(${cc(c)})"></i>`).join('')}</div>
      <div class="fi-key">${[0, 1, 2].map(c => `<span><i style="background:rgb(${cc(c)})"></i>${CAUSE[c]} ${PCT(byc[c] / tot)}</span>`).join('')}</div>
      ${(() => { const nb = [0, 1, 2].map(c => since.reduce((s, y) => s + D.n_by_cause[yi(y)][c], 0)); const avg = c => byc[c] / Math.max(1, nb[c]);
        return `<p class="def">${T(`Since 1990, people started ${NUM(nb[1])} reported fires and lightning ${NUM(nb[0])}. The average lightning fire burned ${NUM(Math.round(avg(0)))} ha; the average human-caused fire, ${NUM(Math.round(avg(1)))} ha.`, `Depuis 1990, l’activité humaine a allumé ${NUM(nb[1])} feux signalés et la foudre ${NUM(nb[0])}. Le feu moyen causé par la foudre a brûlé ${NUM(Math.round(avg(0)))} ha; celui d’origine humaine, ${NUM(Math.round(avg(1)))} ha.`)}</p>`; })()}` + src();
    return; }
  const i = yi(S.y), a = D.area_ha[i], n = D.fires_n[i], rank = [...D.area_ha].sort((p, q) => q - p).indexOf(a) + 1, byc = D.area_by_cause[i], tot = byc[0] + byc[1] + byc[2] || 1;
  const prov = PT.map(g => [g, D.prov_area_ha[g][i]]).filter(d => d[1] > 0).sort((p, q) => q[1] - p[1]), pm = prov[0]?.[1] || 1;
  const big = (byYear[S.y] || []).slice().sort((p, q) => D.fires[q][5] - D.fires[p][5]).slice(0, 5);
  const avg = D.area_ha.reduce((s, v) => s + v, 0) / D.area_ha.length;
  box.innerHTML = `<h2>${S.y}</h2>
    <div class="big"><b>${MHA(a)}</b><span>${T(`burned in ${NUM(n)} reported fires · ${NUM(Math.round(a / 100))} km²`, `brûlés lors de ${NUM(n)} feux signalés · ${NUM(Math.round(a / 100))} km²`)}</span></div>
    <p class="rng">${rank === 1 ? T(`<b>The most in the record</b> (${D.first_year}–${D.last_year}), about ${NUM(a / avg, 1)} times the yearly average.`, `<b>Le plus élevé du relevé</b> (${D.first_year}–${D.last_year}), environ ${NUM(a / avg, 1)} fois la moyenne annuelle.`)
      : T(`${rank}${['th', 'st', 'nd', 'rd'][rank % 100 > 10 && rank % 100 < 14 ? 0 : rank % 10] || 'th'} of ${D.years.length} years · ${NUM(a / avg, 1)}× the yearly average`, `${rank}e sur ${D.years.length} années · ${NUM(a / avg, 1)} fois la moyenne annuelle`)}</p>
    <div class="fi-cause">${[0, 1, 2].map(c => `<i style="flex:${byc[c]};background:rgb(${cc(c)})"></i>`).join('')}</div>
    <div class="fi-key">${[0, 1, 2].map(c => byc[c] / tot >= 0.005 ? `<span><i style="background:rgb(${cc(c)})"></i>${CAUSE[c]} ${PCT(byc[c] / tot)}</span>` : '').join('')}</div>
    <h4>${T('Where it burned', 'Où ça a brûlé')}</h4>
    <div class="fi-prov">${prov.slice(0, 8).map(([g, v]) => `<div><span>${NAME[g]}</span><b style="--w:${(v / pm * 100).toFixed(1)}%"></b><em>${HA(v)}</em></div>`).join('')}</div>
    ${big.length ? `<h4>${T('Largest fires', 'Plus grands feux')}</h4><div class="wa-list">${big.map(k => { const f = D.fires[k]; return `<button data-figo="${k}" class="${S.sel === f ? 'on' : ''}"><span>${esc(f[8] || T('Unnamed fire', 'Feu sans nom'))}<i>${NAME[PT[f[7]]]}${f[3] ? ' · ' + MON[f[3] - 1] : ''}</i></span><b>${HA(f[5])}</b></button>`; }).join('')}</div>` : ''}` + src();
}
const src = () => `<p class="src">${T(`Source: Natural Resources Canada, Canadian Forest Service, National Fire Database, agency fire points (file of Aug 11, 2026; Open Government Licence – Canada). Prescribed burns left out. Totals count every fire; the map shows fires of ${D.big_ha} ha or more. Each circle has the fire’s reported area but sits where the fire was reported: real fires are not round and spread away from that point. Recent years may still be revised.`,
  `Source : Ressources naturelles Canada, Service canadien des forêts, Base nationale de données sur les feux de forêt, points des organismes (fichier du 11 août 2026; Licence du gouvernement ouvert – Canada). Brûlages dirigés exclus. Les totaux comptent tous les feux; la carte montre les feux de ${D.big_ha} ha ou plus. Chaque cercle a la superficie signalée du feu mais se trouve au point de signalement : les vrais feux ne sont pas ronds et s’étendent au-delà. Les dernières années peuvent encore être révisées.`)}</p>`;
function detail() {
  const box = el.querySelector('#fi-detail'), f = S.sel;
  if (!f) { box.innerHTML = `<h3>${T('Tap a fire', 'Touchez un feu')}</h3><p class="hint">${T('Each circle covers the area that fire burned. Press play to watch the years go by, or tap a bar below the map. ← → keys step a year.', 'Chaque cercle couvre la superficie brûlée par ce feu. Appuyez sur lecture pour voir défiler les années, ou touchez une barre sous la carte. Les touches ← → changent d’année.')}</p>`; return; }
  box.innerHTML = `<div class="dt-h"><div><span class="kick">${NAME[PT[f[7]]]} · ${f[2]}</span><h3>${esc(f[8] || T('Unnamed fire', 'Feu sans nom'))}</h3></div><button data-ficlear aria-label="${T('Close', 'Fermer')}">×</button></div>
    <div class="dt-pop"><b>${HA(f[5])}</b> ${T('burned', 'brûlés')} · ${NUM(Math.round(f[5] / 100))} km²</div>
    <dl class="wa-dl"><dt>${T('Reported', 'Signalé')}</dt><dd>${f[3] ? `${f[4] ? f[4] + ' ' : ''}${MON[f[3] - 1]} ${f[2]}` : f[2]}</dd><dt>${T('Cause', 'Cause')}</dt><dd>${CAUSE[f[6]]}</dd></dl>`;
}
function legend() {
  el.querySelector('#fi-legend').innerHTML = `<div class="lg-t">${S.all ? T(`Every fire of ${D.big_ha} ha or more, ${D.first_year}–${D.last_year}`, `Chaque feu de ${D.big_ha} ha ou plus, ${D.first_year}–${D.last_year}`) : T(`Fires of ${D.big_ha} ha or more, ${S.y}`, `Feux de ${D.big_ha} ha ou plus, ${S.y}`)}</div>
    <div class="lg2">${[0, 1, 2].map(c => `<span><i style="background:rgb(${cc(c)})"></i>${CAUSE[c]}</span>`).join('')}</div><div class="lg-n">${T('Circle = the area burned, at true scale', 'Cercle = la superficie brûlée, à l’échelle réelle')}</div>`;
}
function layers() {
  const key = [S.all, S.y, S.sel && S.sel[0], PAL.acc.join()].join('|');
  const idx = S.all ? D.fires.map((_, k) => k) : (byYear[S.y] || []);
  const data = idx.map(k => D.fires[k]);
  const r = f => Math.sqrt(f[5] / 100 / Math.PI);   // km: a circle with the fire's area
  return [new GeoJsonLayer({ id: 'land', data: PROV, filled: true, stroked: true, getFillColor: [...PAL.land, 255], getLineColor: [...PAL.line, 110], lineWidthUnits: 'pixels', getLineWidth: 0.8, updateTriggers: { getFillColor: key } }),
    new GeoJsonLayer({ id: 'lakes', data: LAKES, filled: true, stroked: false, getFillColor: [...PAL.water, 255], updateTriggers: { getFillColor: key } }),
    new ScatterplotLayer({ id: 'fires', data, pickable: true, getPosition: f => [f[0], f[1], 0], radiusUnits: 'common', getRadius: r, radiusMinPixels: S.all ? 0.6 : 1.6,
      getFillColor: f => [...cc(f[6]), S.all ? 70 : 150], stroked: !S.all, getLineColor: f => S.sel === f ? [...PAL.ink, 255] : [...cc(f[6]), 230], lineWidthUnits: 'pixels', getLineWidth: f => S.sel === f ? 2.5 : 0.8,
      parameters: { depthTest: false }, updateTriggers: { getFillColor: key, getLineColor: key, getLineWidth: key } }),
    ...(S.sel ? [new TextLayer({ id: 'fi-lab', data: [S.sel], getPosition: f => [f[0], f[1], 0], getText: f => f[8] || HA(f[5]), getSize: 13, getColor: [...PAL.ink, 255], getPixelOffset: [0, -14],
      fontFamily: (css('--font-ui').split(',')[0].replace(/"/g, '').trim() || 'sans-serif'), fontWeight: 600, outlineWidth: 5, outlineColor: [...PAL.halo, 235], fontSettings: { sdf: true }, characterSet: 'auto', parameters: { depthTest: false } })] : [])];
}
function tip({ object, x, y }) {
  const t = el.querySelector('#fi-tip'); if (!object) { t.style.display = 'none'; return; }
  t.innerHTML = `<b>${esc(object[8] || T('Fire', 'Feu'))} · ${object[2]}</b><span>${HA(object[5])} · ${CAUSE[object[6]]} · ${NAME[PT[object[7]]]}</span>`;
  t.style.display = 'block'; t.style.left = x + 14 + 'px'; t.style.top = y + 14 + 'px';
}
function render() { pal(); modes(); strip(); side(); detail(); legend(); deckI.setProps({ layers: layers() }); el.querySelector('#fi-map').style.background = `rgb(${PAL.water})`; writeHash(); }
function writeHash() { const h = `#fi=${S.all ? 'all' : S.y}`; if (location.hash !== h) history.replaceState(null, '', h); }
function readHash() { const h = decodeURIComponent(location.hash); if (!h.startsWith('#fi=')) return; const v = h.slice(4).split('/')[0]; if (v === 'all') S.all = true; else if (+v >= D.first_year && +v <= D.last_year) { S.y = +v; S.all = false; } }
let prevHash = '';
async function open(opts = {}) {
  if (!el) build();
  if (!location.hash.startsWith('#fi=')) prevHash = location.hash;
  el.hidden = false; document.body.classList.add('nb-on');
  if (!ready) ready = Promise.all([J('../data/fires/nfdb.json'), J('../data/provinces.geojson'), J('../data/lakes.geojson')]).then(([d, p, l]) => {
    D = d; const km = fc => { const c = x => typeof x[0] === 'number' ? [x[0] / 1e3, x[1] / 1e3] : x.map(c); return { ...fc, features: fc.features.map(f => ({ ...f, geometry: { ...f.geometry, coordinates: c(f.geometry.coordinates) } })) }; };
    PROV = km(p); LAKES = km(l); D.fires.forEach((f, k) => (byYear[f[2]] ||= []).push(k)); });
  await ready; if (S.y == null) S.y = 2023; readHash(); if (opts.y) { S.y = opts.y; S.all = false; }
  if (!deckI) deckI = new Deck({ parent: el.querySelector('#fi-map'), views: new OrbitView({ orbitAxis: 'Z', fovy: 30 }), controller: { doubleClickZoom: true, dragRotate: false }, viewState: homeView(),
    onViewStateChange: ({ viewState }) => { view = { ...viewState, target: [Math.max(B[0], Math.min(B[2], viewState.target[0])), Math.max(B[1] - 300, Math.min(B[3], viewState.target[1])), 0] }; deckI.setProps({ viewState: view }); },
    getCursor: ({ isHovering }) => isHovering ? 'pointer' : 'grab', onHover: tip,
    onClick: info => { if (!info.object) return; S.sel = info.object; render(); }, style: { position: 'absolute', inset: 0 } });
  (window.__decks ||= {}).fi = deckI; window.MAPBTNS?.(el.querySelector('#fi-map'), () => deckI, fit);
  render(); requestAnimationFrame(fit);
}
function close() { stop(); el.hidden = true; document.body.classList.remove('nb-on'); history.replaceState(null, '', prevHash || location.pathname + location.search); dispatchEvent(new Event('nb-close')); }
window.FIRES = { open, close, get state() { return S; }, get data() { return D; } };
if (location.hash.startsWith('#fi=')) open();
