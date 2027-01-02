"""flowGHM.py: check a Claude Code workflow script (.claude/workflows/<name>.js) before it spends a token.

    python -B workshop/build/flowGHM.py check <file.js|name> [--args '<json>'] [--stubs <file.json>]   lint, then a dry run
                     --stubs: canned results by agent label (longest label prefix wins), to steer the dry run
                     through every phase: {"survey": {"ok": true, "sha": "abc"}, "check:": {"items": []}}
                     A saved workflow's <name>.fixture.json ({"args": ..., "stubs": ..., "returns": [fields]}) is used
                     when neither is given ("returns": the result fields a reader acts on; a missing one is an ERROR),
                     and --selftest makes every fixture reach all its phases: a regression test for orchestration.
    python -B workshop/build/flowGHM.py storyboard <name>                          the whole workflow on one screen: phases,
                     agents, where the human gate stops it, what it hands back (from its fixture's dry run; 0 tokens)
    python -B workshop/build/flowGHM.py list                                       the saved workflows: name, phases, what for
    python -B workshop/build/flowGHM.py args "<ramble>|well:<n>" [--notes ".."] [--go] [--stop distill|scout] [--angles lean,..]
                     githubmaster's args, from the forge:
                     the ramble's heat, where Max said a drawn wish, and lessons from past runs; saved workflows that
                     already sound close are named on stderr. 0 tokens
    python -B workshop/build/flowGHM.py record <result.json>                       keep a githubmaster run in the forge's
                     cards/ and ledger.jsonl, so its strangers' findings become the next run's lessons
    python -B workshop/build/flowGHM.py --selftest

A workflow script runs many agents; a mistake in it is paid for once per agent. This finds the mistakes that cost
nothing to find: the rules the Workflow tool refuses (meta not a plain literal, Date.now, TypeScript), the ones it
does not refuse but that burn claude-usage (a while loop with no bound, a budget loop with no budget.total guard,
results used without .filter(Boolean), an outward step with no human gate, phases that do not match meta, a
cheaper model than Max allows), and then RUNS the script under node with stub agents: every agent() returns a value
shaped by its schema, so the control flow, the schemas (required within properties) and the agent count per phase
are seen for 0 tokens. Then, still for 0 tokens: chaos (the dry run again once per agent, that agent dead: a death
must end in the script's own Error or be filtered, never a TypeError), a resume probe (at which agent args.notes
first enters: a re-run with new notes reuses every agent before it), prompts that point outside themselves ("the
above": a subagent sees only its prompt), 3+ identical prompts (votes from clones share errors), over 25 agents in
one run, and a rough cost line from the one measured run. A result read for a field its schema never promised (find.itmes,
by agent label) is an ERROR even when nothing crashes; a prompt printing [object Object] (an object pasted without
JSON.stringify) is an ERROR, undefined or NaN a WARN.

ERROR lines make it exit 1; WARN and NOTE lines do not. A TODO left in the script is an ERROR, so a workflow made by
`makeGHM.py flow` fails here until it is filled in. node is needed for the dry run only; without it the dry run is
skipped and said so. The design rules behind every check: workshop/build/recipes/design-a-workflow.md.
Cost to a session: 0 bytes at start, no hooks; run on command. Not measured.
"""

from __future__ import annotations

import concurrent.futures
import contextlib
import functools
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
GM = HERE.parents[1]
FLOWS = GM / ".claude" / "workflows"

OUTWARD = re.compile(r"\bgit(?:[ \t]+(?:-[Cc][ \t]+(?:\"[^\"]*\"|'[^']*'|\S+)|--[\w-]+(?:=\S+)?))*[ \t]+(?:push|commit)\b|\brm -rf\b|\bdeploy\b|\bpublish\b|\bforce-push\b|\bDROP TABLE\b"
                     r"|\bsend (?:an? )?(?:email|message)\b|\bpost (?:a )?comment\b", re.I)
GATE_WORDS = ("go", "confirm", "approve", "apply", "ship")
GATE = re.compile(rf"\b(?:A|args|opts)\.(?:{'|'.join(GATE_WORDS)})\b")
# A negation counts only inside its own clause (a colon or a full stop ends it), and "do not forget to push" is no negation.
NEGATED = re.compile(r"(?i)\b(?:do not|don't|never|no|without)\b(?![ \t]+(?:forget|hesitate|stop|wait)\b)[^.:;!?\n]*$")
TYPESCRIPT = [
    (re.compile(r"^\s*(?:export\s+)?interface\s+\w+", re.M), "an interface"),
    (re.compile(r"^\s*(?:export\s+)?type\s+\w+\s*=", re.M), "a type alias"),
    (re.compile(r"\b(?:const|let|var)\s+\w+\s*:\s*[A-Za-z][\w<>\[\]|]*\s*="), "a typed variable"),
    (re.compile(r"\)\s*:\s*(?:string|number|boolean|any|void|unknown|Promise<)"), "a return type"),
    (re.compile(r"\bas\s+(?:any|string|number|const|unknown)\b"), "an `as` cast"),
]

# The dry run. node reads {script, args} on stdin, runs the body as an async function with stub hooks, prints JSON.
HARNESS = r"""
const input = JSON.parse(require('fs').readFileSync(0, 'utf8'))
const calls = [], logs = [], phases = [], problems = [], hints = []
let current = null, notesAt = null
const seen = {}
const OUTSIDE = /(?<!["'`])\b(?:the above|see above|as (?:discussed|mentioned) (?:above|earlier|before)|the previous (?:message|conversation|turn)|earlier in (?:this|the) conversation)\b/i
const NOTES = input.args && typeof input.args === 'object' && typeof input.args.notes === 'string' && input.args.notes.length >= 6 ? input.args.notes : null
function fake(schema, path) {
  if (!schema || typeof schema !== 'object') return 'stub'
  if (schema.enum) return schema.enum[0]
  const t = Array.isArray(schema.type) ? schema.type[0] : schema.type
  if (t === 'object' || schema.properties) {
    const props = schema.properties || {}
    for (const r of schema.required || []) if (!(r in props)) problems.push(`schema at ${path}: required "${r}" is not in properties`)
    const out = {}
    for (const [k, v] of Object.entries(props)) out[k] = fake(v, path + '.' + k)
    return out
  }
  if (t === 'array') return [fake(schema.items, path + '[]')]
  if (t === 'number' || t === 'integer') return 0
  if (t === 'boolean') return false
  return 'stub'
}
const stubs = input.stubs || {}
function canned(label) {
  const keys = Object.keys(stubs).filter(k => (label || '').startsWith(k)).sort((a, b) => b.length - a.length)
  return keys.length ? stubs[keys[0]] : undefined
}
// A result read for a field its schema never promised is a bug that costs a whole run to find (it reads as undefined,
// silently). guard() wraps each schema-shaped result so such a read is reported, with the path, for 0 tokens.
const QUIET = new Set(['then', 'toJSON', 'constructor', 'toString', 'valueOf', 'inspect', 'nodeType', 'asymmetricMatch'])
const unpromised = new Set()
function guard(value, schema, path) {
  if (!schema || typeof schema !== 'object' || value === null || typeof value !== 'object') return value
  if (Array.isArray(value)) return value.map((v, i) => guard(v, schema.items, path + '[]'))
  const props = schema.properties
  if (!props) return value
  const out = {}
  for (const [k, v] of Object.entries(value)) out[k] = guard(v, props[k], path + '.' + k)
  return new Proxy(out, { get(target, key) {
    if (typeof key === 'string' && !(key in target) && !QUIET.has(key) && !unpromised.has(path + '.' + key)) {
      unpromised.add(path + '.' + key)
      problems.push(`read ${path}.${key}, which the schema does not promise: it is always undefined (a typo, or add it to the schema)`)
    }
    return target[key]
  } })
}
function merge(base, over) {
  if (!over || typeof over !== 'object' || Array.isArray(over) || !base || typeof base !== 'object') return over
  const out = { ...base }
  for (const [k, v] of Object.entries(over)) out[k] = merge(base[k], v)
  return out
}
async function agent(prompt, opts) {
  opts = opts || {}
  if (typeof prompt !== 'string') problems.push(`agent() #${calls.length + 1}: prompt is not a string`)
  if (calls.length >= 300) throw new Error('RUNAWAY: more than 300 agents in a dry run; a loop never ends')
  if (opts.schema && opts.schema.type !== 'object') problems.push(`agent "${opts.label || calls.length + 1}": schema root must be {type: 'object'}`)
  const text = String(prompt)
  const holes = (text.match(/\[object Object\]|\bundefined\b|\bNaN\b/g) || [])
  calls.push({ label: opts.label || '', phase: opts.phase || current || '', schema: !!opts.schema, text,
               model: opts.model || '', bytes: text.length, holes: [...new Set(holes)], notes: NOTES !== null && text.includes(NOTES) })
  const said = String(prompt)
  const dangling = said.match(OUTSIDE)
  if (dangling) hints.push(`prompt of "${opts.label || calls.length}" points outside itself ("${dangling[0]}"): a subagent sees only its prompt`)
  if (notesAt === null && NOTES && said.includes(NOTES)) notesAt = calls.length
  // Same label AND prompt: clones voting. Keyed on the label too, so sequential repair rounds (check:1, check:2) with a
  // stub-identical prompt are not flagged; the cost: clones labelled vote:1, vote:2 also escape this check.
  const twin = (opts.label || '') + '\u0000' + said
  seen[twin] = (seen[twin] || 0) + 1
  if (seen[twin] === 3) hints.push(`3+ agents got the identical prompt (label "${opts.label || calls.length}"): votes from clones share their errors; give each a different lens`)
  if (input.killAt === calls.length) return null      // chaos: this agent "died"
  const given = canned(opts.label)
  const made = opts.schema ? fake(opts.schema, opts.label || 'schema') : 'stub text'
  const name = opts.label || 'result'
  return given === undefined ? guard(made, opts.schema, name) : (opts.schema ? guard(merge(made, given), opts.schema, name) : given)
}
async function parallel(thunks) {
  return Promise.all(thunks.map(t => Promise.resolve().then(t).catch(e => { problems.push('parallel thunk threw: ' + e.message); return null })))
}
async function pipeline(items, ...stages) {
  return Promise.all(items.map(async (item, i) => {
    let v = item
    for (const s of stages) { try { v = await s(v, item, i) } catch (e) { problems.push('pipeline stage threw: ' + e.message); return null } }
    return v
  }))
}
function phase(t) { current = t; phases.push(t) }
function log(m) { logs.push(String(m)) }
async function workflow() { calls.push({ label: 'workflow()', phase: current || '', schema: false, bytes: 0 }); return null }
const B = input.budget || null              // a fixture's {total, spent}: steers a script's budget branches
const budget = B ? { total: B.total, spent: () => B.spent || 0, remaining: () => B.total - (B.spent || 0) }
               : { total: null, spent: () => 0, remaining: () => Infinity }
const body = input.script.replace(/^\s*export\s+const\s+meta\s*=/m, 'const meta =')
const Async = Object.getPrototypeOf(async function () {}).constructor
let fn
try { fn = new Async('agent', 'parallel', 'pipeline', 'phase', 'log', 'args', 'budget', 'workflow', body) }
catch (e) { console.log(JSON.stringify({ syntax: e.message })); process.exit(0) }
fn(agent, parallel, pipeline, phase, log, input.args, budget, workflow)
  .then(r => console.log(JSON.stringify({ calls, logs, phases, problems, hints, notesAt,
          returned: r === undefined || r === null ? null : (typeof r === 'object' ? Object.keys(r) : typeof r) })))
  .catch(e => console.log(JSON.stringify({ calls, logs, phases, problems, hints, notesAt, threw: String(e && e.message || e) })))
"""


@functools.lru_cache(maxsize=128)
def strip_strings(text: str) -> str:
    """Strings, regex literals and comments blanked out (same length, newlines kept), so a check looks at code only.
    A template literal's ${...} stays code, nested templates included. Kept per text: lint and meta_block ask again
    for the same script (makeGHM --selftest: 250 asks, 90 scripts)."""
    out, i, n = list(text), 0, len(text)
    stack: list[int] = []                 # brace depth at each open ${ ... } inside a template
    depth, last = 0, ""                   # last significant code character, to tell a regex from a division

    def blank(a: int, b: int) -> None:
        for k in range(a, min(b, n)):
            if out[k] != "\n":
                out[k] = " "

    def template(at: int) -> int:         # at: just after an opening backtick or a closing } of ${}; returns end
        k = at
        while k < n:
            if text[k] == "\\":
                k += 2
            elif text[k] == "`":
                return k + 1
            elif text.startswith("${", k):
                return -(k + 2)           # code resumes after ${
            else:
                k += 1
        return n

    while i < n:
        c = text[i]
        if text.startswith("//", i):
            end = text.find("\n", i)
            end = n if end < 0 else end
            blank(i, end); i = end
        elif text.startswith("/*", i):
            end = text.find("*/", i + 2)
            end = n if end < 0 else end + 2
            blank(i, end); i = end
        elif c in "'\"":
            k = i + 1
            while k < n and text[k] != c and text[k] != "\n":
                k += 2 if text[k] == "\\" else 1
            blank(i, k + 1); i = k + 1; last = "s"
        elif c == "`" or (c == "}" and stack and stack[-1] == depth):
            if c == "}":
                stack.pop()
            end = template(i + 1)
            if end < 0:
                blank(i, -end - 2); stack.append(depth); i = -end; last = "("
            else:
                blank(i, end); i = end; last = "s"
        elif c == "/" and (last == "" or last in "(,=:[!&|?{};+-*%<>~^"):
            k, klass = i + 1, False
            while k < n and text[k] != "\n":
                if text[k] == "\\":
                    k += 2; continue
                if text[k] == "[":
                    klass = True
                elif text[k] == "]":
                    klass = False
                elif text[k] == "/" and not klass:
                    break
                k += 1
            blank(i, k + 1); i = k + 1; last = "s"
        else:
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
            if not c.isspace():
                last = c if not (c.isalnum() or c in "_$") else "a"
            i += 1
    return "".join(out)


def in_code(text: str, code: str, pattern: str) -> bool:
    """A match of pattern in text whose first character is code, not inside a string or comment."""
    return any(code[m.start()] == text[m.start()] for m in re.finditer(pattern, text))


def meta_block(text: str) -> str | None:
    """The `export const meta = {...}` literal, braces matched outside strings; None when the script does not begin with it."""
    lead = re.match(r"\s*export\s+const\s+meta\s*=\s*\{", text)
    if not lead:
        return None
    code, depth = strip_strings(text), 0
    for at in range(lead.end() - 1, len(text)):
        depth += {"{": 1, "}": -1}.get(code[at], 0)
        if depth == 0:
            return text[lead.end() - 1:at + 1]
    return text[lead.end() - 1:]


def outward(text: str) -> list[str]:
    """The outward steps a text asks for: each OUTWARD hit that no negation in its own clause takes back."""
    return [hit.group(0) for hit in OUTWARD.finditer(text) if not NEGATED.search(text[max(0, hit.start() - 60):hit.start()])]


def leaks(text: str, args, stubs: dict | None, budget: dict | None = None) -> list[tuple[str, str]]:
    """A gate somewhere in the script is not a gate on every outward step. The dry run again with every gate off: an
    outward step that still reaches an agent's prompt is warned. Nothing to do without a gate (lint warns then)."""
    if not (GATE.search(strip_strings(text)) and OUTWARD.search(text)):
        return []
    off = {**(args if isinstance(args, dict) else {}), **dict.fromkeys(GATE_WORDS, False)}
    got = dry_run(text, off, stubs, budget=budget)[1] or {}
    hits = dict.fromkeys(hit for call in got.get("calls", []) for hit in outward(call.get("text", "")))
    return [("WARN", f"`{hit}` reaches an agent with args.go off: the gate in this script does not guard it") for hit in hits]


def lint(text: str) -> list[tuple[str, str]]:
    """(level, message) for every static fault. Levels: ERROR, WARN, NOTE."""
    out: list[tuple[str, str]] = []
    code = strip_strings(text)
    meta = meta_block(text)
    titles: list[str] = []
    if meta is None:
        out.append(("ERROR", "the script must begin with `export const meta = {...}` (the Workflow tool refuses it otherwise)"))
    else:
        bare = strip_strings(meta)
        if "${" in meta or "..." in bare or re.search(r"[A-Za-z_$][\w$]*\s*\(", bare):
            out.append(("ERROR", "meta is not a pure literal: no variables, calls, spreads or ${} inside it"))
        for key in ("name", "description"):
            if not re.search(rf"\b{key}\s*:", bare):
                out.append(("ERROR", f"meta has no `{key}`"))
        titles = re.findall(r"\btitle\s*:\s*['\"`]([^'\"`]+)['\"`]", meta)
    if re.search(r"\bTODO\b", text):
        out.append(("ERROR", "a TODO is left in the script: fill it in first"))
    for pattern, said in ((r"\bDate\.now\s*\(", "Date.now()"), (r"\bMath\.random\s*\(", "Math.random()"),
                          (r"\bnew\s+Date\s*\(\s*\)", "argless new Date()")):
        if re.search(pattern, code):
            out.append(("ERROR", f"{said} throws in a workflow (it would break resume); pass a time in args"))
    for pattern, said in TYPESCRIPT:
        if pattern.search(code):
            out.append(("ERROR", f"TypeScript ({said}): workflow scripts are plain JavaScript"))
    used = set(re.findall(r"\bphase\s*\(\s*['\"`]([^'\"`$]+)['\"`]", text)) | set(
        re.findall(r"\bphase\s*:\s*['\"`]([^'\"`$]+)['\"`]", text))
    if meta is not None:
        out += [("WARN", f"phase {name!r} is used but not in meta.phases (titles must match exactly)")
                for name in sorted(used - set(titles))]
        out += [("WARN", f"meta phase {name!r} is never used") for name in titles if name not in used]
    for cond in re.findall(r"\bwhile\s*\(([^()]*(?:\([^()]*\)[^()]*)*)\)", code):
        if "budget.remaining" in cond and "budget.total" not in cond:
            out.append(("WARN", f"while ({cond.strip()}): remaining() is Infinity with no budget set; guard with budget.total"))
        elif cond.strip() in ("true", "1") or not re.search(r"[<>]|!==|===|!=|==|budget|\.length", cond):
            out.append(("WARN", f"while ({cond.strip()}): no bound in sight; cap it with a counter or budget.total"))
    if re.search(r"\b(?:parallel|pipeline)\s*\(", code) and "filter(Boolean)" not in code and "?." not in code:
        out.append(("WARN", "parallel()/pipeline() results can hold null (a skipped or failed agent); filter(Boolean) them"))
    if len(re.findall(r"\bawait\s+parallel\s*\(", code)) >= 2 and "pipeline(" not in code:
        out.append(("NOTE", "two or more parallel() barriers and no pipeline(): unless a stage needs ALL earlier results, pipeline them"))
    if not GATE.search(code) and (hits := outward(text)):
        out.append(("WARN", f"`{hits[0]}` is in a prompt but no args.go/confirm gate guards it: an outward step needs a human yes"))
    if in_code(text, code, r"\bmodel\s*:\s*['\"]haiku['\"]"):
        out.append(("WARN", "model 'haiku' on a subagent: Max ruled subagents stay Sonnet or better (archived DECISIONS D199)"))
    if re.search(r"\bargs\b", code) and not re.search(r"\bargs\s*(?:\|\||\?\?|===?|!==?|\?\.)|typeof\s+args|!\s*args\b", code):
        out.append(("NOTE", "args is used unchecked: it is undefined when the run passes none; default it"))
    worktrees = sum(code[m.start()] == text[m.start()] for m in re.finditer(r"\bisolation\s*:\s*['\"]worktree['\"]", text))
    if worktrees:
        out.append(("NOTE", f"{worktrees} agent call(s) in a worktree: ~0.2-0.5 s and disk each; only for agents that edit in parallel"))
    return out


def dry_run(text: str, args, stubs: dict | None = None, kill_at: int | None = None, budget: dict | None = None) -> tuple[list[tuple[str, str]], dict | None]:
    node = shutil.which("node")
    if not node:
        return [("NOTE", "node is not on PATH: the dry run was skipped")], None
    try:
        done = subprocess.run([node, "-e", HARNESS], input=json.dumps({"script": text, "args": args, "stubs": stubs or {}, "killAt": kill_at, "budget": budget}),
                              capture_output=True, text=True, encoding="utf-8", timeout=20)
    except subprocess.TimeoutExpired:
        return [("ERROR", "the dry run took over 20 s: a loop that awaits nothing never ends")], None
    try:
        got = json.loads(done.stdout.strip().splitlines()[-1])
    except (IndexError, json.JSONDecodeError):
        return [("ERROR", "the dry run printed nothing readable: " + (done.stderr.strip()[-300:] or "no output"))], None
    if "syntax" in got:
        return [("ERROR", "syntax: " + got["syntax"])], got
    out = [("WARN" if p.startswith(("parallel thunk", "pipeline stage")) else "ERROR", "dry run: " + p)
           for p in got.get("problems", [])]
    out += [("WARN", "dry run: " + h) for h in dict.fromkeys(got.get("hints", []))]
    if got.get("threw"):
        hard = crashed(got["threw"])
        out.append(("ERROR" if hard else "NOTE", f"dry run stopped: {got['threw']} (stubs return 'stub', 0, false, "
                                                 "first enum value and one-item arrays; pass --args to steer)"))
    return out, got


def prompt_holes(got: dict | None) -> list[tuple[str, str]]:
    """What a subagent would read wrong: a template that printed [object Object], undefined or NaN (a field missing or an
    object pasted without JSON.stringify)."""
    out = []
    for c in (got or {}).get("calls", []):
        who = c.get("label") or "?"
        if "[object Object]" in c.get("holes", []):
            out.append(("ERROR", f"prompt of {who} prints [object Object]: wrap that value in JSON.stringify()"))
        rest = [h for h in c.get("holes", []) if h != "[object Object]"]
        if rest:
            out.append(("WARN", f"prompt of {who} prints {', '.join(rest)}: a field the value does not have, or an unset arg "
                                "without a default (with these args)"))
    return out


HARD = ("RUNAWAY", "is not a function", "is not defined", "of undefined", "of null", "is not iterable", "Cannot read")


def crashed(threw: str) -> bool:
    """A crash (a TypeError the script never meant) rather than the script's own `throw new Error('<stage> ...')`."""
    return any(word in threw for word in HARD)


def chaos(text: str, args, stubs: dict | None, got: dict | None, cap: int = 40) -> list[tuple[str, str]]:
    """Fault injection, 0 tokens: re-run the dry run once per agent call with THAT agent dead (null). A live run loses
    agents (skipped, timed out, died); each death must end in the script's own clear Error or be filtered away,
    never in a TypeError deep in the code. Netflix's chaos engineering, applied to one script."""
    if not got or not got.get("calls") or got.get("threw"):
        return []
    total = len(got["calls"])
    out, survived, unreached = [], 0, 0
    kills = range(1, min(total, cap) + 1)
    # Side by side: each kill is its own node process, ~40 ms of it starting node, and they share nothing
    # (makeGHM --selftest ran 250 of them one after another, 11 s; 2026-12-13). Read back in order.
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(len(kills), os.cpu_count() or 1, 8)) as pool:
        hits = list(pool.map(lambda k: dry_run(text, args, stubs, kill_at=k)[1], kills))
    for k, hit in zip(kills, hits):
        label = got["calls"][k - 1]["label"] or f"#{k}"
        if not hit or len(hit.get("calls", [])) < k:
            unreached += 1
        elif hit.get("threw") and crashed(hit["threw"]):
            out.append(("WARN", f"chaos: agent #{k} ({label}) dead -> the run crashes: {hit['threw'][:120]}. Guard it: "
                                "`if (!x) throw new Error('<stage> returned nothing')` or .filter(Boolean)"))
        else:
            survived += 1
    if total > cap:
        out.append(("NOTE", f"chaos: only the first {cap} of {total} agent calls were killed (the cap)"))
    out.append(("NOTE", f"chaos: {survived} of {min(total, cap)} single-agent deaths end cleanly"
                        + (f"; {unreached} kill(s) never reached (the run took another path)" if unreached else "")))
    return out


def resume_probe(text: str, args, stubs: dict | None) -> list[tuple[str, str]]:
    """The resume cache is positional: human notes must enter LATE, so a re-run with notes reuses every agent before.
    Re-run the dry run with a marked args.notes and say at which agent it first appears."""
    if not re.search(r"\.notes\b", text) or (args is not None and not isinstance(args, dict)):
        return []
    probe = dict(args or {}, notes="NOTES-PROBE-7f3a")
    _, got = dry_run(text, probe, stubs)
    if not got or not got.get("calls"):
        return []
    at, total = got.get("notesAt"), len(got["calls"])
    if at is None:
        return [("NOTE", "resume: args.notes reaches no prompt in the dry run")]
    level = "WARN" if at == 1 and total >= 2 else "NOTE"
    return [(level, f"resume: args.notes first enters agent #{at} of {total}; a re-run with new notes reuses {at - 1} from cache")]


def scale(got: dict | None) -> list[tuple[str, str]]:
    """The /usage warning, ahead of time: over 25 agents in one run is a claude-usage event; say so before it spends."""
    n = len(got.get("calls", [])) if got else 0
    return [("WARN", f"{n} agents in one dry run (over 25): ~{n * 75 / 1000:.1f}M to ~{n * 110 / 1000:.1f}M tokens; cap the fan-out or gate it on args.go")] if n > 25 else []


def estimate(got: dict | None) -> str | None:
    """A rough claude-usage line from the one measured githubmaster run (recipe "The cost model"): ~75k tokens per
    planning-style agent, ~110k per agent that builds or edits. A floor-and-ceiling, not a promise."""
    if not got or not got.get("calls"):
        return None
    n = len(got["calls"])
    k = lambda t: f"{t / 1000:.1f}M" if t >= 1000 else f"{t}k"
    return f"  rough cost: {n} agent(s) x ~75-110k tokens = ~{k(n * 75)} to ~{k(n * 110)} (githubmaster's one measured run, 2026-12-02, applied as a rough band; recipe 'The cost model')"


def returns(fixed: dict | None, got: dict | None) -> list[tuple[str, str]]:
    """A fixture's "returns": the fields the person running the workflow acts on. A refactor that drops one (or a
    path that returns early without it) fails here, for 0 tokens, instead of in the reader's hands after a run."""
    want = (fixed or {}).get("returns")
    if not want or not got or "calls" not in got:
        return []
    have = got.get("returned")
    missed = [k for k in want if not isinstance(have, list) or k not in have]
    return [("ERROR", f"the result lacks {', '.join(missed)} (the fixture's \"returns\"); it has {have}")] if missed else \
        [("NOTE", f"the result has every field the fixture names ({len(want)})")]


def coverage(text: str, got: dict | None) -> list[tuple[str, str]]:
    """A dry run that never reached some meta phases proved nothing about them: say which, so FLOW OK is not read as all."""
    if not got or "calls" not in got:
        return []
    titles = re.findall(r"\btitle\s*:\s*['\"`]([^'\"`]+)['\"`]", meta_block(text) or "")
    reached = set(got.get("phases", [])) | {c["phase"] for c in got["calls"]}
    missed = [t for t in titles if t not in reached]
    if not missed:
        return [("NOTE", f"dry run reached all {len(titles)} phases")] if titles else []
    return [("WARN", f"dry run reached {len(titles) - len(missed)} of {len(titles)} phases; never: {', '.join(missed)}. "
                     "Steer it with --args, or --stubs <file.json> (canned results by agent label)")]


def report(got: dict | None) -> list[str]:
    if not got or "calls" not in got:
        return []
    calls, by_phase = got["calls"], {}
    for call in calls:
        by_phase[call["phase"] or "(no phase)"] = by_phase.get(call["phase"] or "(no phase)", 0) + 1
    lines = [f"dry run: {len(calls)} agent(s) with these args; " + ", ".join(f"{p} {n}" for p, n in by_phase.items())]
    untyped = [c["label"] or "?" for c in calls if not c["schema"]]
    if untyped:
        lines.append(f"  free-text results (no schema): {', '.join(untyped[:8])}{' ...' if len(untyped) > 8 else ''}")
    biggest = max(calls, key=lambda c: c.get("bytes", 0), default=None)
    if biggest:
        lines.append(f"  largest prompt: {biggest['label'] or '?'} ~{biggest.get('bytes', 0)} bytes with stub values")
    if got.get("logs"):
        lines.append(f"  last log: {got['logs'][-1][:120]}")
    lines.append(f"  returns: {got.get('returned')}")
    lines += [estimate(got)] if estimate(got) else []
    return lines


def resolve(path: str) -> Path:
    file = Path(path)
    if not file.is_file():
        file = FLOWS / (path if path.endswith(".js") else path + ".js")
    if not file.is_file():
        raise SystemExit(f"REFUSED: no workflow script at {path}")
    return file


def fixture(file: Path) -> dict | None:
    """<name>.fixture.json beside a workflow: {"args": ..., "stubs": {...}}, the dry run that reaches every phase."""
    beside = file.with_name(file.stem + ".fixture.json")
    return json.loads(beside.read_text(encoding="utf-8")) if beside.is_file() else None


def check(path: str, args_json: str | None = None, stubs_path: str | None = None) -> int:
    file = resolve(path)
    text = file.read_text(encoding="utf-8")
    try:
        args = json.loads(args_json) if args_json else None
    except json.JSONDecodeError as bad:
        raise SystemExit(f"REFUSED: --args is not JSON: {bad}")
    fixed = fixture(file) if args_json is None and stubs_path is None else None
    if fixed:
        print(f"using {file.stem}.fixture.json")
        args = fixed.get("args")
    stubs = fixed.get("stubs") if fixed else None
    if stubs_path:
        try:
            stubs = json.loads(Path(stubs_path).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as bad:
            raise SystemExit(f"REFUSED: --stubs {stubs_path}: {bad}")
    found = lint(text)
    more, got = dry_run(text, args, stubs, budget=fixed.get("budget") if fixed else None)
    found += leaks(text, args, stubs, fixed.get("budget") if fixed else None) + more + prompt_holes(got) + returns(fixed, got) + coverage(text, got) + chaos(text, args, stubs, got) + resume_probe(text, args, stubs) + scale(got)
    for level, message in found:
        print(f"{level:5} {message}")
    for line in report(got):
        print(line)
    errors = sum(level == "ERROR" for level, _ in found)
    print(f"{'FLOW FAILED' if errors else 'FLOW OK'}: {file.name}, {errors} error(s), "
          f"{sum(level == 'WARN' for level, _ in found)} warning(s)")
    return 1 if errors else 0


def storyboard(path: str) -> int:
    """The whole workflow on one screen, from its fixture's dry run (0 tokens): each phase in order with its agents,
    where a human gate stops it (the same args without go), and what it hands back. Read it before you read the code."""
    file = resolve(path)
    text, fixed = file.read_text(encoding="utf-8"), fixture(file) or {}
    args, stubs = fixed.get("args"), fixed.get("stubs")
    _, got = dry_run(text, args, stubs)
    if not got or "calls" not in got:
        raise SystemExit(f"REFUSED: the dry run of {file.name} gave nothing to draw: run flowGHM.py check {path}")
    stopped = None
    if isinstance(args, dict) and args.get("go"):
        _, gated = dry_run(text, dict(args, go=False), stubs)
        stopped = gated and [c["phase"] for c in gated.get("calls", [])]
    rows, order = {}, []
    for c in got["calls"]:
        ph = c["phase"] or "(no phase)"
        if ph not in rows:
            rows[ph], _ = [], order.append(ph)
        rows[ph].append(c["label"] or "?")
    est = estimate(got)
    print(f"{file.stem}: {len(got['calls'])} agent(s) with its fixture" + (f"; {est.split('= ', 1)[-1].split(' (')[0]}" if est else ""))
    for n, ph in enumerate(order, 1):
        seen: dict[str, int] = {}
        for label in rows[ph]:
            short = re.sub(r":.*$", ":*", label) if rows[ph].count(label) == 1 and len(rows[ph]) > 4 else label
            seen[short] = seen.get(short, 0) + 1
        print(f"  {n:>2} {ph:12} " + "  ".join(f"{k} x{v}" if v > 1 else k for k, v in seen.items()))
        if stopped is not None and ph == (stopped[-1] if stopped else None) and n < len(order):
            print(f"     {'-' * 12} stops here unless args.go ({len(stopped)} agent(s) to this point) {'-' * 12}")
    print(f"  hands back: {got.get('returned')}")
    if got.get("logs"):
        print(f"  last log:   {got['logs'][-1][:100]}")
    return 0


def flows(folder: Path = FLOWS) -> dict[str, dict]:
    """The saved workflow scripts by meta name: path, description, whenToUse, phase titles."""
    out = {}
    for file in sorted(folder.glob("*.js")) if folder.is_dir() else []:
        meta = meta_block(file.read_text(encoding="utf-8")) or ""
        field = {k: re.search(rf"\b{k}\s*:\s*['\"`]([^'\"`]+)", meta) for k in ("name", "description", "whenToUse")}
        out[field["name"].group(1) if field["name"] else file.stem] = {
            "path": file, "description": field["description"].group(1) if field["description"] else "(no description)",
            "when": field["whenToUse"].group(1) if field["whenToUse"] else "",
            "phases": re.findall(r"\btitle\s*:\s*['\"`]([^'\"`]+)['\"`]", meta)}
    return out


def listing(folder: Path = FLOWS) -> int:
    found = flows(folder)
    for name, flow in found.items():
        print(f"{name:16} {' > '.join(flow['phases'])}")
        print(f"{'':16} {flow['description']}")
    print(f"{len(found)} workflow(s) in {folder}" if found else f"no workflow scripts in {folder}")
    return 0


GOOD = """export const meta = {
  name: 'tiny',
  description: 'one finder, one checker per finding',
  phases: [{ title: 'Find' }, { title: 'Check' }],
}
const A = args || {}
const FOUND = { type: 'object', properties: { items: { type: 'array', items: { type: 'string' } } }, required: ['items'] }
const VERDICT = { type: 'object', properties: { real: { type: 'boolean' } }, required: ['real'] }
phase('Find')
const found = await agent('find things in ' + (A.where || '.'), { label: 'find', schema: FOUND })
phase('Check')
const checked = await pipeline(found.items, item => agent('is this real? ' + item, { phase: 'Check', schema: VERDICT }))
return { real: checked.filter(Boolean).filter(v => v.real).length }
"""


def selftest() -> int:
    bad: list[str] = []

    def said(text: str) -> str:
        return " ".join(f"{level}:{message}" for level, message in lint(text))

    bad += ["a good script was faulted: " + said(GOOD)] * bool(lint(GOOD))
    cases = {
        "no meta": ("const x = 1\n", "must begin"),
        "meta call": (GOOD.replace("'tiny'", "make('tiny')"), "pure literal"),
        "meta ${}": (GOOD.replace("'tiny'", "`t${1}`"), "pure literal"),
        "Date.now": (GOOD + "const t = Date.now()\n", "Date.now()"),
        "TypeScript": (GOOD + "const n: number = 1\n", "TypeScript"),
        "phase not in meta": (GOOD + "phase('Ship')\n", "'Ship' is used"),
        "meta phase unused": (GOOD.replace("{ title: 'Check' }", "{ title: 'Check' }, { title: 'Ghost' }"), "'Ghost' is never"),
        "budget loop unguarded": (GOOD + "while (budget.remaining() > 5) { await agent('x') }\n", "budget.total"),
        "endless loop": (GOOD + "while (true) { await agent('x') }\n", "no bound"),
        "push ungated": (GOOD + "await agent('then git push the branch')\n", "human yes"),
        "haiku": (GOOD + "await agent('x', { model: 'haiku' })\n", "Sonnet"),
        "TODO": (GOOD + "// TODO: more\n", "TODO"),
    }
    for name, (text, want) in cases.items():
        bad += [f"lint missed: {name}"] * (want not in said(text))
    for name, prompt in (("a colon ends a negation", "Do not stop: git push it to main"), ("git -C", "git -C /repo push origin main"),
                         ("do not forget", "Do not forget to git push")):
        bad += [f"lint missed: {name}"] * ("human yes" not in said(GOOD + f"await agent('{prompt}')\n"))
    if shutil.which("node"):
        late = lambda more: GOOD.replace("return {", more + "return {")  # noqa: E731
        loose = late("if (A.go) log('unrelated')\nawait agent('then git push --force and rm -rf build')\n")
        bad += ["one args.go anywhere silenced the gate"] * (not leaks(loose, None, None))
        held = late("if (A.go) await agent('then git push')\nawait agent(A.go ? 'publish it' : 'Do not publish.')\n")
        bad += ["a push behind args.go was called a leak"] * bool(leaks(held, {"go": True}, None))
    bad += ["a gated push was faulted"] * ("human yes" in said(GOOD + "if (A.go) await agent('git push it')\n"))
    bad += ["'do not git push' was read as a push"] * ("human yes" in said(GOOD + "await agent('Do not commit or git push.')\n"))
    nested = GOOD.replace("return {", "const s = `a ${A.go ? `b ${'c'}` : 'd'} e`\nconst q = 'x'.replace(/'/g, \"\\\\'\")\n"
                                       "if (A.go) await agent('then git push')\nreturn {")
    bad += ["a nested template or a regex with a quote broke the scanner: " + said(nested)] * bool(
        [m for level, m in lint(nested) if level != "NOTE"])
    bad += ["model: 'haiku' named in a prompt was read as code"] * ("Sonnet" in said(GOOD + "log(\"no model: 'haiku'\")\n"))
    bad += ["a string with a while in it was read as a loop"] * ("no bound" in said(GOOD + "log('while (true) waits')\n"))
    if shutil.which("node"):
        found, got = dry_run(GOOD, {"where": "src"})
        bad += ["the dry run faulted a good script: " + str(found)] * bool(found)
        bad += ["the dry run did not count 2 agents"] * (not got or len(got.get("calls", [])) != 2)
        bad += ["the dry run lost the return value"] * (not got or got.get("returned") != ["real"])
        bad += ["returns() missed a field the fixture names"] * (not any(lv == "ERROR" for lv, _ in returns({"returns": ["real", "gone"]}, got)))
        bad += ["returns() faulted a result that has its fields"] * any(lv == "ERROR" for lv, _ in returns({"returns": ["real"]}, got))
        broken = GOOD.replace("required: ['real']", "required: ['real', 'why']")
        bad += ["the dry run missed required outside properties"] * (
            not any("required" in m for _, m in dry_run(broken, None)[0]))
        bad += ["the dry run missed a syntax error"] * (
            not any("syntax" in m for _, m in dry_run(GOOD + "const = ;\n", None)[0]))
        runaway = GOOD.replace("return {", "let n = 0\nwhile (n >= 0) { await agent('x'); n++ }\nreturn {")
        bad += ["the dry run missed a runaway loop"] * (not any("RUNAWAY" in m for _, m in dry_run(runaway, None)[0]))
        typo = GOOD.replace("found.items", "found.itemz")
        bad += ["the dry run missed a field the schema does not have"] * (
            not any(level == "ERROR" for level, _ in dry_run(typo, None)[0]))
        gated = GOOD.replace("phase('Check')", "if (found.items[0] !== 'real') return { stopped: true }\nphase('Check')")
        _, early = dry_run(gated, None)
        bad += ["coverage missed a phase the dry run never reached"] * ("never: Check" not in str(coverage(gated, early)))
        steered, got = dry_run(gated, None, {"find": {"items": ["real"]}})
        bad += ["--stubs did not steer the dry run past a gate: " + str(steered)] * (
            "all 2 phases" not in str(coverage(gated, got)) or not got or len(got.get("calls", [])) != 2)
        silent = GOOD.replace("phase('Check')", "if (found.itmes) log('never')\nphase('Check')")
        bad += ["the dry run missed a silent read of a field the schema does not promise"] * (
            not any(level == "ERROR" and "find.itmes" in m for level, m in dry_run(silent, None)[0]))
        holed = GOOD.replace("phase('Check')", "await agent(`see ${found} and ${found.nope}`, "
                                                   "{ label: 'holed', phase: 'Find' })\nphase('Check')")
        said = str(prompt_holes(dry_run(holed, None)[1]))
        bad += ["the prompt check missed [object Object] or undefined: " + said] * (
            "[object Object]" not in said or "undefined" not in said)
        bad += ["chaos missed a dead agent that crashes the run"] * (
            not any(m.startswith("chaos: agent #1") for _, m in chaos(GOOD, None, None, dry_run(GOOD, None)[1])))
        safe = GOOD.replace("phase('Check')", "if (!found) throw new Error('find returned nothing')\nphase('Check')")
        bad += ["chaos faulted a script that guards its nulls"] * any(
            level == "WARN" for level, _ in chaos(safe, None, None, dry_run(safe, None)[1]))
        early = GOOD.replace("'find things in ' + (A.where || '.')", "'find things in ' + (A.where || '.') + (A.notes || '')")
        bad += ["resume_probe missed notes in the first prompt"] * (not any(level == "WARN" for level, _ in resume_probe(early, {}, None)))
        clones = GOOD.replace("return {", "await parallel([1, 2, 3].map(() => () => agent('vote', { label: 'v' })))\nreturn {")
        bad += ["identical prompts voting were missed"] * (not any("identical prompt" in m for _, m in dry_run(clones, None)[0]))
        many = GOOD.replace("return {", "await parallel(Array.from({ length: 30 }, (_, i) => () => agent('n' + i)))\nreturn {")
        bad += ["over 25 agents was not warned"] * (not scale(dry_run(many, None)[1]))
        with tempfile.TemporaryDirectory() as tmp:
            spot = Path(tmp) / "t.js"
            spot.write_text(GOOD, encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                bad += ["check failed a good file"] * (check(str(spot)) != 0)
    else:
        print("  (node not on PATH: dry-run checks skipped)")
    for flow in sorted(FLOWS.glob("*.js")) if FLOWS.is_dir() else []:
        text = flow.read_text(encoding="utf-8")
        bad += [f"{flow.name}: {m}" for level, m in lint(text) if level == "ERROR"]
        fixed = fixture(flow)
        if fixed and shutil.which("node"):
            found, got = dry_run(text, fixed.get("args"), fixed.get("stubs"), budget=fixed.get("budget"))
            found += chaos(text, fixed.get("args"), fixed.get("stubs"), got)
            bad += [f"{flow.name} with its fixture: {m}" for level, m in found + prompt_holes(got) + returns(fixed, got) + coverage(text, got)
                    if level != "NOTE"]
    bad += ["flows() does not find the designer by its meta name"] * (FLOWS.is_dir() and "githubmaster" not in flows())
    if shutil.which("node") and (FLOWS / "githubmaster.js").is_file():
        drawn = io.StringIO()
        with contextlib.redirect_stdout(drawn):
            storyboard("githubmaster")
        bad += ["storyboard lost the plan gate or a phase: " + drawn.getvalue()[:200]] * (
            "stops here unless args.go (6 agent(s)" not in drawn.getvalue() or "Refine" not in drawn.getvalue())
    forged = FLOWS / "ramble-forge.js"
    if forged.is_file() and shutil.which("node"):             # Max's notes reach every agent that writes or reviews after them
        fixed = fixture(forged) or {}
        _, got = dry_run(forged.read_text(encoding="utf-8"), {**(fixed.get("args") or {}), "notes": "MARKER-7 keep it small", "stop_after": "refine"},
                         fixed.get("stubs"))
        without = [c["label"] for c in (got or {}).get("calls", []) if c["phase"] in ("Plan", "Build", "Stranger", "Refine")
                   and c["label"] != "recipe-draft" and not c["notes"]]
        bad += [f"ramble-forge: Max's notes do not reach {without}"] * bool(without)
        bad += ["ramble-forge: the notes run did not reach Refine"] * ("Refine" not in (got or {}).get("phases", []))
    designer = FLOWS / "githubmaster.js"
    if designer.is_file() and shutil.which("node"):           # the budget branch, which no fixture reaches by itself
        text, fixed = designer.read_text(encoding="utf-8"), fixture(designer) or {}
        _, low = dry_run(text, fixed.get("args"), fixed.get("stubs"), budget={"total": 600000, "spent": 300000})
        _, high = dry_run(text, fixed.get("args"), fixed.get("stubs"), budget={"total": 5000000, "spent": 300000})
        bad += ["githubmaster did not stop at the plan with ~300k left: " + str(low and low.get("logs", [])[-1:])] * (
            not low or not any(m.startswith("budget:") for m in low.get("logs", [])) or "Write" in low.get("phases", []))
        bad += ["githubmaster stopped with a budget large enough to build"] * (not high or "Write" not in high.get("phases", []))
    forge = _forge()
    made = forge_args("I really need a guard that stops rebuilds. Maybe a counter too.", forge=forge)
    bad += [f"args lost the ramble's heat: {made.get('heat')}"] * ([h["mark"] for h in made["heat"]] != ["hot", "tentative"])
    bad += ["args set go without --go"] * ("go" in made)
    sized = forge_args("x", forge=forge, stop="scout", angles=["lean"])
    bad += ["args lost --stop or --angles"] * (sized.get("stop") != "scout" or sized.get("angles") != ["lean"])
    bad += ["near_flows matched on filler words"] * bool(near_flows("the first build I want to make with you, the one I will use the most"))
    bad += ["near_flows did not name the designer for its own words"] * (
        FLOWS.is_dir() and "githubmaster" not in near_flows("designs workflows workflow scripts ramble judged"))
    ran = {"stage": "written_and_checked", "path": ".claude/workflows/flake-hunt.js", "ramble": "find flaky tests",
           "brief": {"one_thing": "names the flaky tests"}, "plan": {"name": "flake-hunt", "max_agents": 3,
                                                                   "stages": [{"name": "Rerun", "shape": "parallel", "agents": 2}]},
           "findings": [{"by": "breaker", "severity": "should", "problem": "no cap", "where": "a:1"}]}
    shaped = forge_result(ran)
    bad += ["record shape lost slug, kind, plan stages or files"] * (
        shaped["brief"].get("slug") != "flake-hunt" or shaped["brief"]["kind"] != "workflow" or "Rerun" not in shaped["plan"]
        or ".claude/workflows/flake-hunt.fixture.json" not in shaped["built"]["files"])
    with tempfile.TemporaryDirectory() as tmp:
        forge.record(shaped, Path(tmp))
        kept = forge.ledger(Path(tmp))[0]
        bad += ["the forge did not keep the run's findings by stranger"] * (kept["findings"][0]["by"] != "breaker")
    bad += ["report has no cost estimate"] * (not any("rough cost" in x for x in report(
        {"calls": [{"label": "a", "phase": "P", "schema": True, "bytes": 1}], "returned": []})))
    for item in bad:
        print("  " + item)
    print("FLOWGHM FAILED" if bad else "FLOWGHM OK (lint, dry run, chaos, resume, schema reads, prompts; forge args and record; every saved workflow lints clean)")
    return 1 if bad else 0


def _forge():
    """The forge (workshop/build/forge), imported only when asked: githubmaster reuses its readings, never copies them."""
    sys.path.insert(0, str(HERE / "forge"))
    import forgeGHM  # noqa: PLC0415
    return forgeGHM


def forge_args(ramble: str, notes: str | None = None, go: bool = False, forge=None, stop: str | None = None,
               angles: list | None = None) -> dict:
    """githubmaster's args from the forge: heat (where the conviction is), source (where Max said a drawn wish), lessons."""
    forge = forge or _forge()
    ramble, source, *_ = forge.draw(ramble)          # draw() also gives the gap and the code that answers it
    lessons = [f"{g['problem']} (sent back in {g['runs']} runs by {', '.join(g['by'])})"
               for g in forge.cycle.lessons(forge.ledger())][:5]
    out = {"ramble": ramble, "heat": [h for h in forge.cycle.heat(ramble) if h["mark"] != "plain"]}
    out.update({k: v for k, v in (("source", source), ("lessons", lessons), ("notes", notes), ("go", go),
                                   ("stop", stop), ("angles", angles)) if v})
    return out


def near_flows(ramble: str, folder: Path = FLOWS, need: int = 3) -> list[str]:
    """Saved workflows whose name, description or whenToUse share `need`+ words with the ramble: read them first."""
    filler = {"want", "make", "will", "with", "your", "what", "that", "this", "them", "then", "each", "into", "from",
              "first", "most", "sure", "pass", "args", "when", "have", "just", "they", "it", "use", "one"}
    content = lambda s: {w for w in re.findall(r"[a-z]{4,}", s.lower()) if w not in filler}  # noqa: E731
    said = content(ramble)
    return [name for name, f in flows(folder).items()
            if len(said & content(f"{name} {f['description']} {f.get('when', '')}")) >= need]


def forge_result(result: dict) -> dict:
    """A githubmaster result in the forge's shape: slug from the path, kind workflow, the plan as text, findings by stranger."""
    brief = dict(result.get("brief") or {})
    said = [w for w in re.findall(r"[a-z]{4,}", (result.get("ramble") or "").lower())][:4]
    brief.setdefault("slug", Path(result["path"]).stem if result.get("path") else "-".join(said) or "untitled")
    brief["kind"] = "workflow"
    plan = result.get("plan") or {}
    text = plan if isinstance(plan, str) else "\n".join(
        [f"{plan.get('name', '')}: {plan.get('description', '')}"] +
        [f"{n}. {s.get('name', '')} ({s.get('shape', '')}, {s.get('agents', '')} agents): {s.get('job', '')}"
         for n, s in enumerate(plan.get("stages") or [], 1)] + [f"At most {plan.get('max_agents', '?')} agents."])
    built = {"branch": "", "files": [result["path"], result["path"].replace(".js", ".fixture.json")]} \
        if result.get("stage", "").startswith("written") else None
    return {k: v for k, v in {"stage": result.get("stage"), "ramble": result.get("ramble"), "heat": result.get("heat"),
                              "source": result.get("source"), "brief": brief, "plan": text, "built": built,
                              "findings": result.get("findings"), "taste": result.get("taste")}.items() if v}


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__.split("\n\n")[1])
        return 0
    if argv[0] == "--selftest":
        return selftest()
    if argv[0] == "list":
        return listing()
    if argv[0] == "storyboard" and len(argv) >= 2:
        return storyboard(argv[1])
    if argv[0] == "args" and len(argv) >= 2:
        flag = lambda f: argv[argv.index(f) + 1] if f in argv[:-1] else None  # noqa: E731
        got = forge_args(argv[1], flag("--notes"), "--go" in argv, stop=flag("--stop"),
                         angles=flag("--angles").split(",") if flag("--angles") else None)
        for name in near_flows(got["ramble"]):
            print(f"already sounds close: workflow {name} (flowGHM.py check {name}; read it first)", file=sys.stderr)
        print(json.dumps(got, indent=1))
        return 0
    if argv[0] == "record" and len(argv) >= 2:
        print(_forge().record(forge_result(json.loads(Path(argv[1]).read_text(encoding="utf-8")))))
        return 0
    if argv[0] == "check" and len(argv) >= 2:
        def value(flag: str) -> str | None:
            at = argv.index(flag) if flag in argv else -1
            return argv[at + 1] if 0 <= at < len(argv) - 1 else None
        return check(argv[1], value("--args"), value("--stubs"))
    raise SystemExit("REFUSED: flowGHM.py check <file.js|name> [--args '<json>'] | list | args <ramble|well:n> | record <result.json> | --selftest")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
