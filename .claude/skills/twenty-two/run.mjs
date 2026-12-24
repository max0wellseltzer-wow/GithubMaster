#!/usr/bin/env node
// Run any of the 22 on a computer:   node run.mjs            shows the list
//   node run.mjs round "Ada Lovelace"                         the first field, plainly
//   node run.mjs seven --dishes=@dinner.txt --serve=19:00     any field by name; @file reads a file or a folder
//   --turn=2 rolls again with the same words     --out=folder puts the result somewhere else (otherwise a temp folder)
//   --print writes no files and prints the result as text
//   node run.mjs seven --help                                 its fields, each with the example it starts from
import { readFileSync, writeFileSync, mkdirSync, existsSync, statSync, readdirSync } from 'node:fs';
import { execFileSync, spawn } from 'node:child_process';
import { join, resolve } from 'node:path';
import { tmpdir } from 'node:os';
import { FLOWS } from './flows/index.mjs';
import { run, Waiting } from './engine.mjs';
import { hash } from './lib.mjs';
import { page, words } from './page/result.mjs';

const args = process.argv.slice(2), id = args.shift();
const flow = FLOWS.find(f => f.id === id);
if (!flow) {
  console.log((id ? `There is no workflow called "${id}".\n` : '') + '\nnode run.mjs <name> [what to start from]\n');
  for (const f of FLOWS) console.log(`  ${f.id.padEnd(10)} ${f.name}\n             ${f.line}`);
  process.exit(id ? 1 : 0);
}
if (args.some(a => /^(--help|-h)$/.test(a))) {
  console.log(`\n${flow.name}\n${flow.line}\nRuns on: ${flow.where}\n`);
  for (const f of flow.ask) console.log(`  --${f.id}=   ${f.label}${f.type === 'choice' ? ` (${f.options.join(' | ')})` : ''}${f.optional ? ' (can stay empty)' : ''}\n      starts as: ${String(f.value).replace(/\n/g, '\n                 ') || '(empty)'}`);
  process.exit(0);
}
const readAt = p => {
  if (!statSync(p).isDirectory()) return readFileSync(p, 'utf8');
  const out = []; const walk = d => { for (const e of readdirSync(d, { withFileTypes: true })) { if (e.name === '.git' || e.name === 'node_modules' || e.isSymbolicLink()) continue; const q = join(d, e.name); if (e.isDirectory()) walk(q); else if (/\.(md|txt)$/i.test(e.name)) out.push(readFileSync(q, 'utf8')); } };
  walk(p); return out.join('\n\n');
};
const given = {}; let turn = 1, out = null, print = false;
for (const a of args) {
  const m = a.match(/^--([\w-]+)=([\s\S]*)$/), val = v => v.startsWith('@') ? readAt(v.slice(1)) : v;
  if (a === '--print') print = true;
  else if (m?.[1] === 'turn') turn = Number(m[2]) || 1;
  else if (m?.[1] === 'out') out = m[2];
  else if (m) { if (!flow.ask.some(f => f.id === m[1])) { console.error(`${flow.id} has no field "${m[1]}". It has: ${flow.ask.map(f => f.id).join(', ')}`); process.exit(1); } given[m[1]] = val(m[2]); }
  else if (/^--[a-z]+$/.test(a)) { console.error(`Write ${a}=value, with no space. ${flow.id} has: ${flow.ask.map(f => f.id).join(', ')}, and turn and out.`); process.exit(1); }
  else { const f = flow.ask.find(f => !(f.id in given)); if (f) given[f.id] = val(a); }
}
// One folder per input, so a rerun finds its answers again. Where there is a secret, the folder's name must not come from it.
out = resolve(out || join(tmpdir(), 'twenty-two', `${flow.id}-${flow.ask.some(f => f.secret) ? Date.now().toString(36) : hash(JSON.stringify([turn, given])).toString(16)}`)); if (!print) mkdirSync(out, { recursive: true });
// Questions for Claude go through files, so any Claude Code session can answer them with fresh helpers and carry on.
const asks = join(out, 'questions');
const ask = async (who, prompt) => {
  if (print) throw new Error(`${flow.id} keeps its questions in files, so run it without --print.`);
  mkdirSync(asks, { recursive: true });
  const key = `${who}-${hash(prompt).toString(16)}`, a = join(asks, key + '.answer.txt');
  if (existsSync(a)) return readFileSync(a, 'utf8').trim();
  if (process.env.TT_ASK) return new Promise((ok, no) => { const c = spawn(process.env.TT_ASK, { shell: true, stdio: ['pipe', 'pipe', 'inherit'] }); let o = ''; c.stdout.on('data', d => o += d); c.on('error', no); c.on('close', n => { if (n || !o.trim()) return no(new Error('The command in TT_ASK gave no answer.')); writeFileSync(a, o); ok(o.trim()); }); c.stdin.end(prompt); });
  writeFileSync(join(asks, key + '.question.txt'), prompt);
  throw new Waiting(join(asks, key));
};
const node = { git: (repo, ...a) => execFileSync('git', ['-C', repo, ...a], { maxBuffer: 2 ** 31 - 1, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] }), spawn, exists: existsSync };
console.log(`\n${flow.name}\n`);
try {
  const { s, record } = await run(flow, given, { turn, ask, node, onDone: st => console.log(`  done  ${st.name}\n        ${st.found}`) });
  for (const c of record.checks) console.log(`  ${c.ok ? 'true ' : 'FALSE'} ${c.claim}`);
  if (print) { console.log(`\n${words(flow, s)}\n${record.ok ? 'It holds up.' : 'A check came out false. Do not trust this one.'}`); process.exit(record.ok ? 0 : 2); }
  writeFileSync(join(out, 'run.json'), JSON.stringify({ record, s }));
  writeFileSync(join(out, 'result.html'), page(flow, s, record));
  writeFileSync(join(out, 'result.txt'), words(flow, s));
  const files = flow.files?.(s) || []; for (const f of files) writeFileSync(join(out, f.name), f.data);
  console.log(`\n${record.ok ? 'It holds up.' : 'It finished, but a check came out false. Do not trust this one.'}\n  picture and play: ${join(out, 'result.html')}\n  in plain words:   ${join(out, 'result.txt')}${files.map(f => `\n  to keep:          ${join(out, f.name)}`).join('')}\n`);
  process.exit(record.ok ? 0 : 2);
} catch (e) {
  if (e instanceof Waiting) { console.log(`\n  waiting  Give ${e.question}.question.txt to a fresh Claude that sees nothing else.\n           Save its whole answer as ${e.question}.answer.txt, then run the same command again.\n`); process.exit(3); }
  console.error(`\nIt stopped: ${e.message}\n`); process.exit(1);
}
