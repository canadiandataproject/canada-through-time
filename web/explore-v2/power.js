// Power (2026-12-08): where a place's electricity comes from, what it is made from, and what it costs. Pick a town, see the
// plants on its provincial grid with power running along the lines to it, the province's mix every year since 2008, what
// crosses its borders, and the price of 1,000 kWh in the nearest big city. Built by pipeline/ingest_power.py.
// Canada's grids are provincial, so "your grid" is your province. Lines join a town to the biggest plants in its province
// and the nearest ones; power does not follow one path, so they show likely sources, not a measured route. Said on screen.
const { Deck, OrbitView, GeoJsonLayer, ScatterplotLayer, TextLayer, LineLayer } = window.deck;
const BASE = document.documentElement.dataset.base || '..';
const J = u => window.__DATA?.[u] ? Promise.resolve(window.__DATA[u]) : fetch(u.replace(/^\.\.\//, BASE + '/')).then(r => { if (!r.ok) throw new Error(u); return r.json(); });
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const T = window.T || ((e) => e), FR = window.LANG === 'fr', LOC = FR ? 'fr-CA' : 'en-CA';
const NUM = (n, d = 0) => n.toLocaleString(LOC, { minimumFractionDigits: d, maximumFractionDigits: d });
const PCT = v => v > 0 && v < 0.005 ? (FR ? '< 1 %' : '<1%') : `${NUM(Math.round(v * 100))}${FR ? ' %' : '%'}`;
const NAME = FR ? { CA: 'Canada', NL: 'Terre-Neuve-et-Labrador', PE: 'Île-du-Prince-Édouard', NS: 'Nouvelle-Écosse', NB: 'Nouveau-Brunswick', QC: 'Québec', ON: 'Ontario', MB: 'Manitoba', SK: 'Saskatchewan', AB: 'Alberta', BC: 'Colombie-Britannique', YT: 'Yukon', NT: 'Territoires du Nord-Ouest', NU: 'Nunavut' }
  : { CA: 'Canada', NL: 'Newfoundland and Labrador', PE: 'Prince Edward Island', NS: 'Nova Scotia', NB: 'New Brunswick', QC: 'Quebec', ON: 'Ontario', MB: 'Manitoba', SK: 'Saskatchewan', AB: 'Alberta', BC: 'British Columbia', YT: 'Yukon', NT: 'Northwest Territories', NU: 'Nunavut' };
// French: "au Québec", "en Ontario", "du Manitoba"…
const AU = { CA: 'au Canada', NL: 'à Terre-Neuve-et-Labrador', PE: 'à l’Île-du-Prince-Édouard', NS: 'en Nouvelle-Écosse', NB: 'au Nouveau-Brunswick', QC: 'au Québec', ON: 'en Ontario', MB: 'au Manitoba', SK: 'en Saskatchewan', AB: 'en Alberta', BC: 'en Colombie-Britannique', YT: 'au Yukon', NT: 'dans les Territoires du Nord-Ouest', NU: 'au Nunavut' };
const DU = { CA: 'du Canada', NL: 'de Terre-Neuve-et-Labrador', PE: 'de l’Île-du-Prince-Édouard', NS: 'de la Nouvelle-Écosse', NB: 'du Nouveau-Brunswick', QC: 'du Québec', ON: 'de l’Ontario', MB: 'du Manitoba', SK: 'de la Saskatchewan', AB: 'de l’Alberta', BC: 'de la Colombie-Britannique', YT: 'du Yukon', NT: 'des Territoires du Nord-Ouest', NU: 'du Nunavut' };
const GWH = v => v > 0 && v < 1 ? (FR ? '< 1 GWh' : '<1 GWh') : v >= 1000 ? `${NUM(v / 1000, v >= 10000 ? 0 : 1)} TWh` : `${NUM(v)} GWh`;
const MW = v => `${NUM(v, v < 10 ? 1 : 0)} MW`;
const fold = s => s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[’'.]/g, '').replace(/\s+/g, ' ').trim();

let D, TOWNS, PROV, LAKES, el, deckI, ready, PAL, view, raf = 0, t0 = 0;
const S = { p: 'CA', t: null, y: null, f: null, sel: null };
const css = n => getComputedStyle(document.body).getPropertyValue(n).trim();
const hex = (h, f = '#888888') => { h = (h || f).replace('#', ''); if (h.length === 3) h = h.split('').map(c => c + c).join(''); return [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16)); };
const DARK = () => { const [r, g, b] = hex(css('--land')); return document.body.classList.contains('dark') || r * 0.299 + g * 0.587 + b * 0.114 < 128; };
function pal() {
  // nine fuels, one fixed set that reads on both themes (no orange): hydro blue, nuclear violet, wind teal, solar yellow,
  // gas magenta, coal near-black (light grey on dark), oil plum, biomass green, other grey
  const dk = DARK();
  PAL = { land: hex(css('--land')), line: hex(css('--boundary')), water: hex(css('--ocean')), ink: hex(css('--ink-1')), ink2: hex(css('--ink-2')), halo: hex(css('--halo')), acc: hex(css('--accent')),
    f: (dk ? ['#6FA0FF', '#B89BFF', '#4CC9DB', '#E8D44D', '#F07AB4', '#D5DBE5', '#C58FB0', '#4FD1A5', '#8B95A7'] : ['#2457D6', '#7A4FCC', '#0F8597', '#B89B00', '#C42B78', '#2B2F38', '#8A3D69', '#13896A', '#8C95A5']).map(h => hex(h)) };
}
const PI = () => D.provinces.indexOf(S.p);
const YI = () => D.years.indexOf(S.y);
const mixOf = (g, i = YI()) => D.mix[g][i];
const shares = r => { const t = r.reduce((a, b) => a + b, 0) || 1; return r.map(v => v / t); };
const town = () => S.t == null ? null : TOWNS[S.t];
const fname = k => FR ? D.fuels[k][2] : D.fuels[k][1];
const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);

function build() {
  el = document.createElement('section'); el.id = 'pw'; el.className = 'nbx'; el.hidden = true; el.setAttribute('aria-label', T('Where your power comes from', 'D’où vient votre électricité'));
  el.innerHTML = `<header class="nbx-top"><button class="nbx-back" aria-label="${T('Back to the national map', 'Retour à la carte nationale')}">← Canada</button>
    <div class="nbx-title"><span class="kick">${T('Energy · Statistics Canada, Natural Resources Canada, Hydro-Québec', 'Énergie · Statistique Canada, Ressources naturelles Canada, Hydro-Québec')}</span><h1>${T('Where your power comes from', 'D’où vient votre électricité')}</h1></div>
    <div id="pw-modes" role="tablist" aria-label="${T('Show plants by source', 'Centrales par source')}"></div></header>
  <aside id="pw-side" class="nbx-side"><div class="pw-find"><label for="pw-q">${T('Your town', 'Votre localité')}</label><input id="pw-q" type="search" autocomplete="off" spellcheck="false" placeholder="${T('Type a city, town or hamlet', 'Tapez une ville, un village, un hameau')}"><div id="pw-sug" role="listbox"></div></div><div id="pw-body"></div></aside>
  <div id="pw-map" class="nbx-map" aria-label="${T('Map of power plants', 'Carte des centrales électriques')}"></div>
  <div id="pw-legend" class="nbx-legend"></div>
  <div id="pw-time" class="nbx-time fi-time"></div>
  <aside id="pw-detail" class="nbx-detail"></aside>
  <div id="pw-tip" class="nbx-tip" role="tooltip"></div>`;
  document.body.appendChild(el);
  if (matchMedia('(max-width: 900px)').matches) el.querySelector('.nbx-top').insertBefore(el.querySelector('.pw-find'), el.querySelector('#pw-modes'));   // phone: the town box first, above the map
  el.querySelector('.nbx-back').onclick = close;
  const q = el.querySelector('#pw-q'), sug = el.querySelector('#pw-sug');
  q.addEventListener('input', () => suggest(q.value));
  q.addEventListener('keydown', e => { if (e.key === 'Enter') { const b = sug.querySelector('button'); if (b) b.click(); } if (e.key === 'ArrowDown') { sug.querySelector('button')?.focus(); e.preventDefault(); } });
  sug.addEventListener('keydown', e => { const b = e.target.closest('button'); if (!b) return; if (e.key === 'ArrowDown') { (b.nextElementSibling || b).focus(); e.preventDefault(); } if (e.key === 'ArrowUp') { (b.previousElementSibling || q).focus(); e.preventDefault(); } });
  el.addEventListener('click', e => {
    const tw = e.target.closest('[data-pwt]'); if (tw) { pickTown(+tw.dataset.pwt); return; }
    const m = e.target.closest('[data-pwf]'); if (m) { S.f = m.dataset.pwf === '' ? null : +m.dataset.pwf; S.sel = null; render(); return; }
    const b = e.target.closest('[data-pwy]'); if (b) { S.y = +b.dataset.pwy; render(); return; }
    const p = e.target.closest('[data-pwp]'); if (p) { S.sel = +p.dataset.pwp; fly(D.plants[S.sel], 2.5); render(); return; }
    const g = e.target.closest('[data-pwg]'); if (g) { setProv(g.dataset.pwg); return; }
    if (e.target.closest('[data-pwclear]')) { S.sel = null; render(); }
    if (e.target.closest('[data-pwtclear]')) { S.t = null; q.value = ''; render(); fit(); }
  });
  addEventListener('keydown', e => { if (el.hidden) return; if (e.key === 'Escape') { if (S.sel != null) { S.sel = null; render(); } else if (document.activeElement !== q) close(); }
    if ((e.key === 'ArrowLeft' || e.key === 'ArrowRight') && !/INPUT|SELECT|TEXTAREA/.test(document.activeElement?.tagName || '')) { const i = YI() + (e.key === 'ArrowLeft' ? -1 : 1); if (i >= 0 && i < D.years.length) { S.y = D.years[i]; render(); } } });
  addEventListener('resize', () => { if (!el.hidden) fit(); });
}

// ---- finding a town
function suggest(v) {
  const box = el.querySelector('#pw-sug'), f = fold(v);
  if (f.length < 2) { box.innerHTML = ''; return; }
  const hits = []; for (let i = 0; i < TOWNS.length && hits.length < 400; i++) { const n = TOWNS[i][5]; if (n.startsWith(f)) hits.push([0, TOWNS[i][4], i]); else if (n.includes(f)) hits.push([1, TOWNS[i][4], i]); }
  hits.sort((a, b) => a[0] - b[0] || a[1] - b[1] || TOWNS[a[2]][0].length - TOWNS[b[2]][0].length);
  box.innerHTML = hits.slice(0, 7).map(([, , i]) => `<button data-pwt="${i}" role="option">${esc(TOWNS[i][0])}<i>${NAME[D.provinces[TOWNS[i][1]]]}</i></button>`).join('')
    || `<p class="hint">${T('No official place by that name. Try the nearest town.', 'Aucun lieu officiel de ce nom. Essayez la localité la plus proche.')}</p>`;
}
function pickTown(i) {
  S.t = i; S.p = D.provinces[TOWNS[i][1]]; S.sel = null;
  el.querySelector('#pw-q').value = TOWNS[i][0]; el.querySelector('#pw-sug').innerHTML = '';
  render(); const t = TOWNS[i]; fly([t[2], t[3]], 1.6);
}
function setProv(g) { if (!NAME[g]) return; S.p = g; S.t = null; S.sel = null; el.querySelector('#pw-q').value = ''; render(); if (g === 'CA') fit(); else flyProv(g); }

// ---- the plants a place most likely draws on: the biggest in its province, and the nearest to it
function sources() {
  if (S.p === 'CA') return [];
  const pi = PI(), all = D.plants.map((p, i) => [p, i]).filter(([p]) => p[5] === pi);
  const big = all.slice(0, 5).map(([, i]) => i);          // plants are sorted largest first
  const t = town(); if (!t) return big.map(i => [i, 'big']);
  const near = all.filter(([p, i]) => !big.includes(i) && p[4] >= 10).sort((a, b) => dist(a[0], [t[2], t[3]]) - dist(b[0], [t[2], t[3]])).slice(0, 3).map(([, i]) => i);
  return [...big.map(i => [i, 'big']), ...near.map(i => [i, 'near'])];
}

// ---- view
const B = [3600, 700, 9150, 4300];
function homeView() { const box = el.querySelector('#pw-map').getBoundingClientRect(); const w = box.width || innerWidth, h = (box.height || innerHeight) - 120;
  const z = Math.log2(Math.min(w / (B[2] - B[0]), h / (B[3] - B[1])) * 0.98);
  return { target: [(B[0] + B[2]) / 2, (B[1] + B[3]) / 2 - 60 / 2 ** z, 0], zoom: z, rotationX: 90, rotationOrbit: 0, minZoom: z - 0.5, maxZoom: z + 8 }; }
function fit() { if (!deckI) return; view = homeView(); deckI.setProps({ viewState: view }); }
function fly(p, dz = 2) { if (!p || p[0] == null) return; const h = homeView(); view = { ...view, target: [p[0], p[1], 0], zoom: h.zoom + dz, transitionDuration: 900 }; deckI.setProps({ viewState: view }); }
function flyProv(g) {
  const f = PROV.features.find(x => x.properties.abbr === g); if (!f) return;
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity; const walk = c => { if (typeof c[0] === 'number') { x0 = Math.min(x0, c[0]); x1 = Math.max(x1, c[0]); y0 = Math.min(y0, c[1]); y1 = Math.max(y1, c[1]); } else c.forEach(walk); }; walk(f.geometry.coordinates);
  const box = el.querySelector('#pw-map').getBoundingClientRect(), h = homeView();
  const z = Math.min(h.zoom + 3, Math.log2(Math.min((box.width || innerWidth) / (x1 - x0), ((box.height || innerHeight) - 160) / (y1 - y0)) * 0.8));
  view = { ...view, target: [(x0 + x1) / 2, (y0 + y1) / 2, 0], zoom: Math.max(h.zoom, z), transitionDuration: 900 }; deckI.setProps({ viewState: view });
}

// ---- panels
function modes() { const m = el.querySelector('#pw-modes');
  m.innerHTML = `<button data-pwf="" role="tab" aria-selected="${S.f == null}" class="${S.f == null ? 'on' : ''}">${T('All plants', 'Toutes')}</button>` + D.fuels.slice(0, 8).map((f, k) => `<button data-pwf="${k}" role="tab" aria-selected="${S.f === k}" class="${S.f === k ? 'on' : ''}"><i style="background:rgb(${PAL.f[k]})"></i>${FR ? f[2] : f[1]}</button>`).join('');
  const on = m.querySelector('.on'); if (on && m.scrollWidth > m.clientWidth) m.scrollLeft = on.offsetLeft - 16; }
function strip() {
  const n = D.years.length, rows = D.mix[S.p];
  el.querySelector('#pw-time').innerHTML = `<span class="mi-st">${T(`What ${NAME[S.p]} made its electricity from, each year`, `Sources de l’électricité produite, ${NAME[S.p]}, chaque année`)}</span>
    <div class="fi-bars pw-bars" role="group" aria-label="${T('Choose a year', 'Choisissez une année')}">${D.years.map((y, i) => { const r = rows[i]; if (!r) return `<button data-pwy="${y}" disabled aria-label="${y}: ${T('not published', 'non publié')}"><i class="z"></i></button>`;
      const s = shares(r); return `<button data-pwy="${y}" class="${y === S.y ? 'on' : ''}" aria-label="${y}">${s.map((v, k) => v > 0.002 ? `<i style="height:${(v * 100).toFixed(2)}%;background:rgb(${PAL.f[k]})"></i>` : '').reverse().join('')}</button>`; }).join('')}</div>
    <div class="fi-ax">${D.years.map((y, i) => y % 5 === 0 || i === n - 1 ? `<span style="left:${((i + 0.5) / n * 100).toFixed(2)}%">${y}</span>` : '').join('')}</div>`;
}
const src = () => `<p class="src">${T(`Sources: Statistics Canada, Tables 25-10-0015, 25-10-0016, 25-10-0019 and 25-10-0084 (generation and trade, ${D.years[0]}–${D.years.at(-1)}); Natural Resources Canada, North American Cooperation on Energy Information (plants of 100 MW or more, and renewable plants of 1 MW or more, as of 2017; border crossings); Hydro-Québec, Comparison of Electricity Prices in Major North American Cities, 2025; place names from the Canadian Geographical Names Database. The split of fuel power into coal, gas, oil and biomass, and the plant changes since 2017, are this project’s.`,
  `Sources : Statistique Canada, tableaux 25-10-0015, 25-10-0016, 25-10-0019 et 25-10-0084 (production et échanges, ${D.years[0]}–${D.years.at(-1)}); Ressources naturelles Canada, Coopération nord-américaine en matière d’information sur l’énergie (centrales de 100 MW et plus, et centrales renouvelables de 1 MW et plus, en 2017; passages frontaliers); Hydro-Québec, Comparaison des prix de l’électricité dans les grandes villes nord-américaines, 2025; noms de lieux de la Base de données toponymiques du Canada. La répartition de l’électricité thermique entre charbon, gaz, pétrole et biomasse, et les changements de centrales depuis 2017, sont ceux du projet.`)}</p>`;
function bars(rows, fmt, opt = {}) { const mx = Math.max(1e-9, ...rows.map(r => r[1])); return `<div class="fi-prov">${rows.map(([l, v, cls, col]) => `<div class="${cls || ''}"><span>${l}</span><b style="--w:${(v / mx * 100).toFixed(1)}%${col ? `;background:rgb(${col})` : ''}"></b><em>${fmt(v)}</em></div>`).join('')}</div>`; }
function priceCity() {
  const c = D.prices.cities.filter(x => D.provinces[x[1]] === S.p); if (!c.length) return null;
  const t = town(); if (!t || c.length === 1) return c.find(x => x[0] === 'Toronto' || x[0] === 'Calgary') || c[0];   // no town: the largest city
  return c.slice().sort((a, b) => dist([a[2], a[3]], [t[2], t[3]]) - dist([b[2], b[3]], [t[2], t[3]]))[0];
}
function side() {
  const i = YI(), r = mixOf(S.p), t = town(), g = S.p, k0 = D.years.indexOf(D.years[0]);
  const body = el.querySelector('#pw-body');
  if (!r) { body.innerHTML = `<h2>${NAME[g]}, ${S.y}</h2><p class="def">${T('Statistics Canada did not publish a full year for this place and year.', 'Statistique Canada n’a pas publié d’année complète pour ce lieu et cette année.')}</p>` + src(); return; }
  const s = shares(r), tot = r.reduce((a, b) => a + b, 0), clean = s[0] + s[1] + s[2] + s[3], burn = s[4] + s[5] + s[6];
  const r0 = D.mix[g][k0], s0 = r0 ? shares(r0) : null;
  let big = null; if (s0 && i > 0) { for (let k = 0; k < s.length; k++) { const d = s[k] - s0[k]; if (!big || Math.abs(d) > Math.abs(big[1])) big = [k, d]; } }
  const order = s.map((v, k) => [k, v]).filter(([, v]) => v >= 0.0005).sort((a, b) => b[1] - a[1]);
  const tr = D.trade[g][i], [gen, use, rp, dp, ru, du] = tr || [];
  const inn = (rp || 0) + (ru || 0), out = (dp || 0) + (du || 0);
  const src_ = sources(), pc = priceCity();
  const here = t ? `${esc(t[0])}, ${D.provinces[t[1]]}` : NAME[g];
  body.innerHTML = `<h2>${here}${t ? `<button class="pw-x" data-pwtclear aria-label="${T('Clear the town', 'Effacer la localité')}">×</button>` : ''}</h2>
    ${t ? `<p class="pw-grid">${T(`On the ${NAME[g]} grid. Canada’s grids are run province by province, so this is the power ${esc(t[0])} draws on.`, `Sur le réseau ${DU[g]}. Au Canada, les réseaux sont provinciaux : c’est l’électricité dont dispose ${esc(t[0])}.`)}</p>` : ''}
    <div class="big"><b>${PCT(clean)}</b><span>${T(`of the electricity made in ${NAME[g]} in ${S.y} came from water, uranium, wind and sun. ${PCT(burn)} came from burning gas, coal and oil.`, `de l’électricité produite ${AU[g]} en ${S.y} venait de l’eau, de l’uranium, du vent et du soleil. ${PCT(burn)} venait de la combustion de gaz, de charbon et de pétrole.`)}</span></div>
    <div class="pw-stack" aria-hidden="true">${order.map(([k, v]) => `<i style="width:${(v * 100).toFixed(2)}%;background:rgb(${PAL.f[k]})"></i>`).join('')}</div>
    <div class="pw-key">${order.map(([k, v]) => `<span><i style="background:rgb(${PAL.f[k]})"></i>${fname(k)} <b>${PCT(v)}</b><em>${GWH(r[k])}</em></span>`).join('')}</div>
    ${big && Math.abs(big[1]) >= 0.03 ? `<p class="rng">${T(`Biggest change since ${D.years[0]}: ${fname(big[0]).toLowerCase()}, from ${PCT(s0[big[0]])} to ${PCT(s[big[0]])} of what ${NAME[g]} made.`, `Plus grand changement depuis ${D.years[0]} : ${fname(big[0]).toLowerCase()}, de ${PCT(s0[big[0]])} à ${PCT(s[big[0]])} de la production.`)}</p>` : ''}
    <h4>${T(`Total made in ${S.y}`, `Production totale en ${S.y}`)} <small>${GWH(tot)}</small></h4>
    ${g === 'CA' ? `<h4>${T('Each province and territory', 'Chaque province et territoire')}</h4><div class="pw-provs">${D.provinces.map(p => { const m = mixOf(p); if (!m) return ''; const ss = shares(m); return `<button data-pwg="${p}"><span>${NAME[p]}</span><span class="pw-stack sm">${ss.map((v, k) => v > 0.002 ? `<i style="width:${(v * 100).toFixed(2)}%;background:rgb(${PAL.f[k]})"></i>` : '').join('')}</span><b>${PCT(ss[0] + ss[1] + ss[2] + ss[3])}</b></button>`; }).join('')}</div><p class="hint">${T('Bars show each place’s mix; the number is its share from water, uranium, wind and sun. Tap one, or type your town above.', 'Les barres montrent la composition; le nombre est la part venant de l’eau, de l’uranium, du vent et du soleil. Touchez-en une, ou tapez votre localité ci-dessus.')}</p>` : ''}
    ${g !== 'CA' ? `<h4>${t ? T('Plants it most likely draws on', 'Centrales dont elle dépend le plus') : T(`The biggest plants in ${NAME[g]}`, `Les plus grandes centrales, ${NAME[g]}`)}</h4>
      ${src_.length ? `<div class="wa-list po-list pw-list">${src_.map(([pi, why]) => { const p = D.plants[pi]; return `<button data-pwp="${pi}" class="${S.sel === pi ? 'on' : ''}"><span><i class="dot" style="background:rgb(${PAL.f[p[3]]})"></i>${esc(p[2])}<i>${fname(p[3])}${t ? ` · ${why === 'near' ? T(`${NUM(Math.round(dist(p, [t[2], t[3]])))} km away`, `à ${NUM(Math.round(dist(p, [t[2], t[3]])))} km`) : T('among the 5 largest', 'parmi les 5 plus grandes')}` : ''}</i></span><b>${MW(p[4])}</b></button>`; }).join('')}</div>
        <p class="def">${T('Lines run to the five largest plants in the province and, for a town, the three nearest. Power on a grid mixes; no one can say which plant a given home’s power came from, so these are likely sources, not a measured path.', 'Les lignes vont aux cinq plus grandes centrales de la province et, pour une localité, aux trois plus proches. Sur un réseau, l’électricité se mélange : on ne peut pas dire de quelle centrale vient celle d’un foyer. Ce sont des sources probables, pas un trajet mesuré.')}</p>`
      : `<p class="def">${T(`Most communities here run on their own diesel plant, and those are not in the national list of plants (it counts plants of 100 MW or more, and renewable plants of 1 MW or more).`, `La plupart des collectivités ont leur propre centrale au diesel, absente de la liste nationale (centrales de 100 MW et plus, et renouvelables de 1 MW et plus).`)}</p>`}` : ''}
    ${tr && use && g !== 'CA' && !inn && !out ? `<h4>${T('Across the border', 'Par-delà la frontière')}</h4><p class="q">${T(`${NAME[g]} is not tied to any other grid: every kWh used there is made there.`, `${NAME[g]} n’est relié à aucun autre réseau : chaque kWh utilisé y est produit.`)}</p>` : ''}
    ${tr && use && (g === 'CA' || inn || out) ? `<h4>${T('Across the border', 'Par-delà la frontière')}</h4><p class="q">${T(`In ${S.y}, ${NAME[g]} made ${GWH(gen)} and had ${GWH(use)} to use. ${g === 'CA' ? `It sent ${GWH(du || 0)} to the United States and bought ${GWH(ru || 0)} from it.` : `It took in ${GWH(inn)} from other provinces${ru ? ' and the United States' : ''} and sent out ${GWH(out)}.`} ${g !== 'CA' && use ? (inn / use >= 0.15 ? `About ${PCT(inn / use)} of what it used came from outside.` : out > inn * 2 && out / gen > 0.1 ? `It is a net seller: ${PCT(out / gen)} of what it made left the province.` : '') : ''}`,
      `En ${S.y}, ${NAME[g]} a produit ${GWH(gen)} et disposait de ${GWH(use)}. ${g === 'CA' ? `Le Canada a vendu ${GWH(du || 0)} aux États-Unis et en a acheté ${GWH(ru || 0)}.` : `Elle a reçu ${GWH(inn)} d’autres provinces${ru ? ' et des États-Unis' : ''} et en a livré ${GWH(out)}.`} ${g !== 'CA' && use ? (inn / use >= 0.15 ? `Environ ${PCT(inn / use)} de ce qu’elle a utilisé venait de l’extérieur.` : out > inn * 2 && out / gen > 0.1 ? `Vendeuse nette : ${PCT(out / gen)} de sa production est sortie de la province.` : '') : ''}`)}</p>` : ''}
    <h4>${T('What a home pays', 'Ce que paie un foyer')} <small>${T('1,000 kWh a month, before taxes, April 2025', '1 000 kWh par mois, avant taxes, avril 2025')}</small></h4>
    ${pc ? `<div class="big pw-price"><b>${NUM(pc[4].at(-1) * 10)} $</b><span>${T(`a month in ${esc(pc[0])} (${NUM(pc[4].at(-1), 2)}¢ a kWh)${pc[4][0] ? `, ${pc[4].at(-1) >= pc[4][0] ? `up ${PCT(pc[4].at(-1) / pc[4][0] - 1)}` : `down ${PCT(1 - pc[4].at(-1) / pc[4][0])}`} since 2021` : ''}${t && t[0] !== pc[0] ? `, the nearest city in the comparison to ${esc(t[0])}` : ''}.`, `par mois à ${esc(pc[0])} (${NUM(pc[4].at(-1), 2)} ¢ le kWh)${pc[4][0] ? `, ${pc[4].at(-1) >= pc[4][0] ? `en hausse de ${PCT(pc[4].at(-1) / pc[4][0] - 1)}` : `en baisse de ${PCT(1 - pc[4].at(-1) / pc[4][0])}`} depuis 2021` : ''}${t && t[0] !== pc[0] ? `, la ville de la comparaison la plus proche de ${esc(t[0])}` : ''}.`)}</span></div>`
      : g !== 'CA' ? `<p class="def">${T('No city in this province or territory is in Hydro-Québec’s comparison.', 'Aucune ville de cette province ou de ce territoire ne figure dans la comparaison d’Hydro-Québec.')}</p>` : ''}
    ${bars([...D.prices.cities.map(c => [`${esc(c[0])}`, c[4].at(-1), c === pc ? 'on' : '']), ...D.prices.us.map(u => [`${esc(u[0])}, ${u[1]}`, u[2], 'us'])].sort((a, b) => a[1] - b[1]), v => `${NUM(v * 10)} $`)}
    <p class="def">${T('Hydro-Québec’s yearly survey of the main utility in each of 22 cities (12 in Canada, 10 in the United States, in grey), all in Canadian dollars. Rural homes, other utilities, and homes using more or less power pay different prices; taxes and some fees are not included.', 'Enquête annuelle d’Hydro-Québec sur le principal distributeur de 22 villes (12 au Canada, 10 aux États-Unis, en gris), en dollars canadiens. Les foyers ruraux, les autres distributeurs et les foyers qui consomment plus ou moins paient d’autres prix; les taxes et certains frais ne sont pas inclus.')}</p>
    <p class="def">${T('“Made” is what plants in the province generated, by Statistics Canada’s monthly survey, summed over the year. Electricity from burning fuel is split into coal, gas, oil and biomass using each fuel’s share in Statistics Canada’s annual fuel tables. Who is surveyed changes now and then (Nunavut’s total doubles from late 2024, when more producers were counted).', '« Produit » : ce que les centrales de la province ont généré, selon l’enquête mensuelle de Statistique Canada, additionné sur l’année. L’électricité thermique est répartie entre charbon, gaz, pétrole et biomasse selon la part de chaque combustible dans les tableaux annuels. Le champ de l’enquête change parfois (le total du Nunavut double à partir de fin 2024, quand plus de producteurs ont été comptés).')}</p>` + src();
}
function detail() {
  const box = el.querySelector('#pw-detail');
  if (S.sel == null) { box.innerHTML = `<h3>${T('Tap a plant', 'Touchez une centrale')}</h3><p class="hint">${T('Each dot is a power plant: its colour is what it runs on and its size is how much it can make. Type your town to draw the lines to it; tap a province to see its mix. The bars below the map, or ← →, change the year.', 'Chaque point est une centrale : la couleur indique sa source, la taille sa puissance. Tapez votre localité pour tracer les lignes; touchez une province pour voir sa composition. Les barres sous la carte, ou ← →, changent l’année.')}</p>`; return; }
  const p = D.plants[S.sel], t = town();
  box.innerHTML = `<div class="dt-h"><div><span class="kick">${NAME[D.provinces[p[5]]]} · ${fname(p[3])}</span><h3>${esc(p[2])}</h3></div><button data-pwclear aria-label="${T('Close', 'Fermer')}">×</button></div>
    <div class="dt-pop"><b>${MW(p[4])}</b> ${T('of capacity', 'de puissance installée')}${t ? T(` · ${NUM(Math.round(dist(p, [t[2], t[3]])))} km from ${esc(t[0])}`, ` · à ${NUM(Math.round(dist(p, [t[2], t[3]])))} km de ${esc(t[0])}`) : ''}</div>
    <dl class="wa-dl">${p[6] ? `<dt>${T('Owner', 'Propriétaire')}</dt><dd>${esc(p[6])}</dd>` : ''}<dt>${T('Listed in', 'Inscrite dans')}</dt><dd>${p[7] === 2 ? T('Added by this project (location approximate)', 'Ajoutée par le projet (emplacement approximatif)') : T('NRCan’s plant inventory, 2017', 'L’inventaire des centrales de RNCan, 2017')}</dd></dl>
    ${p[8] ? `<p class="def">${esc(p[8])}</p>` : ''}
    <p class="def">${T('Capacity is the most a plant can make at once, not what it made in a year: hydro dams and nuclear plants run most of the time, wind and solar when the weather allows, and some gas plants only at peak times.', 'La puissance est le maximum qu’une centrale peut produire à un moment, pas sa production annuelle : barrages et centrales nucléaires tournent presque tout le temps, l’éolien et le solaire selon la météo, et certaines centrales au gaz seulement aux heures de pointe.')}</p>`;
}
function legend() {
  el.querySelector('#pw-legend').innerHTML = `<div class="lg-t">${T('Power plants', 'Centrales')}${S.f != null ? ` · ${fname(S.f)}` : ''}</div>
    <div class="lg2">${D.fuels.slice(0, 8).map((x, k) => `<span><i class="dot" style="background:rgb(${PAL.f[k]})"></i>${FR ? x[2] : x[1]}</span>`).join('')}</div>
    <div class="lg-n">${T('Dot size: capacity · ◇ a power line into the United States', 'Taille : puissance · ◇ une ligne vers les États-Unis')}</div>`;
}

// ---- map
const reduce = matchMedia('(prefers-reduced-motion: reduce)');
function lines() { const t = town(); if (!t) return []; return sources().map(([i]) => ({ from: D.plants[i], to: [t[2], t[3]], i })); }
function pulses(now) {
  const L = lines(); if (!L.length) return [];
  const out = []; const per = 3, dur = 2600;
  for (const l of L) for (let k = 0; k < per; k++) { const u = ((now - t0) / dur + k / per + l.i * 0.137) % 1; out.push({ p: [l.from[0] + (l.to[0] - l.from[0]) * u, l.from[1] + (l.to[1] - l.from[1]) * u, 0], c: PAL.f[l.from[3]], a: Math.sin(Math.PI * u) }); }
  return out;
}
function layers(now = performance.now()) {
  const key = [S.p, S.t, S.f, S.sel, S.y, PAL.acc.join()].join('|'), t = town(), L = lines(), src_ = new Set(sources().map(([i]) => i));
  const rad = mw => 1.6 + 1.1 * Math.sqrt(mw) / 2.4;
  const shown = D.plants.map((p, i) => [p, i]).filter(([p]) => S.f == null || p[3] === S.f).reverse();
  const font = (css('--font-ui').split(',')[0].replace(/"/g, '').trim() || 'sans-serif');
  return [new GeoJsonLayer({ id: 'land', data: PROV, filled: true, stroked: true, pickable: true, getFillColor: f => S.p !== 'CA' && f.properties.abbr !== S.p ? [...PAL.land, 150] : [...PAL.land, 255],
      getLineColor: f => f.properties.abbr === S.p ? [...PAL.ink, 220] : [...PAL.line, 110], lineWidthUnits: 'pixels', getLineWidth: f => f.properties.abbr === S.p ? 1.8 : 0.8, updateTriggers: { getFillColor: key, getLineColor: key, getLineWidth: key } }),
    new GeoJsonLayer({ id: 'lakes', data: LAKES, filled: true, stroked: false, getFillColor: [...PAL.water, 255], updateTriggers: { getFillColor: key } }),
    new LineLayer({ id: 'pw-lines', data: L, getSourcePosition: l => [l.from[0], l.from[1], 0], getTargetPosition: l => [...l.to, 0], getColor: l => [...PAL.f[l.from[3]], 150], getWidth: 1.6, widthUnits: 'pixels', parameters: { depthTest: false }, updateTriggers: { getColor: key } }),
    new ScatterplotLayer({ id: 'pw-plants', data: shown, pickable: true, getPosition: ([p]) => [p[0], p[1], 0], radiusUnits: 'pixels', getRadius: ([p]) => rad(p[4]),
      getFillColor: ([p, i]) => [...PAL.f[p[3]], S.sel === i || src_.has(i) ? 255 : (S.p === 'CA' || D.provinces[p[5]] === S.p ? 190 : 70)], stroked: true,
      getLineColor: ([, i]) => S.sel === i ? [...PAL.ink, 255] : [...PAL.halo, 200], lineWidthUnits: 'pixels', getLineWidth: ([, i]) => S.sel === i ? 2.5 : 0.6, parameters: { depthTest: false }, updateTriggers: { getFillColor: key, getLineColor: key, getLineWidth: key } }),
    new ScatterplotLayer({ id: 'pw-border', data: D.border, pickable: true, getPosition: b => [b[0], b[1], 0], radiusUnits: 'pixels', getRadius: 4.5, filled: false, stroked: true, getLineColor: [...PAL.ink2, 220], lineWidthUnits: 'pixels', getLineWidth: 1.4, parameters: { depthTest: false }, updateTriggers: { getLineColor: key } }),
    new ScatterplotLayer({ id: 'pw-pulse', data: reduce.matches ? [] : pulses(now), getPosition: d => d.p, radiusUnits: 'pixels', getRadius: 3.2, getFillColor: d => [...d.c, Math.round(255 * d.a)], stroked: true, getLineColor: d => [...PAL.halo, Math.round(200 * d.a)], lineWidthUnits: 'pixels', getLineWidth: 1, parameters: { depthTest: false } }),
    ...(t ? [new ScatterplotLayer({ id: 'pw-town', data: [t], getPosition: x => [x[2], x[3], 0], radiusUnits: 'pixels', getRadius: 7, getFillColor: [...PAL.ink, 255], stroked: true, getLineColor: [...PAL.halo, 255], lineWidthUnits: 'pixels', getLineWidth: 2.5, parameters: { depthTest: false }, updateTriggers: { getFillColor: key } }),
      new TextLayer({ id: 'pw-tlab', data: [t], getPosition: x => [x[2], x[3], 0], getText: x => x[0], getSize: 14, getColor: [...PAL.ink, 255], getPixelOffset: [0, -20], fontFamily: font, fontWeight: 700, outlineWidth: 5, outlineColor: [...PAL.halo, 240], fontSettings: { sdf: true }, characterSet: 'auto', parameters: { depthTest: false }, updateTriggers: { getColor: key } })] : []),
    ...(S.sel != null ? [new TextLayer({ id: 'pw-lab', data: [D.plants[S.sel]], getPosition: p => [p[0], p[1], 0], getText: p => p[2], getSize: 13, getColor: [...PAL.ink, 255], getPixelOffset: [0, -18], fontFamily: font, fontWeight: 600, outlineWidth: 5, outlineColor: [...PAL.halo, 235], fontSettings: { sdf: true }, characterSet: 'auto', parameters: { depthTest: false }, updateTriggers: { getColor: key } })] : [])];
}
function animate(now) { raf = 0; if (el.hidden || !town() || reduce.matches) return; deckI.setProps({ layers: layers(now) }); raf = requestAnimationFrame(animate); }
function tip({ object: o, layer, x, y }) {
  const t = el.querySelector('#pw-tip'); if (!o || layer?.id === 'land') { t.style.display = 'none'; return; }
  if (layer.id === 'pw-border') t.innerHTML = `<b>${o[2] && o[2] !== 'No Name' ? esc(o[2]) : T('Power line into the United States', 'Ligne vers les États-Unis')}</b><span>${esc(o[3])} · ${esc(o[4])} → ${esc(o[5])}${o[6] ? ` · ${esc(o[6])} kV` : ''}</span>`;
  else { const [p] = o; t.innerHTML = `<b>${esc(p[2])}</b><span>${fname(p[3])} · ${MW(p[4])}</span>`; }
  t.style.display = 'block'; t.style.left = x + 14 + 'px'; t.style.top = y + 14 + 'px';
}
function render() { pal(); modes(); strip(); legend(); side(); detail(); deckI.setProps({ layers: layers() }); el.querySelector('#pw-map').style.background = `rgb(${PAL.water})`; writeHash(); if (!raf && town() && !reduce.matches) { t0 = t0 || performance.now(); raf = requestAnimationFrame(animate); } }
function writeHash() { const t = town(); const h = `#pw=${t ? encodeURIComponent(t[0]) + ',' + D.provinces[t[1]] : S.p}/${S.y}${S.f != null ? '/' + D.fuels[S.f][0] : ''}`; if (location.hash !== h) history.replaceState(null, '', h); }
function readHash() {
  const h = location.hash; if (!h.startsWith('#pw=')) return false; const [w, y, f] = h.slice(4).split('/');
  const place = decodeURIComponent(w || ''); if (place.includes(',')) { const [n, p] = [place.slice(0, place.lastIndexOf(',')), place.slice(place.lastIndexOf(',') + 1)]; const i = TOWNS.findIndex(x => x[0] === n && D.provinces[x[1]] === p); if (i >= 0) { S.t = i; S.p = p; } }
  else if (NAME[place]) { S.p = place; S.t = null; }
  if (D.years.includes(+y)) S.y = +y; const k = D.fuels.findIndex(x => x[0] === f); S.f = k >= 0 ? k : null; return true;
}
let prevHash = '';
async function open(opts = {}) {
  if (!el) build();
  if (!location.hash.startsWith('#pw=')) prevHash = location.hash;
  el.hidden = false; document.body.classList.add('nb-on');
  if (!ready) ready = Promise.all([J('../data/power/index.json'), J('../data/power/towns.json'), J('../data/provinces.geojson'), J('../data/lakes.geojson')]).then(([d, tw, p, l]) => {
    D = d; TOWNS = tw.towns.map(x => [...x, fold(x[0])]);   // [name, province, x, y, rank, folded]
    const km = fc => { const c = x => typeof x[0] === 'number' ? [x[0] / 1e3, x[1] / 1e3] : x.map(c); return { ...fc, features: fc.features.map(f => ({ ...f, geometry: { ...f.geometry, coordinates: c(f.geometry.coordinates) } })) }; };
    PROV = km(p); LAKES = km(l); });
  await ready; if (S.y == null) { S.y = D.years.at(-1); if (window.WHERE?.g && !location.hash.startsWith('#pw=')) S.p = window.WHERE.g; }   // local first: the visitor's own province
  readHash(); if (opts.p && NAME[opts.p]) { S.p = opts.p; S.t = null; }
  if (!deckI) deckI = new Deck({ parent: el.querySelector('#pw-map'), views: new OrbitView({ orbitAxis: 'Z', fovy: 30 }), controller: { doubleClickZoom: true, dragRotate: false }, viewState: homeView(),
    onViewStateChange: ({ viewState }) => { view = { ...viewState, target: [Math.max(B[0], Math.min(B[2], viewState.target[0])), Math.max(B[1] - 300, Math.min(B[3], viewState.target[1])), 0] }; deckI.setProps({ viewState: view }); },
    getCursor: ({ isHovering }) => isHovering ? 'pointer' : 'grab', onHover: tip,
    onClick: info => { if (!info.object) return; if (info.layer.id === 'land') { if (info.object.properties.abbr !== S.p) setProv(info.object.properties.abbr); return; } if (info.layer.id === 'pw-plants') { S.sel = info.object[1]; render(); } },
    style: { position: 'absolute', inset: 0 } });
  (window.__decks ||= {}).pw = deckI; window.MAPBTNS?.(el.querySelector('#pw-map'), () => deckI, fit);
  const t = town(); el.querySelector('#pw-q').value = t ? t[0] : '';
  render(); requestAnimationFrame(() => { fit(); if (t) fly([t[2], t[3]], 1.6); else if (S.p !== 'CA') flyProv(S.p); });
}
function close() { el.hidden = true; if (raf) cancelAnimationFrame(raf); raf = 0; document.body.classList.remove('nb-on'); history.replaceState(null, '', prevHash || location.pathname + location.search); dispatchEvent(new Event('nb-close')); }
window.POWER = { open, close, get state() { return S; }, get data() { return D; } };
if (location.hash.startsWith('#pw=')) open();
