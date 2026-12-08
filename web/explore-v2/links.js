// Related maps (2026-12-06): every world ends with links to the worlds that share its subject, the first threads of
// the "spider web". The reason under each link names what the two maps have in common; it never says one causes the other.
const T = window.T || ((e) => e);
const W = {
  fi: [T('Where Canada burns', 'Là où le Canada brûle'), 'fire'],
  dr: [T('Where Canada is dry', 'Où le Canada manque d’eau'), 'drop'],
  hu: [T('Storms that reached Canada', 'Les tempêtes qui ont atteint le Canada'), 'wind'],
  mi: [T('What Canada mines, and what it left behind', 'Ce que le Canada exploite, et ce qu’il a laissé derrière'), 'pick'],
  po: [T('What industry puts in the air', 'Ce que l’industrie rejette dans l’air'), 'smoke'],
  pw: [T('Where your power comes from', 'D’où vient votre électricité'), 'bolt'],
  mv: [T('How Canada moves', 'Comment le Canada se déplace'), 'rail'],
  co: [T('What it costs to live in each city', 'Ce que coûte la vie dans chaque ville'), 'coin'],
  ev: [T('Everyday places', 'Lieux du quotidien'), 'pin'],
  wa: [T('Drinking water advisories', 'Avis concernant l’eau potable'), 'drop'],
  rc: [T('How is your province doing?', 'Comment s’en tire votre province?'), 'card'],
  mn: [T('Follow the dollar', 'Suivre l’argent'), 'coin'],
};
// [from, to, why]: the shared subject, said plainly
const L = [
  ['dr', 'fi', T('Same years, same places: set the dry months beside the fire seasons.', 'Mêmes années, mêmes lieux : comparez les mois secs et les saisons de feux.')],
  ['fi', 'dr', T('Every monthly drought map since 2002, to set beside each fire year.', 'Chaque carte mensuelle de la sécheresse depuis 2002, à côté de chaque année de feux.')],
  ['fi', 'po', T('Another kind of air: what industrial sites report releasing, by year.', 'Une autre forme d’air : ce que les sites industriels déclarent rejeter, par année.')],
  ['dr', 'hu', T('The other extreme: storms that came within 100 km of Canada.', 'L’autre extrême : les tempêtes passées à moins de 100 km du Canada.')],
  ['hu', 'dr', T('The other extreme: where and when Canada went dry.', 'L’autre extrême : où et quand le Canada a manqué d’eau.')],
  ['hu', 'fi', T('Another hazard mapped year by year: every big wildfire since 1959.', 'Un autre risque, année par année : chaque grand feu depuis 1959.')],
  ['mi', 'po', T('Smelters and mines report what they release to the air.', 'Fonderies et mines déclarent ce qu’elles rejettent dans l’air.')],
  ['mi', 'mv', T('The rail lines and ports that carry what is mined.', 'Les chemins de fer et les ports qui transportent ce qui est extrait.')],
  ['pw', 'po', T('Power plants are among the facilities that report what they release to the air.', 'Les centrales font partie des installations qui déclarent leurs rejets dans l’air.')],
  ['pw', 'co', T('Electricity is one of the costs of living, city by city.', 'L’électricité est un des coûts de la vie, ville par ville.')],
  ['pw', 'dr', T('Most of Canada’s power is hydro; here is where and when the country ran dry.', 'L’essentiel de l’électricité canadienne est hydraulique; voici où et quand le pays a manqué d’eau.')],
  ['po', 'pw', T('Coal and gas power plants, and where each province gets its electricity.', 'Les centrales au charbon et au gaz, et d’où chaque province tire son électricité.')],
  ['co', 'pw', T('What 1,000 kWh of electricity costs in 12 Canadian cities.', 'Ce que coûtent 1 000 kWh d’électricité dans 12 villes canadiennes.')],
  ['po', 'mi', T('Where the mines and smelters are, and the abandoned sites.', 'Où sont les mines et les fonderies, et les sites abandonnés.')],
  ['po', 'mv', T('The rail, roads and ports between the industrial sites.', 'Les voies ferrées, routes et ports entre les sites industriels.')],
  ['po', 'fi', T('Wildfire smoke is not in the industry inventory; here is where the fires burned.', 'La fumée des feux n’est pas dans l’inventaire industriel; voici où les feux ont brûlé.')],
  ['mv', 'mi', T('What the freight lines reach: producing mines and smelters.', 'Ce que les lignes de fret desservent : mines et fonderies en activité.')],
  ['mv', 'ev', T('Everyday places along the same roads.', 'Les lieux du quotidien le long des mêmes routes.')],
  ['co', 'rc', T('Rent, wages and homes, graded province by province.', 'Loyer, salaires et logements, notés province par province.')],
  ['co', 'mn', T('Where public money comes from and goes.', 'D’où vient l’argent public et où il va.')],
  ['co', 'ev', T('Where the everyday chains are, city by city.', 'Où sont les chaînes du quotidien, ville par ville.')],
  ['ev', 'co', T('What it costs to live in the same cities.', 'Ce que coûte la vie dans les mêmes villes.')],
  ['ev', 'mv', T('The roads and rail between them.', 'Les routes et les voies ferrées entre eux.')],
  ['wa', 'rc', T('Water advisories are one line of each province’s report card.', 'Les avis sur l’eau sont une ligne du bulletin de chaque province.')],
  ['wa', 'mi', T('Abandoned mine sites, another legacy on the land.', 'Les sites miniers abandonnés, un autre héritage sur le territoire.')],
  ['rc', 'co', T('The same rent and costs, city by city.', 'Les mêmes loyers et coûts, ville par ville.')],
  ['rc', 'wa', T('Every long-term drinking water advisory, mapped.', 'Chaque avis à long terme sur l’eau potable, cartographié.')],
];
const BY = L.reduce((m, [a, b, why]) => ((m[a] ||= []).push([b, why]), m), {});
const ICON = { fire: '<path d="M12 3c1 4 5 5 5 10a5 5 0 0 1-10 0c0-3 2-4 2-7 2 1 3 3 3 5"/>', drop: '<path d="M12 3s6 7 6 11a6 6 0 0 1-12 0c0-4 6-11 6-11z"/>', wind: '<path d="M3 9h12a3 3 0 1 0-3-3 M3 15h16a3 3 0 1 1-3 3"/>',
  pick: '<path d="M4 20l9-9 M14 4c3 0 6 2 6 5-2-1-4-2-6-2-2 0-4 1-6 2 0-3 3-5 6-5z"/>', smoke: '<path d="M6 20h12 M8 20v-6h8v6 M10 11c0-2 2-2 2-4s2-2 2-4"/>', rail: '<path d="M7 3v18 M17 3v18 M7 7h10 M7 12h10 M7 17h10"/>',
  coin: '<circle cx="12" cy="12" r="8"/><path d="M12 8v8 M9.5 10c0-1 1-1.6 2.5-1.6s2.5.6 2.5 1.6-1 1.4-2.5 1.8-2.5.8-2.5 1.8 1 1.6 2.5 1.6 2.5-.6 2.5-1.6"/>',
  pin: '<path d="M12 21s7-6 7-12a7 7 0 0 0-14 0c0 6 7 12 7 12z"/><circle cx="12" cy="9" r="2.5"/>', card: '<path d="M6 3h9l4 4v14H6z M9 12h6 M9 16h4"/>', bolt: '<path d="M13 2L5 14h6l-1 8 8-12h-6z"/>' };
function block(id) {
  const rel = BY[id]; if (!rel) return null;
  const d = document.createElement('div'); d.className = 'nbx-related';
  d.innerHTML = `<h4>${T('Related maps', 'Cartes liées')}</h4>${rel.map(([to, why]) => `<button data-relgo="${to}"><svg viewBox="0 0 24 24" aria-hidden="true">${ICON[W[to][1]]}</svg><span><b>${W[to][0]}</b><i>${why}</i></span><em aria-hidden="true">→</em></button>`).join('')}`;
  return d;
}
const host = id => document.getElementById(id === 'rc' ? 'rc-body' : `${id}-side`);
function ensure() {
  for (const id of Object.keys(BY)) {
    const h = host(id); if (!h || h.closest('[hidden]')) continue;
    if (!h.querySelector(':scope > .nbx-related, :scope > .rc > .nbx-related')) { const b = block(id); if (b) (id === 'rc' ? (h.querySelector('.rc') || h) : h).appendChild(b); }
  }
}
let queued = false;
new MutationObserver(() => { if (queued) return; queued = true; requestAnimationFrame(() => { queued = false; ensure(); }); }).observe(document.body, { childList: true, subtree: true });
document.addEventListener('click', e => {
  const b = e.target.closest('[data-relgo]'); if (!b) return;
  const to = b.dataset.relgo; window.SHELL ? window.SHELL.go(to) : null;
});
window.RELATED = { links: L, worlds: W };
