// v3 bar-race Short. Every frame is a pure function of its number (window.CTT.renderFrame), so renders are reproducible.
// Data: explorer/pr_citizenship.json, built by pipeline/ingest_ircc_pr.py from IRCC open data (admissions of permanent
// residents by country of citizenship). Printed numbers are the published value for the year on screen; bar lengths and
// positions glide between consecutive years as animation (disclosed on screen). Story text comes from the configuration,
// which tools/build_race_config.py writes from computed figures.
const Q = new URLSearchParams(location.search);
const SC = JSON.parse(new TextDecoder().decode(Uint8Array.from(atob((Q.get('studio') || '').replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0))));
const J = u => fetch(u).then(r => { if (!r.ok) throw new Error(u); return r.json(); });
// Optional data source from the configuration: { kind: 'lfs', file, field, names } reads provincial Labour Force Survey
// annual rates (web/data/more/lfs.json); default is the IRCC permanent-resident file used by Short #6.
const DS = SC.data || null;
const D = await (async () => {
  if (!DS) return J('../data/explorer/pr_citizenship.json');
  const raw = await J(DS.file), countries = {};
  for (const [code, name] of Object.entries(DS.names)) { const ser = raw.data[code]; if (!ser) throw new Error('no series ' + code);
    countries[name] = Object.fromEntries(Object.entries(ser).map(([y, r]) => [y, r[DS.field] ?? null])); }
  const ref = DS.reference ? Object.fromEntries(Object.entries(raw.data[DS.reference.code]).map(([y, r]) => [y, r[DS.field] ?? null])) : null;
  return { countries, total: null, ref };
})();
await Promise.all(['600 20px "Public Sans"', '500 20px "Public Sans"', '700 20px "Source Serif 4"', '600 20px "Source Serif 4"'].map(f => document.fonts.load(f)));
const T = await (await import('../short-themes/theme.js')).applyTheme(SC);   // look: colours and fonts for SVG drawing
const $ = id => document.getElementById(id);

// ---------------------------------------------------------------- data
const YR = []; for (let y = SC.years[0]; y <= SC.years[1]; y++) YR.push(y);
const K = YR.length, TOP = SC.top || 8;
const EXCLUDE = new Set(SC.exclude || []);
const NAMES = Object.keys(D.countries).filter(c => !EXCLUDE.has(c));
const V = Object.fromEntries(NAMES.map(c => [c, YR.map(y => D.countries[c][y] ?? null)]));   // null = suppressed or not published
const TOT = D.total ? YR.map(y => { const t = D.total[y]; if (t == null) throw new Error('no total ' + y); return t; }) : null;
const ASC = SC.order === 'asc';   // asc: the lowest value ranks #1
const RANK = YR.map((y, k) => { const r = {}; NAMES.filter(c => V[c][k] != null).sort((a, b) => (ASC ? V[a][k] - V[b][k] : V[b][k] - V[a][k]) || a.localeCompare(b)).forEach((c, i) => r[c] = i); return r; });
const SHOW = new Set(); RANK.forEach(r => Object.entries(r).forEach(([c, i]) => i < TOP && SHOW.add(c)));
const LR = SC.leadRank || 0;   // which place the lead box follows (0 = #1; 3 = #4)
const LEADER = RANK.map(r => Object.keys(r).find(c => r[c] === LR));
// ties for #1 are shown as shared, never broken alphabetically on screen
const LEADS = LEADER.map((L, k) => LR ? [L] : NAMES.filter(c => V[c][k] != null && V[c][k] === V[L][k]).sort((a, b) => RANK[k][a] - RANK[k][b]));
const short = c => (SC.short || {})[c] || c.replace(/, (People's |Federal |Islamic |Democratic )?Republic of$/, '').replace(/ SAR$/, '');
const sgn = n => (SC.signed && n > 0 ? '+' : '') + (n < 0 ? '−' : '');
const fmt = SC.valueFormat === 'pct1' ? n => n.toFixed(1) + '%' : SC.valueFormat === 'dec1' ? n => n.toFixed(1) : SC.valueFormat === 'dec2' ? n => n.toFixed(2) : SC.valueFormat === 'pct2' ? n => sgn(n) + Math.abs(n).toFixed(2) + '%' : n => sgn(n) + (SC.valuePrefix || '') + Math.abs(n).toLocaleString('en-CA');
const lerp = (a, b, t) => a + (b - a) * t, clamp01 = x => Math.max(0, Math.min(1, x)), ease = t => t * t * (3 - 2 * t);

// ---------------------------------------------------------------- timeline (steps from the configuration)
const fps = SC.fps || 30;
const SEG = []; let acc = 0, u = 0;
for (const st of SC.plan) {
  if (st.kind === 'jump') { u = st.to; continue; }   // cold open: start the timeline at another point
  const n = Math.round(st.s * fps);
  if (st.kind === 'run') { SEG.push({ ...st, n, u0: u, u1: st.to }); u = st.to; }
  else SEG.push({ ...st, n, u0: u, u1: u });
}
for (const s of SEG) { s.f0 = acc; acc += s.n; s.f1 = acc; }
const N = acc, fHook = Math.round(SC.hook.seconds * fps);
const shape = { linear: t => t, out: t => 1 - (1 - t) * (1 - t), in: t => t * t, inout: ease };
function where(f) {
  const s = SEG.find(x => f >= x.f0 && f < x.f1) || SEG.at(-1), t = s.n ? (f - s.f0) / s.n : 0;
  return { s, t, u: s.kind === 'run' ? lerp(s.u0, s.u1, (shape[s.ease] || shape.linear)(t)) : s.kind === 'loop' ? (SC.loopTo ?? 0) : s.u0 };
}

// ---------------------------------------------------------------- bars
const barsEl = $('bars'), ROW = SC.row || 68, MAXW = 500;
const els = {};
for (const c of SHOW) { const d = document.createElement('div'); d.className = 'bar'; d.innerHTML = '<span class="rk"></span><i></i><span class="nm"></span><span class="val"></span>'; if (SC.row) d.style.height = (SC.row - 8) + 'px'; barsEl.appendChild(d); els[c] = d; }
// optional reference line (e.g. Canada's rate) drawn across the bars at its published value
const REF = D.ref ? YR.map(y => D.ref[y] ?? null) : null;
let refEl = null;
if (REF) { refEl = document.createElement('div'); refEl.id = 'ref'; refEl.innerHTML = '<b></b>'; barsEl.appendChild(refEl); }
const lum = h => { const n = parseInt(h.slice(1), 16); return (0.2126 * (n >> 16 & 255) + 0.7152 * (n >> 8 & 255) + 0.0722 * (n & 255)) / 255; };
const colorOf = c => (SC.colors || {})[c] || SC.otherColor || T.other;
const measure = document.createElement('canvas').getContext('2d'); measure.font = getComputedStyle(Object.assign(document.body.appendChild(document.createElement('span')), { className: 'bar' }).appendChild(Object.assign(document.createElement('span'), { className: 'nm' }))).font;
const UPPER = SC.theme === 'broadcast';
const valAt = (c, uu) => { const i = Math.max(0, Math.min(K - 1, Math.floor(uu))), j = Math.min(K - 1, i + 1), t = clamp01(uu - i), a = V[c][i] ?? 0, b = V[c][j] ?? 0; return lerp(a, b, t); };
const posAt = (c, uu) => { const i = Math.max(0, Math.min(K - 1, Math.floor(uu))), j = Math.min(K - 1, i + 1), t = ease(clamp01(uu - i)), r = k => Math.min(RANK[k][c] ?? TOP + 1, TOP + 1); return lerp(r(i), r(j), t); };
function drawBars(uu, alpha, focus) {
  const k = Math.round(uu), vis = [...SHOW].map(c => ({ c, v: valAt(c, uu), p: posAt(c, uu) })).filter(d => d.p < TOP + 0.99);
  const mag = v => SC.barAbs ? Math.abs(v) : v;   // barAbs: bar length = size of the value (for races of losses)
  const vmax = Math.max(...vis.map(d => mag(d.v)), 1) * 1.02;
  for (const c of SHOW) {
    const el = els[c], d = vis.find(x => x.c === c);
    if (!d) { el.style.opacity = 0; continue; }
    const w = Math.max(6, mag(d.v) / vmax * MAXW), nameW = measure.measureText(UPPER ? short(c).toUpperCase() : short(c)).width + 28, inside = w > nameW;
    const fade = clamp01((TOP - 0.2 - d.p) / 0.8) * alpha * (focus && !focus.has(c) ? 0.22 : 1);
    el.style.top = (d.p * ROW).toFixed(1) + 'px'; el.style.opacity = fade.toFixed(3);
    const bar = el.querySelector('i'); bar.style.width = w.toFixed(1) + 'px'; bar.style.background = colorOf(c);
    const nm = el.querySelector('.nm'); nm.textContent = short(c); nm.className = 'nm' + (inside ? '' : ' out'); nm.style.left = (inside ? 14 : w + 12) + 'px';
    if (SC.autoInk) nm.style.color = inside && lum(colorOf(c)) > 0.45 ? '#071330' : '';
    const pub = V[c][k], val = el.querySelector('.val');
    val.textContent = pub == null ? '' : fmt(pub); val.style.left = ((inside ? w : w + nameW - 2) + 12).toFixed(1) + 'px';
  }
  if (refEl) {
    const i = Math.max(0, Math.min(K - 1, Math.floor(uu))), j = Math.min(K - 1, i + 1), rv = lerp(REF[i] ?? 0, REF[j] ?? 0, clamp01(uu - i));
    refEl.style.left = (40 + rv / vmax * MAXW).toFixed(1) + 'px'; refEl.style.opacity = (alpha * (focus ? 0.4 : 1)).toFixed(3);
    refEl.querySelector('b').textContent = REF[k] == null ? '' : `${SC.data.reference.label} ${fmt(REF[k])}`;
  }
}

// ---------------------------------------------------------------- summary chart: one country's published yearly admissions
function sumChart(grow) {
  const c = SC.summary.country, vals = V[c], nn = vals.filter(v => v != null), mx = Math.max(0, ...nn), mn = Math.min(0, ...nn), W = 640, H = 210, bw = W / K;
  const span = (H - 34) / Math.max(1e-9, mx - mn), zero = H - 22 + mn * span;   // negative years hang below a zero line
  let out = mn < 0 ? `<line x1="0" x2="${W}" y1="${zero.toFixed(1)}" y2="${zero.toFixed(1)}" stroke="${T.ink3}" stroke-width="1.5"/>` : '';
  vals.forEach((v, i) => { const g = clamp01(grow * K - i); if (v == null || g <= 0) return; const h = Math.abs(v) * span * ease(g);
    out += `<rect x="${(i * bw + 2).toFixed(1)}" y="${(v >= 0 ? zero - h : zero).toFixed(1)}" width="${(bw - 4).toFixed(1)}" height="${h.toFixed(1)}" rx="2" fill="${colorOf(c)}" opacity="${v < 0 ? 0.35 : i === K - 1 ? 1 : 0.55}"/>`; });
  const lab = (i, a) => `<text x="${a === 'end' ? W : 0}" y="${H - 4}" text-anchor="${a}" font-family="${T.sans}" font-size="15" fill="${T.ink3}">${YR[i]}: ${fmt(vals[i])}</text>`;
  return `<svg width="${W}" height="${H}">${out}${grow >= 1 ? lab(0, 'start') + lab(K - 1, 'end') : ''}</svg>`;
}

// ---------------------------------------------------------------- frame
$('kicker').textContent = SC.kicker; $('q').innerHTML = SC.hook.question; $('note').innerHTML = SC.note;
function cueAt(f) {
  if (f <= 0) return '';
  const a = where(f), b = where(f - 1);
  if (a.s !== b.s && a.s.kind === 'beat' && a.s.sfx) return a.s.sfx;
  if (a.s !== b.s && a.s.kind === 'summary') return 'hit';
  if (a.s.kind === 'run' && a.s.riser && a.s.f1 - f === Math.round(1.6 * fps)) return 'riser';
  const ka = Math.round(a.u), kb = Math.round(b.u);
  if (a.s.kind === 'run' && ka !== kb && LEADS[ka].join() !== LEADS[kb].join()) return 'tick';
  return '';
}

// rewind effect for cold opens: shown while a run goes backwards in time (pure function of the frame)
const rewEl = document.createElement('div'); rewEl.id = 'rewind';
rewEl.innerHTML = '<div class="rw-lines"></div><div class="rw-tag">◀◀ <span></span></div>';
Object.assign(rewEl.style, { position: 'absolute', inset: '0', pointerEvents: 'none', opacity: '0', zIndex: '20' });
document.getElementById('stage').appendChild(rewEl);
const rwCss = document.createElement('style');
rwCss.textContent = `#rewind .rw-lines{position:absolute;inset:0;background:repeating-linear-gradient(0deg,rgba(255,255,255,.10) 0 2px,transparent 2px 6px);mix-blend-mode:overlay}
#rewind .rw-tag{position:absolute;left:50%;top:600px;transform:translateX(-50%);padding:14px 26px 12px;background:rgba(10,14,20,.86);color:#fff;font:700 54px/1 var(--sans);letter-spacing:.04em;border-radius:6px;white-space:nowrap}`;
document.head.appendChild(rwCss);
function rewindAt(w, f) {
  const s = w.s; if (!(s.kind === 'run' && s.u1 < s.u0)) { rewEl.style.opacity = 0; return; }
  const t = (f - s.f0) / Math.max(1, s.n); rewEl.style.opacity = Math.min(1, Math.sin(Math.PI * t) * 1.6).toFixed(3);
  rewEl.querySelector('span').textContent = YR[Math.max(0, Math.min(YR.length - 1, Math.round(w.u)))];
}

function renderFrame(f) {
  f = Math.max(0, Math.min(N - 1, Math.round(f)));
  const w = where(f); rewindAt(w, f); const s = w.s, k = Math.round(w.u), y = YR[k];
  const inBeat = s.kind === 'beat', inSum = s.kind === 'summary', inLoop = s.kind === 'loop';
  const tIn = (n = 10) => clamp01((f - s.f0 + 1) / n), tOut = (n = 10) => clamp01((s.f1 - f) / n);
  // beat focus fades in and out across the beat segment
  const focus = inBeat && s.focus ? new Set(s.focus) : null;
  const sumA = inSum ? tIn(12) : inLoop ? clamp01(1 - (f - s.f0) / (s.n * 0.35)) : 0;
  const loopA = inLoop ? ease(clamp01((f - s.f0) / s.n)) : 1;
  const barsA = inSum ? 1 - tIn(12) : inLoop ? ease(clamp01(((f - s.f0) / s.n - 0.3) / 0.7)) : 1;
  drawBars(w.u, barsA, focus && (s.instant ? tOut(8) : Math.min(tIn(8), tOut(8))) > 0.5 ? focus : null);
  $('year').textContent = y; $('year').parentElement.style.opacity = barsA.toFixed(3);
  const L = LEADER[k]; { const nn = $('lead').querySelector('.n'); nn.textContent = LEADS[k].map(short).join(' & '); nn.style.fontSize = LEADS[k].length > 1 ? '26px' : ''; } $('lead').querySelector('.v').textContent = fmt(V[L][k]);
  $('head').style.opacity = (inSum ? 1 - tIn(12) : inLoop ? barsA : 1).toFixed(3);
  const bt = $('beat');
  if (inBeat) { const a = s.instant ? tOut(9) : Math.min(tIn(9), tOut(9)); bt.querySelector('.kick').textContent = s.kicker; bt.querySelector('.big').textContent = s.big; bt.querySelector('.line').innerHTML = s.line;
    bt.style.opacity = a; bt.style.top = (s.cardTop || 560) + 'px'; bt.style.transform = `translateY(${((1 - ease(a)) * 24).toFixed(1)}px)`; } else bt.style.opacity = 0;
  const sm = $('summary'); sm.querySelector('.kick').textContent = SC.summary.kicker; sm.querySelector('.big').textContent = SC.summary.big;
  sm.querySelector('.line').innerHTML = SC.summary.line; sm.querySelector('.sub').innerHTML = SC.summary.sub;
  sm.querySelector('.chart').innerHTML = sumChart(inSum ? clamp01((f - s.f0 - 8) / 40) : 1); sm.querySelector('.ccap').textContent = SC.summary.chartCaption; sm.style.opacity = sumA.toFixed(3);
  sm.style.transform = `scale(${(0.96 + 0.04 * ease(inSum ? tIn(14) : 1)).toFixed(4)})`;
  $('glow').style.opacity = (inBeat ? Math.min(tIn(9), tOut(9)) : inSum ? sumA * 0.8 : 0).toFixed(3);
  const cue = cueAt(f);
  $('flash').style.opacity = 0;
  for (let d = 0; d < 6; d++) { const c = cueAt(f - d); if (c === 'hit') { $('flash').style.opacity = (0.35 * (1 - d / 6)).toFixed(3); break; } }
  return { frame: f, year: String(y), phase: f < fHook ? 'intro' : s.kind, title: SC.title, leader: LEADS[k].map(short).join(' & '), leader_value: V[L][k],
    annotation: inBeat ? `${s.kicker}: ${s.big}. ${s.line.replace(/<[^>]+>/g, '')}` : inSum ? `${SC.summary.big} ${SC.summary.line.replace(/<[^>]+>/g, '')}` : '', cue };
}
window.CTT = { ready: false, frameCount: N, fps, renderFrame, config: SC, years: YR.map(String) };
window.CTX = { V, RANK, LEADER, LEADS, TOT, YR, SEG, where };
if (LR) $('lead').querySelector('.k').textContent = '#' + (LR + 1);
renderFrame(0);
setTimeout(() => { window.CTT.ready = true; }, 300);
