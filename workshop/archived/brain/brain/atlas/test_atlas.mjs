// Tests for core.js (node test_atlas.mjs). Toy data only, plus the shared tokenizer cases in tok_cases.json.
import { createRequire } from 'node:module';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
const here = dirname(fileURLToPath(import.meta.url));
const C = createRequire(import.meta.url)(join(here, 'core.js'));

let failed = 0;
const check = (name, ok) => { console.log((ok ? 'PASS ' : 'FAIL ') + name); if (!ok) failed++; };
const eq = (a, b) => JSON.stringify(a) === JSON.stringify(b);

const cases = JSON.parse(readFileSync(join(here, 'tok_cases.json'), 'utf8'));
const STOP = new Set(cases.stop);
check('tokens match find_skill on every tok_cases case', cases.cases.every(([t, want]) => eq(C.tokens(t, STOP), want)));

check('damerau: swap is 1', C.damerau('backtset', 'backtest', 2) === 1);
check('damerau: 2 edits', C.damerau('bactest', 'backtesx', 2) === 2);
check('damerau: stops past max', C.damerau('abcdef', 'uvwxyz', 1) === 2);

const pq = C.parseQuery('walk "dead lane" -noise -"old thing" class:git is:star fam:code src:kdense op:anomaly role:hub by:max - foo:bar');
check('parseQuery terms', eq(pq.terms, ['walk', 'foo:bar']));
check('parseQuery phrases and negatives', eq(pq.phrases, ['dead lane']) && eq(pq.neg, ['noise', 'old thing']));
check('parseQuery filters', eq(pq.f, { class: ['git'], is: ['star'], fam: ['code'], src: ['kdense'], op: ['anomaly'], role: ['hub'], by: ['max'] }));

const sk = (n, d, c, extra) => Object.assign({ n, d, c, k: {}, q: [], o: [], u: [0, '', 0], g: [[], 0, 0], h: { s: 'LIBRARY', lint: [] },
  s: 'home', b: '2026-10-01', z: 100, l: [], x: [], a: 0.5, i: 0 }, extra || {});
const D = {
  stop: cases.stop,
  synonyms: [['backtest', 'simulate trades', 'walk forward'], ['commit', 'land']],
  families: [{ id: 'markets', label: 'Markets', classes: ['quant'] }, { id: 'code', label: 'Code', classes: ['git', 'quality'] }],
  classes: [{ id: 'quant', fam: 'markets', label: 'Quant & trading math', n: 2 }, { id: 'git', fam: 'code', label: 'Git', n: 2 },
    { id: 'quality', fam: 'code', label: 'Quality', n: 1 }],
  extinct: ['old-root'],
  skills: [
    sk('backtest-runner', 'Runs a backtest over bars. Use when testing.', ['quant'], { u: [5, '2026-10-29', 2], o: ['anomaly'], y: 'max', g: [['HUB'], 4, 1] }),
    sk('trade-sim', 'Simulate trades on history with costs.', ['quant'], { b: '2026-10-28', l: [['old-root', 'bud', 'claude']] }),
    sk('land-a-change', 'Commit and push a change with checks.', ['git', 'quality'], { h: { s: 'DRIFTED', lint: [] }, s: 'K-Dense', i: 1 }),
    sk('git-blame-walk', 'Walk forward through commits to find who changed a line.', ['git'], { u: [1, '2026-09-01', 1], l: [['trade-sim', 'cross', 'max']] }),
  ],
  dups: [[0, 1, 0.9999, 0.9, 0.7]],
};
const I = C.makeIndex(D);
const ctx = { today: '2026-10-30', lastVisit: '2026-10-20', stars: new Set(['trade-sim']), dupSet: new Set(['backtest-runner', 'trade-sim']),
  notes: new Set(), label: { quant: 'Quant & trading math', git: 'Git', quality: 'Quality' }, fams: { quant: 'markets', git: 'code', quality: 'code' } };
const names = r => C.sortHits(r.hits, D, 'relevance').map(h => D.skills[h.i].n);

check('name exact ranks above synonym and text', names(C.search(D, I, 'backtest', 'any', ctx))[0] === 'backtest-runner' && names(C.search(D, I, 'backtest', 'any', ctx)).length === 3);
check('synonym phrase matches all its words (simulate trades)', C.search(D, I, 'backtest', 'any', ctx).hits.find(h => h.i === 1).levels[0] === 2);
check('name synonym level 4 (land for commit)', C.search(D, I, 'commit', 'any', ctx).hits.find(h => h.i === 2).levels[0] === 4);
check('all mode needs every term', eq(names(C.search(D, I, 'commit push', 'all', ctx)), ['land-a-change']));
check('any mode takes either term', names(C.search(D, I, 'commit bars', 'any', ctx)).length === 3);
const typo = C.search(D, I, 'backtset', 'any', ctx);
check('typo gives Did you mean', typo.mean.backtset === 'backtest' && typo.hits.length >= 1 && typo.hits[0].levels[0] === 1);
check('short typo is not fuzzed', Object.keys(C.search(D, I, 'gti', 'any', ctx).mean).length === 0);
check('phrase filter', eq(names(C.search(D, I, '"push a change"', 'any', ctx)), ['land-a-change']));
check('negative term', !names(C.search(D, I, 'commit -push', 'any', ctx)).includes('land-a-change'));
check('negative phrase', !names(C.search(D, I, 'trade -"with costs"', 'any', ctx)).includes('trade-sim'));
check('class: by id and label', names(C.search(D, I, 'class:quant', 'any', ctx)).length === 2 && names(C.search(D, I, 'class:trading', 'any', ctx)).length === 2);
check('fam: src: role: by: op:', eq(names(C.search(D, I, 'fam:code src:kdense', 'any', ctx)), ['land-a-change'])
  && eq(names(C.search(D, I, 'role:hub by:max op:anomaly', 'any', ctx)), ['backtest-runner']));
check('is: star used unused issue new dup', eq(names(C.search(D, I, 'is:star', 'any', ctx)), ['trade-sim'])
  && eq(names(C.search(D, I, 'is:used', 'any', ctx)), ['backtest-runner'])
  && eq(C.sortHits(C.search(D, I, 'is:unused', 'any', ctx).hits, D, 'name').map(h => D.skills[h.i].n), ['land-a-change', 'trade-sim'])
  && eq(names(C.search(D, I, 'is:issue', 'any', ctx)), ['land-a-change'])
  && eq(names(C.search(D, I, 'is:new', 'any', ctx)), ['trade-sim'])
  && names(C.search(D, I, 'is:dup', 'any', ctx)).length === 2);

check('chips: cycle off -> include -> exclude -> off', C.cycleChip(0) === 1 && C.cycleChip(1) === -1 && C.cycleChip(-1) === 0);
check('chips: include any / all, exclude', C.passChips(D.skills[2], { git: 1, quant: 1 }, 'any') && !C.passChips(D.skills[2], { git: 1, quant: 1 }, 'all')
  && C.passChips(D.skills[2], { git: 1, quality: 1 }, 'all') && !C.passChips(D.skills[2], { quality: -1 }, 'any'));
check('facets and quick filters', C.passFacets(D.skills[0], { op: new Set(['anomaly']), by: new Set(['max']), role: new Set(['hub']), quick: new Set(['used']) }, ctx)
  && !C.passFacets(D.skills[1], { quick: new Set(['used']) }, ctx) && C.passFacets(D.skills[2], { src: 'kdense', quick: new Set(['installed']) }, ctx));
const counts = C.classCounts(D, C.search(D, I, '', 'any', ctx).hits);
check('class counts within results', counts.quant === 2 && counts.git === 2 && counts.quality === 1);

const F = C.applyFixes(D, { 'trade-sim': { add: ['git', 'nope'], remove: ['quant'] }, 'git-blame-walk': { remove: ['git'] } },
  { 'sug-x': { label: 'X', family: 'code', members: ['land-a-change'] } });
check('fixes add known, remove, never leave a skill classless', eq(F.skills[1].c, ['git']) && eq(F.skills[3].c, ['git']));
check('accepted class joins classes and members', F.classes.some(c => c.id === 'sug-x' && c.n === 1) && F.skills[2].c.includes('sug-x'));
check('applyFixes leaves the data alone', eq(D.skills[1].c, ['quant']) && D.classes.length === 3);

check('clean strips " ` $', C.clean('a "b" `c` $d') === 'a b c d');
check('copyLine', C.copyLine('trade-sim', ' run "$x" ') === '/trade-sim run x' && C.copyLine('a', '') === '/a');
check('trayPrompt', C.trayPrompt('find edge', [D.skills[0]]) === 'find edge:\n- /backtest-runner: Runs a backtest over bars.');
check('retireCmd never applies', C.retireCmd('a$', 'b') === 'python -B C:\\Autotrade\\skill-library\\skill-retire\\retire.py a b'
  && !C.retirePrompt([{ old: 'a', host: 'b', why: 'dup' }]).includes('--apply '));
check('foundryCmd is a dry run and quotes cleanly', C.foundryCmd('Tide Clock!', 'reads "tides"', 'a $pitch') ===
  'python -B C:\\Autotrade\\skill-library\\skill-foundry\\foundry.py tide-clock "reads tides" --pitch "a pitch"'
  && !C.foundryCmd('x', 'y', 'z').includes('--create'));
check('whatPart cuts the Use sentence', C.whatPart('Runs a backtest over bars. Use when testing.') === 'Runs a backtest over bars.');
check('ghLink and localPath', C.ghLink('a-b') === 'https://github.com/max0wellseltzer-wow/Autotrade/blob/main/skill-library/a-b/SKILL.md'
  && C.localPath('a') === 'C:\\Autotrade\\skill-library\\a\\SKILL.md');
const csv = C.toCSV([sk('x', 'Says "hi", then, more', ['git'])]);
check('CSV quotes commas and quotes', csv.split('\r\n')[1] === 'x,git,home,0,0,,2026-10-01,,"Says ""hi"", then, more"');
check('MD escapes pipes', C.toMD([sk('x', 'a | b', ['git'])], 'T').includes('| x | git | 0 | a \\| b |'));
check('shared words', eq(C.shared('walk forward commits', 'commits walk', STOP), ['walk', 'commit']));

const L = C.layoutMap(D, 400);
check('map: one cluster per primary class with members', eq(L.clusters.map(c => c.id), ['quant', 'git']));
check('map: every dot inside its cluster', D.skills.every((s, i) => {
  const c = L.clusters.find(k => k.id === s.c[0]);
  return Math.hypot(L.pos[2 * i] - c.x, L.pos[2 * i + 1] - c.y) <= c.r;
}));
const D2 = Object.assign({}, D, { skills: [sk('p', '', ['quant'], { a: 1 }), sk('q', '', ['quant'], { a: 0 })] });
const L2 = C.layoutMap(D2, 400), c2 = L2.clusters[0];
check('map: nearer the centroid sits nearer the middle', Math.hypot(L2.pos[2] - c2.x, L2.pos[3] - c2.y) < Math.hypot(L2.pos[0] - c2.x, L2.pos[1] - c2.y));

const T = C.lineageTree(D);
check('lineage tree: roots, children, extinct, no-parent count', eq(T.roots, ['old-root']) && T.children['trade-sim'][0][0] === 'git-blame-walk'
  && T.extinct.has('old-root') && T.orphans === 2);
const B = C.bornPerWeek(D);
check('born per week fills empty weeks', B[0][0] === '2026-09-28' && B[B.length - 1][0] === '2026-10-26' && B.reduce((a, b) => a + b[1], 0) === 4 && B.length === 5);
const R = C.retireCandidates(Object.assign({}, D, { skills: D.skills.map(s => s.n === 'land-a-change' ? Object.assign({}, s, { s: 'home', x: [[0, 0.5]] }) : s) }), '2026-11-05');
check('retire: dup folds the less used into the other; old unused gets its nearest host',
  R[0].old === 'trade-sim' && R[0].host === 'backtest-runner' && R.some(r => r.old === 'land-a-change' && r.host === 'backtest-runner')
  && !R.some(r => r.old === 'git-blame-walk'));
check('skill of the day is stable', C.ofTheDay(D, '2026-10-30').n === C.ofTheDay(D, '2026-10-30').n);
const P = C.pulse(D, '2026-10-30');
check('pulse', P.skills === 4 && P.used30 === 1 && P.never === 2 && P.issues === 1 && P.week === 1 && P.classes === 3);

const cands = C.askCandidates(D, I, 'backtest my strategy', 40);
check('ask: candidates by local score', cands[0].n === 'backtest-runner');
const ap = C.askPrompt('x', D.skills, 520);
check('ask: prompt stays under the byte budget', new TextEncoder().encode(ap.prompt).length <= 520 && ap.n >= 1 && ap.n < 4);
const ca = C.cleanAnswer({ picks: [{ name: 'trade-sim', why: 'w', fit: 140 }, { name: 'made-up', fit: 90 }], none_fit: false }, new Set(D.skills.map(s => s.n)));
check('ask: unknown names dropped, fit clamped', ca.picks.length === 1 && ca.picks[0].fit === 100 && !ca.none_fit);
check('ask: garbage answer means none fit', C.cleanAnswer(null, new Set()).none_fit === true);
check('closest by words', C.closestByWords(D, I, 'commit push change', 3)[0][0] === 'land-a-change');

console.log(failed ? failed + ' failed' : 'all passed');
process.exit(failed ? 1 : 0);
