"""allergistGHM, GithubMaster's allergist (GHM marks a tool that lives in GithubMaster). Finds what a workspace's
sessions keep reacting badly to: the same tool failure coming back in session after session, each one a usage leak.
It reads only: it changes nothing, ever, and it runs on demand only (no start hook, nothing to install).

    python <GithubMaster>/loadout/allergistGHM.py <repo> [<repo> ...] [--last N]   findings, exit 1 if any
    python <GithubMaster>/loadout/allergistGHM.py --selftest

The error atlas (kits/remember/memory/memory.errors/error_atlas.py) recalls the FIX for one error when a session
meets it. The allergist asks something else: how OFTEN does the same error come back, across how many SESSIONS, and
how many bytes of error text did it put into a context? It reads the newest LAST transcripts of the repo and of its
git worktrees (usageGHM.project_dirs; each <session>.jsonl plus <session>/subagents/*.jsonl), pairs every tool_use
with its tool_result, and keeps the errors (is_error true). Each error gets a SIGNATURE: the tool name, plus for Bash
the command's first word (and the second for git, python, npm, gh), plus the error's first line that says error,
denied, refused, not found, No such file, Traceback or exit code (else its first line) with paths, numbers, hex ids
and quoted strings turned into placeholders and cut to SIG_CUT characters. Malformed transcript lines are skipped and
counted, never guessed at.

Findings (each line reads `<point>  <what is wrong>  needle: <the smallest fix>`):
  allergen    a signature seen in ALLERGEN_SESSIONS or more distinct sessions. Shows sessions, occurrences, bytes of
              error text it put into context and one example. The needle depends on the kind: a permission denial
              wants an allow rule in .claude/settings.json; a missing path wants that path fixed; a hook refusal
              names the hook; the rest want a CLAUDE.md line or memory note naming the fix (and `error_atlas.py
              list` holds fixes when .claude/hooks/error_atlas.py exists in the repo). The top ALLERGEN_TOP by bytes.
  flare       a signature seen FLARE_TIMES or more inside ONE session: a session stuck retrying. needle: after one
              failure, change approach

The last line is a summary: errors seen, distinct signatures, and what share of all tool-result bytes was error text.
Thresholds are round numbers, the owner's to change; none is measured.
Cost to a session: 0 bytes. Nothing is added to any context; the run costs the owner one command.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import usageGHM  # noqa: E402

LAST = 30                   # newest transcripts read
ALLERGEN_SESSIONS = 3       # distinct sessions a signature must appear in
FLARE_TIMES = 5             # times in one session
ALLERGEN_TOP = 10
SIG_CUT = 120
EXAMPLE_CUT = 80
KEY = re.compile(r"error|denied|refused|not found|No such file|Traceback|exit code", re.I)
TWO_WORD = {"git", "python", "python3", "npm", "gh"}


def normalize(text: str) -> str:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    line = next((ln for ln in lines if KEY.search(ln)), lines[0] if lines else "")
    line = re.sub(r"\"[^\"]*\"|'[^']*'|`[^`]*`", "<q>", line)
    line = re.sub(r"(?:[A-Za-z]:)?(?:[\w.~-]*/)+[\w.@-]*|\b[\w-]+\.(?:py|md|json|js|ts|txt|sh|toml|yml|yaml)\b", "<path>", line)
    line = re.sub(r"\b[0-9a-f]{7,}\b", "<hex>", line)
    line = re.sub(r"\d+", "<n>", line)
    return line[:SIG_CUT]


def signature(name: str, inp: dict, text: str) -> str:
    sig = name
    if name == "Bash":
        words = str(inp.get("command", "")).split()
        if words:
            sig += " " + (" ".join(words[:2]) if words[0] in TWO_WORD else words[0])
    return sig + " | " + normalize(text)


def example_of(inp: dict) -> str:
    val = inp.get("command") or inp.get("file_path") or inp.get("path") or inp.get("pattern") or json.dumps(inp, sort_keys=True)
    return " ".join(str(val).split())[:EXAMPLE_CUT]


def session_of(path: Path) -> str:
    return path.parent.parent.name if path.parent.name == "subagents" else path.stem


def collect(repo: Path, last: int = LAST) -> list[Path]:
    """The newest `last` session transcripts of the repo and its worktrees, each with its subagents' transcripts."""
    tops = [p for d in usageGHM.project_dirs(repo) for p in d.glob("*.jsonl")]
    tops.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    out: list[Path] = []
    for top in tops[:last]:
        out.append(top)
        out.extend(sorted((top.parent / top.stem / "subagents").glob("*.jsonl")))
    return out


def analyze(paths: list[Path]) -> dict:
    """Errors of the given transcripts, by signature. Takes paths so a test never touches ~/.claude."""
    sigs: dict[str, dict] = {}
    total = err_bytes = errors = bad_lines = 0
    for path in paths:
        lines, bad = usageGHM.read_jsonl(path)
        bad_lines += bad
        session = session_of(path)
        uses: dict[str, tuple[str, dict]] = {}
        for item in lines:
            msg = item.get("message")
            content = msg.get("content") if isinstance(msg, dict) else None
            if not isinstance(content, list):
                continue
            for block in content:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_use" and item.get("type") == "assistant":
                    uses[str(block.get("id"))] = (str(block.get("name", "?")), block.get("input") if isinstance(block.get("input"), dict) else {})
                elif block.get("type") == "tool_result":
                    text = usageGHM.message_text(block.get("content"))
                    size = len(text.encode("utf-8", errors="replace"))
                    total += size
                    if not block.get("is_error"):
                        continue
                    name, inp = uses.get(str(block.get("tool_use_id")), ("?", {}))
                    sig = signature(name, inp, text)
                    rec = sigs.setdefault(sig, {"sessions": {}, "bytes": 0, "example": example_of(inp), "text": text})
                    rec["sessions"][session] = rec["sessions"].get(session, 0) + 1
                    rec["bytes"] += size
                    errors += 1
                    err_bytes += size
    return {"sigs": sigs, "errors": errors, "err_bytes": err_bytes, "total": total, "bad": bad_lines}


def needle(rec: dict, repo: Path | None) -> str:
    text = rec["text"]
    if re.search(r"hook error|hook.*(blocked|refus|denied)|blocked by .*hook", text, re.I):
        m = re.search(r"([\w./-]+\.(?:py|sh|js))", text) or re.search(r"hook[: ]+([\w./-]+)", text, re.I)
        return f"fix or loosen hook {m.group(1) if m else 'named in the error text'}, which refuses this"
    if re.search(r"permission.*denied|denied.*permission|requires approval|not allowed", text, re.I):
        return "add an allow rule for this call to permissions.allow in .claude/settings.json"
    m = re.search(r"((?:/|\./|\.\./)[\w./@-]+)", text)
    if re.search(r"No such file|not found", text, re.I) and m:
        return f"fix the path {m.group(1)[:60]} (create it, or correct where it is named)"
    out = "a CLAUDE.md line or memory note naming the fix"
    if repo and (repo / ".claude" / "hooks" / "error_atlas.py").exists():
        out += "; `error_atlas.py list` holds fixes"
    return out


def findings(result: dict, repo: Path | None = None) -> list[str]:
    sigs = result["sigs"]
    out = []
    allergens = [(s, r) for s, r in sigs.items() if len(r["sessions"]) >= ALLERGEN_SESSIONS]
    allergens.sort(key=lambda sr: -sr[1]["bytes"])
    for s, r in allergens[:ALLERGEN_TOP]:
        out.append(f"{'allergen':<12}  {s}  in {len(r['sessions'])} sessions, {sum(r['sessions'].values())}x, "
                   f"{r['bytes']} bytes of error text; e.g. {r['example']}  needle: {needle(r, repo)}")
    for s, r in sigs.items():
        for session, n in r["sessions"].items():
            if n >= FLARE_TIMES:
                out.append(f"{'flare':<12}  {s}  {n}x in session {session[:8]}; e.g. {r['example']}  "
                           "needle: after one failure, change approach")
    return out


def summary(result: dict) -> str:
    pct = 100 * result["err_bytes"] / result["total"] if result["total"] else 0.0
    return (f"{'summary':<12}  {result['errors']} errors, {len(result['sigs'])} distinct signatures, "
            f"{pct:.1f}% of tool-result bytes were error text"
            + (f"; {result['bad']} malformed lines skipped" if result["bad"] else ""))


def selftest() -> int:
    """Planted recurrences are found; one-offs and clean data show nothing; bad lines are counted."""
    import tempfile
    cases = []

    def line(role, content):
        return json.dumps({"type": role, "message": {"role": role, "content": content}})

    def call(i, name, inp, out, err=True):
        return [line("assistant", [{"type": "tool_use", "id": i, "name": name, "input": inp}]),
                line("user", [{"type": "tool_result", "tool_use_id": i, "is_error": err,
                               "content": out if i.endswith("s") else [{"type": "text", "text": out}]}])]

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = Path(tmp)

        def write(name, rows):
            p = root / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("\n".join(rows) + "\n", encoding="utf-8")
            return p

        paths = []
        for n in range(3):    # signatures in 3 sessions, with varying paths and numbers
            rows = call(f"a{n}", "Read", {"file_path": f"/x/f{n}.py"}, f"File does not exist. No such file: /home/u/proj{n}/f{n}.py line {n}")
            rows += call(f"b{n}s", "Bash", {"command": "git push origin main"}, "error: Permission to x denied (403)")
            rows += call(f"c{n}", "Bash", {"command": "ls"}, "fine output " * 50, err=False)
            paths.append(write(f"s{n}.jsonl", rows))
        flare = []
        for n in range(5):
            flare += call(f"f{n}", "Bash", {"command": "npm test"}, f"npm ERR! exit code {n}")
        flare += call("once", "Bash", {"command": "make"}, "make: *** not found")
        flare += ["{broken json"]
        paths.append(write("s3.jsonl", flare))
        sub = write("s0/subagents/agent-1.jsonl", call("z1", "Read", {"file_path": "/y"}, "No such file: /y/z"))
        result = analyze(paths + [sub])
        found = findings(result)
        kinds = [f.split()[0] for f in found]
        cases.append(("a signature in 3 sessions is an allergen", kinds.count("allergen") == 2))
        cases.append(("paths and numbers do not split a signature", any("in 3 sessions, 3x" in f for f in found if "Read" in f)))
        cases.append(("a missing path names the path to fix", any("fix the path" in f for f in found)))
        cases.append(("a permission denial names the settings.json rule", any("permissions.allow" in f for f in found)))
        cases.append(("5 repeats in one session is a flare", kinds.count("flare") == 1 and "change approach" in found[-1]))
        cases.append(("a one-off is no finding", not any("make" in f for f in found)))
        cases.append(("a malformed line is counted, not guessed", result["bad"] == 1))
        cases.append(("the summary counts errors and byte share", "distinct signatures" in summary(result) and result["errors"] == 13))
        cases.append(("a hook refusal names the hook", "hook guard.py" in needle({"text": "PreToolUse hook error: blocked by guard.py"}, None)))
        clean = analyze([write("c.jsonl", call("k1", "Bash", {"command": "ls"}, "ok", err=False))])
        cases.append(("clean transcripts show no finding", findings(clean) == [] and clean["errors"] == 0))
        cases.append(("no transcripts at all is clean", findings(analyze([])) == []))
    problems = [label for label, held in cases if not held]
    for p in problems:
        print("  " + p, file=sys.stderr)
    print("ALLERGIST " + ("FAILED" if problems else f"OK ({len(cases)} cases)"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    argv = sys.argv[1:]
    last = LAST
    if "--last" in argv:
        i = argv.index("--last")
        try:
            last = int(argv[i + 1])
            del argv[i:i + 2]
        except (IndexError, ValueError):
            sys.exit("allergistGHM: --last needs a number")
    code = 0
    for folder in [Path(a) for a in argv if not a.startswith("--")]:
        paths = collect(folder, last)
        if not paths:
            print(f"allergistGHM: {folder}: no Claude Code transcripts found for this workspace")
            continue
        result = analyze(paths)
        found = findings(result, folder)
        print("\n".join(found + [summary(result)]))
        code = 1 if found else code
    sys.exit(code)
