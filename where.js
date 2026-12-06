// Where to start: the visitor's own province, guessed from the browser's time zone (and language, for Ontario/Quebec,
// which share America/Toronto). Nothing is looked up and nothing leaves the device: the browser already knows its zone.
// Order of trust: an address in the link > a place the visitor chose (ct.place) > this guess > all of Canada.
// Built to grow into the globe: outside Canada, `country` says where the visitor is (from the zone), so a future
// country view can open there.
(function () {
  const TZ = {
    'America/St_Johns': 'NL', 'America/Goose_Bay': 'NL', 'America/Halifax': 'NS', 'America/Glace_Bay': 'NS', 'America/Moncton': 'NB',
    'America/Montreal': 'QC', 'America/Blanc-Sablon': 'QC', 'America/Toronto': 'ON', 'America/Nipigon': 'ON', 'America/Thunder_Bay': 'ON',
    'America/Rainy_River': 'ON', 'America/Atikokan': 'ON', 'America/Winnipeg': 'MB', 'America/Regina': 'SK', 'America/Swift_Current': 'SK',
    'America/Edmonton': 'AB', 'America/Vancouver': 'BC', 'America/Dawson_Creek': 'BC', 'America/Fort_Nelson': 'BC', 'America/Creston': 'BC',
    'America/Whitehorse': 'YT', 'America/Dawson': 'YT', 'America/Yellowknife': 'NT', 'America/Inuvik': 'NT',
    'America/Iqaluit': 'NU', 'America/Pangnirtung': 'NU', 'America/Rankin_Inlet': 'NU', 'America/Resolute': 'NU', 'America/Cambridge_Bay': 'NU',
    'Canada/Newfoundland': 'NL', 'Canada/Atlantic': 'NS', 'Canada/Eastern': 'ON', 'Canada/Central': 'MB', 'Canada/Saskatchewan': 'SK',
    'Canada/Mountain': 'AB', 'Canada/Pacific': 'BC', 'Canada/Yukon': 'YT',
  };
  let tz = '', lang = '';
  try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ''; } catch (e) { /* very old browser */ }
  try { lang = (navigator.language || '').toLowerCase(); } catch (e) { /* none */ }
  let g = TZ[tz] || null;
  if (g === 'ON' && lang.startsWith('fr')) g = 'QC';   // America/Toronto covers both; French speakers there are mostly in Quebec
  const q = new URLSearchParams(location.search).get('where');   // ?where=AB to test or share a province start
  if (q && /^(NL|PE|NS|NB|QC|ON|MB|SK|AB|BC|YT|NT|NU|out)$/.test(q)) g = q === 'out' ? null : q;
  const inCanada = !!g;
  window.WHERE = { g, tz, inCanada, how: q ? 'link' : 'tz', outside: !inCanada && !!tz && !(q === null && tz.startsWith('Canada/')) };
})();
