"""rot - find permission rules that have gone stale, are shadowed, or fight each other.

Every "always allow" click leaves a line in a settings file; nobody prunes them. This reads permissions.allow /
deny / ask from the global and project settings files and, for Bash and PowerShell rules, matches them against
the commands sessions actually ran (transcripts in the window).

  CONFLICT   an allow rule that a deny rule also matches - deny wins, so the allow does nothing
  DUP        the same rule twice (same file or another file)
  COVERED    an allow rule a broader allow rule already matches (e.g. "git status" under "git *")
  ONE-OFF    an allow rule for one long literal command (a pasted script) - it will never match again
  UNUSED     a Bash/PowerShell allow rule no command in the window matched
  USED       the rule matched N commands (printed with -v)

    python rot.py [--days 30] [--project-dir C:\\Autotrade] [--settings FILE ...] [-v] [--no-transcripts]
    python rot.py --selftest
Stdlib only. Reports; never edits settings (a change to a rule goes through Max).
"""
from __future__ import annotations

import fnmatch
import json
import re
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

HOME = Path.home()
RULE = re.compile(r"^(\w+)(?:\((.*)\))?$", re.S)
SHELLS = ("Bash", "PowerShell")


def parse(rule: str) -> tuple:
    m = RULE.match(rule.strip())
    return (m.group(1), m.group(2)) if m else (rule, None)


def matches(spec, cmd: str) -> bool:
    """Does a Bash/PowerShell rule spec match a command? None = the whole tool."""
    if spec is None or spec in ("*", ""):
        return True
    spec = spec.replace("\\(", "(").replace("\\)", ")").replace("\\\\", "\\")  # rule text escapes ( ) and \
    if spec.endswith(":*"):
        return cmd.startswith(spec[:-2])
    if "*" in spec:
        return fnmatch.fnmatchcase(cmd, spec)
    return cmd == spec


def load_rules(files: list) -> list:
    """[(file, kind, rule)]"""
    out = []
    for f in files:
        try:
            p = json.loads(Path(f).read_text(encoding="utf-8")).get("permissions") or {}
        except (OSError, ValueError):
            continue
        for kind in ("allow", "deny", "ask"):
            out += [(str(f), kind, r) for r in p.get(kind) or [] if isinstance(r, str)]
    return out


def commands(projects: Path, days: float) -> Counter:
    cutoff, seen = time.time() - days * 86400, Counter()
    for f in projects.glob("*/*.jsonl"):
        if f.stat().st_mtime < cutoff:
            continue
        for line in f.open(encoding="utf-8", errors="replace"):
            if '"tool_use"' not in line or not ('"Bash"' in line or '"PowerShell"' in line):
                continue
            try:
                content = (json.loads(line).get("message") or {}).get("content") or []
            except ValueError:
                continue
            for c in content if isinstance(content, list) else []:
                if isinstance(c, dict) and c.get("type") == "tool_use" and c.get("name") in SHELLS:
                    seen[(c["name"], str((c.get("input") or {}).get("command", "")).strip())] += 1
    return seen


def findings(rules: list, cmds) -> list:
    rows, firsts = [], {}
    allows = [(f, r) for f, k, r in rules if k == "allow"]
    denies = [r for _, k, r in rules if k == "deny"]
    for f, kind, r in rules:
        key = (kind, r)
        if key in firsts:
            rows.append(("DUP", kind, r, f"also in {firsts[key]}" if firsts[key] != f else f"twice in {f}"))
        else:
            firsts[key] = f
    for f, r in allows:
        tool, spec = parse(r)
        lit = (spec or "").removesuffix(":*")
        for d in denies:
            dt, ds = parse(d)
            if dt == tool and (ds is None or (spec is not None and matches(ds, lit))):
                rows.append(("CONFLICT", "allow", r, f"deny {d} also matches; deny wins ({f})"))
        for f2, r2 in allows:
            t2, s2 = parse(r2)
            if r2 != r and t2 == tool and tool in SHELLS and spec is not None and matches(s2, lit) \
                    and not (s2 is not None and matches(spec, (s2 or "").removesuffix(":*"))):
                rows.append(("COVERED", "allow", r, f"already allowed by {r2} ({f2})"))
                break
        if tool in SHELLS and spec and "*" not in spec and (len(spec) > 90 or re.search(r"[;|]", spec)):
            rows.append(("ONE-OFF", "allow", r[:110] + ("..." if len(r) > 110 else ""), f"one literal command ({f})"))
        if cmds is not None and tool in SHELLS:
            n = sum(c for (t, cmd), c in cmds.items() if t == tool and matches(spec, cmd))
            rows.append(("USED" if n else "UNUSED", "allow", r[:110], f"{n} command(s) matched ({f})"))
    order = ("CONFLICT", "DUP", "COVERED", "ONE-OFF", "UNUSED", "USED")
    return sorted(rows, key=lambda x: order.index(x[0]))


def _selftest() -> bool:
    ok = {}
    with tempfile.TemporaryDirectory() as td:
        a, b = Path(td) / "a.json", Path(td) / "b.json"
        a.write_text(json.dumps({"permissions": {"allow": ["Bash(git *)", "Bash(git status)", "Bash(ls:*)",
                                                           "Bash(rm -rf build)", "Bash(cd x; python a.py | tail)"],
                                                 "deny": ["Bash(rm *)"]}}), encoding="utf-8")
        b.write_text(json.dumps({"permissions": {"allow": ["Bash(ls:*)"]}}), encoding="utf-8")
        rules = load_rules([a, b])
        cmds = Counter({("Bash", "git status"): 3, ("Bash", "ls -la"): 1})
        got = {(v, r) for v, _, r, _ in findings(rules, cmds)}
        ok["allow under a deny -> CONFLICT"] = ("CONFLICT", "Bash(rm -rf build)") in got
        ok["same rule in two files -> DUP"] = ("DUP", "Bash(ls:*)") in got
        ok["narrow allow under broad -> COVERED"] = ("COVERED", "Bash(git status)") in got
        ok["broad allow is not COVERED by narrow"] = ("COVERED", "Bash(git *)") not in got
        ok["pasted script -> ONE-OFF"] = any(v == "ONE-OFF" and "python a.py" in r for v, r in got)
        ok["prefix :* rule matched -> USED"] = ("USED", "Bash(ls:*)") in got
        ok["never-matched -> UNUSED"] = ("UNUSED", "Bash(rm -rf build)") in got
        ok["escaped parens match"] = matches(r"\(Get-Item x\).Name", "(Get-Item x).Name")
        ok["escaped backslash matches"] = matches(r"cmd /c C:\\A\\check.bat", r"cmd /c C:\A\check.bat")
        ok["no transcripts -> no USED/UNUSED"] = not any(v in ("USED", "UNUSED") for v, *_ in findings(rules, None))
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--selftest" in argv:
        return 0 if _selftest() else 1
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    proj = Path(opt("--project-dir", r"C:\Autotrade"))
    if "--settings" in argv:
        files = [a for a in argv[argv.index("--settings") + 1:] if not a.startswith("-")]
    else:
        files = [HOME / ".claude" / "settings.json", HOME / ".claude" / "settings.local.json",
                 proj / ".claude" / "settings.json", proj / ".claude" / "settings.local.json"]
    rules = load_rules(files)
    cmds = None if "--no-transcripts" in argv else commands(HOME / ".claude" / "projects", float(opt("--days", 30)))
    rows = findings(rules, cmds)
    for v, kind, r, note in rows:
        if v != "USED" or "-v" in argv:
            print(f"{v:<9} {r}  <- {note}")
    c = Counter(v for v, *_ in rows)
    print(f"{len(rules)} rules in {len(files)} files; " + ", ".join(f"{k} {n}" for k, n in c.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
