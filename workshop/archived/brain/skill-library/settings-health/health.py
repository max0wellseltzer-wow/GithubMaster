"""health - one checkup of the Claude Code settings: hooks, permission rules, deny lines, and proof they work.

Joins four skills' readings into one scorecard with numbered findings:
  hook-cost-ledger   which hooks cost context and never block                       (hook_ledger.py --days N)
  permission-rot     allow rules that conflict, repeat, are covered, one-off or unused (rot.py --days 30)
  deny-list-advisor  junk folders sessions keep reading that no deny line stops      (deny_advisor.py --days N)
  settings-probe     the command that proves each suggested deny line really fires   (probe.py; --probe runs it)

  HOOK      a hook group marked DROP? or TRIM, with its tokens a day
  RULE      a CONFLICT, DUP, COVERED, ONE-OFF or UNUSED permission rule
  OPEN      a junk folder read N times with no deny line; the line to add and its probe
Prints HEALTHY when nothing is found, else NEEDS WORK with the count. Exit 0 either way.
Reports only; never edits settings: a rule change goes through Max (CLAUDE.md).

    python health.py [--days 7] [--rot-days 30] [--probe]
    python health.py --selftest
--probe runs settings-probe once per OPEN folder (one short haiku session each); without it the probe
commands are printed, not run. The scripts run one after another (one heavy job at a time on this PC).
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
HOOKS, ROT, DENY, PROBE = (HERE / "hook-cost-ledger" / "hook_ledger.py", HERE / "permission-rot" / "rot.py",
                           HERE / "deny-list-advisor" / "deny_advisor.py", HERE / "settings-probe" / "probe.py")
ROT_KINDS = ("CONFLICT", "DUP", "COVERED", "ONE-OFF", "UNUSED")


def run(script: Path, *args) -> str:
    p = subprocess.run([sys.executable, "-I", str(script), *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return p.stdout


def parse_hooks(out: str, days: float) -> list:
    """'  tokens fires tok/fire blocks errors  VERDICT  key' -> [(verdict, tok/day, fires, key)] for DROP?/TRIM."""
    rows = []
    for l in out.splitlines():
        m = re.match(r"\s*(\d+)\s+(\d+)\s+\d+\s+\d+\s+\d+\s+(DROP\?|TRIM)\s+(.+)$", l)
        if m:
            rows.append((m.group(3), int(m.group(1)) / days, int(m.group(2)), m.group(4).strip()))
    return rows


def hook_total(out: str) -> int:
    m = re.search(r"total tokens from hooks: (\d+)", out)
    return int(m.group(1)) if m else 0


def parse_rot(out: str) -> list:
    """'KIND      rule  <- note' -> [(kind, rule, note)]."""
    rows = []
    for l in out.splitlines():
        p = l.split(None, 1)
        if len(p) == 2 and p[0] in ROT_KINDS:
            rule, _, note = p[1].partition("  <- ")
            rows.append((p[0], rule.strip(), note.strip()))
    return rows


def parse_deny(out: str) -> list:
    """'OPEN    12 calls   3400 tok  /c/x/.venv' + 'add: "Read(...)"' -> [(root, calls, tok, line)]."""
    rows, lines = [], out.splitlines()
    for i, l in enumerate(lines):
        m = re.match(r"OPEN\s+(\d+) calls\s+(\d+) tok\s+(\S+)", l)
        if m:
            add = re.search(r'add:\s+"([^"]+)"', lines[i + 1]) if i + 1 < len(lines) else None
            rows.append((m.group(3), int(m.group(1)), int(m.group(2)), add.group(1) if add else ""))
    return rows


def probe_cmd(root: str) -> list:
    """settings-probe args for a junk root like /c/Autotrade/node_modules."""
    m = re.match(r"/([a-z])/(.*)", root)
    target = (f"{m.group(1).upper()}:/{m.group(2)}" if m else root) + "/x"
    return ["--tool", "Read", "--target", target, "--expect", "BLOCKED"]


def needed(root: str) -> bool:
    """A 'junk' folder sessions must read: plugin skills are served from .claude/plugins/cache."""
    return "/.claude/plugins/cache" in root


def findings(hooks: list, rot: list, deny: list) -> list:
    out = [("HOOK", f"{v} ~{tpd:,.0f} tok/day, {n} fires: {k[:90]}") for v, tpd, n, k in hooks]
    out += [("RULE", f"{k} {r[:80]}  <- {note[:70]}") for k, r, note in rot]
    out += [("OPEN", f"{root}: {c} calls, {t:,} tok; add {line}") for root, c, t, line in deny if not needed(root)]
    return out


def _selftest() -> bool:
    ok = {}
    h = ("   tokens  fires tok/fire blocks errors  verdict  hook\n"
         "    16549    244       67      0      0  DROP?    UserPromptSubmit | WHISPER\n"
         "     9421     92      102      0      0  KEEP     PreToolUse | [INFO] Routing task\n"
         "     5000     10      500      0      0  TRIM     SessionStart | big banner\n"
         "total tokens from hooks: 30970")
    hk = parse_hooks(h, 2)
    ok["DROP? and TRIM hooks kept, KEEP left out"] = [r[0] for r in hk] == ["DROP?", "TRIM"]
    ok["tokens per day"] = hk[0][1] == 16549 / 2 and hk[0][3] == "UserPromptSubmit | WHISPER"
    ok["hook total read"] = hook_total(h) == 30970
    r = parse_rot("DUP       Read(//c/a/.venv/**)  <- also in settings.json\nUSED      Bash(git status)  <- 3\n"
                  "UNUSED    Bash(echo hi)  <- 0 commands\n35 rules in 4 files; DUP 1")
    ok["rot findings parsed, USED left out"] = r == [("DUP", "Read(//c/a/.venv/**)", "also in settings.json"),
                                                    ("UNUSED", "Bash(echo hi)", "0 commands")]
    d = parse_deny('OPEN       12 calls      3400 tok  /c/Autotrade/node_modules\n'
                   '        add:   "Read(//c/Autotrade/node_modules/**)"   then prove: ...\n'
                   'DENIED      3 calls       100 tok  /c/a/.venv\n(9 transcripts, 14 days)')
    ok["open junk folder with its deny line"] = d == [("/c/Autotrade/node_modules", 12, 3400, "Read(//c/Autotrade/node_modules/**)")]
    ok["probe target from a junk root"] = probe_cmd("/c/Autotrade/node_modules")[3] == "C:/Autotrade/node_modules/x"
    f = findings(hk, r, d)
    ok["findings numbered by kind"] = [k for k, _ in f] == ["HOOK", "HOOK", "RULE", "RULE", "OPEN"]
    ok["nothing found -> no findings"] = findings([], [], []) == []
    ok["plugin cache never suggested for a deny line"] = findings([], [], [("/c/U/.claude/plugins/cache", 6, 5601, "x")]) == []
    ok["sibling scripts present"] = all(p.is_file() for p in (HOOKS, ROT, DENY, PROBE))
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--selftest" in argv:
        return 0 if _selftest() else 1
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv and argv.index(k) + 1 < len(argv) else d
    days, rot_days = float(opt("--days", "7")), opt("--rot-days", "30")
    hout = run(HOOKS, "--days", f"{days:g}")
    hooks = parse_hooks(hout, days)
    rot = parse_rot(run(ROT, "--days", rot_days))
    deny = parse_deny(run(DENY, "--days", f"{days:g}"))
    f = findings(hooks, rot, deny)
    print(f"hooks: ~{hook_total(hout) / days:,.0f} tok/day over {days:g} days; "
          f"permission rules checked over {rot_days} days; junk-folder reads over {days:g} days")
    for i, (k, text) in enumerate(f, 1):
        print(f"{i:>3}. {k:<5} {text}")
    for root, *_ in deny:
        if needed(root):
            print(f"     left out: {root} (plugin skills are read from there; a deny line would break them)")
            continue
        if "*" in root:
            print(f"     no probe for {root}: a wildcard path; probe one real folder under it")
            continue
        args = probe_cmd(root)
        if "--probe" in argv:
            print("     probe: " + (run(PROBE, *args).strip().splitlines() or ["UNCLEAR (no output)"])[-1])
        else:
            print(f"     prove after adding: python -I {PROBE} " + " ".join(f'"{a}"' if " " in a else a for a in args))
    print("HEALTHY" if not f else f"NEEDS WORK: {len(f)} finding(s) - "
          + ", ".join(f"{k} {sum(x == k for x, _ in f)}" for k in ("HOOK", "RULE", "OPEN") if any(x == k for x, _ in f)))
    print("Reports only: adding, removing or changing a setting is Max's call.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
