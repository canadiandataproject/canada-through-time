// How Canada moves: rail (NRCan National Railway Network, revised 2016), main highways and ferry routes (Natural Earth),
// ports (Natural Earth). Built by pipeline/ingest_transport.py. The moving lights on the rail lines are decoration only
// (said on screen): they are not trains, schedules or traffic.
const { Deck, OrbitView, GeoJsonLayer, PathLayer, ScatterplotLayer, TextLayer, TripsLayer } = window.deck;
const BASE = document.documentElement.dataset.base || '..';
const J = u => window.__DATA?.[u] ? Promise.resolve(window.__DATA[u]) : fetch(u.replace(/^\.\.\//, BASE + '/')).then(r => { if (!r.ok) throw new Error(u); return r.json(); });
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const T = window.T || ((e) => e), FR = window.LANG === 'fr';
const NUM = n => Math.round(n).toLocaleString(FR ? 'fr-CA' : 'en-CA');
const PCT = v => (v * 100).toFixed(0) + (FR ? ' %' : '%');
const PT = ['NL', 'PE', 'NS', 'NB', 'QC', 'ON', 'MB', 'SK', 'AB', 'BC', 'YT', 'NT', 'NU'];
const NAME = FR ? { NL: 'Terre-Neuve-et-Labrador', PE: 'Î.-P.-É.', NS: 'Nouvelle-Écosse', NB: 'Nouveau-Brunswick', QC: 'Québec', ON: 'Ontario', MB: 'Manitoba', SK: 'Saskatchewan', AB: 'Alberta', BC: 'Colombie-Britannique', YT: 'Yukon', NT: 'T.N.-O.', NU: 'Nunavut' }
  : { NL: 'Newfoundland and Labrador', PE: 'P.E.I.', NS: 'Nova Scotia', NB: 'New Brunswick', QC: 'Quebec', ON: 'Ontario', MB: 'Manitoba', SK: 'Saskatchewan', AB: 'Alberta', BC: 'British Columbia', YT: 'Yukon', NT: 'N.W.T.', NU: 'Nunavut' };
const PAXN = { VIA: 'VIA Rail', RMR: 'Rocky Mountaineer', GO: 'GO Transit', exo: 'exo (Montréal)', WCE: 'West Coast Express', SKY: 'SkyTrain', TSH: 'Tshiuetin', AMTK: 'Amtrak', ACR: 'Algoma Central', TOUR: T('heritage and tourist trains', 'trains patrimoniaux et touristiques'), ONR: 'Ontario Northland' };
const PAXG = c => c === 'VIA' ? 'via' : c === 'RMR' ? 'rmr' : ['GO', 'exo', 'WCE', 'SKY'].includes(c) ? 'commute' : 'other';

let D, PROV, LAKES, el, deckI, ready, PAL, view, trips = [], raf = 0, t0 = 0, lastZ = null;
const S = { layers: new Set(['rail', 'roads', 'ferries', 'ports']), mode: 'freight', sel: null, anim: true };
const css = n => getComputedStyle(document.body).getPropertyValue(n).trim();
const hex = h => { h = h.replace('#', ''); if (h.length === 3) h = h.split('').map(c => c + c).join(''); return [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16)); };
function pal() { PAL = { land: hex(css('--land')), line: hex(css('--boundary')), water: hex(css('--ocean')), ink: hex(css('--ink-1')), ink2: hex(css('--ink-2')), ink3: hex(css('--ink-3')), halo: hex(css('--halo')), acc: hex(css('--accent')),
  CN: hex(css('--cat-1')), CP: hex(css('--cat-2')), other: hex(css('--cat-3')), via: hex(css('--accent')), rmr: hex(css('--cat-4')), commute: hex(css('--cat-3')), pother: hex(css('--cat-6')), ferry: hex(css('--cat-6')) }; }
const railColor = d => S.mode === 'pax' ? (d.px ? PAL[PAXG(d.px.split(',')[0]) === 'other' ? 'pother' : PAXG(d.px.split(',')[0])] : [...PAL.ink3]) : PAL[d.op];

function build() {
  el = document.createElement('section'); el.id = 'mv'; el.className = 'nbx'; el.hidden = true; el.setAttribute('aria-label', T('How Canada moves', 'Comment le Canada se déplace'));
  el.innerHTML = `<header class="nbx-top"><button class="nbx-back" aria-label="${T('Back to the national map', 'Retour à la carte nationale')}">← Canada</button>
    <div class="nbx-title"><span class="kick">${T('Everyday Canada · rail, roads, ferries, ports', 'Le Canada au quotidien · rail, routes, traversiers, ports')}</span><h1>${T('How Canada moves', 'Comment le Canada se déplace')}</h1></div>
    <div id="mv-modes" role="tablist"></div></header>
  <aside id="mv-side" class="nbx-side"></aside>
  <div id="mv-map" class="nbx-map" aria-label="${T('Map of railways, main highways, ferry routes and ports in Canada', 'Carte des chemins de fer, grandes routes, traversiers et ports au Canada')}"></div>
  <div id="mv-legend" class="nbx-legend"></div>
  <aside id="mv-detail" class="nbx-detail"></aside>
  <div id="mv-tip" class="nbx-tip" role="tooltip"></div>`;
  document.body.appendChild(el);
  el.querySelector('.nbx-back').onclick = close;
  el.addEventListener('click', e => {
    const m = e.target.closest('[data-mvmode]'); if (m) { S.mode = m.dataset.mvmode; S.sel = null; render(); return; }
    const l = e.target.closest('[data-mvl]'); if (l) { const k = l.dataset.mvl; S.layers.has(k) ? S.layers.delete(k) : S.layers.add(k); render(); return; }
    if (e.target.closest('[data-mvanim]')) { S.anim = !S.anim; loop(); render(); return; }
    if (e.target.closest('[data-mvclear]')) { S.sel = null; render(); }
  });
  addEventListener('keydown', e => { if (e.key === 'Escape' && !el.hidden) { if (S.sel) { S.sel = null; render(); } else close(); } });
  addEventListener('resize', () => { if (!el.hidden) fit(); });
}
const MODES = [['freight', T('Who runs the rails', 'Qui exploite les rails')], ['pax', T('Passenger trains', 'Trains de passagers')]];
const LAYERS = [['rail', T('Rail', 'Rail')], ['roads', T('Highways', 'Routes')], ['ferries', T('Ferries', 'Traversiers')], ['ports', T('Ports', 'Ports')]];

const B = [3800, 650, 9150, 3050];
function homeView() { const box = el.querySelector('#mv-map').getBoundingClientRect(); const w = box.width || innerWidth, h = box.height || innerHeight;
  const z = Math.log2(Math.min(w / (B[2] - B[0]), h / (B[3] - B[1])) * 0.97);
  return { target: [(B[0] + B[2]) / 2, (B[1] + B[3]) / 2, 0], zoom: z, rotationX: 90, rotationOrbit: 0, minZoom: z - 0.5, maxZoom: z + 7 }; }
function fit() { if (!deckI) return; view = homeView(); deckI.setProps({ viewState: view }); }

function side() {
  const st = D.stats, ops = st.km_main_by_operator, tot = Object.values(ops).reduce((a, b) => a + b, 0), cn = ops.CN, cp = ops.CP, oth = tot - cn - cp;
  const byP = {}; for (const [k, v] of Object.entries(st.km_main_by_province)) { const [g, o] = k.split('|'); (byP[g] ||= { CN: 0, CP: 0, other: 0 })[o] += v; }
  const prov = Object.entries(byP).map(([g, v]) => [g, v, v.CN + v.CP + v.other]).sort((a, b) => b[2] - a[2]), mx = prov[0][2];
  const pax = st.km_main_with_passenger_service, shortlines = Object.keys(ops).filter(k => k !== 'CN' && k !== 'CP').length;
  const bar = (v, c) => `<i style="width:${(v / mx * 100).toFixed(2)}%;background:rgb(${PAL[c]})"></i>`;
  el.querySelector('#mv-side').innerHTML = S.mode === 'freight' ? `<h2>${NUM(tot)} ${T('km of main-line track', 'km de voie principale')}</h2>
    <div class="mv-split" role="img" aria-label="CN ${PCT(cn / tot)}, CP ${PCT(cp / tot)}"><i style="flex:${cn};background:rgb(${PAL.CN})"></i><i style="flex:${cp};background:rgb(${PAL.CP})"></i><i style="flex:${oth};background:rgb(${PAL.other})"></i></div>
    <div class="mv-key"><span><i style="background:rgb(${PAL.CN})"></i><b>CN</b> ${PCT(cn / tot)}</span><span><i style="background:rgb(${PAL.CP})"></i><b>CP</b> ${PCT(cp / tot)}</span><span><i style="background:rgb(${PAL.other})"></i>${T(`${shortlines} other railways`, `${shortlines} autres chemins de fer`)} ${PCT(oth / tot)}</span></div>
    <p class="rng">${T('Two companies run three-quarters of Canada’s main-line track. The rest is short lines, many of them former branch lines that CN or CP sold off.', 'Deux entreprises exploitent les trois quarts des voies principales du Canada. Le reste : des chemins de fer d’intérêt local, souvent d’anciens embranchements vendus par le CN ou le CP.')}</p>
    <h4>${T('Main-line track by province', 'Voies principales par province')} <small>km</small></h4>
    <div class="mv-bars">${prov.map(([g, v, t]) => `<div><span>${NAME[g]}</span><span class="tr">${bar(v.CN, 'CN')}${bar(v.CP, 'CP')}${bar(v.other, 'other')}</span><b>${NUM(t)}</b></div>`).join('')}</div>
    <h4>${T('Busiest short lines', 'Principaux chemins de fer d’intérêt local')} <small>${T('km of main track', 'km de voie principale')}</small></h4>
    <div class="mv-list">${Object.entries(ops).filter(([k]) => k !== 'CN' && k !== 'CP').slice(0, 6).map(([k, v]) => `<div><span>${esc(k.replace(' Compagny', ' Company'))}</span><b>${NUM(v)}</b></div>`).join('')}</div>`
  : `<h2>${PCT(pax.any / tot)} ${T('of main-line track sees a passenger train', 'des voies principales voient passer un train de passagers')}</h2>
    <div class="big"><b>${NUM(pax.any)} km</b><span>${T(`of ${NUM(tot)} km. On the rest, only freight.`, `sur ${NUM(tot)} km. Ailleurs, seulement des marchandises.`)}</span></div>
    <div class="mv-list">${Object.entries(pax).filter(([k]) => k !== 'any').map(([k, v]) => `<div><span><i style="background:rgb(${PAL[PAXG(k) === 'other' ? 'pother' : PAXG(k)]})"></i>${esc(PAXN[k] || k)}</span><b>${NUM(v)} km</b></div>`).join('')}</div>
    <p class="def">${T('Kilometres of main track each service uses (a line used by two services counts for both). VIA Rail mostly runs on CN and CP track; it owns very little itself.', 'Kilomètres de voie principale utilisés par chaque service (une voie utilisée par deux services compte pour les deux). VIA Rail circule surtout sur les voies du CN et du CP; elle en possède très peu.')}</p>`;
  el.querySelector('#mv-side').innerHTML += `<p class="src">${T(`Rail: Natural Resources Canada, National Railway Network (Open Government Licence – Canada), track and operators as revised in 2016 (Canadian Pacific is now CPKC). Main and connecting track that is operational; yards, sidings and spurs (${NUM(st.km_by_class.Yard + st.km_by_class.Siding + st.km_by_class.Spur)} km) are not drawn. Lengths measured on the map projection; double track counts twice. Highways, ferry routes and ports: Natural Earth 1:10m (public domain), main routes only.`,
    `Rail : Ressources naturelles Canada, Réseau ferroviaire national (Licence du gouvernement ouvert – Canada), voies et exploitants selon la révision de 2016 (le Canadien Pacifique est maintenant le CPKC). Voies principales et de raccordement en service; triages, voies d’évitement et embranchements (${NUM(st.km_by_class.Yard + st.km_by_class.Siding + st.km_by_class.Spur)} km) non tracés. Longueurs mesurées sur la projection; la voie double compte deux fois. Routes, traversiers et ports : Natural Earth 1:10m (domaine public), grands axes seulement.`)}</p>`;
}
function detail() {
  const box = el.querySelector('#mv-detail'), d = S.sel;
  if (!d) { box.innerHTML = `<h3>${T('Tap a line', 'Touchez une ligne')}</h3><p class="hint">${T('See who runs it, the subdivision it belongs to, and which passenger trains use it. Drag to pan, scroll to zoom: subdivisions are named down to the town.', 'Voyez qui l’exploite, sa subdivision et les trains de passagers qui l’utilisent. Glissez pour vous déplacer, faites défiler pour zoomer.')}</p>`; return; }
  if (d.kind === 'rail') { const L = d.o.p.reduce((s, p, i, a) => i ? s + Math.hypot(p[0] - a[i - 1][0], p[1] - a[i - 1][1]) : 0, 0);
    box.innerHTML = `<div class="dt-h"><div><span class="kick">${NAME[d.o.g] || d.o.g} · ${T('rail', 'rail')}</span><h3>${esc(d.o.s ? d.o.s + T(' Subdivision', ' (subdivision)') : T('Main line', 'Voie principale'))}</h3></div><button data-mvclear aria-label="${T('Close', 'Fermer')}">×</button></div>
      <dl class="wa-dl"><dt>${T('Run by', 'Exploitant')}</dt><dd>${esc(d.o.n)}</dd><dt>${T('Passenger trains', 'Trains de passagers')}</dt><dd>${d.o.px ? d.o.px.split(',').map(c => esc(PAXN[c] || c)).join(', ') : T('None recorded (freight only)', 'Aucun (marchandises seulement)')}</dd><dt>${T('This stretch', 'Ce tronçon')}</dt><dd>${NUM(L)} km ${T('as drawn', 'tel que tracé')}</dd></dl>`; }
  else if (d.kind === 'port') box.innerHTML = `<div class="dt-h"><div><span class="kick">${T('Port', 'Port')}</span><h3>${esc(d.o.name)}</h3></div><button data-mvclear aria-label="${T('Close', 'Fermer')}">×</button></div><p class="hint">${T('Location from Natural Earth. No cargo figures in this file.', 'Emplacement selon Natural Earth. Aucun tonnage dans ce fichier.')}</p>`;
  else box.innerHTML = `<div class="dt-h"><div><span class="kick">${d.kind === 'ferry' ? T('Ferry route', 'Traversier') : T('Highway', 'Route')}</span><h3>${d.o.num ? T('Highway ', 'Route ') + esc(d.o.num) : d.kind === 'ferry' ? T('Ferry route', 'Liaison par traversier') : esc(d.o.t)}</h3></div><button data-mvclear aria-label="${T('Close', 'Fermer')}">×</button></div><p class="hint">${esc(d.o.t)}${d.o.x ? T(' · expressway', ' · autoroute') : ''}. ${T('From Natural Earth’s small-scale map.', 'Selon la carte à petite échelle de Natural Earth.')}</p>`;
}
function legend() {
  const L = el.querySelector('#mv-legend');
  const items = S.mode === 'freight' ? [['CN', 'CN'], ['CP', T('CP (now CPKC)', 'CP (maintenant CPKC)')], ['other', T('other railways', 'autres chemins de fer')]] : [['via', 'VIA Rail'], ['rmr', 'Rocky Mountaineer'], ['commute', T('commuter trains', 'trains de banlieue')], ['pother', T('other passenger', 'autres passagers')]];
  L.innerHTML = `<div class="lg-t">${S.mode === 'freight' ? T('Main-line track by operator', 'Voies principales par exploitant') : T('Track with passenger service', 'Voies avec service de passagers')}</div>
    <div class="lg2">${items.map(([k, l]) => `<span><i style="background:rgb(${PAL[k]})"></i>${l}</span>`).join('')}</div>
    <div class="mv-ls">${LAYERS.map(([k, l]) => `<button data-mvl="${k}" class="${S.layers.has(k) ? 'on' : ''}" aria-pressed="${S.layers.has(k)}">${l}</button>`).join('')}<button data-mvanim class="${S.anim ? 'on' : ''}" aria-pressed="${S.anim}">${T('Moving lights', 'Lumières')}</button></div>
    ${S.anim ? `<div class="lg-n">${T('Moving lights are decoration, not trains.', 'Les lumières sont décoratives, pas des trains.')}</div>` : ''}`;
}
function modes() { el.querySelector('#mv-modes').innerHTML = MODES.map(([k, l]) => `<button data-mvmode="${k}" role="tab" aria-selected="${S.mode === k}" class="${S.mode === k ? 'on' : ''}">${l}</button>`).join(''); }

// lights: each line cut into ~350 km pieces, each with its own clock offset, so pulses run everywhere at once
function buildTrips() { trips = [];
  for (const d of D.rail) { let acc = 0, piece = [], ts = [], off = (d.p[0][0] * 7 + d.p[0][1] * 3) % 350;
    d.p.forEach((p, i) => { if (i) acc += Math.hypot(p[0] - d.p[i - 1][0], p[1] - d.p[i - 1][1]); piece.push([p[0], p[1], 0]); ts.push(acc + off);
      if (acc > 350 && i < d.p.length - 1) { trips.push({ d, path: piece, ts }); piece = [[p[0], p[1], 0]]; ts = [off]; acc = 0; } });
    if (piece.length > 1) trips.push({ d, path: piece, ts }); } }
function layers(time = 0) {
  const key = [S.mode, [...S.layers].join(), S.sel && S.sel.o && (S.sel.o.s + S.sel.o.n), PAL.acc.join()].join('|');
  const L = [new GeoJsonLayer({ id: 'land', data: PROV, filled: true, stroked: true, getFillColor: [...PAL.land, 255], getLineColor: [...PAL.line, 110], lineWidthUnits: 'pixels', getLineWidth: 0.8, updateTriggers: { getFillColor: key } }),
    new GeoJsonLayer({ id: 'lakes', data: LAKES, filled: true, stroked: false, getFillColor: [...PAL.water, 255], updateTriggers: { getFillColor: key } })];
  if (S.layers.has('roads')) L.push(new PathLayer({ id: 'roads', data: D.roads, pickable: true, getPath: d => d.p, widthUnits: 'pixels', getWidth: d => d.t === 'Major Highway' || d.x ? 1.6 : 0.8,
    getColor: d => [...PAL.ink2, d.t === 'Major Highway' || d.x ? 150 : 80], jointRounded: true, updateTriggers: { getColor: key } }));
  if (S.layers.has('ferries')) L.push(new PathLayer({ id: 'ferries', data: D.ferries, pickable: true, getPath: d => d.p, widthUnits: 'pixels', getWidth: 1.4, getColor: [...PAL.ferry, 200], updateTriggers: { getColor: key } }));
  if (S.layers.has('rail')) {
    const dim = d => S.mode === 'pax' && !d.px;
    L.push(new PathLayer({ id: 'rail-glow', data: D.rail, getPath: d => d.p, widthUnits: 'pixels', getWidth: d => dim(d) ? 0 : 5, getColor: d => [...railColor(d), 45], jointRounded: true, capRounded: true, updateTriggers: { getColor: key, getWidth: key } }),
      new PathLayer({ id: 'rail', data: D.rail, pickable: true, autoHighlight: true, highlightColor: [...PAL.ink, 255], getPath: d => d.p, widthUnits: 'pixels', getWidth: d => S.sel?.o === d ? 3.4 : dim(d) ? 0.9 : 1.8,
        getColor: d => S.sel?.o === d ? [...PAL.ink, 255] : [...railColor(d), dim(d) ? 90 : 235], jointRounded: true, capRounded: true, updateTriggers: { getColor: key, getWidth: key } }));
    if (S.anim && TripsLayer) L.push(new TripsLayer({ id: 'lights', data: trips.filter(t => !dim(t.d)), getPath: t => t.path, getTimestamps: t => t.ts, getColor: t => mixW(railColor(t.d)), widthUnits: 'pixels', getWidth: 2.6,
      trailLength: 60, currentTime: time, fadeTrail: true, capRounded: true, jointRounded: true, updateTriggers: { getColor: key } }));
  }
  if (S.layers.has('ports')) { const zIn = view && view.zoom - homeView().zoom, big = D.ports.filter(p => p.rank >= (zIn > 1.6 ? 0 : zIn > 0.8 ? 20 : 30));   // more names as you zoom in
    L.push(new ScatterplotLayer({ id: 'ports', data: D.ports, pickable: true, getPosition: p => [...p.xy, 0], radiusUnits: 'pixels', getRadius: p => p.rank >= 30 ? 4.5 : 3, stroked: true, filled: true,
      getFillColor: [...PAL.halo, 255], getLineColor: [...PAL.ink, 255], lineWidthUnits: 'pixels', getLineWidth: 1.6, updateTriggers: { getFillColor: key, getLineColor: key } }),
      new TextLayer({ id: 'port-lab', data: big, getPosition: p => [...p.xy, 0], getText: p => p.name, getSize: 11.5, getColor: [...PAL.ink2, 255], getPixelOffset: [8, 0], getTextAnchor: 'start', getAlignmentBaseline: 'center',
        fontFamily: (css('--font-ui').split(',')[0].replace(/"/g, '').trim() || 'sans-serif'), fontWeight: 600, outlineWidth: 4, outlineColor: [...PAL.halo, 230], fontSettings: { sdf: true }, characterSet: 'auto', updateTriggers: { getColor: key } })); }
  return L;
}
const mixW = c => c.map(v => Math.round(v + (255 - v) * 0.6));
function loop() { cancelAnimationFrame(raf); if (!S.anim || el.hidden || matchMedia('(prefers-reduced-motion: reduce)').matches) { deckI?.setProps({ layers: layers(0) }); return; }
  const step = now => { if (el.hidden || !S.anim) return; if (!t0) t0 = now; deckI.setProps({ layers: layers(((now - t0) / 1000 * 90) % 410) }); raf = requestAnimationFrame(step); }; raf = requestAnimationFrame(step); }
function tip({ object, layer, x, y }) {
  const t = el.querySelector('#mv-tip'); if (!object) { t.style.display = 'none'; return; }
  t.innerHTML = layer.id === 'rail' ? `<b>${esc(object.n)}</b><span>${object.s ? esc(object.s) + T(' Subdivision', ' (subdivision)') : ''}${object.px ? ' · ' + object.px.split(',').map(c => esc(PAXN[c] || c)).join(', ') : ''}</span>`
    : layer.id === 'ports' ? `<b>${esc(object.name)}</b><span>${T('Port', 'Port')}</span>` : layer.id === 'ferries' ? `<b>${T('Ferry route', 'Traversier')}</b>` : `<b>${object.num ? T('Highway ', 'Route ') + esc(object.num) : esc(object.t)}</b>`;
  t.style.display = 'block'; t.style.left = x + 14 + 'px'; t.style.top = y + 14 + 'px';
}
function render() { pal(); modes(); side(); detail(); legend(); deckI.setProps({ layers: layers(0) }); el.querySelector('#mv-map').style.background = `rgb(${PAL.water})`; writeHash(); loop(); }

function writeHash() { const h = `#mv=${S.mode}`; if (location.hash !== h) history.replaceState(null, '', h); }
function readHash() { const h = decodeURIComponent(location.hash); if (!h.startsWith('#mv=')) return; const m = h.slice(4).split('/')[0]; if (MODES.some(x => x[0] === m)) S.mode = m; }
let prevHash = '';
async function open() {
  if (!el) build();
  if (!location.hash.startsWith('#mv=')) prevHash = location.hash;
  el.hidden = false; document.body.classList.add('nb-on');
  if (!ready) ready = Promise.all([J('../data/transport/canada.json'), J('../data/provinces.geojson'), J('../data/lakes.geojson')]).then(([d, p, l]) => {
    D = d; const km = fc => { const c = x => typeof x[0] === 'number' ? [x[0] / 1e3, x[1] / 1e3] : x.map(c); return { ...fc, features: fc.features.map(f => ({ ...f, geometry: { ...f.geometry, coordinates: c(f.geometry.coordinates) } })) }; };
    PROV = km(p); LAKES = km(l); buildTrips(); });
  await ready; readHash();
  if (!deckI) deckI = new Deck({ parent: el.querySelector('#mv-map'), views: new OrbitView({ orbitAxis: 'Z', fovy: 30 }), controller: { doubleClickZoom: true, dragRotate: false }, viewState: homeView(),
    onViewStateChange: ({ viewState }) => { const zc = Math.round((viewState.zoom || 0) * 2); if (zc !== lastZ) { lastZ = zc; if (!S.anim) deckI.setProps({ layers: layers(0) }); } view = { ...viewState, target: [Math.max(B[0], Math.min(B[2], viewState.target[0])), Math.max(B[1] - 300, Math.min(B[3] + 600, viewState.target[1])), 0] }; deckI.setProps({ viewState: view }); },
    getCursor: ({ isHovering }) => isHovering ? 'pointer' : 'grab', onHover: tip, pickingRadius: 6,
    onClick: info => { if (!info.object) return; S.sel = { kind: info.layer.id === 'rail' ? 'rail' : info.layer.id === 'ports' ? 'port' : info.layer.id === 'ferries' ? 'ferry' : 'road', o: info.object }; render(); },
    style: { position: 'absolute', inset: 0 } });
  (window.__decks ||= {}).mv = deckI; window.MAPBTNS?.(el.querySelector('#mv-map'), () => deckI, fit);
  render(); requestAnimationFrame(fit);
}
function close() { cancelAnimationFrame(raf); el.hidden = true; document.body.classList.remove('nb-on'); history.replaceState(null, '', prevHash || location.pathname + location.search); dispatchEvent(new Event('nb-close')); }
window.MOVES = { open, close, get state() { return S; }, get data() { return D; } };
if (location.hash.startsWith('#mv=')) open();
