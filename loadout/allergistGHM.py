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

Error -> rule (the learning loop; map systems, ticket 07):
    python <GithubMaster>/loadout/allergistGHM.py <repo> --propose [--word] [--last N]
Each allergen (an error in ALLERGEN_SESSIONS or more sessions) becomes ONE proposed rule line with its evidence
(sessions, times, bytes, a sample call, the error line), appended to <repo>/.claude/rule-proposals.md (PROPOSALS)
as an unticked `- [ ]` item and printed, so the owner sees it. A signature already in the file (ticked, unticked or
struck) is never proposed twice. The rule's fix comes from the error atlas (<repo>/.claude/error-atlas.jsonl, the
command that passed after the same error) when it holds the signature, else from the needle. Worded by code; with
--word, hookkit.ask (the small model) words it in one line, the one judgment point, and code wording stands when it
answers nothing usable. NOTHING IS APPLIED: no CLAUDE.md, settings or memory is touched. Max's rule (brain CLAUDE.md,
2026-12-02): ask Max before saving rules. A rule goes in only when he ticks it and asks for it. Exit 1 when new
proposals were written, else 0.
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


PROPOSALS = Path(".claude") / "rule-proposals.md"
RULE_CUT = 200
WORD_SYSTEM = ("Write ONE imperative rule line (under 25 words) for a CLAUDE.md that stops a coding agent repeating "
               "this error. Name the fix. No preamble, no quotes, one line only.")


def atlas_fixes(repo: Path | None) -> dict[str, dict]:
    """The error atlas's entries keyed by the allergist's own blur of their error line, so they meet its signatures."""
    out: dict[str, dict] = {}
    path = repo / ".claude" / "error-atlas.jsonl" if repo else None
    if not path or not path.exists():
        return out
    for row in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            entry = json.loads(row)
        except ValueError:
            continue
        if isinstance(entry, dict) and entry.get("line") and entry.get("fix"):
            out[normalize(str(entry["line"])).lower()] = entry   # the newest entry wins
    return out


def rule_of(sig: str, rec: dict, repo: Path | None, atlas: dict[str, dict]) -> str:
    """The rule line, worded by code: the error, then what to do instead."""
    tool, _, err = sig.partition(" | ")
    known = atlas.get(err.lower())
    if known:
        fix = " ".join(str(known["fix"]).split())[:EXAMPLE_CUT]
        return f"When `{tool}` fails with \"{err}\", do what fixed it before: `{fix}`."
    return f"When `{tool}` fails with \"{err}\": {needle(rec, repo)}."


def word(rule: str, rec: dict) -> str:
    """The one judgment point: the small model words the rule. Code wording stands if it says nothing usable."""
    sys.path.insert(0, str(Path(__file__).parent / "kits"))
    import hookkit  # noqa: E402
    said = hookkit.ask(f"Draft: {rule}\nError text: {rec['text'][:600]}\nA call that failed: {rec['example']}",
                       system=WORD_SYSTEM)
    line = " ".join((said or "").split())
    return line if line and "\n" not in (said or "").strip() and len(line) <= RULE_CUT else rule


def propose(result: dict, repo: Path | None = None, worded: bool = False) -> list[dict]:
    """One proposal per allergen: the rule line and its evidence. Writes nothing."""
    atlas = atlas_fixes(repo)
    out = []
    for sig, rec in sorted(result["sigs"].items(), key=lambda sr: -sr[1]["bytes"]):
        if len(rec["sessions"]) < ALLERGEN_SESSIONS:
            continue
        rule = rule_of(sig, rec, repo, atlas)
        out.append({"sig": sig, "rule": word(rule, rec) if worded else rule, "sessions": sorted(rec["sessions"]),
                    "times": sum(rec["sessions"].values()), "bytes": rec["bytes"], "sample": rec["example"],
                    "error": normalize(rec["text"]), "atlas": sig.partition(" | ")[2].lower() in atlas})
    return out


def write_proposals(repo: Path, props: list[dict], path: Path | None = None) -> list[dict]:
    """Append the proposals whose signature the file does not hold yet; return those. Never edits a line in it."""
    path = path or repo / PROPOSALS
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    held = {s.strip() for s in re.findall(r"^\s+sig: (.+)$", old, re.M)}
    new = [p for p in props if p["sig"].strip() not in held]
    if not new:
        return []
    lines = [] if old else ["# Proposed rules (allergistGHM --propose): errors seen in "
                            f"{ALLERGEN_SESSIONS}+ sessions", "",
                            "Nothing here is applied. Max ticks `[x]` the ones to keep and asks a session to add them",
                            "(CLAUDE.md or a memory note); strike or delete the rest. A signature here is never proposed again.", ""]
    for p in new:
        lines += [f"- [ ] {p['rule']}",
                  f"  evidence: {len(p['sessions'])} sessions ({', '.join(s[:8] for s in p['sessions'])}), {p['times']}x, "
                  f"{p['bytes']} bytes of error text{'; fix from the error atlas' if p['atlas'] else ''}",
                  f"  sample: {p['sample']}",
                  f"  sig: {p['sig']}"]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(("\n" if old and not old.endswith("\n") else "") + "\n".join(lines) + "\n")
    return new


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
        # error -> rule: each allergen one proposed line with evidence, written once, applied never
        repo = root / "repo"
        (repo / ".claude").mkdir(parents=True)
        (repo / ".claude" / "error-atlas.jsonl").write_text(json.dumps(
            {"sig": "x", "line": "error: permission to X denied (401)", "fix": "git push origin HEAD:feature", "date": "d"}) + "\n")
        (repo / "CLAUDE.md").write_text("# rules\n")
        props = propose(result, repo)
        cases.append(("each allergen is one proposal, a one-off none", len(props) == 2 and not any("make" in p["sig"] for p in props)))
        push = next((p for p in props if "push" in p["sig"]), {})
        cases.append(("the atlas's fix words the rule", "git push origin HEAD:feature" in push.get("rule", "") and push.get("atlas")))
        cases.append(("the rule carries its evidence", push.get("times") == 3 and len(push.get("sessions", [])) == 3))
        new = write_proposals(repo, props)
        text = (repo / PROPOSALS).read_text(encoding="utf-8")
        cases.append(("proposals are written unticked with evidence", len(new) == 2 and text.count("- [ ] ") == 2
                      and text.count("evidence: 3 sessions") == 2 and text.count("sample: ") == 2))
        cases.append(("a proposal is never written twice", write_proposals(repo, propose(result, repo)) == []
                      and (repo / PROPOSALS).read_text(encoding="utf-8") == text))
        (repo / PROPOSALS).write_text(text.replace("- [ ] ", "- [x] ", 1), encoding="utf-8")
        cases.append(("a ticked proposal is not proposed again", write_proposals(repo, propose(result, repo)) == []))
        cases.append(("nothing is applied", (repo / "CLAUDE.md").read_text() == "# rules\n"
                      and sorted(f.name for f in (repo / ".claude").iterdir()) == ["error-atlas.jsonl", "rule-proposals.md"]))
        import os
        was = os.environ.get("GHM_ASK_STUB")
        try:
            os.environ["GHM_ASK_STUB"] = "Push to a feature branch, never to main."
            cases.append(("--word: the small model words the rule", propose(result, repo, worded=True)[0]["rule"]
                          == "Push to a feature branch, never to main."))
            os.environ["GHM_ASK_STUB"] = ""
            cases.append(("--word: an empty answer keeps the code wording", propose(result, repo, worded=True) == props))
        finally:
            os.environ.pop("GHM_ASK_STUB", None) if was is None else os.environ.__setitem__("GHM_ASK_STUB", was)
    problems = [label for label, held in cases if not held]
    for p in problems:
        print("  " + p, file=sys.stderr)
    print("ALLERGIST " + ("FAILED" if problems else f"OK ({len(cases)} cases)"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:2] in (["--help"], ["-h"]):
        sys.exit(print(__doc__))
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
        if "--propose" in argv:
            new = write_proposals(folder, propose(result, folder, worded="--word" in argv))
            for p in new:
                print(f"proposed  {p['rule']}\n          evidence: {len(p['sessions'])} sessions, {p['times']}x; "
                      f"e.g. {p['sample']}")
            print(f"{len(new)} new proposed rules in {folder / PROPOSALS}; nothing applied: Max ticks [x] what to keep"
                  if new else f"no new proposed rules ({folder / PROPOSALS} holds every allergen already, or there is none)")
            code = 1 if new else code
            continue
        found = findings(result, folder)
        print("\n".join(found + [summary(result)]))
        code = 1 if found else code
    sys.exit(code)
