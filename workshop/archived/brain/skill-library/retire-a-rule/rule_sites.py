r"""rule_sites - keep one table of every CODE site that enforces a rule, so lifting or retiring the rule is one change
set and one test can prove nothing came back (candidate #68 for retire-a-rule).

The table (JSON) maps a rule id to its status and code sites:
  {"D70": {"status": "active", "sites": ["tv-screener/screener/feeds.py", "tv-core/tv_core/wiremap.py"]}}
Code = .py .toml .ps1 .bat .sh .cfg .ini .yaml .yml (docs are retire-a-rule's rule_refs.py job); .git, caches and
append-only records are skipped. Paths are stored relative to the root given (forward slashes).

  record  RULE --root R [--root R2 ...] --table T     add the rule (status active) with every code file citing it now
  check   --table T --root R [...]                    active rule: every listed site still cites it (SITE-LOST) and no
                                                      unlisted code cites it (UNLISTED); retired rule: no code cites it
                                                      (CAME-BACK). Exit 1 on any finding - run it from one test per repo.
  retire  RULE --table T                              status -> retired; prints the change set (the sites to edit)
  lift    RULE --table T                              same as retire, worded for a lifted rule (D71 lifting D70)

    python rule_sites.py check --table RULE_SITES.json --root <repo1> --root <repo2>
    python rule_sites.py --selftest
Exit 0 clean, 1 findings, 2 bad args. Reads code only; writes only the table file. Stdlib only.
"""
from __future__ import annotations

import json
import os
import re
import sys
import tempfile
from pathlib import Path

CODE_EXT = {".py", ".toml", ".ps1", ".bat", ".sh", ".cfg", ".ini", ".yaml", ".yml"}
SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv", ".mypy_cache", ".pytest_cache", ".ruff_cache"}
APPEND_ONLY = re.compile(r"(errata|progress|MAX_PROMPTS|\.chain\.jsonl)", re.I)


def _pat(rule: str) -> re.Pattern:
    return re.compile(r"(?<![A-Za-z0-9])" + re.escape(rule) + r"(?![0-9A-Za-z])")


def _key(root: Path, f: Path) -> str:
    return (root.name + "/" + f.relative_to(root).as_posix())


def citing(rule: str, roots: list) -> list:
    rx, out = _pat(rule), []
    for r in roots:
        root = Path(r)
        for dp, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for fn in files:
                f = Path(dp) / fn
                if f.suffix.lower() not in CODE_EXT or APPEND_ONLY.search(fn):
                    continue
                try:
                    if rx.search(f.read_text(encoding="utf-8", errors="replace")):
                        out.append(_key(root, f))
                except OSError:
                    continue
    return sorted(out)


def load(table: str) -> dict:
    p = Path(table)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def save(table: str, data: dict) -> None:
    Path(table).write_text(json.dumps(data, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def record(rule: str, roots: list, table: str) -> list:
    data = load(table)
    sites = citing(rule, roots)
    data[rule] = {"status": "active", "sites": sites}
    save(table, data)
    return sites


def check(table: str, roots: list) -> list:
    out = []
    names = {Path(r).name for r in roots}
    for rule, row in sorted(load(table).items()):
        now = set(citing(rule, roots))
        listed = {s for s in row.get("sites", []) if s.split("/")[0] in names}
        if row.get("status") == "active":
            out += [("SITE-LOST", rule, s) for s in sorted(listed - now)]
            out += [("UNLISTED", rule, s) for s in sorted(now - listed)]
        else:
            out += [("CAME-BACK", rule, s) for s in sorted(now)]
    return out


def retire(rule: str, table: str, verb: str = "retired") -> list:
    data = load(table)
    if rule not in data:
        raise KeyError(f"{rule} is not in {table}; record it first")
    data[rule]["status"] = verb
    save(table, data)
    return data[rule]["sites"]


def _selftest() -> bool:
    ok = {}
    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        scr, core = t / "tv-screener", t / "tv-core"
        (scr / "screener").mkdir(parents=True)
        (core / "tv_core").mkdir(parents=True)
        (scr / "screener" / "feeds.py").write_text("# D70: the ccxt client is never constructed\n", encoding="utf-8")
        (scr / "screener" / "other.py").write_text("D700 = 1\nx = 'D70x'\n", encoding="utf-8")
        (core / "tv_core" / "wiremap.py").write_text("RULES = ['D70']\n", encoding="utf-8")
        (core / "errata.md").write_text("E12 D70 history\n", encoding="utf-8")
        (core / "notes.md").write_text("D70 in docs is rule_refs' job\n", encoding="utf-8")
        tb = str(t / "RULE_SITES.json")
        roots = [str(scr), str(core)]
        sites = record("D70", roots, tb)
        ok["record: exactly the two code sites (D700, D70x, errata, .md skipped)"] = sites == [
            "tv-core/tv_core/wiremap.py", "tv-screener/screener/feeds.py"]
        ok["check on an unchanged tree -> clean (also one repo at a time)"] = check(tb, roots) == [] and check(tb, [str(core)]) == []
        (core / "tv_core" / "forward_tick.py").write_text("if cfg.ccxt: refuse('D70')\n", encoding="utf-8")
        ok["new code citing the rule outside the table -> UNLISTED"] = check(tb, roots) == [
            ("UNLISTED", "D70", "tv-core/tv_core/forward_tick.py")]
        (core / "tv_core" / "forward_tick.py").unlink()
        (scr / "screener" / "feeds.py").write_text("# ccxt allowed again\n", encoding="utf-8")
        ok["a listed site that stopped citing it -> SITE-LOST"] = check(tb, roots) == [
            ("SITE-LOST", "D70", "tv-screener/screener/feeds.py")]
        change = retire("D70", tb)
        ok["retire prints the whole change set (both sites)"] = len(change) == 2
        ok["retired rule still in wiremap.py -> CAME-BACK"] = check(tb, roots) == [
            ("CAME-BACK", "D70", "tv-core/tv_core/wiremap.py")]
        (core / "tv_core" / "wiremap.py").write_text("RULES = []\n", encoding="utf-8")
        ok["retired and gone everywhere -> clean"] = check(tb, roots) == []
        ok["checking one repo ignores the other repo's listed sites"] = check(tb, [str(core)]) == []
        try:
            retire("D99", tb)
            ok["retiring an unrecorded rule is refused"] = False
        except KeyError as e:
            ok["retiring an unrecorded rule is refused"] = "record it first" in str(e)
        ok["main: clean -> 0, bad arg -> 2"] = main(["check", "--table", tb, "--root", str(core)]) == 0 and \
            main(["bogus"]) == 2
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    if argv and argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if not argv or argv[0] not in ("record", "check", "retire", "lift"):
        print("usage: rule_sites.py record|check|retire|lift ... (see the docstring)", file=sys.stderr)
        return 2
    cmd, rest = argv[0], argv[1:]
    rule, roots, table = None, [], "RULE_SITES.json"
    it = iter(rest)
    for x in it:
        if x == "--root":
            roots.append(next(it, ""))
        elif x == "--table":
            table = next(it, table)
        elif x.startswith("--"):
            print(f"unknown argument {x}", file=sys.stderr)
            return 2
        else:
            rule = x
    if cmd == "record":
        if not rule or not roots:
            return 2
        for s in record(rule, roots, table):
            print(f"SITE {rule} {s}")
        return 0
    if cmd == "check":
        f = check(table, roots)
        for kind, r, s in f:
            print(f"{kind:<10} {r} {s}")
        print(f"{len(f)} finding(s)")
        return 1 if f else 0
    try:
        sites = retire(rule or "", table, "retired" if cmd == "retire" else "lifted")
    except KeyError as e:
        print(e, file=sys.stderr)
        return 2
    print(f"{rule} {cmd}d: edit these {len(sites)} site(s) in ONE change set, then run check:")
    for s in sites:
        print(f"  {s}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
