// About and sources: who made this, how the numbers are handled, every source with its licence and attribution,
// and how to report a mistake. The source list is built from the project's registry, the same file the pipeline uses to
// check every raw file, so it can't drift from what the explorer actually shows.
const BASE = document.documentElement.dataset.base || '..';
const J = u => window.__DATA?.[u] ? Promise.resolve(window.__DATA[u]) : fetch(u.replace(/^\.\.\//, BASE + '/')).then(r => { if (!r.ok) throw new Error(u); return r.json(); });
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const T = window.T || ((e) => e), FR = window.LANG === 'fr';
const fmtDate = d => { const t = new Date(d + 'T12:00:00'); return isNaN(t) ? d : t.toLocaleDateString(FR ? 'fr-CA' : 'en-CA', { year: 'numeric', month: 'long', day: 'numeric' }); };
const linkOf = s => s.landing_url || (s.doi ? (s.doi.startsWith('http') ? s.doi : 'https://doi.org/' + s.doi) : '');

let REG, el, ready, prevHash = '';
const ORDER = ['Statistics Canada', 'Immigration, Refugees and Citizenship Canada (IRCC)', 'Canada Mortgage and Housing Corporation (CMHC), via Statistics Canada', 'Environment and Climate Change Canada',
  'Public Services and Procurement Canada (Receiver General)', 'Treasury Board of Canada Secretariat (departmental disclosures)', 'Elections Canada', 'Library of Parliament', 'World Glacier Monitoring Service (WGMS)', 'Natural Earth'];

function build() {
  el = document.createElement('section'); el.id = 'ab'; el.className = 'world'; el.hidden = true; el.setAttribute('aria-label', T('About and sources', 'À propos et sources'));
  el.innerHTML = `<header class="w-head"><div class="w-title"><span class="kick">${T('About', 'À propos')}</span><h1>${T('About and sources', 'À propos et sources')}</h1></div><nav class="w-tabs" id="ab-tabs"><button data-abj="ab-what" class="on">${T('What this is', 'Ce que c’est')}</button><button data-abj="ab-rules">${T('How numbers are handled', 'Comment les chiffres sont traités')}</button><button data-abj="ab-src">Sources</button><button data-abj="ab-fix">${T('Report a mistake', 'Signaler une erreur')}</button></nav></header><div class="w-body" id="ab-body"></div>`;
  document.body.appendChild(el);
  el.addEventListener('click', e => { const j = e.target.closest('[data-abj]'); if (j) { el.querySelector('#' + j.dataset.abj)?.scrollIntoView({ behavior: 'smooth', block: 'start' }); el.querySelectorAll('[data-abj]').forEach(b => b.classList.toggle('on', b === j)); } });
}
function render() {
  const srcs = Object.entries(REG).map(([id, s]) => ({ id, ...s }));
  const pubs = [...new Set(srcs.map(s => s.publisher))].sort((a, b) => (ORDER.indexOf(a) + 1 || 99) - (ORDER.indexOf(b) + 1 || 99));
  const latest = srcs.map(s => s.retrieved).filter(Boolean).sort().pop();
  const card = s => `<li class="srow"><div class="st"><b>${esc(s.title)}</b>${s.table_id ? ` <span class="tid">${esc(s.table_id)}</span>` : ''}</div>
      <div class="smeta">${[s.reporting_period, s.retrieved ? T('retrieved ', 'récupéré le ') + fmtDate(s.retrieved) : '', s.units].filter(Boolean).map(esc).join(' · ')}</div>
      <div class="sa">${esc(s.attribution || '')}</div>
      <div class="sl">${linkOf(s) ? `<a href="${esc(linkOf(s))}" target="_blank" rel="noopener">${T('Source page', 'Page de la source')} ↗</a>` : ''}${s.licence ? `<span>${T('Licence: ', 'Licence : ')}${s.licence_url ? `<a href="${esc(s.licence_url)}" target="_blank" rel="noopener">${esc(s.licence)}</a>` : esc(s.licence)}</span>` : ''}</div>
      ${(s.limitations || []).length ? `<details><summary>${T('Limitations', 'Limites')}</summary><ul>${s.limitations.map(l => `<li>${esc(l)}</li>`).join('')}</ul></details>` : ''}</li>`;
  el.querySelector('#ab-body').innerHTML = `<div class="ab">
    ${FR ? `<section id="ab-what" class="ab-s"><h2>Ce que c’est</h2>
      <p class="big">Le Canada au fil du temps est un outil gratuit et indépendant pour explorer les données officielles du Canada : population, lieux, argent et climat, surtout de 1971 à aujourd’hui.</p>
      <p>Il est réalisé par <b>The Canadian Data Project</b> (<a href="https://x.com/CanadaAnalytics" target="_blank" rel="noopener">@CanadaAnalytics</a> sur X, et sur YouTube). Il n’est ni affilié ni approuvé par le gouvernement du Canada, Statistique Canada, la SCHL, Élections Canada ou toute autre source ci-dessous.</p>
      <p>On y trouve le Canada au fil du temps (provinces et territoires année par année), les quartiers (secteurs de recensement de 50 villes, Recensement de 2021), le climat et le territoire (stations météo, glaciers, feux de forêt), le Canada au quotidien (rail, routes, commerces) et Suivre l’argent (dépenses, subventions et contrats fédéraux).</p>
      <p class="muted">Données récupérées pour la dernière fois le ${latest ? fmtDate(latest) : '—'}. ${srcs.length} sources.</p></section>
    <section id="ab-rules" class="ab-s"><h2>Comment les chiffres sont traités</h2>
      <ol class="rules">
        <li><b>Chaque chiffre vient d’un fichier source.</b> Chaque fichier brut est téléchargé une fois, identifié par son empreinte (SHA-256) et vérifié de nouveau à chaque reconstruction des données. Les chiffres sont calculés par du code à partir de ces fichiers, jamais saisis à la main.</li>
        <li><b>Manquant n’est pas zéro.</b> Une valeur supprimée, non recueillie ou pas encore publiée est montrée vide, grise ou creuse, jamais comme 0 et jamais devinée.</li>
        <li><b>Le provisoire est indiqué.</b> Les estimations que la source révisera sont marquées « provisoire » là où elles apparaissent.</li>
        <li><b>Seulement des calculs simples et expliqués.</b> Sommes, différences, parts, valeurs par habitant et moyennes, chacune expliquée là où elle apparaît. Aucune prévision, aucun modèle, aucun ajustement que la source n’a pas fait.</li>
        <li><b>Côte à côte, pas cause et effet.</b> Deux choses montrées ensemble ne sont pas présentées comme liées. Quand un changement dans la façon de recueillir les données pourrait ressembler à un vrai changement, la page le dit.</li>
        <li><b>Non partisan.</b> Aucun parti, gouvernement ou position n’est favorisé. Les dates des gouvernements sont données seulement comme contexte.</li>
        <li><b>Vérifié.</b> Des contrôles automatiques comparent les données de l’outil aux fichiers bruts, et chaque page, mesure et année est ouverte dans un navigateur pour y chercher des erreurs avant chaque mise à jour.</li>
      </ol></section>
    <section id="ab-src" class="ab-s"><h2>Sources</h2>
      <p>Contient de l’information visée par la <a href="https://ouvert.canada.ca/fr/licence-du-gouvernement-ouvert-canada" target="_blank" rel="noopener">Licence du gouvernement ouvert – Canada</a> et la <a href="https://www.statcan.gc.ca/fr/reference/licence" target="_blank" rel="noopener">Licence ouverte de Statistique Canada</a>. Les titres, descriptions et limites ci-dessous sont ceux des sources, en anglais.</p>
      ${pubs.map(p => `<h3>${esc(p)} <small>${srcs.filter(s => s.publisher === p).length}</small></h3><ul class="slist">${srcs.filter(s => s.publisher === p).sort((a, b) => (a.title > b.title) - (a.title < b.title)).map(card).join('')}</ul>`).join('')}</section>
    <section id="ab-fix" class="ab-s"><h2>Signaler une erreur</h2>
      <p>Si un chiffre semble faux, écrivez à <a href="https://x.com/CanadaAnalytics" target="_blank" rel="noopener">@CanadaAnalytics</a> sur X avec le lien de la page (l’adresse garde votre vue exacte) et ce que vous attendiez. Les corrections sont vérifiées auprès de la source et intégrées à la mise à jour suivante.</p>
      <p class="muted">Confidentialité : ce site n’utilise ni témoins (cookies) ni publicité. Votre navigateur se souvient seulement de vos choix (langue, mode clair ou sombre, l’endroit choisi) et des visites guidées déjà vues.</p></section>
  ` : `<section id="ab-what" class="ab-s"><h2>What this is</h2>
      <p class="big">Canada Through Time is a free, independent explorer of official Canadian data: people, places, money and climate, mostly from 1971 to today.</p>
      <p>It is made by <b>The Canadian Data Project</b> (<a href="https://x.com/CanadaAnalytics" target="_blank" rel="noopener">@CanadaAnalytics</a> on X, and on YouTube). It is not affiliated with, or endorsed by, the Government of Canada, Statistics Canada, CMHC, Elections Canada or any other source listed here. The sources’ use of their data here does not mean they endorse this site.</p>
      <p>It covers <b>Canada over time</b> (provinces and territories year by year), <b>Neighbourhoods</b> (census tracts in 50 cities, 2021 Census), <b>Climate and land</b> (weather stations, glaciers, wildfires), <b>Everyday Canada</b> (rail, roads, ferries, ports and stores) and <b>Follow the dollar</b> (federal spending, grants and contracts).</p>
      <p class="muted">Data last retrieved ${latest ? fmtDate(latest) : '—'}. ${srcs.length} sources.</p></section>
    <section id="ab-rules" class="ab-s"><h2>How numbers are handled</h2>
      <ol class="rules">
        <li><b>Every number comes from a source file.</b> Each raw file is downloaded once, fingerprinted (SHA-256) and checked again every time the data is rebuilt. Numbers are computed by code from those files, never typed in by hand.</li>
        <li><b>Missing is not zero.</b> When a value is suppressed, not collected or not yet published, it is shown as blank, grey or hollow, never as 0 and never filled in by guessing.</li>
        <li><b>Preliminary is labelled.</b> Estimates that the source will revise are marked preliminary where they appear.</li>
        <li><b>Only simple, stated arithmetic.</b> Sums, differences, shares, per-person figures and averages, each explained where it’s shown. No forecasts, no models, no adjustments the source didn’t make.</li>
        <li><b>Side by side, not cause and effect.</b> Two things shown together are not claimed to be connected. Where a change in how data was collected could look like a real change (for example, grant disclosure rules in 2018), the page says so.</li>
        <li><b>Non-partisan.</b> No party, government or position is favoured. Dates of governments are shown for context only.</li>
        <li><b>Tested.</b> Automated checks compare the explorer’s data against the raw files, and every page, measure and year is opened in a browser to look for errors before each update.</li>
      </ol></section>
    <section id="ab-src" class="ab-s"><h2>Sources</h2>
      <p>Contains information licensed under the <a href="https://open.canada.ca/en/open-government-licence-canada" target="_blank" rel="noopener">Open Government Licence – Canada</a> and the <a href="https://www.statcan.gc.ca/en/reference/licence" target="_blank" rel="noopener">Statistics Canada Open Licence</a>. Glacier data: WGMS (2026), Fluctuations of Glaciers Database, World Glacier Monitoring Service, Zurich, Switzerland, doi:10.5904/wgms-fog-2026-02-10. Base map: Natural Earth (public domain).</p>
      ${pubs.map(p => `<h3>${esc(p)} <small>${srcs.filter(s => s.publisher === p).length}</small></h3><ul class="slist">${srcs.filter(s => s.publisher === p).sort((a, b) => (a.title > b.title) - (a.title < b.title)).map(card).join('')}</ul>`).join('')}</section>
    <section id="ab-fix" class="ab-s"><h2>Report a mistake</h2>
      <p>If a number looks wrong, send a message to <a href="https://x.com/CanadaAnalytics" target="_blank" rel="noopener">@CanadaAnalytics</a> on X with the page link (the address bar keeps your exact view) and what you expected. Corrections are checked against the source and fixed in the next update.</p>
      <p class="muted">Privacy: this site uses no cookies and no ads. Your browser remembers only your choices (language, light or dark, a place you picked) and which tours you’ve seen. Your starting province comes from your device’s time zone, read on your device; nothing is sent anywhere.</p></section>
  `}</div>`;
}
async function open(opts = {}) {
  if (!el) build();
  if (!location.hash.startsWith('#about')) prevHash = location.hash;
  el.hidden = false; document.body.classList.add('nb-on');
  if (!ready) ready = J('../data/explorer/registry.json').then(r => { REG = r; render(); });
  await ready;
  if (location.hash !== '#about') history.replaceState(null, '', '#about');
  if (opts.section) el.querySelector('#' + opts.section)?.scrollIntoView({ block: 'start' }); else el.querySelector('#ab-body').scrollTop = 0;
}
function close() { el.hidden = true; document.body.classList.remove('nb-on'); history.replaceState(null, '', prevHash || location.pathname + location.search); dispatchEvent(new Event('nb-close')); }
window.ABOUT = { open, close };
if (location.hash === '#about') open();
