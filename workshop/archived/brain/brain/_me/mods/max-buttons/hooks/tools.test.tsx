import { describe, expect, mock, test } from 'claude-code/testing'
import { CUTS, PROMPTS } from './tools'

const band = { plugin: 'max-buttons', surface: 'terminal', component: 'AbovePrompt',
  props: { hasSurvey: false, isWorking: false, maxRows: 8, bodyColumns: 160, scroll: {}, view: {} } } as any
const press = ($: any, key: string, requestId?: string) => $.ui.press({ plugin: 'max-buttons', key, ...(requestId ? { requestId } : {}) })
// Stand-ins for the engine beneath the mod: calls the mod makes on $ are answered with { value }.
function engine(on: any) {
  mock.store(on)
  mock.clock(on)
  const toasts: string[] = []
  const files: Record<string, string> = {}
  on('ui.toast', async (_$: any, e: any) => { toasts.push(e.text ?? String(e)); return { value: undefined } })
  on('fs.write', async (_$: any, e: any) => { files[e.path] = e.text; return { value: undefined } })
  return { toasts, files }
}

describe('output cap', () => {
  const big = Array.from({ length: 2000 }, (_, i) => (i === 1000 ? 'FAILED test_x: boom' : `line ${i}`)).join('\n')

  test('cuts long output, keeps head, tail and the error line, and saves the whole', async ($: any, on: any) => {
    const { files } = engine(on)
    on('tool.call', { tool: 'Bash' }, async () => ({ result: { stdout: big, stderr: '', interrupted: false }, text: big }))
    const r: any = await $.tool.call({ tool: 'Bash', command: 'pytest', tool_use_id: 't1' })
    const out: string = r.result.stdout
    const kept = out.length < 20001 && out.includes('line 0') && out.includes('line 1999') && out.includes('FAILED test_x: boom')
    expect(kept).toBe(true)
    expect(/Full output: \S+out-00\.txt/.test(out)).toBe(true)
    const saved = Object.values(files)[0] ?? ''
    expect(saved.includes('line 1500') && saved.startsWith('$ pytest')).toBe(true)
  })

  test('leaves short output and NOCAP commands alone', async ($: any, on: any) => {
    engine(on)
    let stdout = 'ok'
    on('tool.call', { tool: 'Bash' }, async () => ({ result: { stdout, stderr: '', interrupted: false }, text: stdout }))
    const a: any = await $.tool.call({ tool: 'Bash', command: 'ls', tool_use_id: 't2' })
    expect(a.result.stdout).toBe('ok')
    stdout = big
    const b: any = await $.tool.call({ tool: 'Bash', command: 'cat x # NOCAP', tool_use_id: 't3' })
    expect(b.result.stdout === big).toBe(true)
  })

  test('strips the git-prompt line, even with NOCAP; other output stays byte-identical', async ($: any, on: any) => {
    engine(on)
    const noise = '/etc/profile.d/git-prompt.sh: line 28: C:/Program Files/Git/ucrt64/share/git/completion/git-completion.bash: No such file or directory'
    const lookalike = '/etc/profile.d/git-prompt.sh: line 28: C:/Program Files/Git/ucrt64/share/git/completion/other.bash: No such file or directory'
    const body = 'a  b\r\n\tc \n\n'
    let stdout = `${noise}\n${body}`
    on('tool.call', { tool: 'Bash' }, async () => ({ result: { stdout, stderr: '', interrupted: false }, text: stdout }))
    const a: any = await $.tool.call({ tool: 'Bash', command: 'ls', tool_use_id: 't4' })
    expect(a.result.stdout === body).toBe(true)
    const b: any = await $.tool.call({ tool: 'Bash', command: 'ls # NOCAP', tool_use_id: 't5' })
    expect(b.result.stdout === body).toBe(true)
    stdout = `${lookalike}\n${body}`
    const c: any = await $.tool.call({ tool: 'Bash', command: 'ls', tool_use_id: 't6' })
    expect(c.result.stdout === `${lookalike}\n${body}`).toBe(true)
    stdout = body
    const d: any = await $.tool.call({ tool: 'Bash', command: 'ls', tool_use_id: 't7' })
    expect(d.result.stdout === body).toBe(true)
  })
})

describe('cap modes', () => {
  const run = (out: string, err = '') => async () => ({ result: { stdout: out, stderr: err, interrupted: false }, text: out })
  const lines = (n: number, at = -1, say = '') => Array.from({ length: n }, (_, i) => (i === at ? say : `line ${i}`)).join('\n')
  const call = async ($: any, id: string, file?: string) => (await $.tool.call(file ? { tool: 'Read', file_path: file, tool_use_id: id } : { tool: 'Bash', command: 'go', tool_use_id: id }))
  const fill = (tokens: number) => ({ context: { tokens, window: 1000000 }, rateLimits: [], cost: { usd: 0 }, changed: [] })

  test('starts in auto and the button steps through every mode', async ($: any, on: any) => {
    engine(on)
    const ui = await $.ui.mount(band)
    for (const label of ['auto: on', 'cap on', 'tight', 'errors', 'off (1 reply)', 'auto: on']) {
      expect(await ui.find({ text: `📏 ${label}` })).toBeTruthy()
      await press($, 'cap')
    }
  })

  test('off lasts one reply, then back to auto', async ($: any, on: any) => {
    const { toasts } = engine(on)
    on('turn.complete', async () => ({ text: '' }))
    on('tool.call', { tool: 'Bash' }, run(lines(2000)))
    const ui = await $.ui.mount(band)
    for (let i = 0; i < 4; i++) await press($, 'cap')
    expect(await ui.find({ text: '📏 off (1 reply)' })).toBeTruthy()
    const whole: any = await call($, 'o1')
    expect(whole.result.stdout).toBe(lines(2000))
    await $.turn.complete({ turnId: 'a', answer: 'done', durationMs: 1, isAborted: false, reason: 'answer' })
    expect(await ui.find({ text: '📏 auto: on' })).toBeTruthy()
    expect(toasts.some(t => t.includes('back to auto'))).toBe(true)
    const cut: any = await call($, 'o2')
    expect(cut.result.stdout.includes('max-buttons')).toBe(true)
  })

  test('a /clear puts a chosen mode back to auto and forgets the cuts', async ($: any, on: any) => {
    engine(on)
    on('session.end', async () => ({ sessionId: 'next' }))
    on('tool.call', { tool: 'Bash' }, run(lines(2000)))
    const ui = await $.ui.mount(band)
    await press($, 'cap')
    await call($, 'c1')
    expect(await ui.find({ text: '📏 last cut (1)' })).toBeTruthy()
    await $.session.end({ reason: 'clear' })
    expect(await ui.find({ text: '📏 auto: on' })).toBeTruthy()
  })

  test('auto stays on below 150k tokens and goes tight past it', async ($: any, on: any) => {
    engine(on)
    on('session.measure', async (_$: any, e: any) => ({ changed: e.changed }))
    on('tool.call', { tool: 'Bash' }, run(lines(250)))
    const ui = await $.ui.mount(band)
    const small: any = await call($, 'a1')
    expect(small.result.stdout).toBe(lines(250))
    await $.session.measure(fill(150000))
    expect(await ui.find({ text: '📏 auto: tight' })).toBeTruthy()
    const big: any = await call($, 'a2')
    expect(big.result.stdout.includes('max-buttons tight')).toBe(true)
    expect(big.result.stdout.includes('line 39') && !big.result.stdout.includes('line 40\n')).toBe(true)
  })

  test('errors keeps the failure and the last lines, not the head', async ($: any, on: any) => {
    engine(on)
    on('tool.call', { tool: 'Bash' }, run(lines(500, 250, 'FAILED test_x')))
    await $.ui.mount(band)
    for (let i = 0; i < 3; i++) await press($, 'cap')
    const r: any = await call($, 'e1')
    const out: string = r.result.stdout
    expect(out.includes('FAILED test_x') && out.includes('line 499') && !out.includes('line 0\n')).toBe(true)
  })

  test('the meter warns while errors mode is on', async ($: any, on: any) => {
    engine(on)
    const ui = await $.ui.mount(band)
    const warned = async () => (await ui.findAll({ text: /errors mode on/ })).length > 0
    expect(await warned()).toBe(false)
    for (let i = 0; i < 3; i++) await press($, 'cap')
    expect(await warned()).toBe(true)
    await press($, 'cap')
    expect(await warned()).toBe(false)
  })

  test('auto judges the main chat only: a subagent stays on cap on, a chosen mode still applies to it', async ($: any, on: any) => {
    engine(on)
    on('session.measure', async (_$: any, e: any) => ({ changed: e.changed }))
    on('tool.call', { tool: 'Bash' }, run(lines(250)))
    await $.ui.mount(band)
    await $.session.measure(fill(150000))
    const sub = (id: string) => $.tool.call({ tool: 'Bash', command: 'go', tool_use_id: id, agentId: 'helper' })
    const free: any = await sub('g1')
    expect(free.result.stdout).toBe(lines(250))
    const main: any = await call($, 'g2')
    expect(main.result.stdout.includes('max-buttons tight')).toBe(true)
    await press($, 'cap')
    await press($, 'cap') // tight, chosen
    const chosen: any = await sub('g3')
    expect(chosen.result.stdout.includes('max-buttons tight')).toBe(true)
  })

  test('real failures are kept ahead of plain warnings', async ($: any, on: any) => {
    engine(on)
    const text = Array.from({ length: 1000 }, (_, i) => (i === 900 ? 'FAILED late' : i > 100 && i < 900 ? `warning ${i}` : `line ${i}`)).join('\n')
    on('tool.call', { tool: 'Bash' }, run(text))
    const r: any = await call($, 'w1')
    expect(r.result.stdout.includes('FAILED late')).toBe(true)
  })

  test('the limit covers both streams together', async ($: any, on: any) => {
    engine(on)
    const long = 'x'.repeat(15000)
    on('tool.call', { tool: 'Bash' }, run(long, long))
    const r: any = await call($, 's1')
    expect(r.result.stdout.length + r.result.stderr.length <= 20000).toBe(true)
  })

  test('repeated lines collapse and keep a count; short output is untouched', async ($: any, on: any) => {
    const { files } = engine(on)
    let stdout = `${'same\n'.repeat(1000)}end`
    on('tool.call', { tool: 'Bash' }, async () => ({ result: { stdout, stderr: '', interrupted: false }, text: stdout }))
    const r: any = await call($, 'r1')
    expect(r.result.stdout.includes('same  [same line x1000]') && r.result.stdout.includes('Full output:')).toBe(true)
    expect(Object.values(files)[0].includes('same\nsame')).toBe(true)
    stdout = 'a\na\na\na'
    const short: any = await call($, 'r2')
    expect(short.result.stdout).toBe('a\na\na\na')
  })

  test('going back to a saved file counts once, per mode; the pane shows the output', async ($: any, on: any) => {
    const { files } = engine(on)
    on('fs.read', async (_$: any, e: any) => {
      if (files[e.path] === undefined) throw new Error('missing')
      return { value: files[e.path] }
    })
    on('tool.call', { tool: 'Bash' }, run(lines(2000)))
    on('tool.call', { tool: 'Read' }, async () => ({ result: {}, text: '' }))
    const ui = await $.ui.mount(band)
    await call($, 'p1')
    expect(await ui.find({ key: 'cut-last' })).toBeTruthy()
    const saved = Object.keys(files).find(f => f.includes('out-00'))!
    await call($, 'p2', saved)
    await call($, 'p3', saved.replaceAll('/', '\\'))
    const stats = JSON.parse(Object.entries(files).find(([f]) => f.endsWith('cap_stats.json'))![1])
    expect(stats.cuts.on).toBe(1)
    expect(stats.opens.on).toBe(1)
    const pane = await $.ui.mount({ plugin: 'max-buttons', surface: 'terminal', component: 'Pane', requestId: CUTS, props: {} })
    expect(await pane.find({ text: /page 1 of/ })).toBeTruthy()
    await press($, 'cut-next', CUTS)
    expect(await pane.find({ text: /page 2 of/ })).toBeTruthy()
  })
})

describe('band', () => {
  test('meter shows context, limits and cost, and warns once at 80%', async ($: any, on: any) => {
    const { toasts } = engine(on)
    on('session.measure', async (_$: any, e: any) => ({ changed: e.changed }))
    const m = { context: { tokens: 180000, window: 200000 }, rateLimits: [{ kind: 'five_hour', percentUsed: 42 }], cost: { usd: 1.5 }, changed: [] }
    await $.session.measure(m)
    await $.session.measure(m)
    const ui = await $.ui.mount(band)
    expect(await ui.find({ text: /90% full/ })).toBeTruthy()
    expect(await ui.find({ text: /5h 42%/ })).toBeTruthy()
    expect(await ui.find({ text: /hand off now/ })).toBeTruthy()
    expect(toasts.filter(t => t.includes('90% full')).length).toBe(1)
  })

  test('compact asks first, then runs /compact with the chosen instructions', async ($: any, on: any) => {
    engine(on)
    const runs: any[] = []
    on('command.run', async (_$: any, e: any) => { runs.push(e); return { value: {} } })
    const ui = await $.ui.mount(band)
    await press($, 'compact')
    expect(await ui.find({ key: 'q-tasks' })).toBeTruthy()
    expect(runs.length).toBe(0)
    await press($, 'q-tasks')
    expect(runs[0].command).toBe('compact')
    expect(runs[0].args).toContain('verbatim')
  })

  test('Cheap for one reply sends Sonnet at low effort once, then goes back to full', async ($: any, on: any) => {
    engine(on)
    const seen: any[] = []
    on('turn.step', async function* (_$: any, e: any) {
      seen.push({ model: e.model, effort: e.effort })
      return { turnId: e.turnId, index: e.index, answer: '', toolUses: [], stopReason: 'end_turn', usage: null }
    })
    on('turn.complete', async () => ({ text: '' }))
    await $.ui.mount(band)
    await press($, 'mode') // Full: asks about Lite
    await press($, 'q-no')
    await press($, 'mode')
    await press($, 'q-on') // Lite until switched back
    await press($, 'mode') // Lite: asks about Cheap
    await press($, 'q-once')
    const step = { turnId: 'a', index: 0, model: 'opus', effort: 'high', messageCount: 3 }
    for await (const _ of $.turn.step(step)) { /* drain */ }
    expect(seen[0]).toEqual({ model: 'sonnet', effort: 'low' })
    await $.turn.complete({ turnId: 'a', answer: 'done', durationMs: 1, isAborted: false, reason: 'answer' })
    for await (const _ of $.turn.step(step)) { /* drain */ }
    expect(seen[1]).toEqual({ model: 'opus', effort: 'high' })
  })
})

describe('safety catches', () => {
  test('a message after the cache ran out on a big chat gets a warning', async ($: any, on: any) => {
    mock.store(on)
    const clock = mock.clock(on)
    await clock.set(Date.UTC(2026, 9, 30))
    const toasts: string[] = []
    on('ui.toast', async (_$: any, e: any) => { toasts.push(e.text ?? String(e)); return { value: undefined } })
    on('session.measure', async (_$: any, e: any) => ({ changed: e.changed }))
    on('turn.complete', async () => ({ text: '' }))
    on('turn.start', async (_$: any, e: any) => ({ turnId: e.turnId }))
    await $.session.measure({ context: { tokens: 100000, window: 200000 }, rateLimits: [], changed: [] })
    await $.turn.complete({ turnId: 'a', answer: 'x', durationMs: 1, isAborted: false, reason: 'answer' })
    await $.turn.start({ text: 'hi', turnId: 'b' })
    expect(toasts.some(t => t.includes('Cache had expired'))).toBe(false)
    await clock.advance(61 * 60000)
    await $.turn.start({ text: 'hi', turnId: 'c' })
    expect(toasts.some(t => t.includes('Cache had expired'))).toBe(true)
  })
})

describe('the 180k question', () => {
  // A chat of `tokens` whose last reply was `idleMin` minutes ago. `sent` is what reaches the engine beneath the mod.
  async function cold($: any, on: any, tokens: number, idleMin: number) {
    mock.store(on)
    const clock = mock.clock(on)
    await clock.set(Date.UTC(2026, 9, 31))
    const sent: string[] = []
    const fills: string[] = []
    on('ui.toast', async () => ({ value: undefined }))
    on('prompt.fill', async (_$: any, e: any) => { fills.push(e.text); return { isFilled: true } })
    on('prompt.submit', async (_$: any, e: any) => { sent.push(e.text); return { text: e.text } })
    on('session.measure', async (_$: any, e: any) => ({ changed: e.changed }))
    on('turn.complete', async () => ({ text: '' }))
    await $.session.measure({ context: { tokens, window: 1000000 }, rateLimits: [], changed: [] })
    await $.turn.complete({ turnId: 'a', answer: 'x', durationMs: 1, isAborted: false, reason: 'answer' })
    await clock.advance(idleMin * 60000)
    return { sent, fills }
  }
  const submit = ($: any, text: string) => $.prompt.submit({ text, asUser: true })






  test('at 180k a tab asks once: Keep going closes it for this chat, smaller chats are not asked', async ($: any, on: any) => {
    const { sent } = await cold($, on, 200000, 1)
    await $.ui.mount(band)
    await press($, 'q-long-no')
    expect(sent).toEqual([])
    await $.session.measure({ context: { tokens: 210000, window: 1000000 }, rateLimits: [], changed: [] })
    await $.turn.complete({ turnId: 'b', answer: 'x', durationMs: 1, isAborted: false, reason: 'answer' })
    const ui = await $.ui.mount(band)
    expect(await ui.find({ key: 'q-long-no' })).toBeFalsy()
  })

  test('at 180k, Hand off sends the handoff word once and nothing goes without the press', async ($: any, on: any) => {
    const { sent } = await cold($, on, 200000, 1)
    const ui = await $.ui.mount(band)
    expect(await ui.find({ text: '~200k tokens' })).toBeTruthy()
    expect(sent).toEqual([])
    await press($, 'q-long-go')
    expect(sent).toEqual(['handoff'])
  })

  test('under 180k nothing asks', async ($: any, on: any) => {
    await cold($, on, 179000, 1)
    const ui = await $.ui.mount(band)
    expect(await ui.find({ key: 'q-long-go' })).toBeFalsy()
  })

})

describe('saved prompts', () => {
  test('seeded prompts send, {box} takes the prompt box text, most used sorts first', async ($: any, on: any) => {
    engine(on)
    const sent: string[] = []
    on('prompt.submit', async (_$: any, e: any) => { sent.push(e.text); return { text: e.text } })
    on('prompt.read', async () => ({ value: { text: 'fix the cap', cursor: 0 } }))
    const pane = await $.ui.mount({ plugin: 'max-buttons', surface: 'terminal', component: 'Pane', requestId: PROMPTS,
      props: { title: 'Saved prompts', isFocused: true } } as any)
    // Seeds all start at 0 uses, so the fifth row is 'use your skills: {box}'.
    expect(await pane.find({ key: 'pr-s-4' })).toBeTruthy()
    await press($, 'pr-s-4', PROMPTS)
    expect(sent).toContain('use your skills: fix the cap')
    await press($, 'pr-s-0', PROMPTS)
    expect(sent[1]).toBe('use your skills: fix the cap')
  })

  const mount = ($: any) => $.ui.mount({ plugin: 'max-buttons', surface: 'terminal', component: 'Pane', requestId: PROMPTS,
    props: { title: 'Saved prompts', isFocused: true } } as any)
  // A prompt box that 📋, 📎 and the group maker write into.
  function box(on: any, start = '') {
    const b = { text: start }
    on('prompt.read', async () => ({ value: { text: b.text, cursor: 0 } }))
    on('prompt.fill', async (_$: any, e: any) => { b.text = e.mode === 'append' ? b.text + e.text : e.text; return { isFilled: true } })
    return b
  }

  test('📋 pastes the whole prompt, keeping {box} when the box is empty; 📎 adds after the box', async ($: any, on: any) => {
    engine(on)
    const b = box(on)
    await mount($)
    await press($, 'pr-e-4', PROMPTS)
    expect(b.text).toBe('use your skills: {box}')
    b.text = 'first'
    await press($, 'pr-a-1', PROMPTS)
    expect(b.text.startsWith('first\n\n')).toBe(true)
  })

  describe('search and harnesses', () => {
    const HF: Record<string, string> = {
      'C:/Autotrade/harnesses/stay-honest/counterweight.md': '---\nname: Counterweight\nwhen: Pushing back\n---\nThe Counterweight orders about flattery.',
      'C:/Autotrade/harnesses/stay-honest/note.md': '---\nname: Note\n---\nOnly mentions triage in passing.',
      'C:/Autotrade/harnesses/audit/triage.md': '---\nname: Triage\nwhen: Auditing claims\n---\nFive bins.',
      'C:/Autotrade/harnesses/brand-new/plain.md': 'No frontmatter here.',
    }
    let reads = 0
    function files(on: any) {
      reads = 0
      on('fs.list', async (_$: any, e: any) => {
        const d = String(e.path).replace(/\\/g, '/')
        const ent = (name: string, kind: string) => ({ name, kind, size: 9, mtimeMs: 0, isLink: false })
        if (d.endsWith('/harnesses')) return { value: [ent('stay-honest', 'dir'), ent('audit', 'dir'), ent('brand-new', 'dir'), ent('README.md', 'file')] }
        const inside = Object.keys(HF).filter(f => f.startsWith(`${d}/`)).map(f => ent(f.split('/').pop()!, 'file'))
        return { value: inside }
      })
      on('fs.read', async (_$: any, e: any) => {
        const f = String(e.path).replace(/\\/g, '/')
        if (HF[f] === undefined) throw new Error('none')
        reads++
        return { value: HF[f] }
      })
    }
    const type = ($: any, text: string) => $.ui.input({ plugin: 'max-buttons', key: 'pr-q', requestId: PROMPTS, text, kind: 'change' } as any)

    test('the search bar is first, takes the focus, narrows prompts and keeps the capitals typed', async ($: any, on: any) => {
      engine(on)
      const b = box(on)
      const pane = await mount($)
      const field: any = await pane.find({ key: 'pr-q' })
      expect(field.props.autoFocus).toBe(true)
      await type($, 'PRE-MORTEM')
      const again: any = await pane.find({ key: 'pr-q' })
      expect(again.props.value).toBe('PRE-MORTEM')
      await press($, 'pr-e-0', PROMPTS)
      expect(b.text.startsWith('Pre-mortem:')).toBe(true)
    })

    test('harnesses come from their purpose folders, in order, with the search over their whole text', async ($: any, on: any) => {
      engine(on)
      files(on)
      const b = box(on)
      const pane = await mount($)
      await press($, 'pr-tab-h', PROMPTS)
      expect(await pane.find({ key: 'pr-g-🧷brand-new' })).toBeTruthy()
      await press($, 'pr-e-0', PROMPTS)
      expect(b.text).toBe('The Counterweight orders about flattery.')
      b.text = ''
      await type($, 'bins')
      await press($, 'pr-e-0', PROMPTS)
      expect(b.text).toBe('Five bins.')
    })

    test('a harness wraps the job in the box and drops its frontmatter', async ($: any, on: any) => {
      engine(on)
      files(on)
      const sent: string[] = []
      on('prompt.submit', async (_$: any, e: any) => { sent.push(e.text); return { text: e.text } })
      const b = box(on, 'audit this paper')
      await mount($)
      await press($, 'pr-tab-h', PROMPTS)
      await press($, 'pr-s-0', PROMPTS)
      expect(sent[0]).toBe('The Counterweight orders about flattery.\n\n---\nThe job: audit this paper')
      b.text = ''
    })

    test('the search ignores the folder every harness shares, and typing does not read the files again', async ($: any, on: any) => {
      engine(on)
      files(on)
      const b = box(on)
      const pane = await mount($)
      await press($, 'pr-tab-h', PROMPTS)
      await type($, 'autotrade')
      expect(await pane.find({ key: 'pr-e-0' }).catch(() => null)).toBeFalsy()
      const before = reads
      expect(before).toBeGreaterThan(0)
      await type($, 'triage')
      expect(reads).toBe(before)
      await press($, 'pr-e-0', PROMPTS)
      expect(b.text).toBe('Five bins.')
    })

    test('a copied agent file sends without either header', async ($: any, on: any) => {
      engine(on)
      HF['C:/Autotrade/harnesses/audit/agent.md'] = '---\nname: Copied\nwhen: Reviewing\n---\n---\nname: copied\ntools: Read\n---\nYou are a copied reviewer.'
      files(on)
      const b = box(on)
      const pane = await mount($)
      await press($, 'pr-tab-h', PROMPTS)
      await type($, 'copied reviewer')
      expect(await pane.find({ key: 'pr-e-0' })).toBeTruthy()
      await press($, 'pr-e-0', PROMPTS)
      expect(b.text).toBe('You are a copied reviewer.')
      delete HF['C:/Autotrade/harnesses/audit/agent.md']
    })

    test('the harness tab has no delete or group buttons, and going back shows the prompts', async ($: any, on: any) => {
      engine(on)
      files(on)
      box(on)
      const pane = await mount($)
      await press($, 'pr-tab-h', PROMPTS)
      expect(await pane.find({ key: 'pr-d-0' }).catch(() => null)).toBeFalsy()
      expect(await pane.find({ key: 'pr-t-0' }).catch(() => null)).toBeFalsy()
      await press($, 'pr-tab-p', PROMPTS)
      expect(await pane.find({ key: 'pr-d-0' })).toBeTruthy()
    })
  })

  test('a saved prompt file pastes its whole text from disk', async ($: any, on: any) => {
    engine(on)
    const b = box(on)
    on('fs.list', async (_$: any, e: any) => ({ value: /living_prompts$/.test(String(e.path).replace(/\\/g, '/'))
      ? [{ name: 'LP-009_deep.md', kind: 'file', size: 9, mtimeMs: 0, isLink: false }, { name: 'README.md', kind: 'file', size: 1, mtimeMs: 0, isLink: false }]
      : [] }))
    on('fs.read', async () => ({ value: 'the whole long prompt' }))
    await mount($)
    await press($, 'pr-g-📜', PROMPTS)
    await press($, 'pr-e-0', PROMPTS)
    expect(b.text).toBe('the whole long prompt')
  })

  test('the scanner index adds its groups and files, 30 to a page', async ($: any, on: any) => {
    engine(on)
    const b = box(on)
    const index = { groups: [{ emoji: '🧪', name: 'SLOP protocols' }],
      prompts: Array.from({ length: 45 }, (_, i) => ({ file: `C:/SLOPprotocols/P${i}.md`, label: `P${i}`, group: '🧪' })) }
    on('fs.read', async (_$: any, e: any) => ({ value: /found_prompts\.json$/.test(e.path) ? JSON.stringify(index) : `protocol ${e.path}` }))
    const pane = await mount($)
    await press($, 'pr-g-🧪', PROMPTS)
    expect(await pane.find({ key: 'pr-s-29' })).toBeTruthy()
    expect(await pane.find({ key: 'pr-s-30' })).toBeFalsy()
    await press($, 'pr-next', PROMPTS)
    await press($, 'pr-e-14', PROMPTS)
    expect(b.text.replace(/\\/g, '/')).toBe('protocol C:/SLOPprotocols/P44.md')
  })

  test('a new group from the box, then 🏷 puts a prompt in it', async ($: any, on: any) => {
    const { toasts } = engine(on)
    const b = box(on, '🔥 Fire')
    const pane = await mount($)
    await press($, 'pr-newg', PROMPTS)
    expect(toasts.some(t => t.includes('Made 🔥 Fire'))).toBe(true)
    // The new group is selected and empty.
    expect(await pane.find({ key: 'pr-s-0' })).toBeFalsy()
    await press($, 'pr-g-top', PROMPTS)
    await press($, 'pr-t-0', PROMPTS)
    await press($, 'pr-t-🔥', PROMPTS)
    await press($, 'pr-g-🔥', PROMPTS)
    expect(await pane.find({ key: 'pr-s-0' })).toBeTruthy()
    expect(b.text).toBe('')
  })
})

// The principle: no button, timer or script may destroy text in the prompt box.
const HANDOFF_FILE = 'C:/Users/Max/.claude/handoff_send'
const NOTE_FILE = 'C:/Autotrade/brain/handoffs/note.md'
function world(on: any, entries?: Record<string, unknown>) {
  mock.store(on, entries)
  const clock = mock.clock(on)
  const toasts: string[] = []
  on('ui.toast', async (_$: any, e: any) => { toasts.push(e.text ?? String(e)); return { value: undefined } })
  on('session.measure', async (_$: any, e: any) => ({ changed: e.changed }))
  on('turn.complete', async () => ({ text: '' }))
  return { clock, toasts }
}
// A prompt box like the engine's: replace over it, append or insert after it. A submit may empty it, may fail, or may
// find Max typing (`during`).
function typed(on: any, start = '') {
  const b = { text: start, sent: [] as string[], emptiesOnSubmit: false, failSubmit: false, during: undefined as undefined | (() => void) }
  on('prompt.read', async () => ({ value: { text: b.text, cursor: b.text.length } }))
  on('prompt.fill', async (_$: any, e: any) => { b.text = e.mode === 'append' || e.mode === 'insert' ? b.text + e.text : e.text; return { isFilled: true } })
  on('prompt.submit', async (_$: any, e: any) => {
    b.during?.()
    if (b.failSubmit) throw new Error('refused')
    b.sent.push(e.text)
    if (b.emptiesOnSubmit) b.text = ''
    return { text: e.text }
  })
  return b
}

describe('a handoff asked by session', () => {
  const ASK = 'C:/Users/Max/.claude/handoff_ask'
  const done = { turnId: 'a', answer: 'done', durationMs: 1, isAborted: false, reason: 'answer' }
  function asked(on: any, line: () => string) {
    const { clock } = world(on)
    const files: Record<string, string> = {}
    const runs: string[] = []
    on('fs.read', async (_$: any, e: any) => {
      if (String(e.path).replace(/\\/g, '/') === ASK) return { value: line() }
      throw new Error('missing')
    })
    on('fs.write', async (_$: any, e: any) => { files[String(e.path).replace(/\\/g, '/')] = e.text; return { value: undefined } })
    on('session.id', async () => ({ value: 'abc12345-rest-of-id' }))
    on('command.run', async (_$: any, e: any) => { runs.push(e.command); return { value: {} } })
    return { clock, files, runs }
  }
  const at = Date.UTC(2026, 10, 1)

  test('the session that asked clears itself and leaves the note for session.end', async ($: any, on: any) => {
    const w = asked(on, () => `${at} abc12345 ${NOTE_FILE}`)
    await w.clock.set(at + 5000)
    await $.turn.complete(done)
    expect(w.files[HANDOFF_FILE]).toBe(`${at + 5000} ${NOTE_FILE}`)
    expect(w.files[ASK]).toBe('')
    await w.clock.advance(400)
    expect(w.runs).toEqual(['clear'])
  })

  test('another session, a stale ask and no ask do nothing', async ($: any, on: any) => {
    let line = `${at} ffff0000 ${NOTE_FILE}`
    const w = asked(on, () => line)
    await w.clock.set(at + 5000)
    await $.turn.complete(done)
    line = `${at} abc12345 ${NOTE_FILE}`
    await w.clock.set(at + 121000)
    await $.turn.complete(done)
    line = ''
    await $.turn.complete(done)
    await w.clock.advance(400)
    expect(w.runs).toEqual([])
    expect(w.files[HANDOFF_FILE]).toBeUndefined()
  })
})

describe('typed text is never lost', () => {
  const find = async (ui: any, text: string) => Boolean(await ui.find({ text }))
  // Saves 'carry on with the job' to wait for a reset a minute away; the box is emptied by that, as the real flow does.
  async function armWait($: any, clock: any, b: { text: string }) {
    const ui = await $.ui.mount(band)
    const resetsAt = new Date(clock.now() + 60000).toISOString()
    await find(ui, '🚧')
    await press($, 'guard')
    await $.session.measure({ context: { tokens: 1000, window: 1000000 }, rateLimits: [{ kind: 'five_hour', percentUsed: 85, resetsAt }], cost: { usd: 0 }, changed: [] })
    await find(ui, '⏰ wait')
    b.text = 'carry on with the job'
    await press($, 'wait')
    await press($, 'q-wait-send')
    await find(ui, '⏰ waiting')
    b.text = ''
    return ui
  }
  const submit = ($: any, text: string) => $.prompt.submit({ text, asUser: true })

  test('1a. a waiting prompt that cannot be sent lands after what he is typing, not over it', async ($: any, on: any) => {
    const { clock } = world(on)
    const b = typed(on)
    await armWait($, clock, b)
    b.text = 'new draft'
    b.failSubmit = true
    await clock.advance(61000)
    expect(b.text).toBe('new draft\n\ncarry on with the job')
  })

  test('1b. a waiting prompt that came due while closed does not overwrite the box', async ($: any, on: any) => {
    const { clock, toasts } = world(on, { waitPrompt: JSON.stringify({ text: 'the waiting one', at: 1000 }) })
    const b = typed(on, 'typing right now')
    await clock.set(5000)
    on('session.start', async (_$: any, e: any) => ({ ...e }))
    await $.session.start({ cwd: 'C:/x', surface: null, isInteractive: true })
    expect(b.text).toBe('typing right now\n\nthe waiting one')
    expect(toasts.some(t => t.includes('your waiting prompt is in the box'))).toBe(true)
  })

  test('1c. cancelling ⏰ puts the prompt after what he typed meanwhile', async ($: any, on: any) => {
    const { clock } = world(on)
    const b = typed(on)
    await armWait($, clock, b)
    b.text = 'new draft'
    await press($, 'wait')
    expect(b.text).toBe('new draft\n\ncarry on with the job')
  })




  test('1f. 📋 on a prompt without {box} goes before his text instead of replacing it', async ($: any, on: any) => {
    world(on)
    const b = typed(on, 'my draft')
    const pane = await $.ui.mount({ plugin: 'max-buttons', surface: 'terminal', component: 'Pane', requestId: PROMPTS,
      props: { title: 'Saved prompts', isFocused: true } } as any)
    expect(await pane.find({ key: 'pr-e-0' })).toBeTruthy()
    await press($, 'pr-e-0', PROMPTS)
    expect(b.text.endsWith('\n\nmy draft')).toBe(true)
    expect(b.text.length).toBeGreaterThan('my draft'.length + 2)
    expect(b.text.startsWith('my draft')).toBe(false)
  })

  test('1f. 📋 on a {box} prompt still takes the box, and an empty box still gets the prompt as it is', async ($: any, on: any) => {
    world(on)
    const b = typed(on, 'fix the cap')
    const pane = await $.ui.mount({ plugin: 'max-buttons', surface: 'terminal', component: 'Pane', requestId: PROMPTS,
      props: { title: 'Saved prompts', isFocused: true } } as any)
    expect(await pane.find({ key: 'pr-e-4' })).toBeTruthy()
    await press($, 'pr-e-4', PROMPTS)
    expect(b.text).toBe('use your skills: fix the cap')
    b.text = ''
    // The prompt just used sorts first now.
    await press($, 'pr-e-0', PROMPTS)
    expect(b.text).toBe('use your skills: {box}')
  })



  test('3a. a saved prompt sent by its button keeps a draft the submit would empty; {box} may take it', async ($: any, on: any) => {
    const { clock } = world(on)
    const b = typed(on, 'my draft')
    b.emptiesOnSubmit = true
    const pane = await $.ui.mount({ plugin: 'max-buttons', surface: 'terminal', component: 'Pane', requestId: PROMPTS,
      props: { title: 'Saved prompts', isFocused: true } } as any)
    expect(await pane.find({ key: 'pr-s-4' })).toBeTruthy()
    await press($, 'pr-s-0', PROMPTS)
    await clock.advance(400)
    expect(b.sent.length).toBe(1)
    expect(b.sent[0]).not.toContain('my draft')
    expect(b.text).toBe('my draft')
    await press($, 'pr-s-4', PROMPTS)
    await clock.advance(400)
    expect(b.sent[1]).toBe('use your skills: my draft')
    expect(b.text).toBe('')
  })

  test('3b. Yes, hand off keeps a draft the submit would empty', async ($: any, on: any) => {
    const { clock } = world(on)
    const b = typed(on, 'my draft')
    b.emptiesOnSubmit = true
    const ui = await $.ui.mount(band)
    expect(await find(ui, '📦')).toBe(true)
    await press($, 'handoff')
    await press($, 'ho-yes')
    expect(b.sent).toEqual(['handoff'])
    await clock.advance(400)
    expect(b.text).toBe('my draft')
  })

  test('3c. a submit that leaves the draft in place does not duplicate it', async ($: any, on: any) => {
    const { clock } = world(on)
    const b = typed(on, 'my draft')
    const ui = await $.ui.mount(band)
    expect(await find(ui, '📦')).toBe(true)
    await press($, 'handoff')
    await press($, 'ho-yes')
    await clock.advance(400)
    expect(b.sent).toEqual(['handoff'])
    expect(b.text).toBe('my draft')
  })

  describe('a pending handoff and a draft', () => {
    // The line copy_handoff.ps1 leaves: "<epoch ms> <note path>". `age` moves it into the past; `live` false removes it.
    function pending(on: any, clock: any) {
      const line = { age: 0, live: true }
      on('fs.read', async (_$: any, e: any) => {
        if (line.live && String(e.path).replace(/\\/g, '/') === HANDOFF_FILE) return { value: `${clock.now() - line.age} ${NOTE_FILE}` }
        throw new Error('missing')
      })
      return line
    }

    test('4a. a draft with /clear glued on is dropped, put back without it, and Max is told why', async ($: any, on: any) => {
      const { clock, toasts } = world(on)
      await clock.set(Date.UTC(2026, 9, 31))
      pending(on, clock)
      const b = typed(on, 'ok you know/clear')
      await submit($, 'ok you know/clear')
      expect(b.sent).toEqual([])
      expect(b.text).toBe('ok you know')
      expect(toasts.some(t => /handoff/i.test(t) && /text/i.test(t))).toBe(true)
      b.text = ''
      await clock.advance(250)
      expect(b.text).toBe('ok you know')
    })

    test('4b. a bare /clear, an ordinary prompt, a stale handoff and no handoff all go through as before', async ($: any, on: any) => {
      const { clock } = world(on)
      await clock.set(Date.UTC(2026, 9, 31))
      const line = pending(on, clock)
      const b = typed(on, '')
      await submit($, '/clear')
      await submit($, 'hello there')
      expect(b.sent).toEqual(['/clear', 'hello there'])
      line.age = 31000
      await submit($, 'mention /clear in passing')
      line.age = 0
      line.live = false
      await submit($, 'again /clear here')
      expect(b.sent).toEqual(['/clear', 'hello there', 'mention /clear in passing', 'again /clear here'])
    })
  })
})
