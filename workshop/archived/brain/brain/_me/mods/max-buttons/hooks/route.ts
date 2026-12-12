// Hard-coded helper model routing (Max approved 2026-11-01; brain/ideas/2026-11-01_model-routing.md).
// Own file so it never touches tools.tsx. Registered last in register.tsx, so it sees what the 🤖 button decided.
// Undo: delete the registerRoute line in register.tsx (or restore register.tsx.bak-route-2026-11-01).

// Helpers that stay Opus whatever the button or session default says; agent files that name opus are added at spawn.
export const KEEP_OPUS = new Set(['edge-adversary'])
// Helpers that may run on Sonnet by default.
export const SONNET_OK = new Set(['lean-worker', 'lean-reader', 'numbers-auditor', 'terms-reader', 'Explore', 'general-purpose', 'claude-code-guide'])

const AGENT_DIRS = ['C:/Autotrade/.claude/agents', 'C:/Users/Max/.claude/agents']
const OPUS_LINE = /^model:\s*['"]?opus/im

// True when an agent file for this type names opus in its frontmatter.
export async function fileNamesOpus($: any, type: string): Promise<boolean> {
  if (!/^[\w.-]+$/.test(type)) return false
  for (const d of AGENT_DIRS) {
    try {
      const t = String(await $.fs.read(`${d}/${type}.md`))
      const head = t.split(/^---\s*$/m)[1] ?? ''
      if (OPUS_LINE.test(head)) return true
    } catch { /* no such file here */ }
  }
  return false
}

// Pure: the model an agent.spawn should carry. undefined = leave the call as it is.
export function routeFor(e: { subagentType: string; model?: string; fork?: boolean }, fileOpus = false): string | undefined {
  if (e.fork) return undefined // a fork inherits the parent's model; `model` is ignored
  if (KEEP_OPUS.has(e.subagentType) || fileOpus) return 'opus'
  if (e.model && e.model !== 'inherit') return e.model // caller (or the button) chose: keep it, haiku stays haiku
  return SONNET_OK.has(e.subagentType) ? 'sonnet' : undefined
}

// Called from the one agent.spawn hook in tools.tsx (no hook of its own: a second registration stops the mod loading).
// Returns the model to carry; e.model when nothing applies.
export async function routeModel($: any, e: any, mode = 'sonnet'): Promise<string | undefined> {
  if (e.fork) return e.model
  const opus = KEEP_OPUS.has(e.subagentType) || (await fileNamesOpus($, e.subagentType))
  // The 🤖 button is Max's: on 'same' (or under a parent that is already cheaper) only the keep-Opus rule applies.
  const cheapParent = /haiku|sonnet/i.test(String(e.parentModel ?? ''))
  if (!opus && (mode === 'same' || cheapParent)) return e.model
  // Explore with no model keeps its own default under the Sonnet button, as helperModel intends.
  if (!opus && !e.model && e.subagentType === 'Explore') return e.model
  const m = routeFor(e, opus)
  return m === undefined ? e.model : m
}
