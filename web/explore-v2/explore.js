/* Canada Through Time — Explorer, review build: Deep Vintage palette (?p=beach|tuscan to compare) with the housing chapter.
 * Not the published version (that is web/explore). Same data contracts, registry and evidence rules.
 * State lives in the URL hash (#chg-2026-ab) so any view can be shared.
 */
const { ClipExtension } = deck;
const { Deck, OrbitView, GeoJsonLayer, ColumnLayer, TextLayer, ArcLayer, PathLayer, ScatterplotLayer, LineLayer, LightingEffect, AmbientLight, DirectionalLight, COORDINATE_SYSTEM } = deck;
const CART = COORDINATE_SYSTEM.CARTESIAN;
// Lens (optional, additive): draws a layer only inside a screen-space circle, so the ring on screen and the clipped
// pixels always match, flat or tilted. lensPx = [x, y from the bottom, radius] in device pixels.
class LensExtension extends deck.LayerExtension {
  getShaders() { return { modules: [{ name: 'lens', fs: 'layout(std140) uniform lensUniforms { vec4 c; } lens;\n', uniformTypes: { c: 'vec4<f32>' } }],
    inject: { 'fs:DECKGL_FILTER_COLOR': 'if (distance(gl_FragCoord.xy, lens.c.xy) > lens.c.z) discard;' } }; }
  draw() { this.setShaderModuleProps({ lens: { c: this.props.lensPx } }); }
}
LensExtension.defaultProps = { lensPx: [0, 0, 0, 0] }; LensExtension.extensionName = 'LensExtension';
const LENS_EXT = [new LensExtension()];
const Q = new URLSearchParams(location.search);
const CREATOR = new URLSearchParams(location.search).has('creator');   // the timelapse maker is for making the channel's videos, not for visitors
const FIRST_HASH = location.hash.slice(1);
const STUDIO = Q.get('studio');   // Timelapse Studio: a base64 JSON configuration turns the explorer into a frame-exact stage
const STUDIO_CFG = STUDIO ? JSON.parse(decodeURIComponent(escape(atob(STUDIO.replace(/-/g, '+').replace(/_/g, '/'))))) : null;
const VERT = STUDIO_CFG?.format === '9x16';   // vertical 1080 × 1920 (Shorts, X): laid out at 720 × 1280 and rendered at 1.5×
if (STUDIO) document.body.classList.add('studio');
if (VERT) document.body.classList.add('st-vert');
if (VERT && Q.get('render') == null && innerWidth !== 720) {   // preview: show the exact 720 × 1280 stage, scaled to fit the window
  const k = Math.min(innerHeight / 1280, innerWidth / 720, 1), f = document.createElement('iframe');
  f.src = location.href; f.style.cssText = `position:fixed;left:50%;top:0;width:720px;height:1280px;border:0;transform-origin:top center;transform:translateX(-50%) scale(${k});box-shadow:0 0 0 1px rgba(0,0,0,.2)`;
  document.body.innerHTML = ''; document.body.style.background = '#1c1c1c'; document.body.appendChild(f); await new Promise(() => {}); }
const V = 's';                                 // composition: Night Lanterns
// Palettes: the visitor picks one (map-control button); the choice is kept in the link (?p=) and remembered on this device.
const RELEASE = 2;   // Whiteout (light) and Blue hour (dark) are the public pair; the rest stay in review builds for comparison
const PALETTES = [['whiteout', 'Whiteout', 'light'], ['bluehour', 'Blue hour', 'dark'], ['signs', 'Highway signs', 'dark'], ['ember', 'Field Paper · Ember', 'light'], ['aurora', 'Aurora Night', 'dark'],
  ['field', 'Field Paper (original)', 'light'], ['lichen', 'Lichen', 'light'], ['heather', 'Heather', 'light'], ['dusk', 'Tuscan Dusk', 'dark'], ['glacier', 'Glacier', 'dark'], ['vintage', 'Deep Vintage', 'dark']];
const PALS = PALETTES.map(p => p[0]).concat('paper');
let savedPal = null; try { savedPal = localStorage.getItem('ctt-palette'); } catch (e) { /* storage unavailable */ }
const SYS_DARK = (() => { try { return matchMedia('(prefers-color-scheme: dark)').matches; } catch (e) { return false; } })();
const PAL = PALS.includes(Q.get('p')) ? Q.get('p') : PALS.includes(savedPal) ? savedPal : SYS_DARK ? 'bluehour' : 'whiteout';   // follows the device's light/dark setting until the visitor picks
const LIGHT = ['whiteout', 'ember', 'field', 'lichen', 'heather', 'paper'].includes(PAL);
const TRUE_COL = !['vintage', 'paper', 'glacier'].includes(PAL);   // neutral light so map fills match legend colours
const PAL_SW = {"whiteout": ["#E3E9F0", "#D6E2F5", "#5F86E6", "#12207A", "#D9799F", "#1E3CFF"], "bluehour": ["#0B1A3D", "#3E63A0", "#8FBDF2", "#F2FAFF", "#F09AC4", "#BDEBFF"], "signs": ["#0D2620", "#4A7F6A", "#A9CF84", "#FFF4B0", "#4A82C8", "#F4D03F"], "ember": ["#EFEADB", "#E3D594", "#978B37", "#3A370D", "#9687C4", "#B8472F"], "lichen": ["#ECEFEA", "#B3E0D2", "#3A948D", "#003840", "#C28562", "#B8472F"], "heather": ["#F1ECE6", "#E7CEE4", "#A372A6", "#44234C", "#8BA669", "#B8472F"], "aurora": ["#0B1720", "#184258", "#62B995", "#FEF2C5", "#B07750", "#D99B68"], "field": ["#EFEADB", "#F4EDBF", "#AEA048", "#423F15", "#A295CB", "#8A2B0E"], "dusk": ["#1A1619", "#4C2A49", "#C5857F", "#FFEACA", "#63908A", "#E35336"], "glacier": ["#0E1520", "#1F4A70", "#58A8D0", "#E4F5FB", "#B07B2A", "#F2B84B"], "vintage": ["#10222A", "#4A2E28", "#C25A41", "#FBE9D0", "#6F9796", "#E64833"]};   // page, low, mid, high, "less", accent
let savedTx = null; try { savedTx = localStorage.getItem('ctt-surface'); } catch (e) { /* storage unavailable */ }
const SURFACES = [['none', 'Plain'], ['paper', 'Paper grain'], ['relief', 'Shaded relief']];
const TX = SURFACES.some(x => x[0] === Q.get('tx')) ? Q.get('tx') : SURFACES.some(x => x[0] === savedTx) ? savedTx : 'relief';
document.body.classList.add('tx-' + TX);
const SIGNS = PAL === 'signs';   // review identity (2026-11-17, superseded): Canadian highway-sign type and colour; visual only
const ROUTE = PAL === 'whiteout' || PAL === 'bluehour';   // release identity (2026-11-17): Whiteout / Blue hour, one interface in two modes; visual only
const TY = ['news', 'civic', 'grotesk', 'signs', 'route'].includes(Q.get('t')) ? Q.get('t') : ROUTE ? 'route' : SIGNS ? 'signs' : 'civic';
document.body.classList.add('v-s', 'pal-' + PAL, 'ty-' + TY);
if (SIGNS) document.body.classList.add('id-signs');
if (ROUTE) document.body.classList.add('id-route');
window.CTT_MODE = { pal: PAL, route: ROUTE, light: ['whiteout', 'ember', 'field', 'lichen', 'heather', 'paper'].includes(PAL) };

// ---------------------------------------------------------------- tokens
const css = getComputedStyle(document.body);
const tok = n => css.getPropertyValue('--' + n).trim();
const rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
const C = n => rgb(tok(n));
const cssc = (c, a) => a == null ? `rgb(${c.join(',')})` : `rgba(${c.join(',')},${a})`;
const lerpC = (a, b, t) => a.map((v, i) => Math.round(v + (b[i] - v) * t));
const UI_FONT = getComputedStyle(document.body).getPropertyValue('--font-ui').split(',')[0].replace(/"/g, '').trim() || 'IBM Plex Sans';   // map labels use the interface face

// ---------------------------------------------------------------- reference data
const PROV = ['NL', 'PE', 'NS', 'NB', 'QC', 'ON', 'MB', 'SK', 'AB', 'BC', 'YT', 'NT', 'NU'];
const NAMES = { CAN: 'Canada', NL: 'Newfoundland and Labrador', PE: 'Prince Edward Island', NS: 'Nova Scotia', NB: 'New Brunswick', QC: 'Quebec', ON: 'Ontario',
  MB: 'Manitoba', SK: 'Saskatchewan', AB: 'Alberta', BC: 'British Columbia', YT: 'Yukon', NT: 'Northwest Territories', NU: 'Nunavut', 'NT+NU': 'Northwest Territories incl. Nunavut' };
if (window.LANG === 'fr') Object.assign(NAMES, { NL: 'Terre-Neuve-et-Labrador', PE: 'Île-du-Prince-Édouard', NS: 'Nouvelle-Écosse', NB: 'Nouveau-Brunswick', QC: 'Québec', BC: 'Colombie-Britannique', NT: 'Territoires du Nord-Ouest', 'NT+NU': 'Territoires du Nord-Ouest, Nunavut compris' });
const PARTY = { // election layer only; always named in text
  'Liberal Party of Canada': ['Liberal', '#D71B1E'], 'Conservative Party of Canada': ['Conservative', '#1A4782'],
  'Progressive Conservative Party': ['Progressive Conservative', '#5A7FC6'], 'New Democratic Party': ['NDP', '#F58220'],
  'Bloc Québécois': ['Bloc Québécois', '#33B2CC'], 'Reform Party of Canada': ['Reform', '#3C9B48'],
  'Canadian Reform Conservative Alliance': ['Canadian Alliance', '#2E8B7A'], 'Social Credit Party of Canada': ['Social Credit', '#9DBB3A'],
  'Green Party of Canada': ['Green', '#3D9B35'], 'Independent': ['Independent', '#9A9A9A'], 'No affiliation to a recognised party': ['No affiliation', '#9A9A9A'],
};
const topSeats = s => { if (!s) return null; const e = Object.entries(s).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])); if (!e.length) return null;
  const tied = e.filter(x => x[1] === e[0][1]); return tied.length > 1 ? ['TIE', e[0][1], tied.map(x => x[0])] : e[0]; };   // a tie for most seats is never shown as a win
const partyShort = p => (PARTY[p] || [p])[0];
const CODE = { Liberal: 'LPC', Conservative: 'CPC', 'Progressive Conservative': 'PC', NDP: 'NDP', 'Bloc Québécois': 'BQ', Reform: 'Ref.', 'Canadian Alliance': 'CA', 'Social Credit': 'SC', Green: 'GPC', Independent: 'Ind.', 'No affiliation': 'n/a' };
const partyCode = p => CODE[partyShort(p)] || partyShort(p);   // map labels only; the legend spells each code out
const partyCol = p => rgb((PARTY[p] || [0, '#888888'])[1]);

// ---------------------------------------------------------------- formatting
const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const fmtInt = n => Math.round(n).toLocaleString('en-CA');
const sig3 = n => { const a = Math.abs(n); const [d, s] = a >= 1e6 ? [1e6, 'M'] : a >= 1e3 ? [1e3, 'K'] : [1, '']; const v = n / d, av = Math.abs(v);
  return (av >= 100 || s === '' ? v.toFixed(0) : av >= 10 ? v.toFixed(1) : v.toFixed(2)) + s; };
const big3 = n => { const a = Math.abs(n); if (a >= 1e6) return (n / 1e6).toFixed(a >= 1e7 ? 1 : 2) + ' million'; return fmtInt(n); };
const pct = (p, dp = 0) => { const r = +(p * 100).toFixed(dp); return r === 0 ? '0%' : (r > 0 ? '+' : '−') + Math.abs(r).toFixed(dp) + '%'; };
const signed = (v, dp = 1) => { const r = +v.toFixed(dp); return r === 0 ? '0' : (r > 0 ? '+' : '−') + Math.abs(r).toFixed(dp); };
const fmtDate = d => { const [y, m, dd] = d.split('-').map(Number); return `${MONTHS[m - 1]} ${dd}, ${y}`; };
const ord = n => n + (n % 100 >= 11 && n % 100 <= 13 ? 'th' : ['th', 'st', 'nd', 'rd'][n % 10] || 'th');

// ---------------------------------------------------------------- load
const BASE = document.documentElement.dataset.base || '..'; // '.' when served from the site root (publish bundle)
const J = u => window.__DATA?.[u] ? Promise.resolve(JSON.parse(JSON.stringify(window.__DATA[u])))   // single-file review bundle
  : fetch(u.replace(/^\.\.\//, BASE + '/')).then(r => { if (!r.ok) throw new Error(u); return r.json(); });
const toKm = fc => { const c = x => typeof x[0] === 'number' ? [x[0] / 1e3, x[1] / 1e3] : x.map(c);
  fc.features.forEach(f => { f.geometry.coordinates = c(f.geometry.coordinates); if (f.properties.lx != null) { f.properties.lx /= 1e3; f.properties.ly /= 1e3; } }); return fc; };
const INC_GRADES = (await J('../data/release/income_grades.json')).data;   // StatCan quality grades below B for the income series
const [pop, comp, flows, area, politics, evData, provinces, ntnu, countries, lakes, registry] = await Promise.all([
  J('../data/population.json'), J('../data/explorer/components.json'), J('../data/explorer/flows.json'), J('../data/explorer/area.json'),
  J('../data/release/politics.json'), J('../data/explorer/events.json'),
  J('../data/provinces.geojson').then(toKm), J('../data/ntnu_combined.geojson').then(toKm), J('../data/context_countries.geojson').then(toKm), J('../data/lakes.geojson').then(toKm),
  J('../data/explorer/registry.json')]);
const [HC, HH, HCPI, HINC, HCITY, HCHN] = await Promise.all(['construction', 'households', 'cpi', 'income', 'cities', 'core_need'].map(n => J(`../data/housing/${n}.json`)));
const [DAGE, DMETRO, DURB] = await Promise.all([J('../data/demography/age.json'), J('../data/demography/metro.json'), J('../data/demography/urban_census.json')]);
const [EGDP, ELFS, EGOV, ELANG, ENPR, EBIRTH, EPR] = await Promise.all(['gdp', 'lfs', 'govt', 'language', 'npr', 'birthplace'].map(n => J(`../data/more/${n}.json`)).concat(J('../data/explorer/pr_citizenship.json')));
const ECRIME = await J('../data/more/crime.json');
const EGAP = await J('../data/gaps/more.json');
const [EHRS, EPROD] = await Promise.all([J('../data/gaps/hours.json'), J('../data/gaps/productivity.json')]);
const hrsX = (g, k, y, b = 1997) => { const h = EHRS.data[g]; const p1 = h?.[k]?.[y], p0 = h?.[k]?.[b], w1 = h?.wage?.[y], w0 = h?.wage?.[b]; return p1 && p0 && w1 && w0 ? (p1 / p0) / (w1 / w0) : null; };
const gDoc = (g, y) => EGAP.doctor[g]?.[y] ?? null, gFood = (g, y) => EGAP.food[g]?.[y] ?? null;
const crAt = (g, y) => ECRIME.data[g]?.[y] ?? null, crCity = (c, y, k) => ECRIME.cma[c.name]?.[y]?.[k] ?? null;
await Promise.all([`600 16px "${UI_FONT}"`, `400 16px "${UI_FONT}"`, `500 16px "${UI_FONT}"`].map(f => document.fonts.load(f)));

const S = pop.series, D = pop.dates;
const PRELIM = { pop: (() => { const n = (pop.notes || []).find(x => /preliminary postcensal from/i.test(x)); const m = n && n.match(/preliminary postcensal from ([A-Z][a-z]+) (\d+), (\d{4})/i);
  return m ? `${m[3]}-${String(MONTHS.indexOf(m[1]) + 1).padStart(2, '0')}-${m[2].padStart(2, '0')}` : null; })(), compPeriodStart: 2025 };
// Postcensal estimates (after the last census base, before the preliminary ones) are final for now but will be revised
// once the next census is processed. The start year is read from the source table's own note.
const POSTCENSAL_FROM = (() => { const n = (pop.notes || []).find(x => /final postcensal/i.test(x)); const m = n && n.match(/final postcensal [A-Z][a-z]+ \d+, (\d{4})/i); return m ? +m[1] : null; })();
const isPostcensal = (m, y) => ['pop', 'chg', 'rate', 'dens', 'share', 'age', 'o65', 'u15', 'metro'].includes(m.id) && POSTCENSAL_FROM != null && y >= POSTCENSAL_FROM && !isPrelim(m, y);
const GRADE = { C: 'good', D: 'acceptable', E: 'use with caution' };
const isPrelim = (m, y) => m.prelim ? m.prelim(y) : (m.comp || m.kind === 'arcs') ? y - 1 >= PRELIM.compPeriodStart : m.kind === 'party' ? false : !!PRELIM.pop && `${y}-07-01` >= PRELIM.pop;
const YMIN = 1971, YMAX = +D.at(-1).slice(0, 4);
const julIdx = y => D.indexOf(`${y}-07-01`);
const popAt = (g, y) => { const i = julIdx(y); return i < 0 ? null : S[g]?.[i] ?? null; };
const anchor = {};
provinces.features.forEach(f => anchor[f.properties.abbr] = [f.properties.lx, f.properties.ly]);
anchor['NT+NU'] = [ntnu.features[0].properties.lx, ntnu.features[0].properties.ly];
const CALLOUT = { NB: [7380, 1330], NS: [8460, 1060], PE: [8330, 2120] }; // offshore label spots (km, StatCan Lambert)
const featsSplit = provinces.features;
const featsCombined = provinces.features.filter(f => !['NT', 'NU'].includes(f.properties.abbr)).concat(ntnu.features);
const geosFor = split => split ? PROV : PROV.filter(k => k !== 'NT' && k !== 'NU').concat('NT+NU');
const compAt = (g, y) => comp.data[g]?.[String(y - 1)] ?? null;
const events = evData.events;
// Election entries on the timeline are rebuilt from the (reconciled) seat data so every count on screen agrees.
for (const ev of events) { if (ev.kind !== 'election') continue; const e = politics.elections.find(x => x.date === ev.date); if (!e) continue;
  const t = Object.entries(e.seats_total), house = e.seats_recorded;
  ev.title = `Federal election: ${t[0][0]} wins ${t[0][1]} of ${house} seats`;
  ev.body = t.map(([p, n]) => `${p}: ${n}`).join(' · ') + (e.reconciled ? ` (${e.reconciled.additions.length} of ${house} seats added from Elections Canada; see the seat note)` : '');
  if (e.reconciled) ev.source = 'Library of Parliament, ParlInfo — Elections and Elected Candidates; two members reconciled with Elections Canada, Official Voting Results'; }
const elections = politics.elections;
const electionAt = y => elections.filter(e => e.date <= `${y}-12-31`).at(-1) || null;
const ministryAt = date => politics.ministries.find(m => m.start <= date && (!m.end || m.end >= date));
const evKind = e => e.kind === 'election' ? 'elec' : e.kind === 'ministry' ? null : e.tag === 'data_note' ? 'note' : 'hist';

// outline paths (province boundaries drawn on top of the land plate)
const rings = f => f.geometry.type === 'Polygon' ? f.geometry.coordinates : f.geometry.coordinates.flat();
const outlines = feats => feats.flatMap(f => rings(f).map(r => ({ abbr: f.properties.abbr, path: r })));
const OUT_SPLIT = outlines(featsSplit), OUT_COMB = outlines(featsCombined);

// ---------------------------------------------------------------- colour scales
const SEQ = [1, 2, 3, 4, 5].map(i => C('seq-' + i)), DEC = [1, 2, 3].map(i => C('dec-' + i)), NEU = C('neutral');
const ramp = (stops, t) => { t = Math.max(0, Math.min(1, t)) * (stops.length - 1); const i = Math.min(stops.length - 2, Math.floor(t)); return lerpC(stops[i], stops[i + 1], t - i); };
function diverging(v, neg, posMax, dead) {
  if (v == null || isNaN(v)) return null;
  if (Math.abs(v) < dead) return NEU;
  return v > 0 ? ramp(SEQ, (v - dead) / (posMax - dead)) : ramp(DEC, (-v - dead) / (neg - dead));
}
function magnitude(v, lo, hi, log) {
  if (v == null || isNaN(v)) return null;
  return ramp(SEQ, log ? (Math.log10(v) - Math.log10(lo)) / (Math.log10(hi) - Math.log10(lo)) : (v - lo) / (hi - lo));
}

// ---------------------------------------------------------------- measures
const per1000 = (g, y, f) => { const c = compAt(g, y), p = popAt(g, y - 1) ?? popAt(g, y); const x = c && p ? f(c) : null; return x == null ? null : x / p * 1000; };
const base71 = g => popAt(g, g === 'NT' || g === 'NU' ? 1991 : 1971);
const MEASURES = [
  { id: 'pop', group: 'Population', label: 'People', q: 'How many people live in each province and territory.', kind: 'spike', src: ['statcan_17100009'], tag: 'Official statistic',
    years: [1971, YMAX], split: y => y >= 1991, value: (g, y) => popAt(g, y), fmt: v => sig3(v), unit: 'people', legend: { kind: 'spike' },
    when: y => `July 1, ${y}` },
  { id: 'chg', group: 'Population', label: 'Change since 1971', q: 'How much each population has grown or shrunk since July 1971.', kind: 'fill', src: ['statcan_17100009'], tag: 'Derived',
    years: [1972, YMAX], split: y => y >= 1991, value: (g, y) => { const b = base71(g), v = popAt(g, y); return b && v ? v / b - 1 : null; },
    fmt: v => pct(v), unit: 'change in population', color: v => diverging(v, 0.15, 2, 0.02), rng: [-0.15, 2],
    legend: { kind: 'div', neg: 0.15, pos: 2, dead: 0.02, decl: [[-0.15, '−15%'], [-0.05, '−5%']], grow: [[0.5, '+50%'], [1, '+100%'], [2, '+200%']], deadLabel: 'within ±2%', deadTick: '±2%' },
    when: y => `July 1971 → July 1, ${y}` },
  { id: 'rate', group: 'Population', label: 'Growth in the past year', q: 'How fast each population changed over the twelve months to July 1.', kind: 'fill', src: ['statcan_17100009'], tag: 'Derived',
    years: [1972, YMAX], split: y => y >= 1992, value: (g, y) => { const a = popAt(g, y - 1), b = popAt(g, y); return a && b ? b / a - 1 : null; },
    fmt: v => pct(v, 1), unit: 'change over one year', color: v => diverging(v, 0.02, 0.04, 0.001), rng: [-0.02, 0.04],
    legend: { kind: 'div', neg: 0.02, pos: 0.04, dead: 0.001, decl: [[-0.02, '−2%'], [-0.01, '−1%']], grow: [[0.01, '+1%'], [0.02, '+2%'], [0.04, '+4%']], deadLabel: 'within ±0.1%', deadTick: '±0.1%' },
    when: y => `July 1, ${y - 1} → July 1, ${y}` },
  { id: 'dens', group: 'Population', label: 'People per km²', q: 'How many people there are for each square kilometre of land (log scale).', kind: 'fill', src: ['statcan_17100009', 'statcan_98100001'], tag: 'Derived',
    years: [1971, YMAX], split: y => y >= 1991, value: (g, y) => { const a = g === 'NT+NU' ? area.data.NT + area.data.NU : area.data[g]; const p = popAt(g, y); return a && p ? p / a : null; },
    fmt: v => v < 1 ? v.toFixed(2) : v.toFixed(1), unit: 'people per km²', color: v => magnitude(v, 0.02, 40, true), rng: [0.02, 40],
    legend: { kind: 'mag', ticks: [[0, '0.02'], [0.36, '0.3'], [0.68, '3'], [1, '40']], cap: 'People per km² · log scale · 2021 land area' }, when: y => `July 1, ${y}` },
  { id: 'share', group: 'Population', label: 'Share of Canadians', q: 'What share of everyone in Canada lives in each province and territory.', kind: 'spike', src: ['statcan_17100009'], tag: 'Derived',
    years: [1971, YMAX], split: y => y >= 1991, value: (g, y) => { const p = popAt(g, y), c = popAt('CAN', y); return p && c ? p / c : null; }, height: (g, y) => popAt(g, y),
    fmt: v => (v * 100).toFixed(v < 0.01 ? 2 : 1) + '%', unit: 'of Canada’s population',
    colorBy: (g, y) => { const b0 = g === 'NT' || g === 'NU' ? 1991 : 1971; return (popAt(g, y) / popAt('CAN', y)) / (popAt(g, b0) / popAt('CAN', b0)) - 1; },
    color: v => diverging(v, 0.4, 0.6, 0.02), rng: [-0.4, 0.6], legend: { kind: 'spike', div: { neg: 0.4, pos: 0.6, dead: 0.02, decl: [[-0.4, '−40%'], [-0.2, '−20%']], grow: [[0.3, '+30%'], [0.6, '+60%']], deadLabel: 'within ±2%', deadTick: '±2%', cap: 'Colour: change in share since 1971' } },
    when: y => `July 1, ${y}` },
  { id: 'nat', group: 'Where growth came from', label: 'Natural increase', q: 'Births minus deaths over the year, for every 1,000 residents.', kind: 'fill', src: ['statcan_17100008'], tag: 'Derived',
    years: [1972, YMAX], split: y => y >= 1992, value: (g, y) => per1000(g, y, c => c.births - c.deaths), fmt: v => signed(v), unit: 'per 1,000 people',
    color: v => diverging(v, 5, 25, 0.5), rng: [-5, 25], legend: { kind: 'div', neg: 5, pos: 25, dead: 0.5, decl: [[-5, '−5'], [-2.5, '−2.5']], grow: [[10, '+10'], [25, '+25']], deadLabel: 'within ±0.5', deadTick: '±0.5' }, comp: true },
  { id: 'imm', group: 'Where growth came from', label: 'Immigrants', q: 'New permanent residents who settled here, for every 1,000 residents.', kind: 'fill', src: ['statcan_17100008'], tag: 'Derived',
    years: [1972, YMAX], split: y => y >= 1992, value: (g, y) => per1000(g, y, c => c.immigrants), fmt: v => v.toFixed(1), unit: 'per 1,000 people',
    color: v => magnitude(v, 0, 16, false), rng: [0, 16], legend: { kind: 'mag', ticks: [[0, '0'], [0.25, '4'], [0.5, '8'], [0.75, '12'], [1, '16+']], cap: 'Immigrants per 1,000 people' }, comp: true },
  { id: 'npr', group: 'Where growth came from', label: 'Temporary residents (net)', q: 'Net change in permit holders and asylum claimants, for every 1,000 residents.', kind: 'fill', src: ['statcan_17100008'], tag: 'Derived',
    years: [1972, YMAX], split: y => y >= 1992, value: (g, y) => per1000(g, y, c => c.net_npr ?? null), fmt: v => signed(v), unit: 'per 1,000 people',
    color: v => diverging(v, 10, 25, 0.5), rng: [-10, 25], legend: { kind: 'div', neg: 10, pos: 25, dead: 0.5, decl: [[-10, '−10'], [-5, '−5']], grow: [[10, '+10'], [25, '+25']], deadLabel: 'within ±0.5', deadTick: '±0.5' }, comp: true },
  { id: 'emi', group: 'Where growth came from', label: 'Emigration (net)', q: 'People leaving Canada, net of those returning, for every 1,000 residents.', kind: 'fill', src: ['statcan_17100008'], tag: 'Derived',
    years: [1972, YMAX], split: y => y >= 1992, value: (g, y) => per1000(g, y, c => c.net_emigration), fmt: v => v.toFixed(1), unit: 'per 1,000 people',
    color: v => magnitude(v, 0, 4, false), rng: [0, 4], legend: { kind: 'mag', ticks: [[0, '0'], [0.25, '1'], [0.5, '2'], [0.75, '3'], [1, '4+']], cap: 'Net emigrants per 1,000 people' }, comp: true },
  { id: 'ipm', group: 'Where growth came from', label: 'Moves between provinces', q: 'Net arrivals from the rest of Canada, for every 1,000 residents.', kind: 'fill', src: ['statcan_17100008'], tag: 'Derived',
    years: [1972, YMAX], split: y => y >= 1992, value: (g, y) => per1000(g, y, c => c.net_interprovincial ?? null), fmt: v => signed(v), unit: 'per 1,000 people',
    color: v => diverging(v, 25, 25, 0.5), rng: [-25, 25], legend: { kind: 'div', neg: 25, pos: 25, dead: 0.5, decl: [[-20, '−20'], [-10, '−10']], grow: [[10, '+10'], [20, '+20']], deadLabel: 'within ±0.5', deadTick: '±0.5' }, comp: true },
  { id: 'flow', group: 'Where growth came from', label: 'Migration flows', q: 'Where people moved between provinces. Choose a province to see all of its flows.', kind: 'arcs', src: ['statcan_17100045', 'statcan_17100008'], tag: 'Official statistic',
    years: [1972, Math.max(...flows.complete_periods) + 1], split: y => y >= 1992, value: (g, y) => per1000(g, y, c => c.net_interprovincial ?? null), fmt: v => signed(v), unit: 'net arrivals per 1,000 people',
    legend: { kind: 'flow' } },
  { id: 'fed', group: 'Politics', label: 'Federal election seats', q: 'Which party won the most House of Commons seats in each province.', kind: 'party', src: ['parlinfo_elected'], tag: 'Official statistic',
    years: [1972, YMAX], split: y => y >= 1997, value: (g, y) => { const e = electionAt(y); const s = e?.seats_by_province[g === 'NT+NU' ? 'NT' : g]; return topSeats(s); },
    fmt: v => v ? (v[0] === 'TIE' ? `Tied: ${v[2].map(partyShort).join(' and ')}, ${v[1]} each` : `${partyShort(v[0])} ${v[1]}`) : '—', unit: 'seats', legend: { kind: 'party' },
    when: y => { const e = electionAt(y); return e ? `Election of ${fmtDate(e.date)}` : 'No election yet in range'; } },
];
// ---------------------------------------------------------------- housing and cost of living
const hc = (g, key, y) => HC.data[g]?.[key]?.[y] ?? null;
const hh = (g, y) => HH.data[g]?.[y] ?? null;
const cpi = (g, p, y) => HCPI.data[g]?.[p]?.[y] ?? null;
const inc = (g, y) => HINC.data[g]?.[y] ?? null;
const PROV10 = ['NL', 'PE', 'NS', 'NB', 'QC', 'ON', 'MB', 'SK', 'AB', 'BC'];
const CITIES = HCITY.cities, MAPPED = CITIES.filter(c => c.xy);
const BIG = new Set(['Toronto', 'Montréal', 'Vancouver', 'Calgary', 'Edmonton', 'Ottawa-Gatineau', 'Winnipeg', 'Québec', 'Halifax', 'Saskatoon', 'Regina', "St. John's"]);
const LEFT = new Set(['Ottawa-Gatineau', 'Toronto', "St. John's"]);   // label to the left of the point to avoid neighbours
MEASURES.push(
  { id: 'starts', group: 'Housing and cost of living', label: 'Housing starts', q: 'New homes started each year, for every 1,000 residents. Provinces only: this CMHC table has no territorial data.', kind: 'fill', src: ['statcan_34100126', 'statcan_17100009'], tag: 'Derived',
    years: [1972, 2025], split: y => y >= 1991, value: (g, y) => { const s = hc(g, 'starts_total', y), p = popAt(g, y); return s != null && p ? s / p * 1000 : null; },
    fmt: v => v.toFixed(1), unit: 'starts per 1,000 residents', color: v => magnitude(v, 2, 16, false), rng: [2, 16], cover: 'Territories not in this table',
    legend: { kind: 'mag', ticks: [[0, '2'], [0.286, '6'], [0.571, '10'], [1, '16+']], cap: 'Housing starts per 1,000 residents (calendar year)', nodata: true }, when: y => `Calendar year ${y}`, prelim: () => false },
  { id: 'comp', group: 'Housing and cost of living', label: 'Housing completions', q: 'New homes finished each year, for every 1,000 residents. This table stops in 2022; it is not extended. Provinces only.', kind: 'fill', src: ['statcan_34100126', 'statcan_17100009'], tag: 'Derived',
    years: [1972, 2022], split: y => y >= 1991, value: (g, y) => { const s = hc(g, 'completions_total', y), p = popAt(g, y); return s != null && p ? s / p * 1000 : null; },
    fmt: v => v.toFixed(1), unit: 'completions per 1,000 residents', color: v => magnitude(v, 2, 16, false), rng: [2, 16], cover: 'Ends 2022 · no territories',
    legend: { kind: 'mag', ticks: [[0, '2'], [0.286, '6'], [0.571, '10'], [1, '16+']], cap: 'Housing completions per 1,000 residents (calendar year)', nodata: true }, when: y => `Calendar year ${y}`, prelim: () => false },
  { id: 'hhg', group: 'Housing and cost of living', label: 'Household growth', q: 'Change in the number of private households since July 2006, when this series begins.', kind: 'fill', src: ['statcan_17100159'], tag: 'Derived',
    years: [2007, 2025], split: () => true, value: (g, y) => { const a = hh(g, 2006), b = hh(g, y); return a && b ? b / a - 1 : null; },
    fmt: v => pct(v), unit: 'change in private households', color: v => diverging(v, 0.1, 0.6, 0.01), rng: [-0.1, 0.6],
    legend: { kind: 'div', neg: 0.1, pos: 0.6, dead: 0.01, decl: [[-0.1, '−10%'], [-0.05, '−5%']], grow: [[0.2, '+20%'], [0.4, '+40%'], [0.6, '+60%']], deadLabel: 'within ±1%', deadTick: '±1%', sides: 'Fewer households on the left, more on the right' },
    when: y => `July 1, 2006 → July 1, ${y}`, prelim: y => y >= HH.prelim_from },
  { id: 'vac', group: 'Housing and cost of living', label: 'Rental vacancy', q: 'Share of purpose-built rental apartments sitting empty each October. Low means a tight market. Cities only.', kind: 'points', src: ['statcan_34100127'], tag: 'Official statistic',
    years: [1972, 2025], split: y => y >= 1991, cityValue: (c, y) => c.vacancy[y] ?? null, value: (g, y) => g === 'CAN' ? HCITY.cma_average_vacancy[y] ?? null : null,
    fmt: v => v.toFixed(1) + '%', unit: 'of rental apartments vacant', color: v => magnitude(v, 0, 8, false), rng: [0, 8], cover: `${MAPPED.length} of ${CITIES.length} cities mapped`,
    legend: { kind: 'mag', ticks: [[0, '0%'], [0.25, '2%'], [0.5, '4%'], [0.75, '6%'], [1, '8%+']], cap: 'Vacancy rate, apartments of 6+ units, October', points: true }, when: y => `October ${y}`, prelim: () => false },
  { id: 'rent', group: 'Housing and cost of living', label: 'Average rent, 2-bedroom', q: 'Average monthly rent for a two-bedroom in purpose-built rental buildings, in current dollars. Cities only.', kind: 'points', src: ['statcan_34100133'], tag: 'Official statistic',
    years: [1987, 2025], split: y => y >= 1991, cityValue: (c, y) => c.rent2br[y] ?? null, value: () => null,
    fmt: v => '$' + fmtInt(v), unit: 'per month (current dollars)', color: v => magnitude(v, 400, 2400, false), rng: [400, 2400], cover: 'Current dollars · cities only',
    legend: { kind: 'mag', ticks: [[0, '$400'], [0.3, '$1,000'], [0.6, '$1,600'], [1, '$2,400+']], cap: 'Average rent, two-bedroom, current dollars, October', points: true }, when: y => `October ${y}`, prelim: () => false },
  { id: 'rentrel', group: 'Housing and cost of living', label: 'Rent prices vs all prices', q: 'How much the CPI rent index rose compared with all consumer prices since 2019, when Statistics Canada adopted its current rent method. Zero means rent kept pace.', kind: 'fill', src: ['statcan_18100005'], tag: 'Derived',
    years: [2020, 2025], split: y => y >= 1991, value: (g, y) => { if (y < 2019) return null; const r0 = cpi(g, 'rent', 2019), r = cpi(g, 'rent', y), a0 = cpi(g, 'all', 2019), a = cpi(g, 'all', y); return r0 && r && a0 && a ? (r / r0) / (a / a0) - 1 : null; },
    fmt: v => pct(v, 1), unit: 'rent index relative to all-items CPI', color: v => diverging(v, 0.15, 0.15, 0.01), rng: [-0.15, 0.15], cover: 'Since 2019 method change · provinces only',
    legend: { kind: 'div', neg: 0.15, pos: 0.15, dead: 0.01, decl: [[-0.15, '−15%'], [-0.075, '−7.5%']], grow: [[0.075, '+7.5%'], [0.15, '+15%']], deadLabel: 'rent kept pace (±1%)', deadTick: '±1%', nodata: true, sides: 'Rent rose less than other prices on the left, more on the right' },
    when: y => `2019 → ${y}, annual averages`, prelim: () => false },
  { id: 'chn', group: 'Housing and cost of living', label: 'Core housing need (census)', q: 'Share of people living in a household whose home is unaffordable, overcrowded or needs major repairs, and who could not afford an acceptable local alternative. Census years 2016 and 2021 only.', kind: 'fill', src: ['statcan_39100048'], tag: 'Official statistic',
    years: [2016, 2021], only: [2016, 2021], split: () => true, value: (g, y) => HCHN.data[g]?.[y]?.pct ?? null,
    fmt: v => v.toFixed(1) + '%', unit: 'of people examined', color: v => magnitude(v, 3, 15, false), rng: [3, 15], cover: 'Census years only · 2021 income includes pandemic supports',
    legend: { kind: 'mag', ticks: [[0, '3%'], [0.333, '7%'], [0.667, '11%'], [1, '15%+']], cap: 'Persons in core housing need, % of those examined (census)', nodata: true }, when: y => `${y} Census (income year ${y - 1})`, prelim: () => false },
  { id: 'inc', group: 'Housing and cost of living', label: 'Median after-tax income', q: 'Median after-tax income of all family units, adjusted for inflation to 2024 dollars. Owners and renters together.', kind: 'fill', src: ['statcan_11100190'], tag: 'Official statistic',
    years: [1976, 2024], split: y => y >= 1991, value: (g, y) => inc(g, y), fmt: v => '$' + fmtInt(v), unit: '2024 dollars', color: v => magnitude(v, 40000, 90000, false), rng: [40000, 90000],
    cover: 'Territories from 2018 only', legend: { kind: 'mag', ticks: [[0, '$40K'], [0.4, '$60K'], [0.8, '$80K'], [1, '$90K+']], cap: 'Median after-tax income, 2024 dollars', nodata: true }, when: y => `Calendar year ${y}`, prelim: () => false },
);
// ---- Age and cities (tables 17-10-0005, 17-10-0148, 17-10-0118). Shares are published counts ÷ published totals of the same table and year.
const ageAt = (g, y) => DAGE.data[g]?.[y] ?? null, metroAt = (g, y) => DMETRO.data[g]?.[y] ?? null;
const AGE_YEARS = [1971, Math.max(...Object.keys(DAGE.data.CAN).map(Number))], agePrelim = y => DAGE.prelim_from != null && y >= DAGE.prelim_from;
MEASURES.push(
  { id: 'age', group: 'Age and cities', label: 'Median age', q: 'The age that splits the population in half: half are older, half are younger.', kind: 'fill', src: ['statcan_17100005'], tag: 'Official statistic',
    years: AGE_YEARS, split: y => y >= 1991, value: (g, y) => ageAt(g, y)?.median ?? null, fmt: v => v.toFixed(1), unit: 'years', color: v => magnitude(v, 22, 48, false), rng: [22, 48],
    legend: { kind: 'mag', ticks: [[0, '22'], [0.31, '30'], [0.69, '40'], [1, '48']], cap: 'Median age in years' }, when: y => `July 1, ${y}`, prelim: agePrelim },
  { id: 'o65', group: 'Age and cities', label: 'Aged 65 and over', q: 'Share of residents who are 65 or older.', kind: 'fill', src: ['statcan_17100005'], tag: 'Derived',
    years: AGE_YEARS, split: y => y >= 1991, value: (g, y) => { const a = ageAt(g, y); return a?.o65 != null ? a.o65 / a.total * 100 : null; }, fmt: v => v.toFixed(1) + '%', unit: 'of residents', color: v => magnitude(v, 3, 25, false), rng: [3, 25],
    legend: { kind: 'mag', ticks: [[0, '3%'], [0.32, '10%'], [0.68, '18%'], [1, '25%']], cap: 'Residents aged 65 and over, % of all residents' }, when: y => `July 1, ${y}`, prelim: agePrelim },
  { id: 'u15', group: 'Age and cities', label: 'Under 15', q: 'Share of residents who are 14 or younger.', kind: 'fill', src: ['statcan_17100005'], tag: 'Derived',
    years: AGE_YEARS, split: y => y >= 1991, value: (g, y) => { const a = ageAt(g, y); return a?.u15 != null ? a.u15 / a.total * 100 : null; }, fmt: v => v.toFixed(1) + '%', unit: 'of residents', color: v => magnitude(v, 12, 40, false), rng: [12, 40],
    legend: { kind: 'mag', ticks: [[0, '12%'], [0.29, '20%'], [0.64, '30%'], [1, '40%']], cap: 'Residents under 15, % of all residents' }, when: y => `July 1, ${y}`, prelim: agePrelim },
  { id: 'metro', group: 'Age and cities', label: 'Living in metropolitan areas', q: 'Share of residents living in a census metropolitan area: a city of 100,000 or more with its surrounding municipalities. Today’s boundaries are used for every year.', kind: 'fill', src: ['statcan_17100148'], tag: 'Derived',
    years: DMETRO.years, split: () => true, value: (g, y) => { const a = metroAt(g, y); return a?.cma != null ? a.cma / a.total * 100 : null; }, fmt: v => v.toFixed(1) + '%', unit: 'of residents', color: v => magnitude(v, 30, 90, false), rng: [30, 90],
    cover: 'From 2001 · 2021 boundaries', legend: { kind: 'mag', ticks: [[0, '30%'], [0.333, '50%'], [0.667, '70%'], [1, '90%']], cap: 'Residents in census metropolitan areas, % of all residents', nodata: true },
    when: y => `July 1, ${y}`, prelim: y => DMETRO.prelim_from != null && y >= DMETRO.prelim_from },
  { id: 'urb', group: 'Age and cities', label: 'Urban share (census)', q: 'Share of people counted in an urban area at each census from 1971 to 2006: a built-up place of 1,000 or more people. The series ends in 2006.', kind: 'fill', src: ['statcan_17100118'], tag: 'Official statistic',
    years: [DURB.years[0], DURB.years.at(-1)], only: DURB.years, split: y => y >= 2001, value: (g, y) => DURB.data[g]?.[y] ?? null, fmt: v => v.toFixed(1) + '%', unit: 'of people counted', color: v => magnitude(v, 30, 90, false), rng: [30, 90],
    cover: 'Census years 1971–2006 only · small towns count as urban', legend: { kind: 'mag', ticks: [[0, '30%'], [0.333, '50%'], [0.667, '70%'], [1, '90%']], cap: 'Urban population, % of total (census definition to 2006)', nodata: true }, when: y => `${y} Census`, prelim: () => false },
);
// ---- Economy, government money, immigration and language (tables 36-10-0222, 14-10-0327, 36-10-0450, 15-10-0031,
// 17-10-0121, 98-10-0302 and IRCC open data). Per-person values are published dollars ÷ the July 1 population of the same
// year (17-10-0009); shares are published counts ÷ published totals of the same table. Nothing is filled or extended.
const gdpAt = (g, y) => EGDP.data[g]?.[y] ?? null, lfsAt = (g, y) => ELFS.data[g]?.[y] ?? null;
const gov = (lvl, g, y, k) => EGOV.data[lvl]?.[g]?.[y]?.[k] ?? null;
const perPerson = (g, y, millions) => { const p = popAt(g, y); return millions != null && p ? millions * 1e6 / p : null; };
const langAt = (g, y) => ELANG.data[g]?.[y] ?? null, nprAt = (g, y) => ENPR.data[g]?.[y] ?? null;
const prProv = (g, y) => EPR.provinces[g]?.total?.[y] ?? null;
const PR_FULL = [2015, EPR.partial_year - 1];
const money = v => (v < 0 ? '−$' : '$') + fmtInt(Math.abs(v));
const signedMoney = v => (v > 0 ? '+$' : v < 0 ? '−$' : '$') + fmtInt(Math.abs(v));
MEASURES.push(
  { id: 'gdppc', group: 'Economy and jobs', label: 'GDP per person', q: 'The value of everything produced in a year, divided by the number of residents, in dollars of that year (not adjusted for inflation).', kind: 'fill', src: ['statcan_36100222', 'statcan_17100009'], tag: 'Derived',
    years: EGDP.years, split: y => y >= 1999, value: (g, y) => perPerson(g, y, gdpAt(g, y)?.cur), fmt: v => money(v), unit: 'per person, current dollars', color: v => magnitude(v, 10000, 120000, true), rng: [10000, 120000],
    cover: 'Current dollars · GDP ÷ July 1 population', legend: { kind: 'mag', ticks: [[0, '$10K'], [0.28, '$20K'], [0.65, '$50K'], [1, '$120K']], cap: 'GDP per person, current dollars (log scale)', nodata: true }, when: y => `Calendar year ${y}`, prelim: () => false },
  { id: 'gdpg', group: 'Economy and jobs', label: 'Real GDP growth', q: 'How much the economy grew or shrank from the year before, after removing price changes (chained 2017 dollars).', kind: 'fill', src: ['statcan_36100222'], tag: 'Derived',
    years: [EGDP.years[0] + 1, EGDP.years[1]], split: y => y >= 2000, value: (g, y) => { const a = gdpAt(g, y)?.real, b = gdpAt(g, y - 1)?.real; return a != null && b ? (a / b - 1) * 100 : null; },
    fmt: v => signed(v) + '%', unit: 'from the year before', color: v => diverging(v, 8, 8, 0.25), rng: [-8, 8],
    legend: { kind: 'div', neg: 8, pos: 8, dead: 0.25, decl: [[-8, '−8%'], [-4, '−4%']], grow: [[4, '+4%'], [8, '+8%']], deadLabel: 'within ±0.25%', deadTick: '±¼%', nodata: true, sides: 'Shrank on the left, grew on the right' }, when: y => `Calendar year ${y}`, prelim: () => false },
  { id: 'ur', group: 'Economy and jobs', label: 'Unemployment rate', q: 'Share of people in the labour force who were looking for work, averaged over the year. Provinces only: the territories are not in this table.', kind: 'fill', src: ['statcan_14100327'], tag: 'Official statistic',
    years: ELFS.years, split: () => true, value: (g, y) => lfsAt(g, y)?.ur ?? null, fmt: v => v.toFixed(1) + '%', unit: 'of the labour force', color: v => magnitude(v, 3, 20, false), rng: [3, 20],
    cover: 'Provinces only · survey estimate', legend: { kind: 'mag', ticks: [[0, '3%'], [0.235, '7%'], [0.588, '13%'], [1, '20%']], cap: 'Unemployment rate, annual average, people 15+', nodata: true }, when: y => `Calendar year ${y}`, prelim: () => false },
  { id: 'er', group: 'Economy and jobs', label: 'Employment rate', q: 'Share of people 15 and over who had a job, averaged over the year. Provinces only.', kind: 'fill', src: ['statcan_14100327'], tag: 'Official statistic',
    years: ELFS.years, split: () => true, value: (g, y) => lfsAt(g, y)?.er ?? null, fmt: v => v.toFixed(1) + '%', unit: 'of people 15 and over', color: v => magnitude(v, 40, 70, false), rng: [40, 70],
    cover: 'Provinces only · survey estimate', legend: { kind: 'mag', ticks: [[0, '40%'], [0.333, '50%'], [0.667, '60%'], [1, '70%']], cap: 'Employment rate, annual average, people 15+', nodata: true }, when: y => `Calendar year ${y}`, prelim: () => false },

  { id: 'fedbal', group: 'Government money', label: 'Federal money: collected vs spent', q: 'What the federal government took in from each province minus what it spent there, per resident. Positive: more collected than spent. Negative: more spent than collected.', kind: 'fill', src: ['statcan_36100450', 'statcan_17100009'], tag: 'Derived',
    years: EGOV.years, split: () => true, value: (g, y) => perPerson(g, y, gov('federal', g, y, 'bal')), fmt: v => signedMoney(v), absFmt: signedMoney, unit: 'per resident, current dollars',
    color: v => diverging(v, 10000, 10000, 250), rng: [-10000, 10000], cover: 'National-accounts basis · calendar years',
    legend: { kind: 'div', neg: 10000, pos: 10000, dead: 250, decl: [[-10000, '−$10K'], [-5000, '−$5K']], grow: [[5000, '+$5K'], [10000, '+$10K']], deadLabel: 'within ±$250', deadTick: '±$250', sides: 'More spent than collected on the left, more collected than spent on the right' },
    when: y => `Calendar year ${y}`, prelim: () => false },
  { id: 'fedexp', group: 'Government money', label: 'Federal spending per person', q: 'All federal spending attributed to each province by Statistics Canada (programs, transfers to people and governments, interest), per resident.', kind: 'fill', src: ['statcan_36100450', 'statcan_17100009'], tag: 'Derived',
    years: EGOV.years, split: () => true, value: (g, y) => perPerson(g, y, gov('federal', g, y, 'exp')), fmt: v => money(v), unit: 'per resident, current dollars', color: v => magnitude(v, 4000, 30000, true), rng: [4000, 30000],
    cover: 'National-accounts basis · calendar years', legend: { kind: 'mag', ticks: [[0, '$4K'], [0.34, '$8K'], [0.69, '$16K'], [1, '$30K+']], cap: 'Federal spending per resident (log scale)' }, when: y => `Calendar year ${y}`, prelim: () => false },
  { id: 'cht', group: 'Government money', label: 'Canada Health Transfer per person', q: 'Federal Canada Health Transfer recorded for each province or territory, per resident.', kind: 'fill', src: ['statcan_36100450', 'statcan_17100009'], tag: 'Derived',
    years: EGOV.years, split: () => true, value: (g, y) => perPerson(g, y, gov('federal', g, y, 'cht')), fmt: v => money(v), unit: 'per resident, current dollars', color: v => magnitude(v, 400, 1400, false), rng: [400, 1400],
    cover: 'As recorded by Statistics Canada', legend: { kind: 'mag', ticks: [[0, '$400'], [0.4, '$800'], [0.8, '$1,200'], [1, '$1,400']], cap: 'Canada Health Transfer per resident', nodata: true }, when: y => `Calendar year ${y}`, prelim: () => false },
  { id: 'provbal', group: 'Government money', label: 'Provincial budget balance', q: 'The provincial or territorial government’s surplus (positive) or deficit (negative), per resident, on Statistics Canada’s national-accounts basis.', kind: 'fill', src: ['statcan_36100450', 'statcan_17100009'], tag: 'Derived',
    years: EGOV.years, split: () => true, value: (g, y) => g === 'CAN' ? null : perPerson(g, y, gov('provincial', g, y, 'bal')), fmt: v => signedMoney(v), absFmt: signedMoney, unit: 'per resident, current dollars',
    color: v => diverging(v, 4000, 4000, 100), rng: [-4000, 4000], cover: 'National-accounts basis, not budget documents',
    legend: { kind: 'div', neg: 4000, pos: 4000, dead: 100, decl: [[-4000, '−$4K'], [-2000, '−$2K']], grow: [[2000, '+$2K'], [4000, '+$4K']], deadLabel: 'within ±$100', deadTick: '±$100', sides: 'Deficit on the left, surplus on the right' },
    when: y => `Calendar year ${y}`, prelim: () => false },
  { id: 'provint', group: 'Government money', label: 'Provincial interest on debt', q: 'Interest the provincial or territorial government paid on its debt, per resident.', kind: 'fill', src: ['statcan_36100450', 'statcan_17100009'], tag: 'Derived',
    years: EGOV.years, split: () => true, value: (g, y) => g === 'CAN' ? null : perPerson(g, y, gov('provincial', g, y, 'int')), fmt: v => money(v), unit: 'per resident, current dollars', color: v => magnitude(v, 0, 1600, false), rng: [0, 1600],
    cover: 'National-accounts basis', legend: { kind: 'mag', ticks: [[0, '$0'], [0.25, '$400'], [0.5, '$800'], [0.75, '$1,200'], [1, '$1,600']], cap: 'Provincial/territorial interest on debt per resident' }, when: y => `Calendar year ${y}`, prelim: () => false },

  { id: 'prdest', group: 'Immigration and language', label: 'New permanent residents', q: 'People admitted as permanent residents who said they were going to this province or territory, for every 1,000 residents (IRCC).', kind: 'fill', src: ['ircc_pr_province_category', 'statcan_17100009'], tag: 'Derived',
    years: PR_FULL, split: () => true, value: (g, y) => { const n = g === 'CAN' ? EPR.total[y] : prProv(g, y), p = popAt(g, y); return n != null && p ? n / p * 1000 : null; },
    fmt: v => v.toFixed(1), unit: 'per 1,000 residents', color: v => magnitude(v, 0, 20, false), rng: [0, 20], cover: `IRCC admissions · ${EPR.partial_year} partial, not shown`,
    legend: { kind: 'mag', ticks: [[0, '0'], [0.25, '5'], [0.5, '10'], [0.75, '15'], [1, '20+']], cap: 'New permanent residents per 1,000 residents (intended destination)' }, when: y => `Calendar year ${y}`, prelim: () => false },
  { id: 'nprsh', group: 'Immigration and language', label: 'Temporary residents', q: 'Work and study permit holders, asylum claimants and their families living here on July 1, as a share of all residents.', kind: 'fill', src: ['statcan_17100121', 'statcan_17100009'], tag: 'Derived',
    years: [ENPR.years[0], ENPR.years.at(-1)], split: () => true, value: (g, y) => { const n = nprAt(g, y)?.total, p = popAt(g, y); return n != null && p ? n / p * 100 : null; },
    fmt: v => v.toFixed(1) + '%', unit: 'of residents', color: v => magnitude(v, 0, 10, false), rng: [0, 10], cover: 'From July 2021 (method change)',
    legend: { kind: 'mag', ticks: [[0, '0%'], [0.25, '2.5%'], [0.5, '5%'], [0.75, '7.5%'], [1, '10%']], cap: 'Non-permanent residents, % of residents, July 1' }, when: y => `July 1, ${y}`, prelim: y => y >= ENPR.prelim_from },
  { id: 'bornout', group: 'Immigration and language', label: 'Immigrants (2021 Census)', q: 'People living here in 2021 who were once admitted as immigrants, as a share of everyone counted. One census year.', kind: 'fill', src: ['statcan_98100302'], tag: 'Derived',
    years: [2021, 2021], only: [2021], split: () => true, value: (g, y) => { const t = EBIRTH.data[g]?.[EBIRTH.places[0]]; return y === 2021 && t?.imm != null && t?.all ? t.imm / t.all * 100 : null; },
    fmt: v => v.toFixed(1) + '%', unit: 'of people in private households', color: v => magnitude(v, 0, 35, false), rng: [0, 35], cover: '2021 Census only',
    legend: { kind: 'mag', ticks: [[0, '0%'], [0.286, '10%'], [0.571, '20%'], [1, '35%']], cap: 'Immigrants, % of population in private households (2021)' }, when: () => '2021 Census', prelim: () => false },
  { id: 'fr', group: 'Immigration and language', label: 'French mother tongue', q: 'Share of people whose first language learned at home was French, at each census since 1951.', kind: 'fill', src: ['statcan_15100031'], tag: 'Derived',
    years: [ELANG.years[0], ELANG.years.at(-1)], only: ELANG.years, split: y => y >= 2001, value: (g, y) => { const d = langAt(g, y); return d?.fr != null && d.total ? d.fr / d.total * 100 : null; },
    fmt: v => v.toFixed(1) + '%', unit: 'of residents', color: v => magnitude(v, 0.5, 90, true), rng: [0.5, 90], cover: 'Census years only',
    legend: { kind: 'mag', ticks: [[0, '0.5%'], [0.31, '2%'], [0.68, '10%'], [1, '90%']], cap: 'French mother tongue, % (log scale)' }, when: y => `${y} Census`, prelim: () => false },
  { id: 'nonoff', group: 'Immigration and language', label: 'Other mother tongues', q: 'Share of people whose first language was neither English nor French (including Indigenous languages), at each census since 1951.', kind: 'fill', src: ['statcan_15100031'], tag: 'Derived',
    years: [ELANG.years[0], ELANG.years.at(-1)], only: ELANG.years, split: y => y >= 2001, value: (g, y) => { const d = langAt(g, y); return d?.other != null && d.total ? d.other / d.total * 100 : null; },
    fmt: v => v.toFixed(1) + '%', unit: 'of residents', color: v => magnitude(v, 0, 70, false), rng: [0, 70], cover: 'Census years only',
    legend: { kind: 'mag', ticks: [[0, '0%'], [0.286, '20%'], [0.571, '40%'], [1, '70%']], cap: 'Neither English nor French as mother tongue, %' }, when: y => `${y} Census`, prelim: () => false },
  { id: 'nodoc', group: 'Gaps worth fixing', label: 'No family doctor or nurse practitioner', q: 'Share of people 12 and over who say they have no regular health care provider: no family doctor, nurse practitioner or other regular provider. Survey estimate; the range is the 95% margin.', kind: 'fill', src: ['statcan_13100096'], tag: 'Survey estimate',
    years: [2015, 2022], split: () => true, value: (g, y) => gDoc(g, y)?.v ?? null, fmt: v => v.toFixed(1) + '%', unit: 'of people 12+ without a regular provider', color: v => magnitude(v, 5, 25, false), rng: [5, 25],
    cover: 'Provinces only · survey', legend: { kind: 'mag', ticks: [[0, '5%'], [0.25, '10%'], [0.5, '15%'], [0.75, '20%'], [1, '25%']], cap: 'No regular health care provider, % of people 12+', nodata: true }, when: y => `${y} survey`, prelim: () => false },
  { id: 'hpr', group: 'Gaps worth fixing', label: 'Homes built per new resident', q: 'Homes started over five years, divided by how many people the province added over the same five years. Below about 0.4 (roughly one home for every 2.5 new people, close to the average household size) homes fall behind.', kind: 'fill', src: ['statcan_34100126', 'statcan_17100009'], tag: 'Derived',
    years: [1976, 2025], split: y => y >= 1991, value: (g, y) => { let st = 0; for (let k = y - 4; k <= y; k++) { const v = hc(g, 'starts_total', k); if (v == null) return null; st += v; } const a = popAt(g, y), b = popAt(g, y - 5); return a && b && a - b > 0 ? st / (a - b) : null; },
    fmt: v => v.toFixed(2), unit: 'homes started per person added (5 years)', color: v => magnitude(v, 0.1, 1.2, true), rng: [0.1, 1.2],
    cover: 'Provinces only · shrinking or flat population: no value', legend: { kind: 'mag', ticks: [[0, '0.1'], [0.38, '0.25'], [0.66, '0.5'], [0.94, '1.0']], cap: 'Homes started per person added, 5 years to this one · log scale', nodata: true }, when: y => `${y - 4}–${y}`, prelim: () => false },
  { id: 'foodh', group: 'Gaps worth fixing', label: 'Groceries in hours of work', q: 'How many hours at the median hourly wage it takes to buy the same groceries, compared with 1997 (1.00). Above 1.00: food prices have outrun wages.', kind: 'fill', src: ['statcan_18100005', 'statcan_14100064'], tag: 'Derived',
    years: [1997, 2025], split: () => true, value: (g, y) => gFood(g, y)?.h ?? null, fmt: v => '×' + v.toFixed(2), unit: 'hours of work for the same groceries, 1997 = 1.00', color: v => diverging(v - 1, 0.15, 0.15, 0.01), rng: [0.85, 1.15],
    cover: 'Provinces only · each against its own 1997', legend: { kind: 'div', neg: 0.15, pos: 0.15, dead: 0.01, decl: [[-0.15, '×0.85'], [-0.05, '×0.95']], grow: [[0.05, '×1.05'], [0.15, '×1.15']], deadLabel: 'within 1% of 1997', deadTick: '×1.00' }, when: y => `${y} average`, prelim: () => false },
  { id: 'renth', group: 'Gaps worth fixing', label: 'Rent in hours of work', q: 'Hours of work at the province’s median hourly wage it takes to pay one month of the average two-bedroom rent in each measured city. Purpose-built rental apartments, existing tenants included, so new leases are often higher.', kind: 'points', src: ['statcan_34100133', 'statcan_14100064'], tag: 'Derived',
    years: [1997, 2025], split: () => true, cityValue: (c, y) => EHRS.rent[c.name]?.y?.[y]?.[1] ?? null, value: () => null,
    fmt: v => v.toFixed(1) + ' h', unit: 'of work a month at the median wage', color: v => magnitude(v, 30, 80, false), rng: [30, 80], cover: 'Cities only · CMHC October survey',
    legend: { kind: 'mag', ticks: [[0, '30 h'], [0.4, '50 h'], [0.8, '70 h'], [1, '80 h+']], cap: 'Hours of work for one month of 2-bedroom rent, median hourly wage', points: true }, when: y => `October ${y}`, prelim: () => false },
  { id: 'homeh', group: 'Gaps worth fixing', label: 'A new home in hours of work', q: 'How many hours at the median hourly wage it takes to buy the same new house (house and land), compared with 1997 (1.00). New single-family houses only: resale homes and condos are not in this index.', kind: 'fill', src: ['statcan_18100205', 'statcan_14100064'], tag: 'Derived',
    years: [1997, 2025], split: () => true, value: (g, y) => hrsX(g, 'home', y), fmt: v => '×' + v.toFixed(2), unit: 'hours of work for the same new house, 1997 = 1.00', color: v => diverging(v - 1, 0.6, 0.6, 0.02), rng: [0.4, 1.6],
    cover: 'Provinces only · each against its own 1997', legend: { kind: 'div', neg: 0.6, pos: 0.6, dead: 0.02, decl: [[-0.6, '×0.4'], [-0.3, '×0.7']], grow: [[0.3, '×1.3'], [0.6, '×1.6']], deadLabel: 'within 2% of 1997', deadTick: '×1.00' }, when: y => `${y} average`, prelim: () => false },
  { id: 'gash', group: 'Gaps worth fixing', label: 'Gasoline in hours of work', q: 'How many hours at the median hourly wage it takes to buy the same gasoline, compared with 1997 (1.00). Above 1.00: pump prices have outrun wages.', kind: 'fill', src: ['statcan_18100005', 'statcan_14100064'], tag: 'Derived',
    years: [1997, 2025], split: () => true, value: (g, y) => hrsX(g, 'gas', y), fmt: v => '×' + v.toFixed(2), unit: 'hours of work for the same gasoline, 1997 = 1.00', color: v => diverging(v - 1, 0.6, 0.6, 0.02), rng: [0.4, 1.6],
    cover: 'Provinces only · each against its own 1997', legend: { kind: 'div', neg: 0.6, pos: 0.6, dead: 0.02, decl: [[-0.6, '×0.4'], [-0.3, '×0.7']], grow: [[0.3, '×1.3'], [0.6, '×1.6']], deadLabel: 'within 2% of 1997', deadTick: '×1.00' }, when: y => `${y} average`, prelim: () => false },
  { id: 'lp', group: 'Economy and jobs', label: 'Output per hour worked', q: 'Business-sector labour productivity: the value businesses produce for each hour worked, after removing price changes (chained 2017 dollars). High values in resource provinces and the territories reflect oil, gas and mining.', kind: 'fill', src: ['statcan_36100480'], tag: 'Official statistic',
    years: [1997, 2024], split: () => true, value: (g, y) => EPROD.prov[g]?.lp?.[y] ?? null, fmt: v => '$' + v.toFixed(1), unit: 'per hour worked, chained 2017 dollars', color: v => magnitude(v, 30, 110, true), rng: [30, 110],
    cover: 'Business sector', legend: { kind: 'mag', ticks: [[0, '$30'], [0.4, '$50'], [0.72, '$75'], [1, '$110']], cap: 'Real output per hour worked, business sector (log scale)', nodata: true }, when: y => `Calendar year ${y}`, prelim: () => false },
  { id: 'comph', group: 'Economy and jobs', label: 'Pay per hour worked', q: 'What businesses paid for each hour worked (wages, salaries and employer contributions), in dollars of that year (not adjusted for inflation).', kind: 'fill', src: ['statcan_36100480'], tag: 'Official statistic',
    years: [1997, 2024], split: () => true, value: (g, y) => EPROD.prov[g]?.comp?.[y] ?? null, fmt: v => '$' + v.toFixed(2), unit: 'per hour worked, current dollars', color: v => magnitude(v, 12, 70, true), rng: [12, 70],
    cover: 'Business sector · current dollars', legend: { kind: 'mag', ticks: [[0, '$12'], [0.39, '$24'], [0.72, '$40'], [1, '$70']], cap: 'Total compensation per hour worked, business sector (log scale)', nodata: true }, when: y => `Calendar year ${y}`, prelim: () => false },
  { id: 'csi', group: 'Crime and safety', label: 'Crime severity', q: 'Police-reported crime, with each offence weighted by how seriously courts punish it. Canada in 2006 = 100. Not a measure of overall safety: crimes not reported to police are missing.', kind: 'fill', src: ['statcan_35100026'], tag: 'Official statistic',
    years: ECRIME.years, split: y => y >= 1999, value: (g, y) => crAt(g, y)?.csi ?? null, fmt: v => v.toFixed(1), unit: 'index (Canada 2006 = 100)', color: v => magnitude(v, 40, 600, true), rng: [40, 600],
    cover: 'Police-reported · log scale', legend: { kind: 'mag', ticks: [[0, '40'], [0.338, '100'], [0.594, '200'], [0.851, '400']], cap: 'Crime Severity Index · Canada 2006 = 100 · log scale', nodata: true }, when: y => `Calendar year ${y}`, prelim: () => false },
  { id: 'vcsi', group: 'Crime and safety', label: 'Violent crime severity', q: 'The same index for violent offences only (homicide, assault, sexual assault, robbery, uttering threats and others). Canada in 2006 = 100.', kind: 'fill', src: ['statcan_35100026'], tag: 'Official statistic',
    years: ECRIME.years, split: y => y >= 1999, value: (g, y) => crAt(g, y)?.vcsi ?? null, fmt: v => v.toFixed(1), unit: 'index (Canada 2006 = 100)', color: v => magnitude(v, 40, 600, true), rng: [40, 600],
    cover: 'Police-reported · log scale', legend: { kind: 'mag', ticks: [[0, '40'], [0.338, '100'], [0.594, '200'], [0.851, '400']], cap: 'Violent Crime Severity Index · Canada 2006 = 100 · log scale', nodata: true }, when: y => `Calendar year ${y}`, prelim: () => false },
  { id: 'wcr', group: 'Crime and safety', label: 'Crimes solved by police', q: 'Weighted clearance rate: the share of police-reported incidents that police solved (a charge was laid or the case was cleared another way), with serious crimes counting for more.', kind: 'fill', src: ['statcan_35100026'], tag: 'Official statistic',
    years: ECRIME.years, split: y => y >= 1999, value: (g, y) => crAt(g, y)?.wcr ?? null, fmt: v => v.toFixed(1) + '%', unit: 'weighted share of incidents solved', color: v => magnitude(v, 15, 80, false), rng: [15, 80],
    cover: 'Police-reported', legend: { kind: 'mag', ticks: [[0.077, '20%'], [0.385, '40%'], [0.692, '60%'], [1, '80%']], cap: 'Weighted clearance rate, %', nodata: true }, when: y => `Calendar year ${y}`, prelim: () => false },
  { id: 'csicity', group: 'Crime and safety', label: 'Crime severity by city', q: 'Crime Severity Index for each metropolitan area, using police-service boundaries (these do not always match census boundaries). Canada in 2006 = 100.', kind: 'points', src: ['statcan_35100026'], tag: 'Official statistic',
    years: ECRIME.years, split: y => y >= 1999, cityValue: (c, y) => crCity(c, y, 'csi'), value: (g, y) => g === 'CAN' ? crAt('CAN', y)?.csi ?? null : null,
    fmt: v => v.toFixed(1), unit: 'index (Canada 2006 = 100)', color: v => magnitude(v, 40, 250, true), rng: [40, 250], cover: 'Police-reported · cities only',
    legend: { kind: 'mag', ticks: [[0, '40'], [0.5, '100'], [0.878, '200']], cap: 'Crime Severity Index by metropolitan area · log scale', points: true }, when: y => `Calendar year ${y}`, prelim: () => false },
);

// French names (layers, groups, sections). Statistics Canada's own French terms where it has them. Longer explanations are still
// English for now; the home page says so.
const FR_LABEL = {"pop": "Population", "chg": "Variation depuis 1971", "rate": "Croissance de la dernière année", "dens": "Habitants par km²", "share": "Part des Canadiens", "nat": "Accroissement naturel", "imm": "Immigrants", "npr": "Résidents non permanents (net)", "emi": "Émigration (nette)", "ipm": "Migration interprovinciale", "flow": "Flux migratoires", "fed": "Sièges aux élections fédérales", "starts": "Mises en chantier", "comp": "Achèvements de logements", "hhg": "Croissance des ménages", "vac": "Taux d’inoccupation locatif", "rent": "Loyer moyen, 2 chambres", "rentrel": "Loyers par rapport à l’ensemble des prix", "chn": "Besoins impérieux de logement (recensement)", "inc": "Revenu médian après impôt", "age": "Âge médian", "o65": "65 ans et plus", "u15": "Moins de 15 ans", "metro": "Dans une région métropolitaine", "urb": "Part urbaine (recensement)", "gdppc": "PIB par habitant", "gdpg": "Croissance du PIB réel", "ur": "Taux de chômage", "er": "Taux d’emploi", "fedbal": "Argent fédéral : perçu et dépensé", "fedexp": "Dépenses fédérales par habitant", "cht": "Transfert canadien en matière de santé par habitant", "provbal": "Solde budgétaire provincial", "provint": "Intérêts provinciaux sur la dette", "prdest": "Nouveaux résidents permanents", "nprsh": "Résidents temporaires", "bornout": "Immigrants (Recensement de 2021)", "fr": "Langue maternelle française", "nonoff": "Autres langues maternelles", "nodoc": "Sans médecin de famille ni infirmière praticienne", "hpr": "Logements mis en chantier par nouveau résident", "foodh": "L’épicerie en heures de travail", "renth": "Le loyer en heures de travail", "homeh": "Une maison neuve en heures de travail", "gash": "L’essence en heures de travail", "lp": "Production par heure travaillée", "comph": "Rémunération par heure travaillée", "csi": "Gravité de la criminalité", "vcsi": "Gravité des crimes violents", "wcr": "Crimes résolus par la police", "csicity": "Gravité de la criminalité par ville"};
const FR_GROUP = {"Population": "Population", "Where growth came from": "D’où vient la croissance", "Age and cities": "Âge et villes", "Immigration and language": "Immigration et langue", "Government money": "Finances publiques", "Economy and jobs": "Économie et emploi", "Housing and cost of living": "Logement et coût de la vie", "Politics": "Politique", "Gaps worth fixing": "Écarts à combler", "Crime and safety": "Criminalité et sécurité"};
const FR_SEC = {"People": "Population", "Money": "Argent", "Economy": "Économie", "Gaps": "Écarts", "Safety": "Sécurité", "Politics": "Politique"};
if (window.LANG === 'fr') MEASURES.forEach(m => { if (FR_LABEL[m.id]) m.label = FR_LABEL[m.id];
  const F = window.FRM; if (!F) return;
  if (F.FR_Q[m.id]) m.q = F.FR_Q[m.id]; if (F.FR_UNIT[m.unit]) m.unit = F.FR_UNIT[m.unit];
  if (m.cover) m.cover = F.FR_COVER[m.cover] || m.cover.replace(/ cities mapped/, ' villes cartographiées').replace(/IRCC admissions · (\d{4}) partial, not shown/, 'Admissions IRCC · $1 partiel, non affiché');
  if (m.legend?.cap && F.FR_CAP[m.legend.cap]) m.legend.cap = F.FR_CAP[m.legend.cap];
  const w = m.when; m.when = y => F.frWhen(w(y)); });
const GNAME = g => window.LANG === 'fr' ? FR_GROUP[g] || g : g;
const DIFF = { pop: 'level', dens: 'level', inc: 'level', rent: 'level', starts: 'abs', comp: 'abs', nat: 'abs', imm: 'abs', npr: 'abs', emi: 'abs', ipm: 'abs', flow: 'abs',
  chg: 'pp', rate: 'pp', share: 'pp', hhg: 'pp', rentrel: 'pp', vac: 'pp', chn: 'pp', fed: 'none', age: 'abs', o65: 'pp', u15: 'pp', metro: 'pp', urb: 'pp',
  gdppc: 'level', gdpg: 'pp', ur: 'pp', er: 'pp', fedbal: 'abs', fedexp: 'level', cht: 'level', provbal: 'abs', provint: 'level', prdest: 'abs', nprsh: 'pp', bornout: 'pp', fr: 'pp', nonoff: 'pp', csi: 'level', vcsi: 'level', wcr: 'pp', csicity: 'level', nodoc: 'pp', hpr: 'abs', foodh: 'abs', renth: 'abs', homeh: 'abs', gash: 'abs', lp: 'level', comph: 'level' };
const BREAKS = { inc: [[1993, 'survey change 1993'], [2012, 'survey change 2012']] };
MEASURES.forEach(m => { m.diff = DIFF[m.id]; m.breaks = BREAKS[m.id] || []; });
const M = Object.fromEntries(MEASURES.map(m => [m.id, m]));
// Values beyond the colour scale. The colour stops at the end of the scale, so those places are marked on the map
// (▲ above, ▼ below) and the legend lists their exact values. Nothing is clipped or changed in the data.
const over = (m, v) => !m.rng || v == null || typeof v !== 'number' ? 0 : v > m.rng[1] ? 1 : v < m.rng[0] ? -1 : 0;
const OV = { 1: ' ▲', [-1]: ' ▼', 0: '' };
function overList(m, y) { if (!m.rng || m.colorBy) return [];
  const rows = m.kind === 'points' ? CITIES.map(c => [c.name, m.cityValue(c, y)]) : m.kind === 'fill' ? geosFor(m.split(y)).map(g => [NAMES[g], m.value(g, y)]) : [];
  return rows.filter(r => over(m, r[1])).sort((a, b) => b[1] - a[1]); }
function overNote(m, y) { const L = overList(m, y), hi = L.filter(r => over(m, r[1]) > 0), lo = L.filter(r => over(m, r[1]) < 0).reverse();
  const line = (rows, sym, word, lim) => rows.length ? `<div class="note keep ovn"><b>${sym} ${word} the colour scale</b> (colour stops at ${m.fmt(lim)}; values are exact): ${rows.slice(0, 4).map(r => `${r[0]} ${m.fmt(r[1])}`).join(' · ')}${rows.length > 4 ? ` · and ${rows.length - 4} more, marked ${sym} on the map and in the list` : ''}</div>` : '';
  return { html: line(hi, '▲', 'Above', m.rng?.[1]) + line(lo, '▼', 'Below', m.rng?.[0]), hi: hi.length > 0, lo: lo.length > 0 }; }
const compWhen = y => window.LANG === 'fr' && window.FRM ? window.FRM.frWhen(`July 1, ${y - 1} → June 30, ${y}`) : `July 1, ${y - 1} → June 30, ${y}`;
const whenOf = (m, y) => m.comp || m.kind === 'arcs' ? compWhen(y) : m.when(y);

// ---------------------------------------------------------------- state
const state = { m: 'pop', y: YMAX, p: null, cmp: null, cmpY: null, city: Q.get('city') || null, cmpCity: Q.get('vs') || null, hoverCity: null, q: null, playing: false, speed: 0.8 };
const enc = g => g === 'NT+NU' ? 'ntnu' : g.toLowerCase(), dec = t => t === 'ntnu' ? 'NT+NU' : (t || '').toUpperCase();
function applyHash() { if (/^#(nb|cl|mn|wa|rc|ev|mv|fi|hu|co|po|dr|mi)=|^#about/.test(location.hash)) return; const [h0, then] = location.hash.slice(1).split('@'); state.cmpY = +then || null; const [main, vs] = h0.split('-vs-'); const [m, y, p] = main.split('-'); if (M[m]) state.m = m; if (+y >= YMIN && +y <= YMAX) state.y = +y;
  state.p = NAMES[dec(p)] && dec(p) !== 'CAN' ? dec(p) : null; state.cmp = vs && NAMES[dec(vs)] ? dec(vs) : null; }
applyHash();
const writeHash = () => { if (/^#(nb|cl|mn|wa|rc|ev|mv|fi|hu|co|po|dr|mi)=|^#about/.test(location.hash) || document.body.classList.contains('nb-on')) return; const t = `#${state.m}-${state.y}${state.p ? '-' + enc(state.p) : ''}${state.p && state.cmp ? '-vs-' + enc(state.cmp) : ''}${state.cmpY ? '@' + state.cmpY : ''}`; if (location.hash !== t) history.replaceState(null, '', t); };
// the sections' own addresses (#nb= #cl= #mn= #about) are routed by shell.js
addEventListener('hashchange', () => { if (/^#(nb|cl|mn|wa|rc|ev|mv|fi|hu|co|po|dr|mi)=|^#about/.test(location.hash)) return; applyHash(); update(); });
addEventListener('nb-close', () => { writeHash(); });
const clampYear = (m, y) => { y = Math.max(m.years[0], Math.min(m.years[1], y)); return m.only ? m.only.reduce((b, o) => Math.abs(o - y) < Math.abs(b - y) ? o : b) : y; };
const isPhone = () => innerWidth <= 1100;   // phones and tablets share the bottom-sheet layout

// ---------------------------------------------------------------- deck
const PEEK = 168;
const mapEl = document.getElementById('map');
// Desktop: the country fills everything between the reading column and the place panel, from under the layer tabs down
// to the control row (2026-12-05: was a fixed 420 px / 410 px inset that left Canada at about a third of the screen).
// Measured from the page so it follows the CSS; fixed fallbacks before the controls exist.
function deskRegion(w, h) {
  const mb = mapEl.getBoundingClientRect(), rd = document.getElementById('reading')?.getBoundingClientRect(),
    sh = document.getElementById('sheet')?.getBoundingClientRect(), cr = document.getElementById('ctlrow')?.getBoundingClientRect();
  const x0 = rd && rd.width ? rd.right - mb.left + 18 : 400, x1 = sh && sh.width ? sh.left - mb.left + 34 : w - 350;
  const y1 = cr && cr.height ? cr.top - mb.top - 12 : h - 176;
  return [x0, x1, 196, y1]; }
function fitView() {
  const w = mapEl.clientWidth || innerWidth, h = mapEl.clientHeight || innerHeight, phone = isPhone();
  // region of the map container the country should fill, per composition
  let r;
  const rb = phone ? (document.getElementById('reading')?.getBoundingClientRect().bottom || 290) + 6 : 0;
  if (VERT) r = [10, w - 104, 492, h - 408];
  else if (V === 's') r = phone ? [0, w, Math.min(rb, h * 0.55), h - Math.min(window.__sheetH || PEEK, h * 0.5) - 100] : STUDIO ? [430, w - 44, 64, h - 118] : deskRegion(w, h);   // bottom: stop above the view bar and map buttons
  else r = phone ? [6, w - 6, 10, h - 20] : [10, w - 300, 20, h - 10];
  const [x0, x1, y0, y1] = [r[0], Math.max(r[1], r[0] + 240), r[2], Math.max(r[3], r[2] + 200)];
  // phones open close to top-down (rotationX 90 = straight down here): at 390 px wide a tilted map loses half its height
  // People and flow layers are 3D marks, so phones tilt further for them (columns must be seen from the side to compare heights).
  const standing = ['spike', 'arcs'].includes(M[state.m]?.kind);
  const tilt = V === 's' ? (phone ? (standing ? 50 : 72) : 54) : (phone ? 24 : 30);
  const zoom = Math.log2(Math.min((x1 - x0) / (V === 's' ? (phone ? 5600 : 5300) : (phone ? 5000 : 5500)), (y1 - y0) / (V === 's' ? (phone ? 3000 : 3300) : 4000)));
  const sc = 2 ** zoom, dx = (x0 + x1) / 2 - w / 2, dy = (y0 + y1) / 2 - h / 2;
  const ty = V === 's' ? 2350 : (phone ? 2800 : 2500);
  const est = { target: [(V === 's' && phone ? 6150 : 6380) - dx / sc, ty + dy / sc * (V === 's' ? 1.6 : 1.15), 0], zoom, rotationX: tilt, rotationOrbit: V === 's' && !phone ? -6 : 0 };
  const key = [w, h, x0, x1, y0, y1, tilt].map(Math.round).join(',');
  if (!FIT[key]) FIT[key] = measureFit(est, w, h, [x0, x1, y0, y1], phone);
  const f = FIT[key];
  return { ...f, minZoom: f.zoom - 0.32, maxZoom: f.zoom + 4 };
}
// Measured fit: project Canada's real outline through the camera and solve zoom + centre so the whole country
// (including Newfoundland and the Arctic islands) fills the free region. Cached per screen size and region.
const FIT = {}, FIT_PTS = OUT_COMB.flatMap(d => d.path.filter((_, i) => i % 6 === 0));
// screen point → ground plane (z = 0): intersect the camera ray, since OrbitViewport.unproject ignores targetZ
function ground(vp, x, y) { const p = vp.unproject([x, y, 0.1]), q = vp.unproject([x, y, 0.9]); const t = p[2] / (p[2] - q[2]); return [p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t]; }
function measureFit(v, w, h, [x0, x1, y0, y1], topAlign) {
  const ov = new deck.OrbitView({ orbitAxis: 'Z', fovy: V === 's' ? 38 : 22 });
  v = { ...v, target: [...v.target] };
  for (let it = 0; it < 24; it++) {
    let vp; try { vp = ov.makeViewport({ width: w, height: h, viewState: v }); } catch (e) { return v; }
    let bx0 = 1e9, bx1 = -1e9, by0 = 1e9, by1 = -1e9;
    for (const q of FIT_PTS) { const [px, py] = vp.project([q[0], q[1], 0]); bx0 = Math.min(bx0, px); bx1 = Math.max(bx1, px); by0 = Math.min(by0, py); by1 = Math.max(by1, py); }
    const k = Math.min((x1 - x0) / (bx1 - bx0), (y1 - y0) / (by1 - by0)) * 0.97, bh = (by1 - by0) * k;
    const cy = (y0 + y1) / 2;
    const a = ground(vp, (bx0 + bx1) / 2, (by0 + by1) / 2), b = ground(vp, (x0 + x1) / 2, cy);
    v.target = [v.target[0] + (a[0] - b[0]) * 0.8, v.target[1] + (a[1] - b[1]) * 0.8, 0];
    v.zoom += Math.log2(k) * 0.8;
    if (Math.abs(Math.log2(k)) < 0.004 && Math.hypot(a[0] - b[0], a[1] - b[1]) < 3) break;
  }
  return v;
}
// Zoom and pan bounds: the country can never shrink below ~80% of its fitted size, and its centre stays near the frame.
const ZOOM_OUT = 0.32, ZOOM_IN = 4;
const CAN_BOX = (() => { const xs = FIT_PTS.map(p => p[0]), ys = FIT_PTS.map(p => p[1]); return [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)]; })();   // km
function boundView(v) {
  const f = fitView(), zoom = Math.max(f.zoom - ZOOM_OUT, Math.min(f.zoom + ZOOM_IN, v.zoom));
  const slack = 2 ** (zoom - f.zoom);   // allow more panning when zoomed in
  // the centre of the view may wander further when zoomed in, but never off Canada's outline box
  const kmx = 0.45 * (mapEl.clientWidth || innerWidth) / 2 ** f.zoom * slack, kmy = 0.45 * (mapEl.clientHeight || innerHeight) / 2 ** f.zoom * slack;   // up to ~half a screen at the fitted zoom
  const mx = 0.3 * (mapEl.clientWidth || innerWidth) / 2 ** zoom, my = 0.3 * (mapEl.clientHeight || innerHeight) / 2 ** zoom;   // Canada's box plus ~a third of the screen: some of Canada always stays in view
  const tx = Math.max(Math.max(CAN_BOX[0] - mx, f.target[0] - kmx), Math.min(Math.min(CAN_BOX[1] + mx, f.target[0] + kmx), v.target[0]));
  const ty = Math.max(Math.max(CAN_BOX[2] - my, f.target[1] - kmy), Math.min(Math.min(CAN_BOX[3] + my, f.target[1] + kmy), v.target[1]));
  return { ...v, zoom, target: [tx, ty, v.target[2] || 0], minZoom: f.zoom - ZOOM_OUT, maxZoom: f.zoom + ZOOM_IN, rotationX: Math.max(0, Math.min(70, v.rotationX)) };
}
let view = fitView(), userMoved = false, lastLabelView = null, relabel = null;
const theDeck = new Deck({
  parent: mapEl, views: new OrbitView({ orbitAxis: 'Z', fovy: V === 's' ? 38 : 22 }),
  controller: false,   // navigation is handled below (grab-the-ground pan, anchored zoom, pinch); deck's orbit pan drifts on a tilted map
  onAfterRender: () => { if (ROUTE) paintCallout(); if (!STUDIO && view !== lastLabelView) { lastLabelView = view; clearTimeout(relabel); relabel = setTimeout(() => theDeck.setProps({ layers: layers() }), 120); } },
  viewState: view, onViewStateChange: ({ viewState, interactionState }) => { view = interactionState?.inTransition ? viewState : boundView(at0(viewState)); },
  effects: [new LightingEffect(V === 's'
    ? (TRUE_COL ? { a: new AmbientLight({ color: [255, 255, 255], intensity: 1.0 }), k: new DirectionalLight({ color: [255, 255, 255], intensity: 0.6, direction: [4, -7, -5] }) }
       : { a: new AmbientLight({ color: [225, 225, 245], intensity: 0.62 }), k: new DirectionalLight({ color: [255, 230, 196], intensity: 1.35, direction: [4, -7, -5] }) })
    : { a: new AmbientLight({ color: [255, 255, 255], intensity: 1.0 }), k: new DirectionalLight({ color: [255, 255, 255], intensity: 0.25, direction: [-3, -6, -7] }) })],
  parameters: { clearColor: [0, 0, 0, 0] },
  getCursor: ({ isHovering }) => NAV.dragging ? 'grabbing' : isHovering ? 'pointer' : 'grab',
  onHover: info => tooltip(info), onClick: info => click(info),
});
(window.__decks ||= {}).map = theDeck;   // for the share button's picture
// ---------------------------------------------------------------- map navigation
// One finger or the mouse: the ground under the pointer follows it exactly (computed on the z = 0 plane, so a tilted map
// never drifts or slides). Wheel or trackpad: zoom toward the pointer. Two fingers: pinch to zoom, move to pan. Double-click or
// double-tap: zoom in there. A quick flick keeps gliding briefly. Bounds keep Canada on screen. No gesture changes the year.
const NAV = { dragging: false, moved: false, glide: 0 };
const ORBIT = new OrbitView({ orbitAxis: 'Z', fovy: V === 's' ? 38 : 22 });
const vpFor = v => { try { return ORBIT.makeViewport({ width: mapEl.clientWidth, height: mapEl.clientHeight, viewState: v }); } catch (e) { return null; } };
const at0 = v => ({ ...v, target: [v.target[0], v.target[1], 0] });
function setView(v, ms = 0) { view = ms ? { ...boundView(at0(v)), transitionDuration: ms, transitionEasing: t => 1 - Math.pow(1 - t, 3), transitionInterpolator: new deck.LinearInterpolator(['target', 'zoom', 'rotationX', 'rotationOrbit']) } : boundView(at0(v)); theDeck.setProps({ viewState: view }); }
function zoomAround(v, dz, sx, sy) { const vp0 = vpFor(v); if (!vp0) return { ...v, zoom: v.zoom + dz }; const g0 = ground(vp0, sx, sy);
  const f = fitView(), z = Math.max(f.zoom - ZOOM_OUT, Math.min(f.zoom + ZOOM_IN, v.zoom + dz)), v1 = { ...v, zoom: z }, vp1 = vpFor(v1); if (!vp1) return v1;
  const g1 = ground(vp1, sx, sy); return { ...v1, target: [v.target[0] + g0[0] - g1[0], v.target[1] + g0[1] - g1[1], 0] }; }
{ const pts = new Map(); let start = null, hist = [], lastTap = 0, lastType = 'mouse';
  const local = e => { const r = mapEl.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  const stopGlide = () => { cancelAnimationFrame(NAV.glide); NAV.glide = 0; };
  const begin = () => { const v = at0(view), list = [...pts.values()];
    if (list.length === 1) { const vp = vpFor(v); start = { kind: 'pan', v, p: list[0], g: vp && ground(vp, ...list[0]) }; }
    else if (list.length >= 2) { const [a, b] = list, mid = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], vp = vpFor(v); start = { kind: 'pinch', v, d: Math.hypot(a[0] - b[0], a[1] - b[1]) || 1, mid, g: vp && ground(vp, ...mid) }; } };
  const skip = e => e.target.closest('#wipe, #lens, #mapctl, #viewbar, #palpop, #fly-lower') || state.story != null && isPhone() && false;
  mapEl.addEventListener('pointerdown', e => { lastType = e.pointerType; if (skip(e) || (e.pointerType === 'mouse' && e.button !== 0)) return; stopGlide(); if (e.pointerType === 'mouse') e.preventDefault();   // no text selection while dragging
    if (FLY) return; pts.set(e.pointerId, local(e)); try { mapEl.setPointerCapture(e.pointerId); } catch (x) {} NAV.moved = false; hist = []; begin(); });
  mapEl.addEventListener('pointermove', e => { if (!pts.has(e.pointerId) || !start) return; pts.set(e.pointerId, local(e)); const list = [...pts.values()];
    if (start.kind === 'pan' && list.length === 1) { const p = list[0]; if (!NAV.moved && Math.hypot(p[0] - start.p[0], p[1] - start.p[1]) < 4) return;
      NAV.moved = NAV.dragging = true; userMoved = true; const vp = vpFor(start.v); if (!vp || !start.g) return; const g = ground(vp, ...p);
      setView({ ...start.v, target: [start.v.target[0] + start.g[0] - g[0], start.v.target[1] + start.g[1] - g[1], 0] });
      hist.push([performance.now(), view.target[0], view.target[1]]); if (hist.length > 6) hist.shift(); }
    else if (start.kind === 'pinch' && list.length >= 2) { const [a, b] = list, d = Math.hypot(a[0] - b[0], a[1] - b[1]) || 1, mid = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
      NAV.moved = NAV.dragging = true; userMoved = true; const f = fitView(), z = Math.max(f.zoom - ZOOM_OUT, Math.min(f.zoom + ZOOM_IN, start.v.zoom + Math.log2(d / start.d)));
      const v1 = { ...start.v, zoom: z }, vp1 = vpFor(v1); if (!vp1 || !start.g) return; const g = ground(vp1, ...mid);
      setView({ ...v1, target: [start.v.target[0] + start.g[0] - g[0], start.v.target[1] + start.g[1] - g[1], 0] }); } }, { passive: true });
  const end = e => { if (!pts.has(e.pointerId)) return; pts.delete(e.pointerId); try { mapEl.releasePointerCapture(e.pointerId); } catch (x) {}
    if (pts.size) { begin(); return; }   // one finger lifted from a pinch: keep panning with the other
    const wasPan = start?.kind === 'pan'; start = null; NAV.dragging = false; theDeck.setProps({});
    if (NAV.moved && wasPan && hist.length >= 2) { const a = hist[0], b = hist.at(-1), dt = Math.max(16, b[0] - a[0]);
      if (performance.now() - b[0] < 80) { let vx = (b[1] - a[1]) / dt, vy = (b[2] - a[2]) / dt; let t0 = performance.now();
        const step = t => { const dtt = t - t0; t0 = t; vx *= Math.pow(0.992, dtt); vy *= Math.pow(0.992, dtt); if (Math.hypot(vx, vy) < 0.004) { NAV.glide = 0; return; }
          setView({ ...view, target: [view.target[0] + vx * dtt, view.target[1] + vy * dtt, 0] }); NAV.glide = requestAnimationFrame(step); };
        NAV.glide = requestAnimationFrame(step); } }
    if (!NAV.moved && e.pointerType !== 'mouse') { const now = performance.now(); if (now - lastTap < 300) { const p = local(e); setView(zoomAround(at0(view), 1, ...p), 350); userMoved = true; lastTap = 0; } else lastTap = now; }
    setTimeout(() => { NAV.moved = false; }, 0); };
  mapEl.addEventListener('pointerup', end); mapEl.addEventListener('pointercancel', end);
  mapEl.addEventListener('mousedown', e => { if (!skip(e)) e.preventDefault(); });   // Chrome starts text selection on mousedown, not pointerdown
  mapEl.addEventListener('dblclick', e => { if (skip(e) || lastType !== 'mouse') return; e.preventDefault(); setView(zoomAround(at0(view), 1, ...local(e)), 350); userMoved = true; });
  mapEl.addEventListener('wheel', e => { if (skip(e) || FLY) return; e.preventDefault(); stopGlide();
    const unit = e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? 400 : 1, k = e.ctrlKey ? 0.012 : 0.0022;   // ctrlKey: trackpad pinch
    const dz = Math.max(-0.6, Math.min(0.6, -e.deltaY * unit * k)); setView(zoomAround(at0(view), dz, ...local(e))); userMoved = true; }, { passive: false });
  mapEl.style.touchAction = 'none'; }

const tt = document.getElementById('tooltip');
function tooltip(info) {
  const o = info.object;
  if (!o?.geo && state.hoverCity) { state.hoverCity = null; theDeck.setProps({ layers: layers() }); }
  if (!o || isPhone()) { tt.style.display = 'none'; return; }
  let html = '';
  if (o.geo && o.xy && state.hoverCity !== o.name && !isPhone()) { state.hoverCity = o.name; theDeck.setProps({ layers: layers() }); }
  if (o.geo && o.xy) { const m = M[state.m]; const v = m.cityValue ? m.cityValue(o, state.y) : null;
    html = `<b>${o.geo}</b><div class="m">${m.label}: ${v == null ? (o.rent2br_status?.[state.y] === 'F' ? 'too unreliable to publish' : m.id === 'csicity' ? 'not published' : 'not surveyed') : m.fmt(v)}</div>`; }
  else if (o.properties?.abbr || o.k) { const g = o.properties?.abbr || o.k; const m = M[state.m]; const v = m.value(g, state.y);
    html = `<b>${NAMES[g]}</b><div class="m">${m.label}: ${v == null ? 'no data' : m.fmt(v)}</div>`; }
  else if (o.o) html = `<b>${NAMES[o.o]} → ${NAMES[o.d]}</b><div class="m">${fmtInt(o.v)} moves, July ${state.y - 1}–June ${state.y}</div>`;
  else if (o.title) html = `<b>${o.title}</b><div class="m">${fmtDate(o.date)} · ${o.where}</div>`;
  tt.innerHTML = html; tt.style.display = html ? 'block' : 'none';
  tt.style.left = Math.min(info.x + 14, innerWidth - 290) + 'px'; tt.style.top = (info.y + 14) + 'px';
}
function click(info) {
  if (NAV.moved || NAV.dragging) return;
  const o = info.object; if (!o) return;
  if (o.title) { openEvent(o); return; }
  if (o.geo && o.xy) { state.city = state.city === o.name ? null : o.name; update(); if (isPhone() && state.city) setSheet(1); return; }
  const g = o.properties?.abbr || o.k; if (!g) return;
  state.p = state.p === g ? null : g; update();
  if (isPhone() && state.p) setSheet(1);
}

// ---------------------------------------------------------------- map layers
const PLATE = V === 's' ? 70 : 0;    // land plate thickness (km): a constant, never data
const KMPM = 70;                      // spike height: 70 km per million people (same as the videos)
var allLand = { type: 'FeatureCollection', features: [...countries.features, ...provinces.features] };
// Lambert Conformal Conic (Statistics Canada, EPSG:3347) → km, for the graticule. Same maths as pipeline/build_explorer_data.py.
const LCC = (() => { const a = 6378137, f = 1 / 298.257222101, e = Math.sqrt(2 * f - f * f), rad = Math.PI / 180;
  const [p1, p2, p0, l0] = [49, 77, 63.390675, -91.86666666666666].map(x => x * rad);
  const m = p => Math.cos(p) / Math.sqrt(1 - (e * Math.sin(p)) ** 2), t = p => Math.tan(Math.PI / 4 - p / 2) / ((1 - e * Math.sin(p)) / (1 + e * Math.sin(p))) ** (e / 2);
  const n = (Math.log(m(p1)) - Math.log(m(p2))) / (Math.log(t(p1)) - Math.log(t(p2))), F = m(p1) / (n * t(p1) ** n), r = p => a * F * t(p) ** n;
  return (lon, lat) => { const th = n * (lon * rad - l0); return [(6200000 + r(lat * rad) * Math.sin(th)) / 1000, (3000000 + r(p0) - r(lat * rad) * Math.cos(th)) / 1000]; }; })();
const GRAT = [];
for (let lat = 40; lat <= 85; lat += 5) { const path = []; for (let lon = -150; lon <= -40; lon += 1) path.push(LCC(lon, lat)); GRAT.push({ path, major: lat % 10 === 0, lab: lat % 10 === 0 ? `${lat}°N` : '', at: LCC(-146, lat) }); }
for (let lon = -140; lon <= -50; lon += 10) { const path = []; for (let lat = 40; lat <= 85; lat += 0.5) path.push(LCC(lon, lat)); GRAT.push({ path, major: true, lab: lon % 40 === 20 ? `${-lon}°W` : '', at: LCC(lon, 81) }); }
function seaLayers() {
  if (V === 's') return [];
  // Survey plate: graticule plus water-lining (thin lines echoing the coast, as on engraved atlases). Neither carries data.
  const ln = C('grat'), sea = C('ocean');
  const water = [[26, ln], [25, sea], [16, ln], [15, sea], [8, ln], [7, sea]].map(([w, c], i) => new GeoJsonLayer({ id: 'wl' + i, data: allLand, coordinateSystem: CART, filled: false, stroked: true,
    getLineColor: [...c, i % 2 ? 255 : 210], lineWidthUnits: 'pixels', getLineWidth: w, lineJointRounded: true, parameters: { depthTest: false } }));
  return [new PathLayer({ id: 'grat', data: GRAT, coordinateSystem: CART, getPath: d => d.path, getColor: d => [...ln, d.major ? 200 : 110], widthUnits: 'pixels', getWidth: d => d.major ? 1 : 0.7, parameters: { depthTest: false } }),
    ...water,
    new TextLayer({ id: 'grat-lab', data: GRAT.filter(d => d.lab), coordinateSystem: CART, getPosition: d => [...d.at, 0], getText: d => d.lab, getSize: 11, fontFamily: UI_FONT, fontWeight: 500,
      getColor: [...C('ink-3'), 230], characterSet: 'auto', fontSettings: { sdf: true, fontSize: 48, buffer: 6 }, outlineWidth: 4, outlineColor: [...sea, 255], parameters: { depthTest: false } })];
}
const neighbour = new GeoJsonLayer({ id: 'nb', data: countries, coordinateSystem: CART, filled: true, stroked: true, getFillColor: C('neighbour'),
  getLineColor: [...C('boundary'), 70], lineWidthUnits: 'pixels', getLineWidth: 0.8, parameters: { depthTest: false } });
// Shaded relief: physical-geography context only (Natural Earth SR 1:50m, public domain). It never encodes the statistic,
// sits under labels, marks and boundaries, and is fainter on layers where the land itself is coloured by data.
const RELIEF = { src: window.__DATA?.['../data/relief/relief_canada_3km.png'] || `${BASE}/data/relief/relief_canada_3km.png`, b: [3660, 630, 9040, 5270] };
if (TX === 'relief') { const im = new Image(); im.onload = () => { RELIEF.img = im; try { theDeck.setProps({ layers: layers() }); } catch (e) { /* deck not ready; first update() will include it */ } }; im.src = RELIEF.src; }
function reliefLayer(m, z) { const [l, b, r, t] = RELIEF.b, zz = z + 0.2, dataFill = m.kind === 'fill' || m.kind === 'party' || !!m.colorBy;
  return new deck.BitmapLayer({ id: 'relief', image: RELIEF.img, coordinateSystem: CART, bounds: [[l, b, zz], [l, t, zz], [r, t, zz], [r, b, zz]],
    opacity: (m.kind === 'spike' || m.kind === 'arcs' ? 0.36 : dataFill ? 0.16 : 0.5) * (LIGHT ? 1 : 0.8), parameters: { depthTest: false }, pickable: false }); }
// "No published value" is stippled on the map exactly as in the legend swatch, so it can't be mistaken for a low value.
// Grid points every 70 km inside each province/territory, computed once (even-odd point-in-polygon).
const STIPPLE = {};
function stippleFor(f) {
  const k = f.properties.abbr; if (STIPPLE[k]) return STIPPLE[k];
  const polys = f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates, out = [];
  const inside = (x, y, poly) => { let c = false; for (const r of poly) for (let a = 0, b = r.length - 1; a < r.length; b = a++) { const [xa, ya] = r[a], [xb, yb] = r[b];
    if ((ya > y) !== (yb > y) && x < (xb - xa) * (y - ya) / (yb - ya) + xa) c = !c; } return c; };
  for (const poly of polys) { let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (const [x, y] of poly[0]) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
    for (let y = Math.ceil(y0 / 70) * 70, row = 0; y <= y1; y += 70, row++) for (let x = Math.ceil(x0 / 70) * 70 + (row % 2) * 35; x <= x1; x += 70) if (inside(x, y, poly)) out.push([x, y]); }
  return (STIPPLE[k] = out);
}
function hatchLayer(fs, split, z) {
  return new ScatterplotLayer({ id: 'nodata-stipple', data: fs.flatMap(stippleFor), coordinateSystem: CART, getPosition: q => [q[0], q[1], z + 0.4], radiusUnits: 'pixels', getRadius: 1.1,
    getFillColor: [...C('ink-3'), 150], parameters: { depthTest: false }, updateTriggers: { getFillColor: [state.m] } });
}
const liftZ = (fc, z) => ({ ...fc, features: fc.features.map(f => ({ ...f, geometry: { ...f.geometry, coordinates: (function c(x) { return typeof x[0] === 'number' ? [x[0], x[1], z] : x.map(c); })(f.geometry.coordinates) } })) });
const lakeLayer = new GeoJsonLayer({ id: 'lakes', data: liftZ(lakes, PLATE + 0.5), coordinateSystem: CART, filled: true, stroked: true, getFillColor: C('ocean'), getLineColor: [...C('coast'), 90],
  lineWidthUnits: 'pixels', getLineWidth: 0.6, parameters: { depthTest: false } });

// ---------------------------------------------------------------- Whiteout / Blue hour: living context (decoration only; no statistic)
// The sea is small stepped cubes with ripples spreading from every coast; neighbours (USA, Greenland ...) carry relief in their
// own grey/slate shade so they read as context; the lens shows the land as a relief wireframe; five easter-egg sprites
// stay off unless ?eggs is in the link. None of it is pickable, none of it moves or recolours a mark that carries data, and it all stops for
// prefers-reduced-motion. Built by pipeline/build_context_layers.py from the map's own outlines and Natural Earth relief.
const AMB = { on: ROUTE && !Q.has('nosea'), t: 0, tick: 0, ids: new Set(['sea-cubes', 'eggs']),   // eggs only with ?eggs
  still: (() => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } })() };
const b64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
const NB_RELIEF = { src: window.__DATA?.['../data/relief/relief_neighbours_8km.png'] || `${BASE}/data/relief/relief_neighbours_8km.png`, b: [1500, -900, 11000, 7500] };   // bounds: web/data/relief/relief.json → neighbours
let LAST_L = null;
function ambientRefresh() { if (!LAST_L) return; try { theDeck.setProps({ layers: LAST_L = LAST_L.map(l => AMB.ids.has(l.id) ? (l.id === 'sea-cubes' ? seaLayer() : eggLayer()) || l : l) }); } catch (e) { /* deck not ready */ } }
function ambientRebuild() { try { theDeck.setProps({ layers: layers() }); } catch (e) { /* deck not ready; the first update() includes it */ } }
if (AMB.on) {
  J('../data/explorer/sea_cells.json').then(g => { const codes = b64(g.data), cells = [];
    // one texel per cell: R = code (0 Canada, 1 neighbour, 2+ sea distance), G = fade towards the grid edge. The cubes, ripples
    // and stepping are drawn per pixel on the GPU (SeaExtension), so the sea costs one textured quad, not 70,000 columns.
    const cv = document.createElement('canvas'); cv.width = g.nx; cv.height = g.ny; const cx = cv.getContext('2d'), img = cx.createImageData(g.nx, g.ny);
    for (let j = 0; j < g.ny; j++) for (let i = 0; i < g.nx; i++) { const k = j * g.nx + i, e = Math.min(1, Math.min(i, g.nx - 1 - i, j, g.ny - 1 - j) / 30) ** 1.5;
      img.data.set([codes[k], Math.round(e * 255), 0, 255], k * 4); }
    cx.putImageData(img, 0, 0);
    AMB.sea = { cv, nx: g.nx, ny: g.ny, b: [g.x0_km, g.y1_km - g.ny * g.cell_km, g.x0_km + g.nx * g.cell_km, g.y1_km] }; ambientRebuild(); }).catch(e => console.warn('sea', e));
  const im = new Image(); im.onload = () => { NB_RELIEF.img = im; ambientRebuild(); }; im.src = NB_RELIEF.src;
  if (!AMB.still && !STUDIO) { const t0 = performance.now();
    setInterval(() => { if (document.hidden || !LAST_L || document.body.classList.contains('home-on') || ['nb', 'cl', 'mn', 'wa', 'rc', 'ev', 'mv', 'fi', 'hu', 'co', 'po', 'dr', 'mi', 'pw', 'ab'].some(k => { const e = document.getElementById(k); return e && !e.hidden; })) return; AMB.t = (performance.now() - t0) / 1000; AMB.tick++; ambientRefresh(); }, 320); }
}
class SeaExtension extends deck.LayerExtension {
  getShaders() { return { modules: [{ name: 'sea', fs: 'layout(std140) uniform seaUniforms {\n  vec4 t;\n  vec4 dims;\n  vec4 c1;\n  vec4 c2;\n  vec4 c3;\n  vec4 c4;\n  vec4 side;\n} sea;\n',
      uniformTypes: { t: 'vec4<f32>', dims: 'vec4<f32>', c1: 'vec4<f32>', c2: 'vec4<f32>', c3: 'vec4<f32>', c4: 'vec4<f32>', side: 'vec4<f32>' } }],
    inject: { 'fs:DECKGL_FILTER_COLOR': `
      float code = floor(color.r * 255.0 + 0.5); float fade = color.g;
      if (code < 1.5) discard;
      vec2 gc = geometry.uv * sea.dims.xy; vec2 ci = floor(gc); vec2 f = fract(gc);
      float d = code - 2.0, i = ci.x, j = ci.y, t = sea.t.x;
      float w = 1.2 * sin(d * 1.15 - t * 1.1) * exp(-d / 9.0) + 0.36 * sin(i * 0.21 + j * 0.09 + t * 0.32) + 0.2 * sin(-i * 0.07 + j * 0.31 - t * 0.23);
      float lv = clamp(floor((w + 1.6) / 3.2 * 4.0), 0.0, 3.0);
      vec3 top = lv < 0.5 ? sea.c1.rgb : lv < 1.5 ? sea.c2.rgb : lv < 2.5 ? sea.c3.rgb : sea.c4.rgb;
      float fy = sea.dims.z > 0.5 ? 1.0 - f.y : f.y;                     // 0 at the cell's south edge
      vec2 px = fwidth(gc);                                                // one screen pixel, in cells
      float show = 1.0 - smoothstep(0.34, 0.6, max(px.x, px.y));          // cube detail fades out when cells get tiny (no moiré)
      float g = max(0.11, px.x), sideH = 0.14 + lv * 0.07;
      float gapX = smoothstep(1.0 - g - px.x, 1.0 - g, f.x), gapY = smoothstep(1.0 - g * 0.7 - px.y, 1.0 - g * 0.7, fy);
      float side = 1.0 - smoothstep(sideH - px.y, sideH + px.y, fy);
      vec3 rgb = mix(top, sea.side.rgb, side * show);
      rgb = mix(rgb, mix(sea.side.rgb, top, 0.2), max(gapX, gapY) * show);
      color = vec4(rgb, fade);` } }; }
  draw() { this.setShaderModuleProps({ sea: this.props.seaU }); }
}
SeaExtension.defaultProps = { seaU: {} }; SeaExtension.extensionName = 'SeaExtension';
const SEA_EXT = [new SeaExtension()];
function seaLayer() { const S = AMB.sea; if (!S) return null; const v = n => [...C(n).map(x => x / 255), 1];
  const [l, b, r, t] = S.b;
  return new deck.BitmapLayer({ id: 'sea-cubes', image: S.cv, coordinateSystem: CART, bounds: [[l, b, -0.5], [l, t, -0.5], [r, t, -0.5], [r, b, -0.5]], pickable: false,
    textureParameters: { minFilter: 'nearest', magFilter: 'nearest', mipmapFilter: undefined }, parameters: { depthTest: false },
    extensions: SEA_EXT, seaU: { t: [AMB.t, 0, 0, 0], dims: [S.nx, S.ny, SEA_FLIP, 0], c1: v('vox-1'), c2: v('vox-2'), c3: v('vox-3'), c4: v('vox-4'), side: v('vox-side') } }); }
const SEA_FLIP = 1;   // texture rows run north → south while uv.y runs south → north
function nbReliefLayer() { if (!NB_RELIEF.img) return null; const [l, b, r, t] = NB_RELIEF.b;
  return new deck.BitmapLayer({ id: 'nb-relief', image: NB_RELIEF.img, coordinateSystem: CART, bounds: [[l, b, 0.3], [l, t, 0.3], [r, t, 0.3], [r, b, 0.3]],
    opacity: LIGHT ? 0.6 : 0.72, parameters: { depthTest: false }, pickable: false }); }
// lens: the land as a relief wireframe (the hillshade's light and dark as a gentle bump, not elevation)
const WIRE = { lines: null, loading: false };
function wireLayer() {
  if (!AMB.on || !state.lens) return null;
  if (!WIRE.lines) { if (!WIRE.loading) { WIRE.loading = true; J('../data/explorer/lens_wire.json').then(w => { const a = new Int16Array(b64(w.xyz).buffer), out = []; let k = 0;
      for (const n of w.lens) { const p = []; for (let q = 0; q < n; q++, k += 3) p.push([a[k], a[k + 1], a[k + 2]]); out.push(p); } WIRE.lines = out; ambientRebuild(); }).catch(e => console.warn('wire', e)); } return null; }
  return new PathLayer({ id: 'lens-wire', data: WIRE.lines, coordinateSystem: CART, getPath: d => d.map(p => [p[0], p[1], PLATE + 2 + p[2] * 0.22]), getColor: [...C('wire'), LIGHT ? 120 : 140],
    widthUnits: 'pixels', getWidth: 1, pickable: false, extensions: LENS_EXT, lensPx: lensPx(), parameters: { depthTest: false } }); }
// easter eggs: fine pixel sprites (1 px ink outline so they read when small), drawn once into an atlas
const EGG_ART = {
  bear: ["                     WW  WW     ", "                    WWWWWWWW    ", "         WWWWWW     WWWWWWWWW   ", "      WWWWWWWWWWW  WWWWWWKWWWW  ", "     WWWWWWWWWWWWWWWWWWWWWWWWWW ", "    sWWWWWWWWWWWWWWWWWWWWWWWWWWK", "~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~", " ~  ~    ~   ~    ~   ~    ~  ~ "],
  sub: ["             KK                    ", "             K                     ", "           hhhhhh                  ", "          SSSSSSSS                 ", "          SSRSSSSS                 ", "    hhhhhhhhhhhhhhhhhhhhhhhhhh     ", "  SSSSSSSSSSSSSSSSSSSSSSSSSSSSSSS  ", "~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~", " ~  ~   ~    ~    ~   ~  ~   ~  ~  "],
  ufo: ["          CCCC          ", "        CCCCCCCC        ", "       CCCCCCCCCC       ", "   hhhhhhhhhhhhhhhhhh   ", " MMMMMMMMMMMMMMMMMMMMMM ", "MMYMMMMYMMMMYMMMMYMMMMYM", " MMMMMMMMMMMMMMMMMMMMMM ", "      KKKKKKKKKKKK      "],
  ufobeam: ["          CCCC          ", "        CCCCCCCC        ", "       CCCCCCCCCC       ", "   hhhhhhhhhhhhhhhhhh   ", " MMMMMMMMMMMMMMMMMMMMMM ", "MMYMMMMYMMMMYMMMMYMMMMYM", " MMMMMMMMMMMMMMMMMMMMMM ", "      KKKKKKKKKKKK      ", "       bbbbbbbbbb       ", "      bbbbbbbbbbbb      ", "      bbbbbbbbbbbb      ", "     bbbbbbbbbbbbbb     ", "     bbbbbbbbbbbbbb     ", "    bbbbbbbbbbbbbbbb    ", "    bbbbbbbbbbbbbbbb    ", "   bbbWWKKWWWWWWbbbbb   ", "   bbbWWKKWWWWKKWWWWbb  ", "   bbbWWWWWWWKKWWWWPbb  ", "   bbbWWWWWWWWWWWbbbbb  ", "   bbbbKbbKbbKbbKbbbbb  "],
  narwhal: ["TTTTTTT                        ", "       TTT   NNNNNNNN      NN  ", "          NNNNNNNNNNNNN   NNN  ", "         NNKNNNNdNNNdNNNNNNN   ", "         NNNNNNNNNNNNNNNNNN    ", "~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~", "  ~   ~    ~   ~    ~    ~   ~ "],
  orca: ["     K                     K    ", "     KK                    KK   ", "    KKK                   KKK   ", "    KKKK                  KKKK  ", "   KKKKKK                KKKKK  ", "  KKKKKKKWW             KKKKKKWW", "~~~~~~~~~~~~~~       ~~~~~~~~~~~~", " ~   ~    ~  ~        ~   ~   ~ "],
};
const EGG_PAL = LIGHT ? { W: '#FFFFFF', s: '#DCE4EE', O: '#22314F', h: '#5A6B88', P: '#F2A7B8', d: '#5E6E86', K: '#0B1A3D', S: '#3B4A63', R: '#E0283A', N: '#A8B6C8', T: '#F1E7C8', w: '#A9BCD3', C: '#BFD3FF', M: '#55647B', Y: '#1E3CFF', b: 'rgba(30,60,255,.14)' }
  : { W: '#F2F8FF', s: '#C9D9EC', O: '#030A1A', h: '#8A9CBB', P: '#F2A7B8', d: '#5E7090', K: '#020814', S: '#5D6F8E', R: '#FF4A5C', N: '#A9BAD4', T: '#F1E7C8', w: '#4E78B8', C: '#BDEBFF', M: '#C9D6EA', Y: '#BDEBFF', b: 'rgba(189,235,255,.17)' };
const EGGS_ON = AMB.on && Q.has('eggs');   // off by default (Tyson, 2026-11-17); kept for a possible opt-in 'find the polar bears' game
const EGG_ATLAS = (() => { if (!EGGS_ON) return null; const SC = 4, PAD = 2, map = {}; let x = 0, H = 0;
  const arts = Object.entries(EGG_ART).flatMap(([k, rows]) => [[k, rows, false], [k + '-l', rows, true]]);
  for (const [, rows] of arts) { x += (Math.max(...rows.map(r => r.length)) + 2 * PAD) * SC; H = Math.max(H, (rows.length + 2 * PAD) * SC); }
  const cv = document.createElement('canvas'); cv.width = x; cv.height = H; const g = cv.getContext('2d'); x = 0;
  for (const [k, rows0, flip] of arts) { const n = Math.max(...rows0.map(r => r.length)), rows = rows0.map(r => { r = r.padEnd(n); return flip ? [...r].reverse().join('') : r; });
    const w = (n + 2 * PAD) * SC, h = (rows.length + 2 * PAD) * SC, solid = (i, j) => j >= 0 && j < rows.length && i >= 0 && i < n && !' ~b'.includes(rows[j][i]);
    const px = (i, j, c) => { g.fillStyle = c; g.fillRect(x + (i + PAD) * SC, (j + PAD) * SC, SC, SC); };
    for (let j = 0; j < rows.length; j++) for (let i = 0; i < n; i++) { const ch = rows[j][i]; if (ch === '~') px(i, j, EGG_PAL.w); if (ch === 'b') px(i, j, EGG_PAL.b); }
    for (let j = -1; j <= rows.length; j++) for (let i = -1; i <= n; i++) if (!solid(i, j) && [[-1, 0], [1, 0], [0, -1], [0, 1], [-1, -1], [1, 1], [-1, 1], [1, -1]].some(([a, b]) => solid(i + a, j + b))) px(i, j, EGG_PAL.O);
    for (let j = 0; j < rows.length; j++) for (let i = 0; i < n; i++) if (solid(i, j)) px(i, j, EGG_PAL[rows[j][i]]);
    map[k] = { x, y: 0, width: w, height: h, anchorY: h * 0.7 }; x += w; }
  return { url: cv.toDataURL(), map }; })();
const EGG_AT = { bear: LCC(-78.6, 66.6), subA: LCC(-152, 71.7), subB: LCC(-133, 70.3), ufo: LCC(-94, 46.6), narwhal: LCC(-66, 73.6), orcaA: LCC(-128.6, 49.4), orcaB: LCC(-131.5, 52.6) };
function eggState(t) {
  const out = [], lerp = (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k], pp = (p, q) => (t % p) / p, tri = k => k < .5 ? k * 2 : 2 - k * 2;
  { const a = pp(240) * 2 * Math.PI, c = EGG_AT.bear; out.push({ icon: Math.cos(a) > 0 ? 'bear-l' : 'bear', p: [c[0] + Math.sin(a) * 45, c[1] + Math.cos(a) * 30], a: 255, n: 32 }); }   // laps of Foxe Basin, at the top of Hudson Bay (the bay itself sits under Ontario's label)
  { const k = pp(220), e = tri(k), surf = (k % .5) / .5; out.push({ icon: k < .5 ? 'sub-l' : 'sub', p: lerp(EGG_AT.subB, EGG_AT.subA, e), a: Math.round(255 * Math.min(1, Math.max(0.0, Math.abs(Math.sin(surf * Math.PI)) * 1.6))), n: 36 }); }   // Beaufort shelf, dives at each end
  { const k = pp(42), c = EGG_AT.ufo, bob = Math.sin(t * 1.3) * 10, beam = k > .55 && k < .78, away = k > .78 ? (k - .78) / .22 : 0;
    out.push({ icon: beam ? 'ufobeam' : 'ufo', p: [c[0] + away * 600, c[1] + away * 200], z: 90 + bob + away * 400, a: Math.round(255 * (1 - away)), n: beam ? 24 : 24, top: beam }); }   // hovers, beams up a cow, leaves
  { const k = pp(50); const a = k < .35 ? Math.sin(k / .35 * Math.PI) : 0; if (a > 0.02) { const c = EGG_AT.narwhal, s = Math.floor(t / 50) % 4; out.push({ icon: s % 2 ? 'narwhal-l' : 'narwhal', p: [c[0] + [0, 120, -90, 60][s], c[1] + [0, -60, 50, 90][s]], a: Math.round(255 * Math.min(1, a * 1.5)), n: 31 }); } }   // surfaces now and then
  { const k = pp(170), e = tri(k); out.push({ icon: k < .5 ? 'orca' : 'orca-l', p: lerp(EGG_AT.orcaA, EGG_AT.orcaB, e), a: 255, n: 32 }); }   // two fins off Vancouver Island
  return out; }
function eggLayer() { if (!EGG_ATLAS) return null; const PX = isPhone() ? 1.5 : 2.2;
  return new deck.IconLayer({ id: 'eggs', data: eggState(AMB.t), coordinateSystem: CART, iconAtlas: EGG_ATLAS.url, iconMapping: EGG_ATLAS.map, getIcon: d => d.icon, pickable: false,
    getPosition: d => [d.p[0], d.p[1], d.z ?? 14], sizeUnits: 'pixels', getSize: d => EGG_ATLAS.map[d.icon].height / 4 * PX, getColor: d => [255, 255, 255, d.a],
    textureParameters: { minFilter: 'nearest', magFilter: 'nearest' }, alphaCutoff: 0.01, parameters: { depthTest: false }, updateTriggers: { getSize: [PX] } }); }

function layers() { const L = layers0(); LAST_L = L; return STUDIO ? L.map(l => l.clone({ transitions: {} })) : L; }   // studio frames are exact: no time-based tweens
// Timelapse motion: TW = { ya, yb, k } places the playhead between two published years. Only mark geometry and colour
// glide between the two published values; every printed number is the published value for the year on screen.
let TW = null;
const tweenOf = (fn, g, cur) => { if (!TW || typeof cur !== 'number') return cur; const a = fn(g, TW.ya), b = fn(g, TW.yb); return typeof a === 'number' && typeof b === 'number' ? a + (b - a) * TW.k : cur; };
// Then/now wipe: the left of the divider shows the first published year, the right the year on the timeline.
// Both sides are the published values; nothing is blended.
const thenYear = m => m.only ? m.only[0] : m.years[0];
function wipeLayers(m, z) {
  if (!state.wipe || m.kind !== 'fill') return [];
  const y0 = thenYear(m), split = m.split(y0), feats = split ? featsSplit : featsCombined, val = Object.fromEntries(geosFor(split).map(g => [g, m.value(g, y0)])), dimC = C('land-dim');
  const x = state.wipe.x;
  return [new GeoJsonLayer({ id: 'land-then-' + Math.round(x), data: feats, coordinateSystem: CART, filled: true, stroked: true, extruded: false, pickable: false,
      getFillColor: f => { const v = val[f.properties.abbr]; return v == null ? dimC : m.color(v); }, getLineColor: C('boundary'), lineWidthUnits: 'pixels', getLineWidth: 1,
      extensions: [new ClipExtension()], clipBounds: [-1e9, -1e9, x, 1e9], clipByInstance: false, parameters: { depthTest: false },
      updateTriggers: { getFillColor: [state.m, y0] } })];
}
// ---- lens layers: the same published values, for another year, drawn only inside the lens
const lensYears = m => m.only ? [...m.only] : Array.from({ length: m.years[1] - m.years[0] + 1 }, (_, i) => m.years[0] + i);
function lensPx() { const cv = theDeck?.getCanvas?.(); if (!cv || !state.lens) return [0, 0, 0, 0]; const k = cv.width / (cv.clientWidth || 1);
  return [state.lens.sx * k, (cv.clientHeight - state.lens.sy) * k, state.lens.r * k, 0]; }
function lensFill(m, z) {
  if (!state.lens || m.kind !== 'fill') return [];
  const y0 = state.lens.y, split = m.split(y0), feats = split ? featsSplit : featsCombined, dimC = C('land-dim');
  const val = Object.fromEntries(geosFor(split).map(g => [g, m.value(g, y0)]));
  return [new GeoJsonLayer({ id: 'lens-fill', data: feats, coordinateSystem: CART, filled: true, stroked: true, extruded: false, pickable: false,
    getFillColor: f => { const v = val[f.properties.abbr]; return v == null ? dimC : m.color(v); }, getLineColor: C('boundary'), lineWidthUnits: 'pixels', getLineWidth: 1,
    extensions: LENS_EXT, lensPx: lensPx(), parameters: { depthTest: false }, updateTriggers: { getFillColor: [state.m, y0] } })];
}
function lensSpikes(m, z, R0) {
  if (!state.lens || m.kind !== 'spike') return [];
  const y0 = state.lens.y, geos = geosFor(m.split(y0));
  const h0 = g => ((m.height ? m.height(g, y0) : m.value(g, y0)) || 0) / 1e6 * KMPM;
  const pts = geos.filter(g => anchor[g]).map(g => ({ k: g, p: anchor[g] }));
  return [new ColumnLayer({ id: 'lens-spikes', data: pts, coordinateSystem: CART, diskResolution: ROUTE ? 12 : 32, radius: R0 * 1.9, extruded: true, pickable: false,
    ...(ROUTE ? { filled: false, wireframe: true, getLineColor: [...C('wire'), 235] } : {}),   // Whiteout / Blue hour: the other year as a wire cage
    getPosition: d => [d.p[0], d.p[1], z], getElevation: d => h0(d.k), getFillColor: [...C('accent'), 150], material: { ambient: 0.9, diffuse: 0.3, shininess: 0, specularColor: [0, 0, 0] },
    extensions: LENS_EXT, lensPx: lensPx(), updateTriggers: { getElevation: [state.m, y0] } })];
}
function layers0() {
  const m = M[state.m], y = state.y, split = m.split(y);
  const feats = split ? featsSplit : featsCombined, geos = geosFor(split);
  const val = Object.fromEntries(geos.map(g => [g, m.value(g, y)]));
  const valG = TW ? Object.fromEntries(geos.map(g => [g, tweenOf(m.value, g, val[g])])) : val, twKey = TW ? `${TW.ya}:${TW.k.toFixed(4)}` : '';
  const sel = state.p && (geos.includes(state.p) ? state.p : (state.p === 'NT' || state.p === 'NU') && !split ? 'NT+NU' : state.p);
  const landC = C('land'), dimC = C('land-dim');
  const fillColor = f => {
    const g = f.properties.abbr, v = val[g];
    if (m.kind === 'fill') return v == null ? dimC : m.color(valG[g]);   // no data: the dimmed plate, named in the legend
    if (m.kind === 'party') return v ? (v[0] === 'TIE' ? NEU : lerpC(partyCol(v[0]), C('ocean'), 0.18)) : landC;
    if (m.kind === 'arcs') return state.p && g !== sel ? dimC : landC;
    return landC;
  };
  const z = PLATE;
  const L = [...seaLayers(), ...(AMB.on ? [seaLayer()].filter(Boolean) : []), neighbour, ...(AMB.on ? [nbReliefLayer()].filter(Boolean) : []),
    new GeoJsonLayer({ id: 'land', data: feats, coordinateSystem: CART, filled: true, stroked: !PLATE, extruded: !!PLATE, pickable: true,
      getElevation: z, getFillColor: fillColor, getLineColor: C('boundary'), lineWidthUnits: 'pixels', getLineWidth: 1,
      // TRUE_COL: lit top face = ambient 0.91 + diffuse 0.285 × 0.6 × 0.527 ≈ 1.00, so a province matches its legend swatch
      material: TRUE_COL ? { ambient: 0.91, diffuse: 0.285, shininess: 0, specularColor: [0, 0, 0] } : V === 's' ? { ambient: 0.5, diffuse: 0.75, shininess: 12, specularColor: [40, 34, 28] } : { ambient: 1, diffuse: 0.15, shininess: 0, specularColor: [0, 0, 0] },
      updateTriggers: { getFillColor: [state.m, y, state.p, twKey] }, transitions: { getFillColor: 450 } }),
    ...(TX === 'relief' && RELIEF.img ? [reliefLayer(m, z)] : []),
    ...wipeLayers(m, z),
    ...lensFill(m, z),
    lakeLayer,
    ...(m.kind === 'fill' ? [hatchLayer(feats.filter(f => val[f.properties.abbr] == null), split, z)] : []),
    new PathLayer({ id: 'bounds', data: split ? OUT_SPLIT : OUT_COMB, coordinateSystem: CART, getPath: d => d.path.map(p => [p[0], p[1], z + 0.6]),
      getColor: [...C('boundary'), 200], widthUnits: 'pixels', getWidth: V === 's' ? 1 : 0.9, jointRounded: true, parameters: { depthTest: false } }),
    ...(AMB.on ? [wireLayer(), STUDIO ? null : eggLayer()].filter(Boolean) : []),
  ];
  if (sel) { const sp = (split ? OUT_SPLIT : OUT_COMB).filter(d => d.abbr === sel);
    L.push(new PathLayer({ id: 'sel-halo', data: sp, coordinateSystem: CART, getPath: d => d.path.map(p => [p[0], p[1], z + 0.8]), getColor: [...C('halo'), 230], widthUnits: 'pixels', getWidth: 6, jointRounded: true, parameters: { depthTest: false } }),
      new PathLayer({ id: 'sel', data: sp, coordinateSystem: CART, getPath: d => d.path.map(p => [p[0], p[1], z + 1]), getColor: C('select'), widthUnits: 'pixels', getWidth: 2.6, jointRounded: true, parameters: { depthTest: false } })); }
  // the callout's province gets an accent edge, so the number reads as belonging to that shape (2026-12-05)
  { const cgo = ROUTE && !sel && !STUDIO ? calloutTarget()?.g : null;
    if (cgo) L.push(new PathLayer({ id: 'callout-edge', data: (split ? OUT_SPLIT : OUT_COMB).filter(d => d.abbr === cgo), coordinateSystem: CART, getPath: d => d.path.map(p => [p[0], p[1], z + 0.9]),
      getColor: [...C('accent'), 235], widthUnits: 'pixels', getWidth: 2, jointRounded: true, parameters: { depthTest: false }, updateTriggers: { data: [cgo] } })); }
  const pts = geos.map(g => ({ k: g, p: anchor[g] }));
  if (m.kind === 'spike') {
    const h = g => ((m.height ? tweenOf(m.height, g, m.height(g, y)) : valG[g]) || 0) / 1e6 * KMPM;
    const col = d => m.colorBy ? (m.color(m.colorBy(d.k, y)) || NEU) : C('spike');
    const R0 = V === 's' ? 40 : 24;
    // base ring: marks where the column stands (inside the province, not at a city) without smudging small neighbours
    L.push(new ColumnLayer({ id: 'foot', data: pts, coordinateSystem: CART, diskResolution: 40, radius: 85, extruded: false, getPosition: d => [d.p[0], d.p[1], z + 1.2],
        getFillColor: [...C('spike'), 22], stroked: true, getLineColor: [...C('spike'), 150], lineWidthUnits: 'pixels', getLineWidth: 1, parameters: { depthTest: false } }),
      new ColumnLayer({ id: 'spikes', data: pts, coordinateSystem: CART, diskResolution: 32, radius: R0, extruded: true, pickable: true,
        getPosition: d => [d.p[0], d.p[1], z], getElevation: d => h(d.k), getFillColor: col,
        // Whiteout / Blue hour: a lit side and a shaded side so each column reads as a solid, not a flat pill (2026-12-05)
        material: ROUTE ? { ambient: 0.84, diffuse: 0.8, shininess: 24, specularColor: [60, 60, 70] } : V === 's' ? { ambient: 1.0, diffuse: 0.25, shininess: 80, specularColor: [255, 230, 190] } : { ambient: 0.75, diffuse: 0.4, shininess: 0, specularColor: [0, 0, 0] },
        updateTriggers: { getElevation: [state.m, y, twKey], getFillColor: [state.m, y, twKey] }, transitions: { getElevation: 500, getFillColor: 400 } }));
    if (V === 's') L.push(new ColumnLayer({ id: 'cap', data: pts, coordinateSystem: CART, diskResolution: 32, radius: R0, extruded: false, getPosition: d => [d.p[0], d.p[1], z + h(d.k) + 0.5],
        getFillColor: [...lerpC(C('spike'), C('land'), 0.4), 255], /* lit top face so the top of each column is easy to find */ parameters: { depthTest: false }, updateTriggers: { getPosition: [state.m, y] }, transitions: { getPosition: 500 } }));
    L.push(...lensSpikes(m, z, R0));
    L.push(...labels(pts, d => [d.p[0], d.p[1], z + h(d.k)], val, m, sel));
  } else if (m.kind === 'points') {
    L.push(...cityLayers(m, y, z));
    L.push(...labels(pts, d => [d.p[0], d.p[1], z], {}, { ...m, fmt: () => '' }, sel, true));
  } else {
    if (m.kind === 'arcs') L.push(arcs(y, sel, z));
    L.push(...labels(pts, d => [d.p[0], d.p[1], z], val, m, sel));
  }
  L.push(...eventPins(y, z));
  return L;
}
function cityLayers(m, y, z) {
  const data = MAPPED.map(c => ({ ...c, v: m.cityValue(c, y) }));
  const sc = state.city, halo = [...C('halo'), 240], phone = isPhone() && !STUDIO;   // videos label every city that fits
  const shown = data.filter(d => d.v != null);
  const vmax = Math.max(1, ...shown.map(d => d.v));   // collision priority must stay within [-1000, 1000]
  const prio = d => d.name === sc ? 1000 : d.name === state.hoverCity ? 950 : (BIG.has(d.name) ? 500 : 0) + Math.round(d.v / vmax * 400);
  // Greedy screen-space label placement: highest priority first. Province abbreviations are obstacles too.
  // Each label tries its preferred side, then the other side; it must stay on screen. A label that fits nowhere is
  // dropped (the city stays in the list, search and tooltip). The selected city always gets a label; if it can only
  // sit on a province abbreviation, that abbreviation is hidden instead.
  let vp = null; try { vp = theDeck.getViewports()[0]; } catch (e) { /* deck not initialised yet */ }
  const placed = [], labelled = [], hit = (a, b) => !(a[2] < b[0] || a[0] > b[2] || a[3] < b[1] || a[1] > b[3]);
  const abbrBoxes = vp ? PROV.concat(['NT+NU']).filter(k => anchor[k]).map(k => { const at = CALLOUT[k] ? [...CALLOUT[k], PLATE + 2] : [...anchor[k], z];
    const [x, yy] = vp.project(at), w = (k.length * 8 + 6) / 2; return { k, box: [x - w, yy - 2 - 16, x + w, yy - 2 + 2] }; }) : [];
  state.hideAbbr = new Set();
  const W = phone ? mapEl.clientWidth : Math.min(mapEl.clientWidth, (document.getElementById('sheet')?.getBoundingClientRect().left || mapEl.clientWidth) - 8);
  for (const d of [...(phone ? shown.filter(d => d.name === sc || d.name === state.hoverCity) : shown)].sort((a, b) => prio(b) - prio(a))) {
    if (!vp) { if (d.name === sc) labelled.push(d); continue; }
    const [px, py] = vp.project([...d.xy, z + 2]), w = (d.name.replace('-Gatineau', '').length + m.fmt(d.v).length + 2) * (d.name === sc ? 8.2 : 7.1);
    const boxFor = left => [left ? px - 11 - w : px + 8, py - 9, left ? px - 8 : px + 11 + w, py + 9];
    const pref = LEFT.has(d.name), sides = [pref, !pref].filter(l => { const b = boxFor(l); return b[0] >= 4 && b[2] <= W - 4; });
    if (!sides.length) sides.push(px > W / 2);
    const clear = l => { const b = boxFor(l); return !placed.some(p => hit(b, p)) && !abbrBoxes.some(a => !state.hideAbbr.has(a.k) && hit(b, a.box)); };
    let side = sides.find(clear);
    if (side == null) { if (d.name !== sc) continue; side = sides.find(l => !placed.some(p => hit(boxFor(l), p))) ?? sides[0];
      abbrBoxes.filter(a => hit(boxFor(side), a.box)).forEach(a => state.hideAbbr.add(a.k)); }
    placed.push(boxFor(side)); labelled.push({ ...d, left: side });
  }
  state.cityLabelled = labelled.length;
  const common = { coordinateSystem: CART, parameters: { depthTest: false }, fontFamily: UI_FONT, characterSet: 'auto', fontSettings: { sdf: true, fontSize: 64, buffer: 10 }, outlineWidth: 5, outlineColor: halo };
  return [
    new ScatterplotLayer({ id: 'cities', data, coordinateSystem: CART, pickable: true, getPosition: d => [...d.xy, z + 2], radiusUnits: 'pixels',
      getRadius: d => d.name === sc ? 10 : 7.5, stroked: true, filled: true, lineWidthUnits: 'pixels', getLineWidth: d => d.name === sc ? 3 : 1.6,
      getFillColor: d => d.v == null ? [0, 0, 0, 0] : [...m.color(d.v), 255], getLineColor: d => d.name === sc ? C('select') : d.v == null ? [...C('ink-3'), 220] : [...C('ink-1'), LIGHT ? 235 : 150],
      parameters: { depthTest: false }, updateTriggers: { getFillColor: [state.m, y], getRadius: [sc], getLineColor: [sc, state.m, y], getLineWidth: [sc] } }),
    new TextLayer({ id: 'city-lab', data: labelled, ...common, getPosition: d => [...d.xy, z + 2], getText: d => `${d.name.replace('-Gatineau', '')}  ${m.fmt(d.v)}${OV[over(m, d.v)]}`,
      getSize: d => d.name === sc ? 14 : 12, fontWeight: 600, getColor: d => d.name === sc ? C('select') : C('ink-1'), getTextAnchor: d => d.left ? 'end' : 'start', getAlignmentBaseline: 'center', getPixelOffset: d => [d.left ? -11 : 11, 0],
      updateTriggers: { getText: [state.m, y], getColor: [sc], getSize: [sc], getTextAnchor: [view.zoom, sc], getPixelOffset: [view.zoom, sc] } }),
  ];
}
function labels(pts, pos, val, m, sel, abbrOnly = false) {
  const phone = isPhone(), halo = [...C('halo'), 240], tablet = phone && innerWidth >= 700;
  const at = d => CALLOUT[d.k] ? [...CALLOUT[d.k], PLATE + 2] : pos(d);
  const showVal = d => !abbrOnly && (!phone || tablet || d.k === sel || m.kind === 'spike');   // phones: values on the people layer and the selection; all sizes stagger or drop on collision
  const thenV = state.wipe && m.kind === 'fill' ? (() => { const y0 = thenYear(m); return Object.fromEntries(geosFor(m.split(y0)).map(g => [g, m.value(g, y0)])); })() : null;
  const valText = d => { const v = thenV && at(d)[0] < state.wipe.x ? thenV[d.k] : val[d.k]; if (m.kind === 'party') return v ? (v[0] === 'TIE' ? `Tied ${v[1]}–${v[1]}` : `${partyCode(v[0])} ${v[1]}`) : ''; return v == null ? '—' : m.fmt(v) + OV[over(m, v)]; };
  // Value labels that would touch (narrow provinces, long dollar values) are staggered down or up; if neither fits,
  // the value is dropped and the abbreviation stays (the value remains in the tooltip, panel and ranking).
  let vp = null; try { vp = theDeck.getViewports()[0]; } catch (e) { /* deck not initialised yet */ }
  const dy = {}, hideVal = new Set(), hit = (a, b) => !(a[2] < b[0] || a[0] > b[2] || a[3] < b[1] || a[1] > b[3]);
  // the province carrying the leader-line callout is named there in full, so its map label steps aside (one label per place)
  const cg = ROUTE && !abbrOnly ? calloutTarget()?.g : null;
  if (cg) pts = pts.filter(d => d.k !== cg);
  if (vp && !abbrOnly) { const placed = [];
    for (const d of pts.filter(showVal).sort((a, b) => (b.k === sel) - (a.k === sel) || (a.p[0] - b.p[0]))) { const t = valText(d); if (!t) continue;
      // one box per place: the value and the abbreviation above it (2026-12-05: abbreviations were not counted, so BC sat on YT)
      const [x, yy] = vp.project(at(d)), w = Math.max(t.length * (d.k === sel ? 10 : 8.4), d.k.length * 8) / 2 + 3, base = CALLOUT[d.k] ? 10 : (m.kind === 'spike' ? -10 : 0);
      const box = o => [x - w, yy + base + o - 23, x + w, yy + base + o + 8];
      const o = (m.kind === 'spike' ? [0, -20, 20] : [0, 20, -20]).find(o => !placed.some(q => hit(box(o), q)));
      if (o == null) { if (d.k !== sel) { hideVal.add(d.k); continue; } dy[d.k] = 0; } else dy[d.k] = o;
      placed.push(box(dy[d.k])); } }
  state.valHidden = hideVal.size;
  const common = { coordinateSystem: CART, parameters: { depthTest: false }, getPosition: at, fontFamily: UI_FONT, characterSet: 'auto',
    fontSettings: { sdf: true, fontSize: 64, buffer: 10 }, outlineWidth: 5, outlineColor: halo, transitions: { getPosition: 500 } };
  const off = (d, y) => CALLOUT[d.k] ? [0, y + 10 + (dy[d.k] || 0)] : [0, y - (m.kind === 'spike' ? 10 : 0) + (dy[d.k] || 0)];
  return [
    new LineLayer({ id: 'leaders', data: pts.filter(d => CALLOUT[d.k]), coordinateSystem: CART, parameters: { depthTest: false },
      getSourcePosition: pos, getTargetPosition: d => [...CALLOUT[d.k], PLATE + 2], getColor: [...C(ROUTE ? 'ink-2' : 'ink-3'), ROUTE ? 235 : 200], getWidth: ROUTE ? 1.3 : 1, widthUnits: 'pixels',
      updateTriggers: { getSourcePosition: [state.m, state.y] } }),
    new TextLayer({ id: 'abbr', data: abbrOnly && state.hideAbbr ? pts.filter(d => !state.hideAbbr.has(d.k)) : pts, ...common, getText: d => (d.k === 'NT+NU' ? 'NT + NU' : d.k) + (!abbrOnly && m.kind === 'fill' && (!showVal(d) || hideVal.has(d.k)) ? OV[over(m, val[d.k])] : ''),
      getSize: d => d.k === sel ? 13 : tablet ? 13 : phone ? 10.5 : 11.5, fontWeight: 600, getColor: d => d.k === sel ? C('select') : [...C(abbrOnly ? 'ink-3' : 'ink-2'), 255],
      getPixelOffset: d => off(d, showVal(d) && !hideVal.has(d.k) ? -16 : -2), updateTriggers: { getPosition: [state.m, state.y, TW && TW.k, TW && TW.ya], getColor: [sel], getSize: [sel, phone, tablet], getText: [state.m, state.y, hideVal.size, phone], getPixelOffset: [sel, phone, state.m, state.y, JSON.stringify(dy), hideVal.size] } }),
    new TextLayer({ id: 'val', data: pts.filter(d => showVal(d) && !hideVal.has(d.k)), ...common, getText: valText,
      getSize: d => d.k === sel ? 17 : 14.5, fontWeight: 600, getColor: C('ink-1'), getPixelOffset: d => off(d, 0),
      updateTriggers: { getPosition: [state.m, state.y, TW && TW.k, TW && TW.ya], getText: [state.m, state.y, state.wipe && Math.round(state.wipe.x)], getSize: [sel], getPixelOffset: [state.m, state.y, JSON.stringify(dy)] } }),
  ];
}
// One status vocabulary everywhere (list, panel, map legend): each state has its own marker and words.
const STAT = {
  ns: '<span class="st st-ns" title="This area was not in the survey that year"><i></i>not surveyed</span>',
  sup: '<span class="st st-sup" title="CMHC flag F: too unreliable to publish. Left blank, never estimated."><i>F</i>suppressed</span>',
  nm: '<span class="st st-nm" title="No position in the place file used for the map; listed and searchable here">not on map</span>',
  nd: '<span class="st st-nd"><i></i>no published value</span>' };
const FLOW_TOP = 12;
function flowStats(y) { const rows = (flows.data[String(y - 1)] || []).slice().sort((a, b) => b[2] - a[2]);
  const tot = rows.reduce((a, r) => a + r[2], 0), top = rows.slice(0, FLOW_TOP), topSum = top.reduce((a, r) => a + r[2], 0);
  return { rows, tot, top, share: tot ? topSum / tot : 0 }; }
function arcs(y, sel, z) {
  const rows = flows.data[String(y - 1)] || [];
  let data = rows.map(([o, d, v]) => ({ o, d, v }));
  data = sel ? data.filter(r => r.o === sel || r.d === sel) : data.sort((a, b) => b.v - a.v).slice(0, FLOW_TOP);
  const max = Math.max(1, ...data.map(r => r.v));
  const dim = lerpC(SEQ[1], C('ocean'), 0.2), bright = SEQ[4], out = DEC[2];
  return new ArcLayer({ id: 'arcs', data, coordinateSystem: CART, pickable: true, greatCircle: false,
    getSourcePosition: r => [...anchor[r.o], z], getTargetPosition: r => [...anchor[r.d], z], getHeight: 0.35, getTilt: 18, numSegments: 64, /* tilt bows A→B and B→A to opposite sides so the two directions never overprint */
    getWidth: r => (1.5 + (sel ? 14 : 11) * Math.sqrt(r.v / max)) * (innerWidth < 700 ? 0.6 : 1), widthUnits: 'pixels',   // same square-root scale on every screen; phones draw it 0.6× so arcs don't cover the map
    getSourceColor: r => [...(sel && r.o === sel ? out : dim), 190], getTargetColor: r => [...(sel && r.o === sel ? out : bright), 235],
    updateTriggers: { getWidth: [y, sel], getSourceColor: [sel], getTargetColor: [sel] } });
}
function eventPins(y, z) {
  const evs = STUDIO ? [] : events.filter(e => +e.date.slice(0, 4) === y && evKind(e) && evKind(e) !== 'elec');   // history pins need a tooltip, so they are left out of video
  return [new ScatterplotLayer({ id: 'pins', data: evs, coordinateSystem: CART, pickable: true, getPosition: e => [...e.xy, z + 3], radiusUnits: 'pixels', getRadius: 6,
    stroked: true, filled: true, getFillColor: C('accent'), getLineColor: [...C('ocean'), 255], lineWidthUnits: 'pixels', getLineWidth: 2.5, parameters: { depthTest: false } })];
}

// ---------------------------------------------------------------- layer menu (rail on desktop, sheet on phone)
const swatch = m => m.kind === 'spike' && !m.colorBy ? `background:${tok('spike')}` : m.kind === 'party' ? 'background:repeating-linear-gradient(90deg,var(--ink-3) 0 4px,transparent 4px 6px)'
  : m.kind === 'arcs' ? `background:linear-gradient(90deg,${cssc(SEQ[1])},${cssc(SEQ[4])})` : m.legend.kind === 'div' || m.legend.div ? `background:linear-gradient(90deg,${cssc(DEC[1])} 0 22%,${cssc(NEU)} 22% 30%,${cssc(SEQ[1])} 30%,${cssc(SEQ[4])})`
  : `background:linear-gradient(90deg,${cssc(SEQ[0])},${cssc(SEQ[4])})`;
const menuHTML = () => [...new Set(MEASURES.map(m => m.group))].map(g => `<div class="g"><div class="grp">${g}</div>${MEASURES.filter(m => m.group === g)
  .map(m => `<button class="opt" data-m="${m.id}">${m.label}<i class="sw" style="${swatch(m)}"></i></button>`).join('')}</div>`).join('');
// Starting questions: each opens real data, explains the measure, flags limits and suggests related layers. No conclusions.
const PATHS = [
  { id: 'grow', q: 'Where has the population grown or declined?', m: 'chg', y: YMAX,
    what: 'Percent change in population since July 1971 (since July 1991 for the Northwest Territories and Nunavut), from Statistics Canada estimates.',
    limits: 'Shows how much each place changed, not why. The latest year is preliminary.', rel: ['pop', 'rate', 'share', 'ipm', 'imm'] },
  { id: 'build', q: 'How do housing starts and household growth move over time?', m: 'starts', y: 2025,
    what: 'Homes started per 1,000 residents, by province. Select a province to see households added each year next to starts and completions.',
    limits: 'Starts are not finished homes; completions stop in 2022; demolitions are not subtracted. Comparing them is not a measure of shortage. No territorial data.', rel: ['hhg', 'comp', 'pop'] },
  { id: 'rent', q: 'How do rents and vacancy differ across measured cities?', m: 'rent', y: 2025,
    what: 'Average two-bedroom rent in purpose-built rental buildings for 33 metropolitan areas (CMHC, October survey). Use the list to find any city; compare two cities in the panel.',
    limits: 'Cities only — not provincial averages. Current dollars, not adjusted for inflation. Existing tenants included, so new leases are often higher.', rel: ['vac', 'rentrel', 'inc'] },
  { id: 'need', q: 'What does core housing need show in the census years?', m: 'chn', y: 2021,
    what: 'Share of people in households whose home is unaffordable, crowded or needs major repairs and who could not afford an acceptable local alternative.',
    limits: 'Two census snapshots (2016, 2021), not a trend. 2021 reflects 2020 incomes, which included temporary pandemic supports.', rel: ['inc', 'rentrel', 'rent'] },
  { id: 'move', q: 'Where did people move between provinces?', m: 'flow', y: 2023,
    what: 'Moves between provinces and territories, July to June. The national view shows the largest flows; choose a province to see every flow in and out.',
    limits: 'Estimates summed from quarters; people who move twice count twice.', rel: ['ipm', 'imm', 'chg'] },
];
function fitReading() { const L = document.getElementById('layers'), R = document.getElementById('reading'); if (!L || !R || isPhone()) return;
  const b = L.getBoundingClientRect().bottom; R.style.top = b > 0 ? Math.max(148, Math.round(b + 26)) + 'px' : ''; }
addEventListener('resize', () => fitReading());
// Sections: a handful of plain top-level tabs; each holds one or more layer groups shown as labelled rows.
const SECTIONS = [['People', ['Population', 'Where growth came from', 'Age and cities', 'Immigration and language']], ['Money', ['Government money']],
  ['Economy', ['Economy and jobs', 'Housing and cost of living']], ['Gaps', ['Gaps worth fixing']], ['Safety', ['Crime and safety']], ['Politics', ['Politics']]];
const SEC_OF = Object.fromEntries(SECTIONS.flatMap(([s, gs]) => gs.map(g => [g, s])));
for (const m of MEASURES) if (!SEC_OF[m.group]) { SECTIONS.push([m.group, [m.group]]); SEC_OF[m.group] = m.group; }
const GROUPS = ['Questions', ...SECTIONS.map(s => s[0])];
const TABNAME = g => g === 'Questions' ? T('Start here', 'Commencer ici') : window.LANG === 'fr' ? FR_SEC[g] || FR_GROUP[g] || g : g;
const GROUP_SHORT = { 'Where growth came from': 'Where growth came from', 'Housing and cost of living': 'Housing', 'Age and cities': 'Age & cities', 'Economy and jobs': 'Economy & jobs', 'Immigration and language': 'Immigration & language' };
function drawNav() { requestAnimationFrame(fitReading); const cur = state.navQ ? 'Questions' : SEC_OF[M[state.m].group];
  const tabs = `<div class="tabs">${GROUPS.map(g => `<button class="tab ${g === cur ? 'on' : ''}" data-g="${g}">${TABNAME(g)}</button>`).join('')}</div>`;
  if (cur === 'Questions') { document.getElementById('layers').innerHTML = tabs + `
    <div class="plates"><button class="opt qopt story ${state.story != null ? 'on' : ''}" data-story="0">The story: ${STORY.title}</button>${PATHS.map(p => `<button class="opt qopt ${state.q === p.id ? 'on' : ''}" data-q="${p.id}">${p.q}</button>`).join('')}</div>`; return; }
  const groups = SECTIONS.find(s => s[0] === cur)[1], g0 = M[state.m].group;
  document.getElementById('layers').innerHTML = tabs + (groups.length > 1 ? `<div class="subtabs">${groups.map(g => `<button class="sub ${g === g0 ? 'on' : ''}" data-sub="${g}">${window.LANG === 'fr' ? GNAME(g) : GROUP_SHORT[g] || g}</button>`).join('')}</div>` : '')
    + `<div class="plates">${MEASURES.filter(m => m.group === g0).map(m => `<button class="opt ${m.id === state.m ? 'on' : ''}" data-m="${m.id}">${m.label}</button>`).join('')}${cur === 'Money' ? '<button class="opt goworld" data-goworld="mn">Departments, grants and contracts →</button>' : cur === 'Safety' ? '<button class="opt goworld" data-goworld="wa">Drinking water advisories on reserves →</button>' : cur === 'Gaps' ? `<button class="opt goworld" data-goworld="rc">${T('Report card: how your province ranks →', 'Bulletin : le rang de votre province →')}</button><button class="opt goworld" data-goworld="wa">${T('Drinking water advisories on reserves →', 'Avis sur l’eau potable dans les réserves →')}</button>` : ''}</div>`; }
document.getElementById('layers').addEventListener('click', e => {
  if (e.target.closest('[data-story]')) { openStory(0); return; }
  if (e.target.closest('[data-home]')) { openHome(); return; }
  { const gw = e.target.closest('[data-goworld]'); if (gw) { window.SHELL?.go(gw.dataset.goworld); return; } }
  if (e.target.closest('[data-nbopen]')) { window.CITIES?.open(); return; }
  if (e.target.closest('[data-clopen]')) { window.CLIMATE?.open(); return; }
  const qb = e.target.closest('[data-q]'); if (qb) { openPath(qb.dataset.q); return; }
  const sb = e.target.closest('[data-sub]'); if (sb) { const m = MEASURES.find(x => x.group === sb.dataset.sub); state.navQ = false; state.m = m.id; state.y = clampYear(m, state.y); update(); return; }
  const t = e.target.closest('.tab'); if (!t) return;
  if (t.dataset.g === 'Questions') { state.navQ = true; drawNav(); return; }
  state.navQ = false; const gs = SECTIONS.find(s => s[0] === t.dataset.g)[1], m = MEASURES.find(x => gs.includes(x.group)); state.m = m.id; state.y = clampYear(m, state.y); update(); });
function openPath(id) { const p = PATHS.find(x => x.id === id); state.story = null; state.q = id; state.navQ = false; state.m = p.m; state.y = clampYear(M[p.m], p.y); state.p = null; state.city = null; state.cmp = null;
  document.getElementById('layer-sheet').classList.remove('open'); update(); }
function pathCard() {
  if (state.story != null) return storyCard();
  const p = PATHS.find(x => x.id === state.q);
  if (!p || (state.m !== p.m && !p.rel.includes(state.m))) { state.q = null; return ''; }
  return `<div class="pathcard"><div class="pq"><span>${p.q}</span><button class="x" data-closeq aria-label="Close question">×</button></div><p><b>What this shows.</b> ${p.what}</p><p><b>What it doesn't tell you.</b> ${p.limits}</p>
    <div class="prel">Related: ${p.rel.map(id => `<button class="chip ${id === state.m ? 'on' : ''}" data-m="${id}">${M[id].label}</button>`).join('')}${state.m !== p.m ? `<button class="chip" data-m="${p.m}">← ${M[p.m].label}</button>` : ''}</div></div>`;
}
document.getElementById('layer-sheet').innerHTML = `<div style="font:500 22px var(--font-display);margin:0 0 6px">Start with a question</div>` + PATHS.map(p => `<button class="opt qopt" data-q="${p.id}">${p.q}</button>`).join('') + `<div style="font:500 22px var(--font-display);margin:18px 0 6px">All layers</div>` + menuHTML();
for (const id of ['layers', 'layer-sheet']) document.getElementById(id).addEventListener('click', e => { if (e.target.closest('[data-q]')) { if (id === 'layer-sheet') openPath(e.target.closest('[data-q]').dataset.q); return; } const b = e.target.closest('.opt'); if (!b) return;
  state.m = b.dataset.m; state.y = clampYear(M[state.m], state.y); state.navQ = false; document.getElementById('layer-sheet').classList.remove('open'); update(); });
document.getElementById('layer-btn').onclick = () => document.getElementById('layer-sheet').classList.toggle('open');
// ---------------------------------------------------------------- timeline
const yr = document.getElementById('year'), myr = document.getElementById('myear');
const span = YMAX - YMIN;
const xPct = date => { const [y, m] = date.split('-').map(Number); return Math.max(0, Math.min(100, (y + (m - 1) / 12 - YMIN) / span * 100)); };
const ERAS = politics.ministries.filter(m => !m.end || m.end >= '1971-01-01').map(m => ({ ...m, a: xPct(m.start < '1971-01-01' ? '1971-01-01' : m.start), b: xPct(m.end || `${YMAX}-12-31`) }));
function drawEras() {
  const W = document.getElementById('tl-era').offsetWidth;
  document.getElementById('tl-era').innerHTML = ERAS.map((m, i) => { const px = (m.b - m.a) / 100 * W, name = m.pm.split(' ').at(-1);
    const label = px > name.length * 7 + 14 ? name : '';
    return `<span data-i="${i}" title="${m.pm} · ${partyShort(m.party)} · ${fmtDate(m.start)} to ${m.end ? fmtDate(m.end) : 'present'}" style="left:${m.a}%;width:${m.b - m.a}%">${label}</span>`; }).join('');
}
const YEAR_EV = {}; events.forEach(e => { const k = evKind(e); if (!k) return; const y = +e.date.slice(0, 4); (YEAR_EV[y] ||= []).push({ ...e, k }); });
document.getElementById('tl-ev').innerHTML = Object.entries(YEAR_EV).flatMap(([y, es]) => { const kinds = [...new Set(es.map(e => e.k))];
  return kinds.map((k, j) => `<i class="m-${k}" data-y="${y}" title="${es.filter(e => e.k === k).map(e => e.title).join(' · ')}" style="left:calc(${(y - YMIN) / span * 100}% + ${(j - (kinds.length - 1) / 2) * 11}px)"></i>`); }).join('');
document.getElementById('tl-ev').onclick = e => { const y = e.target.dataset.y; if (y) { state.y = clampYear(M[state.m], +y); stop(); update(); } };
document.getElementById('tl-ticks').innerHTML = [1971, 1980, 1990, 2000, 2010, 2020, YMAX].map(y => `<span style="left:${(y - YMIN) / span * 100}%">${y}</span>`).join('');
for (const r of [yr, myr]) { r.min = YMIN; r.max = YMAX; r.oninput = () => { state.y = clampYear(M[state.m], +r.value); stop(); update(); }; }
let timer = null;
const playBtns = [document.getElementById('play'), document.getElementById('mplay')];
const stop = () => { state.playing = false; clearTimeout(timer); playBtns.forEach(b => { b.textContent = '▶'; b.setAttribute('aria-label', 'Play'); }); };
const step = () => { const m = M[state.m]; if (state.y >= m.years[1]) { stop(); return; } state.y++; update(); timer = setTimeout(step, state.speed * 1000); };
const toggle = () => { if (state.playing) return stop(); const m = M[state.m]; if (state.y >= m.years[1]) state.y = m.years[0];
  state.playing = true; playBtns.forEach(b => { b.textContent = '❚❚'; b.setAttribute('aria-label', 'Pause'); }); update(); timer = setTimeout(step, state.speed * 1000); };
playBtns.forEach(b => b.onclick = toggle);
document.getElementById('tl-speed').addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; state.speed = +b.dataset.s;
  document.querySelectorAll('#tl-speed button').forEach(x => x.classList.toggle('on', x === b)); });

// ---------------------------------------------------------------- fly-through: one tap, a cinematic camera path
// West to east across the provinces, then the North, with a lower-third for each (the published value for the year on screen),
// then back to all of Canada. With a province selected, the camera circles that province instead. Any touch or Esc stops it.
const lower = document.createElement('div'); lower.id = 'fly-lower'; lower.hidden = true; mapEl.appendChild(lower);
let FLY = null;
const ease = t => t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
function camTo(v, ms) { view = { ...view, ...v, transitionDuration: ms, transitionEasing: ease, transitionInterpolator: new deck.LinearInterpolator(['target', 'zoom', 'rotationX', 'rotationOrbit']) }; theDeck.setProps({ viewState: view }); }
async function flyThrough() {
  if (FLY) { stopFly(); return; }
  const tok = FLY = {}, m = M[state.m], y = state.y, f = fitView(), wait = ms => new Promise(r => setTimeout(r, ms)), alive = () => FLY === tok;
  const small = new Set(['PE', 'NS', 'NB']), split = m.split(y);
  const order = state.p ? [state.p] : ['BC', 'AB', 'SK', 'MB', 'ON', 'QC', 'NB', 'NS', 'PE', 'NL', 'YT', split ? 'NT' : 'NT+NU', ...(split ? ['NU'] : [])];
  userMoved = true; document.body.classList.add('fly-on'); document.querySelector('[data-act=fly]')?.classList.add('on'); stop();
  const show = g => { const gg = (g === 'NT' || g === 'NU') && !split ? 'NT+NU' : g, v = m.kind === 'party' ? null : m.value(gg, y);
    lower.innerHTML = `<b>${NAMES[gg]}</b><span>${m.label} · ${m.when ? m.when(y) : y}</span>${v != null ? `<em>${m.fmt(v)}</em>` : ''}`; lower.hidden = false; lower.classList.remove('in'); void lower.offsetWidth; lower.classList.add('in'); };
  camTo({ rotationX: 30, zoom: f.zoom + 0.35, rotationOrbit: -8 }, 1400); await wait(1500);
  for (const [i, g] of order.entries()) { if (!alive()) return; const at = anchor[g === 'NT+NU' ? 'NT+NU' : g]; if (!at) continue;
    const z = f.zoom + (small.has(g) ? 2.3 : g === 'NU' || g === 'NT+NU' ? 0.9 : 1.35), orb = -14 + i * (28 / Math.max(1, order.length - 1));
    camTo({ target: [at[0], at[1], 0], zoom: z, rotationX: state.p ? 38 : 28, rotationOrbit: orb }, i === 0 ? 2200 : 1700); await wait(i === 0 ? 1600 : 1200); if (!alive()) return;
    show(g); await wait(state.p ? 900 : 1500);
    if (state.p) { camTo({ rotationOrbit: orb + 40, zoom: z + 0.3 }, 5200); await wait(5400); } }
  if (!alive()) return; lower.hidden = true; camTo({ ...f }, 2200); await wait(2300); stopFly(true);
}
function stopFly(done) { FLY = null; lower.hidden = true; document.body.classList.remove('fly-on'); document.querySelector('[data-act=fly]')?.classList.remove('on');
  if (!done) camTo({ ...fitView() }, 900); userMoved = false; }
addEventListener('pointerdown', e => { if (FLY && !e.target.closest('[data-act=fly]')) stopFly(); }, true);
addEventListener('keydown', e => { if (FLY && e.key === 'Escape') stopFly(); });

// ---------------------------------------------------------------- then / now wipe handle
const wipeEl = document.createElement('div'); wipeEl.id = 'wipe'; wipeEl.hidden = true; wipeEl.innerHTML = '<i></i><b class="wl"></b><b class="wr"></b><button aria-label="Move the divider">⇆</button>'; mapEl.appendChild(wipeEl);
function wipeAt(sx) { const vp = theDeck.getViewports()[0]; if (!vp) return; const r = mapEl.getBoundingClientRect(), sy = r.height * 0.5;
  const p = vp.unproject([sx, sy, 0]); state.wipe = { sx, x: p[0] }; wipeEl.style.left = sx + 'px'; paintWipe(); theDeck.setProps({ layers: layers() }); }
function paintWipe() { if (!state.wipe) { wipeEl.hidden = true; return; } const m = M[state.m]; wipeEl.hidden = m.kind !== 'fill';
  wipeEl.querySelector('.wl').textContent = whenShort(m, thenYear(m)); wipeEl.querySelector('.wr').textContent = whenShort(m, state.y); }
const whenShort = (m, y) => String(y);
function toggleWipe() { if (state.wipe) { state.wipe = null; if (wipeTilt != null) { view = { ...view, rotationX: wipeTilt }; theDeck.setProps({ viewState: view }); wipeTilt = null; } paintWipe(); theDeck.setProps({ layers: layers() }); document.querySelector('[data-act=wipe]')?.classList.remove('on'); return; }
  const m = M[state.m]; if (m.kind !== 'fill') { flashNote(T('Then and now works on coloured-province layers.', 'Avant et maintenant fonctionne avec les couches de provinces colorées.')); return; }
  state.y = m.years[1]; wipeTilt = view.rotationX; userMoved = true; view = { ...view, rotationX: Math.max(view.rotationX, 70), transitionDuration: 0 }; theDeck.setProps({ viewState: view }); update(); document.querySelector('[data-act=wipe]')?.classList.add('on'); setTimeout(() => wipeAt(mapEl.clientWidth * 0.5), 60); }
let wipeTilt = null;
function flashNote(t) { const h = document.getElementById('scrub-hint'); if (!h) return; h.textContent = t; h.classList.add('on'); setTimeout(() => h.classList.remove('on'), 3000); }
{ let drag = false; const b = wipeEl.querySelector('button');
  b.addEventListener('pointerdown', e => { drag = true; b.setPointerCapture(e.pointerId); e.stopPropagation(); e.preventDefault(); });
  b.addEventListener('pointermove', e => { if (!drag) return; const r = mapEl.getBoundingClientRect(); wipeAt(Math.max(20, Math.min(r.width - 20, e.clientX - r.left))); e.stopPropagation(); });
  b.addEventListener('pointerup', () => { drag = false; });
  b.addEventListener('keydown', e => { if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') { wipeAt(Math.max(20, Math.min(mapEl.clientWidth - 20, state.wipe.sx + (e.key === 'ArrowLeft' ? -24 : 24)))); e.preventDefault(); } }); }

// ---------------------------------------------------------------- lens (optional): drag a circle to see another year inside it
const lensEl = document.createElement('div'); lensEl.id = 'lens'; lensEl.hidden = true; lensEl.tabIndex = 0;
lensEl.setAttribute('role', 'group'); lensEl.setAttribute('aria-label', T('Lens. Arrow keys move it, plus and minus resize it, Page Up and Page Down change its year, Escape closes it.', 'Loupe. Les flèches la déplacent, plus et moins la redimensionnent, Page précédente et Page suivante changent son année, Échap la ferme.'));
lensEl.innerHTML = `<svg aria-hidden="true"><circle class="shade"/><circle class="rim"/><circle class="hit"/></svg>
  <div class="plate"><button data-ly="-1" aria-label="${T('Earlier year inside the lens', 'Année plus ancienne dans la loupe')}">‹</button><b></b><span>${T('inside', 'dedans')}</span><span class="lv" aria-live="polite"></span><button data-ly="1" aria-label="${T('Later year inside the lens', 'Année plus récente dans la loupe')}">›</button></div>
  <button class="grip" aria-label="${T('Resize the lens', 'Redimensionner la loupe')}">⤡</button><button class="x" aria-label="${T('Close the lens', 'Fermer la loupe')}">✕</button>`;
mapEl.appendChild(lensEl);
const lensOK = m => m.kind === 'fill' || m.kind === 'spike';
let lensRAF = 0;
function placeLens() { const L = state.lens; if (!L) return; const d = L.r * 2;
  Object.assign(lensEl.style, { left: L.sx + 'px', top: L.sy + 'px', width: d + 'px', height: d + 'px' });
  lensEl.querySelectorAll('circle').forEach(c => { c.setAttribute('cx', L.r + 16); c.setAttribute('cy', L.r + 16); c.setAttribute('r', L.r); });
  cancelAnimationFrame(lensRAF); lensRAF = requestAnimationFrame(() => { theDeck.setProps({ layers: layers() }); lensReadout(); }); }
// lens read-out: the other year's published value for the province under the lens centre
function lensReadout() { const L = state.lens, el = lensEl.querySelector('.lv'); if (!L || !el) return; const m = M[state.m]; let g = null;
  try { g = theDeck.pickObject({ x: L.sx, y: L.sy, radius: 2, layerIds: ['land'] })?.object?.properties?.abbr || null; } catch (e) { /* not ready */ }
  if (g && (g === 'NT' || g === 'NU') && !m.split(L.y)) g = 'NT+NU';
  if (g === 'NT+NU' && m.split(L.y)) g = null;
  const v = g ? m.value(g, L.y) : null;
  el.textContent = g ? `${g.replace('NT+NU', 'NT·NU')} ${v == null ? '—' : m.fmt(v)}` : ''; el.hidden = !g; }
// ---------------------------------------------------------------- leader-line callout (Whiteout / Blue hour)
// The chosen province's number, tied by a line to the top of its column (count layers): the
// published value for the first year and for the year on screen. Shown for a selected province; on people-type
// layers with nothing selected, for the province that grew most. Reads the same values as the map; nothing new.
const callEl = document.createElement('div'); callEl.id = 'callout'; callEl.hidden = true; callEl.setAttribute('aria-hidden', 'true');
callEl.innerHTML = '<svg><path/><circle r="4"/></svg><div class="cl-box"><b></b><span class="cl-v"></span><small></small></div>';
mapEl.appendChild(callEl);
let callKey = '';
function calloutTarget() {
  if (!ROUTE || state.lens || state.wipe || state.story != null) return null;
  const m = M[state.m]; if (!m || m.kind !== 'spike' || m.colorBy || typeof m.value !== 'function') return null;   // counts only: 'then → now' reads true for them
  const y = state.y, y0 = thenYear(m), split = m.split(y), geos = geosFor(split).filter(g => anchor[g]);
  let g = state.p && (geos.includes(state.p) ? state.p : (state.p === 'NT' || state.p === 'NU') && !split ? 'NT+NU' : null);
  if (!g && m.kind === 'spike' && !m.colorBy && !isPhone()) { let best = 0; for (const k of geos) { const a = m.value(k, y0), b = m.value(k, y); if (a > 0 && b > 0 && b / a > best) { best = b / a; g = k; } } }
  if (!g) return null;
  const v1 = m.value(g, y); if (v1 == null) return null;
  const v0 = y0 < y ? m.value(g, y0) : null;
  const h = m.kind === 'spike' ? ((m.height ? m.height(g, y) : v1) || 0) / 1e6 * KMPM : 0;
  return { g, m, y, y0, v0, v1, pos: [anchor[g][0], anchor[g][1], PLATE + h] };
}
function paintCallout() {
  const T = calloutTarget(); let vp = null; try { vp = theDeck.getViewports()[0]; } catch (e) { /* not ready */ }
  if (!T || !vp) { callEl.hidden = true; callKey = ''; return; }
  const key = `${T.g}|${state.m}|${T.y}|${window.LANG}`;
  if (key !== callKey) { callKey = key; const fr = window.LANG === 'fr';
    callEl.querySelector('b').textContent = NAMES[T.g] || T.g;
    callEl.querySelector('.cl-v').textContent = T.v0 != null ? `${T.m.fmt(T.v0)} → ${T.m.fmt(T.v1)}` : T.m.fmt(T.v1);
    callEl.querySelector('small').textContent = T.v0 != null && T.m.kind === 'spike' && T.v0 > 0 && T.v1 > 0 ? (fr ? `×${(T.v1 / T.v0).toFixed(2)} depuis ${T.y0}` : `×${(T.v1 / T.v0).toFixed(2)} since ${T.y0}`) : T.v0 != null ? `${T.y0} → ${T.y}` : String(T.y); }
  const [x, y] = vp.project(T.pos), box = callEl.querySelector('.cl-box');
  const W = isPhone() ? mapEl.clientWidth : Math.min(mapEl.clientWidth, (document.getElementById('sheet')?.getBoundingClientRect().left || mapEl.clientWidth) - 12);
  callEl.hidden = false; const bw = box.offsetWidth, bh = box.offsetHeight;
  if (!(x > 0 && x < W && y > 0 && y < mapEl.clientHeight)) { callEl.hidden = true; return; }
  // keep the label clear of the layer tabs and the reading column (desktop), so the line plainly ends at the column top
  const mb = mapEl.getBoundingClientRect(), lb = isPhone() ? null : document.getElementById('layers')?.getBoundingClientRect(),
    rb = isPhone() ? null : document.getElementById('reading')?.getBoundingClientRect();
  const topMin = lb && lb.height ? lb.bottom - mb.top + 12 + bh : 70, leftMin = rb && rb.width ? rb.right - mb.left + 8 : 8;
  let right = x + 70 + bw < W - 8, lx = right ? x + 70 : x - 70 - bw, ly = Math.max(topMin, y - 96);
  if (lx < leftMin) { right = true; lx = Math.max(leftMin, x + 40); }
  box.style.left = lx + 'px'; box.style.top = (ly - bh) + 'px';
  const kx = right ? lx : lx + bw, ex = right ? lx + bw : lx;
  callEl.querySelector('path').setAttribute('d', `M${x},${y}L${kx},${ly}L${ex},${ly}`);
  const c = callEl.querySelector('circle'); c.setAttribute('cx', x); c.setAttribute('cy', y);
}
function paintLens() { const m = M[state.m];
  if (!state.lens) { lensEl.hidden = true; return; }
  if (!lensOK(m)) { lensEl.hidden = true; return; }
  const ys = lensYears(m); if (!ys.includes(state.lens.y)) state.lens.y = m.kind === 'fill' ? thenYear(m) : ys[0];
  lensEl.hidden = false; lensEl.querySelector('.plate b').textContent = whenShort(m, state.lens.y); placeLens(); }
function toggleLens() { const b = document.querySelector('[data-act=lens]');
  if (state.lens) { state.lens = null; paintLens(); b?.classList.remove('on'); b?.setAttribute('aria-pressed', 'false'); theDeck.setProps({ layers: layers() }); return; }
  const m = M[state.m]; if (!lensOK(m)) { flashNote(T('The lens works on coloured-province and column layers.', 'La loupe fonctionne avec les couches de provinces colorées et de colonnes.')); return; }
  const r = Math.round(Math.min(mapEl.clientWidth, mapEl.clientHeight) * (isPhone() ? 0.22 : 0.17));
  state.lens = { sx: mapEl.clientWidth * 0.5, sy: mapEl.clientHeight * 0.48, r, y: m.kind === 'fill' ? thenYear(m) : lensYears(m)[0] };
  b?.classList.add('on'); b?.setAttribute('aria-pressed', 'true'); paintLens(); lensEl.focus({ preventScroll: true }); }
function moveLens(sx, sy) { const L = state.lens; if (!L) return; L.sx = Math.max(10, Math.min(mapEl.clientWidth - 10, sx)); L.sy = Math.max(10, Math.min(mapEl.clientHeight - 10, sy)); placeLens(); }
function sizeLens(r) { const L = state.lens; if (!L) return; L.r = Math.max(48, Math.min(Math.min(mapEl.clientWidth, mapEl.clientHeight) * 0.45, r)); placeLens(); }
function stepLens(d) { const L = state.lens; if (!L) return; const ys = lensYears(M[state.m]), i = ys.indexOf(L.y); L.y = ys[Math.max(0, Math.min(ys.length - 1, i + d))]; paintLens(); }
{ let mode = null, off = [0, 0];
  const pos = e => { const r = mapEl.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  const start = (e, md) => { mode = md; const [x, y] = pos(e); off = [state.lens.sx - x, state.lens.sy - y]; e.target.setPointerCapture?.(e.pointerId); e.stopPropagation(); e.preventDefault(); };
  lensEl.querySelector('.hit').addEventListener('pointerdown', e => start(e, 'move'));
  lensEl.querySelector('.grip').addEventListener('pointerdown', e => start(e, 'size'));
  lensEl.addEventListener('pointermove', e => { if (!mode) return; const [x, y] = pos(e);
    if (mode === 'move') moveLens(x + off[0], y + off[1]); else sizeLens(Math.hypot(x - state.lens.sx, y - state.lens.sy) - 8); e.stopPropagation(); });
  lensEl.addEventListener('pointerup', () => { mode = null; }); lensEl.addEventListener('pointercancel', () => { mode = null; });
  lensEl.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; e.stopPropagation();
    if (b.dataset.ly) stepLens(+b.dataset.ly); else if (b.classList.contains('x')) { toggleLens(); document.querySelector('[data-act=lens]')?.focus(); } });
  lensEl.addEventListener('keydown', e => { if (!state.lens || e.target.closest('.plate button, .x')) return; const L = state.lens, k = e.shiftKey ? 60 : 20;
    const act = { ArrowLeft: () => moveLens(L.sx - k, L.sy), ArrowRight: () => moveLens(L.sx + k, L.sy), ArrowUp: () => moveLens(L.sx, L.sy - k), ArrowDown: () => moveLens(L.sx, L.sy + k),
      '+': () => sizeLens(L.r + 12), '=': () => sizeLens(L.r + 12), '-': () => sizeLens(L.r - 12), PageUp: () => stepLens(-1), PageDown: () => stepLens(1),
      Escape: () => { toggleLens(); document.querySelector('[data-act=lens]')?.focus(); } }[e.key];
    if (act) { act(); e.preventDefault(); e.stopPropagation(); } });
  addEventListener('resize', () => { if (state.lens) moveLens(state.lens.sx, state.lens.sy); }); }

// ---------------------------------------------------------------- notes over the map (short messages, e.g. from the then/now button)
{ const hint = document.createElement('div'); hint.id = 'scrub-hint'; mapEl.appendChild(hint); }

// ---------------------------------------------------------------- colours and map surface
{ const pp = document.getElementById('palpop');
  pp.innerHTML = `<h3>Colours · proposed themes</h3>${PALETTES.map(([id, name, mode], i) => `${i === RELEASE ? '<h3>Review only · for comparison</h3>' : ''}<button data-pal="${id}" class="${id === PAL ? 'on' : ''}" aria-pressed="${id === PAL}"><span class="sws">${PAL_SW[id].map(c => `<i style="background:${c}"></i>`).join('')}</span><span>${name}</span><small>${mode}</small></button>`).join('')}
    <h3>Map surface</h3><div class="txrow">${SURFACES.map(([id, name]) => `<button data-tx="${id}" class="${id === TX ? 'on' : ''}" aria-pressed="${id === TX}">${name}</button>`).join('')}</div>
    <p class="fine">Shaded relief is generalised physical geography for context (Natural Earth 1:50m, public domain; no detail finer than about 4 km). It does not show the selected statistic and does not move or resize any mark. Party colours on the election layer never change.</p>`;
  pp.addEventListener('click', e => { const b = e.target.closest('[data-pal],[data-tx]'); if (!b) return;
    const u = new URL(location.href), [k, v, store] = b.dataset.pal ? ['p', b.dataset.pal, 'ctt-palette'] : ['tx', b.dataset.tx, 'ctt-surface'];
    try { localStorage.setItem(store, v); } catch (err) { /* storage unavailable */ }
    u.searchParams.set(k, v); u.hash = location.hash; location.href = u.toString(); });
  addEventListener('keydown', e => { if (e.key === 'Escape') pp.hidden = true; });
  addEventListener('pointerdown', e => { if (!pp.hidden && !e.target.closest('#palpop,[data-act=pal]')) pp.hidden = true; }); }
// ---------------------------------------------------------------- map controls
document.getElementById('mapctl').addEventListener('click', e => { const a = e.target.closest('button')?.dataset.act; if (!a) return;
  if (a === 'pal') { const pp = document.getElementById('palpop'); pp.hidden = !pp.hidden; e.target.closest('button').setAttribute('aria-expanded', String(!pp.hidden)); return; }
  const v = { ...view };
  if (a === 'zin' || a === 'zout') { setView(zoomAround(at0(view), a === 'zin' ? 0.6 : -0.6, mapEl.clientWidth / 2, mapEl.clientHeight / 2), 300); userMoved = true; return; }
  if (a === 'wipe') { toggleWipe(); return; }
  if (a === 'lens') { toggleLens(); return; }
  if (a === 'fly') { flyThrough(); return; }
  if (a === 'tilt') v.rotationX = isPhone() ? (Math.abs(v.rotationX - fitView().rotationX) < 3 ? (fitView().rotationX > 60 ? 40 : 70) : fitView().rotationX) : v.rotationX > 10 ? 0 : fitView().rotationX; if (a === 'reset') { Object.assign(v, fitView()); userMoved = false; } else userMoved = true;
  view = { ...boundView(v), transitionDuration: 500, transitionInterpolator: new deck.LinearInterpolator(['target', 'zoom', 'rotationX', 'rotationOrbit']) };
  theDeck.setProps({ viewState: view }); });
addEventListener('resize', () => { if (!userMoved && !FLY) view = { ...view, ...fitView() }; else view = boundView(at0(view)); theDeck.setProps({ viewState: view }); drawEras(); update(); });
addEventListener('keydown', e => { if ((e.target.tagName === 'INPUT' && e.target.type !== 'range') || e.target.matches?.('[data-cmpyr], select, #palpop *')) return;
  if (e.key === 'ArrowRight') { state.y = clampYear(M[state.m], state.y + 1); stop(); update(); }
  if (e.key === 'ArrowLeft') { state.y = clampYear(M[state.m], state.y - 1); stop(); update(); }
  if (e.key === ' ' && e.target === document.body) { e.preventDefault(); toggle(); }
  if (e.key === 'Escape') { state.p = null; update(); } });

// ---------------------------------------------------------------- reading block: measure, date, status, legend
function legendHTML(m) {
  const L = m.legend;
  const arms = d => { const tick = (lo, hi) => ([v, t]) => `<span style="left:${(Math.abs(v) - lo) / (hi - lo) * 100}%">${t}</span>`;
    const n = 24, strip = (f) => Array.from({ length: n }, (_, i) => `<span style="background:${cssc(f((i + 0.5) / n))}"></span>`).join('');
    const declW = d.neg === d.pos ? 46 : 26;
    return `${d.cap ? `<div class="cap">${d.cap}</div>` : ''}<div class="row">
      <div class="arm" style="width:${declW}%"><div class="bar" style="flex-direction:row-reverse">${strip(t => ramp(DEC, t))}</div><div class="ticks">${d.decl.map(([v, t]) => `<span style="left:${100 - (Math.abs(v) - d.dead) / (d.neg - d.dead) * 100}%">${t}</span>`).join('')}</div></div>
      <div class="arm" style="width:9%"><div class="bar"><span style="background:${cssc(NEU)}"></span></div><div class="ticks"><span style="left:50%">${d.deadTick}</span></div></div>
      <div class="arm" style="flex:1"><div class="bar">${strip(t => ramp(SEQ, t))}</div><div class="ticks">${d.grow.map(([v, t]) => `<span style="left:${(v - d.dead) / (d.pos - d.dead) * 100}%">${t}</span>`).join('')}</div></div></div>
      <div class="note">${d.sides || 'Shrank on the left, grew on the right'}; middle swatch = ${d.deadLabel}. Each side has its own scale.</div>${d.nodata ? `<div class="note keep stkey">${STAT.nd}</div>` : ''}`; };
  if (L.kind === 'div') return arms(L);
  if (L.kind === 'mag') return `<div class="cap">${L.points ? '<span class="dot"></span>' : ''}${L.cap}</div><div class="bar">${Array.from({ length: 24 }, (_, i) => `<span style="background:${cssc(ramp(SEQ, (i + 0.5) / 24))}"></span>`).join('')}</div><div class="ticks">${L.ticks.map(([p, t]) => `<span style="left:${p * 100}%">${t}</span>`).join('')}</div>${L.points ? `<div class="note keep stkey"><span class="st"><i class="dot"></i>value</span>${STAT.ns}${state.m === 'rent' && CITIES.some(c => c.rent2br_status?.[state.y] === 'F') ? STAT.sup : ''}</div><div class="note">Each circle is a census metropolitan area, placed at its core city.</div>` : ''}${L.nodata ? `<div class="note keep stkey">${STAT.nd}</div>` : ''}`;
  if (L.kind === 'spike') return `<div class="spike"><i></i><i></i><i></i><div><b style="font-weight:500;color:var(--ink-1)">Spike height = number of people</b><div class="note" style="margin-top:2px">70 km of height per million people. Spikes stand inside each province, not at its population centre.</div></div></div>` + (L.div ? `<div style="margin-top:12px">${arms(L.div)}</div>` : '');
  if (L.kind === 'flow') return `<div>Arc width = people moving, July–June.</div><div class="note keep">${state.p ? `<span class="sw"><b style="background:${cssc(DEC[2])}"></b>leaving ${state.p}</span><span class="sw"><b style="background:${cssc(SEQ[4])}"></b>arriving in ${state.p}</span><span style="flex-basis:100%">The two directions between a pair are drawn side by side.</span>` : `${LIGHT ? 'Dark' : 'Bright'} end = destination; the two directions between a pair are drawn side by side. Showing the ${FLOW_TOP} largest of ${flowStats(state.y).rows.length} province-to-province flows (${Math.round(flowStats(state.y).share * 100)}% of all moves). Choose a province for all of its flows.`}</div>`;
  if (L.kind === 'party') { const e = electionAt(state.y); const ps = e ? Object.keys(e.seats_total) : [];
    return `<div>${ps.slice(0, 6).map(p => `<span class="sw"><b style="background:${cssc(partyCol(p))}"></b>${partyShort(p)}${CODE[partyShort(p)] && CODE[partyShort(p)] !== partyShort(p) ? ` <i class="code">${CODE[partyShort(p)]}</i>` : ''} ${e.seats_total[p]}</span>`).join('')}${e && Object.values(e.seats_by_province).some(s => topSeats(s)?.[0] === 'TIE') ? `<span class="sw"><b style="background:${cssc(NEU)}"></b>Tied for most seats</span>` : ''}</div><div class="note">Seats won, not votes. Map labels use the party codes shown here. Party colours appear only on this layer.</div>`; }
  return '';
}
function finding(m, g, y) {
  if ((g === 'NT' || g === 'NU') && !m.split(y)) g = 'NT+NU';
  const name = NAMES[g], v = m.kind === 'party' ? null : m.value(g, y), p = isPrelim(m, y) ? '<sup class="pm" title="Preliminary">p</sup>' : '';
  const b0 = g === 'NT' || g === 'NU' ? 1991 : 1971;
  const rank = (w = 'highest') => { if (g === 'CAN') return ''; const r = geosFor(m.split(y)).map(k => [k, m.value(k, y)]).filter(d => d[1] != null).sort((a, b) => b[1] - a[1]);
    const i = r.findIndex(d => d[0] === g) + 1; if (i && window.LANG === 'fr' && window.FRM) return window.FRM.FR_FIND.rank(i, r.length, w); return i ? `, the ${i === 1 ? w : ord(i) + ' ' + w} of ${r.length} ${r.length === 10 ? 'provinces' : 'provinces and territories'}` : ''; };
  if (m.id === 'pop' && v != null) { const d = v - popAt(g, b0);
    return `<em>${fmtInt(v)}</em>${p} people lived in ${name} on July 1, ${y}${y > b0 ? `, ${d >= 0 ? 'up' : 'down'} ${big3(Math.abs(d))} since ${b0}` : ''}.`; }
  if (m.id === 'chg' && v != null) return `${name}${g === 'CAN' ? '’s' : '’s'} population ${v >= 0 ? 'grew' : 'shrank'} <em>${pct(Math.abs(v)).replace('+', '')}</em>${p} between July ${b0} and July ${y}${rank('fastest')}.`;
  if (m.kind === 'party') { const e = electionAt(y), sts = e && (g === 'CAN' ? e.seats_total : e.seats_by_province[g === 'NT+NU' ? 'NT' : g]); const top = topSeats(sts);
    if (top && top[0] === 'TIE') return `In the election of ${fmtDate(e.date)}, <em>${top[2].map(partyShort).join(' and ')}</em> tied for the most seats in ${name}: ${top[1]} each of ${Object.values(sts).reduce((a, b) => a + b, 0)}.`;
    return top ? `In the election of ${fmtDate(e.date)}, the <em>${partyShort(top[0])}</em> party won the most seats in ${name}: ${top[1]} of ${Object.values(sts).reduce((a, b) => a + b, 0)}.` : `No seats recorded for ${name}.`; }
  if (m.group === 'Gaps worth fixing' && v != null && g === 'CAN') { const y0 = m.years[0] + (m.id === 'hpr' ? 4 : 0), better = ['nodoc', 'foodh', 'homeh', 'gash'].includes(m.id) ? -1 : 1;
    const ch = PROV.filter(k => m.value(k, y0) != null && m.value(k, y) != null).map(k => [k, m.value(k, y0), m.value(k, y), (m.value(k, y) - m.value(k, y0)) * better]).sort((a, b) => b[3] - a[3]);
    const best = ch[0], v0 = m.value('CAN', y0);
    if (window.LANG === 'fr') return `Canada : <em>${m.fmt(v)}</em> ${m.unit} · ${m.when(y)}${v0 != null && y !== y0 ? ` (${m.fmt(v0)}, ${m.when(y0)})` : ''}.${best && best[3] > 0 && y !== y0 ? ` Plus forte amélioration depuis ${m.when(y0)} : <b>${NAMES[best[0]]}</b>, ${m.fmt(best[1])} → ${m.fmt(best[2])}. Touchez-la pour voir tout son historique.` : ''}`;
    return `Canada: <em>${m.fmt(v)}</em> ${m.unit} · ${m.when(y)}${v0 != null && y !== y0 ? ` (${m.fmt(v0)} in ${m.when(y0)})` : ''}.${best && best[3] > 0 && y !== y0 ? ` Biggest improvement since ${m.when(y0)}: <b>${NAMES[best[0]]}</b>, ${m.fmt(best[1])} → ${m.fmt(best[2])}. Tap it to see its full record.` : ''}`; }
  if (m.kind === 'points') { const c = CITIES.find(x => x.name === state.city), cv = c && m.cityValue(c, y);
    if (c) return cv == null ? `No published value for ${c.name} in ${y}.` : `${c.name}: <em>${m.fmt(cv)}</em> ${m.unit} · ${whenOf(m, y)}.`;
    if (m.id === 'csicity' && v != null) { const r = CITIES.map(c => [c.name, m.cityValue(c, y)]).filter(x => x[1] != null).sort((a, b) => b[1] - a[1]); return `Canada: <em>${m.fmt(v)}</em> (2006 = 100). Highest of the mapped cities in ${y}: ${r[0][0]}, ${m.fmt(r[0][1])}; lowest: ${r.at(-1)[0]}, ${m.fmt(r.at(-1)[1])}. Choose a city.`; }
    if (m.id === 'vac' && v != null) return `Across Canada's metropolitan areas, <em>${m.fmt(v)}</em> of purpose-built rental apartments were vacant in October ${y}.`;
    return `Published for cities, not for Canada as a whole. Choose a city on the map.`; }
  if (g === 'CAN' && (m.id === 'ipm' || m.id === 'flow')) return 'Moves between provinces cancel out for Canada as a whole. Choose a province.';
  const when = whenOf(m, y), whenTxt = /^[A-Z][a-z]+ \d/.test(when) || /^\d/.test(when) ? when : when.charAt(0).toLowerCase() + when.slice(1);
  if (window.LANG === 'fr' && window.FRM) return v == null ? window.FRM.FR_FIND.noValue(name, when, whyMissing(m, g, y)) : window.FRM.FR_FIND.value(name, m.fmt(v), p, m.unit, when, rank());
  return v == null ? `No published value for ${name}, ${whenTxt} (${whyMissing(m, g, y)}).` : `${name}: <em>${m.fmt(v)}</em>${p} ${m.unit} · ${whenTxt}${rank()}.`;
}
function reading(m) {
  document.getElementById('r-group').textContent = GNAME(m.group);
  document.getElementById('r-title').textContent = m.label;
  document.getElementById('r-q').textContent = m.q;
  const chips = [];
  if (isPrelim(m, state.y)) chips.push(`<button class="chip prelim" data-why="prelim"><i></i>Preliminary</button>`);
  else if (isPostcensal(m, state.y)) chips.push(`<button class="chip cover" data-why="postc">Postcensal · will be revised</button>`);
  if (!m.split(state.y) && m.kind !== 'points') chips.push(`<button class="chip" data-why="ntnu">N.W.T. and Nunavut combined</button>`);
  if (m.cover) chips.push(`<button class="chip cover" data-why="cover">${m.cover}</button>`);
  { const e = m.id === 'fed' && electionAt(state.y); if (e?.reconciled) chips.push(`<button class="chip" data-why="seats">${e.seats_recorded} seats · ${e.reconciled.additions.length} from Elections Canada</button>`); }
  chips.push(`<button class="chip src" data-why="src">${m.tag === 'Derived' ? 'Derived · ' : ''}${m.src.map(s => registry[s].table_id ? 'StatCan ' + registry[s].table_id : (registry[s].publisher.match(/\(([A-Z]{2,})\)/)?.[1] || registry[s].publisher.split(',')[0])).join(' + ')}</button>`);
  if (!STUDIO && !isPhone() && CREATOR) chips.push(`<button class="chip studio-open" data-studio-open>Make a timelapse</button>`);
  document.getElementById('r-meta').innerHTML = `<span>${whenOf(m, state.y)}</span>` + chips.join('');
  // editorial layer: big year, one computed finding sentence, numbered notes (survey plate)
  document.getElementById('yearhero').textContent = state.y;
  document.getElementById('finding').innerHTML = finding(m, state.p || 'CAN', state.y);
  const notes = [];
  if (isPrelim(m, state.y)) notes.push(['prelim', 'Preliminary. Statistics Canada will revise these estimates.']);
  if (!m.split(state.y)) notes.push(['ntnu', 'Northwest Territories and Nunavut reported as one region before July 1991.']);
  if (m.id === 'fed' && electionAt(state.y)?.date === '2025-04-28') notes.push(['seats', 'ParlInfo records 341 of 343 seats for 2025.']);
  notes.push(['src', `${m.tag}. ${m.src.map(s => registry[s].table_id ? 'Statistics Canada Table ' + registry[s].table_id : registry[s].publisher).join('; ')}. Source and method →`]);
  document.getElementById('notes').innerHTML = notes.map(([k, t]) => `<li><button data-why="${k}">${t}</button></li>`).join('');
  document.getElementById('folio-r').textContent = `${m.group} · ${m.label} · ${state.y}`;
  document.getElementById('plate-cap').innerHTML = `<b>${m.label}</b>, ${whenOf(m, state.y)}${isPrelim(m, state.y) ? '<sup>1</sup>' : ''} · Lambert conformal conic projection · generalized boundaries`;
  { const on = overNote(m, state.y), lg = document.getElementById('legend'); lg.innerHTML = legendHTML(m) + on.html; lg.classList.toggle('has-hi', on.hi); lg.classList.toggle('has-lo', on.lo); }
  document.getElementById('pathcard').innerHTML = pathCard();
  document.getElementById('layer-btn').textContent = T('Layers', 'Couches');
}
document.getElementById('pathcard').addEventListener('click', e => { const sb = e.target.closest('[data-storygo]'); if (sb) { sb.dataset.storygo === 'x' ? (state.story = null, update()) : openStory(+sb.dataset.storygo); return; }
  if (e.target.closest('[data-closeq]')) { state.q = null; update(); return; }
  const b = e.target.closest('[data-m]'); if (b) { state.m = b.dataset.m; state.y = clampYear(M[state.m], state.y); update(); } });
document.getElementById('notes').addEventListener('click', e => { const w = e.target.closest('[data-why]')?.dataset.why; if (w) openSource(M[state.m], w); });
document.getElementById('r-meta').addEventListener('click', e => { const w = e.target.closest('[data-why]')?.dataset.why; if (w) openSource(M[state.m], w); });

// ---------------------------------------------------------------- place sheet
const body = document.getElementById('sheet-body');
// ---- main time-series chart: exact values on hover, tap or arrow keys; gaps stay gaps; method breaks are marked
const CHARTS = {};
function seriesFor(g, m) {
  const ys = [];
  for (let y = m.years[0]; y <= m.years[1]; y++) { let gg = g; if (!m.split(y) && (g === 'NT' || g === 'NU')) gg = 'NT+NU'; if (m.split(y) && g === 'NT+NU') continue;
    const v = m.kind === 'party' ? null : m.value(gg, y); ys.push([y, v != null && isFinite(v) ? v : null, gg]); }
  return ys;
}
function chartSVG(g, m, g2) {
  const A = seriesFor(g, m), B = g2 ? seriesFor(g2, m) : null;
  const vals = A.concat(B || []).filter(d => d[1] != null);
  if (vals.length < (m.only ? 1 : 2)) return `<p class="fine" style="margin-top:14px">No published values for ${NAMES[g]} on this measure.</p>`;
  const W = 330, H = 176, l = 4, r = 4, t = 24, b = 24;
  const lo = Math.min(0, ...vals.map(d => d[1])), hi = Math.max(...vals.map(d => d[1]));
  // x-axis starts where this place's published series starts (a short territorial series isn't squeezed into the corner)
  const firstYr = Math.min(...vals.map(d => d[0])), d0 = firstYr - m.years[0] > 4 ? firstYr - 1 : m.years[0], d1 = m.years[1];
  const X = y => l + (y - d0) / Math.max(1, d1 - d0) * (W - l - r), Y = v => t + (1 - (v - lo) / (hi - lo || 1)) * (H - t - b);
  const segs = ys => { const out = []; let cur = []; ys.forEach((d, i) => { const brk = i && d[2] !== ys[i - 1][2];   // territory split = new series
      if (d[1] == null || brk) { if (cur.length) out.push(cur); cur = d[1] == null ? [] : [d]; } else cur.push(d); }); if (cur.length) out.push(cur); return out; };
  const pathOf = seg => seg.map((d, i) => `${i ? 'L' : 'M'}${X(d[0]).toFixed(1)},${Y(d[1]).toFixed(1)}`).join('');
  const lineA = segs(A).map(sg => sg.length === 1 ? `<circle cx="${X(sg[0][0])}" cy="${Y(sg[0][1])}" r="2.5" fill="var(--ink-1)"/>` : `<path d="${pathOf(sg)}" fill="none" stroke="var(--ink-1)" stroke-width="2" stroke-linejoin="round"/>`).join('');
  const lineB = B ? segs(B).map(sg => sg.length === 1 ? `<circle cx="${X(sg[0][0])}" cy="${Y(sg[0][1])}" r="2.5" fill="var(--cmp)"/>` : `<path d="${pathOf(sg)}" fill="none" stroke="var(--cmp)" stroke-width="2" stroke-dasharray="5 3" stroke-linejoin="round"/>`).join('') : '';
  const first = A.find(d => d[1] != null), last = [...A].reverse().find(d => d[1] != null);
  const geoBrk = A.findIndex((d, i) => i && d[2] !== A[i - 1][2]);
  const breaks = [...m.breaks, ...(geoBrk > 0 ? [[A[geoBrk][0], 'separate territories from here']] : [])].filter(([yy]) => yy > d0 && yy <= d1);
  const before = state.y < d0 ? `<text x="${l + 2}" y="${H - b - 8}" font-size="11.5" fill="var(--ink-2)">◂ ${state.y} (selected) is before this series</text>` : '';
  const pre = A.findIndex(d => d[1] != null && isPrelim(m, d[0]));
  const cur = A.find(d => d[0] === state.y);
  const id = 'c' + Math.random().toString(36).slice(2, 7);
  CHARTS[id] = { m, A, B, g, g2 };
  const dots = m.only ? A.filter(d => d[1] != null).map(d => `<circle cx="${X(d[0])}" cy="${Y(d[1])}" r="5" fill="var(--ink-1)"/><text x="${X(d[0])}" y="${Y(d[1]) - 10}" text-anchor="middle" font-size="12" fill="var(--ink-1)">${m.fmt(d[1])}</text>`).join('')
    + (B ? B.filter(d => d[1] != null).map(d => `<rect x="${X(d[0]) - 4.5}" y="${Y(d[1]) - 4.5}" width="9" height="9" fill="var(--cmp)"/>`).join('') : '')
    + `<text x="${W / 2}" y="${H - 8}" text-anchor="middle" font-size="11" fill="var(--ink-3)">census years only · no values in between</text>` : '';
  const notes = [];
  if (first && first[0] > m.years[0]) notes.push(`Series for ${NAMES[g]} begins ${first[0]}.`);
  if (last && last[0] < m.years[1]) notes.push(`Last published value ${last[0]}.`);
  if (!m.only && A.some((d, i) => d[1] == null && i > A.indexOf(first) && i < A.indexOf(last))) notes.push('Gaps are years with no published value.');
  return `<div class="chartwrap" data-cid="${id}">
    ${B ? `<div class="ckey"><span><i class="kl" style="border-color:var(--ink-1)"></i>${NAMES[g]}</span><span><i class="kl dash" style="border-color:var(--cmp)"></i>${NAMES[g2]}</span></div>` : ''}
    <svg class="chart" viewBox="0 0 ${W} ${H}" tabindex="0" role="img" aria-label="${m.label}, ${NAMES[g]}${B ? ' and ' + NAMES[g2] : ''}, ${d0} to ${d1}. Use left and right arrow keys to read each year.">
    ${lo < 0 ? `<line x1="${l}" x2="${W - r}" y1="${Y(0)}" y2="${Y(0)}" stroke="var(--ink-3)" stroke-dasharray="2 3"/>` : ''}
    <line x1="${l}" x2="${W - r}" y1="${Y(lo)}" y2="${Y(lo)}" stroke="var(--hairline)"/>
    ${m.only ? '' : `<text x="${l}" y="12" font-size="11.5" fill="var(--ink-3)">top of scale ${m.fmt(hi)}${lo < 0 ? ` · bottom ${m.fmt(lo)}` : ''}</text>`}
    <text x="${l}" y="${H - 6}" font-size="11.5" fill="var(--ink-3)">${d0}</text><text x="${W - r}" y="${H - 6}" text-anchor="end" font-size="11.5" fill="var(--ink-3)">${d1}</text>${before}
    ${breaks.map(([yy, lab], i) => `<line x1="${X(yy - 0.5)}" x2="${X(yy - 0.5)}" y1="${t}" y2="${H - b}" stroke="var(--ink-3)" stroke-dasharray="3 3"/><text x="${X(yy - 0.5) + (X(yy - 0.5) > W * 0.7 ? -3 : 3)}" text-anchor="${X(yy - 0.5) > W * 0.7 ? 'end' : 'start'}" y="${H - b - 6 - (i % 2) * 12}" font-size="10.5" fill="var(--ink-3)">${lab}</text>`).join('')}
    ${m.only ? dots : lineB + lineA}
    ${pre >= 0 && !m.only ? `<circle cx="${X(A[pre][0])}" cy="${Y(A[pre][1])}" r="4" fill="var(--panel)" stroke="var(--ink-1)" stroke-dasharray="2 2"/>` : ''}
    ${(() => { const c2 = state.cmpY && A.find(d => d[0] === state.cmpY); return c2 && c2[1] != null && c2[0] >= d0 ? `<line x1="${X(c2[0])}" x2="${X(c2[0])}" y1="${t - 6}" y2="${H - b}" stroke="var(--ink-2)" stroke-dasharray="1 3"/><circle cx="${X(c2[0])}" cy="${Y(c2[1])}" r="5" fill="none" stroke="var(--ink-1)" stroke-width="1.8"/>` : ''; })()}
    <line class="hov" x1="0" x2="0" y1="${t - 6}" y2="${H - b}" stroke="var(--ink-2)" visibility="hidden"/>
    ${cur && cur[1] != null ? `<line x1="${X(cur[0])}" x2="${X(cur[0])}" y1="${t - 6}" y2="${H - b}" stroke="var(--select)" stroke-opacity=".55"/><circle cx="${X(cur[0])}" cy="${Y(cur[1])}" r="5" fill="var(--select)" stroke="var(--panel)" stroke-width="2"/>` : ''}
    <rect class="hit" x="${l}" y="${t}" width="${W - l - r}" height="${H - t - b}" fill="transparent" data-chart="${d0},${d1},${l},${W - r},${W}" style="cursor:crosshair"/></svg>
    <div class="readout" aria-live="polite">${readout(id, state.y)}</div>
    ${notes.length || pre >= 0 ? `<div class="fine">${notes.join(' ')}${pre >= 0 ? ' Hollow dot = preliminary.' : ''}${breaks.length ? ' Dashed lines mark method changes; compare across them with care.' : ''}</div>` : (breaks.length ? '<div class="fine">Dashed lines mark method changes; compare across them with care.</div>' : '')}
  </div>`;
}
function readout(id, y) {
  const c = CHARTS[id]; if (!c) return '';
  const v = s => { const d = s.find(x => x[0] === y); return d && d[1] != null ? `<b>${c.m.fmt(d[1])}</b>${isPrelim(c.m, y) ? ' <span class="pm">prelim.</span>' : ''}` : '<span class="na">no published value</span>'; };
  const any = [c.A, c.B].some(s => s && s.find(x => x[0] === y)?.[1] != null);
  return `<span class="ry">${c.m.only ? y : whenOf(c.m, y)}</span> · ${NAMES[c.g]} ${v(c.A)}${c.B ? ` · ${NAMES[c.g2]} ${v(c.B)}` : ''}${any ? ` <span class="ru">${c.m.unit}</span>` : ''}`;
}
function chartYear(wrap, clientX) {
  const rect = wrap.querySelector('.hit'), [y0, y1, l, r, W] = rect.dataset.chart.split(',').map(Number), box = wrap.querySelector('svg').getBoundingClientRect();
  return Math.max(y0, Math.min(y1, Math.round(y0 + ((clientX - box.left) / box.width * W - l) / (r - l) * (y1 - y0))));
}
function hoverChart(wrap, y) {
  const c = CHARTS[wrap.dataset.cid]; if (!c) return;
  if (c.m.only) y = c.m.only.reduce((b, o) => Math.abs(o - y) < Math.abs(b - y) ? o : b);
  const [y0, y1, l, r] = wrap.querySelector('.hit').dataset.chart.split(',').map(Number), x = l + (y - y0) / Math.max(1, y1 - y0) * (r - l);
  const h = wrap.querySelector('.hov'); h.setAttribute('x1', x); h.setAttribute('x2', x); h.setAttribute('visibility', 'visible');
  wrap.querySelector('.readout').innerHTML = readout(wrap.dataset.cid, y);
}
function glance(g, y) {
  return `<table>${['pop', 'chg', 'rate', 'dens', 'share', 'nat', 'imm', 'npr', 'emi', 'ipm', 'starts', 'hhg', 'rentrel', 'inc'].map(id => { const m = M[id]; let gg = g;
    if ((gg === 'NT' || gg === 'NU') && !m.split(y)) gg = 'NT+NU';
    const v = y >= m.years[0] && y <= m.years[1] ? m.value(gg, y) : null;
    return `<tr class="click ${id === state.m ? 'cur' : ''}" data-m="${id}"><td>${m.label}</td><td>${v == null ? '—' : m.fmt(v)}${isPrelim(m, y) && v != null ? ' <span style="color:var(--ink-3)">p</span>' : ''}</td></tr>`; }).join('')}</table>
    <div class="fine">Choose a row to map it. p = preliminary. — = not available.</div>`;
}
// ---- small multi-series chart: colour plus a distinct dash and an end label for each line (never colour alone)
function multiChart(series, { y0, y1, cur, unit = '', zero = false, h = 150, bars, brk, brks = [] } = {}) {
  const W = 330, H = h, l = 4, r = 8, t = 14, b = 22;
  const vals = series.flatMap(s => Object.values(s.d)).concat(bars ? Object.values(bars.d) : []).filter(v => v != null);
  if (!vals.length) return '';
  let lo = Math.min(...vals), hi = Math.max(...vals); if (zero) lo = Math.min(0, lo);
  const X = y => l + (y - y0) / (y1 - y0) * (W - l - r), Y = v => t + (1 - (v - lo) / (hi - lo || 1)) * (H - t - b);
  const bw = Math.max(2, (W - l - r) / (y1 - y0 + 1) * 0.6);
  const barSvg = bars ? Object.entries(bars.d).filter(([, v]) => v != null).map(([yy, v]) => `<rect x="${X(+yy) - bw / 2}" y="${Math.min(Y(v), Y(0))}" width="${bw}" height="${Math.abs(Y(v) - Y(0))}" fill="${bars.c}" opacity=".55"/>`).join('') : '';
  const lines = series.map(s => { const pts = Object.entries(s.d).filter(([yy, v]) => v != null && +yy >= y0 && +yy <= y1).sort((a, b) => a[0] - b[0]);
    if (!pts.length) return ''; const path = pts.map(([yy, v], i) => `${i && +yy - pts[i - 1][0] === 1 ? 'L' : 'M'}${X(+yy).toFixed(1)},${Y(v).toFixed(1)}`).join(''); const [ly, lv] = pts.at(-1);
    return `<path d="${path}" fill="none" stroke="${s.c}" stroke-width="2" stroke-dasharray="${s.dash || ''}" stroke-linejoin="round"/><circle cx="${X(+ly)}" cy="${Y(lv)}" r="2.6" fill="${s.c}"/>
      `; }).join('');
  const key = [...(bars ? [`<span><i class="kb" style="background:${bars.c}"></i>${bars.label}</span>`] : []), ...series.map(s => `<span><i class="kl${s.dash ? ' dash' : ''}" style="border-color:${s.c}"></i>${s.label}${s.endNote ? ` <em>${s.endNote}</em>` : ''}</span>`)].join('');
  return `<div class="ckey">${key}</div><svg class="chart" viewBox="0 0 ${W} ${H}" style="height:${H}px">
    ${lo < 0 ? `<line x1="${l}" x2="${W - r}" y1="${Y(0)}" y2="${Y(0)}" stroke="var(--ink-3)" stroke-dasharray="2 3"/>` : ''}
    <line x1="${l}" x2="${W - r}" y1="${H - b}" y2="${H - b}" stroke="var(--hairline)"/>
    <text x="${l}" y="10" font-size="11" fill="var(--ink-3)">${unit} · top of scale ${hi >= 1000 ? sig3(hi) : Math.round(hi)}</text>
    <text x="${l}" y="${H - 6}" font-size="11" fill="var(--ink-3)">${y0}</text><text x="${W - r}" y="${H - 6}" text-anchor="end" font-size="11" fill="var(--ink-3)">${y1}</text>
    ${brk ? `<line x1="${X(brk[0])}" x2="${X(brk[0])}" y1="${t}" y2="${H - b}" stroke="var(--ink-3)" stroke-dasharray="3 3"/><text x="${X(brk[0]) - 4}" y="${t + 8}" text-anchor="end" font-size="10.5" fill="var(--ink-3)">${brk[1]}</text>` : ''}
    ${brks.map(([yy, lab]) => `<line x1="${X(yy)}" x2="${X(yy)}" y1="${t + 14}" y2="${H - b}" stroke="var(--ink-3)" stroke-dasharray="1 3"/><text x="${X(yy) + 3}" y="${H - b - 4}" font-size="10" fill="var(--ink-3)">${lab}</text>`).join('')}
    ${barSvg}${lines}${cur >= y0 && cur <= y1 ? `<line x1="${X(cur)}" x2="${X(cur)}" y1="${t}" y2="${H - b}" stroke="var(--accent)" stroke-opacity=".6"/>` : ''}</svg>`;
}
const seq = (y0, y1, f) => { const o = {}; for (let y = y0; y <= y1; y++) o[y] = f(y); return o; };
function chnLine(g) { const d = HCHN.data[g]; if (!d) return '';
  return `<p class="step"><b>3 · Core housing need</b> · ${NAMES[g]}, census years only. <button class="linkish" data-m="chn">2016: ${d[2016]?.pct ?? '—'}%</button> → <button class="linkish" data-m="chn">2021: ${d[2021]?.pct ?? '—'}%</button> of people examined.</p>
    <p class="fine">Two census snapshots, not a trend line. 2021 reflects 2020 incomes, which included temporary pandemic supports.</p>`; }
function housingPath(g, y) {
  if (g === 'NT+NU') return '';
  const isProv = g === 'CAN' || PROV10.includes(g);
  const hhAdd = seq(2007, 2025, yy => hh(g, yy) != null && hh(g, yy - 1) != null ? hh(g, yy) - hh(g, yy - 1) : null);
  const a = multiChart([
      ...(isProv ? [{ label: 'Starts', c: 'var(--seq-4)', d: seq(2007, 2025, yy => hc(g, 'starts_total', yy)) },
        { label: 'Completions', endNote: '(ends 2022)', c: 'var(--ink-1)', dash: '4 3', d: seq(2007, 2022, yy => hc(g, 'completions_total', yy)) }] : [])],
    { y0: 2007, y1: 2025, cur: y, unit: 'per year', zero: true, bars: { c: 'var(--ink-3)', label: 'Households added', d: hhAdd } });
  const rel = seq(1979, 2025, yy => { const r0 = cpi(g, 'rent', 1979), a0 = cpi(g, 'all', 1979); return r0 && a0 && cpi(g, 'rent', yy) ? 100 * (cpi(g, 'rent', yy) / r0) / (cpi(g, 'all', yy) / a0) : null; });
  const ri = seq(1979, 2024, yy => inc(g, 1979) && inc(g, yy) ? 100 * inc(g, yy) / inc(g, 1979) : null);
  const b = isProv ? multiChart([{ label: 'Rent vs prices', c: 'var(--seq-4)', d: rel }, { label: 'Real income', c: 'var(--ink-1)', dash: '4 3', d: ri }], { y0: 1979, y1: 2025, cur: y, unit: 'index, 1979 = 100', brk: [2019, 'CPI rent method change'], brks: [[1993, 'income survey'], [2012, 'income survey']] }) : '';
  return `<details class="path" ${M[state.m].group === 'Housing and cost of living' ? 'open' : ''}><summary>Housing path<span class="hint">people → homes → rents → income</span></summary><div class="in">
    <p class="pathnote">Related measures for <b>${NAMES[g]}</b>, side by side. Exploring them together does not show that one caused another.</p>
    <p class="step"><b>1 · Households and homes</b> · ${NAMES[g]}, 2007–2025. Bars: private households added each year (July to July). Lines: homes started and completed (calendar years).</p>${a}
    ${isProv ? '' : '<p class="fine">Starts and completions are not published for the territories in this table.</p>'}
    <p class="fine">Observed side by side, not a measure of shortage: completions are not net additions (demolitions aren't subtracted), households exclude collective dwellings, and the periods differ by six months.</p>
    ${b ? `<p class="step"><b>2 · Rents and incomes</b> · ${NAMES[g]}, 1979–2025. The rent price index relative to all prices, and median after-tax income adjusted for inflation (to 2024), both set to 100 in 1979.</p>${b}
    <p class="fine">Different universes: the CPI rent index covers all tenants, including renewals, and changed method in 2019 (dashed line); income covers all family units, owners and renters. Not an affordability ratio. For market rents, see the city layers.</p>` : ''}
    ${chnLine(g)}
    <p class="step"><b>4 · Cities.</b> <button class="linkish" data-m="vac">Vacancy</button> and <button class="linkish" data-m="rent">two-bedroom rents</button> are published for census metropolitan areas only.</p>
  </div></details>`;
}
function moneyPath(g, y) {
  if (g === 'NT+NU') return '';
  const [y0, y1] = EGOV.years, pp = (lvl, k) => seq(y0, y1, yy => { const v = perPerson(g, yy, gov(lvl, g, yy, k)); return v == null ? null : Math.round(v); });
  const a = multiChart([{ label: 'Federal revenue from here', c: 'var(--seq-4)', d: pp('federal', 'rev') }, { label: 'Federal spending here', c: 'var(--ink-1)', dash: '4 3', d: pp('federal', 'exp') }],
    { y0, y1, cur: y, unit: '$ per resident, current dollars', zero: true });
  const b = g === 'CAN' ? '' : multiChart([{ label: 'Provincial revenue', c: 'var(--seq-4)', d: pp('provincial', 'rev') }, { label: 'Provincial spending', c: 'var(--ink-1)', dash: '4 3', d: pp('provincial', 'exp') }],
    { y0, y1, cur: y, unit: '$ per resident, current dollars', zero: true });
  const yy = Math.max(y0, Math.min(y1, y));
  const items = [['to_pt', 'All transfers to provincial/territorial governments'], ['cht', 'of which Canada Health Transfer'], ['cst', 'of which Canada Social Transfer'], ['oas', 'Old Age Security'], ['ei', 'Employment Insurance benefits'], ['ccb', 'Canada Child Benefit'], ['defence', 'Defence'], ['int', 'Interest on debt']];
  const rows = items.map(([k, lab]) => { const t = gov('federal', g, yy, k), v = perPerson(g, yy, t);
    return `<tr><td>${lab}</td><td>${t == null ? '—' : '$' + (t >= 1000 ? (t / 1000).toFixed(1) + 'B' : fmtInt(t) + 'M')}</td><td>${v == null ? '—' : money(v)}</td></tr>`; }).join('');
  return `<details class="path" ${M[state.m].group === 'Government money' ? 'open' : ''}><summary>Money path<span class="hint">collected → spent → transfers → debt</span></summary><div class="in">
    <p class="pathnote">Where federal and provincial money comes from and goes in <b>${NAMES[g]}</b>, side by side. Exploring these together does not show that one caused another.</p>
    <p class="step"><b>1 · Federal money in and out</b> · ${NAMES[g]}, ${y0}–${y1}, per resident.</p>${a}
    <p class="step"><b>2 · Selected federal spending</b> · ${NAMES[g]}, ${yy}. Total and per resident, current dollars.</p>
    <table class="mtab"><tr><th></th><th>Total</th><th>Per resident</th></tr>${rows}</table>
    <p class="fine">Labels are Statistics Canada’s. Items overlap (the health and social transfers are part of all transfers to provinces) and do not add up to total spending.</p>
    ${b ? `<p class="step"><b>3 · Provincial government</b> · ${NAMES[g]}, ${y0}–${y1}, per resident.</p>${b}` : ''}
    <p class="fine">Statistics Canada’s national-accounts basis, calendar years. Governments’ own budgets and Public Accounts use fiscal years and different accounting, so their totals differ.</p>
  </div></details>`;
}
const shortCountry = k => ({ "Korea, Republic of": 'South Korea', "Korea, People's Democratic Republic of": 'North Korea' })[k] || k.replace(/, (People's |Federal |Islamic |Democratic |United )?Republic of$/, '').replace(/ SAR$/, '');
function immPath(g, y) {
  if (g === 'NT+NU') return '';
  const yr = Math.max(EPR.years[0], Math.min(EPR.partial_year, y)), partial = yr === EPR.partial_year;
  let html = '';
  if (g === 'CAN') {
    const T = EPR.total[yr], top = Object.entries(EPR.countries).map(([k, v]) => [k, v[yr]]).filter(d => d[1] != null && !/not stated/i.test(d[0])).sort((a, b) => b[1] - a[1]).slice(0, 10);
    const mx = top[0]?.[1] || 1;
    html = `<p class="step"><b>1 · Where new permanent residents came from</b> · Canada, ${yr}${partial ? ` (January–${EPR.partial_through} only)` : ''}. Top 10 countries of citizenship.</p>
      <div class="bars">${top.map(([k, v]) => `<div class="br"><span class="bl" title="${k}">${shortCountry(k)}</span><span class="bb"><i style="width:${(v / mx * 100).toFixed(1)}%"></i></span><span class="bv">${fmtInt(v)} · ${(v / T * 100).toFixed(1)}%</span></div>`).join('')}</div>
      <p class="fine">Share of all ${fmtInt(T)} admissions that year. Country of citizenship, not birth.${yr >= 2015 ? ' IRCC rounds to the nearest 5.' : ' 2007–2014 from IRCC’s older Facts and Figures file.'}</p>
      ${multiChart([{ label: 'Admissions', c: 'var(--seq-4)', d: seq(EPR.years[0], EPR.partial_year - 1, z => EPR.total[z] ?? null) }], { y0: EPR.years[0], y1: EPR.partial_year - 1, cur: Math.min(y, EPR.partial_year - 1), unit: 'permanent residents admitted per year', zero: true, brk: [EPR.vintage_break, 'IRCC file vintage'] })}`;
  } else {
    const P = EPR.provinces[g]; const c = P?.cats || {}, lab = { economic: 'Economic', family: 'Sponsored family', refugee: 'Refugees and protected persons', other: 'All other' };
    const yy = Math.max(2015, yr), tot = P?.total?.[yy];
    html = `<p class="step"><b>1 · New permanent residents by category</b> · ${NAMES[g]}, ${yy}${yy === EPR.partial_year ? ` (January–${EPR.partial_through} only)` : ''}.</p>
      <table class="mtab"><tr><th></th><th>Admissions</th><th>Share</th></tr>${Object.entries(lab).map(([k, l]) => { const v = c[k]?.[yy]; return `<tr><td>${l}</td><td>${v == null ? '—' : fmtInt(v)}</td><td>${v == null || !tot ? '—' : (v / tot * 100).toFixed(0) + '%'}</td></tr>`; }).join('')}<tr><td><b>Total</b></td><td><b>${tot == null ? '—' : fmtInt(tot)}</b></td><td></td></tr></table>
      <p class="fine">Intended destination at admission (IRCC). Rounded to the nearest 5 by IRCC; parts may not add to the total. Countries are not published by province in this file.</p>`;
  }
  const n = nprAt(g, Math.max(ENPR.years[0], Math.min(ENPR.years.at(-1), y)));
  const ny = Math.max(ENPR.years[0], Math.min(ENPR.years.at(-1), y));
  if (n) { const typ = { work: 'Work permit only', study: 'Study permit only', work_study: 'Work and study permits', asylum: 'Asylum claimants, protected persons and related groups', other: 'Other (mainly family members)' };
    html += `<p class="step"><b>2 · Temporary residents</b> · ${NAMES[g]}, July 1, ${ny}${ny >= ENPR.prelim_from ? ' (preliminary)' : ''}: <b>${fmtInt(n.total)}</b>.</p>
      <table class="mtab">${Object.entries(typ).map(([k, l]) => `<tr><td>${l}</td><td>${n[k] == null ? '—' : fmtInt(n[k])}</td></tr>`).join('')}</table>`; }
  const B = EBIRTH.data[g];
  if (B && EBIRTH.countries) { const T = B[EBIRTH.places[0]]?.imm;
    const top = EBIRTH.countries.map(k => [k, B[k]?.imm]).filter(d => d[1] != null).sort((a, b) => b[1] - a[1]).slice(0, 8);
    html += `<p class="step"><b>3 · Immigrants living here by country of birth</b> · ${NAMES[g]}, 2021 Census.</p>
      <table class="mtab">${top.map(([k, v]) => `<tr><td>${k}</td><td>${fmtInt(v)}</td><td>${T ? (v / T * 100).toFixed(1) + '%' : ''}</td></tr>`).join('')}</table>
      <p class="fine">Everyone admitted as an immigrant who lived here in 2021, whatever year they arrived (private households, 25% sample).</p>`; }
  return `<details class="path" ${M[state.m].group === 'Immigration and language' ? 'open' : ''}><summary>Immigration path<span class="hint">who arrived → who is here</span></summary><div class="in">
    <p class="pathnote">Different counts, side by side: admissions in a year (IRCC), temporary residents living here (Statistics Canada), and immigrants counted in the 2021 Census.</p>${html}</div></details>`;
}
function cityPanel(m, y) {
  const c = CITIES.find(x => x.name === state.city); if (!c) return null;
  const v = m.cityValue(c, y), st = c.rent2br_status?.[y];
  const c2 = CITIES.find(x => x.name === state.cmpCity && x.name !== c.name);
  const vs = Object.fromEntries(Object.entries(c.vacancy).map(([k, v]) => [+k, v])), rs = Object.fromEntries(Object.entries(c.rent2br).map(([k, v]) => [+k, v]));
  return `<div class="peek"><div><button class="back" data-act="nocity">← All cities</button><h2 class="place">${c.name}</h2></div>${isPhone() ? `<div class="peekv">${v == null ? '—' : m.fmt(v)}</div>` : ''}</div>
    <div class="when">${m.label} · ${whenOf(m, y)} · census metropolitan area</div>
    <div class="hero"><div class="v">${v == null ? '—' : m.fmt(v)}</div></div>
    <div class="hero-sub">${v == null ? (st === 'F' ? 'Too unreliable to publish for this year (CMHC quality flag F).' : 'Not surveyed or not available for this year.') : m.unit}</div>
    ${cityTable(m, y).replace('<details open>', '<details>')}
    ${cityCompare(m, c, y)}
    ${timeBlock(m, c.name, yy => { const v = m.cityValue(c, yy), st = m.id === 'rent' ? c.rent2br_status?.[yy] : null; return { v, why: v == null ? (st === 'F' ? 'suppressed (F)' : m.id === 'csicity' ? 'not published' : 'not surveyed') : '' }; }, y)}
    <p class="step"><b>Vacancy rate</b>, apartments of 6+ units, October · ${c.name}${c2 ? ' vs ' + c2.name : ''}</p>${multiChart([{ label: c.name, c: 'var(--ink-1)', d: vs }, ...(c2 ? [{ label: c2.name, c: 'var(--cmp)', dash: '5 3', d: Object.fromEntries(Object.entries(c2.vacancy).map(([k, v]) => [+k, v])) }] : [])], { y0: 1971, y1: 2025, cur: y, unit: '%', zero: true, h: 120 })}
    <p class="step"><b>Average rent, two-bedroom</b>, current dollars · ${c.name}${c2 ? ' vs ' + c2.name : ''}</p>${multiChart([{ label: c.name, c: 'var(--ink-1)', d: rs }, ...(c2 ? [{ label: c2.name, c: 'var(--cmp)', dash: '5 3', d: Object.fromEntries(Object.entries(c2.rent2br).map(([k, v]) => [+k, v])) }] : [])], { y0: 1987, y1: 2025, cur: y, unit: '$ per month', h: 120 })}
    <p class="fine">${c.place ? `Point placed at ${c.place} (Natural Earth)` : 'Not drawn on the map (no position in the place file used)'}; the survey covers the whole metropolitan area. Rents are not adjusted for inflation.</p>
    <button class="srcrow" data-why="src"><span>Source &amp; method</span><small>CMHC Rental Market Survey via StatCan 34-10-0127, 34-10-0133 →</small></button>`;
}
function cityTable(m, y) {
  const rows = CITIES.map(c => ({ c, v: m.cityValue(c, y), st: m.id === 'rent' ? c.rent2br_status?.[y] : null })).sort((a, b) => (b.v ?? -1) - (a.v ?? -1));
  return `<details open><summary>All ${CITIES.length} areas · ${y}<span class="hint wide">${MAPPED.length} on the map</span></summary><div class="in"><input class="citysearch" type="search" data-cityfilter placeholder="Find a city" aria-label="Find a city"><table>${rows.map(({ c, v, st }) =>
    `<tr class="click ${c.name === state.city ? 'cur' : ''}" data-city="${c.name}"><td>${c.name}${c.xy ? '' : ' ' + STAT.nm}</td><td>${v == null ? (st === 'F' ? STAT.sup : STAT.ns) : m.fmt(v) + (over(m, v) ? `<span class="ovm" title="${over(m, v) > 0 ? 'Above' : 'Below'} the map's colour scale">${OV[over(m, v)]}</span>` : '')}</td></tr>`).join('')}</table>
    <div class="fine">${m.id === 'rent' ? 'Current dollars. F = too unreliable to publish (CMHC); left blank, never estimated.' : m.id === 'csicity' ? 'Police-reported. Canada 2006 = 100. Not a measure of overall safety.' : 'Purpose-built apartments of 6+ units, October survey.'}</div></div></details>`;
}
function flowTable(y) {
  const f = flowStats(y);
  return `<details open><summary>Largest flows, July ${y - 1}–June ${y}<span class="hint">${FLOW_TOP} of ${f.rows.length}</span></summary><div class="in"><table>${f.top.map(([o, d, v]) =>
    `<tr class="click" data-prov="${o}"><td>${NAMES[o]} → ${NAMES[d]}</td><td>${fmtInt(v)}</td></tr>`).join('')}</table>
    <div class="fine">These ${FLOW_TOP} flows are ${Math.round(f.share * 100)}% of all ${fmtInt(f.tot)} moves between provinces and territories that year. Sums of four quarterly estimates; people who move twice are counted twice. Choose a province to see every flow in and out.</div></div></details>`;
}
// ---- comparison: two provinces/territories (or two cities) on the same measure and year
function geoFor(m, g, y) { return (g === 'NT' || g === 'NU') && !m.split(y) ? 'NT+NU' : g; }
function whyMissing(m, g, y) {
  if (m.id === 'rentrel' && g !== 'CAN' && !PROV10.includes(g)) return 'not published for the territories';
  if (['starts', 'comp'].includes(m.id) && !PROV10.includes(g) && g !== 'CAN') return 'no territorial data in this table';
  if (m.id === 'comp' && y > 2022) return 'series ends in 2022';
  if (m.id === 'inc' && ['YT', 'NT', 'NU'].includes(g) && y < 2018) return 'territories published from 2018 only';
  if (m.only && !m.only.includes(y)) return 'census years only';
  if (m.id === 'metro' && DMETRO.no_cma.includes(g)) return 'there is no census metropolitan area here';
  if (m.id === 'metro' && y < DMETRO.years[0]) return 'this series starts in 2001';
  return 'no published value';
}
function cmpRow(m, g, y) {
  const gg = geoFor(m, g, y), v = m.value(gg, y), flags = [];
  if (v != null && isPrelim(m, y)) flags.push('preliminary');
  if (gg === 'NT+NU') flags.push('N.W.T. and Nunavut combined');
  return { g: gg, v, flags, why: v == null ? whyMissing(m, gg, y) : '' };
}
function diffText(m, a, b) {
  if (a.v == null || b.v == null || m.diff === 'none') return '';
  const d = a.v - b.v;
  if (m.diff === 'pp') { const pp = d * ({ vac: 1, chn: 1, o65: 1, u15: 1, metro: 1, urb: 1, gdpg: 1, ur: 1, er: 1, nprsh: 1, bornout: 1, fr: 1, nonoff: 1, wcr: 1, nodoc: 1 }[m.id] ?? 100); return `${NAMES[a.g]} is <b>${Math.abs(pp).toFixed(1)} percentage points</b> ${d >= 0 ? 'higher' : 'lower'}.`; }
  if (m.diff === 'abs') return `Difference: <b>${m.absFmt ? m.absFmt(d) : (d >= 0 ? '+' : '−') + Math.abs(d).toFixed(1)}</b> ${m.unit} (${NAMES[a.g]} minus ${NAMES[b.g]}).`;
  if (b.v === 0) return '';
  const rel = a.v / b.v - 1;
  return `${NAMES[a.g]} is <b>${m.fmt(Math.abs(d)).replace(/^[+−-]/, '')}</b> ${d >= 0 ? 'higher' : 'lower'} (${pct(rel)} relative to ${NAMES[b.g]}).`;
}
function compareBlock(m, g, y) {
  if (m.kind === 'party' || m.kind === 'arcs' || m.kind === 'points' || g === 'CAN') return '';
  const opts = geosFor(m.split(y)).filter(k => k !== g).map(k => `<option value="${k}" ${state.cmp === k ? 'selected' : ''}>${NAMES[k]}</option>`).join('');
  const pick = `<label class="cmppick">Compare with <select data-cmp><option value="">— choose a place —</option>${opts}</select></label>`;
  if (!state.cmp || state.cmp === g) return `<div class="cmp">${pick}</div>`;
  const a = cmpRow(m, g, y), b = cmpRow(m, state.cmp, y);
  const cell = r => `<td>${r.v == null ? `<span class="na">— ${r.why}</span>` : `<b>${m.fmt(r.v)}</b>`}${r.flags.length ? `<div class="fl">${r.flags.join(' · ')}</div>` : ''}</td>`;
  return `<div class="cmp">${pick}
    <table class="cmpt"><thead><tr><th></th><th>${NAMES[a.g]}</th><th><i class="kl dash" style="border-color:var(--cmp)"></i> ${NAMES[b.g]}</th></tr></thead>
    <tbody><tr><td>${m.label}</td>${cell(a)}${cell(b)}</tr><tr><td>Date</td><td colspan="2">${whenOf(m, y)}</td></tr><tr><td>Unit</td><td colspan="2">${m.unit}</td></tr></tbody></table>
    <p class="cmpdiff">${diffText(m, a, b) || (m.diff === 'none' ? '' : 'No difference shown: one of the values is not published.')}</p>
    <p class="fine">Same source and definition for both (${m.src.map(x => registry[x].table_id || registry[x].publisher).join(' + ')}). A difference is an observation, not an explanation. <button class="linkish" data-why="src">Source &amp; method</button></p></div>`;
}
// ---- Then and now: one place, one measure, two published dates
// Options are only years with a published value for this place. No difference across a marked method/survey change
// or a change of geography; current-dollar differences are flagged as not adjusted for inflation.
function timeBlock(m, label, valueAt, y, geoAt) {
  if (m.kind === 'party' || m.kind === 'arcs') return '';
  const yrs = []; for (let yy = m.years[0]; yy <= m.years[1]; yy++) if (yy !== y && (!m.only || m.only.includes(yy)) && valueAt(yy).v != null) yrs.push(yy);
  if (!yrs.length) return '';
  const y2 = state.cmpY && yrs.includes(state.cmpY) ? state.cmpY : null;
  // Few dates (census): one button per published date. Many: a slider that only stops on published dates,
  // with a strip under it showing which years have a value and where a method change falls.
  let pick;
  if (yrs.length <= 6) pick = `<div class="cmppick tpick"><span>Then and now</span><span class="tchips">${yrs.map(yy => `<button data-cmpy="${yy}" class="${y2 === yy ? 'on' : ''}" aria-pressed="${y2 === yy}">${whenOf(m, yy)}</button>`).join('')}</span></div>`;
  else { const a = yrs[0], b = yrs.at(-1), px = yy => ((yy - a) / (b - a) * 100).toFixed(2);
    pick = `<div class="cmppick tpick"><span>Then and now</span><output>${y2 ? whenOf(m, y2) : 'slide to pick another date'}</output>${y2 ? '<button class="linkish" data-cmpy="">clear</button>' : ''}</div>
      <div class="yrs"><input type="range" data-cmpyr min="${a}" max="${b}" step="1" value="${y2 || yrs[Math.floor(yrs.length / 2)]}" data-prev="${y2 || yrs[Math.floor(yrs.length / 2)]}" data-yrs="${yrs.join(',')}" aria-label="Compare ${label} with another date" aria-valuetext="${y2 ? whenOf(m, y2) : 'none chosen'}" class="${y2 ? 'set' : ''}">
      <svg class="avail" viewBox="0 0 100 10" preserveAspectRatio="none" aria-hidden="true">${yrs.map(yy => `<rect x="${px(yy) - 0.35}" y="2" width=".7" height="6" fill="var(--ink-2)"/>`).join('')}${m.breaks.filter(([by]) => by > a && by <= b).map(([by]) => `<rect x="${px(by - 0.5) - 0.25}" y="0" width=".5" height="10" fill="var(--accent)"/>`).join('')}</svg>
      <div class="ends"><span>${a}</span><span>${yrs.length < b - a ? 'ticks = years with a published value' : ''}${m.breaks.some(([by]) => by > a && by <= b) ? `${yrs.length < b - a ? ' · ' : ''}<i class="bk"></i> method change` : ''}</span><span>${b}</span></div></div>`; }
  if (!y2) return `<div class="cmp tcmp">${pick}</div>`;
  const [ya, yb] = [Math.min(y, y2), Math.max(y, y2)], A = valueAt(ya), B = valueAt(yb);
  const brk = m.breaks.filter(([by]) => by > ya && by <= yb), geoChange = geoAt && geoAt(ya) !== geoAt(yb);
  const cell = (r, yy) => `<td>${r.v == null ? `<span class="na">— ${r.why}</span>` : `<b>${m.fmt(r.v)}</b>`}${r.flags?.length ? `<div class="fl">${r.flags.join(' · ')}</div>` : ''}<div class="fl"><button class="linkish" data-why="src">source</button></div></td>`;
  let diff = '';
  if (A.v == null || B.v == null) diff = 'No difference shown: one of the values is not published.';
  else if (brk.length) diff = `No difference shown: ${brk.map(([by, lab]) => lab.includes(String(by)) ? `the ${lab}` : `the ${lab} (${by})`).join(', ')} falls between these dates, so the two values are not directly comparable.`;
  else if (geoChange) diff = 'No difference shown: the area covered changes between these dates.';
  else if (m.diff !== 'none') { const d = B.v - A.v;
    diff = m.diff === 'pp' ? `From ${ya} to ${yb}: <b>${d >= 0 ? '+' : '−'}${Math.abs(d * ({ vac: 1, chn: 1, o65: 1, u15: 1, metro: 1, urb: 1, gdpg: 1, ur: 1, er: 1, nprsh: 1, bornout: 1, fr: 1, nonoff: 1, wcr: 1, nodoc: 1 }[m.id] ?? 100)).toFixed(1)} percentage points</b>.`
      : m.diff === 'abs' ? `From ${ya} to ${yb}: <b>${m.absFmt ? m.absFmt(d) : (d >= 0 ? '+' : '−') + Math.abs(d).toFixed(1)}</b> ${m.unit}.`
      : A.v ? `From ${ya} to ${yb}: <b>${d >= 0 ? '+' : '−'}${m.fmt(Math.abs(d)).replace(/^[+−-]/, '')}</b> (${pct(B.v / A.v - 1)}).` : '';
    if (/current dollars/i.test(m.unit + ' ' + (m.q || ''))) diff += ' Current dollars: not adjusted for inflation.'; }
  return `<div class="cmp tcmp">${pick}
    <table class="cmpt"><thead><tr><th>${label}</th><th>${ya === y2 ? '<i class="kl ring"></i> ' : ''}${whenOf(m, ya)}</th><th>${yb === y2 ? '<i class="kl ring"></i> ' : ''}${whenOf(m, yb)}</th></tr></thead>
    <tbody><tr><td>${m.label}</td>${cell(A, ya)}${cell(B, yb)}</tr><tr><td>Unit</td><td colspan="2">${m.unit}</td></tr>${m.only ? `<tr><td>Timing</td><td colspan="2">Census years only; nothing is shown for the years between.</td></tr>` : ''}</tbody></table>
    <p class="cmpdiff">${diff}</p>
    <p class="fine">Same source and definition at both dates unless noted. A change over time is an observation, not an explanation.</p></div>`;
}
function cityCompare(m, c, y) {
  const opts = CITIES.filter(x => x.name !== c.name).map(x => `<option value="${x.name}" ${state.cmpCity === x.name ? 'selected' : ''}>${x.name}</option>`).join('');
  const pick = `<label class="cmppick">Compare with <select data-cmpcity><option value="">— choose a city —</option>${opts}</select></label>`;
  const c2 = CITIES.find(x => x.name === state.cmpCity && x.name !== c.name);
  if (!c2) return `<div class="cmp">${pick}</div>`;
  const row = (x, mm) => { const v = mm.cityValue(x, y), st = mm.id === 'rent' ? x.rent2br_status?.[y] : null; return { v, why: v == null ? (st === 'F' ? 'suppressed (too unreliable to publish)' : mm.id === 'csicity' ? 'not published this year' : 'not surveyed this year') : '' }; };
  const tr = mm => { const a = row(c, mm), b = row(c2, mm); const cell = r => `<td>${r.v == null ? `<span class="na">— ${r.why}</span>` : `<b>${mm.fmt(r.v)}</b>`}</td>`;
    const d = a.v != null && b.v != null ? (mm.id === 'vac' ? `${Math.abs(a.v - b.v).toFixed(1)} pts ${a.v >= b.v ? 'higher' : 'lower'}` : `${mm.fmt(Math.abs(a.v - b.v))} ${a.v >= b.v ? 'higher' : 'lower'} (${pct(a.v / b.v - 1)})`) : '—';
    return `<tr><td>${mm.label}</td>${cell(a)}${cell(b)}<td>${d}</td></tr>`; };
  return `<div class="cmp">${pick}
    <table class="cmpt"><thead><tr><th>October ${y}</th><th>${c.name}</th><th><i class="kl dash" style="border-color:var(--cmp)"></i> ${c2.name}</th><th>${c.name} vs ${c2.name}</th></tr></thead>
    <tbody>${tr(M.rent)}${tr(M.vac)}</tbody></table>
    <p class="fine">Both from CMHC's Rental Market Survey for the whole metropolitan area. Rents in current dollars, two-bedroom, purpose-built rental only.</p></div>`;
}
function renderPanel() {
  const m = M[state.m], y = state.y;
  if (m.kind === 'points' && state.city) { const html = cityPanel(m, y); if (html) { body.innerHTML = html; return; } }
  let g = state.p || 'CAN';
  if ((g === 'NT' || g === 'NU') && !m.split(y)) g = 'NT+NU';
  const v = m.kind === 'party' ? null : m.value(g, y);
  let big = m.id === 'metro' && DMETRO.no_cma.includes(g) ? '<span class="np">No metropolitan area</span>' : '<span class="np">Not published</span>', sub = m.kind === 'points' && g === 'CAN' ? 'Published for metropolitan areas only; there is no national or provincial figure in this table.'
    : `No value for ${NAMES[g]} for ${whenOf(m, y).replace(/^C/, 'c')}: ${whyMissing(m, g, y)}. Nothing is estimated or filled in.`;
  if (m.kind === 'party') { const e = electionAt(y); const s = e && (g === 'CAN' ? e.seats_total : e.seats_by_province[g === 'NT+NU' ? 'NT' : g]);
    const top = topSeats(s); if (top && top[0] === 'TIE') { big = 'Tied'; sub = `${top[2].map(partyShort).join(' and ')} each won <b>${top[1]}</b> of ${Object.values(s).reduce((a, b) => a + b, 0)} seats`; } else if (top) { big = partyShort(top[0]); sub = `won the most seats: <b>${top[1]}</b> of ${Object.values(s).reduce((a, b) => a + b, 0)}`; } }
  else if (g === 'CAN' && (m.id === 'ipm' || m.id === 'flow')) { big = '—'; sub = 'Moves between provinces cancel out for Canada as a whole. Choose a province to see its net arrivals.'; }
  else if (v != null) {
    big = m.fmt(v); sub = m.unit;
    if (m.id === 'inc' && INC_GRADES[g]?.[y]) sub += ` · <span class="ovm">Statistics Canada quality grade ${INC_GRADES[g][y]} (${GRADE[INC_GRADES[g][y]]}; A is best)</span>`;
    if (g !== 'CAN' && over(m, v)) sub += ` · <span class="ovm">${over(m, v) > 0 ? '▲ above' : '▼ below'} the map’s colour scale (${m.fmt(m.rng[over(m, v) > 0 ? 1 : 0])}); the value is exact</span>`;
    if (g !== 'CAN') { const ranked = geosFor(m.split(y)).map(k => [k, m.value(k, y)]).filter(d => d[1] != null).sort((a, b) => b[1] - a[1]);
      const r = ranked.findIndex(d => d[0] === g) + 1; if (r) sub += ` · ranks <b>${ord(r)}</b> of ${ranked.length}`; }
  }
  const pre = isPrelim(m, y) && v != null;
  let fromto = '';
  if (['pop', 'chg', 'share'].includes(m.id) && popAt(g, y) != null) { const b0 = g === 'NT' || g === 'NU' ? 1991 : 1971;
    if (y > b0) fromto = `<div class="fromto"><div><small>July 1, ${b0}</small><span>${big3(popAt(g, b0))}</span></div><div class="arr">→</div><div><small>July 1, ${y}${pre ? ' · prelim.' : ''}</small><span>${big3(popAt(g, y))}</span></div></div>`; }
  const e = electionAt(y), seats = e && (g === 'CAN' ? e.seats_total : e.seats_by_province[g === 'NT+NU' ? 'NT' : g]);
  const evs = (YEAR_EV[y] || []).filter(x => g === 'CAN' || !x.places?.length || x.places.includes(g));
  const mi = ministryAt(`${y}-07-01`);
  const src = m.src.map(s => registry[s].table_id ? 'StatCan ' + registry[s].table_id : (registry[s].publisher.match(/\(([A-Z]{2,})\)/)?.[1] || registry[s].publisher.split(',')[0])).join(' + ');
  const peek = `<div class="peek"><div>${state.p ? '<button class="back" data-act="canada">← All of Canada</button>' : ''}<h2 class="place">${NAMES[g]}</h2></div>${isPhone() && big !== '—' ? `<div class="peekv">${big}</div>` : ''}</div>`;
  body.innerHTML = `${peek}
    <div class="when">${m.label} · ${whenOf(m, y)}</div>
    <div class="hero" ${big === '—' ? 'hidden' : ''}><div class="v">${big}</div>${pre ? '<button class="chip prelim" data-why="prelim"><i></i>Preliminary</button>' : ''}</div>
    <div class="hero-sub">${sub}</div>
    ${fromto}
    ${m.kind === 'party' || m.kind === 'points' || (g === 'CAN' && ['ipm', 'flow', 'share'].includes(m.id)) ? '' : chartSVG(g, m, state.cmp && state.cmp !== g && g !== 'CAN' ? geoFor(m, state.cmp, y) : null)}
    ${compareBlock(m, g, y)}
    ${timeBlock(m, NAMES[g], yy => cmpRow(m, g, yy), y, yy => geoFor(m, g, yy))}
    ${m.kind === 'points' ? `<p class="fine" style="margin-top:14px">${m.id === 'vac' ? 'Canada figure: CMHC average across census metropolitan areas.' : m.id === 'csicity' ? 'Canada figure: the national index. Provinces are in the “Crime severity” layer.' : 'No national or provincial average is published in this table.'} Choose a city on the map or in the list.</p>${cityTable(m, y)}` : ''}
    ${m.kind === 'arcs' && g === 'CAN' ? flowTable(y) : ''}
    <button class="srcrow" data-why="src"><span>Source &amp; method</span><small>${src} · ${m.tag} →</small></button>
    ${evs.length ? `<details ${isPhone() || m.group === 'Housing and cost of living' ? '' : 'open'}><summary>In ${y}<span class="hint">${evs[0].title}</span></summary><div class="in">${evs.map(x => `<div class="ev"><span class="tag"><i class="m-${x.k}"></i>${{ elec: 'Election result', hist: 'Historical fact', note: 'Data note' }[x.k]}</span><b>${x.title}</b>${fmtDate(x.date)} · ${x.where}.
      <div class="fine">${x.source_url ? `<a href="${x.source_url}" target="_blank" rel="noopener">${x.source}</a>` : x.source}</div></div>`).join('')}</div></details>` : ''}
    ${housingPath(g, y)}
    ${moneyPath(g, y)}
    ${immPath(g, y)}
    <details><summary>Other measures, ${y}<span class="hint">10 measures</span></summary><div class="in">${glance(g, y)}</div></details>
    ${seats ? `<details><summary>Federal seats<span class="hint">${(t => !t ? '' : t[0] === 'TIE' ? `Tied ${t[1]}–${t[1]}` : `${partyShort(t[0])} ${t[1]}`)(topSeats(seats))} · ${e.date.slice(0, 4)}</span></summary><div class="in">
      <div class="seats">${Object.entries(seats).map(([p, n]) => `<span title="${partyShort(p)} ${n}" style="flex:${n};background:${cssc(partyCol(p))}"></span>`).join('')}</div>
      <table>${Object.entries(seats).map(([p, n]) => `<tr><td>${partyShort(p)}</td><td>${n}</td></tr>`).join('')}</table>
      <div class="fine">Seats won in the election of ${fmtDate(e.date)} (ParlInfo). Seats, not vote share.</div></div></details>` : ''}
    ${mi ? `<details><summary>Federal government<span class="hint">${mi.pm}</span></summary><div class="in">${mi.pm}, ${partyShort(mi.party)}. Prime Minister from ${fmtDate(mi.start)}.
      <div class="fine">Shown for historical context only. This atlas does not attribute outcomes to governments.</div></div></details>` : ''}`;
}
body.addEventListener('click', e => {
  const t = e.target.closest('[data-act],[data-m],[data-chart],[data-why],[data-city],[data-prov]'); if (!t) return;
  if (t.dataset.city) { state.city = t.dataset.city; update(); return; }
  if (t.dataset.prov) { state.p = t.dataset.prov; update(); return; }
  if (t.dataset.act === 'canada') { state.p = null; update(); }
  else if (t.dataset.act === 'nocity') { state.city = null; update(); }
  else if (t.dataset.why) openSource(M[state.m], t.dataset.why);
  else if (t.dataset.m) { state.m = t.dataset.m; state.y = clampYear(M[state.m], state.y); update(); }
  else if (t.dataset.chart) { const [y0, y1, l, r, W] = t.dataset.chart.split(',').map(Number); const box = t.ownerSVGElement.getBoundingClientRect();
    state.y = clampYear(M[state.m], Math.round(y0 + ((e.clientX - box.left) / box.width * W - l) / (r - l) * (y1 - y0))); stop(); update(); }
});

body.addEventListener('pointermove', e => { const w = e.target.closest('.chartwrap'); if (w && e.target.classList.contains('hit')) hoverChart(w, chartYear(w, e.clientX)); });
body.addEventListener('pointerleave', () => body.querySelectorAll('.chartwrap').forEach(w => { w.querySelector('.hov')?.setAttribute('visibility', 'hidden'); const ro = w.querySelector('.readout'); if (ro) ro.innerHTML = readout(w.dataset.cid, state.y); }), true);
body.addEventListener('keydown', e => { const w = e.target.closest?.('.chartwrap'); if (!w || !['ArrowLeft', 'ArrowRight'].includes(e.key)) return;
  e.preventDefault(); e.stopPropagation(); const m = M[state.m]; let y = state.y + (e.key === 'ArrowRight' ? 1 : -1);
  if (m.only) { const i = m.only.indexOf(state.y) + (e.key === 'ArrowRight' ? 1 : -1); y = m.only[Math.max(0, Math.min(m.only.length - 1, i))]; }
  state.y = clampYear(m, y); stop(); update(); body.querySelector('.chartwrap svg')?.focus(); });
function snapYr(el) { const ys = el.dataset.yrs.split(',').map(Number), raw = +el.value, prev = +el.dataset.prev; let v = raw;
  if (!ys.includes(raw)) { const dir = raw >= prev ? 1 : -1, ahead = ys.filter(yy => dir > 0 ? yy > raw : yy < raw);
    v = ahead.length ? (dir > 0 ? ahead[0] : ahead.at(-1)) : ys.reduce((b, yy) => Math.abs(yy - raw) < Math.abs(b - raw) ? yy : b); }
  el.value = v; el.dataset.prev = v; return v; }
body.addEventListener('click', e => { const b = e.target.closest('button[data-cmpy]'); if (!b) return; state.cmpY = +b.dataset.cmpy && state.cmpY !== +b.dataset.cmpy ? +b.dataset.cmpy : null; update(); });
body.addEventListener('input', e => { if (e.target.matches('[data-cmpyr]')) { const v = snapYr(e.target), o = e.target.closest('.tcmp').querySelector('output'); if (o) o.textContent = whenOf(M[state.m], v); e.target.classList.add('set'); return; }
  if (e.target.matches('[data-cityfilter]')) { const q = e.target.value.trim().toLowerCase();
  body.querySelectorAll('tr[data-city]').forEach(tr => tr.hidden = q && !tr.dataset.city.toLowerCase().includes(q)); } });
body.addEventListener('change', e => { if (e.target.matches('[data-cmp]')) { state.cmp = e.target.value || null; update(); }
  if (e.target.matches('[data-cmpyr]')) { state.cmpY = snapYr(e.target); update(); body.querySelector('[data-cmpyr]')?.focus(); }
  if (e.target.matches('[data-cmpcity]')) { state.cmpCity = e.target.value || null; update(); } });
// phone sheet: collapsed (year + place), middle, expanded; drag or tap the grip
const sheet = document.getElementById('sheet');
const SNAP = () => [PEEK, Math.round(innerHeight * 0.45), Math.round(innerHeight * 0.88)];
var sheetState = 0;
function sheetH() { return SNAP()[sheetState]; }
function setSheet(i) { const was = sheetState; sheetState = i; sheet.dataset.state = i; window.__sheetH = SNAP()[i]; document.body.classList.toggle('sheet-up', i > 0);
  if (isPhone() && was !== i && window.READY && !userMoved) { view = { ...view, ...fitView(), transitionDuration: 350, transitionInterpolator: new deck.LinearInterpolator(['target', 'zoom']) }; theDeck.setProps({ viewState: view }); } sheet.style.setProperty('--sheet-h', SNAP()[i] + 'px'); document.body.style.setProperty('--sheet-h', SNAP()[i] + 'px'); placeCtl(); }
function placeCtl() { const hide = isPhone() && sheetState === 2 ? 'hidden' : ''; document.getElementById('mapctl').style.visibility = hide; const vb = document.getElementById('viewbar'); if (vb) vb.style.visibility = hide; }
{ let y0 = null, h0 = 0;
  const grip = document.getElementById('grip');
  const down = e => { if (!isPhone()) return; y0 = e.clientY; h0 = sheet.offsetHeight; sheet.classList.add('dragging'); e.target.setPointerCapture?.(e.pointerId); };
  const move = e => { if (y0 == null) return; sheet.style.setProperty('--sheet-h', Math.max(PEEK, Math.min(innerHeight * 0.92, h0 + y0 - e.clientY)) + 'px'); };
  const up = e => { if (y0 == null) return; sheet.classList.remove('dragging'); const h = sheet.offsetHeight, moved = Math.abs(e.clientY - y0) > 6; y0 = null;
    if (!moved) return setSheet((sheetState + 1) % 3);
    const s = SNAP(); setSheet(s.reduce((bi, v, i) => Math.abs(v - h) < Math.abs(s[bi] - h) ? i : bi, 0)); };
  grip.addEventListener('pointerdown', down); addEventListener('pointermove', move); addEventListener('pointerup', up); }

// ---------------------------------------------------------------- source / caveat drawer
const drawer = document.getElementById('drawer');
const WHY = {
  postc: ['Postcensal estimate', `Population estimates from July ${POSTCENSAL_FROM} onward are built forward from the 2021 Census. Statistics Canada describes them as final or updated postcensal, and will revise them to "intercensal" estimates after the 2026 Census is processed. Figures before July ${POSTCENSAL_FROM} are final.`],
  prelim: ['Preliminary estimate', 'Statistics Canada publishes a first estimate and revises it as census, immigration and vital-statistics data arrive. Population estimates from July 1, 2026 and components of change for July 2025 to June 2026 are preliminary; they can move noticeably.'],
  ntnu: ['Northwest Territories and Nunavut combined', 'Before July 1991, Statistics Canada reports one figure for the Northwest Territories including what is now Nunavut. The map shows them as one region for those dates. Changes for each territory are measured from July 1991.'],
  seats: ['Two seats reconciled', 'The Library of Parliament file retrieved for this project lists 341 of the 343 members elected on April 28, 2025. Vancouver Quadra (Liberal) and Fundy Royal (Conservative) were missing and have been added from Elections Canada’s Official Voting Results, Table 11. The source file itself is unchanged; the reconciliation is recorded in the project registry.'],
  cover: ['Coverage', ''],
};
const FORMULA = {
  chg: 'population(July 1, year) ÷ population(July 1, 1971) − 1; NT and NU from July 1991', rate: 'population(July 1, year) ÷ population(July 1, year − 1) − 1',
  dens: 'population(July 1, year) ÷ land area (2021 Census)', share: 'population ÷ Canada population, same date',
  nat: '(births − deaths, July–June) ÷ population at the start of the period × 1,000', imm: 'immigrants ÷ population at the start of the period × 1,000',
  npr: 'net non-permanent residents ÷ population at the start of the period × 1,000', emi: 'net emigration ÷ population at the start of the period × 1,000',
  ipm: 'net interprovincial migration ÷ population at the start of the period × 1,000',
  starts: 'housing starts in calendar year ÷ population on July 1 of that year × 1,000', comp: 'housing completions in calendar year ÷ population on July 1 of that year × 1,000',
  hhg: 'private households on July 1, year ÷ private households on July 1, 2006 − 1',
  rentrel: '(CPI rent, year ÷ CPI rent, 2019) ÷ (CPI all-items, year ÷ CPI all-items, 2019) − 1',
};
const COVER = {
  comp: 'CMHC table 34-10-0126 publishes completions to 2022 only (starts continue to 2025). The line and map stop at 2022 and are not extended. No territorial data.',
  chn: 'Census of Population, 2016 and 2021 only; there are no annual values in between and none are estimated. Percent of persons (not households) living in households examined for core housing need. On-reserve, farm and zero-income households are not examined. 2021 income refers to 2020, when temporary pandemic supports lowered the share of income spent on shelter; Statistics Canada attributes much of the 2016→2021 decline to them.',
  hhg: 'Private households from Table 17-10-0159, 2006–2025; 2025 is preliminary. All provinces and territories are covered.',
  inc: 'Median after-tax income is published for the provinces from 1976 and for the territories only from 2018. Earlier territorial years are shown as no data. Series breaks in 1993 and 2012 (survey changes).',
  starts: 'CMHC table 34-10-0126 covers Canada and the ten provinces only. The territories are shown dimmed as “no data”, not as zero. Completions in this table end in 2022; starts continue to 2025.',
  vac: `CMHC publishes vacancy for census metropolitan areas, not provinces. ${MAPPED.length} areas are mapped at their core city; ${HCITY.unplaced.map(x => x.split(',')[0]).join(', ')} are not in the place file used for positions and are listed but not drawn. Each area enters the series in a different year.`,
  rent: `CMHC average rents are published for centres of 10,000+, not provinces. Two-bedroom units in row and apartment structures of 3+ units, current dollars. Values flagged “too unreliable to publish” (F) are left blank. ${MAPPED.length} metropolitan areas are drawn; ${CITIES.length - MAPPED.length} more are listed in the panel.`,
  csi: 'Statistics Canada publishes the index for Canada, provinces, territories and policing-based metropolitan areas. 1998 Northwest Territories includes Nunavut, so the two are shown together that year. Reporting changes can move a series: the 2018 “founded incident” definition update, and British Columbia’s 2019 classification standards.',
  vcsi: 'Same coverage and reporting breaks as the overall index. Violent offences only.',
  wcr: 'Solved means a charge was laid or recommended, or police cleared the incident another way (for example, the accused died or the complainant declined to proceed). Weighted by seriousness, like the index.',
  csicity: `Police-service metropolitan areas, which do not always match census boundaries. ${Object.keys(ECRIME.cma).length} areas are published; the ones the explorer can place on the map are drawn. Oshawa (Durham) is not in this table.`,
  rentrel: 'Statistics Canada replaced its rent method in January 2019 (matched units → a hedonic model on Labour Force Survey rents), so this layer starts from 2019. The rent index covers all tenants (new leases, renewals and mid-lease), so it rises more slowly than asking rents for vacant units. Provinces only: the territories have city indexes (Whitehorse, Yellowknife, Iqaluit).',
};
function openSource(m, why = 'src') {
  const w = why === 'cover' ? ['Coverage', COVER[m.id] || ''] : WHY[why];
  document.getElementById('drawer-body').innerHTML = (w ? `<div style="color:var(--ink-3);font-size:13px">About this view</div><h2>${w[0]}</h2><p style="color:var(--ink-2);line-height:1.55">${w[1]}</p><hr style="border:0;border-top:1px solid var(--hairline);margin:20px 0">` : '') +
    `<div style="color:var(--ink-3);font-size:13px">${m.tag}</div><h2>${m.label}</h2><p style="color:var(--ink-2);line-height:1.5;margin:0">${m.q}</p>` +
    `<dl><dt>Years shown</dt><dd>${m.only ? m.only.join(' and ') + ' only' : m.years[0] + '–' + m.years[1]}</dd>${FORMULA[m.id] ? `<dt>Formula</dt><dd>${FORMULA[m.id]}</dd>` : ''}${COVER[m.id] ? `<dt>Coverage</dt><dd>${COVER[m.id]}</dd>` : ''}</dl>` +
    m.src.map(id => { const s = registry[id]; return `<dl><dt>Publisher</dt><dd>${s.publisher}</dd><dt>Dataset</dt><dd>${s.title}${s.table_id ? ` (Table ${s.table_id})` : ''}</dd>
      <dt>Link</dt><dd><a href="${s.landing_url}" target="_blank" rel="noopener">${s.landing_url}</a></dd>
      ${s.reporting_period ? `<dt>Frequency</dt><dd>${s.reporting_period}</dd>` : ''}${s.coverage ? `<dt>Geography</dt><dd>${s.coverage}</dd>` : ''}${s.release_in_file ? `<dt>Release</dt><dd>${s.release_in_file}</dd>` : ''}
      <dt>Retrieved</dt><dd>${s.retrieved}</dd><dt>Licence</dt><dd>${s.licence_url ? `<a href="${s.licence_url}" target="_blank" rel="noopener">${s.licence}</a>` : s.licence}</dd></dl>
      ${(s.methodology_notes || []).length ? `<details><summary>Method notes<span class="hint">${s.methodology_notes.length}</span></summary><ul>${s.methodology_notes.map(n => `<li>${n}</li>`).join('')}</ul></details>` : ''}
      ${(s.limitations || []).length ? `<details><summary>Limitations<span class="hint">${s.limitations.length}</span></summary><ul>${s.limitations.map(n => `<li>${n}</li>`).join('')}</ul></details>` : ''}
      <details><summary>File fingerprint<span class="hint">SHA-256</span></summary><div class="in" style="font-family:var(--font-mono);font-size:12px;word-break:break-all">${s.sha256 || '—'}</div></details>`; }).join('') +
    (TX === 'relief' && registry.naturalearth_sr50m ? (r => `<hr style="border:0;border-top:1px solid var(--hairline);margin:20px 0"><div style="color:var(--ink-3);font-size:13px">Map surface · context only</div><h2>Shaded relief</h2>
      <p style="color:var(--ink-2);line-height:1.55">Generalised physical geography drawn underneath the data. It is not “${m.label}” or any other statistic, and it does not change the position, size or colour of any data mark. It can be switched off in Colours and map surface.</p>
      <dl><dt>Publisher</dt><dd>${r.publisher}</dd><dt>Dataset</dt><dd>${r.title}</dd><dt>Link</dt><dd><a href="${r.landing_url}" target="_blank" rel="noopener">${r.landing_url}</a></dd><dt>Detail</dt><dd>${r.coverage || ''}</dd><dt>Retrieved</dt><dd>${r.retrieved}</dd><dt>Licence</dt><dd>${r.licence}</dd></dl>
      <details><summary>Limitations<span class="hint">${(r.limitations || []).length}</span></summary><ul>${(r.limitations || []).map(n => `<li>${n}</li>`).join('')}</ul></details>`)(registry.naturalearth_sr50m) : '');
  drawer.showModal();
}
function openEvent(e) {
  document.getElementById('drawer-body').innerHTML = `<div style="color:var(--ink-3);font-size:13px">${e.tag.replace(/_/g, ' ')}</div><h2>${e.title}</h2><div style="color:var(--ink-2)">${fmtDate(e.date)} · ${e.where}</div>
    <p style="line-height:1.55">${e.body}</p><p style="font-size:14px">Source: ${e.source_url ? `<a href="${e.source_url}" target="_blank" rel="noopener">${e.source}</a>` : e.source}</p>`;
  drawer.showModal();
}

// ---------------------------------------------------------------- update
function timelineCtx(y) {
  const mi = ministryAt(`${y}-07-01`), evs = YEAR_EV[y] || [];
  const ev = evs.length ? `<div class="evl"><i class="m-${evs[0].k}"></i>${evs[0].title}${evs.length > 1 ? ` <span style="color:var(--ink-3)">+${evs.length - 1} more</span>` : ''}</div>` : '';
  document.getElementById('tl-ctx').innerHTML = `${ev}<div>${T(`Prime Minister on July 1, ${y}`, `Premier ministre au 1er juillet ${y}`)}: <b>${mi ? `${mi.pm}` : '—'}</b>${mi ? ` (${partyShort(mi.party)})` : ''}</div>`;
  document.getElementById('mev').innerHTML = evs.length ? `<span class="evl"><i class="m-${evs[0].k}" style="display:inline-block;width:7px;height:7px;margin-right:6px"></i>${evs[0].title}</span>` : (mi ? `Prime Minister: ${mi.pm} (${partyShort(mi.party)})` : '');
  document.querySelectorAll('#tl-era span').forEach(s => { const m = ERAS[+s.dataset.i]; s.classList.toggle('now', m === mi); });
  document.querySelectorAll('#tl-ev i').forEach(i => i.classList.toggle('off', +i.dataset.y > y));
}
function update() {
  const m = M[state.m];
  if (state.wipe) { if (m.kind !== 'fill') { state.wipe = null; document.querySelector('[data-act=wipe]')?.classList.remove('on'); } setTimeout(() => state.wipe && wipeAt(state.wipe.sx), 0); }
  state.y = clampYear(m, state.y);
  if (state.lens) paintLens();
  const p = ((state.y - YMIN) / span * 100) + '%';
  for (const r of [yr, myr]) { r.value = state.y; r.style.setProperty('--p', p); }
  document.getElementById('tl-year').textContent = state.y; document.getElementById('myear-l').textContent = state.y;
  document.body.classList.toggle('k-party', m.kind === 'party');
  drawNav(); document.querySelectorAll('.opt').forEach(b => b.classList.toggle('on', b.dataset.m === state.m));
  theDeck.setProps({ layers: layers() });
  reading(m); renderPanel(); timelineCtx(state.y); writeHash(); placeCtl(); if (typeof drawTool === 'function' && window.__toolReady) drawTool();
  document.body.classList.toggle('story-on', state.story != null);
  { const c = document.querySelector('.storycard'); if (c && !isPhone()) c.style.maxHeight = Math.max(170, innerHeight - c.getBoundingClientRect().top - 124) + 'px'; }
  if (!STUDIO && isPhone() && !userMoved) { const f = fitView(); if (Math.abs(f.zoom - view.zoom) > 0.01 || Math.abs(f.target[1] - view.target[1]) > 5 || Math.abs(f.rotationX - view.rotationX) > 1) { view = { ...view, ...f }; theDeck.setProps({ viewState: view }); } }
}
drawEras();
setSheet(Q.get('sheet') ? +Q.get('sheet') : 0);
view = { ...view, ...fitView() }; theDeck.setProps({ viewState: view });
update();
// ================================================================ flagship story: population change
// Every number in the story text is computed from the loaded data when the card is drawn; nothing is typed in by hand.
const mil = n => (n / 1e6).toFixed(1) + ' million';
const canSeries = id => { const m = M[id], o = []; for (let y = m.years[0]; y <= m.years[1]; y++) { const v = m.value('CAN', y); if (v != null) o.push([y, v]); } return o; };
const STORY = { id: 'population-1971-' + YMAX, title: `How Canada’s population changed, 1971–${YMAX}`, chapters: [
  { m: 'pop', y: () => YMAX, t: () => `From ${Math.round(popAt('CAN', 1971) / 1e6)} million to ${Math.round(popAt('CAN', YMAX) / 1e6)} million`,
    text: () => { const a = popAt('CAN', 1971), b = popAt('CAN', YMAX); return `On July 1, 1971, Canada had <b>${mil(a)}</b> people. On July 1, ${YMAX}, it had <b>${mil(b)}</b>: ${mil(b - a)} more, an increase of ${Math.round((b / a - 1) * 100)}%. Each column is one province or territory, and its height is its population.`; },
    limit: () => `These are Statistics Canada’s annual estimates for July 1, not census counts. ${YMAX} is preliminary, and ${POSTCENSAL_FROM}–${YMAX - 1} will be revised after the 2026 Census.` },
  { m: 'chg', y: () => YMAX, t: () => 'Growth was uneven',
    text: () => { const r = PROV10.map(g => [g, M.chg.value(g, YMAX)]).sort((a, b) => b[1] - a[1]), c = M.chg.value('CAN', YMAX), n = r.filter(x => x[1] > c).length;
      return `Since 1971, ${NAMES[r[0][0]]}’s population grew <b>${pct(r[0][1])}</b>, the most of any province. ${NAMES[r.at(-1)[0]]}’s grew <b>${pct(r.at(-1)[1])}</b>, the least. ${n} of the ten provinces grew faster than Canada as a whole (${pct(c)}).`; },
    limit: () => 'The territories are measured from 1991, when separate figures begin, so they are not comparable with the provinces on this map. A percentage does not say why a place grew.' },
  { m: 'share', y: () => YMAX, t: () => 'The balance between provinces shifted',
    text: () => { const sh = (g, y) => popAt(g, y) / popAt('CAN', y) * 100, d = PROV10.map(g => [g, sh(g, YMAX) - sh(g, 1971)]).sort((a, b) => b[1] - a[1]), G = d[0][0], L = d.at(-1)[0], fewer = PROV10.filter(g => popAt(g, YMAX) < popAt(g, 1971));
      return `In 1971, ${NAMES[L]} was home to <b>${sh(L, 1971).toFixed(1)}%</b> of Canadians; in ${YMAX}, <b>${sh(L, YMAX).toFixed(1)}%</b>. Over the same years ${NAMES[G]} went from ${sh(G, 1971).toFixed(1)}% to ${sh(G, YMAX).toFixed(1)}%. ${fewer.length ? `${fewer.map(g => NAMES[g]).join(' and ')} had fewer people in ${YMAX} than in 1971.` : `Every province had more people in ${YMAX} than in 1971, so a falling share here means slower growth, not decline.`}`; },
    limit: () => 'Shares always add to 100%, so one province’s gain is arithmetic, not a transfer of people from another.' },
  { m: 'dens', y: () => YMAX, t: () => 'A large country, thinly settled on average',
    text: () => { const r = PROV.map(g => [g, M.dens.value(g, YMAX)]).sort((a, b) => b[1] - a[1]), f = v => v < 1 ? v.toFixed(2) : v.toFixed(1);
      return `${NAMES[r[0][0]]} had <b>${f(r[0][1])}</b> people for every square kilometre of land in ${YMAX}; ${NAMES[r.at(-1)[0]]} had <b>${f(r.at(-1)[1])}</b>. For Canada as a whole the figure was ${f(M.dens.value('CAN', YMAX))}.`; },
    limit: () => 'An average over each whole province or territory, using 2021 Census land area for every year. It hides how concentrated settlement is inside each one. Colours use a logarithmic scale.' },
  { m: 'rate', t: () => 'Not every year was growth',
    pick: () => { let n = 0, tot = 0, min = [null, null, 0]; const by = {}; for (const g of PROV10) for (let y = 1972; y <= YMAX; y++) { const v = M.rate.value(g, y); if (v == null) continue; tot++; if (v < 0) { n++; by[g] = (by[g] || 0) + 1; } if (v < min[2]) min = [g, y, v]; }
      const most = Object.entries(by).sort((a, b) => b[1] - a[1])[0]; return { n, tot, min, most }; },
    y() { return this.pick().min[1]; }, p() { return this.pick().min[0]; },
    text() { const k = this.pick(); return `Between 1972 and ${YMAX}, a province’s population fell from one July to the next in <b>${k.n}</b> of ${k.tot} cases. ${NAMES[k.most[0]]} accounts for ${k.most[1]} of them. The largest one-year fall was in ${NAMES[k.min[0]]} in ${k.min[1]}: <b>${pct(k.min[2], 1)}</b>.`; },
    limit: () => 'A one-year change is a small difference between two estimates, so it is the figure most affected by later revisions.' },
  { m: 'flow', y: () => M.flow.years[1], t: () => 'Moving between provinces',
    text: () => { const y = M.flow.years[1], rows = (flows.data[String(y - 1)] || []).slice().sort((a, b) => b[2] - a[2]), tot = rows.reduce((a, r) => a + r[2], 0); let up = 0, dn = 0, n = 0;
      for (let yy = 1972; yy <= YMAX; yy++) { const c = compAt('AB', yy); if (c?.net_interprovincial == null) continue; n++; c.net_interprovincial > 0 ? up++ : c.net_interprovincial < 0 ? dn++ : 0; }
      return `In the twelve months to June 30, ${y}, <b>${fmtInt(tot)}</b> moves between provinces and territories were recorded. The largest single stream was <b>${fmtInt(rows[0][2])}</b> moves from ${NAMES[rows[0][0]]} to ${NAMES[rows[0][1]]}. Over ${n} years of records, Alberta gained people from the rest of Canada in ${up} years and lost them in ${dn}.`; },
    limit: () => 'These are moves, not people: someone who moves twice in a year is counted twice. The national map draws the twelve largest streams; choose a province to see all of its flows.' },
  { m: 'imm', t: () => 'Arrivals from other countries',
    pick: () => { const s = canSeries('imm'); return { hi: s.reduce((a, b) => b[1] > a[1] ? b : a), lo: s.reduce((a, b) => b[1] < a[1] ? b : a), last: s.at(-1) }; },
    y() { return this.pick().hi[0]; },
    text() { const k = this.pick(), per = y => `${y - 1}/${String(y).slice(2)}`; return `Canada admitted <b>${k.hi[1].toFixed(1)}</b> immigrants for every 1,000 residents in ${per(k.hi[0])}, the highest rate in this record, and ${k.lo[1].toFixed(1)} in ${per(k.lo[0])}, the lowest. In the latest year, ${per(k.last[0])}, the rate was ${k.last[1].toFixed(1)}.`; },
    limit: () => 'Counts new permanent residents only. Temporary residents are a separate layer. Rates are per 1,000 residents at the start of each July-to-June year, so large and small provinces can be compared.' },
  { m: 'npr', t: () => 'Temporary residents',
    pick: () => { const s = canSeries('npr'); return { hi: s.reduce((a, b) => b[1] > a[1] ? b : a), lo: s.reduce((a, b) => b[1] < a[1] ? b : a), last: s.at(-1) }; },
    y() { return this.pick().hi[0]; },
    text() { const k = this.pick(), per = y => `${y - 1}/${String(y).slice(2)}`; return `The net change in temporary residents (permit holders and asylum claimants) was highest in ${per(k.hi[0])}, at <b>${signed(k.hi[1])}</b> per 1,000 residents, and lowest in ${per(k.lo[0])}, at <b>${signed(k.lo[1])}</b>. In the latest year, ${per(k.last[0])}, it was ${signed(k.last[1])}.`; },
    limit: () => 'A net figure: arrivals minus departures and changes of status. The latest year is preliminary.' },
  { m: 'nat', y: () => YMAX, t: () => 'Births minus deaths',
    text: () => { const s = canSeries('nat'), neg = PROV10.filter(g => M.nat.value(g, YMAX) < 0), per = y => `${y - 1}/${String(y).slice(2)}`;
      return `In ${per(s[0][0])}, births exceeded deaths by <b>${s[0][1].toFixed(1)}</b> per 1,000 residents across Canada. In ${per(s.at(-1)[0])} the figure was <b>${signed(s.at(-1)[1])}</b>. ${neg.length ? `In ${neg.length} of the ten provinces, deaths outnumbered births that year: ${neg.map(g => NAMES[g]).join(', ')}.` : 'In every province births still outnumbered deaths that year.'}`; },
    limit: () => 'Natural increase only; it leaves out all migration. The latest year is preliminary.' },
  { m: 'metro', y: () => DMETRO.years[1], t: () => 'More people in the big metropolitan areas',
    text: () => { const [a, b] = DMETRO.years, sh = y => DMETRO.data.CAN[y].cma / DMETRO.data.CAN[y].total * 100, top = Object.entries(DMETRO.cmas).map(([n, c]) => [n, c.pop[b]]).sort((x, y) => y[1] - x[1]).slice(0, 3), t3 = top.reduce((q, x) => q + x[1], 0);
      return `In ${a}, <b>${sh(a).toFixed(1)}%</b> of people in Canada lived in a census metropolitan area. In ${b}, <b>${sh(b).toFixed(1)}%</b> did. The three largest (${top.map(x => x[0]).join(', ')}) together had <b>${mil(t3)}</b> residents in ${b}, ${(t3 / DMETRO.data.CAN[b].total * 100).toFixed(1)}% of the country. An older census measure, with a different definition, put the urban share at ${DURB.data.CAN[DURB.years[0]]}% in ${DURB.years[0]} and ${DURB.data.CAN[DURB.years.at(-1)]}% in ${DURB.years.at(-1)}.`; },
    limit: () => `A metropolitan area includes suburbs and some rural land, and today’s boundaries are applied to every year back to ${DMETRO.years[0]}, so this shows growth inside fixed areas, not the areas spreading. ${DMETRO.years[1]} is preliminary. The two measures in this card should not be joined into one line.` },
  { m: 'age', y: () => AGE_YEARS[1], t: () => 'An older population',
    text: () => { const [a, b] = AGE_YEARS, A = ageAt('CAN', a), B = ageAt('CAN', b), r = PROV10.map(g => [g, ageAt(g, b).median]).sort((x, y) => y[1] - x[1]), pc = (v, k) => (v[k] / v.total * 100).toFixed(1);
      return `Half of Canadians were younger than <b>${A.median}</b> in ${a}. In ${b} the median age was <b>${B.median}</b>. People 65 and over went from ${pc(A, 'o65')}% of the population to <b>${pc(B, 'o65')}%</b>; children under 15 went from ${pc(A, 'u15')}% to <b>${pc(B, 'u15')}%</b>. Among the provinces, ${NAMES[r[0][0]]} had the highest median age in ${b} (${r[0][1]}) and ${NAMES[r.at(-1)[0]]} the lowest (${r.at(-1)[1]}).`; },
    limit: () => `Annual estimates for July 1. ${AGE_YEARS[1]} is preliminary and ${POSTCENSAL_FROM}–${AGE_YEARS[1] - 1} will be revised after the 2026 Census. The territories are younger than every province; choose one on the map to see it.` },
  { m: 'pop', y: () => YMAX, t: () => 'What this story leaves out',
    text: () => `This story describes how many people there are, where they live, how they arrived and how old they are. It does not explain why any of it happened, and it stops at the provincial level: it has no map of individual cities’ populations and nothing on language, origin or Indigenous identity. Everything shown comes from Statistics Canada tables 17-10-0009, 17-10-0008, 17-10-0045, 17-10-0005, 17-10-0148 and 17-10-0118, and 2021 Census land areas.`,
    limit: () => 'Open “Source & method” on any layer for the table, licence, retrieval date and limitations.' },
] };
function openStory(i) { const n = STORY.chapters.length; if (i < 0 || i >= n) return; const ch = STORY.chapters[i]; state.story = i; state.q = null; state.navQ = false; state.m = ch.m;
  state.y = clampYear(M[ch.m], ch.y ? ch.y() : YMAX); state.p = ch.p ? ch.p() : null; state.city = null; state.cmp = null; state.cmpY = null; document.getElementById('layer-sheet').classList.remove('open'); update(); }
function storyCard() { const i = state.story, ch = STORY.chapters[i]; if (!ch || state.m !== ch.m) { state.story = null; return ''; } const n = STORY.chapters.length;
  return `<div class="pathcard storycard"><div class="pq"><span><small>${STORY.title} · ${i + 1} of ${n}</small>${ch.t()}</span><button class="x" data-storygo="x" aria-label="Leave the story">×</button></div>
    <p>${ch.text()}</p><p class="lim"><b>Keep in mind.</b> ${ch.limit()}</p>
    <div class="prel">${i > 0 ? `<button class="chip" data-storygo="${i - 1}">← Back</button>` : ''}${i < n - 1 ? `<button class="chip on" data-storygo="${i + 1}">Next: ${STORY.chapters[i + 1].t()} →</button>` : `<button class="chip on" data-storygo="x">Explore on your own →</button>`}</div></div>`; }
if (Q.get('story') != null && !STUDIO) setTimeout(() => openStory(+Q.get('story') || 0), 0);

// ================================================================ Timelapse Studio
// One configuration object describes a timelapse completely (layer, place, period, camera, text). The same object drives
// the in-browser preview and the frame-exact renderer (render/timelapse.py), so an export can always be reproduced.
const b64e = o => btoa(unescape(encodeURIComponent(JSON.stringify(o)))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const b64d = t => JSON.parse(decodeURIComponent(escape(atob(t.replace(/-/g, '+').replace(/_/g, '/')))));
function defaultAnnotations(m, a, b) { const out = [];
  if (['pop', 'chg', 'share', 'dens', 'rate'].includes(m.id)) { for (const T of [25, 30, 35, 40, 45, 50]) { let y = null; for (let yy = Math.max(a, 1972); yy <= b; yy++) if (popAt('CAN', yy) >= T * 1e6 && popAt('CAN', yy - 1) < T * 1e6) { y = yy; break; } if (y) out.push({ year: y, text: `Canada passes ${T} million people (July 1 estimate)` }); }
    if (a < 1991 && b >= 1991) out.push({ year: 1991, text: 'Northwest Territories and Nunavut are shown separately from 1991' }); }
  for (const [y, lab] of m.breaks || []) if (y > a && y <= b) out.push({ year: y, text: `Method change: ${lab}. Compare across it with care` });
  if (isPrelim(m, b)) out.push({ year: b, text: `${b} is a preliminary estimate` });
  return out.sort((x, y) => x.year - y.year); }
function studioConfig(over = {}) { const m = M[over.layer || state.m], [a, b] = m.years, place = 'place' in over ? over.place : state.p;
  return { version: 1, id: `${m.id}${place ? '-' + enc(place) : ''}-${a}-${b}`, title: m.label, subtitle: m.q, layer: m.id, place: place || null, from: a, to: b, fps: 30, intro: 2.5, perYear: 0.6, outro: 5,
    camera: 'push', motion: 'smooth', format: '16x9', theme: PAL, surface: TX, annotations: defaultAnnotations(m, a, b), credit: 'The Canadian Data Project', ...over }; }
document.addEventListener('click', e => { if (!e.target.closest('[data-studio-open]')) return; const c = studioConfig(), m = M[c.layer]; let d = document.getElementById('studiodlg');
  if (!d) { d = document.createElement('dialog'); d.id = 'studiodlg'; document.getElementById('app').appendChild(d); }
  d.innerHTML = `<form method="dialog" class="sform"><h2>Make a timelapse</h2><p class="fine">${m.label}${c.place ? ' · ' + NAMES[c.place] : ' · all of Canada'}. The preview and the exported video are drawn from the same configuration, so an export can be reproduced exactly.</p>
    <label>Title<input name="title" value="${c.title.replace(/"/g, '&quot;')}"></label><label>Subtitle<input name="subtitle" value="${c.subtitle.replace(/"/g, '&quot;')}"></label>
    <div class="two"><label>From<input name="from" type="number" min="${m.years[0]}" max="${m.years[1]}" value="${c.from}"></label><label>To<input name="to" type="number" min="${m.years[0]}" max="${m.years[1]}" value="${c.to}"></label></div>
    <div class="two"><label>Seconds per year<select name="perYear"><option value="0.4">0.4 (fast)</option><option value="0.6" selected>0.6</option><option value="1">1.0 (slow)</option></select></label>
      <label>Camera<select name="camera"><option value="push">Slow push-in</option><option value="static">Still</option><option value="pan">Pan west to east</option><option value="orbit">Gentle turn</option></select></label></div>
    <label>Motion between years<select name="motion"><option value="smooth">Smooth (marks glide; figures stay published values)</option><option value="stepped">Stepped (jump from year to year)</option></select></label>
    <label>Format<select name="format"><option value="16x9">Landscape 1920 × 1080 (YouTube, X)</option><option value="9x16">Vertical 1080 × 1920 (Shorts, X, Reels)</option></select></label>
    <label>Notes on screen, one per line as “year: text”<textarea name="ann" rows="5">${c.annotations.map(a => `${a.year}: ${a.text}`).join('\n')}</textarea></label>
    <p class="fine" id="studio-len"></p>
    <div class="acts"><button type="button" data-studio="preview" class="pri">Preview</button><button type="button" data-studio="save">Download configuration</button><button value="cancel">Close</button></div>
    <p class="fine">To export the video from a saved configuration: <code>python3 render/timelapse.py &lt;configuration&gt;.json</code>. Every figure on screen is a published value. With “Smooth” motion, columns and colours glide between years as animation; “Stepped” jumps from year to year.</p></form>`;
  const read = () => { const f = new FormData(d.querySelector('form')), from = Math.max(m.years[0], Math.min(m.years[1], +f.get('from'))), to = Math.max(from, Math.min(m.years[1], +f.get('to')));
    const ann = String(f.get('ann')).split('\n').map(l => l.match(/^\s*(\d{4})\s*:\s*(.+)$/)).filter(Boolean).map(x => ({ year: +x[1], text: x[2].trim() })).filter(a => a.year >= from && a.year <= to);
    return studioConfig({ layer: m.id, place: c.place, title: f.get('title'), subtitle: f.get('subtitle'), from, to, perYear: +f.get('perYear'), camera: f.get('camera'), motion: f.get('motion'), format: f.get('format'), annotations: ann, id: `${m.id}${c.place ? '-' + enc(c.place) : ''}-${from}-${to}${f.get('format') === '9x16' ? '-vertical' : ''}` }); };
  const len = () => { const k = read(); let n = 0; for (let y = k.from; y <= k.to; y++) if (!m.only || m.only.includes(y)) n++; d.querySelector('#studio-len').textContent = `${n} dates · about ${Math.round(k.intro + n * k.perYear + k.outro)} seconds at 30 frames per second, ${k.format === '9x16' ? '1080 × 1920' : '1920 × 1080'}.`; };
  d.oninput = len; len();
  d.onclick = ev => { const a = ev.target.closest('[data-studio]')?.dataset.studio; if (!a) return; const k = read();
    if (a === 'preview') window.open(`${location.pathname}?studio=${b64e(k)}&p=${k.theme}&tx=${k.surface}`, '_blank');
    if (a === 'save') { const u = URL.createObjectURL(new Blob([JSON.stringify(k, null, 1)], { type: 'application/json' })), l = document.createElement('a'); l.href = u; l.download = `timelapse-${k.id}.json`; l.click(); setTimeout(() => URL.revokeObjectURL(u), 2000); } };
  d.showModal(); });
if (STUDIO) { const SC = b64d(STUDIO), m = M[SC.layer]; state.m = SC.layer; state.p = SC.place || null; state.story = null; state.q = null; state.city = null;
  const years = []; for (let y = SC.from; y <= SC.to; y++) if (!m.only || m.only.includes(y)) years.push(y);
  const fps = SC.fps || 30, nHk = Math.round((SC.hookOver || 0) * fps), nI = SC.hookOver ? 0 : Math.round(SC.intro * fps),   // hookOver: the hook sits over a map that is already moving (no still intro)
    per = Math.max(1, Math.round(SC.perYear * fps)), nO = Math.round(SC.outro * fps), nS = SC.summary ? Math.round((SC.summary.seconds || 6) * fps) : 0, nH = Math.round((SC.hold || 0) * fps),
    // clock (optional): [[seconds, yearIndex], ...] sets the year playhead piecewise, so a narrated Short can reach a year exactly when it is spoken
    CK = SC.clock ? SC.clock.map(([t, c]) => [t * fps, c]) : null, nRun = CK ? Math.round(CK.at(-1)[0]) : years.length * per,
    cOf = f => { if (!CK) return (f - nI) / per; const g = f - nI; if (g <= CK[0][0]) return CK[0][1]; for (let k = 1; k < CK.length; k++) if (g <= CK[k][0]) return CK[k - 1][1] + (CK[k][1] - CK[k - 1][1]) * (g - CK[k - 1][0]) / (CK[k][0] - CK[k - 1][0]); return CK.at(-1)[1]; },
    fOfC = c => { if (!CK) return nI + c * per; for (let k = 1; k < CK.length; k++) if (c <= CK[k][1]) return nI + CK[k - 1][0] + (CK[k][0] - CK[k - 1][0]) * (c - CK[k - 1][1]) / Math.max(1e-9, CK[k][1] - CK[k - 1][1]); return nI + CK.at(-1)[0]; },
    N = nI + nRun + nH + nS + nO, fS = N - nO - nS;   // hold: the last year stays on screen before the summary
  const stage = document.createElement('div'); stage.id = 'stage';
  const srcLine = m.src.map(x => registry[x]).map(r => `${r.publisher}${r.table_id ? ', table ' + r.table_id : ''}`).filter((x, i, a) => a.indexOf(x) === i).join(' · ');
  stage.innerHTML = `<div id="st-proof">${SC.proof ? SC.proof.replace(/[&<>]/g, '') : ''}</div><div id="st-hook"></div><div id="st-sum"></div><div id="st-sub"></div><div id="st-ann"></div><div id="st-foot"><span>Source: ${srcLine}. ${SC.motion === 'stepped' ? 'Annual published values; nothing is interpolated.' : 'Every figure shown is a published annual value. Movement between years is animation.'}</span><b>${SC.credit || ''}</b></div>
    <div id="st-bar"><i></i>${years.filter(y => (y % 10 === 0 && years.at(-1) - y >= (VERT ? 8 : 4) && y - years[0] >= 4) || y === years[0] || y === years.at(-1)).map(y => `<span style="left:${(years.indexOf(y) + 0.5) / years.length * 100}%">${y}</span>`).join('')}</div>
    <div id="st-out"><h3>Sources and method</h3>${m.src.map(x => registry[x]).map(r => `<p><b>${r.publisher}</b>${r.table_id ? ' · table ' + r.table_id : ''} · ${r.title}<br><small>${r.licence} · retrieved ${r.retrieved}</small></p>`).join('')}<p class="cv">${m.q}${m.cover ? ' ' + m.cover + '.' : ''} Every figure is the published value for its year${isPrelim(m, years.at(-1)) ? `; ${years.at(-1)} is preliminary` : ''}.${SC.motion === 'stepped' ? '' : ' Columns and colours glide between years as animation; in-between positions are not estimates.'} ${SC.limit || 'This video describes the data; it does not explain causes.'}</p></div>`;
  document.getElementById('app').appendChild(stage); document.getElementById('st-sub').textContent = SC.hook ? '' : SC.subtitle || '';
  // hook and summary text come from the configuration, which tools/build_pilot_config.py writes from the computed figures
  const esc = t => String(t).replace(/[&<>]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));
  document.getElementById('st-hook').innerHTML = (SC.hook ? [].concat(SC.hook) : []).map((t, i) => `<p class="h${i}">${esc(t)}</p>`).join('');
  document.getElementById('st-sum').innerHTML = SC.summary ? SC.summary.items.map(it => `<div class="row ${it.scope === 'period' ? 'period' : 'year'}"><b>${esc(it.big)}</b><span><i>${esc(it.kicker)}</i>${esc(it.text)}</span></div>`).join('') : '';
  const ease = t => t * t * (3 - 2 * t); let base = null, lastY = null, relY = null;
  const cam = t => { const e = ease(t), v = { ...base, target: [...base.target] };
    if (SC.camera === 'push') { v.zoom = base.zoom - 0.17 + 0.15 * e; v.rotationOrbit = -11 + 8 * e; v.rotationX = base.rotationX + 3 - 5 * e; }
    else if (SC.camera === 'pan') { v.zoom = base.zoom + 0.1; v.target[0] = base.target[0] - 300 + 600 * e; }
    else if (SC.camera === 'orbit') { v.rotationOrbit = -15 + 22 * e; }
    return v; };
  const smooth = SC.motion !== 'stepped', clamp01 = x => Math.max(0, Math.min(1, x)), FADE = 9;
  const annWin = (SC.annotations || []).map(a => { const i = years.findIndex(y => y >= a.year); if (i < 0) return null; const hold = a.hold || Math.max(2, Math.round(2.4 / SC.perYear)); return { text: a.text, f0: Math.round(fOfC(i)), f1: Math.min(fS, Math.round(fOfC(i + hold))) }; }).filter(Boolean);
  annWin.forEach((a, k) => { const nx = annWin[k + 1]; if (nx && a.f1 > nx.f0) a.f1 = nx.f0; });   // a note fades out before the next one starts
  const renderFrame = f => { f = Math.max(0, Math.min(N - 1, Math.round(f))); if (!base) base = fitView(); AMB.t = f / fps;   // the cube sea moves with the frame number, so renders repeat exactly
    const c = cOf(f), i = f < nI ? 0 : Math.min(years.length - 1, Math.floor(c)), y = years[i], out = f >= N - nO, intro = f < nI, sum = nS > 0 && f >= fS && !out;
    // playhead: each year's published value sits at the middle of that year's time slot; marks glide linearly between neighbours
    if (smooth) { const u = Math.max(0, Math.min(years.length - 1, c - 0.5)), j = Math.min(years.length - 2, Math.floor(u)); TW = years.length > 1 ? { ya: years[j], yb: years[j + 1], k: u - j } : null; }
    view = cam(N > 1 ? f / (N - 1) : 0); theDeck.setProps({ viewState: view, controller: false, useDevicePixels: +Q.get('ss') || Math.max(2, devicePixelRatio) });   // supersample the map for video
    if (y !== lastY) { state.y = y; lastY = y; state.m = SC.layer; state.p = SC.place || null; if (SC.city) state.city = SC.city; update(); document.getElementById('r-title').textContent = SC.title; }
    // one draw per frame: deck applies new layers on its next animation frame, so explicit redraws only repeat work (the old path is kept behind ?draws=2 for comparison)
    const dr = +Q.get('draws') || 0; if (dr >= 2) theDeck.redraw('studio'); theDeck.setProps({ layers: layers() }); if (dr >= 1) theDeck.redraw('studio');   // default: deck draws once on the next animation frame, which the renderer waits for
    // text fades are tied to the frame number (never to a clock), so a frame always looks the same
    const A = annWin.filter(a => f >= a.f0 && f < a.f1).at(-1), aEl = document.getElementById('st-ann');
    if (A) aEl.textContent = A.text; aEl.style.opacity = A ? clamp01(Math.min(f - A.f0 + 1, A.f1 - f) / FADE) : 0;
    const kin = clamp01((f - Math.max(nI, nHk) + 1) / FADE), kintro = clamp01((Math.max(nI, nHk) - f) / FADE), kout = clamp01((f - (N - nO) + 1) / (FADE * 1.5)), kend = clamp01((f - fS + 1) / (FADE * 1.5)), ksum = nS ? clamp01(Math.min(f - fS + 1, N - nO - f) / FADE) : 0;
    document.getElementById('st-hook').style.opacity = kintro; document.getElementById('st-proof').style.opacity = SC.proof ? clamp01((Math.max(nI, nHk) - f) / FADE) : 0; document.getElementById('st-sum').style.opacity = ksum;
    document.getElementById('st-sub').style.opacity = kintro; document.getElementById('st-out').style.opacity = kout;
    for (const id of ['finding', 'r-meta', 'legend']) { const el = document.getElementById(id); el.style.visibility = 'visible'; el.style.opacity = VERT ? Math.min(kin, 1 - kend) : (id === 'finding' || !VERT) ? kin : 1; }
    document.body.classList.toggle('st-intro', intro); document.body.classList.toggle('st-outro', out);
    stage.querySelector('#st-bar i').style.width = (clamp01(CK ? cOf(f) / years.length : (f - nI + 1) / (years.length * per)) * 100) + '%';
    return { frame: f, year: y, phase: intro ? 'intro' : out ? 'outro' : sum ? 'summary' : 'run', title: SC.title, finding: intro ? '' : document.getElementById('finding').innerText, annotation: A && aEl.style.opacity > 0.5 ? A.text : '', between: smooth && TW ? [TW.ya, TW.yb, +TW.k.toFixed(3)] : null }; };
  window.CTT = { get ready() { return window.READY === true && (TX !== 'relief' || !!RELIEF.img) && (!AMB.on || (!!AMB.sea && !!NB_RELIEF.img)); }, frameCount: N, fps, renderFrame, config: SC, years };
  if (Q.get('render') == null) { // preview: plays in real time, with a scrubber
    const ctl = document.createElement('div'); ctl.id = 'st-ctl'; ctl.innerHTML = `<button aria-label="Play or pause">❚❚</button><input type="range" min="0" max="${N - 1}" value="0" aria-label="Position"><span></span><em>Preview · ${Math.round(N / fps)} s${VERT ? '' : ' · export with render/timelapse.py'}</em>`;
    document.getElementById('app').appendChild(ctl); const rng = ctl.querySelector('input'), btn = ctl.querySelector('button'), lab = ctl.querySelector('span'); let playing = true, f0 = 0, t0 = performance.now();
    const show = f => { const info = renderFrame(f); rng.value = f; lab.textContent = `${info.year} · ${(f / fps).toFixed(1)} s`; };
    const loop = () => { if (playing && CTT.ready) { let f = f0 + (performance.now() - t0) / 1000 * fps; if (f >= N - 1) { f = N - 1; playing = false; btn.textContent = '▶'; } show(f); } else if (!CTT.ready) t0 = performance.now(); requestAnimationFrame(loop); };
    btn.onclick = () => { playing = !playing; btn.textContent = playing ? '❚❚' : '▶'; if (playing) { f0 = +rng.value >= N - 1 ? 0 : +rng.value; t0 = performance.now(); } };
    rng.oninput = () => { playing = false; btn.textContent = '▶'; show(+rng.value); };
    setTimeout(() => requestAnimationFrame(loop), 0); }
}


// ================================================================ v2 home screen and search
// Cards compute their headline numbers from the loaded data when drawn; nothing is typed in by hand.
const PT13 = PROV;
const best = (m, y, dir = 1) => { const r = PT13.map(g => [g, m.value(g, y)]).filter(d => d[1] != null).sort((a, b) => dir * (b[1] - a[1])); return r[0] || null; };
const pre = (m, y) => m.prelim?.(y) ? ' (preliminary)' : '';
const lastYear = m => { for (let y = m.years[1]; y >= m.years[0]; y--) if (m.value('CAN', y) != null || PT13.some(g => m.value(g, y) != null)) return y; return m.years[1]; };
const sparkOf = (m, g = 'CAN') => { const pts = []; for (let y = m.years[0]; y <= m.years[1]; y++) { const v = m.value(g, y); if (v != null) pts.push([y, v]); } return pts; };
function sparkSvg(pts, w = 220, h = 46) { if (pts.length < 2) return ''; const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
  const X = x => (x - x0) / (x1 - x0 || 1) * w, Y = v => h - 3 - (v - y0) / (y1 - y0 || 1) * (h - 6);
  return `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}"><path d="${pts.map((p, i) => (i ? 'L' : 'M') + X(p[0]).toFixed(1) + ',' + Y(p[1]).toFixed(1)).join('')}" fill="none" stroke="var(--accent, #B8472F)" stroke-width="2"/><circle cx="${X(pts.at(-1)[0])}" cy="${Y(pts.at(-1)[1])}" r="3" fill="var(--accent, #B8472F)"/></svg>`; }
const HOME_CARDS = [
  { sec: 'People', q: 'How many people live in Canada now?', m: 'pop', big: () => { const y = lastYear(M.pop); return [(M.pop.value('CAN', y) / 1e6).toFixed(1) + 'M', `on July 1, ${y}${y === YMAX ? ' (preliminary)' : ''}`]; }, spark: () => sparkOf(M.pop) },
  { sec: 'People', q: 'Where is Canada growing fastest?', m: 'rate', big: () => { const y = lastYear(M.rate), b = best(M.rate, y); return [NAMES[b[0]], `${M.rate.fmt(b[1])} in the year to July 1, ${y}${pre(M.rate, y)}`]; }, spark: () => sparkOf(M.rate) },
  { sec: 'Money', q: 'Where does Ottawa collect more than it spends?', m: 'fedbal', big: () => { const y = lastYear(M.fedbal), n = PT13.filter(g => (M.fedbal.value(g, y) ?? 0) > 0).length; return [`${n} of 13`, `provinces and territories in ${y}${pre(M.fedbal, y)}`]; }, spark: () => sparkOf(M.fedbal, 'AB') },
  { sec: 'People', q: 'Where do new permanent residents come from?', m: 'prdest', place: 'CAN', open: 'Immigration', big: () => { const y = EPR.partial_year - 1, r = Object.entries(EPR.countries).filter(([k, v]) => v[y] != null && !/not stated/i.test(k)).sort((a, b) => b[1][y] - a[1][y])[0]; return [shortCountry(r[0]), `#1 in ${y}: ${(r[1][y] / EPR.total[y] * 100).toFixed(0)}% of admissions`]; }, spark: () => Object.keys(EPR.total).map(Number).filter(y => y < EPR.partial_year).map(y => [y, EPR.total[y]]) },
  { sec: 'People', q: 'Who moved where between provinces?', m: 'flow', big: () => { const y = lastYear(M.ipm), b = best(M.ipm, y); return [NAMES[b[0]], `most net arrivals per 1,000, ${compWhen(y)}${pre(M.ipm, y)}`]; }, spark: () => sparkOf(M.ipm, 'AB') },
  { sec: 'People', q: 'Where is Canada getting older?', m: 'age', big: () => { const y = lastYear(M.age), b = best(M.age, y); return [NAMES[b[0]], `oldest: median age ${M.age.fmt(b[1])} in ${y}${pre(M.age, y)}`]; }, spark: () => sparkOf(M.age) },
  { sec: 'Economy', q: 'Where are jobs hardest to find?', m: 'ur', big: () => { const y = lastYear(M.ur), b = best(M.ur, y); return [NAMES[b[0]], `${M.ur.fmt(b[1])} unemployment rate in ${y}`]; }, spark: () => sparkOf(M.ur) },
  { sec: 'Safety', q: 'Is police-reported crime higher than in 1998?', m: 'csi', big: () => { const y = lastYear(M.csi), a = M.csi.value('CAN', 1998), b = M.csi.value('CAN', y); return [`${M.csi.fmt(b)} vs ${M.csi.fmt(a)}`, `Canada’s Crime Severity Index, ${y} vs 1998 (2006 = 100)`]; }, spark: () => sparkOf(M.csi) },
  { sec: 'Economy', q: 'How fast are homes being built?', m: 'starts', big: () => { const y = lastYear(M.starts), b = best(M.starts, y); return [NAMES[b[0]], `most starts per 1,000 residents in ${y}`]; }, spark: () => sparkOf(M.starts) },
];
const homeEl = document.createElement('div'); homeEl.id = 'home'; homeEl.hidden = true; document.getElementById('app').appendChild(homeEl);

// "Your life in Canada": the same published values as the map, read at the year someone was born and now. Kept in memory only.
const LIFE = ['pop', 'age', 'o65', 'u15', 'ur', 'inc', 'foodh', 'gash', 'homeh', 'starts', 'hpr', 'nodoc', 'imm', 'csi', 'fr'];
// your rent in hours of work (2026-12-05): the city you chose, if CMHC measures it; from your birth year or 1997, whichever is later
const rentKey = label => { if (!label) return null; const k = x => norm(x).replace(/[–-]/g, ' ').replace(/\s+/g, ' ').trim(), t = k(label); return Object.keys(EHRS.rent).find(n => k(n) === t || k(n).startsWith(t + ' ') || t.startsWith(k(n) + ' ')) || null; };
function lifeHours(by) { const key = rentKey(PLACE.label), r = key && EHRS.rent[key]; if (!r) return '';
  const ys = Object.keys(r.y).map(Number).filter(y => r.y[y]?.[1] != null).sort((a, b) => a - b), y1 = ys.at(-1), y0 = ys.find(y => y >= by) ?? null; if (y0 == null || y0 === y1) return '';
  const [p0, h0] = r.y[y0], [p1, h1] = r.y[y1], loc = window.LANG === 'fr' ? 'fr-CA' : 'en-CA', $ = v => window.LANG === 'fr' ? `${Math.round(v).toLocaleString(loc)} $` : `$${Math.round(v).toLocaleString(loc)}`;
  return `<div class="hlhours"><span class="hk">${T(`A month of two-bedroom rent in ${key}, in hours of work at the median wage`, `Un mois de loyer d’un deux-chambres à ${key}, en heures de travail au salaire médian`)}</span>
    <div class="hh"><span><i>${y0}${y0 !== by ? '*' : ''}</i><b>${h0.toFixed(0)} h</b><small>${$(p0)}</small></span><span class="ar">→</span><span><i>${y1}</i><b>${h1.toFixed(0)} h</b><small>${$(p1)}</small></span><span class="dl ${h1 > h0 ? 'up' : 'dn'}">${h1 > h0 ? '+' : '−'}${Math.abs(h1 - h0).toFixed(0)} h</span></div>
    <button class="linkish" data-life-m="renth" data-life-y="${y1}">${T('See every city →', 'Voir toutes les villes →')}</button></div>`; }
function lifeRows(by, g) {
  const out = [];
  for (const id of LIFE) { const m = M[id]; if (!m) continue;
    const geo = y => (g === 'NT' || g === 'NU') && !m.split(y) ? 'NT+NU' : g;
    const ys = m.only || Array.from({ length: m.years[1] - m.years[0] + 1 }, (_, i) => m.years[0] + i);
    const have = ys.filter(y => m.value(geo(y), y) != null); if (!have.length) continue;
    const y0 = have.find(y => y >= by) ?? null, y1 = have.at(-1); if (y0 == null || y0 === y1) continue;
    out.push({ m, y0, y1, v0: m.value(geo(y0), y0), v1: m.value(geo(y1), y1), late: y0 !== by }); }
  return out;
}
function drawLife() {
  const yEl = document.getElementById('life-y'), gEl = document.getElementById('life-g'), box = document.getElementById('life-out'); if (!box) return;
  const by = +yEl.value, g = gEl.value;
  if (!(by >= 1971 && by < YMAX)) { box.innerHTML = by ? `<p class="hlq">${T('Choose a year from 1971: most series start then.', 'Choisissez une année à partir de 1971 : la plupart des séries commencent alors.')}</p>` : ''; return; }
  const rows = lifeRows(by, g);
  box.innerHTML = lifeHours(by) + `<div class="hlrows">${rows.map(r => { const up = r.v1 > r.v0;
    return `<button class="hlrow" data-life-m="${r.m.id}" data-life-y="${r.y0}"><span class="hll">${r.m.label}</span><span class="hlv"><i>${r.y0}${r.late ? '*' : ''}</i>${r.m.fmt(r.v0)}</span><span class="hla">${up ? '↗' : r.v1 < r.v0 ? '↘' : '→'}</span><span class="hlv"><i>${r.y1}</i><b>${r.m.fmt(r.v1)}</b></span></button>`; }).join('')}</div>
    <p class="hlq">${T(`${NAMES[g]}. * the series starts after ${by}, so its first year is shown. Tap a row to see it on the map. Income is in 2024 dollars; the rest are as published.`, `${NAMES[g]}. * la série commence après ${by}; sa première année est affichée. Touchez une ligne pour la voir sur la carte. Le revenu est en dollars de 2024; le reste tel que publié.`)}</p>`;
}
// Your place first: a city (any of the census metropolitan areas with neighbourhood maps) or a postal code's first letter
// (its province). Kept on this device only; nothing is sent anywhere.
const PC1 = { A: 'NL', B: 'NS', C: 'PE', E: 'NB', G: 'QC', H: 'QC', J: 'QC', K: 'ON', L: 'ON', M: 'ON', N: 'ON', P: 'ON', R: 'MB', S: 'SK', T: 'AB', V: 'BC', Y: 'YT' };
const CMA_PROV = code => ['NL', 'PE', 'NS', 'NB', 'QC', 'ON', 'MB', 'SK', 'AB', 'BC'][+String(code).padStart(3, '0')[0]];
let PLACE = {}; try { PLACE = JSON.parse(localStorage.getItem('ct.place') || '{}'); } catch (e) { PLACE = {}; }
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
function resolvePlace(q) { q = (q || '').trim(); if (!q) return null;
  const pc = q.toUpperCase().replace(/\s/g, ''); if (/^[A-Z]\d[A-Z]/.test(pc) || /^[A-Z]\d?$/.test(pc)) { const g = pc[0] === 'X' ? null : PC1[pc[0]]; return g ? { g, label: pc.slice(0, 3), cma: null } : (pc[0] === 'X' ? { g: 'NT', label: pc.slice(0, 3), cma: null, xNote: true } : null); }
  const n = norm(q).trim(); const hit = CITY_AL.find(c => norm(c[1]) === n) || CITY_AL.find(c => c[2].some(x => x.startsWith(n))) || CITY_AL.find(c => norm(c[1]).includes(n));
  return hit ? { g: CMA_PROV(hit[0]), label: hit[1], cma: hit[0] } : null; }
function drawPlace() { const out = document.getElementById('place-out'); if (!out) return; const P = PLACE; if (!P.g) { out.innerHTML = ''; return; }
  const gsel = document.getElementById('life-g'); if (gsel && gsel.value !== P.g) { gsel.value = P.g; drawLife(); }
  out.innerHTML = `<div class="hplace-go"><button data-place-map>${T(`${NAMES[P.g]} on the map`, `${NAMES[P.g]} sur la carte`)} →</button>${P.cma ? `<button data-place-nb="${P.cma}">${T(`${P.label}: every neighbourhood`, `${P.label} : chaque quartier`)} →</button>` : ''}${P.xNote ? `<span class="hlq">${T('X postal codes cover both the Northwest Territories and Nunavut; showing the Northwest Territories.', 'Les codes postaux en X couvrent les Territoires du Nord-Ouest et le Nunavut; affichage des Territoires du Nord-Ouest.')}</span>` : ''}</div>`; }
function setPlace(q) { const r = resolvePlace(q); if (!r) { const o = document.getElementById('place-out'); if (o && q.trim().length > 2) o.innerHTML = `<p class="hlq">${T('Try a city name or the first three characters of a postal code.', 'Essayez un nom de ville ou les trois premiers caractères d’un code postal.')}</p>`; return; }
  PLACE = r; try { localStorage.setItem('ct.place', JSON.stringify(r)); } catch (e) {} drawPlace(); }
function whereNote() { const W = window.WHERE || {}, g = PLACE.g || W.g;
  if (g) return `<p class="hwhere"><span class="pin" aria-hidden="true"></span>${PLACE.g ? T(`Starting with ${NAMES[g]}, the place you chose.`, `On commence par l’endroit que vous avez choisi : ${NAMES[g]}.`) : T(`Starting with ${NAMES[g]}, from your device’s time zone. Nothing is sent anywhere.`, `On commence par votre province, d’après le fuseau horaire de votre appareil : ${NAMES[g]}. Rien n’est envoyé nulle part.`)} <button class="linkish" data-where="pick">${T('Not here? Change', 'Pas ici? Changer')}</button> <button class="linkish" data-where="all">${T('All of Canada', 'Tout le Canada')}</button></p>`;
  if (W.outside) return `<p class="hwhere"><span class="pin" aria-hidden="true"></span>${T('You’re outside Canada, so this starts with all of it. Other countries are on the way.', 'Vous êtes hors du Canada : on commence donc par tout le pays. D’autres pays suivront.')}</p>`;
  return ''; }
function openHome(focusSearch = false) {
  const cards = HOME_CARDS.filter(c => M[c.m]).map((c, i) => { let big = ['', ''], sp = ''; try { big = c.big(); sp = sparkSvg(c.spark()); } catch (e) { console.warn('home card', c.q, e); }
    return `<button class="hcard" data-card="${i}"><span class="hsec">${c.sec}</span><span class="hq">${c.q}</span><span class="hbig">${big[0]}</span><span class="hsub">${big[1]}</span>${sp}</button>`; }).join('');
  const popNow = (() => { try { const y = lastYear(M.pop); return [(M.pop.value('CAN', y) / 1e6).toFixed(1) + 'M', y]; } catch (e) { return null; } })();
  const W = [['map', T('Canada over time', 'Le Canada au fil du temps'), T(`${YMAX - 1971} years of provinces and territories: people, jobs, housing, government money and elections, on one timeline.`, `${YMAX - 1971} ans de provinces et territoires : population, emploi, logement, finances publiques et élections, sur une même ligne du temps.`), popNow ? T(`${popNow[0]} people on July 1, ${popNow[1]}`, `${popNow[0].replace('.', ',')} M d’habitants au 1er juillet ${popNow[1]}`) : '', 'map'],
    ['nb', T('Neighbourhoods', 'Quartiers'), T(`Every census tract in ${Object.keys(CMA_IDX).length} cities: income, rent, age, where people were born, language.`, `Chaque secteur de recensement de ${Object.keys(CMA_IDX).length} villes : revenu, loyer, âge, lieu de naissance, langue.`), T('2021 Census', 'Recensement de 2021'), 'nb'],
    ['cl', T('Climate and land', 'Climat et territoire'), T('Weather stations back to the 1800s, warming at each one, glaciers measured every year, forests cut and burned, and cities spreading out.', 'Des stations météo depuis les années 1800, le réchauffement à chacune, les glaciers mesurés chaque année, les forêts coupées et brûlées, et les villes qui s’étalent.'), T('Environment Canada · WGMS · NRCan · JRC', 'Environnement Canada · WGMS · RNCan · CCR'), 'cl'],
    ['mn', T('Follow the dollar', 'Suivre l’argent'), T('Where federal money goes, who gets grants and contributions, and who wins contracts.', 'Où va l’argent fédéral, qui reçoit des subventions et contributions, et qui obtient des contrats.'), T('Public Accounts · proactive disclosure', 'Comptes publics · divulgation proactive'), 'mn']];
  const ICON = { map: '<path d="M3 6l6-2 6 2 6-2v14l-6 2-6-2-6 2z M9 4v14 M15 6v14"/>', nb: '<path d="M3 21V9l5-3 5 3v12 M13 21V5l4-2 4 2v16 M6 12h4 M6 16h4 M16 9h2 M16 13h2 M16 17h2"/>', cl: '<path d="M12 3a2 2 0 0 0-2 2v9.3a4 4 0 1 0 4 0V5a2 2 0 0 0-2-2z M12 10v7"/>', mn: '<path d="M12 2v20 M17 6.5c-1-1.5-2.8-2.5-5-2.5-2.8 0-5 1.6-5 3.8 0 5 10 2.6 10 7.8 0 2.2-2.2 3.9-5 3.9-2.4 0-4.4-1.1-5.3-2.8"/>' };
  homeEl.innerHTML = `<div class="hin"><div class="hhead"><div class="hkick">${T("Canada Through Time · Le Canada au fil du temps", "Le Canada au fil du temps · Canada Through Time")}</div><h1>${T("Canada, measured.", "Le Canada, en chiffres.")}</h1>
    <p>${T(`People, places, money and climate from ${YMAX - 1971} years of official data. Every number links back to the table it came from.`, `Population, lieux, argent et climat : ${YMAX - 1971} ans de données officielles. Chaque chiffre renvoie au tableau d’où il vient.`)}</p>${whereNote()}${LANG === "fr" ? '<p class="hnote">Certaines sections sont pour l’instant en anglais seulement; la traduction est en cours.</p>' : ""}</div>
    <div class="hsearch"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/></svg><input id="q-search" type="search" placeholder="${isPhone() ? T("Search a place, topic or year", "Chercher un lieu, un sujet, une année") : T("Try “Alberta unemployment 2010”, “toronto rent”, “glaciers”", "Essayez « Alberta unemployment 2010 », « toronto rent », « glaciers »")}" autocomplete="off" aria-label="Search"><div id="q-results" role="listbox"></div></div>
    <div class="hworlds">${W.map(([k, t, d, f, ic]) => `<button class="hworld w-${k}" data-goworld="${k}"><svg viewBox="0 0 24 24" aria-hidden="true">${ICON[ic]}</svg><span class="wt">${t}</span><span class="wd">${d}</span><span class="wf">${f}</span><span class="wgo">${T("Open →", "Ouvrir →")}</span></button>`).join('')}</div>
    <button class="hgap" data-goworld="wa"><span class="gk">${T("Gaps worth fixing · 1", "Écarts à combler · 1")}</span><span class="gt">${T("Drinking water advisories still in place", "Les avis sur la qualité de l’eau potable toujours en vigueur")}</span><span class="gd">${T("Long-term advisories on First Nations public water systems: which remain, for how long, and what fixed the ones that were lifted.", "Avis à long terme sur les réseaux publics d’eau des Premières Nations : ceux qui restent, depuis combien de temps, et ce qui a réglé ceux qui ont été levés.")}</span><span class="wgo">${T("Open →", "Ouvrir →")}</span></button>
    <div class="hgaps">${[['nodoc', 2022, T('No family doctor', 'Sans médecin de famille'), T('1 in 7 people 12+ had no regular provider in 2022; in two provinces, more than 1 in 5.', 'En 2022, 1 personne de 12 ans et plus sur 7 n’avait pas de prestataire régulier; plus de 1 sur 5 dans deux provinces.')],
      ['hpr', 2025, T('Homes vs new residents', 'Logements et nouveaux résidents'), T('Homes started for each person added, five years at a time, since 1976.', 'Logements mis en chantier pour chaque personne ajoutée, par périodes de cinq ans, depuis 1976.')],
      ['foodh', 2025, T('Groceries in hours of work', 'L’épicerie en heures de travail'), T('The same groceries, priced in hours at the median wage, against 1997.', 'Le même panier, compté en heures au salaire médian, par rapport à 1997.')]].map(([m, y, t, d], i) => `<button class="hgap small" data-gapm="${m}" data-gapy="${y}"><span class="gk">${T('Gaps worth fixing', 'Écarts à combler')} · ${i + 2}</span><span class="gt">${t}</span><span class="gd">${d}</span></button>`).join('')}</div>
    <button class="hgap hfun hpower" data-goworld="pw"><span class="gk">${T("Energy · new", "Énergie · nouveau")}</span><span class="gt">${T("Where your power comes from", "D’où vient votre électricité")}</span><span class="gd">${T("Type your town: the plants on your grid, what your province makes its electricity from every year since 2008, what crosses its borders, and what 1,000 kWh costs next to 21 other cities.", "Tapez votre localité : les centrales de votre réseau, les sources de l’électricité de votre province chaque année depuis 2008, ce qui passe ses frontières, et le prix de 1 000 kWh comparé à 21 autres villes.")}</span><span class="wgo">${T("Open →", "Ouvrir →")}</span></button>
    <button class="hgap hfun hcost" data-goworld="co"><span class="gk">${T("Money · new", "Argent · nouveau")}</span><span class="gt">${T("What it costs to live in each city", "Ce que coûte la vie dans chaque ville")}</span><span class="gd">${T("Rent, rent in hours of work, gasoline and the share of renters stretched past 30% of income, for 44 cities. Rank them, and see how far each has moved.", "Loyer, loyer en heures de travail, essence et part des locataires qui dépassent 30 % de leur revenu, pour 44 villes. Classez-les et voyez le chemin parcouru.")}</span><span class="wgo">${T("Open →", "Ouvrir →")}</span></button>
    <button class="hgap hfun hpoll" data-goworld="po"><span class="gk">${T("Environment · new", "Environnement · nouveau")}</span><span class="gt">${T("What industry puts in the air", "Ce que l’industrie rejette dans l’air")}</span><span class="gd">${T("Every facility that reports to the national pollution inventory, 2002 to 2025: sulphur dioxide, nitrogen oxides, fine particles, mercury and lead. Who emits most, and what changed.", "Chaque installation qui déclare à l’inventaire national des rejets, de 2002 à 2025 : dioxyde de soufre, oxydes d’azote, particules fines, mercure et plomb. Qui rejette le plus, et ce qui a changé.")}</span><span class="wgo">${T("Open →", "Ouvrir →")}</span></button>
    <button class="hgap hfun hdry" data-goworld="dr"><span class="gk">${T("Climate and land · new", "Climat et territoire · nouveau")}</span><span class="gt">${T("Where Canada is dry", "Où le Canada manque d’eau")}</span><span class="gd">${T("Every monthly drought map since 2002, from abnormally dry to exceptional drought. Press play and watch the dry years spread.", "Chaque carte mensuelle de la sécheresse depuis 2002, d’anormalement sec à exceptionnel. Appuyez sur lecture et regardez s’étendre les années sèches.")}</span><span class="wgo">${T("Open →", "Ouvrir →")}</span></button>
    <button class="hgap hfun hmine" data-goworld="mi"><span class="gk">${T("Land and resources · new", "Territoire et ressources · nouveau")}</span><span class="gt">${T("What Canada mines, and what it left behind", "Ce que le Canada exploite, et ce qu’il a laissé derrière")}</span><span class="gd">${T("Every producing mine on NRCan's yearly map since 2018, then 8,771 orphaned and abandoned sites, and the five provinces and territories that report none.", "Chaque mine en production sur la carte annuelle de RNCan depuis 2018, puis 8 771 sites orphelins et abandonnés, et les cinq provinces et territoires qui n’en déclarent aucun.")}</span><span class="wgo">${T("Open →", "Ouvrir →")}</span></button>
    <button class="hgap hfun hstorm" data-goworld="hu"><span class="gk">${T("Climate and land · new", "Climat et territoire · nouveau")}</span><span class="gt">${T("Storms that reached Canada", "Les tempêtes qui ont atteint le Canada")}</span><span class="gd">${T("Every hurricane and tropical storm that came within 100 km of Canada since 1851, from Hazel to Juan to Fiona.", "Chaque ouragan et tempête tropicale passé à moins de 100 km du Canada depuis 1851, de Hazel à Juan et Fiona.")}</span><span class="wgo">${T("Open →", "Ouvrir →")}</span></button>
    <button class="hgap hfun hfire" data-goworld="fi"><span class="gk">${T("Climate and land · new", "Climat et territoire · nouveau")}</span><span class="gt">${T("Where Canada burns", "Où brûle le Canada")}</span><span class="gd">${T("Every large wildfire since 1959 at its real size. Press play and watch 2023 arrive.", "Chaque grand feu depuis 1959, à sa taille réelle. Appuyez sur lecture et regardez arriver 2023.")}</span><span class="wgo">${T("Open →", "Ouvrir →")}</span></button>
    <button class="hgap hfun" data-goworld="mv"><span class="gk">${T("Everyday Canada · new", "Le Canada au quotidien · nouveau")}</span><span class="gt">${T("How Canada moves", "Comment le Canada se déplace")}</span><span class="gd">${T("Every main rail line by who runs it, where passenger trains still go, main highways, ferries and ports.", "Chaque voie ferrée principale selon son exploitant, où passent encore les trains de passagers, les grandes routes, les traversiers et les ports.")}</span><span class="wgo">${T("Open →", "Ouvrir →")}</span></button>
    <button class="hgap hfun" data-goworld="ev"><span class="gk">${T("Everyday Canada · new", "Le Canada au quotidien · nouveau")}</span><span class="gt">${T("Where the Tims are", "Où sont les Tim")}</span><span class="gd">${T("Every Tim Hortons in the country on one map, then McDonald's, Subway, Costco, Dollarama, post offices and more. Tap anywhere to see how far you are from each.", "Tous les Tim Hortons du pays sur une carte, puis McDonald’s, Subway, Costco, Dollarama, les bureaux de poste et plus. Touchez n’importe où pour voir à quelle distance vous êtes de chacun.")}</span><span class="wgo">${T("Open →", "Ouvrir →")}</span></button>
    <button class="hgap hrc" data-goworld="rc"><span class="gk">${T("Report card · new", "Bulletin · nouveau")}</span><span class="gt">${T("How is your province doing? Grades, rent in hours of work, and who fixed what", "Comment s’en tire votre province? Notes, loyer en heures de travail, et qui a comblé quoi")}</span><span class="gd">${T("Family doctors, homes, rent, groceries, output per hour and more, graded against the other provinces, with what-if calculators and Canada against ten countries.", "Médecins de famille, logements, loyer, épicerie, production par heure et plus, notés par rapport aux autres provinces, avec des calculateurs et le Canada comparé à dix pays.")}</span><span class="wgo">${T("Open →", "Ouvrir →")}</span></button>
    <button class="hjourney" data-journey><span class="jpl">▶</span><span><b>${T("Watch: Canada, measured", "Regarder : Le Canada, en chiffres")}</b><span>${T("A guided journey, about two minutes. It drives the map for you; touch anything to take over.", "Un voyage guidé d’environ deux minutes. Il conduit la carte pour vous; touchez n’importe quoi pour prendre la main.")}</span></span></button>
    <section class="hlife" aria-labelledby="hlife-h"><h2 id="hlife-h" class="hq2">${T("Your life in Canada", "Votre vie au Canada")}</h2>
      <p class="hlq">${T("Enter the year you were born and where you live. Nothing leaves this device.", "Entrez votre année de naissance et où vous vivez. Rien ne quitte cet appareil.")}</p>
      <div class="hlin hplace"><label>${T("Where you live", "Où vous vivez")} <input id="place-q" list="place-list" autocomplete="off" placeholder="${T("City or postal code", "Ville ou code postal")}" value="${esc(PLACE.label || '')}"></label><datalist id="place-list">${CITY_AL.map(c => `<option value="${esc(c[1])}">`).join('')}</datalist></div>
      <div id="place-out" class="hlout"></div>
      <div class="hlin"><label>${T("Born in", "Né·e en")} <input id="life-y" type="number" inputmode="numeric" min="1971" max="${YMAX - 1}" placeholder="1990"></label>
      <label>${T("Living in", "Vivant en/au")} <select id="life-g">${PT13.map(g => `<option value="${g}" ${g === (PLACE.g || window.WHERE?.g || 'ON') ? 'selected' : ''}>${NAMES[g]}</option>`).join('')}</select></label></div>
      <div id="life-out" class="hlout"></div></section>
    <h2 class="hq2">${T("Questions to start with", "Des questions pour commencer")}</h2>
    <div class="hgrid">${cards}</div>
    <div class="hfoot"><button class="hgo" data-close>${T("Explore the map freely →", "Explorer la carte librement →")}</button><button class="linkish" data-story="0">Or read the story: ${STORY.title}</button><button class="linkish" data-goworld="ab">${T("About and sources", "À propos et sources")}</button><button class="linkish" data-tour>${T("How to use this page", "Comment utiliser cette page")}</button></div></div>`;
  homeEl.hidden = false; document.body.classList.add('home-on');
  ['life-y', 'life-g'].forEach(id => document.getElementById(id)?.addEventListener('input', drawLife));
  document.getElementById('place-q')?.addEventListener('change', e => setPlace(e.target.value)); document.getElementById('place-q')?.addEventListener('input', e => { if (resolvePlace(e.target.value)?.cma || /^[A-Za-z]\d[A-Za-z]$/.test(e.target.value.trim())) setPlace(e.target.value); });
  drawPlace();
  const inp = document.getElementById('q-search'); inp.addEventListener('input', () => drawResults(inp.value)); inp.addEventListener('keydown', e => { if (e.key === 'Enter') { const r = searchAll(inp.value)[0]; if (r) { r.go(); closeHome(); } } if (e.key === 'Escape') closeHome(); });
  if (focusSearch) setTimeout(() => inp.focus(), 30);
}
function closeHome() { const was = !homeEl.hidden; homeEl.hidden = true; document.body.classList.remove('home-on'); try { localStorage.setItem('ctt-home-seen', '1'); } catch (e) { } if (was) setTimeout(() => dispatchEvent(new Event('home-close')), 0); }
homeEl.addEventListener('click', e => {
  if (e.target === homeEl || e.target.closest('[data-close]')) { closeHome(); return; }
  if (e.target.closest('[data-story]')) { closeHome(); openStory(0); return; }
  if (e.target.closest('[data-tour]')) { closeHome(); window.TOUR?.start('map'); return; }
  const wh = e.target.closest('[data-where]'); if (wh) { if (wh.dataset.where === 'all') { state.p = null; PLACE = {}; try { localStorage.removeItem('ct.place'); } catch (er) { } if (window.WHERE) window.WHERE.g = null; closeHome(); update(); }
    else { const q = document.getElementById('place-q'); q?.scrollIntoView({ block: 'center', behavior: 'smooth' }); setTimeout(() => q?.focus(), 250); } return; }
  const gw = e.target.closest('[data-goworld]'); if (gw) { closeHome(); window.SHELL?.go(gw.dataset.goworld); return; }
  if (e.target.closest('[data-nbhome]')) { closeHome(); window.CITIES?.open(); return; }
  if (e.target.closest('[data-clhome]')) { closeHome(); window.CLIMATE?.open(); return; }
  if (e.target.closest('[data-journey]')) { window.JOURNEY?.start(); return; }
  if (e.target.closest('[data-place-map]')) { state.navQ = false; state.story = null; state.q = null; state.p = PLACE.g; state.city = null; state.cmp = null; closeHome(); update(); return; }
  const pn = e.target.closest('[data-place-nb]'); if (pn) { closeHome(); location.hash = `#nb=${String(pn.dataset.placeNb).padStart(3, '0').slice(-3)}/inc`; return; }
  const gm = e.target.closest('[data-gapm]'); if (gm) { state.navQ = false; state.story = null; state.q = null; state.m = gm.dataset.gapm; state.y = clampYear(M[state.m], +gm.dataset.gapy); state.p = null; state.city = null; state.cmp = null; closeHome(); update(); return; }
  const lf = e.target.closest('[data-life-m]'); if (lf) { state.navQ = false; state.story = null; state.q = null; state.m = lf.dataset.lifeM; state.y = clampYear(M[state.m], +lf.dataset.lifeY); state.p = document.getElementById('life-g')?.value || null; state.city = lf.dataset.lifeM === 'renth' ? rentKey(PLACE.label) : null; state.cmp = null; closeHome(); update(); return; }
  const c = e.target.closest('[data-card]'); if (c) { const d = HOME_CARDS[+c.dataset.card]; state.navQ = false; state.story = null; state.q = null; state.m = d.m; state.y = clampYear(M[d.m], lastYear(M[d.m])); state.p = d.place && d.place !== 'CAN' ? d.place : null; state.city = null; state.cmp = null; closeHome(); update();
    if (d.open) setTimeout(() => { const det = [...document.querySelectorAll('details.path')].find(x => x.querySelector('summary').textContent.includes(d.open)); if (det) { det.open = true; } }, 50); return; }
  const r = e.target.closest('[data-res]'); if (r) { LAST_RESULTS[+r.dataset.res].go(); closeHome(); } });
addEventListener('keydown', e => { if (e.key === '/' && !e.target.matches('input, textarea, select')) { e.preventDefault(); openHome(true); } });

// ---- search: places, layers, years, questions; combined queries ("alberta unemployment 2010") jump straight there
const norm = t => t.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9.+ ]/g, ' ');
const PLACE_ALIASES = { CAN: ['canada'], NL: ['newfoundland', 'labrador', 'nfld'], PE: ['pei', 'p.e.i.', 'prince edward'], NS: ['nova scotia'], NB: ['new brunswick'], QC: ['quebec'], ON: ['ontario'], MB: ['manitoba'], SK: ['saskatchewan', 'sask'], AB: ['alberta'], BC: ['british columbia', 'b.c.'], YT: ['yukon'], NT: ['northwest territories', 'nwt'], NU: ['nunavut'] };
const SYN = { jobs: 'unemployment employment', job: 'unemployment employment', money: 'federal spending collected', tax: 'collected revenue spent', taxes: 'collected revenue spent', immigration: 'immigrants permanent residents', immigrants: 'immigrants permanent', rent: 'rent rental', housing: 'housing starts rent', age: 'median age older', old: 'median age aged 65', kids: 'under 15', french: 'french mother tongue', language: 'mother tongue french', economy: 'gdp', health: 'health transfer', debt: 'interest debt', election: 'federal election seats', vote: 'election seats', moved: 'moves between provinces migration flows', growth: 'growth population', people: 'people population' };
let LAST_RESULTS = [];
const CMA_J = await J('../data/cities/cma_index.json'), CMA_IDX = CMA_J.cities, CMA_POB = CMA_J.pob_names;
const CITY_AL = Object.entries(CMA_IDX).map(([code, [n]]) => [code, n.replace(' / Grand Sudbury', '').replace(/ - /g, '–'), n.split(/ - | \/ /).map(x => norm(x).trim())]);
// neighbourhood results: a city name (any of its parts) or words like "neighbourhood" open the census-tract view
function nbResults(t) {
  const has = a => new RegExp(`(^| )${a}( |$)`).test(t), city = CITY_AL.filter(([, , al]) => al.some(has)).sort((a, b) => CMA_IDX[b[0]][1] - CMA_IDX[a[0]][1])[0];
  const generic = /neighbo|tract|census|district|city|cities/.test(t); if (!city && !generic) return [];
  const words = t.split(' ').filter(w => w.length > 2 && !/neighbo|tract|census|district|^city|^cities/.test(w) && !(city && city[2].some(a => a.includes(w)))), MS = window.CITIES?.MS || [];
  // a visible minority group or a country of birth named in the query picks that layer
  const vm = (window.CITIES?.VM_SUB || []).slice(1).find(([, n]) => words.some(w => norm(n).split(' ').includes(w)));
  const pob = Object.entries(CMA_POB).find(([, n]) => !/^other|americas|europe|africa|asia|oceania/i.test(n) && words.some(w => w.length > 3 && norm(n).split(' ').includes(w)));
  const m = vm ? MS.find(x => x.k === 'vm') : pob ? MS.find(x => x.k === 'born') : MS.map(x => [x, words.filter(w => norm(x.l + ' ' + x.k + ' ' + x.q).includes(w)).length]).filter(r => r[1]).sort((a, b) => b[1] - a[1])[0]?.[0];
  const what = vm ? vm[1] : pob ? 'born in ' + pob[1] : m ? m.l.toLowerCase() : '';
  return [{ t: `Neighbourhoods${city ? ' in ' + city[1] : ''}${what ? ': ' + what : ''}`, s: `Census tracts, 2021${city ? '' : ' · 50 cities'}`, nb: true, go: () => (window.SHELL ? window.SHELL.go('nb', { city: city ? city[0] : null, m: m?.k, sub: vm ? vm[0] : pob ? pob[0] : null }) : window.CITIES?.open({ city: city ? city[0] : null, m: m?.k, sub: vm ? vm[0] : pob ? pob[0] : null })) }];
}
function searchAll(raw) {
  const t = norm(raw).trim(); if (!t) return [];
  const nb = nbResults(t);
  const clw = t.split(' ').find(w => /^(climate|temperature|temperatures|warming|warmer|hotter|heat|weather|glacier|glaciers|ice|precipitation|rain|rainfall|drought|drier|wetter)$/.test(w));
  const cl = clw ? [{ t: /glacier|ice/.test(clw) ? 'Glaciers losing ice' : /precip|rain|drought|drier|wetter/.test(clw) ? 'Precipitation vs. 1961–1990' : 'Temperature vs. 1961–1990', s: 'Climate · weather stations and glaciers', go: () => window.SHELL ? window.SHELL.go('cl', { mode: /glacier|ice/.test(clw) ? 'ice' : /precip|rain|drought|drier|wetter/.test(clw) ? 'precip' : 'temp' }) : window.CLIMATE?.open({ mode: /glacier|ice/.test(clw) ? 'ice' : /precip|rain|drought|drier|wetter/.test(clw) ? 'precip' : 'temp' }) }] : [];
  const yr = (t.match(/\b(19[7-9]\d|20[0-4]\d)\b/) || [])[1]; let rest = t.replace(/\b(19|20)\d\d\b/, ' ');
  let place = null; for (const [g, al] of Object.entries(PLACE_ALIASES)) for (const a of [...al, g.toLowerCase()]) { const re = new RegExp(`(^| )${a.replace('.', '\\.')}( |$)`); if (re.test(rest)) { place = g; rest = rest.replace(re, ' '); break; } }
  const words = rest.split(' ').filter(w => w.length > 1).flatMap(w => (SYN[w] || w).split(' '));
  const scoreM = m => { const hay = norm(`${m.label} ${m.group} ${m.q}`); let s = 0; for (const w of words) { if (norm(m.label).includes(w)) s += 3; else if (hay.includes(w)) s += 1; } return s; };
  const ms = words.length ? MEASURES.map(m => [m, scoreM(m)]).filter(d => d[1] > 0).sort((a, b) => b[1] - a[1]) : [];
  const out = [], go = (m, g, y) => () => { state.navQ = false; state.story = null; state.q = null; if (m) state.m = m.id; const mm = M[state.m]; state.y = clampYear(mm, y ? +y : (m ? lastYear(m) : state.y)); state.p = g && g !== 'CAN' ? g : null; state.city = null; state.cmp = null; update(); };
  if (ms.length) for (const [m] of ms.slice(0, 6)) out.push({ t: m.label, s: [m.group, place ? NAMES[place] : null, yr].filter(Boolean).join(' · '), go: go(m, place, yr) });
  if (place && !ms.length) out.push({ t: NAMES[place], s: `${M[state.m].label}${yr ? ' · ' + yr : ''}`, go: go(null, place, yr) });
  if (yr && !ms.length && !place) out.push({ t: `Jump to ${yr}`, s: M[state.m].label, go: go(null, state.p, yr) });
  for (const p of PATHS) if (words.some(w => norm(p.q).includes(w))) out.push({ t: p.q, s: 'Question', go: () => openPath(p.id) });
  if (nb.length) { const cityHit = !nb[0].t.endsWith('Neighbourhoods') && nb[0].t.includes(' in '); if (cityHit && !place) out.unshift(...nb); else out.push(...nb); }
  if (cl.length) out.unshift(...cl);
  if (t.split(' ').some(w => /^(cost|costs|living|expensive|cheapest|cheap|affordable|affordability|rent|rents|gas|gasoline|petrol|coût|loyer|loyers|essence|abordable)$/.test(w))) out.unshift({ t: T('What it costs to live in each city', 'Ce que coûte la vie dans chaque ville'), s: T('Money · rent, gasoline, renters stretched, 44 cities', 'Argent · loyer, essence, locataires sous pression, 44 villes'), go: () => window.SHELL ? window.SHELL.go('co') : window.COSTLIVING?.open() });
  if (t.split(' ').some(w => /^(electricity|power|hydro|grid|nuclear|wind|solar|coal|gas|plant|plants|dam|dams|kwh|watts|électricité|électrique|centrale|centrales|éolien|solaire|nucléaire|barrage|barrages|réseau)$/.test(w))) out.unshift({ t: T('Where your power comes from', 'D’où vient votre électricité'), s: T('Energy · plants, mix since 2008, trade and prices', 'Énergie · centrales, sources depuis 2008, échanges et prix'), go: () => window.SHELL ? window.SHELL.go('pw') : window.POWER?.open() });
  if (t.split(' ').some(w => /^(pollution|polluter|polluters|emissions|emitter|smog|so2|sulphur|sulfur|mercury|lead|particulate|pm2\.5|npri|smokestack|pollution|polluants|pollueurs|mercure|plomb|soufre)$/.test(w))) out.unshift({ t: T('What industry puts in the air', 'Ce que l’industrie rejette dans l’air'), s: T('Environment · National Pollutant Release Inventory, 2002–2025', 'Environnement · Inventaire national des rejets de polluants, 2002–2025'), go: () => window.SHELL ? window.SHELL.go('po') : window.POLLUTION?.open() });
  if (t.split(' ').some(w => /^(drought|droughts|dry|drier|driest|dryness|rain|rainfall|precipitation|sécheresse|sécheresses|sec|sèche)$/.test(w))) out.unshift({ t: T('Where Canada is dry: every monthly drought map since 2002', 'Où le Canada manque d’eau : chaque carte mensuelle de la sécheresse depuis 2002'), s: T('Climate and land · Canadian Drought Monitor', 'Climat et territoire · Outil de surveillance des sécheresses'), go: () => window.SHELL ? window.SHELL.go('dr') : window.DROUGHT?.open() });
  if (t.split(' ').some(w => /^(mine|mines|mining|mineral|minerals|gold|nickel|copper|potash|coal|uranium|smelter|smelters|tailings|abandoned|orphaned|minière|minières|minerai|charbon)$/.test(w))) out.unshift({ t: T('What Canada mines, and what it left behind', 'Ce que le Canada exploite, et ce qu’il a laissé derrière'), s: T('Land and resources · NRCan map 900A and abandoned mines inventory', 'Territoire et ressources · carte 900A de RNCan et inventaire des mines abandonnées'), go: () => window.SHELL ? window.SHELL.go('mi') : window.MINES?.open() });
  if (t.split(' ').some(w => /^(hurricane|hurricanes|storm|storms|tropical|ouragan|ouragans|tempête|tempêtes|fiona|juan|igor|hazel|dorian|larry|cyclone)$/.test(w))) out.unshift({ t: T('Storms that reached Canada, 1851–2025', 'Les tempêtes qui ont atteint le Canada, 1851–2025'), s: T('Climate and land · NOAA hurricane database', 'Climat et territoire · base de données des ouragans de la NOAA'), go: () => window.SHELL ? window.SHELL.go('hu') : window.STORMS?.open() });
  if (t.split(' ').some(w => /^(fire|fires|wildfire|wildfires|burn|burned|burnt|smoke|feu|feux|incendie|incendies|forest|forests|2023)$/.test(w))) out.unshift({ t: T('Where Canada burns: every large wildfire since 1959', 'Où brûle le Canada : chaque grand feu depuis 1959'), s: T('Climate and land · National Fire Database', 'Climat et territoire · Base nationale de données sur les feux'), go: () => window.SHELL ? window.SHELL.go('fi') : window.FIRES?.open() });
  if (t.split(' ').some(w => /^(rail|rails|railway|railways|railroad|train|trains|cn|cp|cpkc|via|track|tracks|highway|highways|road|roads|ferry|ferries|port|ports|shipping|transport|transportation|traversier|chemin|routes)$/.test(w))) out.unshift({ t: T('How Canada moves', 'Comment le Canada se déplace'), s: T('Rail by operator, passenger trains, highways, ferries and ports', 'Rail par exploitant, trains de passagers, routes, traversiers et ports'), go: () => window.SHELL ? window.SHELL.go('mv') : window.MOVES?.open() });
  { const CH = [['tim_hortons', /^(tim|tims|timmies|timmy|timmys|hortons|horton|coffee|café|cafe|donut|donuts|doughnut|timbits|double-double|roll|rrrroll)$/, 'Where the Tims are', 'Où sont les Tim'],
      ['mcdonalds', /^(mcdonalds|mcdonald's|mcdonald|mcd|mcdo|mcdick's|mcdicks)$/, "Where every McDonald's is", 'Où sont les McDonald’s'], ['subway', /^(subway|subways)$/, 'Where every Subway is', 'Où sont les Subway'],
      ['dairy_queen', /^(dq|dairy|queen|blizzard)$/, 'Where every Dairy Queen is', 'Où sont les Dairy Queen'], ['mary_browns', /^(mary|brown's|browns|marybrowns)$/, "Where every Mary Brown's is", 'Où sont les Mary Brown’s'],
      ['dollarama', /^(dollarama|dollar)$/, 'Where every Dollarama is', 'Où sont les Dollarama'], ['shoppers', /^(shoppers|pharmaprix|pharmacy|pharmacie|drugstore)$/, 'Where every Shoppers Drug Mart is', 'Où sont les Shoppers / Pharmaprix'],
      ['walmart', /^(walmart|wal-mart)$/, 'Where every Walmart is', 'Où sont les Walmart'], ['costco', /^(costco)$/, 'Where every Costco is', 'Où sont les Costco'], ['home_depot', /^(depot|homedepot)$/, 'Where every Home Depot is', 'Où sont les Home Depot'],
      ['ikea', /^(ikea)$/, 'Where every IKEA is', 'Où sont les IKEA'], ['canada_post', /^(post|mail|poste|postes|postal)$/, 'Where every post office is', 'Où sont les bureaux de poste']];
    for (const [b, re, en, fr] of CH) if (t.split(' ').some(w => re.test(w))) out.unshift({ t: T(en, fr), s: T('Everyday Canada · every location on one map', 'Le Canada au quotidien · tous les emplacements sur une carte'), go: () => { location.hash = `#ev=${b}/dots`; } }); }
  if (t.split(' ').some(w => /^(water|drinking|boil|advisory|advisories|reserve|reserves|neskantaga)$/.test(w))) out.unshift({ t: 'Drinking water advisories still in place', s: 'Gaps worth fixing · Indigenous Services Canada', go: () => window.SHELL ? window.SHELL.go('wa') : window.WATER?.open() });
  if (t.split(' ').some(w => /^(gull|gulls|mouette|wildlife|faune|animal|animals|migration|bird|birds|oiseaux|arctic|arctique)$/.test(w))) out.unshift({ t: T('Animals on the move: ivory gulls through the seasons', 'Faune en mouvement : la mouette blanche au fil des saisons'), s: T('Climate and land · satellite tracking, 2010–2013', 'Climat et territoire · suivi satellite, 2010–2013'), go: () => { location.hash = '#cl=move/2020'; } });
  { const MV = [['elk_banff', /^(elk|wapiti|wapitis|banff)$/, 'Banff elk', 'Wapitis de Banff'], ['caribou_bc', /^(caribou|caribous)$/, 'Mountain caribou, BC', 'Caribous des montagnes (C.-B.)'], ['wolves_abbc', /^(wolf|wolves|loup|loups)$/, 'Rocky Mountain wolves', 'Loups des Rocheuses'],
      ['golden_eagle', /^(eagle|eagles|aigle|aigles)$/, 'Golden eagles', 'Aigles royaux'], ['osprey', /^(osprey|ospreys|balbuzard|balbuzards)$/, 'Ospreys', 'Balbuzards'], ['blue_whale', /^(whale|whales|baleine|baleines|rorqual)$/, 'Blue whales', 'Rorquals bleus'],
      ['hudsonian_godwit', /^(godwit|godwits|barge|barges)$/, 'Hudsonian godwits', 'Barges hudsoniennes'], ['zebra', /^(zebra|zebras|zèbre|zèbres|botswana)$/, 'Botswana zebras', 'Zèbres du Botswana'], ['wildebeest', /^(wildebeest|gnu|gnou|gnous|kenya)$/, 'Kenya wildebeest', 'Gnous du Kenya'],
      ['white_stork', /^(stork|storks|cigogne|cigognes)$/, 'White storks', 'Cigognes blanches'], ['humpback_aus', /^(humpback|humpbacks|bosse)$/, 'Humpback whales', 'Baleines à bosse'], ['arctic_tern', /^(tern|terns|sterne|sternes)$/, 'Arctic terns', 'Sternes arctiques']];
    for (const [id, re, en, fr] of MV) if (t.split(' ').some(w => re.test(w))) out.unshift({ t: T(`Animals on the move: ${en}`, `Faune en mouvement : ${fr}`), s: T('Climate and land · satellite tracking', 'Climat et territoire · suivi satellite'), go: () => { location.hash = `#cl=move/2020/a${id}/d0`; } }); }
  if (t.split(' ').some(w => /^(report|card|grade|grades|ranking|rank|bulletin|productivity|productivité|peers|oecd|ocde|calculator|afford|affordability|hours)$/.test(w))) out.unshift({ t: T('Report card: how your province ranks', 'Bulletin : le rang de votre province'), s: T('Gaps worth fixing · grades, hours of work, who fixed it, calculators, Canada vs peers', 'Écarts à combler · notes, heures de travail, calculateurs, le Canada et ses pairs'), go: () => window.SHELL ? window.SHELL.go('rc') : window.REPORT?.open() });
  const mw = t.split(' ').find(w => /^(grant|grants|contribution|contributions|contract|contracts|contractor|vendor|vendors|spending|spend|spent|budget|dollar|dollars|subsidy|subsidies|procurement|department|departments|ministry)$/.test(w));
  if (mw) { const tab = /^contract|vendor|procure/.test(mw) ? 'contracts' : /^grant|contrib|subsid/.test(mw) ? 'grants' : 'spend';
    out.unshift({ t: { spend: 'Where Ottawa’s money goes', grants: 'Grants and contributions', contracts: 'Federal contracts' }[tab], s: 'Follow the dollar · Public Accounts and proactive disclosure', go: () => window.SHELL ? window.SHELL.go('mn', { tab }) : window.MONEY?.open({ tab }) }); }
  return out.slice(0, 8);
}
function drawResults(v) { LAST_RESULTS = searchAll(v); document.getElementById('q-results').innerHTML = LAST_RESULTS.map((r, i) => `<button data-res="${i}" class="${i ? '' : 'first'}"><b>${r.t}</b><span>${r.s}</span></button>`).join('') || (v.trim() ? '<div class="none">No match. Try a province, a topic like “rent” or “jobs”, or a year.</div>' : ''); }
// where to start (2026-12-05): a place the visitor chose > their province guessed from the time zone (where.js) > all of Canada
const START_G = !STUDIO && !FIRST_HASH ? (PLACE.g || window.WHERE?.g || null) : null;
if (START_G) { state.p = START_G; update(); }
if (!STUDIO && !FIRST_HASH && (() => { try { return !localStorage.getItem('ctt-home-seen'); } catch (e) { return true; } })()) openHome();


// ================================================================ v2 views: race · scatter · trends · compare · change
// Every view reads the same published values as the map (m.value), for the year on the timeline. Nothing is estimated:
// a missing value is drawn as missing. Scatter plots show association only.
const VIEWS = [['map', T('Map', 'Carte')], ['race', T('Ranking', 'Classement')], ['scatter', T('X vs Y', 'X c. Y')], ['trends', T('Trends', 'Tendances')], ['compare', T('Compare', 'Comparer')], ['change', T('Change', 'Variation')]];
state.view = 'map'; state.y2m = 'gdppc'; state.cA = 'AB'; state.cB = 'ON'; state.y0 = null; state.trails = false;
const numericM = m => ['fill', 'spike'].includes(m.kind) && typeof m.value === 'function';
const vbar = document.createElement('div'); vbar.id = 'viewbar'; if (STUDIO) vbar.style.display = 'none'; vbar.setAttribute('role', 'tablist'); document.getElementById('app').appendChild(vbar);
// desktop: the view bar and the map buttons share one row under the map (phones: display: contents, so nothing moves there)
if (!STUDIO) { const row = document.createElement('div'); row.id = 'ctlrow'; document.getElementById('app').appendChild(row); row.append(vbar, document.getElementById('mapctl'));
  requestAnimationFrame(() => { if (!userMoved && !FLY && !isPhone()) { view = { ...view, ...fitView() }; theDeck.setProps({ viewState: view }); update(); } }); }
const tool = document.createElement('section'); tool.id = 'toolview'; tool.hidden = true; document.getElementById('app').appendChild(tool);
const colorOfM = (m, v) => { try { const c = m.color?.(v); return Array.isArray(c) ? cssc(c) : 'var(--accent)'; } catch (e) { return 'var(--accent)'; } };
const geoList = (m, y) => geosFor(m.split ? m.split(y) : true);
const shortName = g => ({ 'NT+NU': 'N.W.T. + Nunavut', NL: 'Newfoundland & Lab.', PE: 'P.E.I.', NT: 'N.W.T.', BC: 'British Columbia' })[g] || NAMES[g];
const fmtM = (m, v) => v == null ? '—' : m.fmt(v);
function niceTicks(lo, hi, n = 5) { if (!(hi > lo)) { hi = lo + 1; } const step0 = (hi - lo) / n, mag = 10 ** Math.floor(Math.log10(step0)), st = [1, 2, 2.5, 5, 10].map(k => k * mag).find(k => k >= step0);
  const a = Math.floor(lo / st) * st, out = []; for (let v = a; v <= hi + st * 0.001; v += st) out.push(+v.toFixed(10)); return out; }
function drawViewbar() { vbar.innerHTML = VIEWS.map(([k, l]) => `<button role="tab" data-view="${k}" class="${state.view === k ? 'on' : ''}" aria-selected="${state.view === k}">${l}</button>`).join(''); }
vbar.addEventListener('click', e => { const b = e.target.closest('[data-view]'); if (!b) return; state.view = b.dataset.view; update(); });

function placeTool() { if (narrow()) { tool.style.top = ''; return; } const L = document.getElementById('layers').getBoundingClientRect(); tool.style.top = Math.max(150, Math.round(L.bottom + 16)) + 'px'; }
const narrow = () => innerWidth <= 1100;   // phones and tablets: the view sits above the bottom sheet (CSS)
function drawTool() {
  drawViewbar(); document.body.classList.toggle('tool-on', state.view !== 'map');
  if (state.view === 'map') { tool.hidden = true; return; }
  tool.hidden = false; placeTool();
  const m = M[state.m], y = state.y;
  if (!numericM(m) && state.view !== 'compare') { tool.innerHTML = `<div class="tnote">“${m.label}” is not a numeric layer, so this view can’t show it. Pick a layer such as People, Median age or Unemployment rate.</div>`; return; }
  try { tool.innerHTML = ({ race: viewRace, scatter: viewScatter, trends: viewTrends, compare: viewCompare, change: viewChange })[state.view](m, y); }
  catch (e) { console.error(e); tool.innerHTML = `<div class="tnote">This view couldn’t be drawn for “${m.label}”.</div>`; }
}

// ---- Ranking: bars sorted by value for the year on the timeline (moves when you press play)
function viewRace(m, y) {
  const rows = geoList(m, y).map(g => [g, m.value(g, y)]), have = rows.filter(r => r[1] != null).sort((a, b) => b[1] - a[1]), miss = rows.filter(r => r[1] == null);
  const lo = Math.min(0, ...have.map(r => r[1])), hi = Math.max(0, ...have.map(r => r[1])), W = 100, X = v => (v - lo) / (hi - lo || 1) * W, z = X(0);
  const can = m.value('CAN', y);
  return `<header><b>${m.label}</b><span>${whenOf(m, y)} · ranked</span></header><div class="race">${have.map(([g, v], i) => {
      const a = Math.min(X(v), z), w = Math.abs(X(v) - z);
      return `<div class="rr ${state.p === g ? 'sel' : ''}" data-place="${g}"><span class="rn">${i + 1}</span><span class="rl">${shortName(g)}</span><span class="rt"><i style="left:${a.toFixed(2)}%;width:${Math.max(0.4, w).toFixed(2)}%;background:${colorOfM(m, v)}"></i>${can != null ? `<u style="left:${X(can).toFixed(2)}%"></u>` : ''}</span><span class="rv">${m.fmt(v)}</span></div>`; }).join('')}
    ${miss.length ? `<div class="rmiss">No published value: ${miss.map(r => shortName(r[0])).join(', ')}</div>` : ''}</div>
    <footer>${can != null ? `<span class="key"><u></u> Canada: ${m.fmt(can)}</span>` : ''}<span>Press ▶ to watch the ranking change year by year.</span></footer>`;
}

// ---- X vs Y: provinces as dots, x = the map's layer, y = a second layer; trails show the path through time
function viewScatter(mx, y) {
  const my = M[state.y2m] && state.y2m !== mx.id ? M[state.y2m] : M[mx.id === 'gdppc' ? 'ur' : 'gdppc'];
  const opts = MEASURES.filter(q => numericM(q) && q.id !== mx.id).map(q => `<option value="${q.id}" ${q.id === my.id ? 'selected' : ''}>${q.label}</option>`).join('');
  const yrsBoth = []; for (let t = Math.max(mx.years[0], my.years[0]); t <= Math.min(mx.years[1], my.years[1]); t++) if (geoList(mx, t).some(g => mx.value(g, t) != null && my.value(g, t) != null)) yrsBoth.push(t);
  const head = `<header><b>${mx.label}</b><span>vs</span><select data-y2m aria-label="Second layer">${opts}</select><label class="tr"><input type="checkbox" data-trails ${state.trails ? 'checked' : ''}> trails for all</label></header>`;
  if (!yrsBoth.length) return head + `<div class="tnote">These two layers have no years in common.</div>`;
  const t = yrsBoth.includes(y) ? y : yrsBoth.reduce((b, o) => Math.abs(o - y) < Math.abs(b - y) ? o : b);
  const geos = PROV.filter(g => yrsBoth.some(u => mx.value(g, u) != null && my.value(g, u) != null));
  const all = []; for (const g of geos) for (const u of yrsBoth) { const a = mx.value(g, u), b = my.value(g, u); if (a != null && b != null) all.push([a, b]); }
  const W = 560, H = 380, L = 84, R = 18, T = 14, B = 44, xs = all.map(d => d[0]), ys = all.map(d => d[1]);
  const xt = niceTicks(Math.min(...xs), Math.max(...xs)), yt = niceTicks(Math.min(...ys), Math.max(...ys));
  const X = v => L + (v - xt[0]) / (xt.at(-1) - xt[0]) * (W - L - R), Y = v => H - B - (v - yt[0]) / (yt.at(-1) - yt[0]) * (H - T - B);
  let g = `<g class="ax">${xt.map(v => `<line x1="${X(v)}" x2="${X(v)}" y1="${T}" y2="${H - B}"/><text x="${X(v)}" y="${H - B + 16}" text-anchor="middle">${mx.fmt(v)}</text>`).join('')}${yt.map(v => `<line x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}"/><text x="${L - 8}" y="${Y(v) + 4}" text-anchor="end">${my.fmt(v)}</text>`).join('')}</g>`;
  g += `<text class="axl" x="${(L + W - R) / 2}" y="${H - 6}" text-anchor="middle">${mx.label} →</text><text class="axl" transform="translate(14 ${(T + H - B) / 2}) rotate(-90)" text-anchor="middle">${my.label} →</text>`;
  const pop = gg => popAt(gg, t) || popAt(gg, YMAX) || 1e5, rad = gg => 4 + Math.sqrt(pop(gg) / 16e6) * 16;
  for (const gg of geos) {
    if (state.trails || state.p === gg) { const pts = yrsBoth.filter(u => u <= t).map(u => [mx.value(gg, u), my.value(gg, u)]).filter(d => d[0] != null && d[1] != null);
      if (pts.length > 1) g += `<path class="trail ${state.p === gg ? 'sel' : ''}" d="${pts.map((d, i) => (i ? 'L' : 'M') + X(d[0]).toFixed(1) + ',' + Y(d[1]).toFixed(1)).join('')}"/>`; }
  }
  for (const gg of geos) { const a = mx.value(gg, t), b = my.value(gg, t); if (a == null || b == null) continue;
    g += `<g class="dot ${state.p === gg ? 'sel' : ''}" data-place="${gg}"><circle cx="${X(a).toFixed(1)}" cy="${Y(b).toFixed(1)}" r="${rad(gg).toFixed(1)}" fill="${colorOfM(mx, a)}"/><text x="${(X(a) + rad(gg) + 4).toFixed(1)}" y="${(Y(b) + 4).toFixed(1)}">${gg}</text><title>${NAMES[gg]}: ${mx.fmt(a)} · ${my.fmt(b)} (${t})</title></g>`; }
  return head + `<svg class="sc" viewBox="0 0 ${W} ${H}">${g}</svg><footer><span>${t}${t !== y ? ` (nearest year with both; map shows ${y})` : ''} · dot size = population · colour = ${mx.label}</span><span>Click a dot to follow one place through time.</span><span class="assoc">Shows association only, not cause and effect.</span></footer>`;
}

// ---- Trends: one small chart per province on a shared scale, Canada as a grey reference line
function viewTrends(m, y) {
  const geos = PROV.filter(g => { for (let t = m.years[0]; t <= m.years[1]; t++) if (m.value(g, t) != null) return true; return false; });
  const vals = []; for (const g of [...geos, 'CAN']) for (let t = m.years[0]; t <= m.years[1]; t++) { const v = m.value(g, t); if (v != null) vals.push(v); }
  const lo = Math.min(...vals), hi = Math.max(...vals), W = 150, H = 70, X = t => (t - m.years[0]) / (m.years[1] - m.years[0] || 1) * W, Y = v => H - 4 - (v - lo) / (hi - lo || 1) * (H - 10);
  const line = g => { let d = '', pen = false; for (let t = m.years[0]; t <= m.years[1]; t++) { const v = m.value(g, t); if (v == null) { pen = false; continue; } d += (pen ? 'L' : 'M') + X(t).toFixed(1) + ',' + Y(v).toFixed(1); pen = true; } return d; };
  const can = line('CAN'), cx = X(Math.max(m.years[0], Math.min(m.years[1], y)));
  return `<header><b>${m.label}</b><span>${m.years[0]}–${m.years[1]} · same scale in every chart · grey = Canada</span></header><div class="sm">${geos.map(g => { const v = m.value(g, y);
    return `<div class="smc ${state.p === g ? 'sel' : ''}" data-place="${g}"><div class="smh"><b>${shortName(g)}</b><span>${v == null ? '—' : m.fmt(v)}</span></div><svg viewBox="0 0 ${W} ${H}">${can ? `<path d="${can}" class="cn"/>` : ''}<path d="${line(g)}" class="pv"/><line x1="${cx}" x2="${cx}" y1="0" y2="${H}" class="cur"/></svg></div>`; }).join('')}</div>
    <footer><span>Scale ${m.fmt(lo)} to ${m.fmt(hi)}. Line breaks mark years with no published value.</span></footer>`;
}

// ---- Compare: two places across every numeric layer for one year
function viewCompare(m, y) {
  const opt = sel => PROV.concat('CAN').map(g => `<option value="${g}" ${g === sel ? 'selected' : ''}>${NAMES[g]}</option>`).join('');
  const A = state.cA, B = state.cB;
  const rows = MEASURES.filter(numericM).map(q => { const t = clampYear(q, y), a = q.value(A, t), b = q.value(B, t); return { q, t, a, b }; }).filter(r => r.a != null || r.b != null);
  const bySec = {}; for (const r of rows) (bySec[SEC_OF[r.q.group]] ||= []).push(r);
  const bar = (v, mx) => v == null ? '' : `<i style="width:${Math.min(100, Math.abs(v) / (mx || 1) * 100).toFixed(1)}%"></i>`;
  return `<header><select data-ca aria-label="First place">${opt(A)}</select><span>vs</span><select data-cb aria-label="Second place">${opt(B)}</select><span>${y} (or the nearest published year)</span></header>
    <div class="cmp">${Object.entries(bySec).map(([sec, rs]) => `<div class="cs"><div class="csh">${sec}</div>${rs.map(({ q, t, a, b }) => { const mx = Math.max(Math.abs(a ?? 0), Math.abs(b ?? 0));
      return `<div class="cr ${q.id === state.m ? 'on' : ''}" data-m="${q.id}"><span class="cl">${q.label}${t !== y ? ` <em>${t}</em>` : ''}</span><span class="ca ${a != null && b != null && a > b ? 'hi' : ''}">${fmtM(q, a)}<b>${bar(a, mx)}</b></span><span class="cb ${a != null && b != null && b > a ? 'hi' : ''}">${fmtM(q, b)}<b>${bar(b, mx)}</b></span></div>`; }).join('')}</div>`).join('')}</div>
    <footer><span>Bold = the higher value; higher is not always better. Click a row to show that layer on the map.</span></footer>`;
}

// ---- Change: how much each place changed between two years (published values at both ends)
function viewChange(m, y) {
  const span = []; for (let t = m.years[0]; t <= m.years[1]; t++) if (geoList(m, t).some(g => m.value(g, t) != null)) span.push(t);
  let y0 = state.y0 && span.includes(state.y0) && state.y0 < y ? state.y0 : span.find(t => t < y);
  if (y0 == null) return `<header><b>${m.label}</b></header><div class="tnote">Pick a later year on the timeline: there is no earlier published year to compare with.</div>`;
  const rel = DIFF[m.id] === 'level';
  const rows = PROV.concat('CAN').map(g => { const a = m.value(g, y0), b = m.value(g, y); return [g, a, b, a == null || b == null ? null : rel ? (b / a - 1) * 100 : b - a]; });
  const have = rows.filter(r => r[3] != null && r[0] !== 'CAN').sort((a, b) => b[3] - a[3]), miss = rows.filter(r => r[3] == null && r[0] !== 'CAN'), can = rows.find(r => r[0] === 'CAN');
  const mx = Math.max(...have.map(r => Math.abs(r[3])), 1e-9);
  const d = v => rel ? signed(v, 1) + '%' : (m.absFmt ? m.absFmt(v) : signed(v, Math.abs(v) < 10 ? 1 : 0) + (['pp'].includes(DIFF[m.id]) ? ' pts' : ''));
  const yrs = span.filter(t => t < y).map(t => `<option ${t === y0 ? 'selected' : ''}>${t}</option>`).join('');
  return `<header><b>${m.label}</b><span>change from</span><select data-y0 aria-label="Start year">${yrs}</select><span>to ${y}${rel ? ' (percent change)' : ''}</span></header>
    <div class="chg">${have.map(([g, a, b, v]) => `<div class="gr ${state.p === g ? 'sel' : ''}" data-place="${g}"><span class="rl">${shortName(g)}</span><span class="gt"><i class="${v >= 0 ? 'up' : 'dn'}" style="width:${(Math.abs(v) / mx * 50).toFixed(2)}%"></i></span><span class="rv">${d(v)}</span><span class="ft">${m.fmt(a)} → ${m.fmt(b)}</span></div>`).join('')}
    ${miss.length ? `<div class="rmiss">Not comparable (missing a year): ${miss.map(r => shortName(r[0])).join(', ')}</div>` : ''}</div>
    <footer>${can?.[3] != null ? `<span>Canada: ${d(can[3])} (${m.fmt(can[1])} → ${m.fmt(can[2])})</span>` : ''}<span>Both ends are published values; nothing in between is estimated.</span></footer>`;
}
tool.addEventListener('change', e => { const t = e.target;
  if (t.matches('[data-y2m]')) state.y2m = t.value; if (t.matches('[data-trails]')) state.trails = t.checked; if (t.matches('[data-ca]')) state.cA = t.value; if (t.matches('[data-cb]')) state.cB = t.value; if (t.matches('[data-y0]')) state.y0 = +t.value; drawTool(); });
tool.addEventListener('click', e => { const r = e.target.closest('[data-m]'); if (r && state.view === 'compare') { state.m = r.dataset.m; state.y = clampYear(M[state.m], state.y); state.view = 'map'; update(); return; }
  const p = e.target.closest('[data-place]'); if (p) { state.p = p.dataset.place === 'CAN' ? null : p.dataset.place; state.city = null; update(); } });

window.__toolReady = true; drawTool();
window.CTX2 = { searchAll, openHome, closeHome, HOME_CARDS };
window.CTX = { STORY, openStory, studioConfig,  over, overList, MEASURES, YMIN, YMAX, FIT, FIT_PTS, measureFit, state, update, M, setSheet, getView: () => view, fitView, boundView, deck: theDeck, clampYear, CITIES, MAPPED, PATHS, openPath, cmpRow, diffText };
window.READY = true;
