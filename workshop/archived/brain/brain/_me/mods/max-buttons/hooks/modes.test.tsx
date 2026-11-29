import { describe, expect, mock, test } from 'claude-code/testing'
import { cells, folderMap, keptGuardAt, mineFor, perStep, savedProfile, weekOf, weekReport } from './tools'

const band = { plugin: 'max-buttons', surface: 'terminal', component: 'AbovePrompt',
  props: { hasSurvey: false, isWorking: false, maxRows: 8, bodyColumns: 160, scroll: {}, view: {} } } as any
const press = ($: any, key: string) => $.ui.press({ plugin: 'max-buttons', key })
const done = { turnId: 'a', answer: 'done', durationMs: 1, isAborted: false, reason: 'answer' }
const step = { turnId: 'a', index: 0, model: 'opus', effort: 'high', messageCount: 3 }
const limit = (percentUsed: number) => ({ context: { tokens: 1000, window: 1000000 }, rateLimits: [{ kind: 'five_hour', percentUsed }], cost: { usd: 0 }, changed: [] })

function engine(on: any, kept: Record<string, unknown> = {}) {
  mock.clock(on)
  const toasts: string[] = []
  const steps: any[] = []
  const saved: Record<string, unknown> = { ...kept }
  on('store.get', async (_$: any, e: any) => ({ value: saved[e.key] }))
  on('store.set', async (_$: any, e: any) => { saved[e.key] = e.value; return { value: undefined } })
  on('ui.toast', async (_$: any, e: any) => { toasts.push(e.text ?? String(e)); return { value: undefined } })
  on('session.measure', async (_$: any, e: any) => ({ changed: e.changed }))
  on('turn.complete', async () => ({ text: '' }))
  on('turn.start', async (_$: any, e: any) => e)
  on('turn.step', async function* (_$: any, e: any) {
    steps.push({ model: e.model, effort: e.effort })
    return { turnId: e.turnId, index: e.index, answer: '', toolUses: [], stopReason: 'end_turn', usage: null }
  })
  return { toasts, steps, saved }
}
const reply = async ($: any) => { for await (const _ of $.turn.step(step)) { /* drain */ } }
const has = async (ui: any, text: string) => Boolean(await ui.find({ text }))

describe('profile', () => {
  test('sets both modes, shows custom after a change by hand, and Defaults keeps the safeguards', async ($: any, on: any) => {
    const { toasts } = engine(on)
    const ui = await $.ui.mount(band)
    expect(await has(ui, '🧰 Normal')).toBe(true)
    await press($, 'profile')
    await press($, 'q-test')
    expect(await has(ui, '🧰 Test run')).toBe(true)
    expect(await has(ui, '⚡ Lite')).toBe(true)
    expect(await has(ui, '📏 errors')).toBe(true)
    await press($, 'cap')
    expect(await has(ui, '🧰 custom')).toBe(true)
    await press($, 'look')
    await press($, 'helpers')
    await press($, 'profile')
    await press($, 'q-defaults')
    expect(await has(ui, '🧰 Normal')).toBe(true)
    expect(await has(ui, '🤖 helpers same')).toBe(true)
    expect(await has(ui, '🔒 look only')).toBe(true)
    expect(toasts.some(t => t.includes('Still on: 🔒 look only'))).toBe(true)
  })

  test('sets all four settings, and a change on helpers or effort no longer hides behind the name', async ($: any, on: any) => {
    engine(on)
    const ui = await $.ui.mount(band)
    await press($, 'profile')
    await press($, 'q-frugal')
    expect(await has(ui, '🤖 helpers sonnet')).toBe(true)
    await press($, 'profile')
    await press($, 'q-deep')
    expect(await has(ui, '💪 effort xhigh')).toBe(true)
    await press($, 'profile')
    await press($, 'q-normal')
    expect(await has(ui, '🧰 Normal')).toBe(true)
    await press($, 'helpers')
    expect(await has(ui, '🧰 custom')).toBe(true)
  })

  test('saves the current setup as Mine, and brings it back', async ($: any, on: any) => {
    const { saved } = engine(on)
    const ui = await $.ui.mount(band)
    await press($, 'cap')
    await press($, 'helpers')
    await press($, 'profile')
    await press($, 'q-save')
    expect(await has(ui, '🧰 Mine')).toBe(true)
    await press($, 'profile')
    await press($, 'q-defaults')
    expect(await has(ui, '🧰 Normal')).toBe(true)
    await press($, 'profile')
    await press($, 'q-mine')
    expect(await has(ui, '🧰 Mine')).toBe(true)
    expect(await has(ui, '📏 cap on')).toBe(true)
    expect(await has(ui, '🤖 helpers sonnet')).toBe(true)
    expect(String(saved.myProfile)).toContain('sonnet')
  })

})

const q = (on: any, box: { text: string }) => {
  on('prompt.read', async () => ({ value: { text: box.text, cursor: 0 } }))
  on('prompt.fill', async (_$: any, e: any) => { box.text = e.text; return { isFilled: true } })
}

describe('button inspirations', () => {
  test('Audit turns look only on, and leaving it turns off only what Audit turned on', async ($: any, on: any) => {
    const { toasts, saved } = engine(on)
    const ui = await $.ui.mount(band)
    await press($, 'profile')
    await press($, 'q-audit')
    expect(await has(ui, '🧰 Audit')).toBe(true)
    expect(await has(ui, '🔒 look only')).toBe(true)
    expect(await has(ui, '🤖 helpers sonnet')).toBe(true)
    expect(saved.lookOnly).toBe(true)
    await press($, 'profile')
    await press($, 'q-normal')
    expect(await has(ui, '🔒 can edit')).toBe(true)
    expect(toasts.some(t => t.includes('Audit had set it'))).toBe(true)
    await press($, 'look')
    expect(await has(ui, '🔒 look only')).toBe(true)
    await press($, 'profile')
    await press($, 'q-audit')
    await press($, 'profile')
    await press($, 'q-defaults')
    expect(await has(ui, '🔒 look only')).toBe(true)
  })

  test('a look only pressed during Audit becomes Max\'s own and stays', async ($: any, on: any) => {
    engine(on)
    const ui = await $.ui.mount(band)
    await press($, 'profile')
    await press($, 'q-audit')
    await press($, 'look')
    await press($, 'look')
    await press($, 'profile')
    await press($, 'q-normal')
    expect(await has(ui, '🔒 look only')).toBe(true)
  })

  test('1× Audit and 1× Deep take one press in the row, and everything comes back, 🔒 too', async ($: any, on: any) => {
    const { toasts } = engine(on)
    const ui = await $.ui.mount(band)
    await press($, 'profile')
    await press($, 'q1-audit')
    expect(await has(ui, '1× armed')).toBe(true)
    expect(await has(ui, '🔒 look only')).toBe(true)
    await $.turn.start({ turnId: 'a', text: 'x' })
    await $.turn.complete(done)
    expect(await has(ui, '🔒 can edit')).toBe(true)
    expect(await has(ui, '🧰 Normal')).toBe(true)
    expect(toasts.some(t => t.startsWith('1× One reply done'))).toBe(true)
    await press($, 'profile')
    await press($, 'q1-deep')
    expect(await has(ui, '💪 effort xhigh')).toBe(true)
    await press($, 'one')
    expect(await has(ui, '💪 effort session')).toBe(true)
  })

  test('the handoff button names the limit once the guard fired', async ($: any, on: any) => {
    engine(on)
    const ui = await $.ui.mount(band)
    expect(await has(ui, '📦 Handoff')).toBe(true)
    await press($, 'guard')
    await $.session.measure(limit(85))
    expect(await has(ui, '📦 Hand off before the limit')).toBe(true)
    await press($, 'handoff')
    expect(await has(ui, 'Are you sure?')).toBe(true)
  })

  test('hotkeys sit on ⚡, 🔒 and 1×, and are letters so typing a digit can never press one', async ($: any, on: any) => {
    engine(on)
    const ui = await $.ui.mount(band)
    await has(ui, '🔒')
    for (const [key, hotkey] of [['mode', 'm'], ['look', 'l'], ['one', 'o']]) {
      expect((await ui.find({ key })).props.hotkey).toBe(hotkey)
    }
  })

  test('Mine for a folder: deepest folder wins, case and slashes do not matter, siblings do not match', () => {
    const lab = { name: 'Mine', mode: 'full', cap: 'on', helpers: 'same', effort: 'xhigh' }
    const root = { name: 'Mine', mode: 'lite', cap: 'tight', helpers: 'sonnet', effort: 'session' }
    const map = { 'c:/autotrade': root, 'c:/autotrade/tv-lab': lab }
    expect(mineFor(map, 'C:\\Autotrade\\tv-lab\\x')).toBe(lab)
    expect(mineFor(map, 'C:\\Autotrade\\tv-harvest')).toBe(root)
    expect(mineFor(map, 'C:\\Autotrade2')).toBe(undefined)
  })

  test('saves and forgets this folder\'s Mine from the row, and it survives through the store', async ($: any, on: any) => {
    const { saved } = engine(on)
    on('session.cwd', async () => ({ value: 'C:\\Autotrade\\tv-lab' }))
    const ui = await $.ui.mount(band)
    await press($, 'profile')
    await press($, 'q-deep')
    await press($, 'profile')
    await press($, 'q-save-here')
    expect(JSON.parse(saved.minesByCwd as string)['c:/autotrade/tv-lab'].effort).toBe('xhigh')
    await press($, 'profile')
    expect(await has(ui, 'Mine for this folder')).toBe(true)
    await press($, 'q-forget-here')
    expect(saved.minesByCwd).toBe('{}')
  })

  test('cost preview says nothing measured rather than guess, and ranks what was measured', async () => {
    expect(perStep(undefined, 'agent:')).toBe('nothing measured yet')
    const said = perStep({ 'agent:sonnet': { n: 2, out: 2000, fresh: 0 }, 'agent:opus': { n: 2, out: 6000, fresh: 0 }, 'effort:low': { n: 1, out: 9, fresh: 0 } }, 'agent:')
    expect(said).toBe('opus 3k written per step (2 steps), sonnet 1k written per step (2 steps)')
  })

  test('🤖 and 💪 toasts carry the preview', async ($: any, on: any) => {
    const { toasts } = engine(on)
    const ui = await $.ui.mount(band)
    await has(ui, '🤖')
    await press($, 'helpers')
    await press($, 'effort')
    expect(toasts.filter(t => t.includes('Measured: nothing measured yet')).length).toBe(2)
  })

  test('⏰ appears past the line, sends once at the reset, and costs nothing until then', async ($: any, on: any) => {
    const clock = mock.clock(on)
    const toasts: string[] = []
    const saved: Record<string, unknown> = {}
    const sent: string[] = []
    const box = { text: 'carry on with the job' }
    q(on, box)
    on('store.get', async (_$: any, e: any) => ({ value: saved[e.key] }))
    on('store.set', async (_$: any, e: any) => { saved[e.key] = e.value; return { value: undefined } })
    on('ui.toast', async (_$: any, e: any) => { toasts.push(e.text ?? String(e)); return { value: undefined } })
    on('session.measure', async (_$: any, e: any) => ({ changed: e.changed }))
    on('prompt.submit', async (_$: any, e: any) => { sent.push(e.text); return { text: e.text } })
    const ui = await $.ui.mount(band)
    const resetsAt = new Date(clock.now() + 3600000).toISOString()
    const over = { ...limit(85), rateLimits: [{ kind: 'five_hour', percentUsed: 85, resetsAt }] }
    await has(ui, '🚧')
    expect(await has(ui, '⏰')).toBe(false)
    await press($, 'guard')
    await $.session.measure(over)
    expect(await has(ui, '⏰ wait for the reset')).toBe(true)
    await press($, 'wait')
    await press($, 'q-wait-send')
    expect(await has(ui, '⏰ waiting')).toBe(true)
    expect(box.text).toBe('')
    await clock.advance(3599000)
    expect(sent).toEqual([])
    await clock.advance(2000)
    expect(sent).toEqual(['carry on with the job'])
    expect(saved.waitPrompt).toBe('')
    await clock.advance(3600000)
    expect(sent.length).toBe(1)
  })

  test('cancelling ⏰ puts the prompt back and nothing goes out', async ($: any, on: any) => {
    const clock = mock.clock(on)
    const sent: string[] = []
    const box = { text: 'later please' }
    const saved: Record<string, unknown> = {}
    q(on, box)
    on('store.get', async (_$: any, e: any) => ({ value: saved[e.key] }))
    on('store.set', async (_$: any, e: any) => { saved[e.key] = e.value; return { value: undefined } })
    on('ui.toast', async () => ({ value: undefined }))
    on('session.measure', async (_$: any, e: any) => ({ changed: e.changed }))
    on('prompt.submit', async (_$: any, e: any) => { sent.push(e.text); return { text: e.text } })
    const ui = await $.ui.mount(band)
    const resetsAt = new Date(clock.now() + 60000).toISOString()
    await has(ui, '🚧')
    await press($, 'guard')
    await $.session.measure({ ...limit(85), rateLimits: [{ kind: 'five_hour', percentUsed: 85, resetsAt }] })
    await has(ui, '⏰ wait')
    await press($, 'wait')
    await press($, 'q-wait-send')
    await has(ui, '⏰ waiting')
    await press($, 'wait')
    expect(box.text).toBe('later please')
    await clock.advance(120000)
    expect(sent).toEqual([])
  })

  test('🎯 suggests from the box with one Haiku call and never switches', async ($: any, on: any) => {
    const { toasts } = engine(on)
    const box = { text: '' }
    const calls: any[] = []
    q(on, box)
    on('model.classify', async (_$: any, e: any) => { calls.push(e); return { value: 'easy' } })
    const ui = await $.ui.mount(band)
    await has(ui, '🎯')
    await press($, 'suggest')
    expect(calls.length).toBe(0)
    box.text = 'x'.repeat(5000)
    await press($, 'suggest')
    expect(calls.length).toBe(1)
    expect(calls[0].text.length).toBe(2000)
    expect(calls[0].options.model).toBe('haiku')
    expect(toasts.some(t => t.includes('easy') && t.includes('Nothing was switched'))).toBe(true)
    expect(await has(ui, '⚡ Full')).toBe(true)
  })

  test('steps never call the classifier: a reply spends no extra tokens', async ($: any, on: any) => {
    engine(on)
    let calls = 0
    on('model.classify', async () => { calls += 1; return { value: 'easy' } })
    await reply($)
    expect(calls).toBe(0)
  })

  test('a step\'s real usage reaches the stats, the preview and the report pane', async ($: any, on: any) => {
    const files: Record<string, string> = {}
    const toasts: string[] = []
    mock.clock(on)
    mock.store(on)
    on('fs.read', async (_$: any, e: any) => {
      const f = files[e.path.replace(/\\/g, '/')]
      if (f === undefined) throw new Error('missing')
      return { value: f }
    })
    on('fs.write', async (_$: any, e: any) => { files[e.path.replace(/\\/g, '/')] = e.text; return { value: undefined } })
    on('ui.toast', async (_$: any, e: any) => { toasts.push(e.text ?? String(e)); return { value: undefined } })
    on('ui.open', async () => ({ value: undefined }))
    on('turn.step', async function* (_$: any, e: any) {
      return { turnId: e.turnId, index: e.index, answer: '', toolUses: [], stopReason: 'end_turn',
        usage: { input_tokens: 100, output_tokens: 2000, cache_read_input_tokens: 5000, cache_creation_input_tokens: 0 } }
    })
    const ui = await $.ui.mount(band)
    await reply($)
    const stats = JSON.parse(files['C:/Users/Max/.claude/mods-data/max-buttons/cap_stats.json'])
    expect(stats.steps['effort:high']).toEqual({ n: 1, out: 2000, fresh: 100 })
    await has(ui, '💪')
    await press($, 'effort')
    expect(toasts.some(t => t.includes('high 2k written per step (1 steps)'))).toBe(true)
    await press($, 'profile')
    await press($, 'q-report')
    expect(files['C:/Users/Max/.claude/mods-data/max-buttons/weekly_report.txt'].includes('full 1')).toBe(true)
    const pane = await $.ui.mount({ plugin: 'max-buttons', surface: 'terminal', component: 'Pane', requestId: 'max-report', props: {} })
    expect(await has(pane, 'read from cache')).toBe(true)
  })

  test('after /clear a folder\'s Mine comes back, and a mode the guard dropped stays dropped', async ($: any, on: any) => {
    const { toasts } = engine(on)
    on('session.cwd', async () => ({ value: 'C:\\Autotrade\\tv-lab' }))
    on('session.end', async () => ({ sessionId: 'next' }))
    const ui = await $.ui.mount(band)
    await press($, 'profile')
    await press($, 'q-deep')
    await press($, 'profile')
    await press($, 'q-save-here')
    await press($, 'profile')
    await press($, 'q-frugal')
    await has(ui, '🧰 Frugal')
    await $.session.end({ reason: 'clear' })
    expect(await has(ui, '💪 effort xhigh')).toBe(true)
    expect(toasts.some(t => t.includes("This folder's Mine"))).toBe(true)
    await press($, 'guard')
    await $.session.measure(limit(85))
    expect(await has(ui, '⚡ Lite')).toBe(true)
    await $.session.end({ reason: 'clear' })
    expect(await has(ui, '⚡ Lite')).toBe(true)
    expect(await has(ui, '📏 cap on')).toBe(true)
  })

  test('weekly report: weeks start on Monday and every line reads from the counts', () => {
    expect(weekOf(Date.UTC(2026, 9, 30))).toBe('2026-10-26')
    expect(weekOf(Date.UTC(2026, 10, 1))).toBe('2026-10-26')
    expect(weekOf(Date.UTC(2026, 10, 2))).toBe('2026-11-02')
    const r = weekReport('2026-10-26', { mode_full: 3, mode_lite: 1, cut_on: 2, saved: 3000, opened: 1, guardFired: 2, guardDropped: 1, suggest: 1, suggest_easy: 1, suggestTok: 40, agent_sonnet: 5, effort_low: 1, fresh: 2000, cached: 9000, written: 1000 })
    for (const line of ['full 3, lite 1', 'on 2', 'Saved ~3k', 'back to 1', 'crossed the line 2 times', 'dropped Full 1 times', 'easy 1', '40 Haiku', 'sonnet 5', '9k read from cache']) {
      expect(r.includes(line)).toBe(true)
    }
  })
})

describe('budget guard', () => {
  test('off does nothing; on drops Full once, lets Max overrule, and goes back up with a toast', async ($: any, on: any) => {
    const { toasts, saved } = engine(on)
    const ui = await $.ui.mount(band)
    await $.session.measure(limit(85))
    expect(await has(ui, '⚡ Full')).toBe(true)
    await press($, 'guard')
    expect(await has(ui, '⚡ Lite')).toBe(true)
    await press($, 'mode') // Lite -> asks about Cheap
    await press($, 'q-no')
    await $.session.measure(limit(90))
    await $.session.measure(limit(20))
    expect(await has(ui, '⚡ Full')).toBe(true)
    expect(toasts.some(t => t.includes('let go'))).toBe(true)
    await $.session.measure(limit(85))
    expect(await has(ui, '⚡ Lite')).toBe(true)
    await press($, 'guard') // 80 -> 90, so 85% is under the line again
    expect(await has(ui, '🚧 guard 90%')).toBe(true)
    expect(await has(ui, '⚡ Full')).toBe(true)
    expect(saved.guardAt).toBe(90)
  })

  test('steps 80, 90, 70, off; names the limit; ⚡ Back to Full overrules it and it stays overruled', async ($: any, on: any) => {
    const { toasts } = engine(on)
    const ui = await $.ui.mount(band)
    await press($, 'guard')
    await press($, 'guard')
    await press($, 'guard')
    expect(await has(ui, '🚧 guard 70%')).toBe(true)
    await press($, 'guard')
    expect(await has(ui, '🚧 guard off')).toBe(true)
    await press($, 'guard')
    await $.session.measure(limit(85))
    expect(toasts.some(t => t.includes('5h limit at 85%') && t.includes('Back to Full'))).toBe(true)
    expect(await has(ui, '⚡ Lite')).toBe(true)
    await press($, 'mode')
    await press($, 'q-full')
    expect(await has(ui, '⚡ Full')).toBe(true)
    await $.session.measure(limit(90))
    expect(await has(ui, '⚡ Full')).toBe(true)
  })

  test('while it holds Lite, helpers on same go out on Sonnet', async ($: any, on: any) => {
    engine(on)
    const seen: any[] = []
    on('agent.spawn', async (_$: any, e: any) => { seen.push(e.model); return { model: e.model ?? 'opus', agentId: 'a1' } })
    await $.ui.mount(band)
    await press($, 'guard')
    await $.session.measure(limit(85))
    await $.agent.spawn({ prompt: 'x', description: 'x', subagentType: 'general-purpose', parentModel: 'opus' })
    expect(seen).toEqual(['sonnet'])
  })

  test('general-purpose goes to lean-worker unless the job names the web, MCP or nested agents, or the agent file is missing', async ($: any, on: any) => {
    engine(on)
    const seen: string[] = []
    let there = true
    on('fs.exists', async () => ({ value: there }))
    on('agent.spawn', async (_$: any, e: any) => { seen.push(e.subagentType); return { model: e.model ?? 'opus', agentId: 'a1' } })
    const go = (prompt: string, subagentType = 'general-purpose') => $.agent.spawn({ prompt, description: 'x', subagentType, parentModel: 'opus' })
    await go('fix the failing test in tv-core')
    await go('search the web for the current price')
    await go('spawn three agents, one per project')
    await go('find the bug', 'Explore')
    there = false
    await go('fix the failing test in tv-core')
    expect(seen).toEqual(['lean-worker', 'general-purpose', 'general-purpose', 'Explore', 'general-purpose'])
  })

  test('an old saved guardOn comes back as 80%; a saved guardAt wins', async () => {
    expect(keptGuardAt(undefined, true)).toBe(80)
    expect(keptGuardAt(undefined, undefined)).toBe(0)
    expect(keptGuardAt(70, true)).toBe(70)
    expect(keptGuardAt(0, true)).toBe(0)
  })

  test('leaves a mode Max picked by hand alone, on the way down and up', async ($: any, on: any) => {
    engine(on)
    const ui = await $.ui.mount(band)
    await press($, 'guard')
    await press($, 'mode')
    await press($, 'q-on') // Lite until switched back
    await $.session.measure(limit(85))
    await $.session.measure(limit(20))
    expect(await has(ui, '⚡ Lite')).toBe(true)
  })

  test('1× stays honest with it: it let go during the reply, or Max overruled it for one reply', async ($: any, on: any) => {
    engine(on)
    const ui = await $.ui.mount(band)
    await press($, 'guard')
    await $.session.measure(limit(85))
    await press($, 'one')
    await $.turn.start({ turnId: 'a', prompt: 'go' })
    await $.session.measure(limit(20))
    await $.turn.complete(done)
    expect(await has(ui, '⚡ Full')).toBe(true)
    await $.session.measure(limit(85))
    await press($, 'one')
    await press($, 'mode')
    await press($, 'q-full')
    await $.turn.start({ turnId: 'b', prompt: 'go' })
    await $.turn.complete(done)
    expect(await has(ui, '⚡ Lite')).toBe(true)
    await $.session.measure(limit(20))
    expect(await has(ui, '⚡ Full')).toBe(true)
  })
})

describe('helpers', () => {
  const spawn = { prompt: 'x', description: 'x', subagentType: 'general-purpose', parentModel: 'opus' }
  test('same leaves the model, sonnet and haiku lower it but never raise it, off refuses', async ($: any, on: any) => {
    engine(on)
    const seen: any[] = []
    on('agent.spawn', async (_$: any, e: any) => { seen.push(e.model); return { model: e.model ?? 'opus', agentId: 'a1' } })
    await $.ui.mount(band)
    await $.agent.spawn(spawn)
    await press($, 'helpers')
    await $.agent.spawn(spawn)
    await $.agent.spawn({ ...spawn, model: 'haiku' })
    await $.agent.spawn({ ...spawn, parentModel: 'claude-haiku-5-5' })
    await $.agent.spawn({ ...spawn, subagentType: 'Explore' })
    await $.agent.spawn({ ...spawn, subagentType: 'Explore', model: 'opus' })
    expect(seen).toEqual([undefined, 'sonnet', 'haiku', undefined, undefined, 'sonnet'])
    await press($, 'helpers')
    seen.length = 0
    await $.agent.spawn(spawn)
    await $.agent.spawn({ ...spawn, model: 'sonnet' })
    await $.agent.spawn({ ...spawn, subagentType: 'Explore' })
    expect(seen).toEqual(['haiku', 'haiku', 'haiku'])
    await press($, 'helpers')
    const refused: any = await $.agent.spawn(spawn)
    expect(refused.deny.includes('🤖')).toBe(true)
    expect(seen.length).toBe(3)
  })
})

describe('look only', () => {
  const blocked = async ($: any, input: any) => {
    const r: any = await $.tool.call({ tool_use_id: 'x', ...input }).catch((err: any) => ({ deny: String(err?.message ?? err) }))
    return Boolean(r?.deny)
  }
  test('blocks edits, orders and shell writes; lets reads, the handoff note and quiet redirects through', async ($: any, on: any) => {
    engine(on)
    const answer = async () => ({ result: { stdout: 'ok', stderr: '', interrupted: false }, text: 'ok' })
    for (const tool of ['Bash', 'PowerShell', 'Edit', 'Write', 'Read', 'Artifact', 'mcp__mt5__place_order', 'mcp__mt5__get_orders', 'mcp__mt5__positions_close', 'mcp__claude_ai_Claude_Docs__update', 'mcp__claude_ai_Claude_Docs__read']) on('tool.call', { tool }, answer)
    await $.ui.mount(band)
    const write = { tool: 'Write', file_path: 'C:/Autotrade/x.py', content: 'x' }
    expect(await blocked($, write)).toBe(false)
    await press($, 'look')
    const sh = (command: string) => ({ tool: 'Bash', command })
    for (const bad of [write, { tool: 'Edit', file_path: 'a.py', old_string: 'a', new_string: 'b' }, { tool: 'mcp__mt5__place_order' },
      sh('python -m exec run myplan'), sh('cd tv-exec && python -m exec kill now'), sh('echo x > a.txt'), sh('git push'),
      sh('rm a.txt'), { tool: 'PowerShell', command: 'Set-Content a.txt x' }, sh('curl -X POST https://x/v2/orders'),
      sh('git -C tv-exec push'), sh('git tag v1'), sh('git branch -D old'), sh('gh issue comment 41 --body hi'), sh('gh pr create'),
      sh('gh api repos/x/issues -f title=y'), sh('curl -d x https://a'), sh('bash -c "rm a.txt"'), sh(`python -c "open('a','w')"`),
      sh('find . -name x -delete'), sh('pip install x'), sh('ls | xargs rm'), { tool: 'PowerShell', command: 'ri a.txt' },
      { tool: 'PowerShell', command: 'ls | ForEach-Object { Remove-Item $_ }' }, { tool: 'PowerShell', command: 'Stop-Process -Id 5' },
      { tool: 'Artifact', file_path: 'a.html' }, { tool: 'Artifact', action: 'delete', url: 'u' },
      { tool: 'mcp__mt5__positions_close' }, { tool: 'mcp__claude_ai_Claude_Docs__update' }]) {
      expect(await blocked($, bad)).toBe(true)
    }
    for (const fine of [{ tool: 'Read', file_path: 'a.py' }, { tool: 'Write', file_path: 'C:\\Autotrade\\brain\\handoffs\\n.md', content: 'x' },
      sh('python -m exec status'), sh('ls 2>/dev/null'), sh('git status 2>&1'), sh('git log --oneline'),
      sh('grep rm a.txt'), sh('echo "a > b"'), sh('git log --format="%h > %s"'), sh(`python -c "print(1 > 0)"`), sh('git tag -l'), sh('git stash list'),
      sh('gh issue view 41'), sh('curl https://a'), { tool: 'Artifact', action: 'read', url: 'u' },
      { tool: 'mcp__mt5__get_orders' }, { tool: 'mcp__claude_ai_Claude_Docs__read' },
      { tool: 'PowerShell', command: 'Get-ChildItem | Where-Object { $_.Length -gt 1 } 2>$null' }]) {
      expect(await blocked($, fine)).toBe(false)
    }
    expect(await blocked($, { ...write, agentId: 'helper' })).toBe(true)
    await press($, 'look')
    expect(await blocked($, write)).toBe(false)
  })

  test('stays on across a /clear; helpers and effort do not', async ($: any, on: any) => {
    engine(on)
    on('session.end', async () => ({ sessionId: 'next' }))
    const ui = await $.ui.mount(band)
    await press($, 'look')
    await press($, 'helpers')
    await press($, 'effort')
    await $.session.end({ reason: 'clear' })
    expect(await has(ui, '🔒 look only')).toBe(true)
    expect(await has(ui, '🤖 helpers same')).toBe(true)
    expect(await has(ui, '💪 effort session')).toBe(true)
  })
})

describe('effort', () => {
  test('steps through the levels, shows what the session uses, and Lite stays on low', async ($: any, on: any) => {
    const { steps } = engine(on)
    const ui = await $.ui.mount(band)
    await reply($)
    expect(await has(ui, '💪 effort session: high')).toBe(true)
    for (const label of ['low', 'medium', 'high', 'xhigh', 'max']) {
      await press($, 'effort')
      expect(await has(ui, `💪 effort ${label}`)).toBe(true)
    }
    await reply($)
    await press($, 'mode')
    await press($, 'q-on')
    expect(await has(ui, '💪 effort low (⚡)')).toBe(true)
    await reply($)
    expect(steps.map(s => s.effort)).toEqual(['high', 'max', 'low'])
  })
})

describe('handoff note', () => {
  const SEND = 'C:/Users/Max/.claude/handoff_send'
  const key = (path: string) => path.replace(/\\/g, '/')
  function host(on: any, files: Record<string, string>) {
    mock.store(on)
    const clock = mock.clock(on)
    const sent: string[] = []
    on('fs.read', async (_$: any, e: any) => {
      if (files[key(e.path)] === undefined) throw new Error('missing')
      return { value: files[key(e.path)] }
    })
    on('fs.write', async (_$: any, e: any) => { files[key(e.path)] = e.text; return { value: undefined } })
    on('prompt.submit', async (_$: any, e: any) => { sent.push(e.text); return { text: e.text } })
    on('session.end', async () => ({ sessionId: 'next' }))
    return { clock, sent }
  }

  test('a /clear sends the whole note once and tells the script it was taken', async ($: any, on: any) => {
    const files: Record<string, string> = {}
    const { clock, sent } = host(on, files)
    await $.ui.mount(band)
    files[SEND] = `${clock.now()} C:/n.md`
    files['C:/n.md'] = '\uFEFF# Handoff\n\nline two\n'
    await $.session.end({ reason: 'clear' })
    expect(files[SEND]).toBe('')
    await clock.advance(1000)
    expect(sent).toEqual(['# Handoff\n\nline two'])
    await $.session.end({ reason: 'clear' })
    await clock.advance(1000)
    expect(sent.length).toBe(1)
  })

  test('sends nothing for another ending, an old request or a missing note, and leaves the request for the script', async ($: any, on: any) => {
    const files: Record<string, string> = {}
    const { clock, sent } = host(on, files)
    await $.ui.mount(band)
    const t = clock.now()
    files['C:/n.md'] = 'note'
    files[SEND] = `${t} C:/n.md`
    await $.session.end({ reason: 'prompt_input_exit' })
    files[SEND] = `${t - 31000} C:/n.md`
    await $.session.end({ reason: 'clear' })
    files[SEND] = `${t} C:/gone.md`
    await $.session.end({ reason: 'clear' })
    await clock.advance(5000)
    expect(sent).toEqual([])
    expect(files[SEND]).toBe(`${t} C:/gone.md`)
  })
})

describe('next reply only', () => {
  test('changes last one started reply, then everything goes back', async ($: any, on: any) => {
    const { steps, toasts } = engine(on)
    const ui = await $.ui.mount(band)
    await press($, 'one')
    expect(await has(ui, '1× armed (cancel)')).toBe(true)
    await press($, 'helpers')
    await press($, 'effort')
    await press($, 'cap')
    expect(await has(ui, '1× armed: 📏 on · 🤖 sonnet · 💪 low')).toBe(true)
    // A reply already running when it was armed doesn't use it up.
    await $.turn.complete(done)
    expect(await has(ui, '1× armed:')).toBe(true)
    await $.turn.start({ turnId: 'a', prompt: 'go' })
    await reply($)
    await $.turn.complete(done)
    expect(steps[0].effort).toBe('low')
    expect(await has(ui, '1× next reply')).toBe(true)
    expect(await has(ui, '🤖 helpers same')).toBe(true)
    expect(await has(ui, '💪 effort session')).toBe(true)
    expect(await has(ui, '📏 auto: on')).toBe(true)
    expect(toasts.some(t => t.includes('back as they were') && t.includes('🤖 sonnet'))).toBe(true)
  })

  test('says so when nothing was changed for the reply', async ($: any, on: any) => {
    const { toasts } = engine(on)
    await $.ui.mount(band)
    await press($, 'one')
    await $.turn.start({ turnId: 'a', prompt: 'go' })
    await $.turn.complete(done)
    expect(toasts.some(t => t.includes('nothing had been changed'))).toBe(true)
  })

  test('pressing it again cancels and puts things back', async ($: any, on: any) => {
    engine(on)
    const ui = await $.ui.mount(band)
    await press($, 'one')
    await press($, 'helpers')
    await press($, 'one')
    expect(await has(ui, '🤖 helpers same')).toBe(true)
    expect(await has(ui, '1× next reply')).toBe(true)
  })
})

describe('a band that holds still', () => {
  const width = async (ui: any, key: string) => cells(String((await ui.find({ key })).props.label))
  test('every mode keeps one width through its whole cycle, so a press moves nothing', async ($: any, on: any) => {
    engine(on)
    const ui = await $.ui.mount(band)
    for (const [key, presses] of [['cap', 5], ['effort', 6], ['helpers', 4], ['guard', 4], ['look', 2], ['one', 2], ['memo', 2]] as const) {
      await has(ui, 'Model')
      const start = await width(ui, key)
      for (let i = 0; i < presses; i++) {
        await press($, key)
        await has(ui, 'Model')
        expect(await width(ui, key)).toBe(start)
      }
    }
  })
  test('two presses before a redraw both count', async ($: any, on: any) => {
    engine(on)
    const ui = await $.ui.mount(band)
    await has(ui, 'effort session')
    await Promise.all([press($, 'effort'), press($, 'effort')])
    expect(await has(ui, 'effort medium')).toBe(true)
  })
  test('a double press on a question runs its job once', async ($: any, on: any) => {
    const { toasts } = engine(on)
    const ui = await $.ui.mount(band)
    await has(ui, 'Model')
    await press($, 'profile')
    await has(ui, 'Frugal')
    await Promise.all([press($, 'q-frugal'), press($, 'q-frugal')])
    await has(ui, 'Model')
    expect(toasts.filter(t => t.includes('Frugal')).length).toBe(1)
  })
  test('the meter stays above a question', async ($: any, on: any) => {
    engine(on)
    const ui = await $.ui.mount(band)
    await has(ui, 'Model')
    await press($, 'look')
    await has(ui, 'look only: edits')
    await press($, 'compact')
    expect(await has(ui, 'Compact anyway')).toBe(true)
    expect(await has(ui, 'look only: edits')).toBe(true)
  })
  test('bad stored JSON reads as nothing saved', () => {
    expect(savedProfile('{broken')).toBeUndefined()
    expect(savedProfile('[]')).toBeUndefined()
    expect(savedProfile('{"name":"Mine","mode":"lite"}')?.mode).toBe('lite')
    expect(folderMap('{broken')).toEqual({})
    expect(folderMap('[1]')).toEqual({})
  })
})
