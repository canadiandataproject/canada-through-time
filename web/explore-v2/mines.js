// Mines: NRCan map 900A (producing mines, editions 2018–2025, and 2025's smelters and refineries) and the National
// Inventory of Orphaned and Abandoned Mines (2024), built by pipeline/ingest_mines.py.
// Two views: what is being mined now, and what was left behind. The inventory only holds what the provinces and
// territories send it; five send nothing, and the page says so instead of drawing them empty as if they had no sites.
const { Deck, OrbitView, GeoJsonLayer, ScatterplotLayer, TextLayer } = window.deck;
const BASE = document.documentElement.dataset.base || '..';
const J = u => window.__DATA?.[u] ? Promise.resolve(window.__DATA[u]) : fetch(u.replace(/^\.\.\//, BASE + '/')).then(r => { if (!r.ok) throw new Error(u); return r.json(); });
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const T = window.T || ((e) => e), FR = window.LANG === 'fr', LOC = FR ? 'fr-CA' : 'en-CA';
const NUM = (n, d = 0) => n.toLocaleString(LOC, { minimumFractionDigits: d, maximumFractionDigits: d });
const PCT = v => Math.round(v * 100) + (FR ? ' %' : '%');
const NAME = FR ? { NL: 'Terre-Neuve-et-Labrador', PE: 'Île-du-Prince-Édouard', NS: 'Nouvelle-Écosse', NB: 'Nouveau-Brunswick', QC: 'Québec', ON: 'Ontario', MB: 'Manitoba', SK: 'Saskatchewan', AB: 'Alberta', BC: 'Colombie-Britannique', YT: 'Yukon', NT: 'Territoires du Nord-Ouest', NU: 'Nunavut' }
  : { NL: 'Newfoundland and Labrador', PE: 'Prince Edward Island', NS: 'Nova Scotia', NB: 'New Brunswick', QC: 'Quebec', ON: 'Ontario', MB: 'Manitoba', SK: 'Saskatchewan', AB: 'Alberta', BC: 'British Columbia', YT: 'Yukon', NT: 'Northwest Territories', NU: 'Nunavut' };
const GROUP = [T('Metal mines', 'Mines de métaux'), T('Non-metal mines', 'Mines non métalliques'), T('Coal mines', 'Mines de charbon'), T('Oil sands mines', 'Mines de sables bitumineux')];
const GROUP1 = [T('metal', 'métaux'), T('non-metal', 'non métalliques'), T('coal', 'charbon'), T('oil sands', 'sables bitumineux')];
const CLS = ['A', 'B', 'C', 'D', 'O'];
const CLSD = [T('Possible environmental, health and safety concerns: deep open shafts, tailings ponds, old buildings, chemicals', 'Problèmes possibles d’environnement, de santé et de sécurité : puits ouverts profonds, parcs à résidus, vieux bâtiments, produits chimiques'),
  T('Health and safety concerns; limited environmental concern', 'Problèmes de santé et de sécurité; peu de problèmes environnementaux'),
  T('Safety concerns: open holes, waste rock; no tailings', 'Problèmes de sécurité : ouvertures, haldes de stériles; pas de résidus'),
  T('No concern expected: trenches, test pits', 'Aucun problème attendu : tranchées, puits d’essai'),
  T('Sent without a class', 'Envoyé sans classe')];
const CLSN = [T('A · highest concern', 'A · préoccupation la plus élevée'), T('B · health and safety', 'B · santé et sécurité'), T('C · safety', 'C · sécurité'), T('D · none expected', 'D · aucune attendue'), T('Not classified', 'Non classé')];

let D, O, PROV, LAKES, el, deckI, ready, oReady, PAL, view;
const S = { mode: 'now', y: null, sel: null, cls: null, works: true };
const css = n => getComputedStyle(document.body).getPropertyValue(n).trim();
const hex = (h, f = '#888888') => { h = (h || f).replace('#', ''); if (h.length === 3) h = h.split('').map(c => c + c).join(''); return [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16)); };
const mix = (a, b, t) => a.map((v, i) => Math.round(v + (b[i] - v) * t));
function pal() {
  const land = hex(css('--land')), hot = hex(css('--warm-3'), '#D25A86');
  PAL = { land, line: hex(css('--boundary')), water: hex(css('--ocean')), ink: hex(css('--ink-1')), ink2: hex(css('--ink-2')), ink3: hex(css('--ink-3')), halo: hex(css('--halo')), acc: hex(css('--accent')),
    g: [hex(css('--cat-1')), hex(css('--cat-3')), hex(css('--ink-2')), hex(css('--cat-5'), '#d55181')],
    c: [hot, mix(land, hot, 0.72), mix(land, hot, 0.48), mix(land, hex(css('--cat-1')), 0.55), hex(css('--neutral'), '#8a8f98')] };
}
const ED = () => D.editions[D.years.indexOf(S.y)];
const LAST = () => D.editions[D.editions.length - 1];

function build() {
  el = document.createElement('section'); el.id = 'mi'; el.className = 'nbx'; el.hidden = true; el.setAttribute('aria-label', T('Mines', 'Mines'));
  el.innerHTML = `<header class="nbx-top"><button class="nbx-back" aria-label="${T('Back to the national map', 'Retour à la carte nationale')}">← Canada</button>
    <div class="nbx-title"><span class="kick">${T('Land and resources · Natural Resources Canada', 'Territoire et ressources · Ressources naturelles Canada')}</span><h1>${T('What Canada mines, and what it left behind', 'Ce que le Canada exploite, et ce qu’il a laissé derrière')}</h1></div>
    <div id="mi-modes" role="tablist"></div></header>
  <aside id="mi-side" class="nbx-side"></aside>
  <div id="mi-map" class="nbx-map" aria-label="${T('Map of mines in Canada', 'Carte des mines au Canada')}"></div>
  <div id="mi-legend" class="nbx-legend"></div>
  <div id="mi-time" class="nbx-time fi-time"></div>
  <aside id="mi-detail" class="nbx-detail"></aside>
  <div id="mi-tip" class="nbx-tip" role="tooltip"></div>`;
  document.body.appendChild(el);
  el.querySelector('.nbx-back').onclick = close;
  el.addEventListener('click', e => {
    const m = e.target.closest('[data-mimode]'); if (m) { setMode(m.dataset.mimode); return; }
    const b = e.target.closest('[data-miy]'); if (b) { S.y = +b.dataset.miy; S.sel = null; render(); return; }
    const c = e.target.closest('[data-micls]'); if (c) { const k = +c.dataset.micls; S.cls = S.cls === k ? null : k; S.sel = null; render(); return; }
    if (e.target.closest('[data-miworks]')) { S.works = !S.works; render(); return; }
    const f = e.target.closest('[data-migo]'); if (f) { const [y, i] = f.dataset.migo.split(':').map(Number); S.y = y; const ed = D.editions[D.years.indexOf(y)]; S.sel = { k: 'm', o: ed.mines[i] }; fly(S.sel.o); render(); return; }
    if (e.target.closest('[data-miclear]')) { S.sel = null; render(); }
  });
  addEventListener('keydown', e => { if (el.hidden) return; if (e.key === 'Escape') { if (S.sel) { S.sel = null; render(); } else close(); }
    if (S.mode === 'now' && (e.key === 'ArrowLeft' || e.key === 'ArrowRight') && !/INPUT|SELECT|TEXTAREA/.test(document.activeElement?.tagName || '')) {
      const i = D.years.indexOf(S.y) + (e.key === 'ArrowLeft' ? -1 : 1); if (i >= 0 && i < D.years.length) { S.y = D.years[i]; S.sel = null; render(); } } });
  addEventListener('resize', () => { if (!el.hidden) fit(); });
}
async function setMode(m) { S.mode = m === 'oam' ? 'oam' : 'now'; S.sel = null; if (S.mode === 'oam') await loadO(); render(); }
const loadO = () => oReady ||= J('../data/mines/oam.json').then(o => { O = o; });

const B = [3600, 700, 9150, 4300];
function homeView() { const box = el.querySelector('#mi-map').getBoundingClientRect(); const w = box.width || innerWidth, h = (box.height || innerHeight) - (S.mode === 'now' ? 120 : 20);
  const z = Math.log2(Math.min(w / (B[2] - B[0]), h / (B[3] - B[1])) * 0.98);
  return { target: [(B[0] + B[2]) / 2, (B[1] + B[3]) / 2 - (S.mode === 'now' ? 60 : 0) / 2 ** z, 0], zoom: z, rotationX: 90, rotationOrbit: 0, minZoom: z - 0.5, maxZoom: z + 8 }; }
function fit() { if (!deckI) return; view = homeView(); deckI.setProps({ viewState: view }); }
function fly(o) { const h = homeView(); view = { ...view, target: [o[0], o[1], 0], zoom: h.zoom + 3, transitionDuration: 900 }; deckI.setProps({ viewState: view }); }

const MODES = [['now', T('Mines producing now', 'Mines en production')], ['oam', T('Abandoned and orphaned', 'Abandonnées et orphelines')]];
function modes() { el.querySelector('#mi-modes').innerHTML = MODES.map(([k, l]) => `<button data-mimode="${k}" role="tab" aria-selected="${k === S.mode}" class="${k === S.mode ? 'on' : ''}">${l}</button>`).join(''); }
function strip() {
  const t = el.querySelector('#mi-time'); t.hidden = S.mode !== 'now'; if (t.hidden) return;
  const mx = Math.max(...D.editions.map(e => e.mines.length)), n = D.years.length;
  t.innerHTML = `<span class="mi-st">${T('Mines on each yearly edition of the map', 'Mines sur chaque édition annuelle de la carte')}</span>
    <div class="fi-bars mi-bars" role="group" aria-label="${T('Producing mines on each edition; choose a year', 'Mines en production à chaque édition; choisissez une année')}">${D.editions.map(e => `<button data-miy="${e.year}" class="${e.year === S.y ? 'on' : ''}" style="--h:${(e.mines.length / mx * 100).toFixed(1)}%" aria-label="${e.year}: ${e.mines.length}"><em>${e.mines.length}</em><i></i></button>`).join('')}</div>
    <div class="fi-ax">${D.years.map((y, i) => `<span style="left:${((i + 0.5) / n * 100).toFixed(2)}%">${y}</span>`).join('')}</div>`;
}
const src = () => S.mode === 'now'
  ? `<p class="src">${T(`Source: Natural Resources Canada, map 900A, <i>Principal mineral areas, producing mines, and oil and gas fields in Canada</i>, editions ${D.editions[0].edition} (${D.years[0]}) to ${LAST().edition} (${D.years.at(-1)}) (Open Government Licence – Canada). Each edition shows the mines producing when it was compiled; one site can be drawn as two points (a mine and its mill). Groups: this project’s, from each edition’s own type fields. Oil and gas fields are not shown.`,
    `Source : Ressources naturelles Canada, carte 900A, <i>Principales zones minérales, mines productrices et gisements de pétrole et de gaz au Canada</i>, éditions ${D.editions[0].edition} (${D.years[0]}) à ${LAST().edition} (${D.years.at(-1)}) (Licence du gouvernement ouvert – Canada). Chaque édition montre les mines en production au moment de sa compilation; un site peut compter deux points (une mine et son usine). Groupes : ceux du projet, à partir des champs de chaque édition. Les gisements de pétrole et de gaz ne sont pas montrés.`)}</p>`
  : `<p class="src">${T('Source: Natural Resources Canada and the participating provinces and territories, National Inventory of Orphaned and Abandoned Mines, 2024 update (Open Government Licence – Canada). Classes follow the National Orphaned/Abandoned Mines Initiative (NOAMI). A class with * was estimated by the national compilers and not yet confirmed by the jurisdiction. Records were last updated between 2006 and 2024.',
    'Source : Ressources naturelles Canada et les provinces et territoires participants, Inventaire national des mines orphelines et abandonnées, mise à jour de 2024 (Licence du gouvernement ouvert – Canada). Classes de l’Initiative nationale pour les mines orphelines ou abandonnées (INMOA). Une classe suivie de * a été estimée par les compilateurs nationaux et pas encore confirmée par la juridiction. Les fiches ont été mises à jour entre 2006 et 2024.')}</p>`;
function bars(rows, fmt, color) { const mx = Math.max(1, ...rows.map(r => r[1])); return `<div class="fi-prov">${rows.map(([l, v, c]) => `<div><span>${l}</span><b style="--w:${(v / mx * 100).toFixed(1)}%${c || color ? `;background:rgb(${c || color})` : ''}"></b><em>${fmt(v)}</em></div>`).join('')}</div>`; }
const tot1 = c => Object.values(c).reduce((a, b) => a + b, 0);
// one bar split by class, left to right A → O
function stack(c, n) { let at = 0; const st = CLS.map((k, i) => { const w = (c[k] || 0) / n * 100, r = `rgb(${PAL.c[i]}) ${at.toFixed(2)}% ${(at + w).toFixed(2)}%`; at += w; return r; }); return `linear-gradient(90deg,${st.join(',')})`; }
function side() {
  const box = el.querySelector('#mi-side');
  if (S.mode === 'now') {
    const e = ED(), n = e.mines.length, first = D.editions[0], last = LAST(), isLast = e === last;
    const prov = D.provinces.map(p => [NAME[p], e.by_prov[p]]).filter(r => r[1] > 0).sort((a, b) => b[1] - a[1]);
    const kinds = Object.entries(D.latest_kinds).filter(([k]) => !['Industrial minerals', 'Coal', 'Oil', 'Diamonds'].includes(k));
    const ch = D.change;
    box.innerHTML = `<h2>${S.y}</h2>
      <div class="big"><b>${NUM(n)}</b><span>${T(`producing mines on the ${e.edition} edition of the map`, `mines en production sur la ${e.edition.replace(/(st|nd|rd|th)$/, 'e')} édition de la carte`)}</span></div>
      <p class="rng">${e === first ? T(`The first edition used here.`, `La première édition utilisée ici.`) : T(`${n > first.mines.length ? NUM(n - first.mines.length) + ' more' : NUM(first.mines.length - n) + ' fewer'} than on the ${first.year} edition (${first.mines.length}).`, `${n > first.mines.length ? NUM(n - first.mines.length) + ' de plus' : NUM(first.mines.length - n) + ' de moins'} que sur l’édition de ${first.year} (${first.mines.length}).`)}</p>
      <div class="fi-key mi-key">${e.by_group.map((v, k) => `<span><i style="background:rgb(${PAL.g[k]})"></i>${GROUP[k]} <b>${v}</b></span>`).join('')}</div>
      <h4>${T('By province and territory', 'Par province et territoire')}</h4>${bars(prov, v => NUM(v))}
      ${isLast ? `<h4>${T(`What ${S.y}’s metal mines produce`, `Ce que produisent les mines de métaux en ${S.y}`)}</h4>${bars(kinds.map(([k, v]) => [FR ? D.kind_fr[k] || k : k, v]), v => NUM(v), PAL.g[0])}
      <h4>${T(`On the ${ch.to} map, not on ${ch.from}’s`, `Sur la carte de ${ch.to}, pas sur celle de ${ch.from}`)} <small>${ch.new_on_map.length}</small></h4>
      <div class="wa-list mi-list">${ch.new_on_map.map(i => { const m = last.mines[i]; return `<button data-migo="${last.year}:${i}"><span>${esc(m[3])}<i>${NAME[D.provinces[m[9]]]} · ${esc(FR ? m[6] : m[5])}</i></span><b style="color:rgb(${PAL.g[m[2]]})">●</b></button>`; }).join('')}</div>
      <h4>${T(`On the ${ch.from} map, gone by ${ch.to}`, `Sur la carte de ${ch.from}, disparues en ${ch.to}`)} <small>${ch.off_map.length}</small></h4>
      <div class="wa-list mi-list">${ch.off_map.map(i => { const m = first.mines[i]; return `<button data-migo="${first.year}:${i}"><span>${esc(m[3])}<i>${NAME[D.provinces[m[9]]]} · ${esc(FR ? m[6] : m[5])}</i></span><b style="color:rgb(${PAL.g[m[2]]})">●</b></button>`; }).join('')}</div>
      <p class="def">${T(`Matched by place (within ${ch.radius_km} km) or by name in the same province. A site can leave the map because it closed, paused, or was redrawn or renamed, so read these as changes to the map, not a list of closings and openings.`, `Appariement par lieu (moins de ${ch.radius_km} km) ou par nom dans la même province. Un site peut quitter la carte parce qu’il a fermé, suspendu ses activités, ou a été redessiné ou renommé : ce sont des changements de la carte, pas une liste de fermetures et d’ouvertures.`)}</p>`
      : `<p class="def">${T(`Choose ${D.years.at(-1)} for what the mines produce and which sites came and went since ${D.years[0]}.`, `Choisissez ${D.years.at(-1)} pour ce que produisent les mines et les sites apparus ou disparus depuis ${D.years[0]}.`)}</p>`}` + src();
    return;
  }
  const tot = O.total, jur = Object.entries(O.by_jur), jmax = Math.max(...jur.map(([, c]) => tot1(c)));
  box.innerHTML = `<h2>${T(`${NUM(tot)} sites on record`, `${NUM(tot)} sites répertoriés`)}</h2>
    <p class="q">${T('Old mines, shafts, pits and showings that nobody is responsible for running any more, as the provinces and territories report them.', 'Anciennes mines, puits, fosses et indices dont plus personne n’assure l’exploitation, tels que les provinces et territoires les déclarent.')}</p>
    <h4>${T('By concern', 'Par niveau de préoccupation')} <small>${T('tap to show one', 'touchez pour n’en montrer qu’une')}</small></h4>
    <div class="mi-cls">${CLS.map((c, k) => `<button data-micls="${k}" class="${S.cls === k ? 'on' : ''}${S.cls != null && S.cls !== k ? ' off' : ''}"><i style="background:rgb(${PAL.c[k]})"></i><span>${CLSN[k]}<small>${CLSD[k]}</small></span><b>${NUM(O.by_class[c])}</b></button>`).join('')}</div>
    <p class="def">${T(`${NUM(O.by_class.O)} sites (${PCT(O.by_class.O / tot)}) have no class: British Columbia, Nova Scotia, Quebec and Nunavut sent sites without one. ${NUM(Object.values(O.estimated).reduce((a, b) => a + b, 0))} classes are national estimates awaiting a provincial check.`, `${NUM(O.by_class.O)} sites (${PCT(O.by_class.O / tot)}) n’ont pas de classe : la Colombie-Britannique, la Nouvelle-Écosse, le Québec et le Nunavut ont envoyé des sites sans classe. ${NUM(Object.values(O.estimated).reduce((a, b) => a + b, 0))} classes sont des estimations nationales en attente d’une vérification.`)}</p>
    <h4>${T('Who reports what', 'Qui déclare quoi')}</h4>
    <div class="fi-prov mi-jur">${jur.map(([j, c]) => { const n = tot1(c); return `<div><span>${NAME[j]}</span><b style="--w:${(n / jmax * 100).toFixed(1)}%;background:${stack(c, n)}"></b><em>${NUM(n)}</em></div>`; }).join('')}
      ${O.not_reporting.map(j => `<div class="none"><span>${NAME[j]}</span><b></b><em>${T('none sent', 'aucun envoi')}</em></div>`).join('')}</div>
    <p class="def">${T(`${O.not_reporting.map(j => NAME[j]).join(', ')} have no sites in the national inventory. That is missing data, not proof of none: each jurisdiction decides what it sends, and Quebec’s ${NUM(tot1(O.by_jur.QC || {}))} and Nunavut’s ${NUM(tot1(O.by_jur.NU || {}))} are what they sent, not a count of what is on the ground.`, `${O.not_reporting.map(j => NAME[j]).join(', ')} n’ont aucun site dans l’inventaire national. C’est une donnée manquante, pas la preuve qu’il n’y en a pas : chaque juridiction décide de ce qu’elle envoie, et les ${NUM(tot1(O.by_jur.QC || {}))} sites du Québec et les ${NUM(tot1(O.by_jur.NU || {}))} du Nunavut sont ce qu’ils ont envoyé, pas un décompte de ce qui existe sur le terrain.`)}</p>` + src();
}
function detail() {
  const box = el.querySelector('#mi-detail'), s = S.sel;
  if (!s) { box.innerHTML = `<h3>${T('Tap a site', 'Touchez un site')}</h3><p class="hint">${S.mode === 'now' ? T('Each dot is a producing mine on that year’s edition; rings are smelters and refineries (2025). Tap a year below the map, or use ← →.', 'Chaque point est une mine en production sur l’édition de l’année; les anneaux sont des usines de fusion et des affineries (2025). Touchez une année sous la carte, ou utilisez ← →.')
    : T('Each dot is one orphaned or abandoned site, coloured by its class. Tap a class on the left to show only that class.', 'Chaque point est un site orphelin ou abandonné, coloré selon sa classe. Touchez une classe à gauche pour ne montrer qu’elle.')}</p>`; return; }
  const o = s.o, P = i => NAME[D?.provinces?.[i] || O.provinces[i]];
  if (s.k === 'm') box.innerHTML = `<div class="dt-h"><div><span class="kick">${P(o[9])} · ${GROUP[o[2]]}</span><h3>${esc(o[3])}</h3></div><button data-miclear aria-label="${T('Close', 'Fermer')}">×</button></div>
    <dl class="wa-dl"><dt>${T('Produces', 'Produit')}</dt><dd>${esc(FR ? o[6] || o[5] : o[5]) || '—'}</dd>${o[7] ? `<dt>${T('Facility', 'Installation')}</dt><dd>${esc(FR ? o[8] || o[7] : o[7])}</dd>` : ''}<dt>${T('Owner', 'Propriétaire')}</dt><dd>${esc(o[4]) || '—'}</dd><dt>${T('Map edition', 'Édition')}</dt><dd>${S.y}</dd></dl>`;
  else if (s.k === 'w') box.innerHTML = `<div class="dt-h"><div><span class="kick">${P(o[8])} · ${esc(FR ? o[10] : o[9])}</span><h3>${esc(o[2])}</h3></div><button data-miclear aria-label="${T('Close', 'Fermer')}">×</button></div>
    <dl class="wa-dl"><dt>${T('Type', 'Type')}</dt><dd>${esc(FR ? o[5] : o[4])}</dd><dt>${T('Products', 'Produits')}</dt><dd>${esc(FR ? o[7] : o[6])}</dd><dt>${T('Owner', 'Propriétaire')}</dt><dd>${esc(o[3])}</dd></dl>`;
  else box.innerHTML = `<div class="dt-h"><div><span class="kick">${P(o[5])} · ${T('class', 'classe')} ${CLS[o[2]] === 'O' ? T('none', 'aucune') : CLS[o[2]] + (o[3] ? '*' : '')}</span><h3>${esc(o[4] || T('Unnamed site', 'Site sans nom'))}</h3></div><button data-miclear aria-label="${T('Close', 'Fermer')}">×</button></div>
    <p class="def">${CLSD[o[2]]}${o[3] ? T(' (estimated by the national compilers, not yet confirmed).', ' (estimation des compilateurs nationaux, pas encore confirmée).') : '.'}</p>
    <dl class="wa-dl">${o[6] ? `<dt>${T('Status as reported', 'Statut déclaré')}</dt><dd>${esc(o[6])}</dd>` : ''}${o[7] ? `<dt>${T('Commodity', 'Substance')}</dt><dd>${esc(o[7])}</dd>` : ''}${o[8] ? `<dt>${T('Type', 'Type')}</dt><dd>${esc(o[8])}</dd>` : ''}${o[9] ? `<dt>${T('Record updated', 'Fiche mise à jour')}</dt><dd>${o[9]}</dd>` : ''}</dl>`;
}
function legend() {
  const L = el.querySelector('#mi-legend');
  if (S.mode === 'now') L.innerHTML = `<div class="lg-t">${T(`Producing mines, ${S.y} edition`, `Mines en production, édition ${S.y}`)}</div>
    <div class="lg2">${GROUP1.map((g, k) => `<span><i class="dot" style="background:rgb(${PAL.g[k]})"></i>${g}</span>`).join('')}</div>
    ${ED() === LAST() ? `<button class="lg-works ${S.works ? 'on' : ''}" data-miworks><i class="ring"></i>${T(`Smelters and refineries (${LAST().works.length})`, `Usines de fusion et affineries (${LAST().works.length})`)}</button>` : ''}`;
  else L.innerHTML = `<div class="lg-t">${T('Orphaned and abandoned mine sites', 'Sites miniers orphelins et abandonnés')}</div>
    <div class="lg2">${CLS.map((c, k) => `<span><i class="dot" style="background:rgb(${PAL.c[k]})"></i>${c === 'O' ? T('no class', 'sans classe') : c}</span>`).join('')}</div><div class="lg-n">${T('Five provinces and territories send no sites', 'Cinq provinces et territoires n’envoient aucun site')}</div>`;
}
function layers() {
  const key = [S.mode, S.y, S.cls, S.works, S.sel?.o?.[0], PAL.acc.join()].join('|');
  const base = [new GeoJsonLayer({ id: 'land', data: PROV, filled: true, stroked: true, getFillColor: f => S.mode === 'oam' && O.not_reporting.includes(f.properties.abbr) ? [...mix(PAL.land, PAL.water, 0.35), 255] : [...PAL.land, 255], getLineColor: [...PAL.line, 110], lineWidthUnits: 'pixels', getLineWidth: 0.8, updateTriggers: { getFillColor: key } }),
    new GeoJsonLayer({ id: 'lakes', data: LAKES, filled: true, stroked: false, getFillColor: [...PAL.water, 255], updateTriggers: { getFillColor: key } })];
  const lab = S.sel ? [new TextLayer({ id: 'mi-lab', data: [S.sel.o], getPosition: o => [o[0], o[1], 0], getText: o => S.sel.k === 'm' ? o[3] : S.sel.k === 'w' ? o[2] : (o[4] || ''), getSize: 13, getColor: [...PAL.ink, 255], getPixelOffset: [0, -14],
    fontFamily: (css('--font-ui').split(',')[0].replace(/"/g, '').trim() || 'sans-serif'), fontWeight: 600, outlineWidth: 5, outlineColor: [...PAL.halo, 235], fontSettings: { sdf: true }, characterSet: 'auto', parameters: { depthTest: false } })] : [];
  if (S.mode === 'now') {
    const e = ED();
    return [...base,
      ...(e === LAST() && S.works ? [new ScatterplotLayer({ id: 'works', data: e.works, pickable: true, getPosition: o => [o[0], o[1], 0], radiusUnits: 'pixels', getRadius: 7, filled: false, stroked: true, getLineColor: [...PAL.ink2, 200], lineWidthUnits: 'pixels', getLineWidth: 1.6, parameters: { depthTest: false } })] : []),
      new ScatterplotLayer({ id: 'mines', data: e.mines, pickable: true, getPosition: o => [o[0], o[1], 0], radiusUnits: 'pixels', getRadius: o => S.sel?.o === o ? 7 : 4.5, getFillColor: o => [...PAL.g[o[2]], 235],
        stroked: true, getLineColor: o => S.sel?.o === o ? [...PAL.ink, 255] : [...PAL.halo, 220], lineWidthUnits: 'pixels', getLineWidth: o => S.sel?.o === o ? 2 : 1, parameters: { depthTest: false }, updateTriggers: { getFillColor: key, getLineColor: key, getLineWidth: key, getRadius: key } }), ...lab];
  }
  const data = S.cls == null ? O.sites : O.sites.filter(s => s[2] === S.cls);
  return [...base, new ScatterplotLayer({ id: 'oam', data, pickable: true, getPosition: o => [o[0], o[1], 0], radiusUnits: 'pixels', getRadius: o => S.sel?.o === o ? 6 : o[2] <= 1 ? 3.4 : 2.2,
    getFillColor: o => [...PAL.c[o[2]], o[2] === 4 ? 150 : 220], stroked: true, getLineColor: o => S.sel?.o === o ? [...PAL.ink, 255] : [...PAL.halo, o[2] <= 1 ? 200 : 0], lineWidthUnits: 'pixels', getLineWidth: o => S.sel?.o === o ? 2 : 0.6,
    parameters: { depthTest: false }, updateTriggers: { getFillColor: key, getLineColor: key, getLineWidth: key, getRadius: key } }), ...lab];
}
function tip({ object: o, layer, x, y }) {
  const t = el.querySelector('#mi-tip'); if (!o) { t.style.display = 'none'; return; }
  const P = i => NAME[(D || O).provinces[i]];
  t.innerHTML = layer.id === 'mines' ? `<b>${esc(o[3])}</b><span>${esc(FR ? o[6] || o[5] : o[5])} · ${P(o[9])}</span>`
    : layer.id === 'works' ? `<b>${esc(o[2])}</b><span>${esc(FR ? o[5] : o[4])} · ${esc(FR ? o[7] : o[6])}</span>`
    : `<b>${esc(o[4] || T('Unnamed site', 'Site sans nom'))}</b><span>${CLS[o[2]] === 'O' ? T('no class', 'sans classe') : T('class ', 'classe ') + CLS[o[2]] + (o[3] ? '*' : '')} · ${P(o[5])}</span>`;
  t.style.display = 'block'; t.style.left = x + 14 + 'px'; t.style.top = y + 14 + 'px';
}
function render() { pal(); modes(); strip(); side(); detail(); legend(); deckI.setProps({ layers: layers() }); el.querySelector('#mi-map').style.background = `rgb(${PAL.water})`; el.classList.toggle('mi-oam', S.mode === 'oam'); writeHash(); }
function writeHash() { const h = `#mi=${S.mode === 'oam' ? 'oam' : S.y}`; if (location.hash !== h) history.replaceState(null, '', h); }
async function readHash() { const h = decodeURIComponent(location.hash); if (!h.startsWith('#mi=')) return; const v = h.slice(4).split('/')[0];
  if (v === 'oam') { S.mode = 'oam'; await loadO(); } else if (D.years.includes(+v)) { S.mode = 'now'; S.y = +v; } }
let prevHash = '';
async function open(opts = {}) {
  if (!el) build();
  if (!location.hash.startsWith('#mi=')) prevHash = location.hash;
  el.hidden = false; document.body.classList.add('nb-on');
  if (!ready) ready = Promise.all([J('../data/mines/mines.json'), J('../data/provinces.geojson'), J('../data/lakes.geojson')]).then(([d, p, l]) => {
    D = d; const km = fc => { const c = x => typeof x[0] === 'number' ? [x[0] / 1e3, x[1] / 1e3] : x.map(c); return { ...fc, features: fc.features.map(f => ({ ...f, geometry: { ...f.geometry, coordinates: c(f.geometry.coordinates) } })) }; };
    PROV = km(p); LAKES = km(l); });
  await ready; if (S.y == null) S.y = D.years.at(-1); await readHash(); if (opts.mode) await setMode(opts.mode);
  if (!deckI) deckI = new Deck({ parent: el.querySelector('#mi-map'), views: new OrbitView({ orbitAxis: 'Z', fovy: 30 }), controller: { doubleClickZoom: true, dragRotate: false }, viewState: homeView(),
    onViewStateChange: ({ viewState }) => { view = { ...viewState, target: [Math.max(B[0], Math.min(B[2], viewState.target[0])), Math.max(B[1] - 300, Math.min(B[3], viewState.target[1])), 0] }; deckI.setProps({ viewState: view }); },
    getCursor: ({ isHovering }) => isHovering ? 'pointer' : 'grab', onHover: tip,
    onClick: info => { if (!info.object) return; S.sel = { k: info.layer.id === 'mines' ? 'm' : info.layer.id === 'works' ? 'w' : 'o', o: info.object }; render(); }, style: { position: 'absolute', inset: 0 } });
  (window.__decks ||= {}).mi = deckI; window.MAPBTNS?.(el.querySelector('#mi-map'), () => deckI, fit);
  render(); requestAnimationFrame(fit);
}
function close() { el.hidden = true; document.body.classList.remove('nb-on'); history.replaceState(null, '', prevHash || location.pathname + location.search); dispatchEvent(new Event('nb-close')); }
window.MINES = { open, close, get state() { return S; }, get data() { return D; }, get oam() { return O; } };
if (location.hash.startsWith('#mi=')) open();
