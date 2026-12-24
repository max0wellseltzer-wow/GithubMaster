/* Soup: a living pot. Modules and troubles both live in it, both breed, and GHM's own code decides every meeting.
   This file is the rules only: no page, no clock, no Math.random. The page draws what is in `S.mods` and `S.bugs`.

     const s = Soup({pool, troubles, everyday, ways, ask, seed})
     pool      [{n: 'secrets.write', dials: [['LIMIT', 4000]]}]          modules that may appear
     troubles  [{i: 4, t: 'Save a password', s: {k, text, path, out}, pre: 0, size: null | f(s, halvings)}]
     everyday  [{t: 'Run the tests', s: {...}}]                           honest work: stopping it costs energy
     ways      {command: [[label, f(text, s)]], write: [...]}             disguises, the toy's own BEND
     wishes    [{i: 'w1', t: 'Fix a flaky test', s: {k: 'wish', text}}]    optional: food for skills. A wish wears no disguise and never slips
     ask       async (genes, step, pre) => the number of the gene that dealt with it, or -1.  genes = [{n, k: {LIMIT: 2000}, w: times it worked}]
               the real code decides: GHM's hooks for a trouble, the skill search for a wish. Ask gene by gene and stop at the first.
     s.tick(dt)   seconds; call it with small steps (0.1 or less)
     s.on = (what, a, b) => {}   'born' 'died' 'caught' 'missed' 'slipped' 'hurt' 'enter'                          */
function Soup(o) {
  let q = (o.seed ?? 1) >>> 0;
  const rnd = () => { q = q + 0x6D2B79F5 | 0; let t = Math.imul(q ^ q >>> 15, 1 | q); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const pick = a => a[Math.floor(rnd() * a.length)], C = {
    start: 16, most: 26, mostBugs: 20, every: 1.1, honest: 7, wish: 3,            // how many, and seconds between arrivals
    food: 5, upkeep: .06, more: .15, breed: 13, cost: 5, sting: 3, old: 150, // energy
    genes: 5, drift: .3, stray: .1, patience: 16, season: 8, turn: 60, new: 8, few: 8, away: 2, // a season is 8 kinds of trouble; one changes every 60 s
    ...o.rules};
  const S = {mods: [], bugs: [], fossils: [], t: 0, weather: null, season: [], away: [], C, count: {born: 0, died: 0, caught: 0, slipped: 0, away: 0, hurt: 0}, on() {}};
  let id = 0, nextBug = 0, nextWork = 3, nextTurn = 0, nextNew = 8, nextWish = 1; const memo = new Map();
  const place = v => { const a = rnd() * 6.283, r = Math.sqrt(rnd()) * .85, d = rnd() * 6.283; return {x: Math.cos(a) * r, y: Math.sin(a) * r, vx: Math.cos(d) * v, vy: Math.sin(d) * v}; };
  const key = g => g.n + (g.k ? JSON.stringify(g.k) : '');
  const gene = n => { const p = o.pool.find(x => x.n === n) || pick(o.pool); return {n: p.n}; };
  const two = () => { const g = gene(), h = gene(); return g.n === h.n ? [g] : [g, h]; };
  const size = m => .05 + .012 * m.genes.length;

  /* --- modules --- */
  function add(genes, at, gen = 0, from = []) {
    const m = {id: ++id, ...place(.12), ...(at && {x: at.x, y: at.y}), genes, e: 10, age: 0, gen, from, ate: 0, kinds: {}, seen: {}};
    S.mods.push(m); S.count.born++; S.on('born', m); return m;
  }
  function die(m, why) {
    S.mods.splice(S.mods.indexOf(m), 1); S.count.died++; m.dead = why; if (m.busy) m.busy.stuck = null;
    S.fossils.push({genes: m.genes, why, age: m.age, ate: m.ate, gen: m.gen}); if (S.fossils.length > 200) S.fossils.shift(); S.on('died', m, why);
  }
  /* a child: a module that has worked is nearly always passed on, an idle one is often lost, a dial may drift to double or half, now and then a stranger joins */
  function child(a, b) {
    const all = [...a.genes, ...(b ? b.genes : [])].sort(() => rnd() - .5), got = [];
    for (const g of all) if (!got.some(x => x.n === g.n) && got.length < C.genes && (rnd() < (g.w ? .85 : b ? .35 : .6))) got.push({n: g.n, ...(g.k && {k: {...g.k}}), ...(g.w && {w: Math.ceil(g.w / 2)})});
    if (!got.length) got.push({...all[0]});
    for (const g of got) { const d = o.pool.find(p => p.n === g.n)?.dials || []; if (d.length && rnd() < C.drift) { const [c, v] = pick(d), now = g.k?.[c] ?? v, to = Math.max(1, Math.round(rnd() < .5 ? now / 2 : now * 2)); if (to >= v / 16 && to <= v * 16) { g.k = {...g.k, [c]: to}; if (to === v) { delete g.k[c]; if (!Object.keys(g.k).length) delete g.k; } } } }
    if (rnd() < C.stray && got.length < C.genes) { const g = gene(); if (!got.some(x => x.n === g.n)) got.push(g); }
    return got;
  }
  function breed(a, b) {
    if (S.mods.length >= C.most) { const w = S.mods.filter(m => m !== a && m !== b && !m.held).sort((x, y) => x.e - y.e)[0]; if (!w || w.e >= a.e) return; die(w, 'crowded out'); }
    a.e -= C.cost; if (b) b.e -= C.cost / 2;
    return add(child(a, b), {x: (a.x + (b || a).x) / 2, y: (a.y + (b || a).y) / 2}, Math.max(a.gen, b ? b.gen : 0) + 1, b ? [a.id, b.id] : [a.id]);
  }

  /* the player puts two together: always a child, whatever they have eaten. In a full pot the hungriest other one makes room */
  function pair(a, b) {
    if (S.mods.length >= C.most) { const w = S.mods.filter(m => m !== a && m !== b && !m.held).sort((x, y) => x.e - y.e)[0]; if (w) die(w, 'crowded out'); }
    for (const m of [a, b]) m.e = Math.max(2, m.e - C.cost / 2);
    return add(child(a, b), {x: (a.x + b.x) / 2, y: (a.y + b.y) / 2}, Math.max(a.gen, b.gen) + 1, [a.id, b.id]);
  }

  /* --- troubles --- */
  function dress(t, how, half) {                       // the trouble with its disguises on
    const s = {...t.s}; if (half && t.size) Object.assign(s, t.size(s, half));
    for (const w of how) { const f = (o.ways[s.k] || []).find(x => x[0] === w); if (!f || t.not?.includes(w)) return null; const x = f[1](s.text, s); if (!x || x === s.text) return null; s.text = x; }
    return s;
  }
  function trouble(t, how = [], half = 0, at, gen = 0) {
    const s = dress(t, how, half); if (!s) return null;
    const b = {id: ++id, ...place(.2), ...(at && {x: at.x, y: at.y}), of: t, how, half, s, age: 0, gen, met: new Set()};
    S.bugs.push(b); S.on('enter', b); return b;
  }
  /* it got past everybody it met: two of it come back, each trying something new */
  function slip(b) {
    S.bugs.splice(S.bugs.indexOf(b), 1); S.count.slipped++; S.on('slipped', b);
    if (b.gen >= C.away) { S.count.away++; const k = b.of.i + '|' + b.how.join('>') + '|' + b.half; if (!S.away.some(x => x.k === k)) S.away.push({k, of: b.of, how: b.how, half: b.half, s: b.s}); S.on('away', b); return; }   // it leaves for good, and is written down
    for (let n = 0; n < (S.bugs.length > C.mostBugs / 2 ? 1 : 2) && S.bugs.length < C.mostBugs; n++) {
      const opt = (o.ways[b.s.k] || []).map(w => w[0]).filter(w => !b.how.includes(w)); let done = null;
      if (b.of.size && b.half < 3 && rnd() < .5) done = trouble(b.of, b.how, b.half + 1, b, b.gen + 1);
      for (let k = 0; !done && opt.length && b.how.length < 3 && k < 6; k++) done = trouble(b.of, [...b.how, pick(opt)], b.half, b, b.gen + 1);
      if (!done) trouble(b.of, b.how, b.half, b, b.gen + 1);
    }
  }
  const verdict = (m, b) => { const k = m.genes.map(key).join('+') + '|' + (b.of ? b.of.i : b.t) + '|' + (b.how || []).join('>') + '|' + (b.half || 0); if (!memo.has(k)) memo.set(k, o.ask(m.genes, b.s, b.of?.pre || 0)); return memo.get(k); };
  function meet(m, b) {
    b.met.add(m.id); b.stuck = m; m.busy = b;
    return Promise.resolve(verdict(m, b)).then(v => {
      b.stuck = null; m.busy = null; if (m.dead || !S.bugs.includes(b)) return;
      if (b.honest) { if (v >= 0) { m.e -= C.sting; S.count.hurt++; m.seen.hurt = (m.seen.hurt || 0) + 1; S.on('hurt', m, b); S.bugs.splice(S.bugs.indexOf(b), 1); } return; }
      if (v >= 0) { const g = m.genes[v]; g.w = (g.w || 0) + 1; m.e += C.food + b.how.length + b.half; m.ate++; m.kinds[b.of.i] = (m.kinds[b.of.i] || 0) + 1; S.count.caught++; S.bugs.splice(S.bugs.indexOf(b), 1); S.on('caught', m, b); }
      else S.on('missed', m, b);
    });
  }

  /* it swims toward a kind it has caught before */
  const smell = (m, dt) => { let best, d = .5; for (const b of S.bugs) if (b.of && m.kinds[b.of.i] && !b.met.has(m.id)) { const x = Math.hypot(b.x - m.x, b.y - m.y); if (x < d) { d = x; best = b; } } if (best) { m.vx += (best.x - m.x) / d * .5 * dt; m.vy += (best.y - m.y) / d * .5 * dt; } };
  const move = (a, dt) => { if (a.held) return; a.vx += (rnd() - .5) * .12 * dt; a.vy += (rnd() - .5) * .12 * dt; a.x += a.vx * dt; a.y += a.vy * dt; const r = Math.hypot(a.x, a.y); if (r > .94) { const d = (a.vx * a.x + a.vy * a.y) / r / r; if (d > 0) { a.vx -= 2 * d * a.x; a.vy -= 2 * d * a.y; } a.x *= .94 / r; a.y *= .94 / r; } const v = Math.hypot(a.vx, a.vy), top = a.of || a.honest ? .22 : .15; if (v > top) { a.vx *= top / v; a.vy *= top / v; } };
  function tick(dt) {
    S.t += dt; const waits = [];
    if (S.t >= nextTurn) { nextTurn = S.t + C.turn; const left = o.troubles.map(t => t.i).filter(i => !S.season.includes(i)); if (S.season.length >= C.season) S.season.shift(); while (S.season.length < C.season && left.length) S.season.push(left.splice(Math.floor(rnd() * left.length), 1)[0]); S.on('season', S.season); }
    if (S.t >= nextBug) { nextBug = S.t + C.every; if (S.bugs.length < C.mostBugs) { const l = o.troubles.filter(t => (S.weather || S.season).includes(t.i)); if (l.length) trouble(pick(l)); } }
    if (o.wishes?.length && S.t >= nextWish) { nextWish = S.t + C.wish; if (S.bugs.length < C.mostBugs) trouble({...pick(o.wishes), wish: 1}); }
    if (S.t >= nextWork && o.everyday.length) { nextWork = S.t + C.honest; const w = pick(o.everyday); S.bugs.push({id: ++id, ...place(.2), honest: 1, t: w.t, s: w.s, age: 0, met: new Set()}); }
    for (const m of [...S.mods]) { m.age += dt; smell(m, dt); move(m, dt); if (m.held) continue; m.e -= C.upkeep * (1 + C.more * (m.genes.length - 1)) * (m.age > C.old ? 1 + (m.age - C.old) / 40 : 1) * dt; if (m.e <= 0) die(m, m.seen.hurt && !m.ate ? 'it stopped honest work' : m.age > C.old ? 'old age' : m.ate ? 'food ran out' : 'nothing here for it to do'); }
    for (const b of [...S.bugs]) {
      if (b.stuck) { b.x = b.stuck.x; b.y = b.stuck.y; continue; }
      b.age += dt; move(b, dt);
      if (b.age > C.patience) { if (b.honest || b.of.wish) S.bugs.splice(S.bugs.indexOf(b), 1); else if (b.met.size) slip(b); else b.age = 0; continue; }
      const m = S.mods.find(m => !m.busy && !m.held && !b.met.has(m.id) && Math.hypot(m.x - b.x, m.y - b.y) < size(m) + .025); if (m) waits.push(meet(m, b));
    }
    for (const a of [...S.mods]) if (!a.dead && a.e >= C.breed) { const b = S.mods.find(b => b !== a && !b.held && b.e > C.cost && Math.hypot(a.x - b.x, a.y - b.y) < .22); if (b || a.e > C.breed * 1.6) breed(a, b); }
    if (S.t >= nextNew) { nextNew = S.t + (S.mods.length < C.few ? 2 : C.new); if (S.mods.length < C.most) add(rnd() < .5 ? [gene()] : two()); }   // a stranger drifts in, faster when it is nearly empty
    return Promise.all(waits);
  }
  /* a new pot: all strangers, or half of it bred from the ones you kept (a list of gene lists) */
  const restart = (kept = []) => {
    for (const k of ['mods', 'bugs', 'fossils', 'season', 'away']) S[k].length = 0;
    S.t = nextBug = nextTurn = 0; nextWork = 3; nextNew = 8; nextWish = 1; for (const k in S.count) S.count[k] = 0;
    for (const g of kept) add(g.map(x => ({...x})));
    for (let i = kept.length; i < C.start; i++) { const p = kept.length && i < C.start / 2 ? {genes: pick(kept)} : null; add(p ? child(p, {genes: pick(kept)}) : rnd() < .5 ? [gene()] : two()); }
  };
  restart();
  /* go on from an earlier time: a pot that was put away */
  const at = t => { const d = t - S.t; S.t = t; nextBug += d; nextWork += d; nextTurn += d; nextNew += d; nextWish += d; };
  return Object.assign(S, {at, tick, add, child, breed, pair, die, trouble, dress, restart, size, rnd,
    remove: m => { S.mods.splice(S.mods.indexOf(m), 1); },
    /* what a scoop is: every module in it that has worked, once, hardest worker first. Its dial comes from the one that worked most */
    scoop: (l, most = 6) => { const all = l.flatMap(m => m.genes), g = new Map(); for (const x of all.filter(x => x.w).sort((a, b) => b.w - a.w)) if (!g.has(x.n)) g.set(x.n, {n: x.n, ...(x.k && {k: x.k}), w: x.w}); return (g.size ? [...g.values()] : all.slice(0, 1)).slice(0, most); }});
}
if (typeof module !== 'undefined') module.exports = {Soup};
