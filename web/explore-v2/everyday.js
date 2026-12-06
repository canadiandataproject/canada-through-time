// Everyday places: where a chain's locations are (Tim Hortons first, then 13 more chains). One snapshot of the chain's own store finder,
// collected by AllThePlaces; built by pipeline/ingest_everyday.py. Nothing here is a trend: it is where they are now.
// Three ways to look: every location as a point; 25 km hexagon towers (count per cell); people per location by province.
// Tap anywhere on land: a line to the nearest location (straight line) and how many are within 10 km.
const { Deck, OrbitView, GeoJsonLayer, ScatterplotLayer, ColumnLayer, LineLayer, TextLayer, PathLayer } = window.deck;
const BASE = document.documentElement.dataset.base || '..';
const J = u => window.__DATA?.[u] ? Promise.resolve(window.__DATA[u]) : fetch(u.replace(/^\.\.\//, BASE + '/')).then(r => { if (!r.ok) throw new Error(u); return r.json(); });
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const T = window.T || ((e) => e), FR = window.LANG === 'fr';
const PT = ['NL', 'PE', 'NS', 'NB', 'QC', 'ON', 'MB', 'SK', 'AB', 'BC', 'YT', 'NT', 'NU'];
const NAME = FR ? { NL: 'Terre-Neuve-et-Labrador', PE: 'Île-du-Prince-Édouard', NS: 'Nouvelle-Écosse', NB: 'Nouveau-Brunswick', QC: 'Québec', ON: 'Ontario', MB: 'Manitoba', SK: 'Saskatchewan', AB: 'Alberta', BC: 'Colombie-Britannique', YT: 'Yukon', NT: 'Territoires du Nord-Ouest', NU: 'Nunavut' }
  : { NL: 'Newfoundland and Labrador', PE: 'Prince Edward Island', NS: 'Nova Scotia', NB: 'New Brunswick', QC: 'Quebec', ON: 'Ontario', MB: 'Manitoba', SK: 'Saskatchewan', AB: 'Alberta', BC: 'British Columbia', YT: 'Yukon', NT: 'Northwest Territories', NU: 'Nunavut' };
const SHORT = { NL: 'N.L.', PE: 'P.E.I.', NS: 'N.S.', NB: 'N.B.', QC: FR ? 'Qc' : 'Que.', ON: 'Ont.', MB: 'Man.', SK: 'Sask.', AB: 'Alta.', BC: FR ? 'C.-B.' : 'B.C.', YT: 'Y.T.', NT: FR ? 'T.N.-O.' : 'N.W.T.', NU: 'Nt' };
const NUM = n => n.toLocaleString(FR ? 'fr-CA' : 'en-CA');
const PCT = v => (v * 100).toFixed(1).replace('.', FR ? ',' : '.') + (FR ? ' %' : '%');
let BRANDS = {};   // from ../data/everyday/index.json: name, group, count, people per location, file
const CACHE = {};
const GROUPS = [['coffee', T('Coffee', 'Café')], ['food', T('Fast food', 'Restauration rapide')], ['shops', T('Shops', 'Magasins')], ['services', T('Services', 'Services')]];
const isTims = () => S.b === 'tim_hortons';
const BN = () => BRANDS[S.b]?.name || '';
const TITLE = () => isTims() ? T('Where the Tims are', 'Où sont les Tim') : T(`Where every ${BN()} is`, `Où sont les ${BN()}`);
const loadBrand = b => CACHE[b] ||= J('../data/everyday/' + BRANDS[b].file);

let D, PROV, LAKES, el, deckI, ready, PAL, view, intro = 0, introT = null, ALL = null;
const S = { b: 'tim_hortons', mode: 'dots', pin: null, g: null };   // b: brand id from index.json
const css = n => getComputedStyle(document.body).getPropertyValue(n).trim();
const hex = h => { h = h.replace('#', ''); if (h.length === 3) h = h.split('').map(c => c + c).join(''); return [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16)); };
const mix = (a, b, t) => a.map((v, i) => Math.round(v + (b[i] - v) * t));
function pal() { PAL = { land: hex(css('--land')), line: hex(css('--boundary')), water: hex(css('--ocean')), ink: hex(css('--ink-1')), ink3: hex(css('--ink-3')), halo: hex(css('--halo')), acc: hex(css('--accent')),
  seq: [1, 2, 3, 4, 5].map(k => hex(css('--seq-' + k))), sel: hex(css('--select')) }; }

// ------------------------------------------------------------ geometry helpers (km, StatCan Lambert)
const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
function nearest(p) { let bi = -1, bd = 1e9, n10 = 0;
  for (let i = 0; i < D.pts.length; i++) { const d = dist(p, D.pts[i]); if (d < bd) { bd = d; bi = i; } if (d <= 10) n10++; }
  return { i: bi, km: bd, n10 }; }
const ring = (c, r, k = 72) => Array.from({ length: k + 1 }, (_, j) => [c[0] + r * Math.cos(j / k * 2 * Math.PI), c[1] + r * Math.sin(j / k * 2 * Math.PI), 0]);
const fmtKm = km => km < 1 ? `${NUM(Math.round(km * 1000 / 10) * 10)} m` : km < 10 ? `${km.toFixed(1).replace('.', FR ? ',' : '.')} km` : `${NUM(Math.round(km))} km`;

function build() {
  el = document.createElement('section'); el.id = 'ev'; el.className = 'nbx'; el.hidden = true; el.setAttribute('aria-label', T('Where the Tims are', 'Où sont les Tim'));
  el.innerHTML = `<header class="nbx-top"><button class="nbx-back" aria-label="${T('Back to the national map', 'Retour à la carte nationale')}">← Canada</button>
    <div class="nbx-title"><span class="kick">${T('Everyday Canada · store locations', 'Le Canada au quotidien · emplacements')}</span><h1 id="ev-h"></h1></div>
    <div id="ev-modes" role="tablist" aria-label="${T('How to show them', 'Comment les afficher')}"></div></header>
  <aside id="ev-side" class="nbx-side"></aside>
  <div id="ev-map" class="nbx-map" aria-label="${T('Map of store locations in Canada', 'Carte des emplacements au Canada')}"></div>
  <div id="ev-legend" class="nbx-legend"></div>
  <div id="ev-pin" class="nbx-time" hidden></div>
  <aside id="ev-detail" class="nbx-detail"></aside>
  <div id="ev-tip" class="nbx-tip" role="tooltip"></div>`;
  document.body.appendChild(el);
  el.querySelector('.nbx-back').onclick = close;
  el.addEventListener('click', e => {
    const m = e.target.closest('[data-evmode]'); if (m) { setMode(m.dataset.evmode); return; }
    const g = e.target.closest('[data-evg]'); if (g) { S.g = S.g === g.dataset.evg ? null : g.dataset.evg; render(); return; }
    const bb = e.target.closest('[data-evb]'); if (bb) { setBrand(bb.dataset.evb); return; }
    const f = e.target.closest('[data-evgo]'); if (f) { const i = +f.dataset.evgo; S.pin = D.pts[i].slice(0, 2); flyTo(D.pts[i], 2.2); render(); return; }
    if (e.target.closest('[data-evclear]')) { S.pin = null; render(); }
  });
  addEventListener('keydown', e => { if (e.key === 'Escape' && !el.hidden) { if (S.pin) { S.pin = null; render(); } else close(); } });
  addEventListener('resize', () => { if (!el.hidden) fit(); });
}
const MODES = [['dots', T('Every location', 'Chaque emplacement')], ['towers', T('Towers', 'Tours')], ['per', T('Per person', 'Par habitant')]];
async function setBrand(b) { if (!BRANDS[b] || b === S.b) return; S.b = b; D = await loadBrand(b); S.g = S.g; replay(); render(); }
function replay() { if (matchMedia('(prefers-reduced-motion: reduce)').matches) { intro = 1; return; } intro = 0; const t0 = performance.now(); clearInterval(introT);
  introT = setInterval(() => { intro = Math.min(1, (performance.now() - t0) / 1100); drawMap(); if (intro >= 1) clearInterval(introT); }, 40); }
function setMode(m) { if (!MODES.some(x => x[0] === m)) return; S.mode = m; fit(true); render(); }

// ------------------------------------------------------------ camera
const B = [3700, 650, 9200, 4300];   // km: southern Canada up to Baffin Island (where the northernmost locations are)
function homeView() { const box = el.querySelector('#ev-map').getBoundingClientRect(); const w = box.width || innerWidth, h = box.height || innerHeight;
  const tilt = S.mode === 'towers' ? 48 : 90, squash = S.mode === 'towers' ? 0.72 : 1;
  const z = Math.log2(Math.min(w / (B[2] - B[0]), h / ((B[3] - B[1]) * squash)) * (S.mode === 'towers' ? 0.98 : 0.96));
  return { target: [(B[0] + B[2]) / 2, (B[1] + B[3]) / 2 - (S.mode === 'towers' ? 330 : 0), 0], zoom: z, rotationX: tilt, rotationOrbit: S.mode === 'towers' ? -4 : 0, minZoom: z - 0.6, maxZoom: z + 7 }; }
function fit(animate) { if (!deckI) return; view = { ...homeView(), transitionDuration: animate ? 900 : 0 }; deckI.setProps({ viewState: view }); }
function flyTo(p, dz) { const h = homeView(); view = { ...view, target: [p[0], p[1], 0], zoom: h.zoom + dz, transitionDuration: 900 }; deckI.setProps({ viewState: view }); }

// ------------------------------------------------------------ panels
function modes() { el.querySelector('#ev-modes').innerHTML = MODES.map(([k, l]) => `<button data-evmode="${k}" role="tab" aria-selected="${S.mode === k}" class="${S.mode === k ? 'on' : ''}">${l}</button>`).join(''); }
function side() {
  const c = D.canada, on = D.prov.ON, nPop = c.pop, prov = PT.slice(0, 10).map(g => [g, D.prov[g]]).filter(([, v]) => v.n).sort((a, b) => a[1].per - b[1].per);
  const mx = Math.max(...prov.map(([, v]) => v.per)), terr = ['YT', 'NT', 'NU'].map(g => [g, D.prov[g]]);
  const iso = D.isolated[0], busy = D.busiest;
  // the province most over-represented (share of locations minus share of people); Tims: Ontario
  const over = PT.filter(g => D.prov[g].n >= 5).map(g => [g, D.prov[g].n / D.n - D.prov[g].pop / nPop]).sort((a, b) => b[1] - a[1])[0];
  const og = over && D.prov[over[0]], snap = D.snapshot.split('-'), MO = FR ? ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juill.', 'août', 'sept.', 'oct.', 'nov.', 'déc.'] : ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const when = FR ? `${+snap[2]} ${MO[+snap[1] - 1]} ${snap[0]}` : `${MO[+snap[1] - 1]} ${+snap[2]}, ${snap[0]}`;
  const picker = GROUPS.map(([g, l]) => { const bs = Object.entries(BRANDS).filter(([, v]) => v.group === g); return bs.length ? `<div class="ev-pick"><span>${l}</span>${bs.map(([k, v]) => `<button data-evb="${k}" class="${k === S.b ? 'on' : ''}" aria-pressed="${k === S.b}">${esc(v.name)}</button>`).join('')}</div>` : ''; }).join('');
  el.querySelector('#ev-side').innerHTML = `<div class="ev-picks">${picker}</div>
    <h2>${D.n === 1 ? '' : T('One for every', 'Un pour chaque')} ${NUM(c.per)} ${T('Canadians', 'Canadiens')}</h2>
    <div class="big"><b>${NUM(D.n)}</b><span>${T(`${esc(BN())} locations listed in Canada (store finder, ${when})`, `${esc(BN())} : emplacements répertoriés au Canada (localisateur, ${when})`)}</span></div>
    ${og && over[1] > 0.02 ? `<p class="rng">${T(`<b>${NAME[over[0]]} has ${PCT(og.n / D.n)} of them</b> but ${PCT(og.pop / nPop)} of the people.`, `<b>${NAME[over[0]]} en compte ${PCT(og.n / D.n)}</b>, pour ${PCT(og.pop / nPop)} de la population.`)}</p>` : ''}
    <h4>${T('People per location', 'Habitants par emplacement')} <small>${T('fewer = more of them per person', 'moins = plus d’emplacements par habitant')}</small></h4>
    <div class="ev-bars">${prov.map(([g, v]) => `<button data-evg="${g}" class="${S.g === g ? 'on' : ''}"><span title="${NAME[g]}">${g === 'NL' ? (FR ? 'T.-N.-L.' : 'Newfoundland & Lab.') : g === 'PE' ? (FR ? 'Î.-P.-É.' : 'P.E.I.') : NAME[g]}</span><i style="width:${(v.per / mx * 100).toFixed(1)}%"></i><b>${NUM(v.per)}</b></button>`).join('')}
      <div class="ev-can" style="--p:${(c.per / mx).toFixed(4)}"><span>${T('Canada', 'Canada')} ${NUM(c.per)}</span></div></div>
    <p class="def">${T('Territories', 'Territoires')}: ${terr.map(([g, v]) => `${NAME[g]} ${NUM(v.n)}`).join(' · ')}. ${T('Too few people for a fair per-person comparison.', 'Trop peu d’habitants pour une comparaison juste par personne.')}</p>
    <h4>${T('Odd corners', 'Coins insolites')}</h4>
    <div class="ev-facts">
      <button data-evgo="${iso.i}"><b>${fmtKm(iso.km)}</b><span>${T(`from the most isolated one (${[esc(iso.city), NAME[iso.g]].filter(Boolean).join(', ')}) to the next`, `entre le plus isolé (${[esc(iso.city), NAME[iso.g]].filter(Boolean).join(', ')}) et le suivant`)}</span></button>
      <button data-evgo="${busy.i}"><b>${NUM(busy.n)}</b><span>${T(`within 1 km of one spot in ${esc(busy.city || NAME[busy.g])}: the busiest corner`, `dans un rayon de 1 km d’un même point (${esc(busy.city || NAME[busy.g])}) : le coin le plus achalandé`)}</span></button>
      <div><b>${fmtKm(D.nn_median_km)}</b><span>${T('the typical distance from one to the next (median)', 'la distance habituelle de l’un au suivant (médiane)')}</span></div>
      ${D.drive_through ? `<div><b>${PCT(D.drive_through / D.n)}</b><span>${T('list a drive-through', 'indiquent un service au volant')}</span></div>` : ''}
    </div>
    <h4>${T('Compare chains', 'Comparer les chaînes')} <small>${T('locations in Canada · people per location', 'emplacements au Canada · habitants par emplacement')}</small></h4>
    <div class="ev-cmp">${Object.entries(BRANDS).sort((a, b) => b[1].n - a[1].n).map(([k, v], i, a) => `<button data-evb="${k}" class="${k === S.b ? 'on' : ''}"><span>${esc(v.name)}</span><i style="width:${(Math.sqrt(v.n / a[0][1].n) * 100).toFixed(1)}%"></i><b>${NUM(v.n)}</b><em>${NUM(v.per)}</em></button>`).join('')}</div>
    <p class="def">${T('Bar length grows with the square root of the count, so small chains stay visible.', 'La longueur des barres suit la racine carrée du nombre, pour que les petites chaînes restent visibles.')}</p>
    <p class="src">${T(`Locations: AllThePlaces, collected from each company’s store finder (${esc(BN())}: run of ${when}; CC0). One snapshot, not a history; counts what each store finder lists, which can include counters inside other stores${S.b === 'mcdonalds' ? ' (McCafé counters listed separately are not counted)' : S.b === 'ikea' ? ' (only IKEA stores; its restaurants are not counted)' : ''}. Province from each point and StatCan boundaries. People: StatCan 17-10-0009-01, July 1, ${D.pop_date.slice(0, 4)} (preliminary). Distances are straight lines. Not affiliated with any of these companies.`,
      `Emplacements : AllThePlaces, d’après le localisateur de chaque entreprise (${esc(BN())} : collecte du ${when}; CC0). Un instantané, pas un historique; compte ce que chaque localisateur répertorie, y compris parfois des comptoirs dans d’autres magasins${S.b === 'mcdonalds' ? ' (les comptoirs McCafé listés à part ne sont pas comptés)' : S.b === 'ikea' ? ' (seulement les magasins IKEA; ses restaurants ne sont pas comptés)' : ''}. Province selon chaque point et les limites de StatCan. Population : StatCan 17-10-0009-01, 1er juillet ${D.pop_date.slice(0, 4)} (provisoire). Distances à vol d’oiseau. Aucun lien avec ces entreprises.`)}</p>`;
}
function detail() {
  const box = el.querySelector('#ev-detail'), pin = el.querySelector('#ev-pin');
  if (!S.pin) { pin.hidden = true;
    box.innerHTML = `<h3>${isTims() ? T('How far to a double-double?', 'À quelle distance d’un double-double?') : T(`How far to the nearest ${esc(BN())}?`, `À quelle distance du ${esc(BN())} le plus proche?`)}</h3><p class="hint">${T(`Tap anywhere on the map. A line goes to the nearest ${esc(BN())}, with the distance as the crow flies and how many are within 10 km, and you see how far every other chain is from that spot.`, `Touchez n’importe où sur la carte. Une ligne mène au ${esc(BN())} le plus proche, avec la distance à vol d’oiseau et le nombre dans un rayon de 10 km, et vous voyez à quelle distance se trouve chaque autre chaîne.`)}</p>
      ${S.g ? provCard(S.g) : ''}`; return; }
  const r = nearest(S.pin), p = D.pts[r.i];
  pin.hidden = false;
  pin.innerHTML = `<b>${fmtKm(r.km)}</b><span>${T(`to the nearest ${isTims() ? 'Tims' : esc(BN())} ${D.city[r.i] ? `(${esc(D.city[r.i])}) ` : ''}· ${NUM(r.n10)} within 10 km`, `jusqu’au ${isTims() ? 'Tim' : esc(BN())} le plus proche ${D.city[r.i] ? `(${esc(D.city[r.i])}) ` : ''}· ${NUM(r.n10)} dans un rayon de 10 km`)}</span><button data-evclear aria-label="${T('Clear', 'Effacer')}">×</button>`;
  box.innerHTML = `<div class="dt-h"><div><span class="kick">${NAME[PT[p[2]]]}</span><h3>${esc(D.city[r.i] || BN())}</h3></div><button data-evclear aria-label="${T('Close', 'Fermer')}">×</button></div>
    <div class="dt-pop"><b>${fmtKm(r.km)}</b> ${T('from where you tapped, as the crow flies', 'de l’endroit touché, à vol d’oiseau')}</div>
    <p class="hint">${r.n10 === 0 ? T('None within 10 km.', 'Aucun dans un rayon de 10 km.') : r.n10 === 1 ? T('Just this one within 10 km.', 'Seulement celui-ci dans un rayon de 10 km.') : T(`${NUM(r.n10)} within 10 km (the ring).`, `${NUM(r.n10)} dans un rayon de 10 km (le cercle).`)}${p[3] ? ' ' + T('This one lists a drive-through.', 'Celui-ci indique un service au volant.') : ''}</p>
    <h4>${T('From that spot, the nearest…', 'De cet endroit, le plus proche…')}</h4><div class="ev-near" id="ev-near">${ALL ? nearAll() : `<p class="hint">${T('Measuring…', 'Calcul…')}</p>`}</div>
    ${provCard(PT[p[2]])}`;
  if (!ALL) Promise.all(Object.keys(BRANDS).map(b => loadBrand(b).then(d => [b, d]))).then(a => { ALL = Object.fromEntries(a); const n = el.querySelector('#ev-near'); if (n && S.pin) n.innerHTML = nearAll(); });
}
function nearAll() { const rows = Object.entries(ALL).map(([b, d]) => { let bd = 1e9, bi = -1; for (let i = 0; i < d.pts.length; i++) { const k = dist(S.pin, d.pts[i]); if (k < bd) { bd = k; bi = i; } } return [b, bd, d.city[bi]]; }).sort((a, b) => a[1] - b[1]);
  return rows.map(([b, km, city]) => `<button data-evb="${b}" class="${b === S.b ? 'on' : ''}"><span>${esc(BRANDS[b].name)}<i>${esc(city || '')}</i></span><b>${fmtKm(km)}</b></button>`).join(''); }
function provCard(g) { const v = D.prov[g]; if (!v) return '';
  return `<div class="ev-prov"><span class="kick">${NAME[g]}</span><p><b>${NUM(v.n)}</b> ${T('locations', 'emplacements')} · ${v.per ? T(`one per ${NUM(v.per)} people`, `un pour ${NUM(v.per)} habitants`) : '—'}</p><p class="def">${T(`${PCT(v.n / D.n)} of Canada’s locations, ${PCT(v.pop / D.canada.pop)} of its people.`, `${PCT(v.n / D.n)} des emplacements au Canada, ${PCT(v.pop / D.canada.pop)} de sa population.`)}</p></div>`; }
function legend() {
  const L = el.querySelector('#ev-legend');
  if (S.mode === 'dots') L.innerHTML = `<div class="lg-t">${T('Each dot is one location', 'Chaque point est un emplacement')}</div><div class="lg2"><span><i style="background:rgb(${PAL.acc})"></i>${esc(BN())}</span></div>`;
  else if (S.mode === 'towers') { const mx = D.hex.cells[0][2]; L.innerHTML = `<div class="lg-t">${T(`Height = locations in each ${D.hex.across_km} km hexagon`, `Hauteur = emplacements par hexagone de ${D.hex.across_km} km`)}</div><div class="lg2"><span>${T('tallest', 'la plus haute')}: ${NUM(mx)}${tallCity() ? ` (${esc(tallCity())})` : ''}</span></div>`; }
  else { L.innerHTML = `<div class="lg-t">${T('People per location, by province', 'Habitants par emplacement, par province')}</div><div class="ev-ramp">${perLabels().map((s, i, a) => `<span><i style="background:rgb(${PAL.seq[Math.max(0, 4 - i - (5 - a.length))]})"></i>${s}</span>`).join('')}</div><div class="lg2"><span>${document.body.classList.contains('pal-bluehour') ? T('Brighter = more per person', 'Plus clair = plus par habitant') : T('Darker = more per person', 'Plus foncé = plus par habitant')}</span></div>`; }
}
// five classes: under 9,000 · 9,000–11,000 · 11,000–13,000 · 13,000–15,000 · 15,000 or more people per location
function tallCity() { const c = D.hex.cells[0]; let bd = 1e9, bi = 0; D.pts.forEach((p, i) => { const k = dist(c, p); if (k < bd) { bd = k; bi = i; } }); return D.city[bi] || ''; }
const perStops = () => { const v = PT.slice(0, 10).map(g => D.prov[g].per).filter(Boolean).sort((a, b) => a - b); if (isTims()) return [9000, 11000, 13000, 15000];
  const q = k => v[Math.min(v.length - 1, Math.round(k * (v.length - 1)))], r = x => { const m = 10 ** Math.max(0, Math.floor(Math.log10(x)) - 1); return Math.round(x / m) * m; }; return [...new Set([q(.2), q(.4), q(.6), q(.8)].map(r))]; };
const perClass = v => { const k = perStops().findIndex(s => v < s); return k < 0 ? 4 : k; };
const perColor = v => v == null ? PAL.land : PAL.seq[Math.max(0, 4 - perClass(v) - (4 - perStops().length))];
const perLabels = () => { const s = perStops().map(NUM), L = [T(`under ${s[0]}`, `moins de ${s[0]}`)]; for (let i = 1; i < s.length; i++) L.push(`${s[i - 1]}–${s[i]}`); L.push(T(`${s.at(-1)} or more`, `${s.at(-1)} ou plus`)); return L; };

// ------------------------------------------------------------ map
function layers() {
  const key = [S.mode, S.g, S.pin && S.pin.join(','), PAL.acc.join(), intro.toFixed(2)].join('|');
  const sel = S.g, provSel = d => d.properties.abbr === sel;
  const land = new GeoJsonLayer({ id: 'land', data: PROV, pickable: true, filled: true, stroked: true,
    getFillColor: d => S.mode === 'per' ? [...perColor(D.prov[d.properties.abbr]?.per && PT.indexOf(d.properties.abbr) < 10 ? D.prov[d.properties.abbr].per : null), 255] : [...PAL.land, 255],
    getLineColor: d => provSel(d) ? [...PAL.acc, 255] : [...PAL.line, 150], getLineWidth: d => provSel(d) ? 2.4 : 0.8, lineWidthUnits: 'pixels', updateTriggers: { getFillColor: key, getLineColor: key, getLineWidth: key } });
  const lakes = new GeoJsonLayer({ id: 'lakes', data: LAKES, filled: true, stroked: false, getFillColor: [...PAL.water, 255], updateTriggers: { getFillColor: key } });
  const L = [land, lakes];
  // the reveal sweeps west to east once when the page opens (animation only: every point is a listed location)
  const shown = intro >= 1 ? D.pts : D.pts.filter(p => (p[0] - 3700) / 5600 <= intro);
  if (S.mode === 'dots' || S.mode === 'per') {
    const small = S.mode === 'per';
    L.push(new ScatterplotLayer({ id: 'glow', data: shown, getPosition: p => [p[0], p[1], 0], radiusUnits: 'pixels', getRadius: small ? 3 : 4.5, getFillColor: [...PAL.acc, small ? 0 : 34], stroked: false, parameters: { depthTest: false }, updateTriggers: { getFillColor: key, getRadius: key } }),
      new ScatterplotLayer({ id: 'pts', data: shown, pickable: true, getPosition: p => [p[0], p[1], 0], radiusUnits: 'pixels', radiusMinPixels: 1.4, getRadius: small ? 1.6 : 2.3,
        getFillColor: small ? [...PAL.ink, 200] : [...mix(PAL.acc, [255, 255, 255], document.body.classList.contains('pal-bluehour') ? 0.35 : 0), 255], stroked: false, parameters: { depthTest: false }, updateTriggers: { getFillColor: key, getRadius: key } }));
  } else {
    const mx = D.hex.cells[0][2], R = D.hex.radius_km, cells = intro >= 1 ? D.hex.cells : D.hex.cells.filter(c => (c[0] - 3700) / 5600 <= intro);
    const col = n => mix(PAL.seq[2], PAL.acc, Math.min(1, Math.sqrt(n / mx) * 1.8));
    L.push(new ColumnLayer({ id: 'towers', data: cells, pickable: true, diskResolution: 6, radius: R * 0.9, angle: 90, extruded: true,
      getPosition: c => [c[0], c[1], 0], getElevation: c => Math.sqrt(c[2]) * 24, getFillColor: c => [...col(c[2]), 245],
      material: { ambient: 0.62, diffuse: 0.75, shininess: 20, specularColor: [60, 60, 70] }, updateTriggers: { getFillColor: key }, transitions: { getElevation: 600 } }));
  }
  if (S.pin) { const r = nearest(S.pin), p = D.pts[r.i];
    L.push(new PathLayer({ id: 'ring', data: [ring(S.pin, 10)], getPath: d => d, getColor: [...PAL.ink, 150], getWidth: 1.2, widthUnits: 'pixels', parameters: { depthTest: false } }),
      new LineLayer({ id: 'to', data: [0], getSourcePosition: () => [...S.pin, 0], getTargetPosition: () => [p[0], p[1], 0], getColor: [...PAL.ink, 255], getWidth: 2, widthUnits: 'pixels', parameters: { depthTest: false } }),
      new ScatterplotLayer({ id: 'pin', data: [S.pin, p], getPosition: q => [q[0], q[1], 0], radiusUnits: 'pixels', getRadius: (q, { index }) => index ? 7 : 5, getFillColor: (q, { index }) => index ? [...PAL.acc, 255] : [...PAL.ink, 255],
        stroked: true, getLineColor: [...PAL.halo, 255], lineWidthUnits: 'pixels', getLineWidth: 2, parameters: { depthTest: false }, updateTriggers: { getFillColor: key } }),
      new TextLayer({ id: 'pin-lab', data: [0], getPosition: () => [(S.pin[0] + p[0]) / 2, (S.pin[1] + p[1]) / 2, 0], getText: () => fmtKm(r.km), getSize: 15, getColor: [...PAL.ink, 255], getPixelOffset: [0, -12],
        fontFamily: (css('--font-mono').split(',')[0].replace(/"/g, '').trim() || 'monospace'), fontWeight: 600, outlineWidth: 5, outlineColor: [...PAL.halo, 240], fontSettings: { sdf: true }, characterSet: 'auto', parameters: { depthTest: false }, updateTriggers: { getText: key } }));
  }
  if (S.mode === 'per') L.push(new TextLayer({ id: 'per-lab', data: PROV.features.filter(f => PT.indexOf(f.properties.abbr) < 10 && !(innerWidth <= 900 && ['PE', 'NS', 'NB'].includes(f.properties.abbr))),
    getPixelOffset: f => ({ PE: [4, -26], NS: [26, 14], NB: [-10, 4] })[f.properties.abbr] || [0, 0], getPosition: f => [f.properties.lx / 1e3, f.properties.ly / 1e3, 0],
    getText: f => `${SHORT[f.properties.abbr]}\n${NUM(D.prov[f.properties.abbr].per)}`, getSize: 13, getColor: [...PAL.ink, 255], fontWeight: 600, outlineWidth: 5, outlineColor: [...PAL.halo, 235], fontSettings: { sdf: true }, characterSet: 'auto',
    fontFamily: (css('--font-ui').split(',')[0].replace(/"/g, '').trim() || 'sans-serif'), parameters: { depthTest: false }, updateTriggers: { getText: key } }));
  return L;
}
function drawMap() { deckI.setProps({ layers: layers() }); el.querySelector('#ev-map').style.background = `rgb(${PAL.water})`; }
function tip({ object, layer, x, y }) {
  const t = el.querySelector('#ev-tip'); if (!object || layer?.id === 'land') { t.style.display = 'none'; return; }
  if (layer?.id === 'towers') t.innerHTML = `<b>${NUM(object[2])}</b><span>${T(`locations in this ${D.hex.across_km} km hexagon`, `emplacements dans cet hexagone de ${D.hex.across_km} km`)}</span>`;
  else { const i = D.pts.indexOf(object); t.innerHTML = `<b>${esc(BN())}</b><span>${esc(D.city[i] || '')}, ${NAME[PT[object[2]]]}</span>`; }
  t.style.display = 'block'; t.style.left = x + 14 + 'px'; t.style.top = y + 14 + 'px';
}
function render() { pal(); el.querySelector('#ev-h').textContent = TITLE(); el.setAttribute('aria-label', TITLE()); modes(); side(); detail(); legend(); drawMap(); writeHash(); }

function writeHash() { const h = `#ev=${S.b}/${S.mode}${S.pin ? `/p${Math.round(S.pin[0])},${Math.round(S.pin[1])}` : ''}${S.g ? '/g' + S.g : ''}`; if (location.hash !== h) history.replaceState(null, '', h); }
function readHash() { const h = decodeURIComponent(location.hash); if (!h.startsWith('#ev=')) return; const [b, ...rest] = h.slice(4).split('/'); if (BRANDS[b]) S.b = b;
  for (const r of rest) { if (MODES.some(m => m[0] === r)) S.mode = r; else if (r[0] === 'p') { const [x, y] = r.slice(1).split(',').map(Number); if (x && y) S.pin = [x, y]; } else if (r[0] === 'g' && PT.includes(r.slice(1))) S.g = r.slice(1); } }
let prevHash = '';
async function open(opts = {}) {
  if (!el) build();
  if (!location.hash.startsWith('#ev=')) prevHash = location.hash;
  el.hidden = false; document.body.classList.add('nb-on');
  if (!ready) ready = Promise.all([J('../data/everyday/index.json'), J('../data/provinces.geojson'), J('../data/lakes.geojson')]).then(([ix, p, l]) => {
    BRANDS = ix; const km = fc => { const c = x => typeof x[0] === 'number' ? [x[0] / 1e3, x[1] / 1e3] : x.map(c); return { ...fc, features: fc.features.map(f => ({ ...f, geometry: { ...f.geometry, coordinates: c(f.geometry.coordinates) } })) }; };
    PROV = km(p); LAKES = km(l); });
  await ready; readHash(); if (opts.b && BRANDS[opts.b]) S.b = opts.b; D = await loadBrand(S.b);
  if (opts.mode) S.mode = opts.mode;
  if (!S.g && !location.hash.includes('/g')) { let pg = null; try { pg = JSON.parse(localStorage.getItem('ct.place') || '{}').g; } catch (e) { } S.g = pg || window.WHERE?.g || null; }   // your province's card first
  const first = !deckI;
  if (first) deckI = new Deck({ parent: el.querySelector('#ev-map'), views: new OrbitView({ orbitAxis: 'Z', fovy: 30 }), controller: { doubleClickZoom: true, dragRotate: true }, viewState: homeView(),
    onViewStateChange: ({ viewState }) => { view = { ...viewState, target: [Math.max(B[0], Math.min(B[2], viewState.target[0])), Math.max(B[1] - 400, Math.min(B[3], viewState.target[1])), 0] }; deckI.setProps({ viewState: view }); },
    getCursor: ({ isHovering }) => isHovering ? 'pointer' : 'crosshair', onHover: tip,
    onClick: info => { if (!info.coordinate) return; if (info.layer?.id === 'towers') { flyTo(info.object, 1.6); return; } S.pin = [info.coordinate[0], info.coordinate[1]]; render(); },
    style: { position: 'absolute', inset: 0 } });
  (window.__decks ||= {}).ev = deckI; window.MAPBTNS?.(el.querySelector('#ev-map'), () => deckI, () => fit(true));
  render(); requestAnimationFrame(() => fit());
  // one sweep, west to east, the first time (skipped for reduced motion and for links that already carry a pin)
  if (first && !S.pin && !matchMedia('(prefers-reduced-motion: reduce)').matches) { intro = 0; const t0 = performance.now(); clearInterval(introT);
    introT = setInterval(() => { intro = Math.min(1, (performance.now() - t0) / 1600); drawMap(); if (intro >= 1) clearInterval(introT); }, 40); }
  else intro = 1;
}
function close() { clearInterval(introT); intro = 1; el.hidden = true; document.body.classList.remove('nb-on'); history.replaceState(null, '', prevHash || location.pathname + location.search); dispatchEvent(new Event('nb-close')); }
window.EVERYDAY = { open, close, get state() { return S; }, get data() { return D; } };
if (location.hash.startsWith('#ev=')) open();
