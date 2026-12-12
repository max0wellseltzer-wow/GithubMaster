// The output cap's pure parts: its modes and the trimming. The hook that uses them is in tools.tsx.
export const k = (n: number) => (n >= 1000 ? `${Math.round(n / 1000)}k` : `${n}`)

// ---------- 2. Output cap ----------
type Cap = { lines: number; chars: number; head: number; tail: number; signals: number }
export const CAPS: Record<string, Cap> = {
  on: { lines: 400, chars: 20000, head: 60, tail: 60, signals: 40 },
  // 2026-10-31: one notch looser. Every tight cut this week was opened again, which costs a round trip each time.
  tight: { lines: 200, chars: 10000, head: 40, tail: 40, signals: 20 },
  errors: { lines: 100, chars: 8000, head: 0, tail: 20, signals: 40 },
}
export const CAP_ORDER = ['auto', 'on', 'tight', 'errors', 'off']
export const CAP_SAYS: Record<string, string> = {
  auto: 'auto: cap on while the chat is small, tight past 150k tokens',
  on: 'cap on: long output keeps 60 lines at each end plus error lines',
  tight: 'tight: long output keeps 40 lines at each end plus error lines',
  errors: 'errors: long output keeps only error lines and the last 20 lines',
  off: 'off for one reply, then back to auto',
}
// Auto never picks errors: only Max chooses to drop everything but the failures.
export const AUTO_TIGHT_AT = 150000
const FAILURE = /error|fail|exception|traceback|assert|panic|denied|not found|refused|fatal|✗|exit code [1-9]/i
const WARNING = /warn/i
export const SAVED_FILE = /max-buttons[\\/]out[\\/](out-\d\d\.txt)/g
const REPEATS = 3
export const PAGE_LINES = 40

// The one startup line Git Bash prints on this PC (a missing completion file); it means nothing and costs tokens.
const GIT_PROMPT_NOISE = /^\/etc\/profile\.d\/git-prompt\.sh: line \d+: C:\/Program Files\/Git\/ucrt64\/share\/git\/completion\/git-completion\.bash: No such file or directory(?:\r?\n|$)/m
export const stripGitPromptNoise = (s: string) => s.replace(GIT_PROMPT_NOISE, '')

export const countLines = (s: string) => (s ? s.split('\n').length : 0)
// Splits one limit across two streams: the small stream keeps what it has, the big one gets the rest.
export function share(a: number, b: number, limit: number): [number, number] {
  const half = Math.floor(limit / 2)
  const forA = a < half ? a : limit - Math.min(b, half)
  return [forA, limit - forA]
}

// Runs of the same non-blank line become one line with a count.
function collapse(text: string): string {
  const lines = text.split('\n')
  const out: string[] = []
  for (let i = 0; i < lines.length;) {
    let end = i + 1
    while (end < lines.length && lines[end] === lines[i]) end++
    const n = end - i
    if (n >= REPEATS && lines[i].trim() !== '') out.push(`${lines[i].trimEnd()}  [same line x${n}]`)
    else for (let j = i; j < end; j++) out.push(lines[j])
    i = end
  }
  return out.join('\n')
}

type Cut = { text: string; cut: number }
// Keeps the head, the tail and some middle lines that look like errors or a verdict, real failures before warnings.
export function trim(text: string, path: string, name: string, cap: Cap, maxLines: number, maxChars: number): Cut {
  if (!text) return { text, cut: 0 }
  const where = `Full output: ${path} (old files get reused: its first line must show this command) - Grep or Read it with an offset, or rerun with NOCAP in the command.`
  const packed = collapse(text)
  const lines = packed.split('\n')
  if (lines.length <= maxLines && packed.length <= maxChars) {
    if (packed === text) return { text, cut: 0 }
    const out = `${packed}\n[max-buttons collapsed repeated lines. ${where}]`
    return out.length < text.length ? { text: out, cut: text.length - out.length } : { text, cut: 0 }
  }
  const headEnd = Math.min(cap.head, lines.length)
  const tailStart = Math.max(headEnd, lines.length - cap.tail)
  const head = lines.slice(0, headEnd)
  const tail = lines.slice(tailStart)
  const middle = lines.slice(headEnd, tailStart)
  const failures = middle.flatMap((l, i) => (FAILURE.test(l) ? [i] : []))
  const warnings = middle.flatMap((l, i) => (!FAILURE.test(l) && WARNING.test(l) ? [i] : []))
  const signals = [...failures, ...warnings].slice(0, cap.signals).sort((a, b) => a - b)
    .map(i => (middle[i].length > 300 ? middle[i].slice(0, 300) + '…' : middle[i]))
  const kept = [...head, ...tail, ...signals].join('\n').length
  const dropped = middle.length - signals.length
  const note = `[max-buttons ${name} ${dropped > 0 ? `cut ${dropped} of ${lines.length} lines` : 'cut long lines'} (~${k(Math.max(0, Math.round((text.length - kept) / 4)))} tokens). ${where}]`
  const body = [...head, note, ...(signals.length ? ['[lines from the cut part that look like errors or results:]', ...signals] : []), '[last lines:]', ...tail]
  // A line over 300 characters can still blow the budget: cut by characters as a last resort.
  let out = body.join('\n')
  if (out.length > maxChars) {
    const side = Math.max(0, Math.floor((maxChars - note.length - 2) / 2))
    out = out.slice(0, side) + `\n${note}\n` + (side > 0 ? out.slice(-side) : '')
  }
  return out.length < text.length ? { text: out, cut: text.length - out.length } : { text, cut: 0 }
}
