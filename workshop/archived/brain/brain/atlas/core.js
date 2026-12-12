/* Skill Atlas core: pure functions (search, filters, fixes, builders, map layout). No DOM. Tested by test_atlas.mjs.
   In the page it defines the global Core; in node it is module.exports. */
(function (root) {
'use strict';
const LIB = 'C:\\Autotrade\\skill-library';
const RETIRE = LIB + '\\skill-retire\\retire.py';
const FOUNDRY = LIB + '\\skill-foundry\\foundry.py';
const GH = 'https://github.com/max0wellseltzer-wow/Autotrade/blob/main/skill-library/';
const DAY = 86400000;

/* Mirrors find_skill._tokens (tok_cases.json keeps the two in step). */
function tokens(text, stop) {
  const out = [];
  for (let w of String(text || '').toLowerCase().replace(/-/g, ' ').match(/[a-z0-9]+/g) || []) {
    if (stop.has(w) || w.length < 3) continue;
    if (/(eed|ss|us|is)$/.test(w)) { out.push(w); continue; }
    for (const suf of ['ing', 'ers', 'ies', 'es', 'ed', 's']) {
      if (w.length > 4 && w.endsWith(suf)) { w = w.slice(0, -suf.length); break; }
    }
    out.push(w);
  }
  return out;
}

/* Optimal string alignment distance (Damerau with adjacent swaps), stopping early past max. */
function damerau(a, b, max) {
  if (Math.abs(a.length - b.length) > max) return max + 1;
  const d = [];
  for (let i = 0; i <= a.length; i++) { d.push([i]); }
  for (let j = 1; j <= b.length; j++) d[0][j] = j;
  for (let i = 1; i <= a.length; i++) {
    let low = max + 1;
    for (let j = 1; j <= b.length; j++) {
      const c = a[i - 1] === b[j - 1] ? 0 : 1;
      let v = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + c);
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) v = Math.min(v, d[i - 2][j - 2] + 1);
      d[i][j] = v;
      if (v < low) low = v;
    }
    if (low > max) return max + 1;
  }
  return d[a.length][b.length];
}

const KEYS = ['class', 'fam', 'src', 'op', 'role', 'by', 'is'];

/* "a b" -x class:git is:star -> {terms, phrases, neg, f:{class:[...],...}} */
function parseQuery(q) {
  const out = { terms: [], phrases: [], neg: [], f: {} };
  const re = /(-?)"([^"]*)"?|(\S+)/g;
  let m;
  while ((m = re.exec(String(q || '')))) {
    if (m[2] !== undefined) {
      const p = m[2].trim().toLowerCase();
      if (p) (m[1] ? out.neg : out.phrases).push(p);
      continue;
    }
    let w = m[3];
    if (m[1]) w = '-' + w;
    const k = w.match(/^([a-z]+):(.+)$/i);
    if (k && KEYS.includes(k[1].toLowerCase())) {
      (out.f[k[1].toLowerCase()] = out.f[k[1].toLowerCase()] || []).push(k[2].toLowerCase());
    } else if (w.length > 1 && w[0] === '-') out.neg.push(w.slice(1).toLowerCase());
    else if (w !== '-') out.terms.push(w.toLowerCase());
  }
  return out;
}

/* Builds the search index once: per-skill token sets, the vocabulary, synonym alternatives. */
function makeIndex(D) {
  const stop = new Set(D.stop);
  const label = {};
  D.classes.forEach(c => { label[c.id] = c.label; });
  const vocab = new Map();
  const rows = D.skills.map(s => {
    const name = new Set(tokens(s.n, stop));
    const textStr = [(s.k && s.k.does) || '', s.d, (s.q || []).join(' '), s.c.map(c => (label[c] || c) + ' ' + c).join(' '),
      (s.o || []).join(' ')].join(' ');
    const text = new Set(tokens(textStr, stop));
    for (const t of name) vocab.set(t, (vocab.get(t) || 0) + 1);
    for (const t of text) if (!name.has(t)) vocab.set(t, (vocab.get(t) || 0) + 1);
    return { name, text, raw: (s.n.replace(/-/g, ' ') + ' ' + s.n + ' ' + textStr).toLowerCase() };
  });
  const syn = new Map();          // token -> [[tokens of an alternative phrase], ...]
  for (const g of D.synonyms || []) {
    const toks = g.map(p => tokens(p, stop)).filter(t => t.length);
    for (const t of toks) {
      if (t.length !== 1) continue;
      const alts = syn.get(t[0]) || [];
      for (const o of toks) if (!(o.length === 1 && o[0] === t[0])) alts.push(o);
      syn.set(t[0], alts);
    }
  }
  return { stop, rows, vocab, syn };
}

function _has(set, alts) { return alts.some(a => a.every(t => set.has(t))); }

/* Closest vocabulary words for a term with no hits: distance <= 1 (length 4-6) or <= 2 (7+), most common first. */
function fuzzy(term, vocab) {
  if (term.length < 4) return [];
  const max = term.length >= 7 ? 2 : 1;
  const hits = [];
  for (const [w, n] of vocab) {
    if (w === term) continue;
    const dist = damerau(term, w, max);
    if (dist <= max) hits.push([w, dist, n]);
  }
  hits.sort((a, b) => a[1] - b[1] || b[2] - a[2] || (a[0] < b[0] ? -1 : 1));
  return hits.slice(0, 5).map(h => h[0]);
}

/* Level per term: 5 name exact, 4 name synonym, 3 text exact, 2 text synonym, 1 fuzzy, 0 none. */
function termLevel(row, t, alts, fz) {
  if (row.name.has(t)) return 5;
  if (alts.length && _has(row.name, alts)) return 4;
  if (row.text.has(t)) return 3;
  if (alts.length && _has(row.text, alts)) return 2;
  if (fz.length && fz.some(w => row.name.has(w) || row.text.has(w))) return 1;
  return 0;
}

function roleOf(s) {
  return s.g && s.g[0] && s.g[0].length ? s.g[0].map(r => r.toLowerCase()) : [];
}
function issue(s) {
  return !!(s.h && ((s.h.lint || []).length || s.h.s === 'DRIFTED' || s.h.s === 'MISSING'));
}
function daysSince(date, today) {
  return date ? Math.floor((Date.parse(today) - Date.parse(date)) / DAY) : Infinity;
}

/* ctx: {today, lastVisit, stars:Set, dupSet:Set, notes:Set(names), classes:[...], fams:{classId:famId}} */
function passIs(s, k, ctx) {
  switch (k) {
    case 'star': return ctx.stars.has(s.n);
    case 'used': return s.u[0] > 0 && daysSince(s.u[1], ctx.today) <= 14;
    case 'unused': return !s.u[0];
    case 'issue': return issue(s);
    case 'new': return !!ctx.lastVisit && (s.b || '') > ctx.lastVisit;
    case 'dup': return ctx.dupSet.has(s.n);
    case 'eol': return s.h && s.h.s === 'EOL-ONLY';
    case 'notes': return ctx.notes.has(s.n);
    case 'installed': return !!s.i;
    default: return true;
  }
}

function passFilters(s, f, ctx) {
  const lc = x => String(x || '').toLowerCase();
  if (f.class && !f.class.every(v => s.c.some(c => c === v || lc((ctx.label || {})[c]).includes(v)))) return false;
  if (f.fam && !f.fam.every(v => s.c.some(c => ctx.fams[c] === v))) return false;
  if (f.src && !f.src.every(v => (v.startsWith('k') ? s.s === 'K-Dense' : s.s !== 'K-Dense'))) return false;
  if (f.op && !f.op.every(v => (s.o || []).includes(v))) return false;
  if (f.role && !f.role.every(v => roleOf(s).includes(v))) return false;
  if (f.by && !f.by.every(v => s.y === v)) return false;
  if (f.is && !f.is.every(v => passIs(s, v, ctx))) return false;
  return true;
}

/* Class chips: chips {id: 1 include | -1 exclude}; mode 'any'|'all' for includes. */
function passChips(s, chips, mode) {
  const inc = [], exc = [];
  for (const k in chips) (chips[k] > 0 ? inc : exc).push(k);
  if (exc.some(c => s.c.includes(c))) return false;
  if (!inc.length) return true;
  return mode === 'all' ? inc.every(c => s.c.includes(c)) : inc.some(c => s.c.includes(c));
}
function cycleChip(v) { return v === 1 ? -1 : v === -1 ? 0 : 1; }

/* Facets and quick filters: o {op:Set, by:Set, verdict:Set, role:Set, quick:Set of is-keys, src:''|'home'|'kdense'} */
function passFacets(s, o, ctx) {
  if (o.op && o.op.size && !(s.o || []).some(x => o.op.has(x))) return false;
  if (o.by && o.by.size && !o.by.has(s.y || '')) return false;
  if (o.verdict && o.verdict.size && !o.verdict.has((s.k && s.k.verdict) || '')) return false;
  if (o.role && o.role.size && !roleOf(s).some(r => o.role.has(r))) return false;
  if (o.src && !(o.src === 'kdense' ? s.s === 'K-Dense' : s.s !== 'K-Dense')) return false;
  if (o.quick) for (const k of o.quick) if (!passIs(s, k, ctx)) return false;
  return true;
}

/* Runs a search. Returns {hits:[{i, score, levels}], mean:{term: suggestion}, pq}. mode 'any'|'all' for terms. */
function search(D, I, q, mode, ctx, keep) {
  const pq = parseQuery(q);
  const terms = pq.terms.map(t => [t, tokens(t, I.stop)]).filter(x => x[1].length).map(x => x[1][0]);
  const want = [...new Set(terms)];
  const alts = want.map(t => I.syn.get(t) || []);
  const fz = want.map(() => []);
  const mean = {};
  want.forEach((t, k) => {
    const any = I.rows.some(r => r.name.has(t) || r.text.has(t) || (alts[k].length && (_has(r.name, alts[k]) || _has(r.text, alts[k]))));
    if (!any) { fz[k] = fuzzy(t, I.vocab); if (fz[k].length) mean[t] = fz[k][0]; }
  });
  const neg = pq.neg.map(n => [n, tokens(n, I.stop)]);
  const hits = [];
  D.skills.forEach((s, i) => {
    if (keep && !keep(s, i)) return;
    if (!passFilters(s, pq.f, ctx)) return;
    const r = I.rows[i];
    if (pq.phrases.some(p => !r.raw.includes(p))) return;
    if (neg.some(([raw, t]) => (t.length ? t.every(x => r.name.has(x) || r.text.has(x)) : r.raw.includes(raw)))) return;
    const lv = want.map((t, k) => termLevel(r, t, alts[k], fz[k]));
    const n = lv.filter(Boolean).length;
    if (want.length && (mode === 'all' ? n < want.length : n === 0)) return;
    hits.push({ i, n, score: lv.reduce((a, b) => a + b, 0), top: Math.max(0, ...lv), levels: lv });
  });
  return { hits, mean, pq, terms: want };
}

/* Sorts hits in place. how: 'relevance'|'name'|'used'|'new'|'size'. */
function sortHits(hits, D, how) {
  const S = D.skills;
  const by = {
    name: (a, b) => (S[a.i].n < S[b.i].n ? -1 : 1),
    used: (a, b) => S[b.i].u[0] - S[a.i].u[0] || (S[b.i].u[1] || '').localeCompare(S[a.i].u[1] || ''),
    new: (a, b) => (S[b.i].b || '').localeCompare(S[a.i].b || '') || (S[a.i].n < S[b.i].n ? -1 : 1),
    size: (a, b) => S[b.i].z - S[a.i].z,
    relevance: (a, b) => b.n - a.n || b.top - a.top || b.score - a.score || (S[a.i].n < S[b.i].n ? -1 : 1),
  };
  return hits.sort(by[how] || by.relevance);
}

/* Class counts within the current results (for chips). */
function classCounts(D, hits) {
  const n = {};
  for (const h of hits) for (const c of D.skills[h.i].c) n[c] = (n[c] || 0) + 1;
  return n;
}

/* Fixes {skill: {add:[], remove:[]}} and accepted classes {id: {label, family, members:[names]}} applied to a copy. */
function applyFixes(D, fixes, accepted) {
  const classes = D.classes.slice();
  const known = new Set(classes.map(c => c.id));
  const extra = {};
  for (const id in accepted || {}) {
    const a = accepted[id];
    if (!known.has(id)) { classes.push({ id, label: a.label, fam: a.family, n: 0 }); known.add(id); }
    for (const m of a.members || []) (extra[m] = extra[m] || []).push(id);
  }
  const skills = D.skills.map(s => {
    const fx = (fixes || {})[s.n];
    let c = s.c.slice();
    if (extra[s.n]) c = c.concat(extra[s.n].filter(x => !c.includes(x)));
    if (fx) {
      c = c.filter(x => !(fx.remove || []).includes(x));
      for (const a of fx.add || []) if (known.has(a) && !c.includes(a)) c.push(a);
      if (!c.length) c = s.c.slice(0, 1);
    }
    return c === s.c ? s : Object.assign({}, s, { c });
  });
  const n = {};
  skills.forEach(s => s.c.forEach(c => { n[c] = (n[c] || 0) + 1; }));
  return Object.assign({}, D, { skills, classes: classes.map(c => Object.assign({}, c, { n: n[c.id] || 0 })) });
}

/* Text that goes into a command loses " ` and $. */
function clean(t) { return String(t || '').replace(/["`$]/g, '').replace(/\s+/g, ' ').trim(); }
function firstSentence(d) {
  const m = String(d || '').match(/^.*?[.!?](\s|$)/);
  return (m ? m[0] : String(d || '')).trim();
}
/* The "what" part of a description: before its "Use this/when ..." sentence. */
function whatPart(d) {
  const s = String(d || '');
  const k = s.search(/\s(Use (this|when|it|before|after|whenever|for|to)\b|Triggers? )/);
  return (k > 20 ? s.slice(0, k) : s).trim();
}
function copyLine(name, task) { const t = clean(task); return '/' + name + (t ? ' ' + t : ''); }
function trayPrompt(task, picks) {
  const t = clean(task);
  return [(t || 'Use these skills') + ':'].concat(picks.map(s => '- /' + s.n + ': ' + firstSentence((s.k && s.k.does) || s.d))).join('\n');
}
function retireCmd(old, host) { return 'python -B ' + RETIRE + ' ' + clean(old) + ' ' + clean(host); }
function retirePrompt(rows) {
  return ['/skill-retire Dry run only (never --apply): read each plan below, say which folds are safe, and wait for Max.',
    ''].concat(rows.map(r => retireCmd(r.old, r.host) + (r.why ? '    # ' + clean(r.why) : ''))).join('\n');
}
function foundryCmd(name, mech, pitch) {
  const n = clean(name).toLowerCase().replace(/[^a-z0-9-]+/g, '-').replace(/^-+|-+$/g, '');
  return 'python -B ' + FOUNDRY + ' ' + (n || 'new-skill') + ' "' + clean(mech) + '" --pitch "' + clean(pitch) + '"';
}
function foundryPrompt(task) { return '/skill-foundry ' + clean(task); }
function ghLink(name) { return GH + encodeURIComponent(name) + '/SKILL.md'; }
function localPath(name) { return LIB + '\\' + name + '\\SKILL.md'; }

function csvCell(v) { const s = String(v == null ? '' : v); return /[",\n\r]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; }
function toCSV(rows) {
  const head = ['name', 'classes', 'source', 'installed', 'uses', 'last_used', 'born', 'verdict', 'does'];
  return [head.join(',')].concat(rows.map(s => [s.n, s.c.join(' '), s.s, s.i ? 1 : 0, s.u[0], s.u[1], s.b,
    (s.k && s.k.verdict) || '', (s.k && s.k.does) || whatPart(s.d)].map(csvCell).join(','))).join('\r\n') + '\r\n';
}
function toMD(rows, title) {
  const cell = t => String(t == null ? '' : t).replace(/\|/g, '\\|').replace(/\s+/g, ' ');
  return ['# ' + (title || 'Skills'), '', '| skill | classes | uses | does |', '|---|---|---|---|']
    .concat(rows.map(s => '| ' + [s.n, s.c.join(', '), s.u[0], (s.k && s.k.does) || whatPart(s.d)].map(cell).join(' | ') + ' |'))
    .join('\n') + '\n';
}

/* Words two texts share (tokens), for marking dup pairs. */
function shared(a, b, stop) {
  const B = new Set(tokens(b, stop));
  return [...new Set(tokens(a, stop).filter(t => B.has(t)))];
}

/* Map: one sunflower cluster per primary class, families as bands in their own order. Returns
   {pos: Float32Array(2n), clusters:[{id, fam, x, y, r, n}], w, h}. a = skill's 0..1 rank from its class centroid. */
function layoutMap(D, width) {
  const W = width || 1000, GOLD = Math.PI * (3 - Math.sqrt(5)), SP = 7, PAD = 26;
  const famOf = {}, order = [];
  D.families.forEach(f => f.classes.forEach(c => { famOf[c] = f.id; order.push(c); }));
  D.classes.forEach(c => { if (!(c.id in famOf)) { famOf[c.id] = c.fam; order.push(c.id); } });
  const members = {};
  D.skills.forEach((s, i) => { (members[s.c[0]] = members[s.c[0]] || []).push(i); });
  const pos = new Float32Array(D.skills.length * 2);
  const clusters = [];
  let x = PAD, y = PAD, rowH = 0, fam = null;
  for (const id of order) {
    const m = members[id];
    if (!m || !m.length) continue;
    const r = SP * Math.sqrt(m.length) + 6;
    if (fam !== null && famOf[id] !== fam) { x = PAD; y += rowH + PAD * 1.6; rowH = 0; }
    if (x + 2 * r > W - PAD && x > PAD) { x = PAD; y += rowH + PAD; rowH = 0; }
    fam = famOf[id];
    const cx = x + r, cy = y + r;
    m.sort((a, b) => (D.skills[a].a - D.skills[b].a) || (D.skills[a].n < D.skills[b].n ? -1 : 1));
    m.forEach((i, k) => {
      const rr = SP * Math.sqrt(k + 0.5), th = k * GOLD;
      pos[2 * i] = cx + rr * Math.cos(th);
      pos[2 * i + 1] = cy + rr * Math.sin(th);
    });
    clusters.push({ id, fam, x: cx, y: cy, r, n: m.length });
    x += 2 * r + PAD;
    rowH = Math.max(rowH, 2 * r);
  }
  return { pos, clusters, w: W, h: y + rowH + PAD };
}

/* Lineage: {children:{parent:[[child, how, chooser]]}, roots:[names], orphans:n}. */
function lineageTree(D) {
  const names = new Set(D.skills.map(s => s.n));
  const children = {}, hasParent = new Set();
  D.skills.forEach(s => (s.l || []).forEach(([p, how, by]) => {
    (children[p] = children[p] || []).push([s.n, how, by]);
    hasParent.add(s.n);
  }));
  const roots = Object.keys(children).filter(p => !hasParent.has(p)).sort();
  return { children, roots, extinct: new Set((D.extinct || []).filter(x => !names.has(x))),
    orphans: D.skills.filter(s => !hasParent.has(s.n)).length };
}

/* Born per ISO week (Monday start): [[yyyy-mm-dd, n]] in date order, empty weeks included. */
function bornPerWeek(D) {
  const n = {};
  for (const s of D.skills) {
    if (!s.b) continue;
    const t = new Date(s.b + 'T00:00:00Z');
    t.setUTCDate(t.getUTCDate() - ((t.getUTCDay() + 6) % 7));
    const k = t.toISOString().slice(0, 10);
    n[k] = (n[k] || 0) + 1;
  }
  const ks = Object.keys(n).sort();
  if (!ks.length) return [];
  const out = [];
  for (let t = Date.parse(ks[0]); t <= Date.parse(ks[ks.length - 1]); t += 7 * DAY) {
    const k = new Date(t).toISOString().slice(0, 10);
    out.push([k, n[k] || 0]);
  }
  return out;
}

/* Retire candidates: each dup pair (the one used less, else born later, folds into the other) and skills never
   used that are older than 30 days and not K-Dense (host: the most similar skill, if any). */
function retireCandidates(D, today) {
  const S = D.skills, out = [], seen = new Set();
  for (const [i, j, b] of D.dups || []) {
    const [o, h] = (S[i].u[0] !== S[j].u[0] ? S[i].u[0] < S[j].u[0] : (S[i].b || '') >= (S[j].b || '')) ? [i, j] : [j, i];
    out.push({ old: S[o].n, host: S[h].n, why: 'duplicate, blend ' + b, kind: 'dup' });
    seen.add(S[o].n);
  }
  S.forEach(s => {
    if (seen.has(s.n) || s.u[0] || s.s === 'K-Dense' || daysSince(s.b, today) <= 30) return;
    const host = (s.x && s.x[0]) ? S[s.x[0][0]].n : '';
    if (host) out.push({ old: s.n, host, why: 'never used, born ' + s.b, kind: 'unused' });
  });
  return out;
}

/* Skill of the day: stable for a date. */
function ofTheDay(D, today) {
  let h = 2166136261;
  for (const ch of today) { h ^= ch.charCodeAt(0); h = Math.imul(h, 16777619); }
  const pool = D.skills.filter(s => s.k && s.k.does);
  const p = pool.length ? pool : D.skills;
  return p[(h >>> 0) % p.length];
}

/* Header pulse numbers. */
function pulse(D, today) {
  const S = D.skills;
  return { skills: S.length, classes: D.classes.filter(c => c.n).length,
    used30: S.filter(s => s.u[0] && daysSince(s.u[1], today) <= 30).length,
    never: S.filter(s => !s.u[0]).length, issues: S.filter(issue).length,
    week: S.filter(s => daysSince(s.b, today) <= 7).length };
}

/* Ask Claude: the top candidates by a local score, and the prompt that fits the byte budget. */
function askCandidates(D, I, task, k) {
  const r = search(D, I, task, 'any', { today: '', stars: new Set(), dupSet: new Set(), notes: new Set(), fams: {} });
  sortHits(r.hits, D, 'relevance');
  return r.hits.slice(0, k || 40).map(h => D.skills[h.i]);
}
function askPrompt(task, cands, maxBytes) {
  const head = 'You pick skills for a task. Task: ' + clean(task) + '\n\nCandidates (name: what it does):\n';
  const tail = '\n\nAnswer as JSON only: {"picks":[{"name":"...","why":"one sentence","fit":0-100}],"none_fit":true|false,' +
    '"new_skill_idea":{"name":"kebab-case","mechanism":"how it works, one line","pitch":"one sentence"}}. ' +
    'Pick at most 5, only names from the list, best first. Set none_fit true when none really fits, and only then fill new_skill_idea.';
  const enc = s => (typeof TextEncoder !== 'undefined' ? new TextEncoder().encode(s).length : s.length);
  let body = '', used = enc(head) + enc(tail), n = 0;
  for (const s of cands) {
    const line = '- ' + s.n + ': ' + String((s.k && s.k.does) || s.d).slice(0, 200).replace(/\s+/g, ' ') + '\n';
    const b = enc(line);
    if (maxBytes && used + b > maxBytes) break;
    body += line; used += b; n++;
  }
  return { prompt: head + body + tail, n };
}
/* Keeps only picks whose name is in the data; fit clamped to 0..100. */
function cleanAnswer(ans, names) {
  const a = ans && typeof ans === 'object' ? ans : {};
  const picks = (Array.isArray(a.picks) ? a.picks : []).filter(p => p && names.has(p.name))
    .map(p => ({ name: p.name, why: String(p.why || ''), fit: Math.max(0, Math.min(100, +p.fit || 0)) }));
  const idea = a.new_skill_idea && typeof a.new_skill_idea === 'object' ? a.new_skill_idea : null;
  return { picks, none_fit: !!a.none_fit || !picks.length, idea: idea && idea.name ? idea : null };
}
/* Closest existing skills to an idea by word overlap (foundry rejects >= 0.4). */
function closestByWords(D, I, text, k) {
  const t = new Set(tokens(text, I.stop));
  if (!t.size) return [];
  return D.skills.map((s, i) => {
    const u = I.rows[i].text, nm = I.rows[i].name;
    let inter = 0;
    for (const x of t) if (u.has(x) || nm.has(x)) inter++;
    return [s.n, inter / Math.sqrt(t.size * Math.max(1, u.size))];
  }).sort((a, b) => b[1] - a[1]).slice(0, k || 3).map(([n, v]) => [n, Math.round(v * 100) / 100]);
}

const api = { tokens, damerau, parseQuery, makeIndex, fuzzy, search, sortHits, classCounts, passChips, cycleChip,
  passFacets, passFilters, applyFixes, clean, firstSentence, whatPart, copyLine, trayPrompt, retireCmd, retirePrompt,
  foundryCmd, foundryPrompt, ghLink, localPath, toCSV, toMD, shared, layoutMap, lineageTree, bornPerWeek,
  retireCandidates, ofTheDay, pulse, issue, roleOf, daysSince, askCandidates, askPrompt, cleanAnswer, closestByWords };
if (typeof module !== 'undefined' && module.exports) module.exports = api;
else root.Core = api;
})(typeof window !== 'undefined' ? window : this);
