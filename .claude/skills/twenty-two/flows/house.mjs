import { esc, plural, range } from '../lib.mjs';
// Seven rooms on a small plan. A step through one door takes one quarter hour.
const ROOMS = [['Parlor', 0, 0, 1, 1], ['Study', 1, 0, 1, 1], ['Library', 2, 0, 1, 1], ['Kitchen', 0, 1, 1, 1], ['Hall', 1, 1, 1, 2], ['Garden', 2, 1, 1, 1], ['Cellar', 0, 2, 1, 1], ['Music room', 2, 2, 1, 1]];
const TOUCH = [[0, 1], [1, 2], [0, 3], [1, 4], [2, 5], [3, 4], [4, 5], [3, 6], [6, 4], [4, 7], [5, 7]];
const NAMES = 'Ada Bruno Clem Dot Ezra Flora Gus Hattie Ines Jonah Kit Lena Milo Nell Otis Pearl Quill Rosa Silas Thea'.split(' '), T = 8;
const clock = t => `${8 + Math.floor(t / 4)}:${['00', '15', '30', '45'][t % 4]}`, the = r => ROOMS[r][0] === 'Garden' || ROOMS[r][0] ? `the ${ROOMS[r][0].toLowerCase()}` : '';
// Could this person have walked a path that fits every fact? Returns the rooms they may be in at each moment, or null.
export function could(who, facts, near, start = null) {
  let now = new Set(range(ROOMS.length)); const all = [];
  for (let t = 0; t < T; t++) { if (t) { const n = new Set(); now.forEach(r => { n.add(r); near[r].forEach(q => n.add(q)); }); now = n; } for (const f of facts) if (f.t === t) { if (f.who === who && f.at) now = new Set([...now].filter(r => r === f.r)); if ((f.who === who && !f.at) || (f.alone && f.alone !== who && f.by !== who)) now.delete(f.r); } if (!now.size) return { fails: t, all }; all.push(new Set(now)); }
  return { fails: -1, all };
}
// If this person did it, everyone else is telling the truth, and nobody else was in that room at that moment.
export function stands(c, s) {
  const facts = [{ who: c, t: s.when, r: s.where, at: true }, { t: s.when, r: s.where, alone: c, by: c }]; for (const w of s.said) if (!(w.first && w.by === c)) facts.push(...w.facts); // only the answer about that one moment can be a lie
  for (const g of s.guests) { const r = could(g, facts, s.near); if (r.fails >= 0) return { ok: false, who: g, t: r.fails }; } return { ok: true };
}
export default {
  id: 'house', name: 'The house remembers', group: 'Play', color: '#6b3f86', where: 'Phone, PC, Claude Code',
  line: 'An evening really happens, room by room. Someone dies. You get just enough testimony to know who.',
  why: 'The crime is not written, it takes place. The puzzle is then cut down until every sentence left is one you need.',
  ask: [{ id: 'evening', label: 'Name the evening', value: 'The night before Christmas', max: 40 }],
  steps: [
    ['Build the house and send five guests wandering', async (s, t) => {
      const L = t.luck; for (;;) { const doors = TOUCH.filter(() => L() < 0.74), near = ROOMS.map((_, r) => doors.filter(d => d.includes(r)).map(d => d[0] === r ? d[1] : d[0])), seen = new Set([4]), q = [4]; for (const r of q) for (const n of near[r]) if (!seen.has(n)) { seen.add(n); q.push(n); } if (seen.size === ROOMS.length && doors.length >= 7) { s.doors = doors; s.near = near; break; } }
      s.guests = L.shuffle(NAMES).slice(0, 5).sort(); s.host = L.pick(NAMES.filter(n => !s.guests.includes(n)));
      const fair = []; let tries = 0; for (; tries < 20000 && fair.length < 60; tries++) { // evenings go by until one has a moment when a guest is alone with the host
        await t.breathe(); const walk = Object.fromEntries([...s.guests, s.host].map(g => { let r = L.int(ROOMS.length); return [g, range(T).map(k => { if (k && L() < 0.62) r = L.pick(s.near[r]); return r; })]; }));
        const spots = []; for (let k = 3; k < T - 1; k++) { const r = walk[s.host][k], w = s.guests.filter(g => walk[g][k] === r); if (w.length === 1) spots.push([k, r, w[0]]); } if (!spots.length) continue;
        const [when, where, killer] = L.pick(spots); Object.assign(s, { walk, when, where, killer }); if (build(s, L)) { const more = s.said.slice(5); s.cases = s.guests.map(g => ({ g, ...stands(g, s) })); const why = s.cases.filter(c => !c.ok).map(c => because(s, c)); fair.push({ v: puzzling(s, more, why), got: JSON.stringify({ walk, when, where, killer, claims: s.claims, said: s.said, asked: s.asked }) }); } }
      if (!fair.length) throw new Error('No evening made a fair puzzle in this house. Roll again.');
      Object.assign(s, JSON.parse(fair.sort((a, b) => b.v - a.v)[0].got)); delete s.cases; s.evenings = tries; return `${plural(s.guests.length, 'guest')}, ${plural(s.doors.length, 'door')}, ${fair.length} fair puzzles in ${s.evenings.toLocaleString('en-US')} evenings, and this is the one that takes the most thinking`;
    }],
    ['Find the moment nobody saw', async s => `${s.host} was found in ${the(s.where)}, and the broken watch says ${clock(s.when)}`],
    ['Ask everyone, and let one of them lie', async s => `${plural(s.asked, 'thing')} said in all, one of them a lie`],
    ['Cut every sighting you can do without', async s => `${plural(s.said.length - 5, 'sighting')} left`],
    ['Give the case to a solver that tries all five', async s => { s.cases = s.guests.map(g => ({ g, ...stands(g, s) })); s.cases.forEach(c => { if (!c.ok) c.why = because(s, c); }); return `${s.cases.filter(c => c.ok).map(c => c.g).join(' and ')} is the only one who fits`; }],
  ],
  check: s => [
    [s.cases.filter(c => c.ok).length === 1 && s.cases.find(c => c.ok).g === s.killer, 'Exactly one guest can have done it, and it is the one who did.'],
    [s.said.every((w, i) => w.first || s.guests.filter(g => stands(g, { ...s, said: s.said.filter((_, j) => j !== i) }).ok).length > 1), 'Take away any one of the sightings and it can no longer be solved.'],
    [s.said.every(w => w.lie || w.facts.every(f => f.alone ? s.guests.every(g => g === f.by || s.walk[g][f.t] !== f.r) : (s.walk[f.who][f.t] === f.r) === !!f.at)), 'Everything said is what really happened, apart from the one lie.'],
  ],
  view(s) {
    const K = 170, G = 14, box = ([n, x, y, w, h], i) => `<rect x="${x * K + 6}" y="${y * 120 + 6}" width="${w * K - 12}" height="${h * 120 - 12}" rx="6" fill="${i === s.where ? 'var(--hot)' : 'var(--pink)'}"/><text x="${x * K + 18}" y="${y * 120 + 32}" font-size="18" font-weight="700" style="fill:${i === s.where ? '#fff' : 'var(--ink)'}">${n}</text>`;
    const mid = r => { const [, x, y, w, h] = ROOMS[r]; return [(x + w / 2) * K, (y + h / 2) * 120]; }, door = ([a, b]) => { const A = ROOMS[a], B = ROOMS[b], side = A[2] < B[2] + B[4] && B[2] < A[2] + A[4] && A[1] !== B[1], x = side ? Math.max(A[1], B[1]) * K : mid(a)[0], y = side ? (Math.max(A[2], B[2]) + 0.6) * 120 : Math.max(A[2], B[2]) * 120; return `<rect x="${x - (side ? 9 : 20)}" y="${y - (side ? 20 : 9)}" width="${side ? 18 : 40}" height="${side ? 40 : 18}" fill="var(--gold)"/>`; };
    return `<p class="big">${esc(s.input.evening)}</p><p>${esc(s.host)} was found dead in ${the(s.where)}. Their watch had stopped at ${clock(s.when)}. Whoever did it was alone with them at that moment, and lies about where they were then. Everything else anyone says is true. In a quarter of an hour you can go through one door, no more.</p><svg viewBox="0 0 510 360" role="img" aria-label="Plan of the house">${ROOMS.map(box).join('')}${s.doors.map(door).join('')}<g data-people></g></svg><h3>Where were you at ${clock(s.when)}?</h3><ul>${s.claims.map(w => `<li><b>${esc(w.by)}:</b> “In ${the(w.r)}.”</li>`).join('')}</ul><h3>And the rest of the evening?</h3><ul>${s.said.filter(w => !w.first).map(w => `<li><b>${esc(w.by)}:</b> “${esc(w.words)}”</li>`).join('')}</ul><h3>Who was it?</h3><div data-guess></div><details><summary>See who, and why</summary><p><b>It was ${esc(s.killer)}.</b></p><ul>${s.cases.filter(c => !c.ok).map(c => `<li><b>Not ${esc(c.g)}:</b> ${esc(c.why)}</li>`).join('')}</ul><h3>What really happened</h3><div class="wide"><table><tr><th></th>${range(T).map(t => `<th>${clock(t)}</th>`).join('')}</tr>${[...s.guests, s.host].map(g => `<tr><td><b>${esc(g)}</b></td>${s.walk[g].map((r, t) => `<td style="${t === s.when && r === s.where ? 'color:var(--hot);font-weight:700' : ''}">${g === s.host && t > s.when ? '' : ROOMS[r][0]}</td>`).join('')}</tr>`).join('')}</table></div></details>`;
  },
  live(el, s) {
    const box = el.querySelector('[data-guess]'); box.innerHTML = s.guests.map(g => `<button type="button">${esc(g)}</button>`).join('') + '<p></p>'; const p = box.querySelector('p');
    box.querySelectorAll('button').forEach(b => b.onclick = () => { const c = s.cases.find(x => x.g === b.textContent); box.querySelectorAll('button').forEach(x => x.classList.toggle('on', x === b)); if (c.ok) { p.textContent = `Yes. It was ${c.g}.`; el.querySelector('details').open = true; } else p.textContent = `It can’t have been ${c.g}. Look at who saw them, and count the doors.`; });
  },
};
// How much thinking does this one take? More for reasons that need two facts, a longer reach in time, or different moments.
function puzzling(s, more, why) { return why.filter(w => /every way|been/.test(w)).length * 3 + why.filter(w => /only [2-9] quarter/.test(w)).length * 2 + new Set(more.map(w => w.t)).size + more.length * 0.7 + new Set(more.map(w => w.by)).size * 0.5 + (more.some(w => w.by === s.killer) ? 6 : s.guests.filter(g => !more.some(w => w.by === g)).length < 2 ? -8 : 0); } // a silent killer is a giveaway
const far = (s, a) => { const d = { [a]: 0 }, q = [a]; for (const r of q) for (const n of s.near[r]) if (!(n in d)) { d[n] = d[r] + 1; q.push(n); } return d; };
function build(s, L) {
  const at = (g, t) => s.walk[g][t], all = [];
  // First everyone says where they were at the moment itself. The killer lies, but picks a room that nobody can catch out alone.
  const claims = s.guests.map(g => ({ by: g, t: s.when, first: true, r: at(g, s.when), facts: [{ who: g, t: s.when, r: at(g, s.when), at: true, by: g }] })), mine = claims.find(c => c.by === s.killer);
  const free = range(ROOMS.length).filter(r => r !== s.where && !s.guests.some(g => at(g, s.when) === r)); if (!free.length) return false; mine.r = L.pick(free); mine.lie = true; mine.facts[0].r = mine.r;
  for (const g of s.guests) for (let t = 1; t < T; t++) {
    if (t === s.when || (g === s.killer && Math.abs(t - s.when) < 2)) continue; const r = at(g, t); if (t > s.when && r === s.where) continue; const others = s.guests.filter(o => o !== g && at(o, t) === r);
    if (others.length) all.push({ by: g, t, words: `At ${clock(t)} I was in ${the(r)}, and ${others.join(' and ')} ${others.length > 1 ? 'were' : 'was'} there too.`, facts: [{ who: g, t, r, at: true, by: g }, ...others.map(o => ({ who: o, t, r, at: true, by: g }))] });
    else all.push({ by: g, t, words: `At ${clock(t)} I was in ${the(r)}. ${s.walk[s.host][t] === r && t <= s.when ? `Only ${s.host} was there` : 'Nobody else was'}.`, facts: [{ who: g, t, r, at: true, by: g }, { t, r, alone: g, by: g }] });
  }
  s.asked = all.length + 5; const only = said => { const c = s.guests.map(g => ({ g, ...stands(g, { ...s, said: [...claims, ...said] }) })); return c.filter(x => x.ok).length === 1 && c.find(x => x.ok).g === s.killer ? c : null; };
  const c0 = only(all); if (!c0 || c0.some(c => !c.ok && c.who === s.killer)) return false; // the lie must not give itself away
  let keep = L.shuffle(all).sort((a, b) => b.facts.length - a.facts.length); for (const w of [...keep]) { const less = keep.filter(x => x !== w); if (only(less)) keep = less; }
  const end = only(keep), own = end.filter(c => !c.ok && c.who === c.g).length; if (own < 3 || keep.length < 4 || keep.length > 9 || new Set(keep.map(w => w.by)).size < 3) return false;
  s.claims = claims; s.said = [...claims, ...keep.sort((a, b) => a.t - b.t || (a.by < b.by ? -1 : 1))]; return true;
}
function because(s, c) { // the plainest reason this guest can't have done it
  const seen = s.said.filter(w => !(w.first && w.by === c.g)).flatMap(w => w.facts.filter(f => f.who === c.g && f.at).map(f => ({ ...f, by: w.by }))), d = far(s, s.where), hit = seen.map(f => ({ ...f, need: d[f.r], have: Math.abs(f.t - s.when) })).filter(f => f.need > f.have).sort((a, b) => a.have - b.have)[0];
  if (hit) return `${hit.by === c.g ? 'they were' : `${hit.by} saw them`} in ${the(hit.r)} at ${clock(hit.t)}, and that is ${plural(hit.need, 'door')} from ${the(s.where)}, with only ${plural(hit.have, 'quarter hour')} to do it in.`;
  if (c.who === c.g) return `every way to ${the(s.where)} in time leads through a room that someone says was empty.`; return `then ${c.who} would have been somewhere they can’t have been at ${clock(c.t)}.`;
}
