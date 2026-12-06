// Cost of living by city: rent, rent in hours of work, gasoline, and renters in unaffordable housing.
// Built by pipeline/ingest_costliving.py from CMHC (via StatCan 34-10-0133), StatCan 14-10-0064, 18-10-0001 and the
// 2016/2021 censuses (98-10-0258). Each measure is shown for the cities that publish it; others say "not published".
const { Deck, OrbitView, GeoJsonLayer, ScatterplotLayer, TextLayer } = window.deck;
const BASE = document.documentElement.dataset.base || '..';
const J = u => window.__DATA?.[u] ? Promise.resolve(window.__DATA[u]) : fetch(u.replace(/^\.\.\//, BASE + '/')).then(r => { if (!r.ok) throw new Error(u); return r.json(); });
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const T = window.T || ((e) => e), FR = window.LANG === 'fr', LOC = FR ? 'fr-CA' : 'en-CA';
const NUM = (n, d = 0) => n.toLocaleString(LOC, { minimumFractionDigits: d, maximumFractionDigits: d });
const NAME = FR ? { NL: 'T.-N.-L.', PE: 'Î.-P.-É.', NS: 'N.-É.', NB: 'N.-B.', QC: 'Qc', ON: 'Ont.', MB: 'Man.', SK: 'Sask.', AB: 'Alb.', BC: 'C.-B.', YT: 'Yn', NT: 'T.N.-O.', NU: 'Nt' }
  : { NL: 'N.L.', PE: 'P.E.I.', NS: 'N.S.', NB: 'N.B.', QC: 'Que.', ON: 'Ont.', MB: 'Man.', SK: 'Sask.', AB: 'Alta.', BC: 'B.C.', YT: 'Y.T.', NT: 'N.W.T.', NU: 'Nvt.' };
const M = {
  rent: { t: T('Rent', 'Loyer'), field: 'rent', years: 'rent_years', fmt: v => `$${NUM(v)}`, unit: T('average two-bedroom rent a month', 'loyer moyen d’un deux-chambres par mois'), hi: T('Highest', 'Le plus élevé'), lo: T('Lowest', 'Le plus bas') },
  renth: { t: T('Rent in hours of work', 'Loyer en heures de travail'), field: 'renth', years: 'rent_years', fmt: v => `${NUM(v, 1)} h`, unit: T('hours at the province’s median wage to pay a month’s rent', 'heures au salaire médian de la province pour payer un mois de loyer'), hi: T('Most hours', 'Le plus d’heures'), lo: T('Fewest hours', 'Le moins d’heures') },
  gas: { t: T('Gasoline', 'Essence'), field: 'gas', years: 'gas_years', fmt: v => FR ? `${NUM(v, 1)} ¢/L` : `${NUM(v, 1)}¢/L`, unit: T('regular self-serve, yearly average', 'ordinaire libre-service, moyenne annuelle'), hi: T('Highest', 'Le plus élevé'), lo: T('Lowest', 'Le plus bas') },
  unaff: { t: T('Renters stretched', 'Locataires sous pression'), field: 'unaff_rent', years: null, fmt: v => FR ? `${NUM(v, 1)} %` : `${NUM(v, 1)}%`, unit: T('of renter households spending 30% or more of income on shelter', 'des ménages locataires qui consacrent 30 % ou plus de leur revenu au logement'), hi: T('Most stretched', 'Le plus sous pression'), lo: T('Least stretched', 'Le moins sous pression') },
};
let D, PROV, LAKES, el, deckI, ready, PAL, view;
const S = { m: 'rent', y: null, sel: null };
const css = n => getComputedStyle(document.body).getPropertyValue(n).trim();
const hex = (h, f = '#888888') => { h = (h || f).replace('#', ''); if (h.length === 3) h = h.split('').map(c => c + c).join(''); return [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16)); };
const mix = (a, b, t) => a.map((v, i) => Math.round(v + (b[i] - v) * t));
function pal() { PAL = { land: hex(css('--land')), line: hex(css('--boundary')), water: hex(css('--ocean')), ink: hex(css('--ink-1')), halo: hex(css('--halo')), acc: hex(css('--accent')), lo: hex(css('--cat-1'), '#3a6ff7'), hi: hex(css('--warm-3'), '#d25a86') }; }
const YEARS = () => S.m === 'unaff' ? [2016, 2021] : D[M[S.m].years];
const val = (c, y = S.y) => c[M[S.m].field]?.[String(y)] ?? null;
const rows = () => D.cities.map(c => [c, val(c)]).filter(r => r[1] != null).sort((a, b) => b[1] - a[1]);
const lab = c => `${c.name}, ${NAME[c.prov]}`;

function build() {
  el = document.createElement('section'); el.id = 'co'; el.className = 'nbx'; el.hidden = true; el.setAttribute('aria-label', T('Cost of living by city', 'Coût de la vie par ville'));
  el.innerHTML = `<header class="nbx-top"><button class="nbx-back" aria-label="${T('Back to the national map', 'Retour à la carte nationale')}">← Canada</button>
    <div class="nbx-title"><span class="kick">${T('Money · CMHC, Statistics Canada', 'Argent · SCHL, Statistique Canada')}</span><h1>${T('What it costs to live in each city', 'Ce que coûte la vie dans chaque ville')}</h1></div>
    <div id="co-modes" role="tablist"></div></header>
  <aside id="co-side" class="nbx-side"></aside>
  <div id="co-map" class="nbx-map" aria-label="${T('Map of costs by city', 'Carte des coûts par ville')}"></div>
  <div id="co-legend" class="nbx-legend"></div>
  <div id="co-time" class="nbx-time fi-time"></div>
  <aside id="co-detail" class="nbx-detail"></aside>
  <div id="co-tip" class="nbx-tip" role="tooltip"></div>`;
  document.body.appendChild(el);
  el.querySelector('.nbx-back').onclick = close;
  el.addEventListener('click', e => {
    const m = e.target.closest('[data-com]'); if (m) { S.m = m.dataset.com; const Y = YEARS(); if (!Y.includes(S.y)) S.y = Y.at(-1); render(); return; }
    const b = e.target.closest('[data-coy]'); if (b) { S.y = +b.dataset.coy; render(); return; }
    const f = e.target.closest('[data-coc]'); if (f) { S.sel = D.cities[+f.dataset.coc]; fly(S.sel); render(); return; }
    if (e.target.closest('[data-coclear]')) { S.sel = null; render(); }
  });
  addEventListener('keydown', e => { if (el.hidden) return; if (e.key === 'Escape') { if (S.sel) { S.sel = null; render(); } else close(); }
    if ((e.key === 'ArrowLeft' || e.key === 'ArrowRight') && !/INPUT|SELECT|TEXTAREA/.test(document.activeElement?.tagName || '')) { const Y = YEARS(), i = Y.indexOf(S.y) + (e.key === 'ArrowLeft' ? -1 : 1); if (i >= 0 && i < Y.length) { S.y = Y[i]; render(); } } });
  addEventListener('resize', () => { if (!el.hidden) fit(); });
}
const B = [3600, 700, 9150, 3150];
function homeView() { const box = el.querySelector('#co-map').getBoundingClientRect(); const w = box.width || innerWidth, h = (box.height || innerHeight) - 120;
  const z = Math.log2(Math.min(w / (B[2] - B[0]), h / (B[3] - B[1])) * 0.98);
  return { target: [(B[0] + B[2]) / 2, (B[1] + B[3]) / 2 - 60 / 2 ** z, 0], zoom: z, rotationX: 90, rotationOrbit: 0, minZoom: z - 0.5, maxZoom: z + 8 }; }
function fit() { if (!deckI) return; view = homeView(); deckI.setProps({ viewState: view }); }
function fly(c) { if (!c.xy) return; const h = homeView(); view = { ...view, target: [c.xy[0], c.xy[1], 0], zoom: h.zoom + 2.2, transitionDuration: 900 }; deckI.setProps({ viewState: view }); }

function modes() { el.querySelector('#co-modes').innerHTML = Object.entries(M).map(([k, m]) => `<button data-com="${k}" role="tab" aria-selected="${k === S.m}" class="${k === S.m ? 'on' : ''}">${m.t}</button>`).join(''); }
function strip() {
  const Y = YEARS(), n = Y.length, avg = Y.map(y => { const v = D.cities.map(c => val(c, y)).filter(x => x != null); return v.length ? v.reduce((a, b) => a + b, 0) / v.length : 0; }), mx = Math.max(...avg);
  el.querySelector('#co-time').innerHTML = `<span class="mi-st">${S.m === 'unaff' ? T('Census year', 'Année du recensement') : T('Average of the cities shown, each year', 'Moyenne des villes montrées, chaque année')}</span>
    <div class="fi-bars" role="group" aria-label="${T('Choose a year', 'Choisissez une année')}">${Y.map((y, i) => `<button data-coy="${y}" class="${y === S.y ? 'on' : ''}" style="--h:${(avg[i] / mx * 100).toFixed(1)}%" aria-label="${y}"><i></i></button>`).join('')}</div>
    <div class="fi-ax">${Y.map((y, i) => (n <= 4 || y % 5 === 0) ? `<span style="left:${((i + 0.5) / n * 100).toFixed(2)}%">${y}</span>` : '').join('')}</div>`;
}
const SRC = { rent: T('CMHC Rental Market Survey (October), via Statistics Canada 34-10-0133: purpose-built rental buildings, sitting and new tenants.', 'Enquête sur les logements locatifs de la SCHL (octobre), via Statistique Canada 34-10-0133 : immeubles locatifs, locataires anciens et nouveaux.'),
  renth: T('Rent (CMHC, 34-10-0133) divided by the province’s median hourly wage of all employees (Statistics Canada 14-10-0064).', 'Loyer (SCHL, 34-10-0133) divisé par le salaire horaire médian de la province (Statistique Canada 14-10-0064).'),
  gas: T('Statistics Canada 18-10-0001. Prices include taxes, which differ by province and city. Ottawa-Gatineau: Ontario part; Charlottetown: with Summerside.', 'Statistique Canada 18-10-0001. Les prix comprennent les taxes, qui varient selon la province et la ville. Ottawa-Gatineau : partie ontarienne; Charlottetown : avec Summerside.'),
  unaff: T('Census 2016 and 2021 (Statistics Canada 98-10-0258), 25% sample. 2021 uses 2020 incomes, which included temporary pandemic income supports; Statistics Canada notes housing-need rates fell as those transfers rose, so compare the two censuses with care.', 'Recensements de 2016 et 2021 (Statistique Canada 98-10-0258), échantillon de 25 %. 2021 utilise les revenus de 2020, qui comprenaient des aides temporaires liées à la pandémie; Statistique Canada note que les besoins en logement ont baissé pendant que ces transferts augmentaient : comparez avec prudence.') };
function side() {
  const m = M[S.m], R = rows(), n = R.length, Y = YEARS(), y0 = Y[0];
  const mx = R[0]?.[1] || 1, mn = R.at(-1)?.[1] || 0;
  const growth = S.m !== 'unaff' && S.y !== y0 ? R.map(([c, v]) => [c, val(c, y0) != null ? v / val(c, y0) - 1 : null]).filter(r => r[1] != null).sort((a, b) => b[1] - a[1]) : [];
  el.querySelector('#co-side').innerHTML = `<h2>${m.t}, ${S.y}${S.m === 'gas' && S.y === D.gas_years.at(-1) ? '' : ''}</h2>
    <div class="big"><b>${n ? `${m.fmt(mn)} – ${m.fmt(mx)}` : '—'}</b><span>${m.unit}, ${T(`across ${n} cities`, `dans ${n} villes`)}</span></div>
    ${n ? `<p class="rng">${m.hi}: <b>${esc(lab(R[0][0]))}</b> · ${m.lo}: <b>${esc(lab(R.at(-1)[0]))}</b></p>` : ''}
    ${S.m === 'gas' ? `<p class="def">${T(`Latest month: ${D.gas_last_month}.`, `Dernier mois : ${D.gas_last_month}.`)}</p>` : ''}
    <div class="fi-prov co-rank">${R.map(([c, v]) => `<div><span><button data-coc="${D.cities.indexOf(c)}" class="co-name${S.sel === c ? ' on' : ''}">${esc(lab(c))}</button></span><b style="--w:${(v / mx * 100).toFixed(1)}%;background:rgb(${mix(PAL.lo, PAL.hi, (v - mn) / ((mx - mn) || 1))})"></b><em>${m.fmt(v)}</em></div>`).join('')}</div>
    ${growth.length ? `<h4>${T(`Change since ${y0}`, `Variation depuis ${y0}`)}</h4><p class="def">${T(`Fastest: <b>${esc(lab(growth[0][0]))}</b> (+${NUM(Math.round(growth[0][1] * 100))}%) · Slowest: <b>${esc(lab(growth.at(-1)[0]))}</b> (${growth.at(-1)[1] >= 0 ? '+' : ''}${NUM(Math.round(growth.at(-1)[1] * 100))}%).`, `Hausse la plus rapide : <b>${esc(lab(growth[0][0]))}</b> (+${NUM(Math.round(growth[0][1] * 100))} %). La plus lente : <b>${esc(lab(growth.at(-1)[0]))}</b> (${growth.at(-1)[1] >= 0 ? '+' : ''}${NUM(Math.round(growth.at(-1)[1] * 100))} %).`)}${S.m === 'rent' || S.m === 'gas' ? T(' In current dollars, not adjusted for inflation.', ' En dollars courants, non ajustés pour l’inflation.') : ''}</p>` : ''}
    <p class="src">${T('Source: ', 'Source : ')}${SRC[S.m]}${D.unplaced.length ? T(` Listed but not on the map (no location in the files used): ${D.unplaced.join(', ')}.`, ` Dans la liste mais pas sur la carte (aucun lieu dans les fichiers utilisés) : ${D.unplaced.join(', ')}.`) : ''}</p>`;
}
function detail() {
  const box = el.querySelector('#co-detail'), c = S.sel;
  if (!c) { box.innerHTML = `<h3>${T('Tap a city', 'Touchez une ville')}</h3><p class="hint">${T('Bigger and pinker means higher. Each measure covers the cities that publish it, so the lists differ. Tap a year under the map, or use ← →.', 'Plus gros et plus rose veut dire plus élevé. Chaque mesure couvre les villes qui la publient : les listes diffèrent. Touchez une année sous la carte, ou utilisez ← →.')}</p>`; return; }
  const row = (k, y) => { const v = c[M[k].field]?.[String(y)]; return `<dt>${M[k].t}${k === 'unaff' ? '' : ''} <small>${y}</small></dt><dd>${v == null ? T('not published', 'non publié') : M[k].fmt(v)}</dd>`; };
  const spark = (f, Y) => { const v = Y.map(y => c[f]?.[String(y)] ?? null), mx = Math.max(1e-9, ...v.filter(x => x != null)); return v.some(x => x != null) ? `<div class="po-spark">${v.map((x, i) => `<i class="${x == null ? 'z' : ''}${Y[i] === S.y ? ' on' : ''}" style="--h:${x == null ? 0 : Math.max(2, x / mx * 100).toFixed(1)}%" title="${Y[i]}"></i>`).join('')}</div><div class="po-ax"><span>${Y[0]}</span><span>${Y.at(-1)}</span></div>` : ''; };
  box.innerHTML = `<div class="dt-h"><div><span class="kick">${NAME[c.prov]}</span><h3>${esc(c.name)}</h3></div><button data-coclear aria-label="${T('Close', 'Fermer')}">×</button></div>
    <dl class="wa-dl">${row('rent', D.rent_years.at(-1))}${row('renth', D.rent_years.at(-1))}${row('gas', D.gas_years.at(-1))}${row('unaff', 2021)}</dl>
    ${c.rent ? `<h4>${T('Rent, every year', 'Loyer, chaque année')}</h4>${spark('rent', D.rent_years)}` : ''}
    ${c.gas ? `<h4>${T('Gasoline, every year', 'Essence, chaque année')}</h4>${spark('gas', D.gas_years)}` : ''}
    <p class="def">${T('“Not published” means the source table has no figure for this city. Missing, not zero.', '« Non publié » : le tableau source n’a pas de valeur pour cette ville. Manquant, pas zéro.')}</p>`;
}
function legend() { const m = M[S.m]; el.querySelector('#co-legend').innerHTML = `<div class="lg-t">${m.t}, ${S.y}</div><div class="co-grad"><span>${T('lower', 'plus bas')}</span><i style="background:linear-gradient(90deg,rgb(${PAL.lo}),rgb(${PAL.hi}))"></i><span>${T('higher', 'plus haut')}</span></div>`; }
function layers() {
  const R = rows().filter(r => r[0].xy), mx = R[0]?.[1] || 1, mn = R.at(-1)?.[1] || 0, key = [S.m, S.y, S.sel?.name, PAL.acc.join()].join('|');
  const t = v => (v - mn) / ((mx - mn) || 1);
  const labelled = new Set([R[0], R.at(-1)].filter(Boolean).map(r => r[0]).concat(S.sel ? [S.sel] : []));
  return [new GeoJsonLayer({ id: 'land', data: PROV, filled: true, stroked: true, getFillColor: [...PAL.land, 255], getLineColor: [...PAL.line, 110], lineWidthUnits: 'pixels', getLineWidth: 0.8, updateTriggers: { getFillColor: key, getLineColor: key } }),
    new GeoJsonLayer({ id: 'lakes', data: LAKES, filled: true, stroked: false, getFillColor: [...PAL.water, 255], updateTriggers: { getFillColor: key } }),
    new ScatterplotLayer({ id: 'cities', data: [...R].reverse(), pickable: true, getPosition: r => [r[0].xy[0], r[0].xy[1], 0], radiusUnits: 'pixels', getRadius: r => 5 + 11 * t(r[1]),
      getFillColor: r => [...mix(PAL.lo, PAL.hi, t(r[1])), 225], stroked: true, getLineColor: r => S.sel === r[0] ? [...PAL.ink, 255] : [...PAL.halo, 230], lineWidthUnits: 'pixels', getLineWidth: r => S.sel === r[0] ? 2.5 : 1.2,
      parameters: { depthTest: false }, updateTriggers: { getFillColor: key, getLineColor: key, getLineWidth: key, getRadius: key } }),
    new TextLayer({ id: 'co-lab', data: R.filter(r => labelled.has(r[0])), getPosition: r => [r[0].xy[0], r[0].xy[1], 0], getText: r => `${r[0].name} ${M[S.m].fmt(r[1])}`, getSize: 12.5, getColor: [...PAL.ink, 255], getPixelOffset: r => [0, -(9 + 11 * t(r[1]))],
      fontFamily: (css('--font-ui').split(',')[0].replace(/"/g, '').trim() || 'sans-serif'), fontWeight: 600, outlineWidth: 5, outlineColor: [...PAL.halo, 235], fontSettings: { sdf: true }, characterSet: 'auto', parameters: { depthTest: false }, updateTriggers: { getText: key, getPixelOffset: key } })];
}
function tip({ object: r, x, y }) { const t = el.querySelector('#co-tip'); if (!r) { t.style.display = 'none'; return; } t.innerHTML = `<b>${esc(lab(r[0]))}</b><span>${M[S.m].fmt(r[1])}</span>`; t.style.display = 'block'; t.style.left = x + 14 + 'px'; t.style.top = y + 14 + 'px'; }
function render() { pal(); modes(); strip(); side(); detail(); legend(); deckI.setProps({ layers: layers() }); el.querySelector('#co-map').style.background = `rgb(${PAL.water})`; writeHash(); }
function writeHash() { const h = `#co=${S.m}/${S.y}`; if (location.hash !== h) history.replaceState(null, '', h); }
function readHash() { const h = decodeURIComponent(location.hash); if (!h.startsWith('#co=')) return; const [m, y] = h.slice(4).split('/'); if (M[m]) S.m = m; const Y = YEARS(); S.y = Y.includes(+y) ? +y : Y.at(-1); }
let prevHash = '';
async function open(opts = {}) {
  if (!el) build();
  if (!location.hash.startsWith('#co=')) prevHash = location.hash;
  el.hidden = false; document.body.classList.add('nb-on');
  if (!ready) ready = Promise.all([J('../data/costliving/cities.json'), J('../data/provinces.geojson'), J('../data/lakes.geojson')]).then(([d, p, l]) => {
    D = d; const km = fc => { const c = x => typeof x[0] === 'number' ? [x[0] / 1e3, x[1] / 1e3] : x.map(c); return { ...fc, features: fc.features.map(f => ({ ...f, geometry: { ...f.geometry, coordinates: c(f.geometry.coordinates) } })) }; };
    PROV = km(p); LAKES = km(l); });
  await ready; if (S.y == null) S.y = YEARS().at(-1); readHash(); if (opts.m && M[opts.m]) { S.m = opts.m; S.y = YEARS().at(-1); }
  if (opts.city) S.sel = D.cities.find(c => c.name === opts.city) || null;
  if (!deckI) deckI = new Deck({ parent: el.querySelector('#co-map'), views: new OrbitView({ orbitAxis: 'Z', fovy: 30 }), controller: { doubleClickZoom: true, dragRotate: false }, viewState: homeView(),
    onViewStateChange: ({ viewState }) => { view = { ...viewState, target: [Math.max(B[0], Math.min(B[2], viewState.target[0])), Math.max(B[1] - 300, Math.min(B[3] + 600, viewState.target[1])), 0] }; deckI.setProps({ viewState: view }); },
    getCursor: ({ isHovering }) => isHovering ? 'pointer' : 'grab', onHover: tip, onClick: info => { if (!info.object) return; S.sel = info.object[0]; render(); }, style: { position: 'absolute', inset: 0 } });
  (window.__decks ||= {}).co = deckI; window.MAPBTNS?.(el.querySelector('#co-map'), () => deckI, fit);
  render(); requestAnimationFrame(fit);
}
function close() { el.hidden = true; document.body.classList.remove('nb-on'); history.replaceState(null, '', prevHash || location.pathname + location.search); dispatchEvent(new Event('nb-close')); }
window.COSTLIVING = { open, close, get state() { return S; }, get data() { return D; } };
if (location.hash.startsWith('#co=')) open();
