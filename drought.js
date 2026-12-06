// Drought: the Canadian Drought Monitor (Agriculture and Agri-Food Canada), one map a month since November 2002,
// built by pipeline/ingest_drought.py. The five categories are nested (a D2 area is also D1 and D0), so the map draws
// them stacked, lightest first. Areas come from the full polygons; the map outlines are simplified (said on screen).
const { Deck, OrbitView, GeoJsonLayer, PolygonLayer } = window.deck;
const BASE = document.documentElement.dataset.base || '..';
const J = u => window.__DATA?.[u] ? Promise.resolve(window.__DATA[u]) : fetch(u.replace(/^\.\.\//, BASE + '/')).then(r => { if (!r.ok) throw new Error(u); return r.json(); });
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const T = window.T || ((e) => e), FR = window.LANG === 'fr', LOC = FR ? 'fr-CA' : 'en-CA';
const NUM = (n, d = 0) => n.toLocaleString(LOC, { minimumFractionDigits: d, maximumFractionDigits: d });
const PCT = v => (v > 0 && v < 0.005 ? (FR ? '< 1 %' : '<1%') : Math.round(v * 100) + (FR ? ' %' : '%'));
const KM = v => `${NUM(Math.round(v / 1000) * 1000)} km²`;
const NAME = FR ? { NL: 'Terre-Neuve-et-Labrador', PE: 'Île-du-Prince-Édouard', NS: 'Nouvelle-Écosse', NB: 'Nouveau-Brunswick', QC: 'Québec', ON: 'Ontario', MB: 'Manitoba', SK: 'Saskatchewan', AB: 'Alberta', BC: 'Colombie-Britannique', YT: 'Yukon', NT: 'Territoires du Nord-Ouest', NU: 'Nunavut' }
  : { NL: 'Newfoundland and Labrador', PE: 'Prince Edward Island', NS: 'Nova Scotia', NB: 'New Brunswick', QC: 'Quebec', ON: 'Ontario', MB: 'Manitoba', SK: 'Saskatchewan', AB: 'Alberta', BC: 'British Columbia', YT: 'Yukon', NT: 'Northwest Territories', NU: 'Nunavut' };
const PT = Object.keys(NAME).filter(p => p !== 'NU');   // Nunavut is outside the monitor
const CAT = [T('Abnormally dry', 'Anormalement sec'), T('Moderate drought', 'Sécheresse modérée'), T('Severe drought', 'Sécheresse grave'), T('Extreme drought', 'Sécheresse extrême'), T('Exceptional drought', 'Sécheresse exceptionnelle')];
const ODDS = [T('about once every 3 to 5 years', 'environ une fois tous les 3 à 5 ans'), T('every 5 to 10 years', 'tous les 5 à 10 ans'), T('every 10 to 20 years', 'tous les 10 à 20 ans'), T('every 20 to 25 years', 'tous les 20 à 25 ans'), T('about once in 50 years', 'environ une fois en 50 ans')];
const MLONG = (ym, short) => { const [y, m] = ym.split('-').map(Number); return new Date(Date.UTC(y, m - 1, 15)).toLocaleString(LOC, { month: short ? 'short' : 'long', year: 'numeric', timeZone: 'UTC' }); };

let D, PROV, LAKES, el, deckI, ready, PAL, view, timer = null, MAPS = {};
const S = { i: null, playing: false, hov: null };
const css = n => getComputedStyle(document.body).getPropertyValue(n).trim();
const hex = (h, f = '#888888') => { h = (h || f).replace('#', ''); if (h.length === 3) h = h.split('').map(c => c + c).join(''); return [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16)); };
const mix = (a, b, t) => a.map((v, i) => Math.round(v + (b[i] - v) * t));
function pal() {
  const land = hex(css('--land')), hot = hex(css('--warm-3'), '#D25A86'), deep = hex(css('--warm-4'), css('--warm-2') || '#8A3A5C');
  PAL = { land, line: hex(css('--boundary')), water: hex(css('--ocean')), ink: hex(css('--ink-1')), halo: hex(css('--halo')), acc: hex(css('--accent')),
    c: [mix(land, hot, 0.22), mix(land, hot, 0.45), mix(land, hot, 0.72), hot, mix(hot, deep, 0.6)] };
}
const ym = () => D.months[S.i];
const share = (a, k = 1) => a[k] / D.assessed_km2;

function build() {
  el = document.createElement('section'); el.id = 'dr'; el.className = 'nbx'; el.hidden = true; el.setAttribute('aria-label', T('Drought', 'Sécheresse'));
  el.innerHTML = `<header class="nbx-top"><button class="nbx-back" aria-label="${T('Back to the national map', 'Retour à la carte nationale')}">← Canada</button>
    <div class="nbx-title"><span class="kick">${T('Climate and land · Canadian Drought Monitor', 'Climat et territoire · Outil de surveillance des sécheresses au Canada')}</span><h1>${T('Where Canada is dry', 'Où le Canada manque d’eau')}</h1></div></header>
  <aside id="dr-side" class="nbx-side"></aside>
  <div id="dr-map" class="nbx-map" aria-label="${T('Map of drought in Canada', 'Carte de la sécheresse au Canada')}"></div>
  <div id="dr-legend" class="nbx-legend"></div>
  <div id="dr-time" class="nbx-time fi-time"></div>
  <aside id="dr-detail" class="nbx-detail"></aside>`;
  document.body.appendChild(el);
  el.querySelector('.nbx-back').onclick = close;
  el.addEventListener('click', e => {
    const b = e.target.closest('[data-dri]'); if (b) { stop(); go(+b.dataset.dri); return; }
    if (e.target.closest('[data-drplay]')) { togglePlay(); return; }
    const g = e.target.closest('[data-drgo]'); if (g) { stop(); go(D.months.indexOf(g.dataset.drgo)); }
  });
  el.addEventListener('pointermove', e => { const b = e.target.closest('[data-dri]'); const t = el.querySelector('.dr-hov'); if (!t) return; if (!b) { t.textContent = ''; return; } const i = +b.dataset.dri; t.textContent = `${MLONG(D.months[i])} · ${PCT(share(D.areas[i]))}`; });
  addEventListener('keydown', e => { if (el.hidden) return; if (e.key === 'Escape') close();
    if ((e.key === 'ArrowLeft' || e.key === 'ArrowRight') && !/INPUT|SELECT|TEXTAREA/.test(document.activeElement?.tagName || '')) { stop(); go(Math.max(0, Math.min(D.months.length - 1, S.i + (e.key === 'ArrowLeft' ? -1 : 1)))); } });
  addEventListener('resize', () => { if (!el.hidden) fit(); });
}
const map = i => MAPS[D.months[i]] ||= J(`../data/drought/m/${D.months[i]}.json`).then(d => { MAPS[D.months[i]] = Promise.resolve(d); return d; });
async function go(i) { S.i = i; map(i); if (i + 1 < D.months.length) map(i + 1); await render(); }
function stop() { S.playing = false; clearTimeout(timer); }
function togglePlay() {
  if (S.playing) { stop(); render(); return; }
  S.playing = true; if (S.i >= D.months.length - 1) S.i = 0;
  const step = async () => { if (!S.playing) return; if (S.i >= D.months.length - 1) { stop(); render(); return; } await go(S.i + 1); timer = setTimeout(step, 260); };
  render(); step();
}

const B = [3650, 650, 9100, 4450];
function homeView() { const box = el.querySelector('#dr-map').getBoundingClientRect(); const w = box.width || innerWidth, h = (box.height || innerHeight) - 130;
  const z = Math.log2(Math.min(w / (B[2] - B[0]), h / (B[3] - B[1])) * 0.98);
  return { target: [(B[0] + B[2]) / 2, (B[1] + B[3]) / 2 - 65 / 2 ** z, 0], zoom: z, rotationX: 90, rotationOrbit: 0, minZoom: z - 0.5, maxZoom: z + 6 }; }
function fit() { if (!deckI) return; view = homeView(); deckI.setProps({ viewState: view }); }

// the month strip: one bar per month, its height the share of Canada at least abnormally dry, split by category
function strip() {
  const t = el.querySelector('#dr-time'), n = D.months.length, mx = Math.max(...D.areas.map(a => a[0]));
  const bar = (a, i) => { const h = a[0] / mx * 100, st = []; let at = 0; for (let k = 4; k >= 0; k--) { const v = (a[k] - (a[k + 1] || 0)) / (a[0] || 1) * 100; st.push(`rgb(${PAL.c[k]}) ${at.toFixed(1)}% ${(at + v).toFixed(1)}%`); at += v; }
    return `<button data-dri="${i}" class="${i === S.i ? 'on' : ''}" style="--h:${h.toFixed(1)}%;--g:linear-gradient(180deg,${st.join(',')})" aria-label="${MLONG(D.months[i])}"><i></i></button>`; };
  const yrs = []; for (let i = 0; i < n; i++) if (D.months[i].endsWith('-01') && +D.months[i].slice(0, 4) % 4 === 0) yrs.push(i);
  t.innerHTML = `<button data-drplay class="play" aria-label="${S.playing ? T('Pause', 'Pause') : T('Play every month', 'Lire tous les mois')}">${S.playing ? '❚❚' : '▶'}</button>
    <div class="fi-bars dr-bars" role="group" aria-label="${T('Share of Canada at least abnormally dry, each month; choose a month', 'Part du Canada au moins anormalement sèche, chaque mois; choisissez un mois')}">${D.areas.map(bar).join('')}</div>
    <div class="fi-ax"><span class="dr-hov"></span>${yrs.map(i => `<span style="left:${((i + 0.5) / n * 100).toFixed(2)}%">${D.months[i].slice(0, 4)}</span>`).join('')}</div>`;
}
const src = () => `<p class="src">${T(`Source: Agriculture and Agri-Food Canada, Canadian Drought Monitor, monthly areas of drought, ${MLONG(D.months[0])} to ${MLONG(D.months.at(-1))} (Open Government Licence – Canada). Each month’s map is drawn by drought specialists from many indicators (precipitation, soil moisture, streamflow, vegetation, reports of impacts) and is not a single measurement. The monitor covers Canada except Nunavut and the Arctic islands; shares are of that area (7.4 million km²) and come within about 2 points of AAFC’s own monthly figures. Areas are measured on the full polygons; map outlines are simplified to about 4 km.${D.missing_months.length ? ` No file for ${D.missing_months.map(m => MLONG(m, 1)).join(', ')}.` : ''}`,
  `Source : Agriculture et Agroalimentaire Canada, Outil de surveillance des sécheresses au Canada, zones de sécheresse mensuelles, de ${MLONG(D.months[0])} à ${MLONG(D.months.at(-1))} (Licence du gouvernement ouvert – Canada). Chaque carte mensuelle est établie par des spécialistes à partir de nombreux indicateurs (précipitations, humidité du sol, débit des cours d’eau, végétation, impacts signalés); ce n’est pas une mesure unique. L’outil couvre le Canada sauf le Nunavut et les îles de l’Arctique; les parts sont calculées sur cette zone (7,4 millions de km²) et s’écartent d’au plus 2 points environ des chiffres mensuels d’AAC. Superficies mesurées sur les polygones complets; contours de la carte simplifiés à environ 4 km.${D.missing_months.length ? ` Aucun fichier pour ${D.missing_months.map(m => MLONG(m, 1)).join(', ')}.` : ''}`)}</p>`;
function side() {
  const box = el.querySelector('#dr-side'), a = D.areas[S.i], m = ym();
  const ranked = D.areas.map((x, i) => [x[1], i]).sort((p, q) => q[0] - p[0]), rank = ranked.findIndex(r => r[1] === S.i) + 1;
  const sameMonth = D.months.map((x, i) => [x, i]).filter(([x]) => x.slice(5) === m.slice(5)), avgSame = sameMonth.reduce((s, [, i]) => s + D.areas[i][1], 0) / sameMonth.length;
  const prov = PT.map(p => [p, D.prov[p][S.i][1] / D.prov_km2[p], D.prov[p][S.i]]).filter(r => r[2][0] > 0).sort((p, q) => q[1] - p[1] || q[2][0] - p[2][0]);
  const top = ranked.slice(0, 5).map(([, i]) => i);
  box.innerHTML = `<h2>${MLONG(m)}</h2>
    <div class="big"><b>${PCT(share(a))}</b><span>${T(`of the area monitored in moderate drought or worse · ${KM(a[1])}`, `de la zone surveillée en sécheresse modérée ou pire · ${KM(a[1])}`)}</span></div>
    <p class="rng">${rank === 1 ? T(`<b>The widest drought on record</b> since ${D.months[0].slice(0, 4)}.`, `<b>La sécheresse la plus étendue</b> depuis ${D.months[0].slice(0, 4)}.`)
      : T(`${rank <= 20 ? `Among the 20 widest months on record (${rank} of ${D.months.length}). ` : ''}${a[1] > avgSame * 1.15 ? 'Wider' : a[1] < avgSame * 0.85 ? 'Narrower' : 'About as wide'} than an average ${MLONG(m).split(' ')[0]} (${PCT(avgSame / D.assessed_km2)}).`,
        `${rank <= 20 ? `Parmi les 20 mois les plus étendus (${rank}e sur ${D.months.length}). ` : ''}${a[1] > avgSame * 1.15 ? 'Plus étendue' : a[1] < avgSame * 0.85 ? 'Moins étendue' : 'Aussi étendue'} qu’en moyenne pour ce mois (${PCT(avgSame / D.assessed_km2)}).`)}</p>
    <div class="dr-cats">${[0, 1, 2, 3, 4].map(k => `<div class="${a[k] ? '' : 'z'}"><i style="background:rgb(${PAL.c[k]})"></i><span>D${k} · ${CAT[k]}${k ? '' : T(' or worse', ' ou pire')}<small>${T('As rare as', 'Aussi rare que')} ${ODDS[k]}</small></span><b>${PCT(share(a, k))}</b></div>`).join('')}</div>
    <p class="def">${T('Each line counts that category or worse: the categories nest, so the shares shrink as drought deepens.', 'Chaque ligne compte cette catégorie ou pire : les catégories s’emboîtent, la part diminue à mesure que la sécheresse s’aggrave.')}</p>
    <h4>${T('Share of each province and territory in drought (D1 or worse)', 'Part de chaque province et territoire en sécheresse (D1 ou pire)')}</h4>
    <div class="fi-prov dr-prov">${prov.length ? prov.map(([p, s, v]) => `<div><span>${NAME[p]}</span><b style="--w:${(s * 100).toFixed(1)}%;background:${(() => { const st = []; let at = 0; for (let k = 4; k >= 1; k--) { const w = (v[k] - (v[k + 1] || 0)) / (v[1] || 1) * 100; st.push(`rgb(${PAL.c[k]}) ${at.toFixed(1)}% ${(at + w).toFixed(1)}%`); at += w; } return `linear-gradient(90deg,${st.reverse().join(',')})`; })()}"></b><em>${PCT(s)}</em></div>`).join('') : `<p class="def">${T('No drought mapped this month.', 'Aucune sécheresse cartographiée ce mois-ci.')}</p>`}</div>
    <h4>${T('Widest drought months', 'Mois de sécheresse les plus étendus')}</h4>
    <div class="wa-list">${top.map(i => `<button data-drgo="${D.months[i]}" class="${i === S.i ? 'on' : ''}"><span>${MLONG(D.months[i])}</span><b>${PCT(share(D.areas[i]))}</b></button>`).join('')}</div>` + src();
}
function detail() {
  el.querySelector('#dr-detail').innerHTML = `<h3>${T('How to read it', 'Comment lire la carte')}</h3>
    <p class="hint">${T('Darker means drier, compared with what is normal for that place and time of year. Press play to watch every month since 2002, or tap the strip below the map. ← → step a month.', 'Plus foncé veut dire plus sec par rapport à la normale pour ce lieu et cette période. Appuyez sur lecture pour voir chaque mois depuis 2002, ou touchez la bande sous la carte. Les touches ← → changent de mois.')}</p>
    <p class="def">${T('Drought here is measured against each region’s own normal, so a dry month in the Prairies and one in the Maritimes are rated on the same scale of rarity, not of rainfall.', 'La sécheresse est mesurée par rapport à la normale de chaque région : un mois sec dans les Prairies et un dans les Maritimes sont classés selon leur rareté, pas selon la pluie tombée.')}</p>`;
}
function legend() {
  el.querySelector('#dr-legend').innerHTML = `<div class="lg-t">${MLONG(ym())}</div>
    <div class="lg2 dr-lg">${[0, 1, 2, 3, 4].map(k => `<span><i style="background:rgb(${PAL.c[k]})"></i>D${k}</span>`).join('')}</div><div class="lg-n">${T('Abnormally dry (D0) to exceptional drought (D4)', 'De anormalement sec (D0) à sécheresse exceptionnelle (D4)')}</div>`;
}
async function layers() {
  const d = await map(S.i), key = [S.i, PAL.acc.join()].join('|');
  const polys = k => (d.d[k] || []).map(p => ({ polygon: p }));
  return [new GeoJsonLayer({ id: 'land', data: PROV, filled: true, stroked: false, getFillColor: [...PAL.land, 255], updateTriggers: { getFillColor: key } }),
    ...[0, 1, 2, 3, 4].map(k => new PolygonLayer({ id: `d${k}`, data: polys(k), getPolygon: o => o.polygon, filled: true, stroked: true, getFillColor: [...PAL.c[k], 245], getLineColor: [...PAL.c[Math.min(4, k + 1)], 160], lineWidthUnits: 'pixels', getLineWidth: 0.5, updateTriggers: { getFillColor: key, getLineColor: key } })),
    new GeoJsonLayer({ id: 'lakes', data: LAKES, filled: true, stroked: false, getFillColor: [...PAL.water, 255], updateTriggers: { getFillColor: key } }),
    new GeoJsonLayer({ id: 'lines', data: PROV, filled: false, stroked: true, getLineColor: [...PAL.line, 140], lineWidthUnits: 'pixels', getLineWidth: 0.8, updateTriggers: { getLineColor: key } })];
}
async function render() { pal(); strip(); side(); detail(); legend(); const L = await layers(); deckI.setProps({ layers: L }); el.querySelector('#dr-map').style.background = `rgb(${PAL.water})`; writeHash(); }
function writeHash() { const h = `#dr=${ym()}`; if (location.hash !== h) history.replaceState(null, '', h); }
function readHash() { const h = decodeURIComponent(location.hash); if (!h.startsWith('#dr=')) return; const v = h.slice(4).split('/')[0]; const i = D.months.indexOf(v); if (i >= 0) S.i = i; }
let prevHash = '';
async function open(opts = {}) {
  if (!el) build();
  if (!location.hash.startsWith('#dr=')) prevHash = location.hash;
  el.hidden = false; document.body.classList.add('nb-on');
  if (!ready) ready = Promise.all([J('../data/drought/cdm.json'), J('../data/provinces.geojson'), J('../data/lakes.geojson')]).then(([d, p, l]) => {
    D = d; const km = fc => { const c = x => typeof x[0] === 'number' ? [x[0] / 1e3, x[1] / 1e3] : x.map(c); return { ...fc, features: fc.features.map(f => ({ ...f, geometry: { ...f.geometry, coordinates: c(f.geometry.coordinates) } })) }; };
    PROV = km(p); LAKES = km(l); });
  await ready; if (S.i == null) S.i = D.months.length - 1; readHash(); if (opts.m && D.months.includes(opts.m)) S.i = D.months.indexOf(opts.m);
  if (!deckI) deckI = new Deck({ parent: el.querySelector('#dr-map'), views: new OrbitView({ orbitAxis: 'Z', fovy: 30 }), controller: { doubleClickZoom: true, dragRotate: false }, viewState: homeView(),
    onViewStateChange: ({ viewState }) => { view = { ...viewState, target: [Math.max(B[0], Math.min(B[2], viewState.target[0])), Math.max(B[1] - 300, Math.min(B[3], viewState.target[1])), 0] }; deckI.setProps({ viewState: view }); },
    getCursor: () => 'grab', style: { position: 'absolute', inset: 0 } });
  (window.__decks ||= {}).dr = deckI; window.MAPBTNS?.(el.querySelector('#dr-map'), () => deckI, fit);
  await render(); requestAnimationFrame(fit);
}
function close() { stop(); el.hidden = true; document.body.classList.remove('nb-on'); history.replaceState(null, '', prevHash || location.pathname + location.search); dispatchEvent(new Event('nb-close')); }
window.DROUGHT = { open, close, get state() { return S; }, get data() { return D; } };
if (location.hash.startsWith('#dr=')) open();
