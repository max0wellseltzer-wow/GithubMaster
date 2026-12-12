import { atom, read, update } from 'claude-code'
import type { Register } from 'claude-code'
import { answerHandoffAsk, limitPast, longAsk, meter, question, registerTools, submitKeep, toast, toolButtons, turnDone } from './tools'
import { registerMemo } from './memo'
import { registerTrim } from './trim'

const P = 'max-buttons'
const SKILLS = 'max-skills'
const FILES = 'max-files'
// Prompt rows Max typed that have been drawn: id -> text, and which of them the window shows now.
// Rows are drawn in no fixed order (scrolling up draws older ones), so the order comes from the transcript.
// Plain variables: a render hook may not write state.
export const seen = new Map<string, string>()
const visible = new Set<string>()
const dir = atom({ plugin: 'max-buttons', key: 'dir' } as const, '.')
const letter = atom({ plugin: 'max-buttons', key: 'letter' } as const, '')
const page = atom({ plugin: 'max-buttons', key: 'page' } as const, 0)
const tick = atom({ plugin: 'max-buttons', key: 'tick' } as const, 0)
const view = atom({ plugin: 'max-buttons', key: 'view' } as const, 'all')
const query = atom({ plugin: 'max-buttons', key: 'query' } as const, '')
const sort = atom({ plugin: 'max-buttons', key: 'sort' } as const, 'az')
const fam = atom({ plugin: 'max-buttons', key: 'fam' } as const, '')
const opened = atom({ plugin: 'max-buttons', key: 'opened' } as const, '')
const handoff = atom({ plugin: 'max-buttons', key: 'handoff' } as const, '')
const PER_PAGE = 15
const LETTERS = 'abcdefghijklmnopqrstuvwxyz'.split('')

// The shelf lives in the skill library (not this session's mod folder), so the panel and Claude use one tool.
const SHELF = 'C:/Autotrade/skill-library/skill-shelf/shelf.py'
type Row = { name: string; hidden: boolean; installed: boolean; description: string; dir: string; family: string; uses: number }
// Plain variable: a render hook may not write state. Refilled when `tick` moves.
let cache: { tick: number; rows: Row[] } | null = null

async function rows($: any, t: number): Promise<Row[]> {
  if (cache && cache.tick === t) return cache.rows
  let out: Row[] = []
  try {
    const r = await $.process.run(['python', SHELF, 'list', '--json'], { timeoutMs: 60000 })
    out = JSON.parse(r.stdout)
  } catch {
    out = (await $.command.list()).filter((c: any) => c.source !== 'builtin')
      .map((c: any) => ({ name: c.name, hidden: false, installed: true, description: c.description || '', dir: '', family: 'Other', uses: 0 }))
  }
  cache = { tick: t, rows: out }
  return out
}

async function shelf($: any, verb: 'hide' | 'show', name: string) {
  const r = await $.process.run(['python', SHELF, verb, name])
  toast($, (r.stdout || r.stderr).trim() || `${verb} ${name}: exit ${r.exitCode}`)
  // Flip the row in place and keep the cache: listing all skills again takes seconds.
  const row = cache?.rows.find(c => c.name === name)
  if (r.exitCode === 0 && row) row.hidden = verb === 'hide'
  const n = (await read($, tick)) + 1
  if (cache && r.exitCode === 0) cache.tick = n
  await update($, tick, () => n)
}

const key = (s: string) => s.trim().replace(/\s+/g, ' ').slice(0, 80)
// The prompt the buttons move from. onScreen is re-reported only for rows at the window's edges, so `visible` goes
// stale after a long move (it kept the newest prompt, and Next always said "last prompt"): a jump and a new turn reset
// it, and `cur` moves only when it leaves the window.
let cur = ''

export function resetPlace() {
  cur = ''
  visible.clear()
}

export function report(id: string, on: unknown) {
  if (on) {
    visible.add(id)
    if (!visible.has(cur)) cur = id
  } else if (on === null) {
    visible.delete(id)
    if (id === cur) cur = [...visible].at(-1) ?? cur
  }
}

export async function jump($: any, step: number) {
  const msgs: any[] = await $.session.messages().catch(() => [])
  const order = (Array.isArray(msgs) ? msgs : [])
    .filter(m => m.role === 'user' && !(m.toolResults && m.toolResults.length) && m.text)
    .map(m => key(m.text))
  // Same text sent twice: rows take its places in draw order, the latest places when only some are drawn.
  const places = new Map<string, number[]>()
  order.forEach((k, n) => places.set(k, [...(places.get(k) ?? []), n]))
  const drawn = new Map<string, number>()
  for (const t of seen.values()) drawn.set(key(t), (drawn.get(key(t)) ?? 0) + 1)
  const used = new Map<string, number>()
  // Each drawn prompt row with its place in the transcript, oldest first.
  const rowsAt = [...seen].map(([id, t]) => {
    const k = key(t)
    const i = used.get(k) ?? 0
    used.set(k, i + 1)
    return { id, n: (places.get(k) ?? []).slice(-(drawn.get(k) ?? 1))[i] ?? -1 }
  }).filter(r => r.n >= 0).sort((a, b) => a.n - b.n)
  if (rowsAt.length === 0) return toast($, 'No prompts drawn yet: scroll up once, then try again')
  const here = rowsAt.find(r => r.id === cur)
  const from = here ? here.n : order.length
  // A current prompt already scrolled out of view is the first one to go back to.
  const back = here && !visible.has(here.id) ? from + 1 : from
  const target = step < 0 ? [...rowsAt].reverse().find(r => r.n < back) : rowsAt.find(r => r.n > from)
  if (!target) return toast($, step < 0 ? 'Oldest drawn prompt: scroll up to draw older ones' : 'That was your last prompt')
  const r = await $.ui.scroll({ to: { requestId: target.id }, block: 'start' })
  if (r && 'deny' in r && r.deny) return toast($, `Can't scroll: ${r.deny}`)
  cur = target.id
  visible.clear()
  visible.add(target.id)
  toast($, `Prompt ${target.n + 1} of ${order.length}`)
}

export const register: Register = on => {
  registerMemo(on)
  registerTools(on, resetPlace)
  registerTrim(on)
  on('ui.render', { component: 'UserMessage' }, async ($, e, next) => {
    // A resumed session's older prompts carry no stamp ('unclassified'); they are Max's too.
    const k = e.props.origin.kind
    if (k === 'composer' || k === 'unclassified') {
      seen.set(e.requestId, e.props.text)
      report(e.requestId, e.props.onScreen)
    }
    return next(e)
  })


  // The /handoff skill starts brain/copy_handoff.ps1, which clears and pastes. Clearing here too would end the new chat.
  on('turn.complete', async ($, e, next) => {
    const r = await next(e)
    if (e.agentId !== undefined) return r
    await turnDone($)
    await longAsk($).catch(() => undefined)
    if ((await read($, handoff)) === 'waiting') await update($, handoff, () => '')
    await answerHandoffAsk($).catch(() => false)
    return r
  })

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    if (e.props.hasSurvey) return next(e)
    const els = $.ui.resolve(e)
    const { Box, Button, Text } = els
    const ho = await read($, handoff)
    const gauge = await meter($, els)
    // The meter stays on top whatever the row below asks, so the band doesn't jump.
    const q = await question($, els)
    if (q) return <Box flexDirection="column">{gauge}{q}</Box>
    if (ho === 'confirm') {
      return (
        <Box flexDirection="column">
          {gauge}
          <Text>Are you sure? Claude writes the handoff, then /clear ends this chat and a new one starts from the note.</Text>
          <Box flexDirection="row" gap={1} flexWrap="wrap">
            <Button key="ho-yes" label="Yes, hand off" onPress={async () => {
              let go = false
              await update($, handoff, (v: string) => {
                go = v === 'confirm'
                return go ? 'waiting' : v
              })
              // A draft in the box stays: the submit must not take it with it.
              if (go) await submitKeep($, 'handoff')
            }} />
            <Button key="ho-no" label="Cancel" onPress={() => update($, handoff, () => '')} />
          </Box>
        </Box>
      )
    }
    const { actions, modes } = await toolButtons($, els)
    return (
      <Box flexDirection="column">
        {gauge}
        <Box flexDirection="row" gap={1} flexWrap="wrap">
          <Button key="model" label="▼ Model" onPress={() => void $.command.run({ command: 'model' })} />
          <Button key="up" label="↑ Prev prompt" onPress={() => jump($, -1)} />
          <Button key="down" label="↓ Next prompt" onPress={() => jump($, 1)} />
          <Button key="files" label="📁 Files" onPress={() => $.ui.open({ id: FILES, title: 'Files' })} />
          <Button key="skills" label="★ Skills" onPress={() => $.ui.open({ id: SKILLS, title: 'Skills' })} />
          {actions}
          {ho === 'waiting'
            ? <Button key="handoff" label="📦 writing handoff… (cancel)" onPress={() => update($, handoff, () => '')} />
            : <Button key="handoff" label={(await limitPast($)) ? '📦 Hand off before the limit' : '📦 Handoff'} onPress={() => update($, handoff, () => 'confirm')} />}
        </Box>
        <Box flexDirection="row" gap={1} flexWrap="wrap">{modes}</Box>
      </Box>
    )
  })

  on('ui.render', { component: 'Pane', requestId: FILES }, async ($, e) => {
    const { Box, Text, Button } = $.ui.resolve(e)
    const here = await read($, dir)
    const entries: any[] = await $.fs.list(here).catch(() => [])
    const join = (n: string) => (here === '.' ? n : `${here}/${n}`)
    const up = here.includes('/') ? here.slice(0, here.lastIndexOf('/')) : '.'
    return (
      <Box flexDirection="column">
        <Text dimColor>{here} — click a folder to open, a file to insert @path</Text>
        {here !== '.' && <Button key="up" label=".. (up)" onPress={() => update($, dir, () => up)} />}
        {entries.slice(0, 60).map((f: any) => {
          const name = typeof f === 'string' ? f : f.name
          const isDir = typeof f !== 'string' && f.kind === 'dir'
          return (
            <Button
              key={`f-${name}`}
              label={isDir ? `▸ ${name}/` : `  ${name}`}
              onPress={() =>
                isDir
                  ? update($, dir, () => join(name))
                  : $.prompt.fill({ text: `@${join(name)} `, mode: 'insert' })
              }
            />
          )
        })}
      </Box>
    )
  })

  on('ui.render', { component: 'Pane', requestId: SKILLS }, async ($, e) => {
    const els = $.ui.resolve(e)
    const { Box, Text, Button } = els
    // Only the terminal and desktop tables carry a text field.
    const Input = 'Input' in els ? els.Input : undefined
    const l = await read($, letter)
    const p = await read($, page)
    const t = await read($, tick)
    const v = await read($, view)
    const q = await read($, query)
    const so = await read($, sort)
    const f = await read($, fam)
    const op = await read($, opened)
    const lib = await rows($, t)
    const nHidden = lib.filter(c => c.hidden).length
    const inView = (c: Row) => v === 'all' || (v === 'hidden') === c.hidden
    const words = q.toLowerCase().split(/\s+/).filter(Boolean)
    // A search ignores the letter and the section, so a typed word always finds the skill.
    let all = lib.filter(inView)
    if (words.length) {
      all = all.filter(c => words.every(w => `${c.name} ${c.description}`.toLowerCase().includes(w)))
      const w0 = words[0] ?? ''
      all.sort((a, b) => Number(!a.name.includes(w0)) - Number(!b.name.includes(w0)))
    } else if (so === 'az') all = all.filter(c => c.name.startsWith(l))
    else if (so === 'fam') all = f ? all.filter(c => c.family === f) : []
    else if (so === 'used') all = all.filter(c => c.uses > 0).sort((a, b) => b.uses - a.uses)
    const families = [...new Set(lib.map(c => c.family))].sort()
    // Every choice starts again at page 1.
    const go = (fn: () => Promise<unknown>) => async () => {
      await fn()
      await update($, page, () => 0)
    }
    const setSort = (x: string) => go(() => update($, sort, () => x))
    const setView = (x: string) => go(() => update($, view, () => x))
    const setQuery = (x: string) => go(() => update($, query, () => x))
    const setLetter = (x: string) => go(() => update($, letter, () => x))
    const setFam = (x: string) => go(() => update($, fam, () => x))
    const shown = all.slice(p * PER_PAGE, (p + 1) * PER_PAGE)
    const where = op ? lib.find(c => c.name === op)?.dir : ''
    const files: any[] = where ? await $.fs.list(where).catch(() => []) : []
    const tab = (k: string, lab: string, cur: string, to: (x: string) => () => Promise<void>) => (
      <Button key={`tab-${k}`} label={cur === k ? `[${lab}]` : lab} onPress={to(k)} />
    )
    const listing = words.length > 0 || so !== 'fam' || f !== ''
    return (
      <Box flexDirection="column">
        {Input && (
          <Input key="q" label="🔍" placeholder="search skill names and descriptions" value={q} submitLabel="search"
            onInput={(x: string) => void setQuery(x)()} onSubmit={(x: string) => void setQuery(x)()} />
        )}
        <Box flexDirection="row" gap={1}>
          <Text dimColor>Organize:</Text>
          {tab('az', 'A–Z', so, setSort)}
          {tab('fam', 'Sections', so, setSort)}
          {tab('used', 'Most used (14 d)', so, setSort)}
          {q !== '' && <Button key="clear" label="✕ clear search" onPress={setQuery('')} />}
        </Box>
        <Box flexDirection="row" gap={1}>
          <Text dimColor>Show:</Text>
          {tab('all', `All ${lib.length}`, v, setView)}
          {tab('shown', `Listed ${lib.length - nHidden}`, v, setView)}
          {tab('hidden', `Library ${nHidden}`, v, setView)}
        </Box>
        {!words.length && so === 'az' && (
          <Box flexDirection="row" flexWrap="wrap">
            <Button key="all" label="all" onPress={setLetter('')} />
            {LETTERS.map(x => <Button key={`l-${x}`} label={x} onPress={setLetter(x)} />)}
          </Box>
        )}
        {!words.length && so === 'fam' && f === '' && families.map(x => (
          <Button key={`fam-${x}`} label={`▸ ${x} (${lib.filter(c => c.family === x && inView(c)).length})`}
            onPress={setFam(x)} />
        ))}
        {!words.length && so === 'fam' && f !== '' && (
          <Button key="fam-back" label={`◀ all sections   (now: ${f})`} onPress={setFam('')} />
        )}
        {listing && (
          <Text dimColor>
            {all.length} skills — page {p + 1}/{Math.max(1, Math.ceil(all.length / PER_PAGE))}. Library = not installed; click one to have Claude read it.
          </Text>
        )}
        {shown.map(c => (
          <Box key={`s-${c.name}`} flexDirection="column">
            <Box flexDirection="row" gap={1}>
              {/* A library skill is not installed, so /name would be an unknown command: ask Claude to read it. */}
              <Button key={`p-${c.name}`} label={`/${c.name}`} onPress={() => $.prompt.fill({
                text: c.installed ? `/${c.name} ` : `Read and follow ${c.dir}/SKILL.md `, mode: 'insert' })} />
              {!c.installed ? null : c.hidden
                ? <Button key={`t-${c.name}`} label="⇧ show to Claude" onPress={() => shelf($, 'show', c.name)} />
                : <Button key={`t-${c.name}`} label="⇩ shelve" onPress={() => shelf($, 'hide', c.name)} />}
              {c.dir !== '' && (
                <Button key={`o-${c.name}`} label={op === c.name ? '▾ files' : '📄 files'}
                  onPress={() => update($, opened, x => (x === c.name ? '' : c.name))} />
              )}
              {so === 'used' && !words.length && <Text dimColor>{c.uses}×</Text>}
            </Box>
            {c.description !== '' && <Text dimColor wrap="truncate-end">   {c.description}</Text>}
            {op === c.name && files.filter((x: any) => x.name !== '__pycache__').map((x: any) => (
              <Button key={`fi-${c.name}-${x.name}`} label={`     ${x.kind === 'dir' ? '▸' : '·'} ${x.name}`}
                onPress={() => $.prompt.fill({ text: `@${c.dir}/${x.name} `, mode: 'insert' })} />
            ))}
          </Box>
        ))}
        {all.length > PER_PAGE && (
          <Box flexDirection="row" gap={1}>
            <Button key="prev" label="◀ prev" onPress={() => update($, page, n => Math.max(0, n - 1))} />
            <Button key="next" label="next ▶" onPress={() => update($, page, n => ((n + 1) * PER_PAGE < all.length ? n + 1 : n))} />
          </Box>
        )}
      </Box>
    )
  })
}
