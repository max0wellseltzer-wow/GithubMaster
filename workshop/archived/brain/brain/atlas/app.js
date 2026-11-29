/* Skill Atlas page: renders DATA with Core. Shared state (fixes, stars, notes, accepted classes) goes to the db
   capability when the viewer has it, else stays in this browser. */
(function () {
'use strict';
const C = window.Core;
const $ = s => document.querySelector(s);
const esc = t => String(t == null ? '' : t).replace(/[&<>"']/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]));
const use = n => (window.claude && window.claude.use ? window.claude.use(n).catch(() => null) : Promise.resolve(null));
const pad = n => String(n).padStart(2, '0');
const now = new Date();
const TODAY = now.getFullYear() + '-' + pad(now.getMonth() + 1) + '-' + pad(now.getDate());
const KEY = 'atlas2';
const PAGE = 120;
const TABS = [['cards', 'Cards'], ['map', 'Map'], ['duplicates', 'Duplicates'], ['tree', 'Family tree'], ['retire', 'Retire'], ['suggestions', 'Suggestions']];
const QUICK = [['star', 'Starred'], ['used', 'Used in 14 days'], ['unused', 'Never used'], ['issue', 'Health issues'],
  ['eol', 'Line endings only'], ['notes', 'Has notes'], ['new', 'New since last visit'], ['installed', 'Installed']];

/* ---------- local state ---------- */
function load() {
  let st = {};
  try { st = JSON.parse(localStorage.getItem(KEY) || '{}') || {}; } catch (e) { st = {}; }
  if (!st.v) {
    try {
      const old = JSON.parse(localStorage.getItem('atlas') || 'null');
      if (old) {
        st.q = typeof old.q === 'string' ? old.q : '';
        const c = old.c, chips = {};
        if (Array.isArray(c)) c.forEach(x => { chips[x] = 1; });
        else if (typeof c === 'string' && c) chips[c] = 1;
        else if (c && typeof c === 'object') for (const k in c) if (c[k]) chips[k] = c[k] < 0 ? -1 : 1;
        st.chips = chips;
      }
    } catch (e) { /* no v1 state */ }
    st.v = 2;
  }
  const d = { q: '', task: '', mode: 'any', sort: 'relevance', density: '', chips: {}, facets: { op: [], by: [], verdict: [], role: [] },
    quick: [], src: '', open: {}, recent: [], visits: { last: '', prev: '' }, stars: [], fixes: {}, notes: [], classes: {}, queue: [] };
  for (const k in d) if (st[k] === undefined || typeof st[k] !== typeof d[k] || Array.isArray(st[k]) !== Array.isArray(d[k])) st[k] = d[k];
  for (const k in d.facets) if (!Array.isArray(st.facets[k])) st.facets[k] = [];
  if (st.visits.last !== TODAY) st.visits = { prev: st.visits.last || '', last: TODAY };
  return st;
}
const st = load();
let saveT = 0;
function save() {
  clearTimeout(saveT);
  saveT = setTimeout(() => { try { localStorage.setItem(KEY, JSON.stringify(st)); } catch (e) { /* storage off */ } }, 150);
}

/* ---------- shared state (db) ---------- */
const shared = { db: null, uid: null, fixes: null, stars: null, notes: null, classes: null };
const fixesNow = () => shared.fixes || st.fixes;
const starsNow = () => new Set(shared.stars || st.stars);
const notesNow = () => (shared.notes || st.notes);
const classesNow = () => shared.classes || st.classes;
/* Notes kept in git (notes.jsonl). One that db_sync copied from the db keeps its db id; the db copy wins. */
const gitAll = (DATA.skill_notes || []).map((n, k) => Object.assign({}, n, { id: n.id || 'git-' + k, src: 'git' }));
let gitNotes = gitAll;

/* ---------- derived data ---------- */
let D, I, ctx, dupSet, famOf, label, lineage;
function derive() {
  D = C.applyFixes(DATA, fixesNow(), classesNow());
  I = C.makeIndex(D);
  label = {}; famOf = {};
  D.classes.forEach(c => { label[c.id] = c.label; famOf[c.id] = c.fam; });
  D.families.forEach(f => f.classes.forEach(c => { famOf[c] = f.id; }));
  dupSet = new Set();
  (D.dups || []).forEach(([i, j]) => { dupSet.add(D.skills[i].n); dupSet.add(D.skills[j].n); });
  lineage = C.lineageTree(D);
  mapCache = null;
  refreshCtx();
}
function refreshCtx() {
  const ns = new Set(notesNow().concat(gitNotes).map(n => n.skill));
  ctx = { today: TODAY, lastVisit: st.visits.prev, stars: starsNow(), dupSet, notes: ns, label, fams: famOf };
}
const byName = () => { const m = new Map(); D.skills.forEach((s, i) => m.set(s.n, i)); return m; };
let nameIdx;
const famColor = id => 'var(--f-' + (famOf[id] || 'meta') + ')';
const famLabel = id => { const f = D.families.find(x => x.id === id); return f ? f.label : id; };

/* ---------- search ---------- */
let res = { hits: [], base: [], mean: {}, terms: [] };
function facetObj() {
  return { op: new Set(st.facets.op), by: new Set(st.facets.by), verdict: new Set(st.facets.verdict), role: new Set(st.facets.role),
    src: st.src, quick: new Set(st.quick) };
}
function runSearch() {
  const fo = facetObj();
  const r = C.search(D, I, st.q, st.mode, ctx, s => C.passFacets(s, fo, ctx));
  const hits = r.hits.filter(h => C.passChips(D.skills[h.i], st.chips, st.mode));
  if (st.sort !== 'relevance' || !r.terms.length) C.sortHits(hits, D, st.sort === 'relevance' ? 'name' : st.sort);
  else C.sortHits(hits, D, 'relevance');
  res = { hits, base: r.hits, mean: r.mean, terms: r.terms, pq: r.pq };
}
function markRe() {
  const ws = (res.pq ? res.pq.terms.concat(res.pq.phrases) : []).filter(w => /^[a-z0-9 ]+$/i.test(w) && w.length > 1);
  if (!ws.length) return null;
  return new RegExp('\\b(' + ws.map(w => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|') + ')[a-z0-9]*', 'gi');
}
function marked(text, re) { const t = esc(text); return re ? t.replace(re, '<mark>$&</mark>') : t; }
/* Description with mentioned skill names as links (and search words marked). */
function richText(text, names, re) {
  const ns = (names || []).filter(n => n.length > 2 && nameIdx.has(n)).sort((a, b) => b.length - a.length);
  if (!ns.length) return marked(text, re);
  const nre = new RegExp('(^|[^a-z0-9-])(' + ns.map(n => n.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|') + ')(?![a-z0-9-])', 'gi');
  let out = '', last = 0, m;
  const t = String(text || '');
  while ((m = nre.exec(t))) {
    const at = m.index + m[1].length;
    out += marked(t.slice(last, at), re) + '<button type="button" class="sk" data-open="' + esc(m[2].toLowerCase()) + '">' + esc(m[2]) + '</button>';
    last = at + m[2].length;
  }
  return out + marked(t.slice(last), re);
}

/* ---------- helpers ---------- */
let toastT = 0;
function toast(msg) {
  const el = $('#toast');
  el.textContent = msg; el.hidden = false;
  clearTimeout(toastT); toastT = setTimeout(() => { el.hidden = true; }, 2200);
}
function copy(text, what) {
  const done = () => toast('Copied' + (what ? ': ' + what : ''));
  const fallback = () => showCopyBox(text);
  try {
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(done, fallback);
    else fallback();
  } catch (e) { fallback(); }
}
function showCopyBox(text) {
  modal('<h2>Copy this</h2><p class="sub">This view blocks the clipboard. The text is selected: press Ctrl+C (or long-press and Copy).</p>' +
    '<textarea class="field copybox" readonly>' + esc(text) + '</textarea><div class="btns"><button class="btn" data-close>Close</button></div>');
  const ta = $('#modal textarea'); ta.focus(); ta.select();
}
function modal(html) {
  const m = $('#modal');
  m.innerHTML = '<div role="dialog" aria-modal="true">' + html + '</div>';
  m.hidden = false;
}
function closeModal() { $('#modal').hidden = true; $('#modal').innerHTML = ''; }
function health(s) {
  const h = s.h || {};
  if (h.s === 'DRIFTED' || h.s === 'MISSING') return ['bad', h.s === 'DRIFTED' ? 'Drifted from the installed copy' : 'Installed copy missing'];
  if ((h.lint || []).length) return ['warn', (h.lint || []).length + ' lint finding' + ((h.lint || []).length > 1 ? 's' : '')];
  if (h.s === 'EOL-ONLY') return ['warn', 'Differs from the installed copy only in line endings'];
  return ['ok', h.s === 'SAME' ? 'Healthy, same as the installed copy' : 'Healthy'];
}
const does = s => (s.k && s.k.does) || C.whatPart(s.d) || '(no description)';
const fmtN = n => Number(n).toLocaleString('en-US');
let saveDl = null;
async function exportFile(name, text) {
  if (saveDl) {
    try { await saveDl.save({ filename: name, data: text }); return; } catch (e) { if (e && e.code === 'cancelled') return; }
  }
  copy(text, name);
}

/* ---------- header ---------- */
function renderHeader() {
  const p = C.pulse(D, TODAY);
  const items = [['skills', 'Skills', p.skills, ''], ['classes', 'Classes', p.classes, ''], ['used30', 'Used in 30 days', p.used30, 'used'],
    ['never', 'Never used', p.never, 'unused'], ['issues', 'Health issues', p.issues, 'issue'], ['week', 'Born this week', p.week, '']];
  $('#pulse').innerHTML = items.map(([, t, n, q]) => q
    ? '<div><button type="button" data-quick="' + q + '" title="Show these"><dt>' + t + '</dt><dd>' + fmtN(n) + '</dd></button></div>'
    : '<div><dt>' + t + '</dt><dd>' + fmtN(n) + '</dd></div>').join('');
  const s = C.ofTheDay(D, TODAY);
  $('#sotd').innerHTML = s ? '<b>Skill of the day</b><button type="button" class="lnk" data-open="' + esc(s.n) + '">' + esc(s.n) + '</button>' +
    '<div class="muted">' + esc(C.firstSentence(does(s))) + '</div>' : '';
}

/* ---------- tabs ---------- */
let tab = 'cards';
function renderTabs() {
  const n = { duplicates: (D.dups || []).length, retire: C.retireCandidates(D, TODAY).length, suggestions: (D.suggestions || []).length };
  $('#tabs').innerHTML = TABS.map(([id, t]) => '<button type="button" role="tab" data-tab="' + id + '" aria-selected="' + (tab === id) +
    '">' + t + (n[id] ? '<span>' + n[id] + '</span>' : '') + '</button>').join('');
}
function route() {
  const h = (location.hash || '').slice(1);
  tab = TABS.some(t => t[0] === h) ? h : 'cards';
  TABS.forEach(([id]) => { $('#v-' + id).hidden = id !== tab; });
  $('#filters').hidden = tab !== 'cards' && tab !== 'map';
  renderTabs();
  renderView();
}
function renderView() {
  if (tab === 'cards') renderCards();
  else if (tab === 'map') { renderCardsMeta(); drawMap(); }
  else if (tab === 'duplicates') renderDups();
  else if (tab === 'tree') renderTree();
  else if (tab === 'retire') renderRetire();
  else if (tab === 'suggestions') renderSugg();
}

/* ---------- filters ---------- */
function renderFilters() {
  const cnt = C.classCounts(D, res.base);
  const chip = (id, t, n) => '<button type="button" class="chip" data-chip="' + esc(id) + '" data-s="' + (st.chips[id] || 0) + '" data-n="' + n +
    '" aria-pressed="' + (st.chips[id] ? 'true' : 'false') + '" title="Click: only these. Again: hide these. Again: off.">' + esc(t) + '<span>' + n + '</span></button>';
  const fams = D.families.map(f => {
    const cs = D.classes.filter(c => famOf[c.id] === f.id && c.n);
    const tot = res.base.filter(h => D.skills[h.i].c.some(c => famOf[c] === f.id)).length;
    const on = cs.some(c => st.chips[c.id]);
    return '<details class="fam" data-fam="' + f.id + '"' + (st.open[f.id] || on ? ' open' : '') + '><summary><span class="swatch" style="background:var(--f-' +
      f.id + ')"></span>' + esc(f.label) + ' <span class="n">' + tot + '</span></summary><div class="chips">' +
      cs.map(c => chip(c.id, c.label, cnt[c.id] || 0)).join('') + '</div></details>';
  }).join('');
  const tally = (get) => { const m = {}; res.base.forEach(h => get(D.skills[h.i]).forEach(v => { if (v) m[v] = (m[v] || 0) + 1; })); return m; };
  const facet = (key, title, m, top, lab) => {
    const ks = Object.keys(m).sort((a, b) => m[b] - m[a] || (a < b ? -1 : 1)).slice(0, top);
    st.facets[key].forEach(k => { if (!ks.includes(k)) ks.push(k); });
    if (!ks.length) return '';
    return '<div class="facet"><b>' + title + '</b>' + ks.map(k => '<button type="button" class="chip" data-facet="' + key + '" data-v="' + esc(k) +
      '" data-s="' + (st.facets[key].includes(k) ? 1 : 0) + '" data-n="' + (m[k] || 0) + '" aria-pressed="' + st.facets[key].includes(k) + '"' +
      (key === 'op' && D.ops[k] ? ' title="' + esc(D.ops[k]) + '"' : '') + '>' + esc(lab ? lab(k) : k) + '<span>' + (m[k] || 0) + '</span></button>').join('') + '</div>';
  };
  const quick = '<div class="facet"><b>Show</b>' + QUICK.map(([k, t]) => {
    const n = res.base.filter(h => C.passFilters(D.skills[h.i], { is: [k] }, ctx)).length;
    const on = st.quick.includes(k);
    return '<button type="button" class="chip" data-q="' + k + '" data-s="' + (on ? 1 : 0) + '" data-n="' + n + '" aria-pressed="' + on + '">' + t + '<span>' + n + '</span></button>';
  }).join('') + ['', 'home', 'kdense'].map(v => '<button type="button" class="chip" data-src="' + v + '" data-s="' + (st.src === v ? 1 : 0) + '" aria-pressed="' +
    (st.src === v) + '">' + (v ? (v === 'home' ? 'Home-made' : 'K-Dense science') : 'Any source') + '</button>').join('') + '</div>';
  $('#filters').innerHTML = fams + '<div class="facets">' + quick + '</div><div class="facets">' +
    facet('op', 'Operation', tally(s => s.o || []), 15) +
    facet('by', 'Chosen by', tally(s => [s.y || '']), 6) +
    facet('verdict', 'Verdict', tally(s => [(s.k && s.k.verdict) || '']), 5) +
    facet('role', 'Role', tally(s => C.roleOf(s)), 5) + '</div>';
}

/* ---------- cards ---------- */
let shown = 0, cur = -1;
const picks = [];
function cardHTML(h, re) {
  const s = D.skills[h.i], [hc, ht] = health(s), star = ctx.stars.has(s.n), pk = picks.includes(s.n);
  const role = C.roleOf(s)[0];
  return '<article class="card' + (pk ? ' picked' : '') + '" data-i="' + h.i + '" style="--fc:' + famColor(s.c[0]) + '">' +
    '<div class="head"><span class="dot ' + hc + '" role="img" aria-label="' + esc(ht) + '" title="' + esc(ht) + '"></span>' +
    '<span class="name">' + marked(s.n, re) + '</span>' +
    (role ? '<span class="badge" title="Role in the skill graph">' + esc(role) + '</span>' : '') +
    (s.i ? '<span class="badge" title="Installed in ~/.claude/skills">installed</span>' : '') +
    '<button type="button" class="ib' + (star ? ' on' : '') + '" data-star aria-pressed="' + star + '" aria-label="Star ' + esc(s.n) + '">' + (star ? '★' : '☆') + '</button>' +
    '<input type="checkbox" data-pick aria-label="Pick ' + esc(s.n) + '"' + (pk ? ' checked' : '') + '>' +
    '<button type="button" class="ib cp" data-copy aria-label="Copy the line for ' + esc(s.n) + '">Copy</button></div>' +
    '<p class="desc">' + richText(does(s), s.p, re) + '</p>' +
    '<div class="tags">' + s.c.map(c => '<span class="tag">' + esc(label[c] || c) + '</span>').join('') + '</div></article>';
}
function renderCardsMeta() {
  const n = res.hits.length;
  $('#count').textContent = fmtN(n) + (n === 1 ? ' skill' : ' skills') + (n !== D.skills.length ? ' of ' + fmtN(D.skills.length) : '');
  const mean = Object.keys(res.mean);
  $('#mean').innerHTML = mean.length ? 'No skill has ' + mean.map(t => '“' + esc(t) + '”').join(', ') + '. Showing near words: ' +
    mean.map(t => '<button type="button" class="lnk" data-mean="' + esc(t) + '" data-to="' + esc(res.mean[t]) + '">' + esc(res.mean[t]) + '</button>').join(', ') : '';
  const any = st.q || Object.keys(st.chips).length || st.quick.length || st.src || Object.values(st.facets).some(a => a.length);
  $('#clear').innerHTML = any ? '<button type="button" class="lnk" id="clearall">Clear search and filters</button>' : '';
}
function renderCards() {
  renderCardsMeta();
  const list = $('#list');
  list.className = st.density;
  shown = Math.min(PAGE, res.hits.length);
  cur = -1;
  const re = markRe();
  list.innerHTML = res.hits.length ? res.hits.slice(0, shown).map(h => cardHTML(h, re)).join('')
    : '<p class="empty">No skill matches. Try fewer words, “Any word”, or clear the filters.</p>';
}
function moreCards() {
  if (tab !== 'cards' || shown >= res.hits.length) return;
  const re = markRe(), next = Math.min(shown + PAGE, res.hits.length);
  $('#list').insertAdjacentHTML('beforeend', res.hits.slice(shown, next).map(h => cardHTML(h, re)).join(''));
  shown = next;
}
function refresh() {
  runSearch();
  renderFilters();
  renderView();
  renderFoot();
}

/* ---------- panel ---------- */
let openI = -1;
function openPanel(i) {
  if (i == null || i < 0 || !D.skills[i]) return;
  openI = i;
  const s = D.skills[i], orig = DATA.skills[i], [hc, ht] = health(s), star = ctx.stars.has(s.n), k = s.k || {};
  const link = j => '<button type="button" class="lnk" data-open="' + esc(D.skills[j].n) + '">' + esc(D.skills[j].n) + '</button>';
  const linkN = n => nameIdx.has(n) ? link(nameIdx.get(n)) : '<span class="muted">' + esc(n) + '</span>';
  const kv = rows => '<dl class="kv">' + rows.filter(r => r[1] !== '' && r[1] != null).map(([a, b]) => '<dt>' + a + '</dt><dd>' + b + '</dd>').join('') + '</dl>';
  const [lic, ver, rev, auth] = s.v || [];
  const kids = lineage.children[s.n] || [];
  const notes = notesNow().concat(gitNotes).filter(n => n.skill === s.n).sort((a, b) => (a.at || '').localeCompare(b.at || ''));
  const fixed = !!fixesNow()[s.n];
  let h = '<div class="ptop"><h2>' + esc(s.n) + '</h2><button type="button" class="btn" data-closepanel aria-label="Close">Close</button></div>' +
    '<div class="btns"><button type="button" class="btn primary" data-copy>Copy /' + esc(s.n) + '</button>' +
    '<button type="button" class="btn" data-star aria-pressed="' + star + '">' + (star ? '★ Starred' : '☆ Star') + '</button>' +
    '<button type="button" class="btn" data-pick>' + (picks.includes(s.n) ? 'Unpick' : 'Pick') + '</button>' +
    (s.h && s.h.git ? '<a class="btn" href="' + esc(C.ghLink(s.n)) + '" target="_blank" rel="noopener">GitHub</a>' : '') +
    '<button type="button" class="btn" data-path>Copy local path</button></div>' +
    '<p>' + richText(s.d || does(s), s.p, null) + '</p>' +
    kv([['Health', '<span class="dot ' + hc + '" style="display:inline-block"></span> ' + esc(ht)], ['Source', s.s === 'K-Dense' ? 'K-Dense science' : 'home-made'],
      ['Installed', s.i ? 'yes' : 'no'], ['Born', esc(s.b)], ['Changed', esc(s.gm || s.m)], ['Size', fmtN(s.z) + ' bytes, ' + s.f + ' file' + (s.f === 1 ? '' : 's')],
      ['Has a tool', s.t ? 'yes (a script)' : 'no'], ['Chosen by', esc(s.y)], ['Version', esc(ver)], ['Reviewed', esc(rev)], ['Author', esc(auth)], ['License', esc(lic)]]);
  h += '<h3>Classes</h3><ul class="plist">' + s.c.map(c => '<li><span class="swatch" style="display:inline-block;background:' + famColor(c) + '"></span> ' + esc(label[c] || c) +
    ((s.w || {})[c] && s.w[c].length ? ' <span class="why">because: ' + esc(s.w[c].join(', ')) + '</span>' : (orig.c.includes(c) ? '' : ' <span class="why">your fix</span>')) + '</li>').join('') + '</ul>' +
    '<details><summary class="lnk">Fix classes' + (fixed ? ' (fixed)' : '') + '</summary><div class="fixbox">' +
    s.c.map(c => '<button type="button" class="chip" data-s="1" data-unclass="' + esc(c) + '" title="Remove">' + esc(label[c] || c) + ' ×</button>').join('') +
    '<select class="btn" data-addclass aria-label="Add a class"><option value="">Add a class…</option>' +
    D.classes.filter(c => !s.c.includes(c.id)).map(c => '<option value="' + esc(c.id) + '">' + esc(c.label) + '</option>').join('') + '</select>' +
    (fixed ? '<button type="button" class="btn" data-unfix>Undo my fix</button>' : '') + '</div></details>';
  if (k.does) {
    h += '<h3>Card</h3>' + kv([['Does', esc(k.does)], ['Input', esc(k.input && (k.input.shape || k.input.kind))], ['Output', esc(k.output)],
      ['Not for', esc(k.not_for)], ['Assumes', (k.assumes || []).map(esc).join('<br>')], ['Cost', esc(k.cost)], ['Verdict', esc(k.verdict)]]);
  }
  if ((s.q || []).length) h += '<h3>Example asks</h3><ul class="plist">' + s.q.map(q => '<li>' + esc(q) + ' <button type="button" class="lnk" data-copyask="' + esc(q) + '">copy</button></li>').join('') + '</ul>';
  if ((s.h.lint || []).length) h += '<h3>Lint</h3><ul class="plist">' + s.h.lint.map(l => '<li>' + esc(l) + '</li>').join('') + '</ul>';
  h += '<h3>Use</h3>' + kv([['Used', s.u[0] ? fmtN(s.u[0]) + ' time' + (s.u[0] === 1 ? '' : 's') + ' in ' + s.u[2] + ' session' + (s.u[2] === 1 ? '' : 's') : 'never (since ' + esc((DATA.usage || {}).since || '?') + ')'],
    ['Last used', esc(s.u[1])], ['Role', esc(C.roleOf(s).join(', '))], ['Links', s.g ? fmtN(s.g[1]) : ''], ['Cuts off', s.g && s.g[2] ? fmtN(s.g[2]) + ' skills if removed' : '']]);
  if ((s.r || []).length) h += '<h3>Related</h3><ul class="plist">' + s.r.map(([j, why]) => '<li>' + link(j) + ' <span class="why">' + esc(why.join(', ')) + '</span></li>').join('') + '</ul>';
  if ((s.x || []).length) h += '<h3>Near duplicates</h3><ul class="plist">' + s.x.map(([j, b]) => '<li>' + link(j) + ' <span class="why">blend ' + b + '</span></li>').join('') + '</ul>';
  if ((s.l || []).length || kids.length) {
    h += '<h3>Family</h3><ul class="plist">' + (s.l || []).map(([p, how, by]) => '<li>parent ' + linkN(p) + ' <span class="why">' + esc(how) + (by ? ', chosen by ' + esc(by) : '') + '</span></li>').join('') +
      kids.map(([c, how]) => '<li>child ' + linkN(c) + ' <span class="why">' + esc(how) + '</span></li>').join('') + '</ul>';
  }
  if ((s.p || []).length) h += '<h3>Mentions</h3><p>' + s.p.map(linkN).join(', ') + '</p>';
  h += '<h3>Notes</h3>' + (notes.length ? notes.map(n => '<div class="note">' + esc(n.text) + '<small>' + (n.src === 'git' ? (n.by === 'max' ? 'Max' : 'a session') : !n.by || n.by === shared.uid ? 'you' : 'someone') +
    (n.at ? ', ' + esc(n.at.slice(0, 10)) : '') + '</small></div>').join('') : '<p class="muted">No notes yet.</p>') +
    '<form data-noteform><textarea class="field" name="t" maxlength="2000" placeholder="Add a note about this skill" aria-label="Note"></textarea>' +
    '<div class="btns"><button class="btn" type="submit">Add note</button><span class="muted">' + (shared.db ? 'Shared through the Atlas database.' : 'Saved on this device only.') + '</span></div></form>';
  const p = $('#panel');
  p.innerHTML = h; p.hidden = false; $('#shade').hidden = false; p.scrollTop = 0; p.focus();
}
function closePanel() { $('#panel').hidden = true; $('#shade').hidden = true; openI = -1; }

/* ---------- actions ---------- */
function taskText() { return $('#task').value; }
function copySkill(i) { const s = D.skills[i]; copy(C.copyLine(s.n, taskText()), '/' + s.n); }
async function toggleStar(n) {
  const set = starsNow();
  set.has(n) ? set.delete(n) : set.add(n);
  const names = [...set].sort();
  if (shared.db && shared.uid) {
    shared.stars = names;
    try { await shared.db.collection('stars').doc(shared.uid).set({ names, at: new Date().toISOString() }); } catch (e) { toast('Could not save the star'); }
  } else { st.stars = names; save(); }
  refreshCtx(); afterShared();
}
function togglePick(n) {
  const k = picks.indexOf(n);
  k < 0 ? picks.push(n) : picks.splice(k, 1);
  renderTray();
  document.querySelectorAll('.card').forEach(el => {
    const s = D.skills[+el.dataset.i];
    if (s.n === n) { el.classList.toggle('picked', k < 0); const cb = el.querySelector('[data-pick]'); if (cb) cb.checked = k < 0; }
  });
  if (openI >= 0 && D.skills[openI].n === n) openPanel(openI);
}
function renderTray() {
  const t = $('#tray');
  t.hidden = !picks.length;
  if (!picks.length) return;
  t.innerHTML = '<div class="in"><b>' + picks.length + ' picked</b><div class="picks">' + picks.map(n => '<button type="button" class="chip" data-unpick="' + esc(n) + '">' + esc(n) + ' ×</button>').join('') +
    '</div><button type="button" class="btn primary" data-traycopy>Copy as one prompt</button>' +
    (picks.length === 2 ? '<button type="button" class="btn" data-compare>Compare the two</button>' : '') +
    '<button type="button" class="btn" data-trayclear>Clear</button></div>';
}
function compare() {
  const [a, b] = picks.map(n => D.skills[nameIdx.get(n)]);
  const sh = new Set(C.shared(a.d + ' ' + does(a), b.d + ' ' + does(b), I.stop));
  const mk = s => esc(s).replace(/[a-z0-9]+/gi, w => (sh.has(C.tokens(w, I.stop)[0]) ? '<mark>' + w + '</mark>' : w));
  const col = s => '<div><h3>' + esc(s.n) + '</h3><p>' + mk(does(s)) + '</p><p class="muted">' + mk(s.d) + '</p><p class="why">' + s.c.map(c => esc(label[c] || c)).join(', ') +
    ' · used ' + s.u[0] + ' · born ' + esc(s.b) + '</p></div>';
  modal('<h2>Compare</h2><p class="sub">Words both describe are marked (' + sh.size + ').</p><div class="pair">' + col(a) + col(b) + '</div><div class="btns"><button class="btn" data-close>Close</button></div>');
}
async function writeFix(n, cls) {
  const orig = DATA.skills[nameIdx.get(n)].c;
  const add = cls.filter(c => !orig.includes(c)), remove = orig.filter(c => !cls.includes(c));
  const all = Object.assign({}, fixesNow());
  if (!add.length && !remove.length) delete all[n]; else all[n] = { add, remove };
  if (shared.db) {
    shared.fixes = all;
    try {
      const ref = shared.db.collection('fixes').doc(n);
      if (all[n]) await ref.set({ add, remove, at: new Date().toISOString() }); else await ref.delete();
    } catch (e) { toast('Could not save the fix'); }
  } else { st.fixes = all; save(); }
  derive(); afterShared();
}
async function addNote(n, text) {
  const t = String(text || '').trim().slice(0, 2000);
  if (!t) return;
  const note = { skill: n, text: t, at: new Date().toISOString() };
  if (shared.db) {
    try { await shared.db.collection('notes').add(Object.assign({ by: shared.uid || '' }, note)); toast('Note saved'); }
    catch (e) { toast('Could not save the note'); }
  } else { st.notes = st.notes.concat([Object.assign({ id: 'l' + Date.now() }, note)]); save(); refreshCtx(); afterShared(); toast('Note saved on this device'); }
}
async function acceptClass(sg, on) {
  const all = Object.assign({}, classesNow());
  if (on) all[sg.id] = { label: sg.label, family: sg.family, kw: sg.kw, members: sg.members.map(i => DATA.skills[i].n), at: new Date().toISOString() };
  else delete all[sg.id];
  if (shared.db) {
    shared.classes = all;
    try { const ref = shared.db.collection('classes').doc(sg.id); on ? await ref.set(all[sg.id]) : await ref.delete(); } catch (e) { toast('Could not save'); }
  } else { st.classes = all; save(); }
  derive(); afterShared();
}
function afterShared() {
  nameIdx = byName();
  refresh();
  renderHeader();
  if (openI >= 0) openPanel(openI);
}

/* ---------- other views ---------- */
function renderDups() {
  const ds = D.dups || [];
  const queued = new Set(st.queue.map(r => r.old));
  const cands = C.retireCandidates(D, TODAY).filter(r => r.kind === 'dup');
  const col = (s, sh) => '<div><button type="button" class="lnk name" data-open="' + esc(s.n) + '">' + esc(s.n) + '</button> <span class="why">used ' + s.u[0] + ', born ' + esc(s.b) + '</span>' +
    '<p>' + esc(does(s)).replace(/[a-z0-9]+/gi, w => (sh.has(C.tokens(w, I.stop)[0]) ? '<mark>' + w + '</mark>' : w)) + '</p></div>';
  $('#v-duplicates').innerHTML = '<h2>Near duplicates</h2><p class="sub">' + ds.length + ' pairs that read alike by meaning and by words. Marked words are shared. Queue one to retire it into the other (the one used less folds into the other).</p>' +
    ds.map(([i, j, b, mc, wc], k) => {
      const a = D.skills[i], c = D.skills[j], sh = new Set(C.shared(does(a), does(c), I.stop)), r = cands[k];
      return '<div class="pair"><div class="ph"><span>blend ' + b + '</span><span>meaning ' + mc + '</span><span>words ' + wc + '</span><span class="spacer"></span>' +
        (r ? '<button type="button" class="btn' + (queued.has(r.old) ? ' ok' : '') + '" data-queue="' + k + '">' + (queued.has(r.old) ? 'Queued: ' : 'Retire ') + esc(r.old) + ' into ' + esc(r.host) + '</button>' : '') +
        '</div>' + col(a, sh) + col(c, sh) + '</div>';
    }).join('');
}
function renderRetire() {
  const cands = C.retireCandidates(D, TODAY);
  const q = new Set(st.queue.map(r => r.old));
  $('#v-retire').innerHTML = '<h2>Retire</h2><p class="sub">Folding a skill into its closest host keeps the library lean. Nothing here runs anything: the button copies a prompt for Claude Code that only does dry runs and waits for Max.</p>' +
    '<div class="btns"><button type="button" class="btn primary" data-retirecopy' + (st.queue.length ? '' : ' disabled') + '>Copy retire prompt (' + st.queue.length + ')</button>' +
    (st.queue.length ? '<button type="button" class="btn" data-queueclear>Clear queue</button>' : '') + '</div>' +
    '<div class="rlist">' + cands.map((r, k) => '<label class="rrow"><input type="checkbox" data-rq="' + k + '"' + (q.has(r.old) ? ' checked' : '') + '><span><button type="button" class="lnk" data-open="' + esc(r.old) + '">' + esc(r.old) +
      '</button> into <button type="button" class="lnk" data-open="' + esc(r.host) + '">' + esc(r.host) + '</button></span><span class="why">' + esc(r.why) + '</span></label>').join('') +
    (cands.length ? '' : '<p class="empty">No candidates.</p>') + '</div>';
}
function treeNode(n, how, by, seen, depth) {
  const kids = lineage.children[n] || [];
  const ext = lineage.extinct.has(n) || !nameIdx.has(n);
  const lab = '<span class="' + (ext ? 'ext' : '') + '">' + esc(n) + '</span>' + (how ? '<span class="how">' + esc(how) + (by ? ' · ' + esc(by) : '') + '</span>' : '') +
    (ext ? '<span class="how">gone</span>' : ' <button type="button" class="lnk how" data-open="' + esc(n) + '">open</button>');
  if (!kids.length || seen.has(n) || depth > 12) return '<div class="leaf">' + lab + '</div>';
  seen.add(n);
  const out = '<details' + (depth < 1 ? ' open' : '') + '><summary>' + lab + ' <span class="how">' + kids.length + '</span></summary>' +
    kids.map(([c, h, b]) => treeNode(c, h, b, seen, depth + 1)).join('') + '</details>';
  seen.delete(n);
  return out;
}
function weekChart() {
  const w = C.bornPerWeek(D);
  if (!w.length) return '';
  const max = Math.max(...w.map(x => x[1])), H = 120, bw = 22, gap = 4, L = 34, W = L + w.length * (bw + gap) + 10;
  const y = v => H - (v / max) * (H - 10);
  let g = '';
  [0, 0.5, 1].forEach(f => { const v = Math.round(max * f); g += '<line class="grid" x1="' + L + '" x2="' + W + '" y1="' + y(v) + '" y2="' + y(v) + '"/><text x="' + (L - 6) + '" y="' + (y(v) + 4) + '" text-anchor="end">' + v + '</text>'; });
  w.forEach(([d, n], k) => {
    const x = L + k * (bw + gap);
    if (n) g += '<rect class="col" x="' + x + '" y="' + y(n) + '" width="' + bw + '" height="' + (H - y(n)) + '" rx="4"><title>Week of ' + d + ': ' + n + ' born</title></rect>';
    if (k % 2 === 0) g += '<text x="' + (x + bw / 2) + '" y="' + (H + 14) + '" text-anchor="middle">' + d.slice(5) + '</text>';
  });
  return '<h3>Skills born per week (week starting Monday)</h3><div class="chart"><svg width="' + W + '" height="' + (H + 20) + '" role="img" aria-label="Skills born per week">' + g + '</svg></div>' +
    '<details><summary class="lnk">As a table</summary><table class="kv">' + w.map(([d, n]) => '<tr><td>' + d + '</td><td>' + n + '</td></tr>').join('') + '</table></details>';
}
function renderTree() {
  const seen = new Set();
  $('#v-tree').innerHTML = '<h2>Family tree</h2><p class="sub">Which skill came from which, as recorded in the lineage file. Grey names are gone from the library. ' +
    fmtN(lineage.orphans) + ' of ' + fmtN(D.skills.length) + ' skills have no recorded parent.</p>' + weekChart() +
    '<h3>Lines (' + lineage.roots.length + ')</h3><div class="tree">' + lineage.roots.map(r => treeNode(r, '', '', seen, 0)).join('') + '</div>';
}
function renderSugg() {
  const acc = classesNow();
  const ss = D.suggestions || [];
  $('#v-suggestions').innerHTML = '<h2>Suggested classes</h2><p class="sub">Groups of skills that share a word but no class. Accept one to add it as a class' +
    (shared.db ? ' for everyone using this page.' : ' (saved on this device only).') + '</p>' +
    (ss.length ? ss.map((g, k) => '<div class="pair"><div class="ph"><b style="color:var(--fg)">' + esc(g.label) + '</b><span>family ' + esc(famLabel(g.family)) + '</span><span>keyword ' + esc(g.kw) +
      '</span><span>' + g.members.length + ' skills</span><span class="spacer"></span><button type="button" class="btn' + (acc[g.id] ? ' ok' : ' primary') + '" data-accept="' + k + '">' +
      (acc[g.id] ? 'Accepted (undo)' : 'Accept') + '</button></div><div style="grid-column:1/-1">' + g.members.map(i => '<button type="button" class="lnk" data-open="' + esc(DATA.skills[i].n) + '">' +
      esc(DATA.skills[i].n) + '</button>').join(', ') + '</div></div>').join('') : '<p class="empty">No suggestions in this build.</p>');
}

/* ---------- map ---------- */
let mapCache = null, view = { k: 1, x: 0, y: 0 }, hover = -1;
function mapData() {
  const cv = $('#map'), w = cv.clientWidth || 1000;
  if (!mapCache || mapCache.cw !== w) {
    mapCache = Object.assign(C.layoutMap(D, Math.max(600, w)), { cw: w });
    view = { k: w / mapCache.w, x: 0, y: 0 };
  }
  return mapCache;
}
function drawMap() {
  if (tab !== 'map') return;
  const cv = $('#map'), M = mapData(), dpr = window.devicePixelRatio || 1;
  const cw = cv.clientWidth, ch = cv.clientHeight;
  if (cv.width !== cw * dpr || cv.height !== ch * dpr) { cv.width = cw * dpr; cv.height = ch * dpr; }
  const g = cv.getContext('2d'), css = getComputedStyle(document.documentElement), v = n => css.getPropertyValue(n).trim();
  g.setTransform(dpr, 0, 0, dpr, 0, 0);
  g.fillStyle = v('--surface'); g.fillRect(0, 0, cw, ch);
  g.setTransform(dpr * view.k, 0, 0, dpr * view.k, dpr * view.x, dpr * view.y);
  const col = {}; D.families.forEach(f => { col[f.id] = v('--f-' + f.id); });
  const on = new Set(res.hits.map(h => h.i)), all = on.size === D.skills.length;
  g.lineWidth = 1 / view.k;
  M.clusters.forEach(c => { g.strokeStyle = v('--line'); g.beginPath(); g.arc(c.x, c.y, c.r, 0, 7); g.stroke(); });
  if (hover >= 0) {
    g.strokeStyle = v('--muted'); g.lineWidth = 1.5 / view.k; g.beginPath();
    (D.skills[hover].j || []).forEach(j => { g.moveTo(M.pos[2 * hover], M.pos[2 * hover + 1]); g.lineTo(M.pos[2 * j], M.pos[2 * j + 1]); });
    g.stroke();
  }
  const r = Math.max(2.2, 3 / Math.sqrt(view.k));
  D.skills.forEach((s, i) => {
    g.globalAlpha = all || on.has(i) ? 1 : 0.12;
    g.fillStyle = col[famOf[s.c[0]]] || v('--muted');
    g.beginPath(); g.arc(M.pos[2 * i], M.pos[2 * i + 1], i === hover ? r * 1.8 : r, 0, 7); g.fill();
  });
  g.globalAlpha = 1;
  g.fillStyle = v('--fg'); g.textAlign = 'center';
  g.font = '500 ' + (12 / view.k) + 'px ' + v('--body');
  M.clusters.forEach(c => { if (c.r * view.k > 26) g.fillText(label[c.id] || c.id, c.x, c.y - c.r - 5 / view.k); });
  if (view.k > 2.6) {
    g.fillStyle = v('--muted'); g.font = (10 / view.k) + 'px ' + v('--mono'); g.textAlign = 'left';
    D.skills.forEach((s, i) => { if (all || on.has(i)) g.fillText(s.n, M.pos[2 * i] + r + 2 / view.k, M.pos[2 * i + 1] + 3 / view.k); });
  }
  $('#legend').innerHTML = D.families.map(f => '<span><span class="swatch" style="background:var(--f-' + f.id + ')"></span>' + esc(f.label) + ' · ' +
    D.skills.filter(s => famOf[s.c[0]] === f.id).length + '</span>').join('') + '<span>Zoom in to read names.</span>';
}
function mapHit(ev) {
  const cv = $('#map'), b = cv.getBoundingClientRect(), M = mapData();
  const x = (ev.clientX - b.left - view.x) / view.k, y = (ev.clientY - b.top - view.y) / view.k;
  let best = -1, bd = (8 / view.k) ** 2;
  for (let i = 0; i < D.skills.length; i++) {
    const dx = M.pos[2 * i] - x, dy = M.pos[2 * i + 1] - y, d = dx * dx + dy * dy;
    if (d < bd) { bd = d; best = i; }
  }
  return best;
}
function zoomAt(px, py, f) {
  const k = Math.min(30, Math.max(0.3, view.k * f));
  view.x = px - (px - view.x) * (k / view.k); view.y = py - (py - view.y) * (k / view.k); view.k = k;
  drawMap();
}
function wireMap() {
  const cv = $('#map'), tip = $('#maptip'), pts = new Map();
  let drag = null, moved = 0, pinch = 0;
  cv.addEventListener('wheel', e => { e.preventDefault(); const b = cv.getBoundingClientRect(); zoomAt(e.clientX - b.left, e.clientY - b.top, Math.exp(-e.deltaY * 0.0015)); }, { passive: false });
  cv.addEventListener('pointerdown', e => {
    cv.setPointerCapture(e.pointerId); pts.set(e.pointerId, [e.clientX, e.clientY]);
    drag = { x: e.clientX, y: e.clientY }; moved = 0;
    if (pts.size === 2) { const [a, b] = [...pts.values()]; pinch = Math.hypot(a[0] - b[0], a[1] - b[1]); }
  });
  cv.addEventListener('pointermove', e => {
    if (pts.has(e.pointerId)) pts.set(e.pointerId, [e.clientX, e.clientY]);
    if (pts.size === 2 && pinch) {
      const [a, b] = [...pts.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]), r = cv.getBoundingClientRect();
      zoomAt((a[0] + b[0]) / 2 - r.left, (a[1] + b[1]) / 2 - r.top, d / pinch); pinch = d; moved = 99; return;
    }
    if (drag && pts.size) {
      const dx = e.clientX - drag.x, dy = e.clientY - drag.y; moved += Math.abs(dx) + Math.abs(dy);
      view.x += dx; view.y += dy; drag = { x: e.clientX, y: e.clientY }; drawMap(); return;
    }
    const i = mapHit(e);
    if (i !== hover) { hover = i; drawMap(); }
    if (i >= 0) {
      const b = cv.getBoundingClientRect();
      tip.textContent = D.skills[i].n; tip.hidden = false;
      tip.style.left = Math.min(e.clientX - b.left + 12, b.width - tip.offsetWidth - 4) + 'px'; tip.style.top = (e.clientY - b.top + 12) + 'px';
    } else tip.hidden = true;
  });
  const up = e => {
    pts.delete(e.pointerId);
    if (pts.size < 2) pinch = 0;
    if (!pts.size) { if (moved < 5) { const i = mapHit(e); if (i >= 0) openPanel(i); } drag = null; }
  };
  cv.addEventListener('pointerup', up);
  cv.addEventListener('pointercancel', e => { pts.delete(e.pointerId); drag = null; pinch = 0; });
  cv.addEventListener('pointerleave', () => { tip.hidden = true; if (hover >= 0) { hover = -1; drawMap(); } });
}

/* ---------- footer ---------- */
function renderFoot() {
  const hs = {}; D.skills.forEach(s => { hs[s.h.s] = (hs[s.h.s] || 0) + 1; });
  const u = DATA.usage || {};
  $('#foot').innerHTML = '<span>Build <code>' + esc(DATA.build) + '</code></span><span>Health: ' + Object.keys(hs).sort().map(k => esc(k) + ' ' + hs[k]).join(', ') + '</span>' +
    '<span>Graph ' + esc(DATA.graph_at || 'none') + '</span><span>Usage ' + esc(u.since || '?') + ' to ' + esc(u.at || '?') + '</span>' +
    (DATA.notes || []).map(n => '<span>' + esc(n) + '</span>').join('') +
    '<span>' + (shared.db ? 'Stars, fixes, notes and classes are shared through the Atlas database.' : 'Stars, fixes, notes and classes are saved on this device only.') + '</span>' +
    '<span class="spacer"></span><button type="button" class="btn" data-export="csv">Export results (CSV)</button><button type="button" class="btn" data-export="md">Export results (Markdown)</button>';
}

/* ---------- ask Claude ---------- */
let sampler = null, askCtl = null;
async function ask() {
  const task = (taskText() || st.q).trim();
  const out = $('#askout');
  if (!task) { toast('Type your task first'); $('#task').focus(); return; }
  if (askCtl) { askCtl.abort(); return; }
  const cands = C.askCandidates(D, I, task, 40);
  const lim = await sampler.limits().catch(() => null);
  const cap = Math.min((lim && lim.maxPromptBytes) || 12000, 12000);
  const { prompt, n } = C.askPrompt(task, cands.length ? cands : D.skills.slice(0, 40), cap);
  askCtl = new AbortController();
  $('#askbtn').textContent = 'Cancel';
  out.innerHTML = '<div class="askres"><span class="muted">Asking Claude to choose among ' + n + ' candidates…</span></div>';
  try {
    const ans = await sampler.json(prompt, { signal: askCtl.signal, modelTier: 'quick' });
    const names = new Set(D.skills.map(s => s.n));
    const r = C.cleanAnswer(ans, names);
    let h = '<div class="askres"><div class="ptop"><b>Claude’s picks for: ' + esc(task) + '</b><button type="button" class="btn" data-askclose>Close</button></div>';
    if (r.picks.length) h += '<div class="rlist">' + r.picks.map(p => '<div class="rrow"><span class="mono">' + p.fit + '</span><span><button type="button" class="lnk" data-open="' + esc(p.name) + '">' + esc(p.name) +
      '</button> <span class="why">' + esc(p.why) + '</span></span><button type="button" class="btn" data-copyname="' + esc(p.name) + '">Copy</button></div>').join('') + '</div>';
    if (r.none_fit) {
      const idea = r.idea || { name: task, mechanism: task, pitch: task };
      const near = C.closestByWords(D, I, idea.mechanism + ' ' + idea.pitch + ' ' + task, 3);
      const cmd = C.foundryCmd(idea.name, idea.mechanism, idea.pitch);
      h += '<p><b>No skill really fits.</b> A new one could: <span class="mono">' + esc(idea.name) + '</span>. ' + esc(idea.pitch || '') + '</p>' +
        '<p class="why">Closest by words: ' + near.map(([nm, v]) => '<button type="button" class="lnk" data-open="' + esc(nm) + '">' + esc(nm) + '</button> (' + v + ')').join(', ') + '</p>' +
        '<div class="btns"><button type="button" class="btn" data-copytext="' + esc(C.foundryPrompt(task)) + '">Copy foundry prompt</button>' +
        '<button type="button" class="btn" data-copytext="' + esc(cmd) + '">Copy dry-run command</button></div>';
    }
    out.innerHTML = h + '</div>';
  } catch (e) {
    const code = e && e.code;
    if (code === 'not_granted' || code === 'sampling_disabled' || code === 'not_declared' || code === 'capability_disabled' || code === 'capability_removed') {
      $('#askbtn').hidden = true; out.innerHTML = '';
    } else if (code === 'cancelled') out.innerHTML = '';
    else out.innerHTML = '<div class="askres">' + (code === 'rate_limited' ? 'Claude is busy. Try again in a minute.' : 'Claude could not answer (' + esc(code || 'error') + '). Try again later.') +
      ' <button type="button" class="btn" data-askclose>Close</button></div>';
  } finally {
    askCtl = null;
    $('#askbtn').textContent = 'Ask Claude';
  }
}

/* ---------- events ---------- */
let qT = 0, recentT = 0;
function setQ(q) { $('#q').value = q; st.q = q; save(); refresh(); }
function pushRecent() {
  const q = st.q.trim();
  if (!q) return;
  st.recent = [q].concat(st.recent.filter(x => x !== q)).slice(0, 8); save();
  $('#recent').innerHTML = st.recent.map(r => '<option value="' + esc(r) + '"></option>').join('');
}
function cardIdx(el) { const c = el.closest('.card'); return c ? +c.dataset.i : -1; }
function setCur(k) {
  const cs = document.querySelectorAll('#list .card');
  if (!cs.length) return;
  if (k >= cs.length - 3) moreCards();
  const all = document.querySelectorAll('#list .card');
  cur = Math.max(0, Math.min(all.length - 1, k));
  all.forEach((c, n) => c.classList.toggle('cur', n === cur));
  all[cur].scrollIntoView({ block: 'nearest' });
}
function help() {
  modal('<h2>How to use the Atlas</h2><div class="keys">' +
    [['/', 'Search'], ['j k or ↓ ↑', 'Move between cards'], ['Enter', 'Open the card'], ['c', 'Copy its line'], ['s', 'Star it'], ['x', 'Pick it'], ['Esc', 'Close'], ['?', 'This help']]
      .map(([a, b]) => '<span><kbd>' + a + '</kbd></span><span>' + b + '</span>').join('') + '</div>' +
    '<h3>Search</h3><p>Words match names first, then descriptions, synonyms and near spellings. <code>"a phrase"</code> must appear as written, <code>-word</code> hides, and ' +
    '<code>class:</code> <code>fam:</code> <code>src:kdense</code> <code>op:</code> <code>role:hub</code> <code>by:</code> <code>is:star</code> (also used, unused, issue, new, dup, eol, notes, installed) filter.</p>' +
    '<h3>Copy</h3><p>Copy gives <code>/skill-name your task</code>, ready to paste into Claude Code. Pick several and copy them as one prompt.</p>' +
    '<div class="btns"><button class="btn" data-close>Close</button></div>');
}
function wire() {
  $('#q').value = st.q; $('#task').value = st.task; $('#sort').value = st.sort; $('#density').value = st.density;
  document.querySelectorAll('[data-mode]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.mode === st.mode)));
  $('#recent').innerHTML = st.recent.map(r => '<option value="' + esc(r) + '"></option>').join('');
  $('#q').addEventListener('input', e => {
    st.q = e.target.value; save();
    clearTimeout(qT); qT = setTimeout(refresh, 120);
    clearTimeout(recentT); recentT = setTimeout(pushRecent, 1500);
  });
  $('#q').addEventListener('keydown', e => { if (e.key === 'Enter') { pushRecent(); if (tab !== 'cards') location.hash = 'cards'; } });
  $('#task').addEventListener('input', e => { st.task = e.target.value; save(); });
  $('#sort').addEventListener('change', e => { st.sort = e.target.value; save(); refresh(); });
  $('#density').addEventListener('change', e => { st.density = e.target.value; save(); $('#list').className = st.density; });
  document.querySelectorAll('[data-mode]').forEach(b => b.addEventListener('click', () => {
    st.mode = b.dataset.mode; save();
    document.querySelectorAll('[data-mode]').forEach(x => x.setAttribute('aria-pressed', String(x === b)));
    refresh();
  }));
  $('#surprise').addEventListener('click', () => { const h = res.hits.length ? res.hits : D.skills.map((s, i) => ({ i })); openPanel(h[Math.floor(Math.random() * h.length)].i); });
  $('#askbtn').addEventListener('click', ask);
  $('#helpbtn').addEventListener('click', help);
  $('#shade').addEventListener('click', closePanel);
  $('#filters').addEventListener('toggle', e => { const d = e.target.closest('details[data-fam]'); if (d) { st.open[d.dataset.fam] = d.open; save(); } }, true);
  $('#panel').addEventListener('submit', e => {
    if (!e.target.matches('[data-noteform]')) return;
    e.preventDefault();
    const n = D.skills[openI].n, t = e.target.t.value;
    e.target.t.value = '';
    addNote(n, t);
  });
  $('#panel').addEventListener('change', e => {
    if (e.target.matches('[data-addclass]') && e.target.value) writeFix(D.skills[openI].n, D.skills[openI].c.concat([e.target.value]));
  });
  $('#v-retire').addEventListener('change', e => {
    if (!e.target.matches('[data-rq]')) return;
    const r = C.retireCandidates(D, TODAY)[+e.target.dataset.rq];
    st.queue = st.queue.filter(x => x.old !== r.old);
    if (e.target.checked) st.queue.push({ old: r.old, host: r.host, why: r.why });
    save(); renderRetire(); renderTabs();
  });
  document.addEventListener('click', e => {
    const t = e.target, at = s => t.closest(s);
    let el;
    if ((el = at('[data-tab]'))) { location.hash = el.dataset.tab; return; }
    if ((el = at('[data-open]'))) { const i = nameIdx.get(el.dataset.open); if (i != null) openPanel(i); else toast(el.dataset.open + ' is not in the library'); return; }
    if (at('[data-close]') || t.id === 'modal') { closeModal(); return; }
    if (at('[data-closepanel]')) { closePanel(); return; }
    if ((el = at('[data-chip]'))) { const id = el.dataset.chip, v = C.cycleChip(st.chips[id] || 0); if (v) st.chips[id] = v; else delete st.chips[id]; save(); refresh(); return; }
    if ((el = at('[data-facet]'))) { const a = st.facets[el.dataset.facet], v = el.dataset.v, k = a.indexOf(v); k < 0 ? a.push(v) : a.splice(k, 1); save(); refresh(); return; }
    if ((el = at('[data-q]'))) { const k = st.quick.indexOf(el.dataset.q); k < 0 ? st.quick.push(el.dataset.q) : st.quick.splice(k, 1); save(); refresh(); return; }
    if ((el = at('[data-quick]'))) { st.quick = [el.dataset.quick]; save(); location.hash = 'cards'; refresh(); return; }
    if ((el = at('[data-src]'))) { st.src = el.dataset.src; save(); refresh(); return; }
    if ((el = at('[data-mean]'))) { setQ(st.q.replace(new RegExp('\\b' + el.dataset.mean + '\\b', 'i'), el.dataset.to)); return; }
    if (t.id === 'clearall') { st.q = ''; $('#q').value = ''; st.chips = {}; st.quick = []; st.src = ''; for (const k in st.facets) st.facets[k] = []; save(); refresh(); return; }
    if ((el = at('[data-export]'))) {
      const rows = res.hits.map(h => D.skills[h.i]);
      el.dataset.export === 'csv' ? exportFile('skill-atlas.csv', C.toCSV(rows)) : exportFile('skill-atlas.md', C.toMD(rows, 'Skill Atlas: ' + (st.q || 'all skills')));
      return;
    }
    if (at('[data-traycopy]')) { copy(C.trayPrompt(taskText(), picks.map(n => D.skills[nameIdx.get(n)])), picks.length + ' skills'); return; }
    if (at('[data-trayclear]')) { picks.splice(0); renderTray(); document.querySelectorAll('.card.picked').forEach(c => { c.classList.remove('picked'); c.querySelector('[data-pick]').checked = false; }); return; }
    if (at('[data-compare]')) { compare(); return; }
    if ((el = at('[data-unpick]'))) { togglePick(el.dataset.unpick); return; }
    if ((el = at('[data-queue]'))) {
      const r = C.retireCandidates(D, TODAY).filter(x => x.kind === 'dup')[+el.dataset.queue];
      const has = st.queue.some(x => x.old === r.old);
      st.queue = st.queue.filter(x => x.old !== r.old);
      if (!has) st.queue.push({ old: r.old, host: r.host, why: r.why });
      save(); renderDups(); renderTabs(); return;
    }
    if (at('[data-retirecopy]')) { copy(C.retirePrompt(st.queue), 'retire prompt'); return; }
    if (at('[data-queueclear]')) { st.queue = []; save(); renderRetire(); return; }
    if ((el = at('[data-accept]'))) { const g = D.suggestions[+el.dataset.accept]; acceptClass(g, !classesNow()[g.id]); return; }
    if (at('[data-askclose]')) { $('#askout').innerHTML = ''; return; }
    if ((el = at('[data-copyname]'))) { copy(C.copyLine(el.dataset.copyname, taskText()), '/' + el.dataset.copyname); return; }
    if ((el = at('[data-copytext]'))) { copy(el.dataset.copytext); return; }
    if ((el = at('[data-copyask]'))) { copy(el.dataset.copyask, 'example'); return; }
    const inPanel = at('#panel'), i = inPanel ? openI : cardIdx(t);
    if (i < 0) return;
    const n = D.skills[i].n;
    if (at('[data-copy]')) { copySkill(i); return; }
    if (at('[data-star]')) { toggleStar(n); return; }
    if (at('[data-pick]')) { if (t.matches('input') || inPanel) togglePick(n); return; }
    if (inPanel) {
      if (at('[data-path]')) { copy(C.localPath(n), 'path'); return; }
      if ((el = at('[data-unclass]'))) { const c = D.skills[i].c.filter(x => x !== el.dataset.unclass); if (c.length) writeFix(n, c); else toast('A skill keeps at least one class'); return; }
      if (at('[data-unfix]')) { writeFix(n, DATA.skills[i].c); return; }
      return;
    }
    if (at('.card') && !at('button,input,a,select')) openPanel(i);
  });
  document.addEventListener('keydown', e => {
    const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName);
    if (e.key === 'Escape') {
      if (!$('#modal').hidden) closeModal(); else if (!$('#panel').hidden) closePanel(); else if (typing) e.target.blur();
      return;
    }
    if (typing || e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.key === '/') { e.preventDefault(); $('#q').focus(); $('#q').select(); return; }
    if (e.key === '?') { help(); return; }
    if (tab !== 'cards' || !$('#modal').hidden) return;
    const ci = () => { const c = document.querySelectorAll('#list .card')[cur]; return c ? +c.dataset.i : (openI >= 0 ? openI : -1); };
    if (e.key === 'j' || e.key === 'ArrowDown') { if ($('#panel').hidden) { e.preventDefault(); setCur(cur + 1); } return; }
    if (e.key === 'k' || e.key === 'ArrowUp') { if ($('#panel').hidden) { e.preventDefault(); setCur(cur - 1); } return; }
    const i = ci();
    if (i < 0) return;
    if (e.key === 'Enter') openPanel(i);
    else if (e.key === 'c') copySkill(i);
    else if (e.key === 's') toggleStar(D.skills[i].n);
    else if (e.key === 'x') togglePick(D.skills[i].n);
  });
  window.addEventListener('hashchange', route);
  let rT = 0;
  window.addEventListener('resize', () => { clearTimeout(rT); rT = setTimeout(() => { if (tab === 'map') drawMap(); }, 150); });
  if (window.matchMedia) window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => { if (tab === 'map') drawMap(); });
  new MutationObserver(() => { if (tab === 'map') drawMap(); }).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  if ('IntersectionObserver' in window) new IntersectionObserver(es => { if (es.some(x => x.isIntersecting)) moreCards(); }, { rootMargin: '600px' }).observe($('#more'));
  else window.addEventListener('scroll', () => { if (window.innerHeight + window.scrollY > document.body.offsetHeight - 800) moreCards(); });
  wireMap();
}

/* ---------- capabilities ---------- */
function docsToMap(snap) { const m = {}; snap.docs.forEach(d => { m[d.id] = d.data() || {}; }); return m; }
async function connect() {
  use('downloads').then(d => { saveDl = d; });
  use('sample').then(s => { if (s) { sampler = s; $('#askbtn').hidden = false; } });
  const [db, user] = await Promise.all([use('db'), use('user')]);
  if (!db) return;
  shared.db = db;
  if (user) { try { shared.uid = await user.id(); } catch (e) { shared.uid = null; } }
  const sub = (path, fn) => { try { db.collection(path).onSnapshot(fn, () => {}); } catch (e) { /* not readable */ } };
  sub('fixes', snap => {
    const m = {};
    snap.docs.forEach(d => { const v = d.data() || {}; m[d.id] = { add: Array.isArray(v.add) ? v.add.map(String) : [], remove: Array.isArray(v.remove) ? v.remove.map(String) : [] }; });
    shared.fixes = m; derive(); afterShared();
  });
  sub('classes', snap => {
    const m = docsToMap(snap);
    for (const k in m) m[k] = { label: String(m[k].label || k), family: String(m[k].family || ''), kw: String(m[k].kw || ''), members: Array.isArray(m[k].members) ? m[k].members.map(String) : [] };
    shared.classes = m; derive(); afterShared();
  });
  sub('notes', snap => {
    shared.notes = snap.docs.map(d => { const v = d.data() || {}; return { id: d.id, skill: String(v.skill || ''), text: String(v.text || ''), by: String(v.by || ''), at: String(v.at || '') }; });
    const ids = new Set(shared.notes.map(n => n.id));
    gitNotes = gitAll.filter(n => !ids.has(n.id));
    refreshCtx(); afterShared();
  });
  if (shared.uid) {
    try {
      db.collection('stars').doc(shared.uid).onSnapshot(d => { const v = (d.exists && d.data()) || {}; shared.stars = Array.isArray(v.names) ? v.names.map(String) : []; refreshCtx(); afterShared(); }, () => {});
    } catch (e) { /* stars stay local */ }
  }
  renderFoot();
}

/* ---------- start ---------- */
derive();
nameIdx = byName();
renderHeader();
wire();
runSearch();
renderFilters();
renderFoot();
route();
connect();
})();
