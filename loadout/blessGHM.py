"""GithubMaster's blessings: the proven defaults GithubMaster keeps for its own sessions, each with its receipt.

    python loadout/blessGHM.py [repo]            # one line a blessing: HELD or MISSING, and its receipt
    python loadout/blessGHM.py [repo] --apply    # applies every MISSING blessing that has an apply step
    python loadout/blessGHM.py --selftest

A stackable is a piece any repo can install; a blessing is one GithubMaster keeps on (or keeps off) for itself,
because a bench row said so. Four kinds:
  ON        a setting or file switched on            (applied by --apply)
  KEPT-OFF  a lever measured to cost, held off        (--apply removes it from the repo's shared settings)
  KEPT-ON   a lever measured to save nothing when off, held on
  HEALTH    a fault found once, checked every time    (--apply repairs it where it can)
A blessing without a receipt is not added here. Receipts are in workshop/vaults/wayfinder/first-whole-preset/
(22-cards.md, 23-hard.md), or a bet in workshop/bench/changes.txt: a receipt naming `chg-N` is checked against that
file (lock intact, settled EFFECTIVE, held on its --transfer sheet; evolveGHM.receipt_holds), and a false one fails
the run. Prose receipts are not checked. Only settings.local.json among the local files is touched, and only by the twins repair.
"""
from __future__ import annotations

import filecmp
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

G = Path(__file__).resolve().parent
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

sys.path.insert(0, str(G / "kits/limit/budget/budget.lean"))
sys.path.insert(0, str(G / "checks/dupes/dupes.hooks"))
from lean_p import LEAN  # noqa: E402
import dupes_hooks  # noqa: E402

UNUSED = ["Workflow", "ListAgents", "ReadNotifications", "ShowOnboardingRolePicker"]


def shared(repo: Path) -> dict:
    try:
        return json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}


def denied(repo: Path) -> list:
    return shared(repo).get("permissions", {}).get("deny", [])


def envs(repo: Path) -> dict:
    return shared(repo).get("env", {})


def number(value, default: int) -> int:
    """A setting's number; one that is not a number counts as the default, as Claude Code reads it."""
    return int(value) if str(value).strip().isdigit() else default


def drop_env(repo: Path, name: str) -> None:
    s = shared(repo)
    if name in s.get("env", {}):
        del s["env"][name]
        settings_merge.save(repo / ".claude/settings.json", s)


def stale_copies(repo: Path) -> list:
    """(copy, source) for each .claude/hooks file that differs from the one piece file of its name in loadout/."""
    out = []
    for copy in sorted((repo / ".claude/hooks").glob("*.py")):
        src = [p for p in (repo / "loadout").rglob(copy.name) if "__pycache__" not in p.parts]
        if len(src) == 1 and not filecmp.cmp(copy, src[0], shallow=False):
            out.append((copy, src[0]))
    return out


def fresh_copies(repo: Path) -> None:
    for copy, src in stale_copies(repo):
        shutil.copyfile(src, copy)


def bench_envsafe(repo: Path) -> bool:
    b = repo / "workshop/bench/benchGHM.py"
    return b.is_file() and 'hook_env = {**os.environ, "CLAUDE_PROJECT_DIR"' in b.read_text(encoding="utf-8")


def bill_right(repo: Path) -> bool:
    bill = repo / "loadout/kits/limit/budget/budget.bill/install.py"
    return bill.is_file() and subprocess.run([sys.executable, "-B", str(bill), "--selftest"], capture_output=True).returncode == 0


def evolve():
    """evolveGHM, the bench tool that keeps changes.txt, loaded from this GithubMaster."""
    spec = importlib.util.spec_from_file_location("evolveGHM", G.parent / "workshop/bench/evolveGHM.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def false_receipts(repo: Path, blessings: list) -> list:
    """'<blessing>: chg-N: why' for every changes.txt receipt that does not hold. No chg-N named: nothing is read."""
    named = [(b[0], b[3]) for b in blessings if re.search(r"\bchg-\d+\b", b[3])]
    if not named:
        return []
    ev, bench = evolve(), repo / "workshop/bench"
    bets, rows = ev.read_changes(bench / "changes.txt"), ev.sibling("armsGHM").load(bench / "usage.txt")   # none: []
    return [f"{name}: {fault}" for name, receipt in named for fault in ev.receipt_faults(receipt, bets, rows)]


R22, R23 = "22-cards.md", "23-hard.md"
BLESSINGS = [
    ("deny.unused", "ON", "tools no session here calls are denied, so their schemas leave every request: " + ", ".join(UNUSED),
     f"{R22}: deny Artifact -10% median 5 v 5; the screen's deny lever -7%",
     lambda r: all(t in denied(r) for t in UNUSED), lambda r: settings_merge.merge(r, deny=UNUSED)),
    ("deny.skill", "ON", "Skill is denied: the skills listing (~7k tokens) leaves every start; typed /name commands still expand",
     f"{R22}: no skills -29% alone, part of every winning stack",
     lambda r: "Skill" in denied(r), lambda r: settings_merge.merge(r, deny=["Skill"])),
    ("effort.low", "ON", "CLAUDE_CODE_EFFORT_LEVEL=low for interactive sessions (a repo's own value is kept)",
     f"{R22}: -15% alone on lookups; {R23}: -9 points over the tool cuts on a hard coding task, 5/5 right",
     lambda r: envs(r).get("CLAUDE_CODE_EFFORT_LEVEL") == "low",
     lambda r: settings_merge.env(r, {"CLAUDE_CODE_EFFORT_LEVEL": "low"})),
    ("rule.lean", "ON", ".claude/rules/lean.md: batch commands, read only the lines needed, answer only what was asked",
     f"{R22}: -26% alone; with 4 tools -77%",
     lambda r: (r / ".claude/rules/lean.md").is_file(),
     lambda r: ((r / ".claude/rules").mkdir(parents=True, exist_ok=True), (r / ".claude/rules/lean.md").write_text(LEAN + "\n"))),
    ("thinking.kept", "KEPT-ON", "CLAUDE_CODE_DISABLE_THINKING is not set in the shared settings",
     f"{R23}: thinking off saved 0 over effort low (-56% both); {R22}: +3% alone",
     lambda r: "CLAUDE_CODE_DISABLE_THINKING" not in envs(r), lambda r: drop_env(r, "CLAUDE_CODE_DISABLE_THINKING")),
    ("ctx.off", "KEPT-OFF", "USE_API_CONTEXT_MANAGEMENT (API tool-result clearing) is not set",
     f"{R22}: +13% on lookups, +25% over the lean stack on the long session",
     lambda r: "USE_API_CONTEXT_MANAGEMENT" not in envs(r), lambda r: drop_env(r, "USE_API_CONTEXT_MANAGEMENT")),
    ("bg.never", "KEPT-OFF", "CLAUDE_CODE_SESSION_KIND is not set",
     f"{R22}: =bg read every start from cache (-83%) but ignores --settings and changes permissions: unsafe",
     lambda r: "CLAUDE_CODE_SESSION_KIND" not in envs(r), lambda r: drop_env(r, "CLAUDE_CODE_SESSION_KIND")),
    ("caps.kept", "KEPT-OFF", "read and shell output caps are not lowered below lean-long's (8000 / 12000)",
     f"{R22}: lower caps -5% alone and, stacked with tool-result clearing and trim, the long session worse (-65% vs -72%)",
     lambda r: number(envs(r).get("BASH_MAX_OUTPUT_LENGTH"), 12000) >= 12000
     and number(envs(r).get("CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS"), 8000) >= 8000, None),
    ("hooks.twins", "HEALTH", "no hook runs twice from two settings layers under two paths",
     "dupes.hooks, 2026-11-27: 6 twins in GithubMaster's settings.local.json, ~507 tokens every start, rtk guard twice a call",
     lambda r: not dupes_hooks.twins(r), lambda r: dupes_hooks.fix(r)),
    ("hooks.copies", "HEALTH", "each .claude/hooks copy equals its piece's file in loadout/",
     "2026-11-25: the trim.pointer fix was committed in loadout/ while the copy that runs kept the bug",
     lambda r: not stale_copies(r), fresh_copies),
    ("gate.envsafe", "HEALTH", "the bench runs every selftest in the env a Stop hook gives it",
     "2026-11-27: with it, the pre-fix budget.fresh and packet.receipts fail from a plain shell; without it, they pass "
     "and the Stop gate sent sessions back up to 8 times", bench_envsafe, None),
    ("meter.right", "HEALTH", "budget.bill bills a hook what entered the session (its content), not its JSON stdout",
     f"{R22}: a PreToolUse decision's 3,596 bytes were billed though none entered", bill_right, None),
]


def report(repo: Path) -> list:
    return [(name, kind, held(repo), what, receipt, act) for name, kind, what, receipt, held, act in BLESSINGS]


def apply(repo: Path) -> list:
    done = []
    for name, kind, held, what, receipt, act in report(repo):
        if not held and act:
            act(repo)
            done.append(name)
    return done


def selftest() -> int:
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as t:
        r = Path(t)
        (r / ".claude/hooks").mkdir(parents=True)
        (r / "loadout/kits/x").mkdir(parents=True)
        (r / ".claude/settings.json").write_text(json.dumps({"env": {"CLAUDE_CODE_DISABLE_THINKING": "1",
                                                                     "USE_API_CONTEXT_MANAGEMENT": "1", "GHM_OWNER": "Max"},
                                                             "permissions": {"deny": ["Artifact"]}}))
        (r / "loadout/kits/x/h.py").write_text("new\n")
        (r / ".claude/hooks/h.py").write_text("old\n")
        before = {n: h for n, k, h, *_ in report(r)}
        bad += [f"{n} held before apply" for n in
                ("deny.unused", "deny.skill", "effort.low", "rule.lean", "thinking.kept", "ctx.off", "hooks.copies") if before[n]]
        apply(r)
        after = {n: h for n, k, h, *_ in report(r)}
        bad += [f"{n} not held after apply" for n in
                ("deny.unused", "deny.skill", "effort.low", "rule.lean", "thinking.kept", "ctx.off", "hooks.copies") if not after[n]]
        s = shared(r)
        bad += ["a deny rule already there was lost"] * ("Artifact" not in s["permissions"]["deny"])
        bad += ["an env value the repo owns was lost"] * (s["env"].get("GHM_OWNER") != "Max")
        bad += ["a second apply changed something"] * (apply(r) != [])
        cited = [("x", "ON", "", "changes.txt chg-1 EFFECTIVE", None, None)]
        bad += ["a prose receipt was checked"] * (false_receipts(r, [("x", "ON", "", R22, None, None)]) != [])
        bad += ["a chg receipt with no bet passed"] * (not false_receipts(r, cited))
        (r / "workshop/bench").mkdir(parents=True)
        (r / "workshop/bench/changes.txt").write_text(json.dumps({"type": "bet", "id": "chg-1", "lock": "forged"}) + "\n")
        bad += ["a forged chg receipt passed"] * ("lock" not in " ".join(false_receipts(r, cited)))
    for b in bad:
        print("  " + b)
    print("BLESS FAILED" if bad else f"BLESS OK ({len(BLESSINGS)} blessings; apply holds them, keeps the repo's own, idempotent)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] in (["--help"], ["-h"]):
        sys.exit(print(__doc__))
    a = sys.argv[1:]
    if a[:1] == ["--selftest"]:
        sys.exit(selftest())
    repo = Path(next((x for x in a if not x.startswith("--")), G.parent)).resolve()
    if "--apply" in a:
        print("applied: " + (", ".join(apply(repo)) or "nothing was missing"))
    rows = report(repo)
    for name, kind, held, what, receipt, act in rows:
        print(f"{'HELD   ' if held else 'MISSING'} {kind:8} {name:14} {what}\n{'':25}receipt: {receipt}")
    missing = [r for r in rows if not r[2]]
    false = false_receipts(repo, BLESSINGS)
    print("\n".join(f"FALSE RECEIPT {f}" for f in false))
    print(f"{len(rows) - len(missing)} of {len(rows)} blessings held" + (f"; {len(false)} false receipts" if false else ""))
    sys.exit(1 if missing or false else 0)
