"""scar_themes.py - the errata's real themes (a curated lexicon, not bag-of-words), correction chains (the same thing
fixed again and again) and failure classes nobody registered.

    python scar_themes.py ROOT [--lexicon lexicon.json] [--classes TEST-GAP,TRUST,...] [--min-chain 3] [--json]
    python scar_themes.py --selftest

ROOT holds <project>/errata.md files (and maybe its own errata.md). An entry starts at `- E<n>` or `## E<n>` and runs
to the next. Its class is the first [UPPER-CASE] tag in its first 600 characters.
  themes    : each lexicon theme (name -> regex) with its entry count, project count and per-project counts.
              scars.py's word themes rank "left", "item", "against", "names", "ring"; a lexicon names real ones.
  chains    : an entry that cites an earlier E-id of its own project AND uses a correction word (correct, wrong,
              again, fix, revis, supersed, reopen, undo, made ... ) is a correction of it; chains of --min-chain or
              more entries are printed oldest first: the same field fixed N times (tv-tests E6 -> E8 -> E18 -> E19).
  unregistered classes : classes outside --classes (default: the 14 in use across projects) - invented one-offs.
Read-only. Exit 0.
"""
from __future__ import annotations

import json
import re
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

LEXICON = {
    "crlf/encoding": r"crlf|line ending|cp1252|encoding|utf-?8|\bbom\b",
    "windows-only": r"windows|\.bat\b|powershell|delete.pending|path separator|as_posix",
    "linux-ci/mypy": r"linux|\bci\b|mypy",
    "bytecode/cache": r"bytecode|pycache|stale cache",
    "test that cannot fail": r"could never fail|cannot fail|can never fail|always pass|vacuous|tautolog",
    "skip/xfail/weak test": r"\bskip|xfail|weak assert|assert true|no assert",
    "mutation survivor": r"mutant|mutation|surviv",
    "concurrency/lock": r"concurren|\block|\brace\b|two sessions|another session|parallel",
    "timezone/clock": r"\butc\b|timezone|clock|\bdst\b|naive datetime|local time",
    "null/luck test flawed": r"\bnull\b|permutation|shuffle|\bluck",
    "lookahead/future leak": r"look-?ahead|hindsight|leak",
    "revised/stale data": r"revis|stale|repaint",
    "trust caller/bookkeeping": r"trusted|trust its|caller-claimed|self-report|from the caller|caller's",
    "doc/claim drift": r"claimed|overstat|miscount|docstring said|readme|said .{0,40} but",
    "append-only edited": r"append-only",
    "tests.json registry": r"tests\.json",
    "rounding/float": r"rounding|\bfloat|precision|\bnan\b",
    "silent empty / zero rows": r"silent|zero rows|no rows|swallow|0-byte|exit 0",
    "fee/cost omitted": r"\bfee|slippage|\bspread\b",
    "survivorship/selection": r"survivorship|selection bias|cherry|best of",
    "subprocess/env": r"subprocess|env var|NoDefaultCurrentDirectory|python -m|PYTHONPATH",
    "guard/hook false block": r"\bguard\b|\bhook\b|classifier",
    "id collision (E/D numbers)": r"renumber|collid|duplicate id|already used",
    "calendar/gap": r"calendar|\bgap\b|weekend|holiday|month",
}
REGISTERED = ["TEST-GAP", "TRUST", "DATA", "CONTRACT", "PLATFORM", "DOC", "CRASH", "TIME", "CONCURRENCY", "SCOPE",
              "LOOKAHEAD", "ENCODING", "STATS", "WRONG-VALUE"]
START = re.compile(r"^\s*(?:-\s+|#+\s*)(E\d+)\b")
CLASS = re.compile(r"\[([A-Z][A-Z-]+)\]")
EID = re.compile(r"\bE(\d+)\b")
CORRECTS = re.compile(r"correct|wrong|again|\bfix|revis|supersed|reopen|undo|\bmade\b|replac|was not|mistaken|"
                      r"same (?:flaw|bug|field)|repeat|\bbut\b|\blost\b|broke|regress", re.I)


BOOKKEEPING = re.compile(r"renumber|drafted as|are taken|taken on|reserved|same review", re.I)


def parse(project: str, text: str) -> list[dict]:
    out, cur = [], None
    for i, line in enumerate(text.splitlines(), 1):
        m = START.match(line)
        if m:
            if cur:
                out.append(cur)
            cur = {"project": project, "id": m.group(1), "line": i, "text": line}
        elif cur is not None:
            if re.match(r"^#+\s", line):
                out.append(cur)
                cur = None
            else:
                cur["text"] += "\n" + line
    if cur:
        out.append(cur)
    for e in out:
        c = CLASS.findall(e["text"][:600])
        e["cls"] = c[0] if c else "UNCLASSIFIED"
    return out


def gather(root: Path) -> list[dict]:
    files = ([root / "errata.md"] if (root / "errata.md").exists() else []) + sorted(root.glob("*/errata.md"))
    out = []
    for f in files:
        out += parse(f.parent.name if f.parent != root else "root", f.read_text(encoding="utf-8", errors="replace"))
    return out


def themes(entries: list[dict], lexicon: dict[str, str]) -> list[tuple[str, int, dict[str, int]]]:
    rows = []
    for name, rx in lexicon.items():
        r = re.compile(rx, re.I)
        per: dict[str, int] = defaultdict(int)
        for e in entries:
            if r.search(CLASS.sub(" ", e["text"])):             # [TEST-GAP] is a class, not the theme "gap"
                per[e["project"]] += 1
        if per:
            rows.append((name, sum(per.values()), dict(per)))
    return sorted(rows, key=lambda x: (-len(x[2]), -x[1]))


def chains(entries: list[dict], min_len: int) -> list[tuple[str, list[str]]]:
    by_proj: dict[str, dict[int, dict]] = defaultdict(dict)
    for e in entries:
        by_proj[e["project"]].setdefault(int(e["id"][1:]), e)
    out = []
    for proj, ents in by_proj.items():
        parent = {n: n for n in ents}

        def find(x: int) -> int:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        for n, e in ents.items():
            text = START.sub("", e["text"], count=1)
            for sentence in re.split(r"(?<=[.;:])\s+|\n(?=\s*-)", text):    # the citation and the correction word
                if not CORRECTS.search(sentence) or BOOKKEEPING.search(sentence):   # must share a sentence;
                    continue                                                         # id renumbering is no fix
                for m in EID.finditer(sentence):
                    k = int(m.group(1))
                    if k < n and k in ents:
                        parent[find(n)] = find(k)
        groups: dict[int, list[int]] = defaultdict(list)
        for n in ents:
            groups[find(n)].append(n)
        for g in groups.values():
            if len(g) >= min_len:
                out.append((proj, [f"E{x}" for x in sorted(g)]))
    return sorted(out, key=lambda c: (-len(c[1]), c[0]))


def unregistered(entries: list[dict], registered: list[str]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = defaultdict(list)
    for e in entries:
        if e["cls"] not in registered and e["cls"] != "UNCLASSIFIED":
            out[e["cls"]].append(f"{e['project']} {e['id']}")
    return dict(out)


def report(root: Path, lexicon: dict[str, str], registered: list[str], min_chain: int) -> dict:
    es = gather(root)
    return {"entries": len(es), "projects": len({e["project"] for e in es}),
            "unclassified": sum(e["cls"] == "UNCLASSIFIED" for e in es),
            "themes": themes(es, lexicon), "chains": chains(es, min_chain),
            "unregistered": unregistered(es, registered)}


# ----------------------------------------------------------------------------------------------------- selftest
def _selftest() -> bool:
    ok = True

    def check(name: str, cond: bool) -> None:
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    with tempfile.TemporaryDirectory() as td:
        r = Path(td)
        (r / "tv-tests").mkdir()
        (r / "tv-tests" / "errata.md").write_text(
            "# errata\n- E1 [DATA] a Windows path broke the CRLF hash, which E8 later found wrong in another place.\n"
            "- E6 [LOOKAHEAD] the bridge stamped the chain append time, not the bar's UTC open.\n"
            "- E7 [TEST-GAP] unrelated: a null with 49 shuffles.\n"
            "- E8 [LOOKAHEAD] E6 made the bar CLOSE the decision time but read it from the OPEN field.\n"
            "  second line of E8, still the same entry.\n"
            "- E18 [TIME] correcting its own E8: the open stamp was right for this harness.\n"
            "- E19 [DOC] the docstring still said chain time; see E8/E18 (fixed now).\n"
            "- E20 [PROSE-BEFORE-NUMBER] mentions E7 in passing.\n"
            "- E21 [DATA] drafted as E7 on a branch and renumbered at landing, the fix was wrong elsewhere.\n",
            encoding="utf-8")
        (r / "tv-forge").mkdir()
        (r / "tv-forge" / "errata.md").write_text(
            "- E1 [TRUST] `model_id in actor` trusted the caller's id.\n- E2 [PLATFORM] Windows NUL isatty.\n"
            "## E3 [CONCURRENCY] two sessions appended without a lock.\n", encoding="utf-8")
        rep = report(r, LEXICON, REGISTERED, 3)
        check("parse: 11 entries in 2 projects (a '## E3' heading counts; continuation lines stay in E8)",
              rep["entries"] == 11 and rep["projects"] == 2)
        check("chain: tv-tests E6 -> E8 -> E18 -> E19 (the stamp fixed four times)",
              ("tv-tests", ["E6", "E8", "E18", "E19"]) in rep["chains"])
        check("a citation without a correction word (E20 -> E7) makes no chain",
              not any("E20" in c for _, c in chains(gather(r), 2)))
        check("an id renumbering note (E21 'drafted as E7') is bookkeeping, not a correction",
              not any("E21" in c for _, c in chains(gather(r), 2)))
        check("unregistered class: PROSE-BEFORE-NUMBER (tv-tests E20)",
              rep["unregistered"] == {"PROSE-BEFORE-NUMBER": ["tv-tests E20"]})
        th = {name: (n, per) for name, n, per in rep["themes"]}
        check("theme windows-only spans both projects", th.get("windows-only", (0, {}))[1] == {"tv-tests": 1,
                                                                                              "tv-forge": 1})
        check("theme concurrency/lock found in tv-forge", "tv-forge" in th.get("concurrency/lock", (0, {}))[1])
        check("a [TEST-GAP] tag is not the theme calendar/gap", "calendar/gap" not in th)
        check("themes sorted by project count first", rep["themes"][0][0] == "windows-only")
        check("--min-chain 2 also lists shorter chains, never fewer", len(chains(gather(r), 2)) >= len(rep["chains"]))
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 2
    if argv[0] == "--selftest":
        return 0 if _selftest() else 1
    get = lambda k: argv[argv.index(k) + 1] if k in argv else None  # noqa: E731
    lexicon = json.loads(Path(get("--lexicon")).read_text(encoding="utf-8")) if get("--lexicon") else LEXICON
    registered = get("--classes").split(",") if get("--classes") else REGISTERED
    rep = report(Path(argv[0]), lexicon, registered, int(get("--min-chain") or 3))
    if "--json" in argv:
        print(json.dumps(rep, indent=1))
        return 0
    print(f"{rep['entries']} entries in {rep['projects']} projects; {rep['unclassified']} carry no class\n")
    print("== themes (lexicon): entries, projects, per project")
    for name, n, per in rep["themes"]:
        print(f"{name:30} {n:4} {len(per):3}  " + ", ".join(f"{k} {v}" for k, v in sorted(per.items(), key=lambda kv: -kv[1])))
    print("\n== correction chains (the same thing fixed again)")
    for proj, ids in rep["chains"]:
        print(f"{proj:12} " + " -> ".join(ids))
    print("\n== classes outside the registered list")
    for c, where in sorted(rep["unregistered"].items()):
        print(f"{c:22} {', '.join(where)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
