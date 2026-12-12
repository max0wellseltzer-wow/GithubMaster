import { atom, read, update } from 'claude-code'
import { HARNESS_DIR, PURPOSES, parseHarness, FOUND, GROUPS, LIBRARY, PROMPT_DIRS, SAVED_GROUP, type Found, type Group, type Saved } from './prompt_library'
import { AUTO_TIGHT_AT, CAPS, CAP_ORDER, CAP_SAYS, PAGE_LINES, SAVED_FILE, countLines, k, share, stripGitPromptNoise, trim } from './cap'
import { routeModel } from './route'
import { memoCall,memoEnd, memoLabel, memoLine, memoRepeat, memoStart, pressMemo } from './memo'

// Everything here runs in software: nothing is added to Claude's prompt, so a new session pays no tokens for it.

const OUT_DIR = 'C:/Users/Max/.claude/mods-data/max-buttons/out'
// Counts cuts and saved-file opens per cap mode, so the /usage check can tell whether a mode cuts too much.
const STATS = 'C:/Users/Max/.claude/mods-data/max-buttons/cap_stats.json'
// Max's handoff hook counts on a 60-minute prompt cache (~/.claude/hooks/handoff_watch.py).
const CACHE_MIN = 60
// brain/copy_handoff.ps1 leaves "<epoch ms> <note path>" here just before it types /clear. Emptying it tells the script
// the note was taken. Sending the note from here is what keeps Max's clipboard out of the handoff.
const HANDOFF_SEND = 'C:/Users/Max/.claude/handoff_send'
const HANDOFF_FRESH_MS = 30000
// The /handoff skill leaves "<epoch ms> <session id or its start> <note path>" here. Only the session that asked answers it,
// so the /clear can never land in another tab, as typed keys did on 2026-11-01.
const HANDOFF_ASK = 'C:/Users/Max/.claude/handoff_ask'
export const PROMPTS = 'max-prompts'
export const CUTS = 'max-cuts'
export const REPORT = 'max-report'
// The report as a file, so the /usage check can read a few lines instead of the whole stats file.
const REPORT_FILE = 'C:/Users/Max/.claude/mods-data/max-buttons/weekly_report.txt'

const ctxTok = atom({ plugin: 'max-buttons', key: 'ctxTok' } as const, 0)
const ctxWin = atom({ plugin: 'max-buttons', key: 'ctxWin' } as const, 0)
const limits = atom({ plugin: 'max-buttons', key: 'limits' } as const, '')
const limitPct = atom({ plugin: 'max-buttons', key: 'limitPct' } as const, 0)
const usd = atom({ plugin: 'max-buttons', key: 'usd' } as const, -1)
const lastDone = atom({ plugin: 'max-buttons', key: 'lastDone' } as const, 0)
const busy = atom({ plugin: 'max-buttons', key: 'busy' } as const, false)
const now = atom({ plugin: 'max-buttons', key: 'now' } as const, 0)
const cutSaved = atom({ plugin: 'max-buttons', key: 'cutSaved' } as const, 0)
// 'auto' | 'on' | 'tight' | 'errors' | 'off'. Every session starts in auto; `off` lasts one reply.
const capMode = atom({ plugin: 'max-buttons', key: 'capMode' } as const, 'auto')
const cuts = atom({ plugin: 'max-buttons', key: 'cuts' } as const, 0)
const lastCut = atom({ plugin: 'max-buttons', key: 'lastCut' } as const, '')
const cutPage = atom({ plugin: 'max-buttons', key: 'cutPage' } as const, 0)
// 'full' | 'lite' (same model, low effort) | 'cheap' (Sonnet, low effort); `once` returns to full after one reply.
const mode = atom({ plugin: 'max-buttons', key: 'mode' } as const, 'full')
const once = atom({ plugin: 'max-buttons', key: 'once' } as const, false)
// Which question the band is asking: '' | 'compact' | 'mode:<lite|cheap>' .
export const ask = atom({ plugin: 'max-buttons', key: 'ask' } as const, '')
const handoff = atom({ plugin: 'max-buttons', key: 'handoff' } as const, '')
// Max, 2026-11-01: a tab may ask once when a chat passes this size. It only asks: nothing hands off unless he presses.
// (Automatic handoff fired in every open tab and was removed; see brain/savings/2026-11-01_live-mod-incident.md.)
const LONG_AT = 180000
const longAsked = atom({ plugin: 'max-buttons', key: 'longAsked' } as const, false)
const prDel = atom({ plugin: 'max-buttons', key: 'prDel' } as const, '')
const prTick = atom({ plugin: 'max-buttons', key: 'prTick' } as const, 0)
// The prompts pane: the chosen group ('' = most used), the prompt being tagged, the search words and the page.
const prGroup = atom({ plugin: 'max-buttons', key: 'prGroup' } as const, '')
const prTag = atom({ plugin: 'max-buttons', key: 'prTag' } as const, '')
const prQuery = atom({ plugin: 'max-buttons', key: 'prQuery' } as const, '')
const prPage = atom({ plugin: 'max-buttons', key: 'prPage' } as const, 0)
const prTab = atom({ plugin: 'max-buttons', key: 'prTab' } as const, 'prompts')
// The session's own effort as last seen on a request, and the level chosen on the 💪 button.
const effortSeen = atom({ plugin: 'max-buttons', key: 'effortSeen' } as const, '')
const effortPick = atom({ plugin: 'max-buttons', key: 'effortPick' } as const, 'session')
// 'same' | 'sonnet' | 'haiku' | 'off'.
const helpers = atom({ plugin: 'max-buttons', key: 'helpers' } as const, 'same')
// The two safeguards stay on until pressed again, across a /clear and (through $.store) a restart.
const lookOnly = atom({ plugin: 'max-buttons', key: 'lookOnly' } as const, false)
// The usage % the guard acts at; 0 = off.
const guardAt = atom({ plugin: 'max-buttons', key: 'guardAt' } as const, 0)
// Max's own profile, saved from the 🧰 row (JSON, '' = none saved).
const myProfile = atom({ plugin: 'max-buttons', key: 'myProfile' } as const, '')
// guardFired: the limit is past the line and this crossing was handled. guardDropped: the guard, not Max, set Lite.
const guardFired = atom({ plugin: 'max-buttons', key: 'guardFired' } as const, false)
const guardDropped = atom({ plugin: 'max-buttons', key: 'guardDropped' } as const, false)
// The 1× button: the modes to go back to (JSON, '' = not armed), and whether the reply it covers has started.
const oneShot = atom({ plugin: 'max-buttons', key: 'oneShot' } as const, '')
const oneShotStarted = atom({ plugin: 'max-buttons', key: 'oneShotStarted' } as const, false)
// True while 🔒 is on because Audit switched it on. A 🔒 Max set himself never goes off with a profile.
const auditLook = atom({ plugin: 'max-buttons', key: 'auditLook' } as const, false)
// Mine per folder (JSON map of folder to profile), and the session's folder.
const minesByCwd = atom({ plugin: 'max-buttons', key: 'minesByCwd' } as const, '{}')
const hereCwd = atom({ plugin: 'max-buttons', key: 'hereCwd' } as const, '')
// ⏰: the prompt waiting for a limit's reset and when it goes ('' / 0 = nothing waiting).
const waitText = atom({ plugin: 'max-buttons', key: 'waitText' } as const, '')
const waitAt = atom({ plugin: 'max-buttons', key: 'waitAt' } as const, 0)

// Plain variables: thresholds already warned about, and the size before a compaction.
const warned = new Set<string>()
let worstKind = ''
let worstReset = ''
let beforeCompact = 0

const short = (kind: string) => kind.replace('five_hour', '5h').replace('seven_day_opus', '7d Opus')
  .replace('seven_day_sonnet', '7d Sonnet').replace('seven_day', '7d')
const clockTime = (iso?: string) => {
  if (!iso) return ''
  const d = new Date(iso)
  return isNaN(d.getTime()) ? '' : ` resets ${d.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' })}`
}

// A long toast outlasts the engine's 4 s, so it can be read to the end.
export function toast($: any, text: string) {
  return $.ui.toast(text, { timeoutMs: Math.min(12000, Math.max(4000, text.length * 60)) })
}

// ---------- Max's typed text is never lost ----------
// No button, timer or script may destroy text in the prompt box. These helpers are how the mod writes to it when it does not own
// the box's content. Left alone on purpose: `append` and `insert` fills, and the places that read the box, took its content and
// clear it (newGroup, ⏰ "Send it at the reset", Send anyway).
// The box as text; '' when it cannot be read. $.prompt.read never rejects, but a helper must not be what stops a prompt.
async function boxText($: any): Promise<string> {
  try { return String((await $.prompt.read())?.text ?? '') } catch { return '' }
}
// Puts text back without destroying anything: an empty box gets it; a box that already holds it is left alone; otherwise it
// goes after what is there, with a blank line between. A failing fill rejects, so a caller can keep its own fallback.
async function putBack($: any, text: string) {
  if (!text.trim()) return
  const box = await boxText($)
  if (!box.trim()) return $.prompt.fill({ text, mode: 'replace' })
  if (box.includes(text.trim())) return
  return $.prompt.fill({ text: `\n\n${text}`, mode: 'append' })
}
// A button placing a prompt: an empty box gets the prompt; a box with text gets the prompt, a blank line, then his text.
async function placePrompt($: any, prompt: string) {
  const box = await boxText($)
  return $.prompt.fill({ text: box.trim() && box.trim() !== prompt.trim() ? `${prompt}\n\n${box}` : prompt, mode: 'replace' })
}
// Submits `text` as Max's words. Whether a submit empties the box is not documented, so what is typed there is read first and,
// shortly after, put back if the box is empty and the submit did not take it. `took`: the submit took the box's content
// ({box}, or the caller already cleared the box), so there is nothing to keep. A rejected submit rejects here, as before.
export async function submitKeep($: any, text: string, took = false) {
  const held = took ? '' : await boxText($)
  await $.prompt.submit({ text, asUser: true })
  if (!held.trim() || held.trim() === text.trim()) return
  const check = async () => { if (!(await boxText($)).trim()) await putBack($, held) }
  await check().catch(() => undefined)
  try { $.clock.after(300, () => { void check().catch(() => undefined) }) } catch { /* no clock: the check above stands */ }
}
// A step along a button's cycle. Called inside update, so it starts from the value at the press and a second press
// before the redraw still moves on.
const after = <T,>(order: T[], v: T) => order[(order.indexOf(v) + 1) % order.length]
// Closes the question only if it is the one still open, and says whether it was.
async function closeAsk($: any, q: string) {
  let open = false
  await update($, ask, (v: string) => {
    open = v === q
    return open ? '' : v
  })
  return open
}
// Cells a label takes: every emoji in these labels is two wide, and ⚡ is the only one of them inside 16 bits.
export const cells = (s: string) => [...s].reduce((n, c) => n + (c === '⚡' || c.codePointAt(0)! > 0xffff ? 2 : 1), 0)
// Pads with no-break spaces, which no layout trims, to the width of the cycle's widest label.
export const fit = (label: string, widest: string) => label + '\u00a0'.repeat(Math.max(0, cells(widest) - cells(label)))
// Bad stored JSON must not blank the band.
const parsed = (raw: string) => {
  try {
    return JSON.parse(raw)
  } catch {
    return undefined
  }
}
export const savedProfile = (raw: string): Profile | undefined => {
  const p = parsed(raw)
  return typeof p?.mode === 'string' ? p : undefined
}
export const folderMap = (raw: string): Record<string, Profile> => {
  const m = parsed(raw)
  return m && typeof m === 'object' && !Array.isArray(m) ? m : {}
}

// ---------- 6. Mode buttons ----------
type Profile = { name: string; mode: string; cap: string; helpers: string; effort: string; look?: boolean }
const PROFILES: Record<string, Profile> = {
  normal: { name: 'Normal', mode: 'full', cap: 'auto', helpers: 'same', effort: 'session' },
  frugal: { name: 'Frugal', mode: 'lite', cap: 'tight', helpers: 'sonnet', effort: 'session' },
  test: { name: 'Test run', mode: 'lite', cap: 'errors', helpers: 'sonnet', effort: 'session' },
  deep: { name: 'Deep', mode: 'full', cap: 'on', helpers: 'same', effort: 'xhigh' },
  audit: { name: 'Audit', mode: 'full', cap: 'on', helpers: 'sonnet', effort: 'session', look: true },
}
const EFFORT_ORDER = ['session', 'low', 'medium', 'high', 'xhigh', 'max']
const HELPER_ORDER = ['same', 'sonnet', 'haiku', 'off']
const HELPER_SAYS: Record<string, string> = {
  same: 'subagents run on the model they ask for',
  sonnet: 'subagents run on Sonnet at most; anything already cheaper stays as it is',
  haiku: 'subagents run on Haiku: cheapest, for simple searches and lookups',
  off: 'subagents are refused',
}
// The first press acts at 80%; the other two are for a tighter or a looser week.
const GUARD_ORDER = [0, 80, 90, 70]

async function setMode($: any, m: string, one = false) {
  await update($, mode, () => m)
  await update($, once, () => one)
  await update($, guardDropped, () => false)
}

// guardOn is the old on/off setting: on meant 80%.
export const keptGuardAt = (saved: unknown, old: unknown) => (typeof saved === 'number' ? saved : old ? 80 : 0)

// What survives a restart.
async function restoreKept($: any) {
  const keptLook = Boolean(await $.store.get('lookOnly'))
  const keptAt = keptGuardAt(await $.store.get('guardAt'), await $.store.get('guardOn'))
  const keptMine = await $.store.get('myProfile')
  const keptByAudit = Boolean(await $.store.get('auditLook'))
  await update($, lookOnly, () => keptLook)
  await update($, auditLook, () => keptByAudit)
  await update($, guardAt, () => keptAt)
  if (typeof keptMine === 'string') await update($, myProfile, () => keptMine)
  const keptFolders = await $.store.get('minesByCwd')
  if (typeof keptFolders === 'string') await update($, minesByCwd, () => keptFolders)
}

// The deepest saved folder that holds cwd. Windows paths differ by case and slash, so both are ignored.
const folderKey = (p: string) => String(p).replace(/\\/g, '/').replace(/\/+$/, '').toLowerCase()
export function mineFor(map: Record<string, Profile>, cwd: string): Profile | undefined {
  const here = folderKey(cwd)
  const best = Object.keys(map).filter(f => here === f || here.startsWith(`${f}/`)).sort((a, b) => b.length - a.length)[0]
  return best === undefined ? undefined : map[best]
}
async function folderMine($: any): Promise<Profile | undefined> {
  return mineFor(folderMap(await read($, minesByCwd)), await read($, hereCwd))
}
// A new chat here starts on this folder's Mine. The safeguards stay as they are, and so does a mode the guard set.
async function applyFolderMine($: any) {
  const p = await folderMine($)
  if (!p) return
  if (!(await read($, guardDropped))) await setMode($, p.mode)
  await update($, capMode, () => p.cap)
  await update($, helpers, () => p.helpers)
  await update($, effortPick, () => p.effort)
  toast($, `🧰 This folder's Mine: ⚡ ${p.mode}, 📏 ${p.cap}, 🤖 ${p.helpers}, 💪 ${p.effort}`)
}

async function setLook($: any, on: boolean, byAudit: boolean) {
  await update($, lookOnly, () => on)
  await update($, auditLook, () => byAudit)
  await $.store.set('lookOnly', on)
  await $.store.set('auditLook', byAudit)
}

async function currentSetup($: any) {
  const cap = await read($, capMode)
  return {
    mode: (await read($, once)) ? 'full' : await read($, mode),
    cap: cap === 'off' ? 'auto' : cap,
    helpers: await read($, helpers),
    effort: await read($, effortPick),
  }
}
// Audit switches 🔒 on, and leaving Audit switches it off again, but only if Audit is what switched it on.
// Returns what happened to 🔒, for the toast.
async function applyProfile($: any, p: Profile): Promise<string> {
  await setMode($, p.mode)
  await update($, capMode, () => p.cap)
  await update($, helpers, () => p.helpers)
  await update($, effortPick, () => p.effort)
  const look = await read($, lookOnly)
  if (p.look) {
    if (look) return ''
    await setLook($, true, true)
    return ', 🔒 look only on'
  }
  if (!(await read($, auditLook))) return ''
  await setLook($, false, false)
  return ', 🔒 look only off (Audit had set it)'
}

// Never raises a model: an agent or a parent already on something cheaper stays there. Explore's own model can't be
// seen from here and it may already be cheap, so Sonnet leaves it alone unless it names a model; Haiku is the bottom,
// so that can't raise anything. None of Max's own agents is on Haiku.
const modelRank = (m: string) => (/haiku/i.test(m) ? 0 : /sonnet/i.test(m) ? 1 : 2)
function helperModel(h: string, e: any): string | undefined {
  if (h === 'same' || (h === 'sonnet' && !e.model && e.subagentType === 'Explore')) return e.model
  const base = !e.model || e.model === 'inherit' ? String(e.parentModel ?? '') : String(e.model)
  return modelRank(base) <= modelRank(h) ? e.model : h
}

// Only lowers Full, once per crossing, so a mode Max picks by hand stands. Goes back up only with a toast.
async function guardCheck($: any) {
  const worst = await read($, limitPct)
  const at = await read($, guardAt)
  const over = at > 0 && worst >= at
  if (over && !(await read($, guardFired))) {
    await update($, guardFired, () => true)
    await countWeek($, w => { w.guardFired = (w.guardFired ?? 0) + 1 })
    if ((await read($, mode)) === 'full') {
      await setMode($, 'lite')
      await update($, guardDropped, () => true)
      await countWeek($, w => { w.guardDropped = (w.guardDropped ?? 0) + 1 })
      toast($, `🚧 ${worstKind ? `${worstKind} limit ` : 'A usage limit '}at ${Math.round(worst)}%: dropped to ⚡ Lite, subagents to Sonnet. To overrule it: ⚡, then Back to Full. 📦 and ⏰ are on the buttons if the job is long.`)
    }
  } else if (!over && (await read($, guardFired))) {
    await update($, guardFired, () => false)
    if (await read($, guardDropped)) {
      await setMode($, 'full')
      toast($, '🚧 Budget guard let go: back to ⚡ Full')
    }
  }
}

// One-reply settings don't come back: the armed reply used them up.
async function arm($: any) {
  const snap = { ...(await currentSetup($)), dropped: await read($, guardDropped), look: await read($, lookOnly), byAudit: await read($, auditLook) }
  await update($, oneShotStarted, () => false)
  await update($, oneShot, () => JSON.stringify(snap))
}
// What differs from the snapshot, for the button's label and the closing toast.
async function armedChanges($: any): Promise<string[]> {
  const raw = await read($, oneShot)
  if (!raw) return []
  const snap = JSON.parse(raw)
  const now = await currentSetup($)
  const onceOn = await read($, once)
  return [
    (now.mode !== snap.mode || onceOn) && `⚡ ${await read($, mode)}`,
    (await read($, capMode)) !== snap.cap && `📏 ${await read($, capMode)}`,
    now.helpers !== snap.helpers && `🤖 ${now.helpers}`,
    now.effort !== snap.effort && `💪 ${now.effort}`,
    (await read($, lookOnly)) !== Boolean(snap.look) && `🔒 ${(await read($, lookOnly)) ? 'look only' : 'can edit'}`,
  ].filter(Boolean) as string[]
}
// A mode the guard set is left alone while the limit is past the line. If the guard let go during the armed reply,
// the snapshot's Lite is stale, so that goes back to Full; if Max overruled it for this reply, the guard's claim returns.
async function disarm($: any) {
  const raw = await read($, oneShot)
  if (!raw) return false
  const snap = JSON.parse(raw)
  await update($, oneShot, () => '')
  await update($, oneShotStarted, () => false)
  if (!(await read($, guardDropped))) {
    const fired = await read($, guardFired)
    await setMode($, snap.dropped && !fired ? 'full' : snap.mode)
    if (snap.dropped && fired) await update($, guardDropped, () => true)
  }
  await update($, capMode, () => snap.cap)
  await update($, helpers, () => snap.helpers)
  await update($, effortPick, () => snap.effort)
  if (typeof snap.look === 'boolean' && ((await read($, lookOnly)) !== snap.look || (await read($, auditLook)) !== Boolean(snap.byAudit))) {
    await setLook($, snap.look, Boolean(snap.byAudit))
  }
  return true
}

// One press: arm 1× (unless it already is) and set a whole profile for the next reply.
async function oneReplyProfile($: any, p: Profile) {
  if (!(await read($, oneShot))) await arm($)
  await applyProfile($, p)
}

// ---------- ⏰ Wait for the reset ----------
// Sends only what Max saved, only once, and costs nothing while it waits.
async function sendWaiting($: any, at: number) {
  if ((await read($, waitAt)) !== at) return
  const text = await read($, waitText)
  await clearWait($)
  await submitKeep($, text)
    .catch(() => putBack($, text).then(() => toast($, '⏰ The prompt could not be sent, so it is in the box.')))
}
function waitTimer($: any, at: number, nowMs: number) {
  $.clock.after(Math.max(0, at - nowMs), () => { void sendWaiting($, at) })
}
async function clearWait($: any) {
  await update($, waitText, () => '')
  await update($, waitAt, () => 0)
  await $.store.set('waitPrompt', '')
}
async function startWait($: any, text: string, at: number) {
  await update($, waitText, () => text)
  await update($, waitAt, () => at)
  await $.store.set('waitPrompt', JSON.stringify({ text, at }))
  waitTimer($, at, await $.clock.now())
}
// A restart loses timers. A wait still ahead starts again; one that came due while closed goes in the box, unsent.
async function restoreWait($: any) {
  const raw = await $.store.get('waitPrompt')
  if (typeof raw !== 'string' || !raw) return
  const { text, at } = JSON.parse(raw)
  if (at > (await $.clock.now())) return startWait($, text, at)
  await $.store.set('waitPrompt', '')
  await putBack($, text)
  toast($, '⏰ The limit reset while Claude Code was closed: your waiting prompt is in the box, not sent.')
}

// ---------- 🎯 Suggest a mode ----------
// Haiku reads at most this much of the box, so a long paste can't make the suggestion expensive.
const SUGGEST_CHARS = 2000
let suggestUsage: any = null
let suggesting = false
async function suggestMode($: any) {
  const { text } = await $.prompt.read()
  const words = String(text ?? '').trim()
  if (!words) return toast($, '🎯 Type the prompt first: Haiku reads the box and suggests a mode. Each press costs one small Haiku call.')
  suggestUsage = null
  let label: string | undefined
  suggesting = true
  try {
    label = await $.model.classify(words.slice(0, SUGGEST_CHARS), ['easy', 'hard'], { model: 'haiku' })
  } catch (err) {
    return toast($, `🎯 No suggestion: ${String((err as Error)?.message ?? err).slice(0, 120)}`)
  } finally {
    suggesting = false
  }
  const used = suggestUsage ? (suggestUsage.input_tokens ?? 0) + (suggestUsage.output_tokens ?? 0) : 0
  await countWeek($, w => {
    w.suggest = (w.suggest ?? 0) + 1
    w.suggestTok = (w.suggestTok ?? 0) + used
    if (label) w[`suggest_${label}`] = (w[`suggest_${label}`] ?? 0) + 1
  })
  const m = await read($, mode)
  const say = label === 'easy' ? (m === 'full' ? 'easy: ⚡ Lite would do. Press ⚡ if you agree' : `easy: ⚡ ${m} fits`)
    : label === 'hard' ? (m === 'full' ? 'hard: ⚡ Full fits' : `hard: consider ⚡ back to Full, you are on ${m}`)
    : 'no clear answer'
  toast($, `🎯 Haiku says ${say}. Nothing was switched.${used ? ` This cost ${used} Haiku tokens.` : ''}`)
}

// ---------- Cost preview, from what was measured here ----------
export function perStep(steps: Record<string, StepTally> | undefined, prefix: string): string {
  const rows = Object.entries(steps ?? {}).filter(([key, v]) => key.startsWith(prefix) && v.n > 0)
  if (!rows.length) return 'nothing measured yet'
  return rows.sort((a, b) => b[1].out / b[1].n - a[1].out / a[1].n)
    .map(([key, v]) => `${key.slice(prefix.length)} ${k(Math.round(v.out / v.n))} written per step (${v.n} steps)`).join(', ')
}
async function previewCap($: any, cap: string) {
  const s = await loadStats($)
  if (!CAPS[cap]) return ''
  return ` Measured: ${s.cuts[cap] ?? 0} cuts, ~${k(s.saved[cap] ?? 0)} tokens saved, Claude went back to ${s.opens[cap] ?? 0}.`
}
async function previewSteps($: any, prefix: string) {
  return ` Measured: ${perStep((await loadStats($)).steps, prefix)}.`
}

// Look only. A shell command can write in ways no pattern sees (a script, say): this is an extra safeguard, not a lock.
const HANDOFF_NOTE = /^c:\/autotrade\/brain\/handoffs\/[^/]+$/
// A command word counts only where a command starts, so `grep rm` and `echo mv` stay readable.
const AT_COMMAND = String.raw`(?:^|[\n;&|({]\s*|\b(?:xargs|sudo)\s+|-exec\s+|(?:-c|\/c|-Command)\s+["']?)\s*`
const SHELL_WORDS = 'rm|mv|cp|del|erase|rmdir|mkdir|touch|tee|truncate|chmod|chown|dd|ln|kill|taskkill|copy|move|ren|rd|md|ri|ni|mi|cpi|rni|sc|ac|clc|spps|Tee-Object|Stop-Process|Set-Content|Add-Content|Clear-Content|Out-File|New-Item|Remove-Item|Move-Item|Copy-Item|Rename-Item|Set-Item|Set-ItemProperty|New-ItemProperty|Remove-ItemProperty'
const SHELL_WRITE = new RegExp(`${AT_COMMAND}(?:${SHELL_WORDS})(?![\\w-])|\\bsed\\s+-i|\\s-delete\\b|\\bpip\\d?\\s+(?:install|uninstall)\\b|\\bnpm\\s+(?:i|install|ci|uninstall)\\b|\\breg\\s+(?:add|delete|import)\\b|\\bgit\\s+(?:-[cC]\\s+\\S+\\s+)*(?:commit|push|pull|add|rm|mv|reset|checkout|switch|clean|merge|rebase|restore|stash(?!\\s+(?:list|show))|apply|cherry-pick|revert|am|submodule\\s+update|worktree\\s+(?:add|remove)|tag\\s+(?!-l\\b|--list\\b)\\S|branch\\s+-[dDmMcC])`, 'i')
const WRAPPED = /\b(?:bash|sh|cmd|powershell|pwsh)(?:\.exe)?\s+(?:-c|\/c|-Command)\b/i
const PY_WRITE = /\bpython\S*\s+-c\b.*(?:open\([^)]*['"][wax]|write_text|write_bytes|\.unlink|os\.remove|shutil\.|\.to_csv|\.to_parquet)/i
const QUOTED = /'[^']*'|"[^"]*"/g
const NO_OUTPUT = /\d?>>?\s*(?:\/dev\/null|\$null|NUL\b|&\d)/gi
const REDIRECT = /(?<![-=<>])>/
const OUTWARD = /\bgh\s+(?:issue|pr)\s+(?:create|comment|close|edit|merge|delete|reopen|review|lock|unlock|transfer|pin|ready)\b|\bgh\s+(?:release|gist|repo|secret|variable|label|workflow|run|cache)\s+(?:create|delete|edit|upload|set|run|cancel|rerun|fork|sync|rename|archive|enable|disable)\b|\bgh\s+api\b.*(?:(?:-X\s*|--method[\s=])(?:POST|PUT|PATCH|DELETE)|\s(?:-f|-F|--field|--raw-field|--input)\b)|\bcurl\b.*\s(?:-X\s*(?:POST|PUT|PATCH|DELETE)|-d|--data\S*|-F|--form|-T|--upload-file|-o|--output)\b|\b(?:Invoke-RestMethod|Invoke-WebRequest|irm|iwr)\b.*\s-(?:Method\s+(?:Post|Put|Patch|Delete)|OutFile|Body|InFile)\b/i
const ORDER = /(?:-m\s+exec|exec[\\/]__main__\.py)\s+(?:run|kill|unkill|restart)\b|\b(?:curl|Invoke-RestMethod|Invoke-WebRequest)\b.*\/orders\b/i
// A connected service's reads stay open (get_orders, say); its verbs that change something don't.
const MCP_READ = /__(?:get|list|read|search|query|fetch|find|describe|view|guide|symbol|history)[^_]*(?:_[^_]+)*$/i
const ORDER_TOOL = /^mcp__.*(?:order|trade|buy|sell|position)/i
const MCP_WRITE = /__(?:.*_)?(?:create|update|delete|batch|write|send|post|publish|edit|remove|set|add|upload|place|close|cancel|modify|submit|export)(?:_.*)?$/i
const ARTIFACT_READS = new Set(['read', 'list', 'get', 'query', 'open', 'quickstart'])
function lookOnlyBlocks(e: any): string {
  const tool = String(e.tool)
  if (tool === 'Edit' || tool === 'Write' || tool === 'NotebookEdit') {
    const path = String(e.file_path ?? e.notebook_path ?? '').replace(/\\/g, '/').toLowerCase()
    return HANDOFF_NOTE.test(path) ? '' : 'file edits'
  }
  if (tool.startsWith('mcp__') && !MCP_READ.test(tool)) {
    if (ORDER_TOOL.test(tool)) return 'order commands'
    if (MCP_WRITE.test(tool)) return 'writes to connected services'
  }
  if (tool === 'Artifact' || tool === 'ArtifactData' || tool === 'ArtifactComments') {
    return ARTIFACT_READS.has(String(e.action ?? 'publish')) ? '' : 'publishing'
  }
  if (tool !== 'Bash' && tool !== 'PowerShell') return ''
  const cmd = String(e.command ?? '')
  if (ORDER.test(cmd)) return 'order commands'
  // Quoted text is only data, unless the command hands it to another shell.
  const bare = cmd.replace(QUOTED, '""')
  if (OUTWARD.test(bare)) return 'commands that send things out'
  const changes = SHELL_WRITE.test(WRAPPED.test(cmd) ? cmd : bare) || PY_WRITE.test(cmd) || REDIRECT.test(bare.replace(NO_OUTPUT, ''))
  return changes ? 'commands that change files' : ''
}

export type StepTally = { n: number; out: number; fresh: number }
type Week = Record<string, number>
type Stats = { cuts: Record<string, number>; opens: Record<string, number>; saved: Record<string, number>; slots: Record<string, { mode: string; opened: boolean }>
  steps?: Record<string, StepTally>; weeks?: Record<string, Week> }
async function loadStats($: any): Promise<Stats> {
  try {
    return JSON.parse(await $.fs.read(STATS))
  } catch {
    return { cuts: {}, opens: {}, saved: {}, slots: {} }
  }
}
// Parallel tool calls must not take the same slot or lose a count.
let capQueue: Promise<unknown> = Promise.resolve()
function oneAtATime<T>(job: () => Promise<T>): Promise<T> {
  const p = capQueue.then(job, job)
  capQueue = p.catch(() => undefined)
  return p
}
// Counting must never break a tool call.
const changeStats = ($: any, change: (s: Stats) => boolean) => oneAtATime(async () => {
  try {
    const s = await loadStats($)
    if (change(s)) await $.fs.write(STATS, JSON.stringify(s, null, 1))
  } catch { /* the count is only a help */ }
})

// ---------- 📊 Weekly report ----------
const WEEKS_KEPT = 12
// The Monday a moment falls in, by UTC, so a week's key never depends on the hour it is read.
export function weekOf(ms: number): string {
  const d = new Date(ms)
  d.setUTCDate(d.getUTCDate() - ((d.getUTCDay() + 6) % 7))
  return d.toISOString().slice(0, 10)
}
function weekEntry(s: Stats, week: string): Week {
  s.weeks ??= {}
  s.weeks[week] ??= {}
  for (const old of Object.keys(s.weeks).sort().slice(0, -WEEKS_KEPT)) delete s.weeks[old]
  return s.weeks[week]
}
async function countWeek($: any, change: (w: Week) => void) {
  const week = weekOf(await $.clock.now())
  await changeStats($, s => { change(weekEntry(s, week)); return true })
}
// A plain function so the /usage check can trust what it says.
export function weekReport(week: string, w: Week): string {
  const of = (prefix: string) => Object.entries(w).filter(([key]) => key.startsWith(prefix)).map(([key, n]) => `${key.slice(prefix.length)} ${n}`).join(', ') || 'none'
  return [
    `Week of ${week}`,
    `⚡ replies steps by mode: ${of('mode_')}`,
    `💪 steps by effort: ${of('effort_')}`,
    `🤖 subagent steps by model: ${of('agent_')}`,
    `📏 cuts: ${of('cut_')}. Saved ~${k(w.saved ?? 0)} tokens. Claude went back to ${w.opened ?? 0} saved files.`,
    `🚧 guard: crossed the line ${w.guardFired ?? 0} times, dropped Full ${w.guardDropped ?? 0} times.`,
    `🎯 suggestions: ${w.suggest ?? 0} (easy ${w.suggest_easy ?? 0}, hard ${w.suggest_hard ?? 0}), ${w.suggestTok ?? 0} Haiku tokens measured.`,
    `Tokens: ${k(w.fresh ?? 0)} read uncached, ${k(w.cached ?? 0)} read from cache, ${k(w.written ?? 0)} written.`,
  ].join('\n')
}

function reportText(s: Stats): string {
  const weeks = Object.keys(s.weeks ?? {}).sort().reverse()
  return weeks.length ? weeks.slice(0, 4).map(w => weekReport(w, s.weeks![w])).join('\n\n') : 'Nothing counted yet.'
}
async function writeReport($: any) {
  try { await $.fs.write(REPORT_FILE, reportText(await loadStats($))) } catch { /* the pane still shows it */ }
}

async function capReset($: any) {
  await update($, capMode, () => 'auto')
  await update($, cuts, () => 0)
  await update($, lastCut, () => '')
  await update($, cutPage, () => 0)
  await disarm($)
  await update($, helpers, () => 'same')
  await update($, effortPick, () => 'session')
}
// ctxTok measures the main chat, so it says nothing about a subagent's own chat: auto leaves subagents on cap on.
async function activeCap($: any, agentId?: string): Promise<string> {
  const m = await read($, capMode)
  if (m !== 'auto') return m
  if (agentId !== undefined) return 'on'
  return (await read($, ctxTok)) >= AUTO_TIGHT_AT ? 'tight' : 'on'
}

const modelName = (m: unknown) => (/haiku/i.test(String(m)) ? 'haiku' : /sonnet/i.test(String(m)) ? 'sonnet' : /opus/i.test(String(m)) ? 'opus' : 'other')
// One small file write per step, never a token. changeStats swallows a failed write, so a step can't fail on it.
async function countStep($: any, prefix: string, name: string, usage: any, change: (w: Week) => void) {
  const key = prefix === 'agent:' ? `agent:${modelName(name)}` : `${prefix}${name}`
  const week = weekOf(await $.clock.now())
  await changeStats($, s => {
    const w = weekEntry(s, week)
    change(w)
    if (!usage) return true
    const fresh = (usage.input_tokens ?? 0) + (usage.cache_creation_input_tokens ?? 0)
    s.steps ??= {}
    const t = (s.steps[key] ??= { n: 0, out: 0, fresh: 0 })
    t.n += 1
    t.out += usage.output_tokens ?? 0
    t.fresh += fresh
    w.fresh = (w.fresh ?? 0) + fresh
    w.cached = (w.cached ?? 0) + (usage.cache_read_input_tokens ?? 0)
    w.written = (w.written ?? 0) + (usage.output_tokens ?? 0)
    return true
  })
}

async function takeHandoff($: any): Promise<string> {
  try {
    const line = String(await $.fs.read(HANDOFF_SEND)).trim()
    const gap = line.indexOf(' ')
    if (gap < 0 || (await $.clock.now()) - Number(line.slice(0, gap)) > HANDOFF_FRESH_MS) return ''
    const note = String(await $.fs.read(line.slice(gap + 1))).replace(/^\uFEFF/, '').trimEnd()
    if (note) await $.fs.write(HANDOFF_SEND, '')
    return note
  } catch {
    return ''
  }
}

// general-purpose median $2.28 against lean-worker $0.24 (task mix not controlled; 2026-11-01 token board). A job that names the web, an
// MCP tool or nested agents keeps general-purpose, because lean-worker has none of those; so does any folder with no lean-worker.
const NEEDS_GENERAL = /\b(web|online|internet|https?:|url|urls|website|browser|websearch|webfetch|mcp|connector|subagents?|sub-agents?|agents?|spawn|fan[- ]?out|research)\b/i
export async function leanType($: any, e: any): Promise<string> {
  if (e.subagentType !== 'general-purpose' || NEEDS_GENERAL.test(`${e.description ?? ''} ${e.prompt ?? ''}`)) return e.subagentType
  // A name that matches no agent refuses the spawn, so rewrite only when the user-level file is there.
  try {
    return (await $.fs.exists('C:/Users/Max/.claude/agents/lean-worker.md')) ? 'lean-worker' : e.subagentType
  } catch {
    return e.subagentType
  }
}

// At the end of a turn: if this session asked for a handoff, clear it. session.end then takes the note and sends it.
// True when it took the ask. Another session's ask is left where it is.
export async function answerHandoffAsk($: any): Promise<boolean> {
  let line = ''
  try { line = String(await $.fs.read(HANDOFF_ASK)).replace(/^﻿/, '').trim() } catch { return false }
  const [ms, sid, ...rest] = line.split(' ')
  const note = rest.join(' ')
  if (!sid || !note) return false
  const t = await $.clock.now()
  // Two minutes: the note's last reply can be slow on a busy PC. A stale ask is left alone and never clears a later turn.
  if (t - Number(ms) > 120000 || !String(await $.session.id()).startsWith(sid)) return false
  await $.fs.write(HANDOFF_ASK, '')
  await $.fs.write(HANDOFF_SEND, `${t} ${note}`)
  // Not from inside the hook: $.command.run rejects inside a hook the turn waits on.
  $.clock.after(300, () => {
    void Promise.resolve().then(() => $.command.run({ command: 'clear' }))
      .catch(() => toast($, `The handoff could not clear this chat. Type /clear, then ask Claude to read ${note}`))
  })
  return true
}

// True while brain/copy_handoff.ps1 has a fresh line waiting, which means it is about to type /clear. Takes nothing.
async function handoffPending($: any): Promise<boolean> {
  try {
    const line = String(await $.fs.read(HANDOFF_SEND)).trim()
    const gap = line.indexOf(' ')
    return gap > 0 && (await $.clock.now()) - Number(line.slice(0, gap)) <= HANDOFF_FRESH_MS
  } catch {
    return false
  }
}
// The script types /clear and Enter after Max stops typing, but it cannot read the box: a paused draft gets /clear glued on
// and goes out as an ordinary message ("ok you know" went out as "ok/clear yo"). With a handoff waiting, a submit that holds
// /clear and is not exactly /clear is dropped, the draft goes back without the /clear, and Max is told why. The script then
// reports "the /clear did not go through". Any other prompt, and any prompt when no handoff waits, is left alone.
export async function holdGluedClear($: any, e: any): Promise<{ drop: string } | null> {
  const text = String(e.text ?? '')
  if (e.isMeta || !text.includes('/clear') || text.trim() === '/clear' || !(await handoffPending($))) return null
  const at = text.lastIndexOf('/clear')
  const draft = text.slice(0, at) + text.slice(at + '/clear'.length)
  // The glued text may still sit in the box (then the /clear comes out of it) or the engine may have emptied it.
  const back = async () => {
    const box = await boxText($)
    if (box.includes(text)) return $.prompt.fill({ text: box.replace(text, () => draft), mode: 'replace' })
    return putBack($, draft)
  }
  try { await back() } catch { return null }
  $.clock.after(200, () => { void back().catch(() => undefined) })
  try { await toast($, '📦 The handoff is waiting: the prompt box had text, so /clear was not sent and your text is back in the box. Send or clear it, then type /clear and ask Claude to read the note.') } catch { /* the drop below still stands */ }
  return { drop: 'A handoff is waiting and the box had text: /clear was not sent.' }
}

// ---------- hooks ----------
export function registerTools(on: any, onTurn: () => void) {
  on('session.start', async ($: any, e: any, next: any) => {
    const r = await next(e)
    await capReset($)
    await memoStart($)
    await restoreKept($)
    await update($, hereCwd, () => e.cwd)
    await applyFolderMine($)
    await restoreWait($).catch(() => undefined)
    await writeReport($)
    // Redraws the cache countdown twice a minute; reading the clock costs no tokens.
    $.clock.every(30000, () => { void $.clock.now().then((t: number) => update($, now, () => t)) })
    const u = await $.session.usage().catch(() => null)
    if (u?.context) await measureInto($, u.context, u.rateLimits ?? [], u.cost)
    return r
  })

  // A /clear fires no session.start: it ends this session and the process goes on under a new id.
  on('session.end', async ($: any, e: any, next: any) => {
    await capReset($)
    await memoEnd($)
    if (e.reason === 'clear') await applyFolderMine($)
    // A fresh chat has a warm cache: the idle count starts again.
    if (e.reason === 'clear') await update($, lastDone, () => 0)
    // A new chat: it may ask again when it grows, and the old chat's size must not count for it.
    if (e.reason === 'clear') {
      await update($, longAsked, () => false)
      await update($, ctxTok, () => 0)
      await update($, ask, (v: string) => (v === 'long' ? '' : v))
    }
    const note = e.reason === 'clear' ? await takeHandoff($) : ''
    const r = await next(e)
    if (note) {
      $.clock.after(1000, () => submitKeep($, note)
        .catch(() => toast($, 'The handoff note could not be sent. It is the newest file in brain/handoffs.')))
    }
    return r
  })

  on('session.measure', async ($: any, e: any, next: any) => {
    await measureInto($, e.context, e.rateLimits, e.cost)
    return next(e)
  })

  on('turn.start', async ($: any, e: any, next: any) => {
    if (e.agentId !== undefined) return next(e)
    onTurn()
    await update($, busy, () => true)
    if (await read($, oneShot)) await update($, oneShotStarted, () => true)
    // Safety: say when this message pays full price for a big chat because the cache ran out.
    const done = await read($, lastDone)
    const tok = await read($, ctxTok)
    if (done && tok >= 50000 && (await $.clock.now()) - done > CACHE_MIN * 60000) {
      toast($, `🧊 Cache had expired: this message rereads ~${k(tok)} tokens at full price. 📦 Handoff is cheaper for a long break.`)
    }
    return next(e)
  })


  // 🧊 The cold-return gate and the glued-/clear hold were unhooked on 2026-11-01 on Max's word: nothing here may drop his prompts.

  // 5. Cheaper replies: the request goes out on another model or effort; the session's own setting is untouched.
  on('turn.step', async function* ($: any, e: any, next: any) {
    if (e.agentId !== undefined) {
      const r = yield* next(e)
      await countStep($, `agent:`, String(e.model ?? ''), r?.usage, w => { w[`agent_${modelName(e.model)}`] = (w[`agent_${modelName(e.model)}`] ?? 0) + 1 })
      return r
    }
    if (e.effort !== undefined && String(e.effort) !== (await read($, effortSeen))) await update($, effortSeen, () => String(e.effort))
    const m = await read($, mode)
    const pick = await read($, effortPick)
    // Lite and Cheap always mean low effort: the 💪 level applies only on Full.
    const effort = m !== 'full' ? 'low' : pick === 'session' ? e.effort : pick
    const changed = m !== 'full' || pick !== 'session'
    const r = yield* next(changed ? { ...e, model: m === 'cheap' ? 'sonnet' : e.model, ...(e.effort !== undefined ? { effort } : {}) } : e)
    await countStep($, 'effort:', String(effort ?? 'session'), r?.usage, w => {
      w[`mode_${m}`] = (w[`mode_${m}`] ?? 0) + 1
      w[`effort_${effort ?? 'session'}`] = (w[`effort_${effort ?? 'session'}`] ?? 0) + 1
    })
    return r
  })

  // Hears only what a 🎯 press cost: other completions pass straight through.
  on('model.complete', async ($: any, e: any, next: any) => {
    const r = await next(e)
    if (suggesting && /haiku/i.test(String(e.model)) && r?.isAnswered) suggestUsage = r.usage
    return r
  })

  on('ui.render', { component: 'Pane', requestId: REPORT }, async ($: any, e: any) => {
    const { Box, Text } = $.ui.resolve(e)
    const text = reportText(await loadStats($))
    const memo = await memoLine($)
    return (
      <Box flexDirection="column">
        <Text>{text}</Text>
        <Text>{memo}</Text>
        <Text dimColor>Counted by the buttons, on this PC, at no token cost. Also in {REPORT_FILE}</Text>
      </Box>
    )
  })

  // 🤖 Helpers. Haiku is already cheaper than Sonnet, so an agent that asks for it keeps it.
  on('agent.spawn', async ($: any, e: any, next: any) => {
    const h = await read($, helpers)
    if (h === 'off') return { deny: 'Max switched subagents off with the 🤖 button. Do this work in the main chat, or tell Max it needs a subagent.' }
    const limit = h === 'same' && (await read($, guardDropped)) ? 'sonnet' : h
    const type = await leanType($, e)
    // Routing table (route.ts): keep-Opus agents stay Opus, a caller's model stays, others default to Sonnet.
    const model = await routeModel($, { ...e, model: helperModel(limit, e) }, limit)
    return next(model === e.model && type === e.subagentType ? e : { ...e, model, subagentType: type })
  })

  // 🔒 Look only: checked before the tool runs, for the main chat and subagents alike.
  on('tool.call', async ($: any, e: any, next: any) => {
    if (await read($, lookOnly)) {
      const what = lookOnlyBlocks(e)
      if (what) return { deny: `Max has 🔒 Look only on, which blocks ${what}. Do not try another way round it: say what you would change and let Max press the button.` }
    }
    return memoCall($, e, next)
  })

  for (const tool of ['Bash', 'PowerShell']) {
    on('tool.call', { tool }, async ($: any, e: any, next: any) => {
      const r0 = await next(e)
      const res0 = r0?.result
      if (!res0 || typeof res0.stdout !== 'string' || res0.isImage) return r0
      // Bash on this PC starts every result with one meaningless git-prompt line: drop it before anything else.
      let r = r0
      let res = res0
      if (tool === 'Bash') {
        const stdout = stripGitPromptNoise(res0.stdout)
        const stderr = typeof res0.stderr === 'string' ? stripGitPromptNoise(res0.stderr) : res0.stderr
        if (stdout !== res0.stdout || stderr !== res0.stderr) {
          res = { ...res0, stdout, stderr }
          r = { ...r0, result: res }
        }
      }
      const name = await activeCap($, e.agentId)
      const nocap = String(e.command ?? '').includes('NOCAP')
      const whole = res.stdout + (res.stderr ? `\n[stderr]\n${res.stderr}` : '')
      const repeat = nocap ? undefined : await memoRepeat($, e, whole, name, () => (CAPS[name] ? trim(whole, '', name, CAPS[name], CAPS[name].lines, CAPS[name].chars).text.length : whole.length))
      if (repeat) return repeat
      if (name === 'off' || nocap) return r
      const cap = CAPS[name]
      if (countLines(whole) <= cap.lines && whole.length <= cap.chars) return r
      // The engine can't delete files, so 50 numbered slots are reused: the folder never grows past 50.
      const slot = await oneAtATime(async () => {
        const n = (((await $.store.get('outSlot')) as number) ?? 0) % 50
        await $.store.set('outSlot', n + 1)
        return n
      })
      const file = `out-${String(slot).padStart(2, '0')}.txt`
      const path = `${OUT_DIR}/${file}`
      // Safety: if the full output can't be saved, Claude gets all of it rather than lose a line.
      try { await $.fs.write(path, `$ ${e.command ?? ''}\n\n${whole}`) } catch { return r }
      const stderr = res.stderr ?? ''
      const [outLines, errLines] = share(countLines(res.stdout), countLines(stderr), cap.lines)
      const [outChars, errChars] = share(res.stdout.length, stderr.length, cap.chars)
      const out = trim(res.stdout, path, name, cap, outLines, outChars)
      const err = trim(stderr, path, name, cap, errLines, errChars)
      if (out.cut + err.cut <= 0) return r
      const tokens = Math.round((out.cut + err.cut) / 4)
      await update($, cutSaved, n => n + tokens)
      await update($, cuts, n => n + 1)
      await update($, lastCut, () => path)
      await update($, cutPage, () => 0)
      const week = weekOf(await $.clock.now())
      await changeStats($, s => {
        s.cuts[name] = (s.cuts[name] ?? 0) + 1
        s.saved[name] = (s.saved[name] ?? 0) + tokens
        s.slots[file] = { mode: name, opened: false }
        const w = weekEntry(s, week)
        w[`cut_${name}`] = (w[`cut_${name}`] ?? 0) + 1
        w.saved = (w.saved ?? 0) + tokens
        return true
      })
      return { result: { ...res, stdout: out.text, stderr: err.text } }
    })
  }

  // Counts Claude going back to a saved file: that is the sign a cut took too much. One count per cut.
  for (const tool of ['Read', 'Grep', 'Bash', 'PowerShell']) {
    on('tool.call', { tool }, async ($: any, e: any, next: any) => {
      const r = await next(e)
      const names = [...String(e.file_path ?? e.path ?? e.command ?? '').matchAll(SAVED_FILE)].map(m => m[1])
      if (names.length) {
        const week = weekOf(await $.clock.now())
        await changeStats($, s => {
          let changed = false
          for (const n of names) {
            const slot = s.slots[n]
            if (!slot || slot.opened) continue
            slot.opened = true
            s.opens[slot.mode] = (s.opens[slot.mode] ?? 0) + 1
            const w = weekEntry(s, week)
            w.opened = (w.opened ?? 0) + 1
            changed = true
          }
          return changed
        })
      }
      return r
    })
  }

  // The last cut's full output, a page at a time, so Max can see what was removed.
  on('ui.render', { component: 'Pane', requestId: CUTS }, async ($: any, e: any) => {
    const { Box, Text, Button } = $.ui.resolve(e)
    const path = await read($, lastCut)
    let text = ''
    try { text = path ? await $.fs.read(path) : '' } catch { /* shown below */ }
    if (!text) return <Text>{path ? `Could not read ${path}` : 'Nothing has been cut in this session.'}</Text>
    const lines = text.split('\n')
    const pages = Math.max(1, Math.ceil(lines.length / PAGE_LINES))
    const page = Math.min(await read($, cutPage), pages - 1)
    const shown = lines.slice(page * PAGE_LINES, (page + 1) * PAGE_LINES).map(l => (l.length > 300 ? l.slice(0, 300) + '…' : l))
    const s = await loadStats($)
    const tally = Object.keys(CAPS).map(m => `${m} ${s.cuts[m] ?? 0}/${s.opens[m] ?? 0}`).join(', ')
    return (
      <Box flexDirection="column">
        <Text dimColor>{path} - page {page + 1} of {pages}, {lines.length} lines</Text>
        <Text>{shown.join('\n')}</Text>
        <Text dimColor>All sessions, cuts/saved files Claude went back to: {tally}</Text>
        <Box flexDirection="row" gap={1}>
          {page > 0 && <Button key="cut-prev" label="← Earlier" onPress={() => update($, cutPage, () => page - 1)} />}
          {page < pages - 1 && <Button key="cut-next" label="Later →" onPress={() => update($, cutPage, () => page + 1)} />}
          <Button key="cut-ask" label="Ask Claude about it" onPress={() => $.prompt.fill({ text: `Look in ${path} (Grep it or Read a slice): `, mode: 'insert' })} />
        </Box>
      </Box>
    )
  })

  // 3. Saved prompts.
  on('ui.render', { component: 'Pane', requestId: PROMPTS }, async ($: any, e: any) => {
    const { Box, Text, Button, Input } = $.ui.resolve(e)
    await read($, prTick)
    const del = await read($, prDel)
    const grp = await read($, prGroup)
    const tag = await read($, prTag)
    const typed = await read($, prQuery)
    const q = typed.toLowerCase()
    const isH = (await read($, prTab)) === 'harness'
    const list: Harness[] = isH ? await harnesses($) : await prompts($)
    const groups = isH ? harnessGroups(list) : await groupList($)
    const words = q.split(/\s+/).filter(Boolean)
    const hit = (p: Harness) => {
      const hay = p.hay ?? `${p.text} ${p.file ?? ''}`.toLowerCase()
      return words.every(w => hay.includes(w))
    }
    const inGrp = (p: Harness) => (grp ? (p.groups ?? []).includes(grp) : true)
    // Array.sort is stable, so equal uses keep the library's order.
    const found = [...list].filter(p => hit(p) && inGrp(p)).sort((a, b) => b.uses - a.uses)
    // A harness named for the words comes before one that only mentions them.
    const named = (p: Harness) => words.every(w => p.text.toLowerCase().includes(w))
    const shown = isH && words.length ? [...found.filter(named), ...found.filter(p => !named(p))] : found
    const all = isH || grp || words.length ? shown : shown.filter(p => !p.file).slice(0, TOP)
    const pages = Math.max(1, Math.ceil(all.length / PAGE))
    const page = Math.min(await read($, prPage), pages - 1)
    const rows = all.slice(page * PAGE, (page + 1) * PAGE)
    const today = isH ? undefined : daily(list.filter(p => !p.file))
    const tagged = tag ? list.find(p => key(p) === tag) : undefined
    const setGrp = (x: string) => async () => {
      await update($, prPage, () => 0)
      await update($, prGroup, () => x)
    }
    const setQuery = async (x: string) => {
      await update($, prPage, () => 0)
      await update($, prQuery, () => x)
    }
    const setTab = (x: string) => async () => {
      await update($, prPage, () => 0)
      await update($, prGroup, () => '')
      await update($, prTag, () => '')
      await update($, prDel, () => '')
      await update($, prTab, () => x)
    }
    const use = (p: Harness, how: 'send' | 'paste' | 'append') => (isH ? useHarness($, p, how) : usePrompt($, p, how))
    return (
      <Box flexDirection="column">
        {Input && (
          <Input key="pr-q" label="🔍" placeholder={isH ? 'search the harnesses, whole text' : 'search the prompts'} value={typed} submitLabel="search" autoFocus
            onInput={(x: string) => void setQuery(x)} onSubmit={(x: string) => void setQuery(x)} />
        )}
        <Box flexDirection="row" gap={1}>
          <Button key="pr-tab-p" label={isH ? '💬 Prompts' : '[💬 Prompts]'} onPress={setTab('prompts')} />
          <Button key="pr-tab-h" label={isH ? '🧷 Harnesses' : '[🧷 Harnesses]'} onPress={setTab('harness')} />
        </Box>
        <Text dimColor>{isH
          ? 'A harness is standing orders with no job of its own. ▶ sends it, wrapped around what is in the box · 📋 pastes the same · 📎 adds it after the box'
          : "A prompt is one job. ▶ sends it · 📋 pastes the whole prompt in the box · 📎 adds it after what is in the box · 🏷 groups · {box} becomes what you typed"}</Text>
        {today && (
          <Box key="pr-day" flexDirection="row" gap={1}>
            <Button key="pr-day-s" label="☀ ▶" onPress={() => usePrompt($, today, 'send')} />
            <Button key="pr-day-p" label="📋" onPress={() => usePrompt($, today, 'paste')} />
            <Text wrap="truncate-end">Prompt of the day: {today.text}</Text>
          </Box>
        )}
        <Box flexDirection="row" gap={1} flexWrap="wrap">
          <Button key="pr-g-top" label={isH ? (grp ? '🧷 All' : '[🧷 All]') : (grp ? '⭐ Most used' : '[⭐ Most used]')} onPress={setGrp('')} />
          {groups.map(x => {
            const n = list.filter(p => (p.groups ?? []).includes(x.emoji)).length
            const lab = `${x.emoji} ${x.name} ${n}`
            return <Button key={`pr-g-${x.emoji}`} label={grp === x.emoji ? `[${lab}]` : lab} onPress={setGrp(x.emoji)} />
          })}
        </Box>
        {!isH && <Box flexDirection="row" gap={1} flexWrap="wrap">
          <Button key="pr-rand" label="🎲 Surprise me" onPress={() => {
            const pool = shown.length ? shown : list
            return usePrompt($, pool[Math.floor(Math.random() * pool.length)]!, 'paste')
          }} />
          <Button key="pr-blend" label="🌀 Blend think+create+manifest" onPress={() => blend($, list)} />
          <Button key="pr-add" label={`＋ Save the box${grp ? ` to ${grp}` : ''}`} onPress={async () => {
            const { text } = await $.prompt.read()
            const t = text.trim()
            if (!t) return toast($, 'The prompt box is empty: type the prompt first, then save it')
            if (list.some(p => p.text === t)) return toast($, 'Already saved')
            await savePrompts($, [...list, { text: t, uses: 0, groups: grp ? [grp] : [] }])
            toast($, grp ? `Saved to ${grp}` : 'Saved')
          }} />
          <Button key="pr-newg" label="＋ New group (box: emoji name)" onPress={() => newGroup($, groups)} />
          {grp && (del === `group:${grp}`
            ? <Button key="pr-delg" label={`really delete group ${grp}? (its prompts stay)`} onPress={async () => {
              await saveGroups($, groups.filter(x => x.emoji !== grp), grp)
              await savePrompts($, list.map(p => ({ ...p, groups: (p.groups ?? []).filter(x => x !== grp) })))
              await update($, prGroup, () => '')
              await update($, prDel, () => '')
            }} />
            : <Button key="pr-delg" label={`❌ group ${grp}`} onPress={() => update($, prDel, () => `group:${grp}`)} />)}
        </Box>}
        {!isH && tagged && (
          <Box key="pr-tag" flexDirection="row" gap={1} flexWrap="wrap">
            <Text>🏷 Groups for “{tagged.text.slice(0, 40)}”:</Text>
            {groups.map(x => {
              const has = (tagged.groups ?? []).includes(x.emoji)
              return <Button key={`pr-t-${x.emoji}`} label={has ? `✓${x.emoji}` : x.emoji} onPress={() => savePrompts($, list.map(p => (key(p) === tag
                ? { ...p, groups: has ? (p.groups ?? []).filter(y => y !== x.emoji) : [...(p.groups ?? []), x.emoji] }
                : p)))} />
            })}
            <Button key="pr-t-done" label="done" onPress={() => update($, prTag, () => '')} />
          </Box>
        )}
        {!isH && !grp && !words.length && <Text dimColor>Showing the {rows.length} most used. Pick a group or search to see all {list.length}.</Text>}
        {rows.length === 0 && <Text dimColor>{words.length ? `Nothing here matches “${typed}”.` : isH ? 'No harnesses here yet: add a .md file to C:/Autotrade/harnesses/<purpose>/.' : 'No prompts here yet: 🏷 a prompt to add it, or ＋ save the box.'}</Text>}
        {pages > 1 && (
          <Box key="pr-pages" flexDirection="row" gap={1}>
            <Button key="pr-prev" label="◀" onPress={() => update($, prPage, () => Math.max(0, page - 1))} />
            <Text>page {page + 1} of {pages} · {all.length} {isH ? 'harnesses' : 'prompts'} · 🔍 search to narrow</Text>
            <Button key="pr-next" label="▶ more" onPress={() => update($, prPage, () => Math.min(pages - 1, page + 1))} />
          </Box>
        )}
        {rows.map((p, i) => (
          <Box key={`pr-${i}`} flexDirection="row" gap={1}>
            <Button key={`pr-s-${i}`} label="▶" onPress={() => use(p, 'send')} />
            <Button key={`pr-e-${i}`} label="📋" onPress={() => use(p, 'paste')} />
            <Button key={`pr-a-${i}`} label="📎" onPress={() => use(p, 'append')} />
            {!isH && <Button key={`pr-t-${i}`} label="🏷" onPress={() => update($, prTag, () => (tag === key(p) ? '' : key(p)))} />}
            {isH ? null : del === key(p)
              ? <Button key={`pr-d-${i}`} label="really delete?" onPress={async () => {
                await savePrompts($, list.filter(x => key(x) !== key(p)))
                await update($, prDel, () => '')
              }} />
              : <Button key={`pr-d-${i}`} label="❌" onPress={() => update($, prDel, () => key(p))} />}
            <Text wrap="truncate-end">{(p.groups ?? []).join('')} {p.text}{p.uses ? `  (${p.uses}×)` : ''}</Text>
          </Box>
        ))}
      </Box>
    )
  })
}

export async function limitPast($: any) {
  return read($, guardFired)
}

// Called from register.tsx's only turn.complete hook, for the main agent's replies.
// At the end of a turn. Another open question keeps its place, and this one waits for the next turn.
export async function longAsk($: any) {
  if ((await read($, longAsked)) || (await read($, ctxTok)) < LONG_AT || (await read($, ask)) || (await read($, handoff))) return
  await update($, longAsked, () => true)
  await update($, ask, () => 'long')
}

export async function turnDone($: any) {
  const t = await $.clock.now()
  await update($, busy, () => false)
  await update($, lastDone, () => t)
  await update($, now, () => t)
  const armedList = (await read($, oneShotStarted)) ? await armedChanges($) : []
  if ((await read($, oneShotStarted)) && (await disarm($))) {
    toast($, armedList.length ? `1× One reply done: modes are back as they were (it used ${armedList.join(', ')})` : '1× One reply done: nothing had been changed for it')
    return
  }
  if (await read($, once)) {
    await update($, once, () => false)
    await update($, mode, () => 'full')
    toast($, '⚡ One cheap reply done: back to the full model')
  }
  if ((await read($, capMode)) === 'off') {
    await update($, capMode, () => 'auto')
    toast($, '📏 One uncut reply done: back to auto')
  }
}

async function measureInto($: any, context: any, rateLimits: any[], cost: any) {
  const tokens = context?.tokens ?? 0
  const win = context?.window ?? 0
  await update($, ctxTok, () => tokens)
  await update($, ctxWin, () => win)
  const worst = Math.max(0, ...rateLimits.map(r => r.percentUsed ?? 0))
  const worstOne = rateLimits.find(r => (r.percentUsed ?? 0) === worst)
  worstKind = worstOne ? short(worstOne.kind) : ''
  worstReset = worstOne?.resetsAt ?? ''
  await update($, limitPct, () => worst)
  await guardCheck($)
  await update($, limits, () => rateLimits.map(r => `${short(r.kind)} ${Math.round(r.percentUsed)}%${clockTime(r.resetsAt)}`).join(' · '))
  if (cost && typeof cost.usd === 'number') await update($, usd, () => cost.usd)
  const pct = win ? (tokens / win) * 100 : 0
  if (pct >= 80 && !warned.has('ctx80')) {
    warned.add('ctx80')
    toast($, `🧠 This chat is ${Math.round(pct)}% full: 📦 Handoff or 🧹 Compact soon`)
  }
  if (worst >= 90 && !warned.has('rl90')) {
    warned.add('rl90')
    toast($, `⏳ ${Math.round(worst)}% of a usage limit is used: ⚡ Lite or Cheap saves the rest`)
  }
  if (worst >= 95 && !warned.has('rl95')) {
    warned.add('rl95')
    toast($, `⛔ ${Math.round(worst)}% of a usage limit is used: finish the current step and hand off`)
  }
  if (beforeCompact && tokens && tokens < beforeCompact * 0.8) {
    toast($, `🧹 Compacted: ${k(beforeCompact)} → ${k(tokens)} tokens`)
    beforeCompact = 0
  }
}

// The ⭐ view shows this many; a group or a search shows all.
const TOP = 15
const PAGE = 30
const DEEP = ['🧠', '💗', '🌱', '🎨', '✨']
// A file prompt is known by its path (its text is only a label), every other prompt by its text.
const key = (p: Saved) => (p.file ? `file:${p.file}` : p.text)
const label = (name: string) => name.replace(/\.md$/i, '').replace(/^claude-code-(prompt-)?/, '').replace(/[-_]+/g, ' ')

// Max's saves and changes come first, then every library prompt and prompt file he has not deleted ('gone').
async function prompts($: any): Promise<Saved[]> {
  const v = await $.store.get('prompts')
  const stored: Saved[] = Array.isArray(v) ? v : []
  const g = await $.store.get('gone')
  const gone = new Set<string>(Array.isArray(g) ? g : [])
  const have = new Set(stored.map(key))
  const out = stored.map(p => (p.groups ? p : { ...p, groups: LIBRARY.find(l => l.text === p.text)?.groups ?? [] }))
  for (const p of await builtIn($)) if (!have.has(key(p)) && !gone.has(key(p))) out.push({ ...p })
  return out
}
// Only what differs from the built-in prompts is stored: Max's own, and built-ins he used or regrouped. A built-in
// missing from the list was deleted, and 'gone' keeps it from coming back.
async function savePrompts($: any, list: Saved[]) {
  const base = new Map((await builtIn($)).map(p => [key(p), p]))
  const kept = new Set(list.map(key))
  const g = await $.store.get('gone')
  const gone = new Set<string>(Array.isArray(g) ? g : [])
  for (const k of base.keys()) if (!kept.has(k)) gone.add(k)
  const same = (p: Saved, b?: Saved) => !!b && p.uses === b.uses && (p.groups ?? []).join() === (b.groups ?? []).join()
  await $.store.set('prompts', list.filter(p => !same(p, base.get(key(p)))))
  await $.store.set('gone', [...gone])
  await update($, prTick, n => n + 1)
}
const builtIn = async ($: any) => [...LIBRARY, ...(await promptFiles($))]
// The .md prompt files in PROMPT_DIRS (in living_prompts itself only LP-*.md), then the ones scan/scan_prompts.py
// found across Autotrade and the SLOP folders. Read when used, never written.
async function promptFiles($: any): Promise<Saved[]> {
  const out: Saved[] = []
  for (const dir of PROMPT_DIRS) {
    let ents: any[] = []
    try { ents = await $.fs.list(dir) } catch { continue }
    for (const f of ents) {
      if (f.kind !== 'file' || !/\.md$/i.test(f.name) || /^(MANIFEST|README)\.md$/i.test(f.name)) continue
      if (dir === PROMPT_DIRS[0] && !/^LP-/.test(f.name)) continue
      out.push({ text: `📄 ${label(f.name)}`, uses: 0, groups: [SAVED_GROUP], file: `${dir}/${f.name}` })
    }
  }
  const have = new Set(out.map(key))
  for (const f of (await found($)).prompts) {
    const p = { text: `📄 ${f.label}`, uses: 0, groups: [f.group], file: f.file }
    if (!have.has(key(p))) out.push(p)
  }
  return out
}
// The scanner's index; empty until it has run.
async function found($: any): Promise<Found> {
  try {
    const v = JSON.parse(await $.fs.read(FOUND))
    return { groups: Array.isArray(v.groups) ? v.groups : [], prompts: Array.isArray(v.prompts) ? v.prompts : [] }
  } catch {
    return { groups: [], prompts: [] }
  }
}
// Max's groups (or the starting ones), plus the scanner's groups he has not deleted.
async function groupList($: any): Promise<Group[]> {
  const v = await $.store.get('groups')
  const g = await $.store.get('goneGroups')
  const out = Array.isArray(v) ? [...(v as Group[])] : [...GROUPS]
  const gone = new Set<string>(Array.isArray(g) ? g : [])
  for (const x of (await found($)).groups) if (!gone.has(x.emoji) && !out.some(y => y.emoji === x.emoji)) out.push(x)
  return out
}
async function saveGroups($: any, groups: Group[], deleted?: string) {
  await $.store.set('groups', groups)
  if (deleted) {
    const g = await $.store.get('goneGroups')
    await $.store.set('goneGroups', [...(Array.isArray(g) ? g : []), deleted])
  }
  await update($, prTick, n => n + 1)
}
async function newGroup($: any, groups: Group[]) {
  const m = (await $.prompt.read()).text.trim().match(/^(\S+)\s+(.+)$/)
  if (!m || /[\p{L}\p{N}]/u.test(m[1])) return toast($, 'Type an emoji and a name in the prompt box first, like: 🔥 Fire')
  if (groups.some(x => x.emoji === m[1])) return toast($, `There is already a ${m[1]} group`)
  await saveGroups($, [...groups, { emoji: m[1], name: m[2] }])
  await $.prompt.fill({ text: '', mode: 'replace' })
  await update($, prGroup, () => m[1])
  toast($, `Made ${m[1]} ${m[2]}: 🏷 any prompt to put it in`)
}
// The harness files, purpose folders in PURPOSES' order, then any new folder. Read, never written; nothing is counted.
// A file is read again only when its size or time changed, so typing in the search does not re-read 1,200 files.
// hay is what the search looks through: name, line, purpose/file name and whole text, not the folder every file shares.
type Harness = Saved & { hay?: string }
const purposeOf = (dir: string) => PURPOSES.find(x => x.dir === dir) ?? { dir, emoji: `🧷${dir}`, name: dir }
const harnessCache = new Map<string, { stamp: string; row: Harness }>()
const HARNESS_READS = 32
// Listing the folders costs about 160 ms, too much for every key pressed: a newly dropped file shows within this time.
const HARNESS_FRESH_MS = 5000
let harnessList: { at: number; rows: Harness[] } | null = null
async function harnesses($: any): Promise<Harness[]> {
  const now = Date.now()
  if (harnessList && now - harnessList.at < HARNESS_FRESH_MS) return harnessList.rows
  const rows = await listHarnesses($)
  harnessList = { at: now, rows }
  return rows
}
async function listHarnesses($: any): Promise<Harness[]> {
  let dirs: any[] = []
  try { dirs = await $.fs.list(HARNESS_DIR) } catch { return [] }
  const names = dirs.filter(d => d.kind === 'dir').map(d => d.name as string)
  const known = PURPOSES.map(x => x.dir).filter(d => names.includes(d))
  const found: { dir: string; name: string; file: string; stamp: string }[] = []
  for (const dir of [...known, ...names.filter(d => !known.includes(d)).sort()]) {
    let ents: any[] = []
    try { ents = await $.fs.list(`${HARNESS_DIR}/${dir}`) } catch { continue }
    for (const f of ents) {
      if (f.kind !== 'file' || !/\.md$/i.test(f.name)) continue
      found.push({ dir, name: f.name, file: `${HARNESS_DIR}/${dir}/${f.name}`, stamp: `${f.size}:${f.mtimeMs}` })
    }
  }
  const stale = found.filter(x => harnessCache.get(x.file)?.stamp !== x.stamp)
  for (let i = 0; i < stale.length; i += HARNESS_READS) {
    await Promise.all(stale.slice(i, i + HARNESS_READS).map(async x => {
      let raw = ''
      try { raw = await $.fs.read(x.file) } catch { harnessCache.delete(x.file); return }
      const { meta, body } = parseHarness(raw)
      const name = meta.name || label(x.name)
      const text = meta.when ? `${name}: ${meta.when}` : name
      harnessCache.set(x.file, { stamp: x.stamp, row: { text, uses: 0, groups: [purposeOf(x.dir).emoji], file: x.file, hay: `${text} ${x.dir}/${x.name} ${body}`.toLowerCase() } })
    }))
  }
  return found.flatMap(x => {
    const c = harnessCache.get(x.file)
    return c ? [c.row] : []
  })
}
// What a harness sends: its text, without the header it was filed under or the header a copied agent file came with.
function harnessText(raw: string) {
  const { body } = parseHarness(raw)
  const inner = parseHarness(body)
  return (inner.meta.name || inner.meta.description ? inner.body : body).trim()
}
// Only purposes that hold a harness, in the order the files came.
function harnessGroups(list: Harness[]): Group[] {
  const out: Group[] = []
  for (const p of list) {
    const e = p.groups![0]!
    if (out.some(x => x.emoji === e)) continue
    const known = PURPOSES.find(x => x.emoji === e)
    out.push({ emoji: e, name: known ? known.name : e.replace('🧷', '') })
  }
  return out
}
// A harness has no job of its own: the job is what is in the box, placed under it. Read fresh from disk when used.
async function useHarness($: any, p: Harness, how: 'send' | 'paste' | 'append') {
  let body = ''
  try { body = harnessText(await $.fs.read(p.file!)) } catch { return toast($, `Could not read ${p.file}`) }
  const box = (await $.prompt.read()).text.trim()
  await fillText($, how !== 'append' && box ? `${body}\n\n---\nThe job: {box}` : body, how)
}
// send: submit it · paste: the whole prompt goes in front of what is in the box · append: add it after what is in the box.
// {box} takes the box's text; with an empty box a pasted prompt keeps {box} for Max to fill in.
async function fillText($: any, text: string, how: 'send' | 'paste' | 'append') {
  const box = (await $.prompt.read()).text.trim()
  let t = text
  if (how === 'append') return $.prompt.fill({ text: box ? `\n\n${t}` : t, mode: 'append' })
  if (t.includes('{box}')) {
    if (!box && how === 'send') return toast($, 'This prompt uses {box}: type something in the prompt box first, or 📋 paste it')
    if (box) t = t.split('{box}').join(box)
  }
  // {box} took the box's text into the prompt, so the box may go; any other prompt leaves his text where it is.
  const took = text.includes('{box}') && Boolean(box)
  if (how === 'send') await submitKeep($, t, took)
  else if (took) await $.prompt.fill({ text: t, mode: 'replace' })
  else await placePrompt($, t)
}
async function usePrompt($: any, p: Saved, how: 'send' | 'paste' | 'append') {
  let text = p.text
  if (p.file) {
    try { text = await $.fs.read(p.file) } catch { return toast($, `Could not read ${p.file}`) }
  }
  const list = await prompts($)
  await savePrompts($, list.map(x => (key(x) === key(p) ? { ...x, uses: x.uses + 1 } : x)))
  await fillText($, text, how)
}
// One random prompt from each of Think, Create and Manifest, as three steps in the box.
async function blend($: any, list: Saved[]) {
  const pick = (emoji: string) => {
    const pool = list.filter(p => !p.file && (p.groups ?? []).includes(emoji))
    return pool.length ? pool[Math.floor(Math.random() * pool.length)]!.text : ''
  }
  const steps = ['🧠', '🎨', '✨'].map(pick).filter(Boolean)
  if (!steps.length) return toast($, 'The 🧠, 🎨 and ✨ groups are empty')
  await fillText($, `Three moves, in order:\n${steps.map((s, i) => `${i + 1}. ${s}`).join('\n')}`, 'paste')
}
// Same prompt all day, a new one tomorrow, from the five deep groups.
function daily(list: Saved[]): Saved | undefined {
  const pool = list.filter(p => (p.groups ?? []).some(x => DEEP.includes(x)))
  return pool.length ? pool[Math.floor(Date.now() / 86400000) % pool.length] : undefined
}

// ---------- the band's second row and its questions ----------
const COMPACT_KEEP = {
  tasks: "Keep every ask Max made, verbatim, with DONE (evidence) or OPEN; decisions and why; file paths and commit shas; the exact next step. Drop tool output and finished detail.",
  code: 'Keep file paths, function names, what the current change is for, test commands and their results, open bugs and the exact next step. Drop chatter and finished detail.',
}



// Returns the question row when the band is asking one, else undefined.
export async function question($: any, els: any) {
  const { Box, Text, Button } = els
  const q = await read($, ask)
  if (!q) return undefined
  const tok = await read($, ctxTok)
  const win = await read($, ctxWin)
  const pct = win ? Math.round((tok / win) * 100) : 0
  // A press on a question that has already closed does nothing, so a double press can't run the job twice.
  const act = (job: () => unknown) => async () => {
    if (await closeAsk($, q)) await job()
  }
  const no = <Button key="q-no" label="Cancel" onPress={() => closeAsk($, q)} />
  // The words get a row of their own, so the Buttons sit in one place however long the words are.
  const row = (...children: any[]) => <Box flexDirection="row" gap={1} flexWrap="wrap">{children}</Box>
  const asking = (words: string, ...buttons: any[]) => (
    <Box flexDirection="column">
      <Text>{words}</Text>
      {row(...buttons)}
    </Box>
  )
  if (q === 'compact') {
    const go = (how: 'tasks' | 'code') => act(async () => {
      beforeCompact = tok
      await $.command.run({ command: 'compact', args: COMPACT_KEEP[how] })
    })
    return asking(pct < 30
      ? `🧹 The chat is only ${pct}% full, so compacting saves little and Claude forgets detail. Compact anyway?`
      : `🧹 Squash this chat (${k(tok)} tokens) into a summary? Claude keeps working but forgets detail.`,
    <Button key="q-tasks" label="Keep tasks & decisions" onPress={go('tasks')} />,
    <Button key="q-code" label="Keep code details" onPress={go('code')} />,
    no)
  }
  if (q === 'long') {
    return asking(`📦 This chat is at ~${k(tok)} tokens, and every later reply carries all of them. Hand off now? Asked once per chat.`,
      <Button key="q-long-go" label="Hand off" onPress={act(async () => {
        await update($, handoff, () => 'waiting')
        await submitKeep($, 'handoff')
      })} />,
      <Button key="q-long-no" label="Keep going" onPress={() => closeAsk($, q)} />)
  }
  if (q === 'wait') {
    const at = Date.parse(worstReset)
    const send = async () => {
      const { text } = await $.prompt.read()
      const words = String(text ?? '').trim()
      if (!words) return toast($, '⏰ Type the prompt in the box first, then press this again.')
      if (!(await closeAsk($, q))) return
      await startWait($, words, at)
      await $.prompt.fill({ text: '', mode: 'replace' }).catch(() => undefined)
      toast($, `⏰ Saved. It goes out when the ${worstKind || 'usage'} limit${clockTime(worstReset)}. Press ⏰ to cancel; it goes back in the box.`)
    }
    return asking(`⏰ Send the prompt in the box when the ${worstKind || 'usage'} limit${clockTime(worstReset)}? The cache will have run out by then, so that message rereads this chat (~${k(tok)} tokens) at full price. A handoff first is cheaper for a big chat.`,
      <Button key="q-wait-send" label="Send it at the reset" onPress={send} />,
      no)
  }
  if (q === 'profile') {
    const choose = (p: Profile) => act(async () => {
      const look = await applyProfile($, p)
      toast($, `🧰 ${p.name}: ⚡ ${p.mode}, 📏 ${p.cap}, 🤖 ${p.helpers}, 💪 ${p.effort}${look}`)
    })
    const chooseOne = (p: Profile) => act(async () => {
      await oneReplyProfile($, p)
      toast($, `1× Next reply: ${p.name}. Everything goes back after it`)
    })
    const here = await read($, hereCwd)
    const forHere = await folderMine($)
    const saveHere = act(async () => {
      const cwd = here || String(await $.session.cwd())
      const map = folderMap(await read($, minesByCwd))
      map[folderKey(cwd)] = { name: 'Mine', ...(await currentSetup($)) }
      const text = JSON.stringify(map)
      await update($, hereCwd, () => cwd)
      await update($, minesByCwd, () => text)
      await $.store.set('minesByCwd', text)
      toast($, `💾 Saved as Mine for ${cwd}: a new chat in this folder starts on it. Safeguards are not part of it.`)
    })
    const forgetHere = act(async () => {
      const map = folderMap(await read($, minesByCwd))
      const key = Object.keys(map).filter(f => mineFor({ [f]: map[f] }, here)).sort((a, b) => b.length - a.length)[0]
      if (key !== undefined) delete map[key]
      const text = JSON.stringify(map)
      await update($, minesByCwd, () => text)
      await $.store.set('minesByCwd', text)
      toast($, `❌ ${key} no longer has its own Mine`)
    })
    const report = act(async () => {
      await writeReport($)
      await $.ui.open({ id: REPORT, title: 'Weekly button report' })
    })
    const savedMine = savedProfile(await read($, myProfile))
    const save = act(async () => {
      const setup = JSON.stringify({ name: 'Mine', ...(await currentSetup($)) })
      await update($, myProfile, () => setup)
      await $.store.set('myProfile', setup)
      toast($, '💾 Saved as Mine: it is in 🧰 from now on, across restarts')
    })
    // Defaults clears what a new session clears. The 🚧 and 🔒 safeguards go off only by their own buttons.
    const defaults = act(async () => {
      await update($, oneShot, () => '')
      await update($, oneShotStarted, () => false)
      await applyProfile($, PROFILES.normal)
      const kept = [(await read($, guardAt)) > 0 && '🚧 guard', (await read($, lookOnly)) && '🔒 look only'].filter(Boolean).join(' and ')
      toast($, `↺ Defaults: Full, auto, helpers same, session effort${kept ? `. Still on: ${kept}` : ''}`)
    })
    return (
      <Box flexDirection="column">
        <Text>🧰 Set several modes at once. <Text dimColor>Frugal: Lite, tight, Sonnet helpers. Test run: Lite, errors, Sonnet helpers. Deep: Full, cap on, xhigh. Audit: 🔒 look only, cap on, Sonnet helpers.</Text></Text>
        {row(
          <Button key="q-defaults" label="↺ Defaults" onPress={defaults} />,
          <Button key="q-normal" label="Normal" onPress={choose(PROFILES.normal)} />,
          <Button key="q-frugal" label="Frugal" onPress={choose(PROFILES.frugal)} />,
          <Button key="q-test" label="Test run" onPress={choose(PROFILES.test)} />,
          <Button key="q-deep" label="Deep" onPress={choose(PROFILES.deep)} />,
          <Button key="q-audit" label="Audit" onPress={choose(PROFILES.audit)} />,
          savedMine && <Button key="q-mine" label="Mine" onPress={choose(savedMine)} />,
          forHere && <Button key="q-mine-here" label="Mine for this folder" onPress={choose(forHere)} />,
          no,
        )}
        {row(
          <Button key="q1-frugal" label="1× Frugal" onPress={chooseOne(PROFILES.frugal)} />,
          <Button key="q1-test" label="1× Test run" onPress={chooseOne(PROFILES.test)} />,
          <Button key="q1-deep" label="1× Deep" onPress={chooseOne(PROFILES.deep)} />,
          <Button key="q1-audit" label="1× Audit" onPress={chooseOne(PROFILES.audit)} />,
          <Button key="q-report" label="📊 Weekly report" onPress={report} />,
        )}
        {row(
          <Button key="q-save" label="💾 Save current as Mine" onPress={save} />,
          <Button key="q-save-here" label="💾 Save as Mine for this folder" onPress={saveHere} />,
          forHere && <Button key="q-forget-here" label="❌ Forget this folder's Mine" onPress={forgetHere} />,
        )}
      </Box>
    )
  }
  const to = q.slice(5)
  const set = (one: boolean) => act(() => setMode($, to, one))
  return asking(to === 'cheap'
    ? `⚡ Cheap: Sonnet at low effort. Switching models makes the next message reread the chat (${k(tok)} tokens) without the cache discount, so it pays off most in a new or short chat.`
    : `⚡ Lite: same model, low effort: shorter thinking on easy jobs. Hard jobs may come out worse.`,
  <Button key="q-once" label="Just the next reply" onPress={set(true)} />,
  <Button key="q-on" label="Until I switch back" onPress={set(false)} />,
  to === 'cheap' && <Button key="q-full" label="⚡ Back to Full" onPress={act(() => setMode($, 'full'))} />,
  no)
}

// Two rows, so a press never moves a Button under the pointer: the modes keep one width through their whole cycle, and
// a Button that comes and goes (⏰, last cut) or changes its words (📦) sits at the end of its row.
export async function toolButtons($: any, els: any) {
  const { Button } = els
  const m = await read($, mode)
  const one = await read($, once)
  const cap = await read($, capMode)
  const cutCount = await read($, cuts)
  const capName = cap === 'auto' ? `auto: ${await activeCap($)}` : cap === 'on' ? 'cap on' : cap === 'off' ? 'off (1 reply)' : cap
  const label = m === 'full' ? '⚡ Full' : `⚡ ${m === 'lite' ? 'Lite' : 'Cheap'}${one ? ' (1 reply)' : ''}`
  const help = await read($, helpers)
  const look = await read($, lookOnly)
  const guard = await read($, guardAt)
  const pick = await read($, effortPick)
  const seen = await read($, effortSeen)
  const effortName = m !== 'full' ? 'low (⚡)' : pick === 'session' ? `session${seen ? `: ${seen}` : ''}` : pick
  const armed = (await read($, oneShot)) !== ''
  // The label says Normal only when all four settings match, so a change on 🤖 or 💪 can't hide behind it.
  const savedMine = savedProfile(await read($, myProfile))
  const known = [...Object.values(PROFILES), ...(savedMine ? [savedMine] : [])]
  const preset = known.find(p => p.mode === m && p.cap === cap && p.helpers === help && p.effort === pick && !one && (!p.look || look))
  const pastLine = await read($, guardFired)
  const waiting = await read($, waitAt)
  const canWait = pastLine && !isNaN(Date.parse(worstReset))
  return {
    actions: [
      <Button key="prompts" label="💬 Prompts" onPress={() => $.ui.open({ id: PROMPTS, title: 'Prompts and harnesses', focus: true })} />,
      <Button key="compact" label="🧹 Compact" onPress={() => update($, ask, () => 'compact')} />,
      <Button key="suggest" label="🎯 suggest" onPress={() => suggestMode($)} />,
    ],
    modes: [
      <Button key="profile" label={fit(`🧰 ${preset?.name ?? 'custom'}`, '🧰 Test run')} onPress={() => update($, ask, () => 'profile')} />,
      <Button key="mode" hotkey="m" label={fit(label, '⚡ Cheap (1 reply)')} onPress={async () => {
        const from = await read($, mode)
        await (from === 'cheap' ? setMode($, 'full') : update($, ask, () => `mode:${from === 'full' ? 'lite' : 'cheap'}`))
      }} />,
      <Button key="cap" label={fit(`📏 ${capName}`, '📏 off (1 reply)')} onPress={async () => {
        let to = CAP_ORDER[0]
        await update($, capMode, (v: any) => (to = after(CAP_ORDER, v)))
        toast($, `📏 ${CAP_SAYS[to]}.${await previewCap($, to)}`)
      }} />,
      <Button key="effort" label={fit(`💪 effort ${effortName}`, '💪 effort session: medium')} onPress={async () => {
        let to = EFFORT_ORDER[0]
        await update($, effortPick, (v: any) => (to = after(EFFORT_ORDER, v)))
        const costly = to === 'xhigh' || to === 'max' ? '. Costs more: every step thinks longer' : ''
        toast($, `💪 ${to === 'session' ? 'Effort follows the session setting' : `Effort ${to} on Full replies in the main chat${costly}`}${(await read($, mode)) !== 'full' ? ' (⚡ Lite and Cheap stay on low)' : ''}.${await previewSteps($, 'effort:')}`)
      }} />,
      <Button key="helpers" label={fit(`🤖 helpers ${help}`, '🤖 helpers sonnet')} onPress={async () => {
        let to = HELPER_ORDER[0]
        await update($, helpers, (v: any) => (to = after(HELPER_ORDER, v)))
        toast($, `🤖 ${HELPER_SAYS[to]}.${await previewSteps($, 'agent:')}`)
      }} />,
      <Button key="guard" label={fit(`🚧 guard ${guard ? `${guard}%` : 'off'}`, '🚧 guard off')} onPress={async () => {
        let to = GUARD_ORDER[0]
        await update($, guardAt, (v: any) => (to = after(GUARD_ORDER, v)))
        await $.store.set('guardAt', to)
        toast($, to ? `🚧 Budget guard at ${to}%: past that share of a usage limit, Full drops to Lite and subagents to Sonnet` : '🚧 Budget guard off')
        await guardCheck($)
      }} />,
      <Button key="look" hotkey="l" label={fit(`🔒 ${look ? 'look only' : 'can edit'}`, '🔒 look only')} onPress={async () => {
        const on = !(await read($, lookOnly))
        await setLook($, on, false)
        toast($, on ? '🔒 Look only on: blocks edits, sends and orders, as far as a pattern can see them. A script it runs can still write' : '🔒 Look only off: edits, sends and orders are allowed again')
      }} />,
      <Button key="one" hotkey="o" label={fit(armed ? '1× armed (cancel)' : '1× next reply', '1× armed (cancel)')} onPress={async () => {
        if (await read($, oneShot)) {
          await disarm($)
          toast($, '1× Cancelled: modes are back as they were')
        } else {
          await arm($)
          toast($, '1× Change ⚡ 📏 🤖 💪 now: they go back after the next reply')
        }
      }} />,
      <Button key="memo" label={fit(await memoLabel($), '🧾 memo ~999k')} onPress={async () => { toast($, await pressMemo($)) }} />,
      ...(waiting ? [<Button key="wait" label={`⏰ waiting${clockTime(new Date(waiting).toISOString())} (cancel)`} onPress={async () => {
        const text = await read($, waitText)
        if (!text) return
        await clearWait($)
        await putBack($, text).catch(() => undefined)
        toast($, '⏰ Cancelled: the prompt is back in the box')
      }} />] : canWait ? [<Button key="wait" label="⏰ wait for the reset" onPress={() => update($, ask, () => 'wait')} />] : []),
      ...(cutCount ? [<Button key="cut-last" label={`📏 last cut (${cutCount})`} onPress={() => $.ui.open({ id: CUTS, title: 'Last cut output' })} />] : []),
    ],
  }
}

export async function meter($: any, els: any) {
  const { Box, Text } = els
  const tok = await read($, ctxTok)
  const win = await read($, ctxWin)
  const lim = await read($, limits)
  const worst = await read($, limitPct)
  const cost = await read($, usd)
  const done = await read($, lastDone)
  const b = await read($, busy)
  const t = await read($, now)
  const saved = await read($, cutSaved)
  const m = await read($, mode)
  const capNow = await read($, capMode)
  const look = await read($, lookOnly)
  const refused = (await read($, helpers)) === 'off'
  const dropped = await read($, guardDropped)
  const armedList = await armedChanges($)
  const pct = win ? Math.round((tok / win) * 100) : 0
  const left = done ? CACHE_MIN - Math.floor((t - done) / 60000) : CACHE_MIN
  const cache = b ? '🧊 cache: working' : done === 0 ? '' : left > 0 ? `🧊 cache ${left} min left` : `🧊 cache expired: next message rereads ~${k(tok)}`
  return (
    <Box flexDirection="row" gap={2} flexWrap="wrap">
      {win > 0 && <Text color={pct >= 85 ? 'error' : pct >= 70 ? 'warning' : 'success'}>
        🧠 {pct}% full ({k(tok)}/{k(win)}){pct >= 85 ? ' - 📦 hand off now' : ''}</Text>}
      {lim !== '' && <Text color={worst >= 90 ? 'error' : worst >= 70 ? 'warning' : undefined}>⏳ {lim}</Text>}
      {cost >= 0 && <Text dimColor>${cost.toFixed(2)}</Text>}
      {cache !== '' && <Text color={!b && left <= 0 ? 'error' : !b && left <= 10 ? 'warning' : undefined} dimColor={b || left > 10}>{cache}</Text>}
      {saved > 0 && <Text dimColor>📏 saved ~{k(saved)}</Text>}
      {m !== 'full' && <Text color="warning">⚡ {m} mode on</Text>}
      {capNow === 'errors' && <Text color="warning">📏 errors mode on</Text>}
      {look && <Text color="warning">🔒 look only: edits and orders blocked</Text>}
      {refused && <Text color="warning">🤖 subagents refused</Text>}
      {dropped && <Text color="warning">🚧 guard set Lite, subagents Sonnet</Text>}
      {armedList.length > 0 && <Text color="warning">{`1× armed: ${armedList.join(' · ')}`}</Text>}
    </Box>
  )
}
