import { describe, expect, mock, test } from 'claude-code/testing'
import { jump, report, seen, resetPlace } from './register'

// The test host has no transcript to scroll, so $.ui.scroll, toast and messages are stood in for here; the rest is the engine's.
function engine($: any, on: any, texts: string[], rows: [string, string, unknown][]) {
  mock.store(on)
  mock.clock(on)
  seen.clear()
  resetPlace()
  for (const [id, text, on_] of rows) { seen.set(id, text); report(id, on_) }
  const toasts: string[] = []
  const scrolled: string[] = []
  const fake = Object.create($, {
    ui: { value: {
      toast: (s: string) => { toasts.push(s) },
      scroll: async (a: any) => { scrolled.push(a.to.requestId); return {} },
    } },
    session: { value: { messages: async () => texts.map(text => ({ role: 'user', text, toolUses: [] })) } },
  })
  return { fake, toasts, scrolled }
}

describe('prev and next prompt', () => {
  test('next moves down after prev, though the newest row still reads as on screen', async ($: any, on: any) => {
    const { fake, toasts, scrolled } = engine($, on, ['one', 'two', 'three'],
      [['a', 'one', null], ['b', 'two', null], ['c', 'three', { first: 0, last: 3, of: 4 }]])
    await jump(fake, -1)
    expect(scrolled.at(-1)).toBe('b')
    await jump(fake, 1)
    expect(scrolled.at(-1)).toBe('c')
    expect(toasts.at(-1)).toBe('Prompt 3 of 3')
    await jump(fake, 1)
    expect(toasts.at(-1)).toBe('That was your last prompt')
  })

  test('a prompt sent twice is reached both times', async ($: any, on: any) => {
    const { fake, scrolled } = engine($, on, ['go', 'x', 'go'],
      [['a', 'go', null], ['b', 'x', null], ['c', 'go', { first: 0, last: 1, of: 2 }]])
    await jump(fake, -1)
    await jump(fake, -1)
    expect(scrolled).toEqual(['b', 'a'])
  })
})
