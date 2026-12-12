"""probe-denial-audit - did the permission checker, not the treatment, make two probe runs differ?

Headless probe runs (`claude -p`, entrypoint sdk-cli) run the same prompt several times to compare arms. A command
the checker refuses ("requires approval", "$()", a for loop, a UNC path, "pwsh timed out") changes what a run could
do, so runs of one prompt with different denials are not a fair comparison.

  python denial_audit.py audit [DIR ...] [--max-kb 2000]   group transcripts by first prompt; per run: denials by kind
        verdict per group - CLEAN (no denials), EVEN (same denial kinds in every run), UNEVEN (they differ -> the
        comparison is contaminated). Default DIR is ~/.claude/projects/C--Autotrade.
  python denial_audit.py shape "COMMAND"                     would the checker likely stop this command? kinds + fix
  python denial_audit.py --selftest
Exit 0 when nothing is UNEVEN (audit) or the command is plain (shape), 1 otherwise, 2 on usage errors.
"""
from __future__ import annotations

import collections
import json
import re
import sys
import tempfile
from pathlib import Path

DEFAULT = Path.home() / ".claude" / "projects" / "C--Autotrade"

# (kind, pattern in the checker's denial text, pattern in a planned command, the plain alternative)
KINDS = [
    ("hook", r"PreToolUse:\w+ hook error", r"", "a project hook blocked it (guard-respect); the arms must share hooks"),
    ("classifier", r"auto mode classifier", r"", "the auto-mode classifier denied or gave no verdict; re-run that arm"),
    ("user", r"User rejected|doesn't want to proceed|haven't granted it", r"", "a person or missing grant refused it"),
    ("protected-path", r"on system path .* is blocked", r"", "the target path is protected from removal"),
    ("loop", r"for or select loop", r"\b(for|foreach|while)\b.*(\{|\bdo\b)", "loop inside a Python script"),
    ("unverifiable", r"can't be checked before it runs|\.NET methods|script block", r"\[[A-Za-z.]+\]::|\{\s*\$_",
     "no variables, .NET calls or script blocks; put the logic in a Python script"),
    ("compound", r"multiple operations", r"(;|&&|\|\||\|(?!\|))", "one `python script.py` per call; move the chain into the script"),
    ("subexpr", r"subexpressions? \$\(|\$\(\)", r"\$\(", "compute the value inside the Python script instead of $()"),
    ("unc", r"UNC path", r"(^|\s|['\"])\\\\[^\\\s]", "use a drive path, not \\\\server\\share"),
    ("parse-timeout", r"cannot be parsed|pwsh timed out", r"", "shorter command; long PowerShell one-liners time out the parser"),
    ("param", r"uses a parameter", r"", "drop the flagged cmdlet parameter or use the Glob/Grep/Read tools"),
    ("needs-approval", r"requires approval", r"", "add a read-only allow rule (fewer-permission-prompts) or ask first"),
]


def kind_of(text: str) -> str:
    for k, pat, _, _ in KINDS:
        if re.search(pat, text, re.I):
            return k
    return "other"


def scan(path: Path) -> tuple[str, list[str]]:
    """(first typed prompt, denial kinds in order) for one transcript."""
    first, kinds = "", []
    for ln in path.open(encoding="utf-8", errors="replace"):
        try:
            d = json.loads(ln)
        except ValueError:
            continue
        msg = d.get("message") or {}
        if not first and d.get("type") == "user" and isinstance(msg.get("content"), str):
            first = msg["content"].strip()
        if d.get("toolDenialKind") or (d.get("permissionDecision") or {}).get("decision") == "reject":
            text = d.get("toolUseResult") if isinstance(d.get("toolUseResult"), str) else json.dumps(msg)[:800]
            kinds.append(kind_of(text))
    return first, kinds


def audit(dirs: list[Path], max_kb: int) -> tuple[list[str], int]:
    groups: dict[str, list[tuple[str, collections.Counter]]] = collections.defaultdict(list)
    for d in dirs:
        for f in sorted(d.glob("*.jsonl")):
            if f.stat().st_size <= max_kb * 1024:
                first, kinds = scan(f)
                if first:
                    groups[first].append((f.stem[:8], collections.Counter(kinds)))
    lines, uneven = [], 0
    for prompt, runs in sorted(groups.items(), key=lambda kv: kv[0]):
        if len(runs) < 2:
            continue
        sets = {frozenset(c) for _, c in runs}
        v = "CLEAN" if all(not c for _, c in runs) else "EVEN" if len(sets) == 1 else "UNEVEN"
        uneven += v == "UNEVEN"
        per = ", ".join(f"{sid}:{sum(c.values())}" + (f"({'+'.join(sorted(c))})" if c else "") for sid, c in runs)
        lines.append(f"{v:<6} {len(runs)} runs  {prompt[:60]!r}\n       {per}")
    lines.append(f"{uneven} UNEVEN group(s) - compare their runs only after re-running without the denied commands"
                 if uneven else "no UNEVEN group")
    return lines, uneven


def shape(cmd: str) -> list[tuple[str, str]]:
    return [(k, fix) for k, _, cpat, fix in KINDS if cpat and re.search(cpat, cmd)]


def _selftest() -> bool:
    ok = True

    def t(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)
    t("kind compound", kind_of("This PowerShell command contains multiple operations. The following part requires "
                               "approval") == "compound")
    t("kind unc", kind_of("Command contains a UNC path that could trigger network requests") == "unc")
    t("kind parse-timeout", kind_of("malformed syntax that cannot be parsed: pwsh timed out after 5000ms")
      == "parse-timeout")

    def row(**k):
        return json.dumps(k) + "\n"
    deny = row(type="user", toolDenialKind="user-rejected", toolUseResult="Error: Command contains subexpressions $()",
               message={"role": "user", "content": [{"type": "tool_result"}]})
    with tempfile.TemporaryDirectory() as d:
        p = Path(d)
        for name, extra in (("aaaa1111", deny), ("bbbb2222", ""), ("cccc3333", deny), ("dddd4444", deny)):
            q = "status" if name < "c" else "other prompt"
            (p / f"{name}.jsonl").write_text(row(type="user", message={"role": "user", "content": q}) + extra,
                                             encoding="utf-8")
        t("scan finds prompt and subexpr", scan(p / "aaaa1111.jsonl") == ("status", ["subexpr"]))
        lines, n = audit([p], 2000)
        t("denied vs clean run -> UNEVEN", n == 1 and any(x.startswith("UNEVEN") for x in lines))
        t("same denials in both -> EVEN", any(x.startswith("EVEN") for x in lines))
    t("shape flags compound and $()", {k for k, _ in shape("cd x; python a.py $(date)")} == {"compound", "subexpr"})
    t("shape passes a plain call", shape("python tools/status.py --short") == [])
    t("shape flags a UNC path", "unc" in {k for k, _ in shape(r"dir \\server\share")})
    return ok


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    if argv[:1] == ["shape"] and len(argv) == 2:
        hits = shape(argv[1])
        print("\n".join(f"{k}: {fix}" for k, fix in hits) or "plain - one command, no $(), loop or UNC path")
        return 1 if hits else 0
    if argv[:1] == ["audit"]:
        rest = argv[1:]
        max_kb = int(rest[rest.index("--max-kb") + 1]) if "--max-kb" in rest[:-1] else 2000
        dirs = [Path(a) for a in rest if not a.startswith("--") and not a.isdigit()] or [DEFAULT]
        lines, n = audit(dirs, max_kb)
        print("\n".join(lines))
        return 1 if n else 0
    print(__doc__)
    return 0 if argv[:1] in (["-h"], ["--help"]) else 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
