import { describe, expect, mock, test } from 'claude-code/testing'

const BIG = 'x'.repeat(4000)
// A disk whose files can change, a Read that counts its runs, a clock that can be moved.
function engine(on: any) {
  const disk = { mtimeMs: 1, size: 10, runs: 0, now: 1000, broken: false, text: BIG, files: {} as Record<string, string>, saved: {} as Record<string, any>, toasts: [] as string[] }
  on('store.get', async (_$: any, e: any) => ({ value: disk.saved[e.key] }))
  on('store.set', async (_$: any, e: any) => { disk.saved[e.key] = e.value; return { value: undefined } })
  on('ui.toast', async (_$: any, e: any) => { disk.toasts.push(e.text ?? String(e)); return { value: undefined } })
  on('session.measure', async (_$: any, e: any) => ({ changed: e.changed }))
  on('clock.now', async () => ({ value: disk.now }))
  on('fs.stat', async () => ({ value: { mtimeMs: disk.mtimeMs, size: disk.size } }))
  on('fs.write', async (_$: any, e: any) => { if (disk.broken) throw new Error('disk full'); disk.files[e.path] = e.text; return { value: undefined } })
  const run = async () => { disk.runs += 1; return { result: {}, text: disk.text } }
  for (const tool of ['Read', 'Grep', 'Glob', 'Edit']) on('tool.call', { tool }, run)
  return disk
}
const readOf = ($: any, file_path: string, more: any = {}) => $.tool.call({ tool: 'Read', file_path, tool_use_id: 'r', ...more })
const grep = ($: any, pattern: string) => $.tool.call({ tool: 'Grep', pattern, tool_use_id: 'g' })

describe('read memo', () => {
  test('an unchanged read is stopped once, and the same call again runs for real and counts as a miss', async ($: any, on: any) => {
    const disk = engine(on)
    await readOf($, 'C:\\a\\one.txt')
    const again: any = await readOf($, 'C:/A/one.txt')
    expect(String(again.deny)).toContain('Not sent again')
    expect(disk.runs).toBe(1)
    const third: any = await readOf($, 'C:/A/one.txt')
    expect(third.deny).toBeUndefined()
    expect(disk.runs).toBe(2)
    expect(disk.saved.memoTotals).toMatchObject({ stubs: 1, saved: 0, back: 1 })
  })
  test('a slice inside lines already read is stopped; lines outside them are not', async ($: any, on: any) => {
    engine(on)
    await readOf($, 'two.txt', { offset: 100, limit: 50 })
    expect(((await readOf($, 'two.txt', { offset: 110, limit: 10 })) as any).deny).toBeDefined()
    expect(((await readOf($, 'two.txt', { offset: 140, limit: 50 })) as any).deny).toBeUndefined()
  })
  test('a read cut short is remembered only as far as it got: later lines run, lines it returned are stopped', async ($: any, on: any) => {
    const disk = engine(on)
    disk.text = Array.from({ length: 48 }, (_, i) => `${String(i + 1).padStart(6)}\t${'y'.repeat(100)}`).join('\n')
    await readOf($, 'cut.jsonl')
    expect(((await readOf($, 'cut.jsonl', { offset: 49, limit: 22 })) as any).deny).toBeUndefined()
    expect(((await readOf($, 'cut.jsonl', { offset: 10, limit: 5 })) as any).deny).toBeDefined()
  })
  test('a changed file runs again', async ($: any, on: any) => {
    const disk = engine(on)
    await readOf($, 'three.txt')
    disk.mtimeMs = 2
    expect(((await readOf($, 'three.txt')) as any).deny).toBeUndefined()
    expect(disk.runs).toBe(2)
  })
  test('a subagent has its own context, so the main chat reading a file proves nothing for it', async ($: any, on: any) => {
    engine(on)
    await readOf($, 'four.txt')
    expect(((await readOf($, 'four.txt', { agentId: 'helper' })) as any).deny).toBeUndefined()
  })
  test('a small result is never stubbed, and a failed read is not remembered', async ($: any, on: any) => {
    mock.store(on)
    on('fs.stat', async () => ({ value: { mtimeMs: 1, size: 1 } }))
    let reply: any = { result: {}, text: 'tiny' }
    on('tool.call', { tool: 'Read' }, async () => reply)
    await readOf($, 'five.txt')
    expect(((await readOf($, 'five.txt')) as any).deny).toBeUndefined()
    reply = { result: 'no', text: BIG, isError: true }
    await readOf($, 'six.txt')
    expect(((await readOf($, 'six.txt')) as any).deny).toBeUndefined()
  })
  test('a missing stat lets the read through', async ($: any, on: any) => {
    mock.store(on)
    on('tool.call', { tool: 'Read' }, async () => ({ result: {}, text: BIG }))
    await readOf($, 'seven.txt')
    expect(((await readOf($, 'seven.txt')) as any).deny).toBeUndefined()
  })
  test('a compact forgets, because the old results are gone from the context', async ($: any, on: any) => {
    engine(on)
    on('session.compact', async (_$: any, e: any) => ({ messages: e.messages }))
    await readOf($, 'eight.txt')
    await $.session.compact({ trigger: 'manual', messages: [{ role: 'user', text: 'hi', toolUses: [] }] })
    expect(((await readOf($, 'eight.txt')) as any).deny).toBeUndefined()
  })
})

describe('repeat output', () => {
  test('a repeat search runs and is withheld only while its output is the same, so it can never be stale', async ($: any, on: any) => {
    const disk = engine(on)
    await grep($, 'alpha')
    expect(String(((await grep($, 'alpha')) as any).deny)).toContain('identical')
    expect(disk.runs).toBe(2)
    expect(((await grep($, 'alpha')) as any).deny).toBeUndefined()
    disk.text = BIG + 'a file changed outside this chat'
    const fresh: any = await grep($, 'alpha')
    expect(fresh.deny).toBeUndefined()
    expect(fresh.text).toBe(disk.text)
  })
  test('a shell command too, counted at what the cap would have let through', async ($: any, on: any) => {
    const disk = engine(on)
    let out = 'z'.repeat(30000)
    let runs = 0
    on('tool.call', { tool: 'Bash' }, async () => { runs += 1; return { result: { stdout: out, stderr: '' }, text: out } })
    const sh = (command = 'git status') => $.tool.call({ tool: 'Bash', command, tool_use_id: 'b' }) as any
    await sh()
    expect(String((await sh()).deny)).toContain('identical')
    expect(runs).toBe(2)
    expect(disk.saved.memoTotals.saved).toBeLessThanOrEqual(5000)
    expect((await sh('git status # NOCAP')).deny).toBeUndefined()
    out = 'w'.repeat(30000)
    expect((await sh()).deny).toBeUndefined()
  })
  test('a small output is always sent', async ($: any, on: any) => {
    const disk = engine(on)
    disk.text = 'tiny'
    await grep($, 'gamma')
    expect(((await grep($, 'gamma')) as any).deny).toBeUndefined()
  })
})

describe('git rules', () => {
  test('force-push and a root git add -A are refused; the normal forms and a submodule are not', async ($: any, on: any) => {
    engine(on)
    on('tool.call', { tool: 'PowerShell' }, async () => ({ result: { stdout: 'ok', stderr: '' }, text: 'ok' }))
    const sh = async (command: string) => ((await $.tool.call({ tool: 'PowerShell', command, tool_use_id: 'p' })) as any).deny
    for (const bad of ['git push --force origin main', 'git push -f', 'git status; git push origin +main', 'git push --force-with-lease', 'git add -A', 'git add --all; git commit -m x']) expect(await sh(bad)).toContain('Blocked')
    for (const fine of ['git push origin main', 'git add memo.tsx', 'git commit -m "never git push --force"', 'cd tv-core; git add -A', 'git -C tv-core add -A']) expect(await sh(fine)).toBeUndefined()
  })
})

describe('error clamp', () => {
  const huge = `settings failed ${'y'.repeat(286000)} the last words`
  test('a huge error reaches Claude clipped, head and tail, with the whole in a file', async ($: any, on: any) => {
    const disk = engine(on)
    on('tool.call', { tool: 'Write' }, async () => ({ result: 'bad', text: huge, isError: true }))
    const r: any = await $.tool.call({ tool: 'Write', file_path: 'x', content: 'y', tool_use_id: 'w' })
    expect(r.deny.length).toBeLessThan(3100)
    expect(r.deny).toContain('settings failed')
    expect(r.deny).toContain('the last words')
    expect(Object.values(disk.files)[0]).toBe(huge)
  })
  test('a short error, NOCAP, and a failed save all stay whole', async ($: any, on: any) => {
    const disk = engine(on)
    let text = huge
    on('tool.call', { tool: 'Write' }, async () => ({ result: 'bad', text, isError: true }))
    const edit = (more: any = {}) => $.tool.call({ tool: 'Write', file_path: 'x', content: 'b', tool_use_id: 'e', ...more }) as any
    expect((await edit()).deny).toBeDefined()
    expect((await edit({ command: 'go # NOCAP' })).text).toBe(huge)
    text = 'short'
    expect((await edit()).text).toBe('short')
    text = huge
    disk.broken = true
    expect((await edit()).text).toBe(huge)
  })
})

const band = { plugin: 'max-buttons', surface: 'terminal', component: 'AbovePrompt',
  props: { hasSurvey: false, isWorking: false, maxRows: 8, bodyColumns: 160, scroll: {}, view: {} } } as any
describe('the 🧾 switch', () => {
  test('off lets every repeat through and says so; on again starts from an empty memory and shows the counts', async ($: any, on: any) => {
    const disk = engine(on)
    const ui: any = await $.ui.mount(band)
    await readOf($, 'nine.txt')
    await $.ui.press({ plugin: 'max-buttons', key: 'memo' })
    expect(disk.toasts.at(-1)).toContain('Memo off')
    expect(Boolean(await ui.find({ text: '🧾 memo off' }))).toBe(true)
    expect(((await readOf($, 'nine.txt')) as any).deny).toBeUndefined()
    expect(disk.runs).toBe(2)
    await $.ui.press({ plugin: 'max-buttons', key: 'memo' })
    expect(disk.toasts.at(-1)).toContain('Memo so far')
    expect(((await readOf($, 'nine.txt')) as any).deny).toBeUndefined()
    expect(((await readOf($, 'nine.txt')) as any).deny).toBeDefined()
    expect(Boolean(await ui.find({ text: '🧾 memo ~1k' }))).toBe(true)
  })
  test('too many stops proving wrong turn it off for this chat only', async ($: any, on: any) => {
    const disk = engine(on)
    for (let i = 0; i < 12; i++) {
      await readOf($, `loop${i}.txt`)
      await readOf($, `loop${i}.txt`)
      await readOf($, `loop${i}.txt`)
    }
    expect(disk.toasts.at(-1)).toContain('Memo off for this chat')
    await readOf($, 'after.txt')
    expect(((await readOf($, 'after.txt')) as any).deny).toBeUndefined()
    expect(disk.saved.memoOff).toBeUndefined()
  })
})
