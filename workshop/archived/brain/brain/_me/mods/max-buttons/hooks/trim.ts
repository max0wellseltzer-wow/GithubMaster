// Trims what a session starts with, without dropping any safety, faithful-reporting or tool-use text.
//   1. Tool descriptions: shorter text, written by hand, every fact and safety line kept (trim/desc/<Tool>.txt).
//   2. Tool placement: some tools wait behind ToolSearch, so their schemas leave the prompt (DEFER).
//   3. System prompt: a few low-value sections shortened or left out (trim/sect/<id>.txt).
//   4. Agent listing: long entries shortened, tool lists untouched.
// Every rewrite is guarded: it applies only when the engine's text still starts with the anchor it was written
// against, and only when it is shorter. Any failure, or a text the engine changed, falls back to the engine's own
// text, so a broken file here can never break a session.
// Optional trim/config.json: { "defer": ["Grep", ...] } replaces DEFER (an empty list turns deferral off).
// ListAgents only matters beside SendMessage, which is already deferred. A deferred tool costs one extra
// ToolSearch turn the first time a session uses it.

const DEFER = ['Agent', 'Skill', 'Grep', 'Glob', 'Write', 'Edit', 'ListAgents', 'AskUserQuestion']
const NEVER_DEFER = new Set(['ToolSearch', 'Read', 'Bash'])

// tool -> start of the engine text the rewrite was written against
const DESC: Record<string, string> = {
  Agent: 'Launch a new agent to handle complex, multi-step tasks.',
  Bash: 'Executes a bash command and returns its output.',
  Grep: 'Content search built on ripgrep.',
  Read: 'Reads a file from the local filesystem.',
  Skill: 'Invoke a skill.',
  Edit: 'Performs exact string replacement in a file.',
  ToolSearch: 'Fetches full schema definitions for deferred tools',
}

// system prompt section id -> start of the engine text, replaced by trim/sect/<id>.txt
const SECT: Record<string, string> = {
  session_guidance: '# Session-specific guidance',
  env_info_simple: '# Environment',
  context_management: '# Context management',
}
// Nothing is left out: the pronoun default stays (board limit: no lost rules).
const DROP: string[] = []

// Agent listing entries: [engine's description, shorter one]. A line the engine words differently is left as it is.
const TOOLS_EXPLORE = '(Tools: All tools except Agent, Artifact, ArtifactComments, ArtifactData, ArtifactCheck, ExitPlanMode, Edit, Write, NotebookEdit)'
const AGENTS: [string, string][] = [
  [
    'Read-only search agent for broad fan-out searches — when answering means sweeping many files, directories, or naming conventions and you only need the conclusion, not the file dumps. It reads excerpts rather than whole files, so it locates code; it doesn\'t review or audit it. Specify search breadth: "medium" for moderate exploration, "very thorough" for multiple locations and naming conventions.',
    'Read-only fan-out search agent: sweeps many files, directories or naming conventions and returns the conclusion, not file dumps. Reads excerpts, not whole files, so it locates code; it doesn\'t review or audit it. Specify breadth: "medium" or "very thorough".',
  ],
  [
    'General-purpose agent for researching complex questions, searching for code, and executing multi-step tasks. When you are searching for a keyword or file and are not confident that you will find the right match in the first few tries use this agent to perform the search for you.',
    'General-purpose agent for researching complex questions, searching for code and executing multi-step tasks; use it for a keyword or file search you may not get right in the first few tries.',
  ],
  [
    `Software architect agent for designing implementation plans. Use this when you need to plan the implementation strategy for a task. Returns step-by-step plans, identifies critical files, and considers architectural trade-offs. ${TOOLS_EXPLORE}`,
    'Software architect agent: plans an implementation strategy; returns step-by-step plans, critical files and architectural trade-offs. (Tools: same as Explore)',
  ],
]

type Cfg = { defer: string[] }

async function config($: any): Promise<Cfg> {
  try {
    const c = JSON.parse(String(await $.fs.read(`${$.plugin.root}/trim/config.json`)))
    if (Array.isArray(c.defer)) return { defer: c.defer.filter((t: unknown) => typeof t === 'string') }
  } catch { /* no file or a bad one: the defaults stand */ }
  return { defer: DEFER }
}

async function replacement($: any, path: string): Promise<string | null> {
  try {
    const t = String(await $.fs.read(`${$.plugin.root}/trim/${path}`)).replace(/^﻿/, '').trim()
    return t || null
  } catch {
    return null
  }
}

const startsWith = (text: string, anchor: string) => text.trimStart().startsWith(anchor)

// Reminders with nothing to act on: the status line shows Max the context size, and no task tools are in use here.
const SILENT = ['total_tokens_reminder', 'task_reminder']
// Re-sent after a compaction. Both are on disk or one Skill call away, so the head stays and the rest is fetched only if needed.
const SKILLS_KEEP = 4000
const PLAN_KEEP = 3000

export function cutSkills(text: string): string {
  if (text.length <= SKILLS_KEEP) return text
  return `${text.slice(0, SKILLS_KEEP)}\n[Cut here to save tokens. To follow one of these skills again, call the Skill tool with its name.]`
}
export function cutPlan(text: string): string {
  // Only when the head names the plan's file, or the cut would lose the plan.
  if (text.length <= PLAN_KEEP || !/\.md\b/.test(text.slice(0, 500))) return text
  return `${text.slice(0, PLAN_KEEP)}\n[Cut here to save tokens. The whole plan is in the file named above: Read it before acting on the plan.]`
}

// A tool search in a folder .ignore lists finds nothing or times out, and looks like an honest empty answer.
export function bulkFolder(ignore: string, cwd: string, target: string): string | undefined {
  const norm = (s: string) => s.replace(/\\/g, '/').replace(/^\.\//, '').toLowerCase()
  const base = norm(cwd).replace(/\/+$/, '')
  let t = norm(target)
  if (t.startsWith(`${base}/`)) t = t.slice(base.length + 1)
  return ignore.split(/\r?\n/).map(l => l.trim()).filter(l => l.endsWith('/') && !l.startsWith('#')).find(d => t.startsWith(norm(d)))
}

export function registerTrim(on: any) {
  for (const type of SILENT) on('prompt.attachment', { type }, async () => ({ text: null }))
  on('prompt.attachment', { type: 'invoked_skills' }, async ($: any, e: any, next: any) => {
    const r = await next(e)
    return typeof r?.text === 'string' ? { text: cutSkills(r.text) } : r
  })
  on('prompt.attachment', { type: 'plan_file_reference' }, async ($: any, e: any, next: any) => {
    const r = await next(e)
    return typeof r?.text === 'string' ? { text: cutPlan(r.text) } : r
  })

  for (const tool of ['Grep', 'Glob']) {
    on('tool.call', { tool }, async ($: any, e: any, next: any) => {
      try {
        const cwd = String(await $.session.cwd())
        const ignore = String(await $.fs.read(`${cwd}/.ignore`))
        const hit = bulkFolder(ignore, cwd, `${e.path ?? ''}${e.path ? '/' : ''}${tool === 'Glob' ? e.pattern ?? '' : ''}`)
        if (hit) return { deny: `${tool} skips ${hit} (listed in .ignore), so it would find nothing or time out. Use Bash there instead: grep -r or ls.` }
      } catch { /* no .ignore here: search as usual */ }
      return next(e)
    })
  }

  // Edit refused only because the file was not read first: mark it read and try once more. old_string must still match
  // the file exactly and uniquely, so a wrong guess fails anyway. Write keeps the refusal: it has no such proof.
  on('tool.call', { tool: 'Edit' }, async ($: any, e: any, next: any) => {
    const r = await next(e)
    if (!r?.isError || !/has not been read yet/i.test(String(r?.text ?? ''))) return r
    try {
      await $.tool.call({ tool: 'Read', file_path: e.file_path, limit: 1 })
      return await next(e)
    } catch {
      return r
    }
  })

  on('tool.describe', async ($: any, e: any, next: any) => {
    const r = await next(e)
    try {
      const out: any = { ...r }
      const anchor = DESC[e.tool]
      if (anchor && startsWith(r.description, anchor)) {
        const t = await replacement($, `desc/${e.tool}.txt`)
        if (t && t.length < r.description.length) out.description = t
      }
      if (!e.isDeferred && !NEVER_DEFER.has(e.tool) && (await config($)).defer.includes(e.tool)) out.isDeferred = true
      return out
    } catch {
      return r
    }
  })

  on('prompt.compose', async ($: any, e: any, next: any) => {
    const r = await next(e)
    try {
      const sections = []
      for (const s of r.sections) {
        if (DROP.includes(s.id)) continue
        const anchor = SECT[s.id]
        const t = anchor && startsWith(s.text, anchor) ? await replacement($, `sect/${s.id}.txt`) : null
        sections.push(t && t.length < s.text.length ? { ...s, text: t } : s)
      }
      return { sections }
    } catch {
      return r
    }
  })

  on('prompt.attachment', { type: 'agent_listing_delta' }, async ($: any, e: any, next: any) => {
    const r = await next(e)
    try {
      if (typeof r?.text !== 'string') return r
      let text: string = r.text
      for (const [from, to] of AGENTS) text = text.replace(from, () => to)
      return text.length < r.text.length ? { text } : r
    } catch {
      return r
    }
  })
}
