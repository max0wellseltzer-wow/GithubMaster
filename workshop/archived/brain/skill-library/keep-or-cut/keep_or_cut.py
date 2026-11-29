"""keep_or_cut - one verdict per skill, plugin, server, cache folder and branch, from four skills' readings.

Each part answers one question; this joins them by name and gives one line per item:
  clutter-price   what keeping it costs in tokens a day, and whether it was used   (price.py --all-skills)
  pulse-census    how long since a skill was used and how many skills name it;      (pulse.py skills / branches)
                  branch age and whether it is merged
  plugin-census   plugins, MCP servers and cache folders: used, failing, orphaned   (census.py --json)
  cost-myth-test  the saved verdict on "installed skills cost no tokens"            (cost_myth.py list)

  KEEP       used in the window, or holds work main does not have
  CHEAP      unused, but keeping it costs under 1,000 tokens a day: cutting frees little
  CUT?       a candidate for Max: unused and pricey with no dependents, an orphan cache folder, an older
             version beside the installed one, a merged branch (archive/<branch> first)
  FIX        broken rather than unwanted: a failing server, a plugin listed while its settings say off
  NOT-OURS   pricey but built-in or from a plugin: not cut from ~/.claude/skills
Reports only; never removes, disables or deletes. Exit 0.

    python keep_or_cut.py [--days 14] [--only skill|plugin|mcp|cache|branch] [--all] [--repo C:/Autotrade]
    python keep_or_cut.py --selftest
The four scripts run one after another (this PC: one heavy job at a time), read-only.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
PRICE, PULSE, CENSUS, MYTH = (HERE / "clutter-price" / "price.py", HERE / "pulse-census" / "pulse.py",
                              HERE / "plugin-census" / "census.py", HERE / "cost-myth-test" / "cost_myth.py")
ORDER = ("CUT?", "FIX", "NOT-OURS", "KEEP", "CHEAP")


def run(script: Path, *args) -> str:
    p = subprocess.run([sys.executable, "-I", str(script), *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return p.stdout


def parse_price(out: str) -> dict:
    """price.py lines: VERDICT KIND NAME NOTE -> {name: (verdict, note)} for skills."""
    rows = {}
    for l in out.splitlines():
        p = l.split(None, 3)
        if len(p) == 4 and p[1] == "skill" and p[0] in ("KEEP", "CHEAP", "PRICEY", "?"):
            rows[p[2]] = (p[0], p[3])
    return rows


def parse_pulse_skills(out: str) -> dict:
    """pulse.py skills: '  DEAD   deps   3  name' -> {name: deps}; '  ALIVE  1.2 d  name' -> age noted."""
    deps = {}
    for l in out.splitlines():
        m = re.match(r"\s+DEAD\s+deps\s+(\d+)\s+(\S+)$", l)
        if m:
            deps[m.group(2)] = int(m.group(1))
    return deps


def parse_branches(out: str) -> list:
    """pulse.py branches: '  MERGED   3.2 d  name  -> hint' -> [(state, age, name)]."""
    rows = []
    for l in out.splitlines():
        m = re.match(r"\s+(MERGED|ALIVE|QUIET|DEAD)\s+([\d.]+) d\s+(\S+)", l)
        if m:
            rows.append((m.group(1), float(m.group(2)), m.group(3)))
    return rows


def skill_verdict(price: tuple, local: bool, deps) -> str:
    v = price[0]
    if v == "KEEP":
        return "KEEP"
    if v == "PRICEY":
        if not local:
            return "NOT-OURS"
        return "CUT?" if not deps else "KEEP"
    return "CHEAP"


def census_verdict(row: dict) -> str:
    v, note = row["verdict"], row.get("note", "")
    if v == "FAILING" or "settings say off" in note:
        return "FIX"
    if v in ("ORPHAN", "STALE-VER"):
        return "CUT?"
    if v == "USED":
        return "KEEP"
    return "CHEAP"  # LOADED / NEVER-USED / OFF: costs listing lines at most; price them with clutter-price


def branch_verdict(state: str) -> str:
    return "CUT?" if state == "MERGED" else "KEEP"


def join(price: dict, deps: dict, local: set, census: list, branches: list) -> list:
    rows = []
    for name, pr in price.items():
        d = deps.get(name)
        v = skill_verdict(pr, name in local, d)
        why = pr[1] + (f"; skills naming it: {d}" if d is not None else "")
        if v == "KEEP" and pr[0] == "PRICEY":
            why += " (pricey but others depend on it: try name-only in the listing)"
        rows.append((v, "skill", name, why))
    for r in census:
        rows.append((census_verdict(r), r["kind"], r["name"], f"{r['verdict']}: {r.get('note', '')}"))
    for st, age, b in branches:
        v = branch_verdict(st)
        why = f"{st}, last commit {age:.1f} d ago" + ("; archive/<branch> tag first, only if Max lists it" if v == "CUT?" else "")
        rows.append((v, "branch", b, why))
    return sorted(rows, key=lambda r: (ORDER.index(r[0]), r[1], r[2]))


def _selftest() -> bool:
    ok = {}
    price = parse_price("KEEP     skill  alpha                              12 tok/start x 9.0 starts/day = 108 tok/day; used\n"
                        "PRICEY   skill  beta                               300 tok/start = 2,700 tok/day; unused\n"
                        "PRICEY   skill  dataviz                            200 tok/start = 1,800 tok/day; not in ~/.claude/skills\n"
                        "PRICEY   skill  gamma                              250 tok/start = 2,250 tok/day\n"
                        "CHEAP    skill  delta                              8 tok/start = 72 tok/day\n"
                        "180 session starts in 14 days; KEEP 1")
    ok["price lines parsed"] = set(price) == {"alpha", "beta", "dataviz", "gamma", "delta"}
    deps = parse_pulse_skills("5 skills; used...\n  ALIVE     1.0 d  alpha\nnever used...\n  DEAD   deps   0  beta\n  DEAD   deps   4  gamma")
    ok["pulse dependents parsed"] = deps == {"beta": 0, "gamma": 4}
    br = parse_branches("C:/Autotrade\n  MERGED    3.2 d  feat/x  -> archive/<branch> then delete\n  QUIET    15.1 d  land/plant")
    ok["branches parsed"] = br == [("MERGED", 3.2, "feat/x"), ("QUIET", 15.1, "land/plant")]
    census = [{"verdict": "FAILING", "kind": "mcp", "name": "ruflo", "note": "failed=19"},
              {"verdict": "ORPHAN", "kind": "cache", "name": "typesafe", "note": "not installed"},
              {"verdict": "USED", "kind": "mcp", "name": "chrome", "note": "calls=153"},
              {"verdict": "LOADED", "kind": "plugin", "name": "p", "note": "enabled=[False]; settings say off but sessions still list its skills"}]
    rows = {r[2]: r[0] for r in join(price, deps, {"alpha", "beta", "gamma", "delta"}, census, br)}
    ok["used skill -> KEEP"] = rows["alpha"] == "KEEP"
    ok["pricey local, no dependents -> CUT?"] = rows["beta"] == "CUT?"
    ok["pricey built-in -> NOT-OURS"] = rows["dataviz"] == "NOT-OURS"
    ok["pricey with dependents -> KEEP"] = rows["gamma"] == "KEEP"
    ok["cheap unused -> CHEAP"] = rows["delta"] == "CHEAP"
    ok["failing server -> FIX, not CUT"] = rows["ruflo"] == "FIX"
    ok["orphan cache -> CUT?"] = rows["typesafe"] == "CUT?"
    ok["off but listed -> FIX"] = rows["p"] == "FIX"
    ok["merged branch -> CUT?, quiet -> KEEP"] = rows["feat/x"] == "CUT?" and rows["land/plant"] == "KEEP"
    ok["CUT? sorts first"] = join(price, deps, {"beta"}, census, br)[0][0] == "CUT?"
    ok["sibling scripts present"] = all(p.is_file() for p in (PRICE, PULSE, CENSUS, MYTH))
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--selftest" in argv:
        return 0 if _selftest() else 1
    opt = lambda k, d="": argv[argv.index(k) + 1] if k in argv and argv.index(k) + 1 < len(argv) else d
    days, only, repo = opt("--days", "14"), opt("--only"), opt("--repo", "C:/Autotrade")
    want = lambda k: not only or only == k
    local = {d.name for d in (Path.home() / ".claude" / "skills").iterdir() if (d / "SKILL.md").is_file()}
    price = parse_price(run(PRICE, "--all-skills", "--days", days)) if want("skill") else {}
    deps = parse_pulse_skills(run(PULSE, "skills", "--days", days, "--top", "100000")) if want("skill") else {}
    census = []
    if not only or only in ("plugin", "mcp", "cache"):
        try:
            census = [r for r in json.loads(run(CENSUS, "--json", "--days", days) or "[]") if want(r["kind"])]
        except ValueError:
            print("plugin-census gave no JSON; plugins left out")
    branches = parse_branches(run(PULSE, "branches", repo)) if want("branch") else []
    rows = join(price, deps, local, census, branches)
    myth = [l for l in run(MYTH, "list").splitlines() if "cost no tokens" in l]
    if myth:
        print("cost-myth-test, saved: " + myth[-1].strip())
    shown = rows if "--all" in argv else [r for r in rows if r[0] != "CHEAP"]
    for v, kind, name, why in shown:
        print(f"{v:<8} {kind:<6} {name:<40} {why[:150]}")
    counts = {k: sum(r[0] == k for r in rows) for k in ORDER}
    print(f"{len(rows)} item(s): " + ", ".join(f"{k} {n}" for k, n in counts.items() if n)
          + ("" if "--all" in argv else "  (CHEAP rows hidden; --all shows them)"))
    print("Candidates only: cutting, disabling or deleting anything is Max's call.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
