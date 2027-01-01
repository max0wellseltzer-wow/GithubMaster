"""doneproof: a session that says "done" while its last code edit has not been run since is sent back once.

What it removes: a "fixed" or "done" that nobody ran. Today `receipts` catches the words "tests pass" with no test run
behind them; a reply that says "Done, the parser now rejects 1.5h" after an edit that was never executed passes
untouched, and Max (or the next session) pays to find out. Here, by code, from the hook events alone (no transcript
read): an Edit/Write/MultiEdit/NotebookEdit to a code file marks the session's code unrun; a shell command that could
execute it (a check command, an interpreter or runner, or a command that names the file) marks it run again. At Stop,
when the code is still unrun and the last message claims completion (done, fixed, implemented, works, ready ...)
without saying it is unverified, the session is sent back once:
    run the one check most likely to prove the change wrong (its worst edge case), or say "unverified" and what would
    confirm it.

Source: bench/compete arm A4_GATE (the one-line gate, Max's harness packets: "trace or discard"), moved out of the
prompt and into code so it costs no tokens until it fires; Claude Code's Stop hook `decision: "block"` sends the
session back with the reason (https://code.claude.com/docs/en/hooks).

Escape: run something, say "unverified", or stop again (a repeat Stop goes through: stop_hook_active). Once per
unrun file. Settings: lace_doneproof.code_ext (extensions counted as code).
"""
import os
import re

from . import common, setting

NAME = "doneproof"
ABOUT = 'a "done"/"fixed" reply whose last code edit was never run since is sent back once to run its worst case'
EDITS = {"Edit": "file_path", "Write": "file_path", "MultiEdit": "file_path", "NotebookEdit": "notebook_path"}
CODE_EXT = (".py", ".pyw", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".go", ".rs", ".java", ".kt", ".c", ".cc", ".cpp",
            ".h", ".hpp", ".cs", ".rb", ".php", ".swift", ".sh", ".bash", ".ps1", ".lua", ".pl", ".r", ".scala", ".ipynb")
RUNS = re.compile(r"(?:^|[\s;&|(])(?:py(?:thon[\d.]*)?(?:\.exe)?|node|deno|bun|ruby|perl|php|lua|Rscript|bash|sh|zsh|"
                  r"pwsh|powershell|java|dotnet|go\s+(?:run|test|build|vet)|cargo\s+(?:run|test|build|check)|npm|npx|"
                  r"pnpm|yarn|make|gcc|g\+\+|clang|javac|tsc|swift|kotlinc?)(?=$|[\s;&|)])", re.I)
CLAIM = re.compile(r"\b(?:done|fixed|implemented|works|working|complete[ds]?|finished|resolved|ready|"
                   r"should\s+(?:now\s+)?(?:work|pass|handle)|now\s+(?:handles|rejects|accepts|returns|raises|passes))\b",
                   re.I)
HEDGED = re.compile(r"\bunverified\b|\buntested\b|\bnot\s+(?:been\s+)?(?:run|tested|verified|checked|executed)\b|"
                    r"\b(?:did\s+not|didn't|could\s+not|couldn't|cannot|can't)\s+(?:run|test|verify|execute)\b", re.I)


def _code(path: str) -> bool:
    ext = setting(NAME, "code_ext", None)
    exts = tuple(ext) if isinstance(ext, list) and ext else CODE_EXT
    return os.path.splitext(path or "")[1].lower() in exts


def post_tool(ev):
    s = common.sess_load(_key(ev), NAME)
    if ev.tool in EDITS:
        p = str(ev.inp.get(EDITS[ev.tool]) or "")
        if _code(p):
            s["unrun"] = sorted(set(s.get("unrun") or []) | {p})[-20:]
            common.sess_save(_key(ev), NAME, s)
        return None
    cmd = ev.cmd
    if not cmd or not s.get("unrun"):
        return None
    stems = [os.path.splitext(os.path.basename(p))[0] for p in s["unrun"]]
    if common.CHECKS.search(cmd) or RUNS.search(cmd) or any(st and st in cmd for st in stems):
        s["unrun"] = []
        s["ran"] = cmd[:200]  # the last run that covered the edits (hedgecheck reads it)
        common.sess_save(_key(ev), NAME, s)
    return None


post_fail = post_tool  # a run that exits non-zero still ran the code


def claim(text: str) -> str:
    """The completion claim in a reply (outside code), or '' when there is none or the reply says it is unverified."""
    t = re.sub(r"```.*?```|`[^`\n]*`", " ", (text or "")[-20000:], flags=re.S)  # capped: a hook must stay fast
    if HEDGED.search(t):
        return ""
    m = CLAIM.search(t)
    return m.group(0) if m else ""


def stop(ev):
    if ev.again:
        return None
    s = common.sess_load(_key(ev), NAME)
    unrun = [p for p in (s.get("unrun") or []) if p not in (s.get("told") or [])]
    said = claim(ev.last_words)
    if not unrun or not said:
        return None
    s["told"] = sorted(set(s.get("told") or []) | set(unrun))[-50:]
    common.sess_save(_key(ev), NAME, s)
    names = ", ".join(os.path.basename(p) for p in unrun[:4])
    return {"block": f'deck doneproof: your reply says "{said}", but {names} was edited and nothing has run it since. '
                     "Before you stop: run the one check most likely to prove the change wrong (its worst edge case: "
                     "empty, boundary, bad input), then report what it printed. If it cannot be run here, say "
                     '"unverified" and what would confirm it.'}


def _key(ev) -> str:
    """Per context: a subagent's calls carry agent_id, so its edits and runs are kept apart from the main session's."""
    return f"{ev.sid}~{ev.agent}" if getattr(ev, "agent", "") else ev.sid


def forget(sid: str) -> None:
    common.sess_save(sid, NAME, {})


def compact(ev):
    return None  # an unrun edit is still unrun after a compaction
