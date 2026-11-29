import { atom, read, update } from 'claude-code'
import { k } from './cap'

// Token savers in software: nothing is added to Claude's prompt, and a call they let through costs nothing.
// 1. A Read of lines already in this chat, from a file that has not changed, is not sent again.
// 2. A Grep, Glob or shell command runs as usual; if its output is identical to the same call's last output, Claude
//    isn't sent it again. Running it is free and proves it, so nothing can go stale and no command needs judging.
// 3. A tool error too long to be useful reaches Claude clipped, with the whole of it in a file.
// 4. Every saving is counted, net of the ones Claude had to ask for after all. 🧾 turns 1-3 off, and they turn
//    themselves off for the chat when too many stops prove wrong.
// 5. Max's git rules, enforced here rather than remembered.
// Asking again with the same call always gets the real result, so a wrong guess costs one step and never hides anything.

const OUT_DIR = 'C:/Users/Max/.claude/mods-data/max-buttons/out'
// Below this a stub saves too little to risk the extra step a wrong one costs.
const WORTH_CHARS = 1200
const ERROR_CHARS = 3000
const TOO_MANY = 3000
const ERROR_SLOTS = 10
// Too few stops to judge below TRIAL; past it, one in three coming back means the memo costs more than it saves.
const TRIAL = 12
const WRONG_SHARE = 3
const CALL_ARGS = ['command', 'pattern', 'path', 'glob', 'type', 'output_mode', '-i', '-n', '-o', '-A', '-B', '-C', 'context', 'multiline', 'head_limit', 'offset']
const FORCE_PUSH = /(?:^|[;&|\n]\s*)git\s+(?:-\S+\s+\S+\s+)*push\b[^;&|\n]*(?:\s--force(?:-with-lease|-if-includes)?\b|\s-[a-zA-Z]*f\b|\s\+\S)/
const ADD_ALL = /(?:^|[;&|\n]\s*)git\s+add\s+(?:[^;&|\n]*\s)?(?:-A|--all)(?=\s|$|[;&|])/
// A folder change means a submodule or other repo may be the target; only the root is ruled out.
const MOVED = /\b(?:cd|Set-Location|pushd)\s|\bgit\s+-C\s/

const off = atom({ plugin: 'max-buttons', key: 'memoOff' } as const, false)
const savedNow = atom({ plugin: 'max-buttons', key: 'memoSaved' } as const, 0)

type Span = { from: number; to: number; chars: number }
type Totals = { stubs: number; saved: number; back: number; clamps: number; clamped: number }
// Plain variables: they describe what this chat's context holds, and a /clear or a compact drops them.
const reads = new Map<string, { stamp: string; spans: Span[] }>()
const outputs = new Map<string, string>()
const stubbed = new Map<string, number>()
let errorSlot = 0
let stops = 0
let wrong = 0

function forget(who?: string) {
  for (const map of [reads, outputs, stubbed] as Map<string, unknown>[]) {
    if (who === undefined) map.clear()
    else for (const key of map.keys()) if (key.startsWith(`${who}|`)) map.delete(key)
  }
}
const loop = (e: any) => e.agentId ?? 'main'
const folded = (path: unknown) => String(path).replace(/\\/g, '/').toLowerCase()
const spanOf = (e: any) => {
  const from = Math.max(1, Number(e.offset) || 1)
  return { from, to: from + (Number(e.limit) || 2000) }
}
// What actually came back. A size cut can return 48 lines of a 2000-line ask, and the memo then refused lines 49 on as already seen
// (2026-11-01, helpers lost 22 of 70 items). Read's numbered lines say how far it got; text with no line numbers keeps the ask.
export function spanGot(want: { from: number; to: number }, text: string) {
  const numbers = text.match(/^\s*\d+(?=\t|→)/gm)
  if (!numbers) return want
  const last = Number(numbers[numbers.length - 1])
  return last >= want.from && last + 1 < want.to ? { from: want.from, to: last + 1 } : want
}
// Outputs can be large and there can be thousands, so only a fingerprint is kept (cyrb53).
function print(text: string) {
  let a = 0xdeadbeef
  let b = 0x41c6ce57
  for (let i = 0; i < text.length; i++) {
    const c = text.charCodeAt(i)
    a = Math.imul(a ^ c, 2654435761)
    b = Math.imul(b ^ c, 1597334677)
  }
  a = Math.imul(a ^ (a >>> 16), 2246822507) ^ Math.imul(b ^ (b >>> 13), 3266489909)
  b = Math.imul(b ^ (b >>> 16), 2246822507) ^ Math.imul(a ^ (a >>> 13), 3266489909)
  return `${text.length}:${(b >>> 0).toString(36)}${(a >>> 0).toString(36)}`
}

// Parallel calls must not lose a count, and counting must never break a tool call.
let queue: Promise<unknown> = Promise.resolve()
function tally($: any, change: (t: Totals) => void) {
  queue = queue.then(async () => {
    try {
      const t: Totals = { stubs: 0, saved: 0, back: 0, clamps: 0, clamped: 0, ...((await $.store.get('memoTotals')) as Partial<Totals>) }
      change(t)
      await $.store.set('memoTotals', t)
    } catch { /* the call goes on */ }
  })
  return queue
}

// The first ask gets the stub. The same call again gets the real result, and takes back what the stub claimed to save.
async function stubOnce($: any, ask: string, chars: number, words: string): Promise<string | undefined> {
  const claimed = stubbed.get(ask)
  if (claimed !== undefined) {
    stubbed.delete(ask)
    wrong += 1
    await update($, savedNow, n => Math.max(0, n - claimed))
    await tally($, t => {
      t.back += 1
      t.saved -= claimed
    })
    if (stops >= TRIAL && wrong * WRONG_SHARE >= stops) {
      await update($, off, () => true)
      await $.ui.toast(`🧾 Memo off for this chat: Claude asked for ${wrong} of ${stops} stopped results after all`, { timeoutMs: 8000 })
    }
    return undefined
  }
  const tokens = Math.round(chars / 4)
  if (stubbed.size > TOO_MANY) stubbed.clear()
  stubbed.set(ask, tokens)
  stops += 1
  await update($, savedNow, n => n + tokens)
  await tally($, t => {
    t.stubs += 1
    t.saved += tokens
  })
  return `${words} If you no longer have it, repeat this exact call.`
}

async function clamp($: any, e: any, text: string) {
  const slot = errorSlot++ % ERROR_SLOTS
  const path = `${OUT_DIR}/error-${slot}.txt`
  // Safety: if the whole error can't be saved, Claude gets all of it rather than lose a line.
  try { await $.fs.write(path, text) } catch { return undefined }
  await update($, savedNow, n => n + Math.round(text.length / 4))
  await tally($, t => {
    t.clamps += 1
    t.clamped += Math.round(text.length / 4)
  })
  return { deny: `${e.tool} failed. ${text.slice(0, 2000)}\n[... ${text.length - 2800} characters clipped, whole error: ${path} ...]\n${text.slice(-800)}` }
}

function gitRule(e: any) {
  if (e.tool !== 'Bash' && e.tool !== 'PowerShell') return ''
  const cmd = String(e.command ?? '')
  if (FORCE_PUSH.test(cmd)) return 'force-push'
  return ADD_ALL.test(cmd) && !MOVED.test(cmd) ? 'git add -A at the root (add files by name)' : ''
}

// The engine takes one unmatched hook per event, so tools.tsx calls these three from its own.
export async function memoStart($: any) {
  forget()
  stops = 0
  wrong = 0
  const wasOff = Boolean(await $.store.get('memoOff').catch(() => false))
  await update($, off, () => wasOff)
  await update($, savedNow, () => 0)
}
export async function memoEnd($: any) {
  forget()
  await update($, savedNow, () => 0)
}
export async function memoCall($: any, e: any, next: any) {
  const rule = gitRule(e)
  if (rule) return { deny: `Blocked by the terminal: Max's rules say never ${rule}. If Max asked for this one, tell him it needs his own hands.` }
  const r: any = await next(e)
  const text = r?.isError ? r.text : undefined
  if (typeof text !== 'string' || text.length <= ERROR_CHARS) return r
  if ((await read($, off)) || String(e.command ?? '').includes('NOCAP')) return r
  return (await clamp($, e, text)) ?? r
}
// After the call ran: the refusal when its output is what this same call gave last time.
// `view`: how the output is being cut. Under another cut Claude saw other lines, so it counts as new.
// `shown`: how many characters Claude would have read, which is all this refusal can claim to save.
export async function memoRepeat($: any, e: any, text: string, view = '', shown = () => text.length) {
  if ((await read($, off)) || text.length < WORTH_CHARS) return undefined
  const key = `${loop(e)}|${e.tool}|${JSON.stringify(CALL_ARGS.map(a => e[a] ?? null))}`
  const mark = `${view}|${print(text)}`
  const same = outputs.get(key) === mark
  if (outputs.size > TOO_MANY) outputs.clear()
  outputs.set(key, mark)
  if (!same) return undefined
  const deny = await stubOnce($, key, shown(), 'Its output is identical to the last time this exact call ran in this chat, so it is still above.')
  return deny ? { deny } : undefined
}

export function registerMemo(on: any) {
  // After a compact the old results are gone from the context, so nothing may claim they are still above.
  on('session.compact', async ($: any, e: any, next: any) => {
    const r = await next(e)
    if (!r?.skip) forget(e.agentId ?? 'main')
    return r
  })

  on('tool.call', { tool: 'Read' }, async ($: any, e: any, next: any) => {
    if (await read($, off)) return next(e)
    const key = `${loop(e)}|${folded(e.file_path)}|${e.pages ?? ''}`
    const stat = await $.fs.stat(e.file_path).catch(() => undefined)
    const stamp = stat ? `${stat.mtimeMs}:${stat.size}` : ''
    const want = spanOf(e)
    const known = reads.get(key)
    const same = stamp !== '' && known?.stamp === stamp
    const hit = same ? known!.spans.find(s => s.from <= want.from && want.to <= s.to) : undefined
    if (hit && hit.chars >= WORTH_CHARS) {
      const share = Math.round(hit.chars * Math.min(1, (want.to - want.from) / (hit.to - hit.from)))
      const deny = await stubOnce($, `${key}|${want.from}|${want.to}`, share, `Not sent again: these lines have not changed since you read them in this chat, so they are still above.`)
      if (deny) return { deny }
    }
    const r = await next(e)
    if (!stamp || r?.deny || r?.isError) return r
    const entry = same ? known! : { stamp, spans: [] }
    entry.spans.push({ ...spanGot(want, String(r?.text ?? '')), chars: String(r?.text ?? '').length })
    if (reads.size > TOO_MANY) reads.clear()
    reads.set(key, entry)
    return r
  })

  for (const tool of ['Grep', 'Glob']) {
    on('tool.call', { tool }, async ($: any, e: any, next: any) => {
      const r = await next(e)
      if (r?.deny || r?.isError) return r
      return (await memoRepeat($, e, String(r?.text ?? ''))) ?? r
    })
  }
}

export async function memoLabel($: any) {
  return (await read($, off)) ? '🧾 memo off' : `🧾 memo ~${k(await read($, savedNow))}`
}
export async function pressMemo($: any) {
  let nowOff = false
  await update($, off, (v: boolean) => (nowOff = !v))
  await $.store.set('memoOff', nowOff)
  // Starting again from an empty memory: what was read while it was off was not noted.
  forget()
  stops = 0
  wrong = 0
  return nowOff
    ? '🧾 Memo off: repeat reads, searches and commands come back in full, and long errors reach Claude whole'
    : `🧾 Memo on. ${await memoLine($)}`
}
export async function memoLine($: any) {
  const t = { stubs: 0, saved: 0, back: 0, clamps: 0, clamped: 0, ...((await $.store.get('memoTotals').catch(() => undefined)) as Partial<Totals>) }
  return `🧾 Memo so far: ${t.stubs} repeats stopped, Claude asked for ${t.back} of them after all, ~${k(t.saved)} tokens saved net; ${t.clamps} long errors clipped, ~${k(t.clamped)} tokens.`
}
