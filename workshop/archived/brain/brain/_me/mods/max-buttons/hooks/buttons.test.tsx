import { describe, expect, mock, test } from 'claude-code/testing'

const band = { plugin: 'max-buttons', surface: 'terminal', component: 'AbovePrompt',
  props: { hasSurvey: false, isWorking: false, maxRows: 8, bodyColumns: 160, scroll: {}, view: {} } } as any
const pane = ($: any, requestId: string) => $.ui.mount({ plugin: 'max-buttons', surface: 'terminal', component: 'Pane', requestId,
  props: { maxRows: 40, bodyColumns: 160, scroll: {}, view: {} } } as any)
const LIST = [
  { name: 'handoff', hidden: false, installed: true, description: 'write a note', dir: 'C:/h', family: 'Other', uses: 1 },
  { name: 'zeta', hidden: true, installed: false, description: 'in the library', dir: 'C:/lib/zeta', family: 'Other', uses: 0 },
]

function engine(on: any) {
  mock.store(on)
  mock.clock(on)
  const log: any = { runs: [], opens: [], fills: [], submits: [], toasts: [] }
  on('command.run', async (_$: any, e: any) => { log.runs.push(e.command); return { value: {} } })
  on('ui.open', async (_$: any, e: any) => { log.opens.push(e.id); return { value: {} } })
  on('ui.toast', async (_$: any, e: any) => { log.toasts.push(e.text ?? String(e)); return { value: undefined } })
  on('prompt.fill', async (_$: any, e: any) => { log.fills.push(e.text); return { isFilled: true } })
  on('prompt.submit', async (_$: any, e: any) => { log.submits.push(e.text); return { text: e.text } })
  on('fs.list', async (_$: any, e: any) => ({ value: /src$/.test(String(e.path))
    ? [{ name: 'b.txt', kind: 'file' }]
    : [{ name: 'src', kind: 'dir' }, { name: 'a.txt', kind: 'file' }] }))
  on('process.run', async () => ({ value: { stdout: JSON.stringify(LIST), stderr: '', exitCode: 0 } }))
  return log
}

describe('the band buttons', () => {
  test('model opens the menu, files and skills open their panes', async ($: any, on: any) => {
    const log = engine(on)
    const ui = await $.ui.mount(band)
    await ui.press({ key: 'model' })
    await ui.press({ key: 'files' })
    await ui.press({ key: 'skills' })
    expect(log.runs).toEqual(['model'])
    expect(log.opens).toEqual(['max-files', 'max-skills'])
  })

  test('handoff asks, submits once, and never clears the chat itself', async ($: any, on: any) => {
    const log = engine(on)
    let ui = await $.ui.mount(band)
    await ui.press({ key: 'handoff' })
    ui = await $.ui.mount(band)
    await ui.press({ key: 'ho-yes' })
    expect(log.submits).toEqual(['handoff'])
    expect(log.runs).toEqual([])
  })
})

describe('the panes', () => {
  test('files opens a folder, then inserts a file path', async ($: any, on: any) => {
    const log = engine(on)
    const ui = await pane($, 'max-files')
    await ui.press({ key: 'f-src' })
    await ui.press({ key: 'f-b.txt' })
    expect(log.fills).toEqual(['@src/b.txt '])
  })

  test('skills: an installed one fills /name, a library one fills its SKILL.md and has no shelve button', async ($: any, on: any) => {
    const log = engine(on)
    const ui = await pane($, 'max-skills')
    await ui.press({ key: 'p-handoff' })
    await ui.press({ key: 'p-zeta' })
    expect(log.fills).toEqual(['/handoff ', 'Read and follow C:/lib/zeta/SKILL.md '])
    expect(await ui.find({ key: 't-handoff' })).toBeDefined()
    expect(await ui.find({ key: 't-zeta' })).toBeUndefined()
  })
})
