// The one machine that runs all 22. A workflow is a plain object:
//   id, name, line, why, where, group, color
//   ask    the fields it starts from, each with a value that already works
//   steps  [what it does, async (s, t) => { change s; return 'what it found' }]
//   check  s => [[true or false, 'the claim']]   looked at again after the steps, by another route where there is one
//   view   s => HTML          live (el, s, t) => makes the result playable        files s => things to save
// `s` is the run's paper trail and must survive JSON. Big throwaway things go in `t.tmp`.
import { luck } from './lib.mjs';

export class Waiting extends Error { constructor(q) { super('waiting for an answer'); this.question = q; } }

export async function run(flow, given = {}, opt = {}) {
  const input = Object.fromEntries(flow.ask.map(f => [f.id, given[f.id] ?? f.value]));
  for (const f of flow.ask) { const v = String(input[f.id]).trim(); if (!v && !f.optional) throw new Error(`Fill in “${f.label}” first.`); if (f.type === 'choice' && !f.options.includes(input[f.id])) throw new Error(`“${v.slice(0, 40)}” isn’t one of the choices for “${f.label}”. They are: ${f.options.join(', ')}.`); }
  const turn = opt.turn || 1, seed = [flow.id, turn, ...Object.values(input)].join('|');
  const short = Object.fromEntries(Object.entries(input).map(([k, v]) => [k, flow.ask.find(f => f.id === k)?.secret && String(v) ? '(kept off the record)' : String(v).length > 4000 ? String(v).slice(0, 600) + ' …' : v]));
  const s = { input }, record = { id: flow.id, input: short, turn, steps: [], checks: [], ok: false };
  let last = Date.now();
  const t = {
    luck: luck(seed), tmp: {}, node: opt.node || null,
    say: m => opt.onSay?.(m),
    // Hand the screen back now and then, so a phone never freezes.
    breathe: async () => { if (Date.now() - last > 40) { await new Promise(r => setTimeout(r, 0)); last = Date.now(); if (opt.stopped?.()) throw new Error('Stopped.'); } },
    ask: opt.ask || (async () => { throw new Error('This one needs Claude to answer, and Claude is not reachable from here.'); }),
  };
  for (const [name, work] of flow.steps) {
    opt.onStep?.(name); const began = Date.now();
    const found = await work(s, t);
    const step = { name, found: found || '', ms: Date.now() - began };
    record.steps.push(step); opt.onDone?.(step);
    await new Promise(r => setTimeout(r, 0));
  }
  s.input = short;
  record.checks = flow.check(s).map(([ok, claim]) => ({ ok: !!ok, claim }));
  record.ok = record.checks.every(c => c.ok);
  return { s, record };
}
