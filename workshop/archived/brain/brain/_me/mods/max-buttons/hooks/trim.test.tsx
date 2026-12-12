import { describe, expect, test } from 'claude-code/testing'
import { bulkFolder, cutPlan, cutSkills, registerTrim } from './trim'

const files: Record<string, string> = {
  '/m/trim/desc/Read.txt': 'Reads a file. Short.',
  '/m/trim/desc/Edit.txt': 'x'.repeat(5000),
  '/m/trim/sect/context_management.txt': '# Context management\nShort.',
}
const $ = { plugin: { root: '/m' }, fs: { read: async (p: string) => { if (!(p in files)) throw new Error('none'); return files[p] } } }
const hooks: Record<string, any> = {}
registerTrim((name: string, a: any, b?: any) => { hooks[name] = b ?? a })
const describeTool = (tool: string, description: string, isDeferred = false) =>
  hooks['tool.describe']($, { tool, isDeferred }, async () => ({ description, isDeferred }))
const compose = (sections: any[]) => hooks['prompt.compose']($, {}, async () => ({ sections }))

describe('second cut', () => {
  test('bulk folders are named, by relative and absolute path; other paths are not', () => {
    const ig = '# note\n*.zip\ndata/stocks/\nreceipts/\n'
    expect(bulkFolder(ig, 'C:\\Autotrade', 'data/stocks/*')).toBe('data/stocks/')
    expect(bulkFolder(ig, 'C:\\Autotrade', 'C:\\Autotrade\\data\\stocks\\a.csv')).toBe('data/stocks/')
    expect(bulkFolder(ig, 'C:\\Autotrade', 'tv-core/**/*.py')).toBeUndefined()
    expect(bulkFolder(ig, 'C:\\Autotrade', '')).toBeUndefined()
  })
  test('skill text and plans are cut only when long; a plan with no file named stays whole', () => {
    expect(cutSkills('short')).toBe('short')
    expect(cutSkills('x'.repeat(9000))).toContain('Skill tool')
    expect(cutSkills('x'.repeat(9000)).length).toBeLessThan(4200)
    const plan = 'Plan file: C:/p/a.md\n' + 'y'.repeat(9000)
    expect(cutPlan(plan)).toContain('Read it')
    expect(cutPlan('no file named ' + 'y'.repeat(9000)).length).toBeGreaterThan(9000)
  })
})

describe('trim', () => {
  test('a tool text is replaced only when the anchor matches and the new text is shorter', async () => {
    const engine = 'Reads a file from the local filesystem. ' + 'long '.repeat(100)
    expect((await describeTool('Read', engine)).description).toBe('Reads a file. Short.')
    const changed = 'The engine now words this differently. ' + 'long '.repeat(100)
    expect((await describeTool('Read', changed)).description).toBe(changed)
    const shortEdit = 'Performs exact string replacement in a file.'
    expect((await describeTool('Edit', shortEdit)).description).toBe(shortEdit)
  })

  test('deferral: named tools wait behind ToolSearch, Read and Bash never do', async () => {
    expect((await describeTool('Grep', 'other text')).isDeferred).toBe(true)
    expect((await describeTool('Read', 'other text')).isDeferred).toBe(false)
    expect((await describeTool('Bash', 'other text')).isDeferred).toBe(false)
    expect((await describeTool('ToolSearch', 'other text')).isDeferred).toBe(false)
  })

  test('sections: rewrites apply by anchor, the pronoun rule and every other section stay', async () => {
    const pronouns = { id: 'pronouns', text: 'use they/them' }
    const safety = { id: 'action_caution', text: 'confirm first' }
    const ctx = { id: 'context_management', text: '# Context management\n' + 'long '.repeat(100) }
    const r = await compose([pronouns, safety, ctx])
    expect(r.sections.map((s: any) => s.id)).toEqual(['pronouns', 'action_caution', 'context_management'])
    expect(r.sections[0].text).toBe('use they/them')
    expect(r.sections[1].text).toBe('confirm first')
    expect(r.sections[2].text).toBe('# Context management\nShort.')
  })

  test('a missing replacement file falls back to the engine text', async () => {
    const skill = 'Invoke a skill. ' + 'long '.repeat(50)
    expect((await describeTool('Skill', skill)).description).toBe(skill)
    const env = { id: 'env_info_simple', text: '# Environment\n' + 'long '.repeat(50) }
    expect((await compose([env])).sections[0].text).toBe(env.text)
  })
})
