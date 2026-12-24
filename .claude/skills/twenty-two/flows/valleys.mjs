import { az, esc, plural, mean, range, cap, luck } from '../lib.mjs';
const MEAN = 'water fire stone tree river mother father child dog fish bird sun moon star night hand foot eye tooth heart blood bone milk bread salt snow rain wind road house door name song sleep give take come see know old new small red black'.split(' ');
const V = 'aeiou', isV = c => V.includes(c);
// Real kinds of sound change, each one that has happened to living languages.
const LAWS = [
  ['p softens to f', /p/g, 'f'], ['t before i becomes č', /t(?=i)/g, 'č'], ['k before e and i becomes č', /k(?=[ei])/g, 'č'], ['s becomes h at the start of a word', /^s/g, 'h'],
  ['p, t, k soften to b, d, g between vowels', /(?<=[aeiou])[ptk](?=[aeiou])/g, m => ({ p: 'b', t: 'd', k: 'g' }[m])], ['b, d, g harden to p, t, k', /[bdg]/g, m => ({ b: 'p', d: 't', g: 'k' }[m])],
  ['the last vowel falls off', /(?<=[aeiou].+)[aeiou]$/g, ''], ['h goes silent', /h/g, ''], ['l becomes r', /l/g, 'r'], ['r becomes l', /r/g, 'l'], ['m at the end becomes n', /m$/g, 'n'],
  ['w becomes v', /w/g, 'v'], ['a rounds to o', /a(?=[^aeiou]*$)/g, 'o'], ['e rises to i', /e/g, 'i'], ['o rises to u', /o/g, 'u'], ['u opens to o', /u/g, 'o'], ['i opens to e', /i(?=.)/g, 'e'],
  ['b becomes v between vowels', /(?<=[aeiou])b(?=[aeiou])/g, 'v'], ['g vanishes between vowels', /(?<=[aeiou])g(?=[aeiou])/g, ''], ['s becomes š before i', /s(?=i)/g, 'š'], ['k becomes h at the start', /^k/g, 'h'], ['n before a vowel at the start becomes ñ', /^n(?=[ie])/g, 'ñ'], ['d becomes z', /d/g, 'z'],
];
// What a comparative linguist knows: which way each change usually runs. The first sound is the likely older one.
const OLDER = ['pf', 'pb', 'pv', 'bv', 'td', 'tč', 'tz', 'dz', 'kg', 'kč', 'kh', 'sh', 'sš', 'wv', 'mn', 'nñ', 'lr', 'ao', 'ei', 'ou', 'ae', 'au'];
// Two changed sounds that point to a third, older one.
const ELDER = { bf: 'p', fv: 'p', gh: 'k', gč: 'k', hč: 'k', čz: 't', hš: 's', zt: 'd' };
const kin = (a, b) => a === b ? 0 : isV(a) !== isV(b) ? 3 : isV(a) ? 0.6 : OLDER.some(p => (p[0] === a && p[1] === b) || (p[1] === a && p[0] === b)) ? 0.5 : 1.6;
function line(a, b) { // lay two words side by side, sound under sound
  const m = a.length, n = b.length, d = range(m + 1).map(i => range(n + 1).map(j => i ? j ? 0 : i : j));
  for (let i = 1; i <= m; i++) for (let j = 1; j <= n; j++) d[i][j] = Math.min(d[i - 1][j - 1] + kin(a[i - 1], b[j - 1]), d[i - 1][j] + 1, d[i][j - 1] + 1);
  const out = []; let i = m, j = n; while (i || j) { if (i && j && d[i][j] === d[i - 1][j - 1] + kin(a[i - 1], b[j - 1])) out.unshift([a[--i], b[--j]]); else if (i && d[i][j] === d[i - 1][j] + 1) out.unshift([a[--i], '']); else out.unshift(['', b[--j]]); }
  return { pairs: out, cost: d[m][n] / Math.max(m, n) };
}
export const edits = (a, b) => { let row = range(b.length + 1); for (let i = 1; i <= a.length; i++) { const next = [i]; for (let j = 1; j <= b.length; j++) next[j] = Math.min(row[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1), row[j] + 1, next[j - 1] + 1); row = next; } return row.at(-1); };
export default {
  id: 'valleys', name: 'Two valleys', group: 'Make', color: '#a8740a', where: 'Phone, PC, Claude Code',
  line: 'One people splits into two valleys. A thousand years later a linguist rebuilds the language they lost.',
  why: 'The linguist only ever sees the two living languages, and usually gets closer to the dead one than either of them is. That is how it is really done, and it still feels like a séance.',
  ask: [{ id: 'word', label: 'A word to grow the first language from', value: 'slop', max: 20 }],
  steps: [
    ['Give the first people 44 words', async (s, t) => {
      const L = t.luck, own = [...new Set([...s.input.word.toLowerCase().replace(/[^a-z]/g, '')])], cs = [...new Set([...own.filter(c => 'ptkbdgmnlrswh'.includes(c)), ...L.shuffle([...'ptkbdgmnlrsw']).slice(0, 9)])], vs = [...new Set([...own.filter(isV), ...L.shuffle([...V])])].slice(0, 5), used = new Set();
      const syl = () => L.pick(cs) + L.pick(vs), make = () => { let w; do { w = syl() + (L() < 0.85 ? syl() : '') + (L() < 0.3 ? L.pick(cs.filter(c => 'mnlrs'.includes(c)).concat('n')) : ''); } while (used.has(w) || w.length < 3); used.add(w); return w; };
      t.tmp.make = make; const mine = az(s.input.word).replace(/[^a-z]/g, '').slice(0, 10); if (mine.length < 2 || ![...mine].some(isV)) throw new Error('It needs a word of two letters or more, with a vowel in it.'); used.add(mine); s.mine = mine; s.words = MEAN.map(m => ({ m, old: m === 'house' ? mine : make() })); return `your word, ${mine}, meant house; ${s.words.slice(0, 4).map(w => `${w.m} was ${w.old}`).join(', ')}`;
    }],
    ['Split them, and let each valley drift for ten centuries', async (s, t) => {
      const L = t.luck; s.valleys = [0, 1].map(() => {
        let now = s.words.map(w => w.old); const own = now.map(() => false), laws = [], home = MEAN.indexOf('house'), life = [[0, now[home]]], used = new Set();
        for (let c = 1; c <= 10; c++) {
          if (L() < 0.48) for (const i of L.shuffle(range(LAWS.length))) { if (used.has(i)) continue; const [name, re, to] = LAWS[i], next = now.map(w => w.replace(re, to)), hit = next.filter((w, k) => w !== now[k]).length; if (hit < 4 || next.some(w => w.length < 2 || ![...w].some(isV))) continue; used.add(i); laws.push({ c, name, hit }); now = next; if (now[home] !== life.at(-1)[1]) life.push([c, now[home]]); break; }
          const k = L.int(now.length); if (k !== home && L() < 0.35) { now[k] = t.tmp.make(); own[k] = true; }
        }
        return { now, own, laws, life };
      });
      s.valleys.forEach((v, i) => v.name = cap(v.now[MEAN.indexOf('river')])); if (s.valleys[0].name === s.valleys[1].name) s.valleys[1].name = 'Far ' + s.valleys[1].name;
      return `${s.valleys.map(v => `the ${v.name} valley changed its sounds ${plural(v.laws.length, 'time')} and replaced ${plural(v.own.filter(Boolean).length, 'word')}`).join('; ')}`;
    }],
    ['Forget the first language', async s => { s.seen = MEAN.map((m, i) => ({ m, a: s.valleys[0].now[i], b: s.valleys[1].now[i] })); return 'from here the linguist sees only the two living word lists'; }],
    ['Find which words are cousins', async s => {
      // Words that merely mean the same thing are the measure of what chance looks like.
      const all = []; s.seen.forEach((x, i) => s.seen.forEach((y, j) => i !== j && all.push(line(x.a, y.b).cost))); all.sort((a, b) => a - b); const bar = all[Math.floor(all.length * 0.06)];
      s.seen.forEach(w => { const l = line(w.a, w.b); w.pairs = l.pairs; w.cousin = l.cost < bar; }); return `${s.seen.filter(w => w.cousin).length} of ${s.seen.length} pairs are too alike to be luck`;
    }],
    ['Rebuild each lost word from the pattern of matches', async s => {
      const good = s.seen.filter(w => w.cousin), kind = c => !c ? '#' : 'ie'.includes(c) ? 'front' : isV(c) ? 'vowel' : 'other', step = (w, i, d) => { const p = w.pairs[i + d]; return p ? kind(p[0] || p[1]) : '#'; }, place = (w, i) => (step(w, i, -1) === 'other' ? 'other' : step(w, i, -1) === '#' ? '#' : 'v') + step(w, i, 1);
      const seenAt = {}, count = {}; good.forEach(w => w.pairs.forEach(([x, y], i) => { const k = `${x}:${y}@${place(w, i)}`; seenAt[k] = (seenAt[k] || 0) + 1; if (x !== y) count[`${x}:${y}`] = (count[`${x}:${y}`] || 0) + 1; })); s.matches = Object.entries(count).sort((a, b) => b[1] - a[1]).slice(0, 8);
      // Sound laws have no exceptions. If one side's sound also turns up unchanged in the very same position, then it did not
      // change there, so the other side's sound must be the older one. Where that settles nothing, go by which way changes usually run.
      const back = (x, y, at) => { if (x === y) return x; if (!x) return y; if (!y) return x; if (ELDER[x + y] || ELDER[y + x]) return ELDER[x + y] || ELDER[y + x]; const xx = seenAt[`${x}:${x}@${at}`] || 0, yy = seenAt[`${y}:${y}@${at}`] || 0; if (xx && !yy) return y; if (yy && !xx) return x; return OLDER.includes(y + x) ? y : x; };
      s.seen.forEach(w => { w.guess = w.cousin ? w.pairs.map(([x, y], i) => back(x, y, place(w, i))).join('') : null; }); return s.seen.filter(w => w.guess).slice(0, 5).map(w => `${w.m} must have been ${w.guess}`).join(', ');
    }],
    ['Open the old word list and mark the linguist', async s => {
      const both = s.seen.map((w, i) => ({ ...w, old: s.words[i].old, kept: !s.valleys[0].own[i] && !s.valleys[1].own[i] })); s.rows = both.map(({ pairs, ...w }) => w); const c = both.filter(w => w.guess && w.kept);
      s.off = { guess: mean(c.map(w => edits(w.guess, w.old))), a: mean(c.map(w => edits(w.a, w.old))), b: mean(c.map(w => edits(w.b, w.old))) }; s.exact = c.filter(w => w.guess === w.old).length; s.judged = c.length;
      s.alarms = both.filter(w => w.cousin && !w.kept).length; s.missed = both.filter(w => !w.cousin && w.kept).length; delete s.seen; return `${s.exact} of ${s.judged} lost words rebuilt letter for letter`;
    }],
  ],
  check: s => [
    [s.off.guess < Math.min(s.off.a, s.off.b), `${s.off.guess < Math.min(s.off.a, s.off.b) ? 'The rebuilt words are closer to the lost ones than either living language is' : 'The linguist lost this time: a living language stayed closer to the lost words than the rebuilt ones'} (${s.off.guess.toFixed(2)} letters off, against ${s.off.a.toFixed(2)} and ${s.off.b.toFixed(2)}).`],
    [s.alarms <= 3, `It was fooled into calling ${plural(s.alarms, 'replaced word')} a cousin, and it missed ${plural(s.missed, 'true cousin')}.`],
  ],
  view(s) {
    const [A, B] = s.valleys, w = m => s.rows.find(r => r.m === m), row = r => `<tr><td>${r.m}</td><td>${esc(r.a)}</td><td>${esc(r.b)}</td><td>${r.guess ? esc(r.guess) : '<span class="soft">no cousin</span>'}</td><td style="color:var(${r.guess === r.old ? '--cool' : r.guess && r.kept ? '--hot' : '--soft'});font-weight:600">${esc(r.old)}</td></tr>`, say = k => ['mother', 'give', 'child', 'bread'].map(m => w(m)[k]).join(' ');
    return `<p class="big">${s.exact} of ${s.judged} lost words came back letter for letter${s.judged > s.exact ? `, and the rest ${((s.off.guess * s.judged) / (s.judged - s.exact)).toFixed(1)} letters off` : ''}</p><h3>What became of “${esc(s.mine)}”</h3><ul>${s.valleys.map(v => `<li><b>${esc(v.name)} valley:</b> ${v.life.map(([c, w]) => c ? `${esc(w)} <span class="soft">(century ${c})</span>` : esc(w)).join(' → ')}${v.life.length === 1 ? ', untouched for a thousand years' : ''}</li>`).join('')}</ul><div data-quiz></div><h3>“Mother gives the child bread”</h3><ul><li><b>In the first language:</b> ${esc(say('old'))}</li><li><b>In the ${esc(A.name)} valley:</b> ${esc(say('a'))}</li><li><b>In the ${esc(B.name)} valley:</b> ${esc(say('b'))}</li></ul>
    <h3>What each valley did to its words</h3>${s.valleys.map(v => `<p><b>${esc(v.name)}:</b> ${v.laws.map(l => `in century ${l.c}, ${l.name}`).join('; ') || 'nothing changed'}.</p>`).join('')}
    <h3>The linguist’s work</h3><div class="wide"><table><tr><th></th><th>${esc(A.name)}</th><th>${esc(B.name)}</th><th>Rebuilt</th><th>Really</th></tr>${s.rows.slice(0, 16).map(row).join('')}</table></div><details><summary>The other ${s.rows.length - 16} words</summary><div class="wide"><table>${s.rows.slice(16).map(row).join('')}</table></div></details><p class="soft">Teal means rebuilt exactly. Red means close but wrong. Gray means one valley had swapped the word for a new one, or the linguist saw no link.</p>`;
  },  live(el, s) { // you against the linguist, on words you haven't seen
    const box = el.querySelector('[data-quiz]'), L = luck(s.mine + s.valleys[0].name), pool = L.shuffle(s.rows.filter(r => r.guess && r.kept && r.a !== r.b && r.m !== 'house')).slice(0, 5); let i = 0, you = 0, it = 0; if (pool.length < 3) return;
    const twist = w => { const k = L.int(w.length), c = w[k], o = [...(V.includes(c) ? V : 'ptkbdgfvlrsn')].filter(x => x !== c); return w.slice(0, k) + L.pick(o) + w.slice(k + 1); };
    const next = () => { if (i === pool.length) { box.innerHTML = `<h3>You ${you}, the linguist ${it}</h3><p>${you > it ? 'You have an ear for this.' : you === it ? 'A draw, against someone who has read all the notes.' : 'It cheats a little: it compared all 44 words first.'}</p>`; return; } const r = pool[i], opts = new Set([r.old]); if (r.guess !== r.old) opts.add(r.guess); while (opts.size < 4) opts.add(twist(r.old)); box.innerHTML = `<h3>Your turn: what was the old word for ${r.m}?</h3><p>In one valley they now say <b>${esc(r.a)}</b>, in the other <b>${esc(r.b)}</b>.</p>${L.shuffle([...opts]).map(o => `<button type="button">${esc(o)}</button>`).join('')}<p>${i ? `So far: you ${you}, the linguist ${it}.` : 'Five words, against the linguist.'}</p>`; box.querySelectorAll('button').forEach(b => b.onclick = () => { if (b.textContent === r.old) you++; if (r.guess === r.old) it++; i++; next(); box.insertAdjacentHTML('beforeend', `<p>${b.textContent === r.old ? 'Yes' : 'No'}: ${esc(r.m)} was <b>${esc(r.old)}</b>. The linguist said ${esc(r.guess)}.</p>`); }); }; next();
  },
};
