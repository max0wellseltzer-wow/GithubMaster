import { describe, expect, test } from 'claude-code/testing'
import { routeFor, routeModel, fileNamesOpus } from './route'

describe('model routing', () => {
  test('table: opus kept, caller choice kept, fork untouched, general goes to sonnet', () => {
    expect(routeFor({ subagentType: 'edge-adversary', model: 'sonnet' })).toBe('opus')
    expect(routeFor({ subagentType: 'x-agent', model: 'sonnet' }, true)).toBe('opus')
    expect(routeFor({ subagentType: 'lean-worker', model: 'haiku' })).toBe('haiku')
    expect(routeFor({ subagentType: 'general-purpose' })).toBe('sonnet')
    expect(routeFor({ subagentType: 'general-purpose', model: 'inherit' })).toBe('sonnet')
    expect(routeFor({ subagentType: 'general-purpose', fork: true })).toBeUndefined()
    expect(routeFor({ subagentType: 'unknown-plugin-agent' })).toBeUndefined()
  })

  test('file lookup refuses odd names and reads the model line of a type file', async () => {
    const files: Record<string, string> = {
      'C:/Autotrade/.claude/agents/opus-one.md': '---\nname: opus-one\nmodel: opus\n---\nbody model: opus',
      'C:/Autotrade/.claude/agents/son-one.md': '---\nname: son-one\nmodel: sonnet\n---\nmodel: opus in the body',
    }
    const $ = { fs: { read: async (p: string) => { if (!(p in files)) throw new Error('none'); return files[p] } } }
    expect(await fileNamesOpus($, '../x')).toBe(false)
    expect(await fileNamesOpus($, 'opus-one')).toBe(true)
    expect(await fileNamesOpus($, 'son-one')).toBe(false)
    expect(await fileNamesOpus($, 'missing')).toBe(false)
  })

  test('routeModel rewrites the model a helper runs on', async () => {
    const $ = { fs: { read: async () => { throw new Error('none') } } }
    const run = (e: any) => routeModel($, e)
    expect(await run({ subagentType: 'general-purpose', parentModel: 'opus' })).toBe('sonnet')
    expect(await run({ subagentType: 'edge-adversary', model: 'sonnet' })).toBe('opus')
    expect(await run({ subagentType: 'lean-worker', model: 'haiku' })).toBe('haiku')
    expect(await run({ subagentType: 'general-purpose', fork: true })).toBeUndefined()
  })
})
