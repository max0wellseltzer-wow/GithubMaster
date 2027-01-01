#!/usr/bin/env python3
"""commons.py: what files of one name or one kind have always kept, across many repositories.

A file with no history has no laws of its own, and a repo read for the first time knows nothing. The commons is the
answer to both: read many repositories once, and keep, per file name and per kind of file, how many files keep each
structural law, how often it broke, and how often the break was later undone. A newborn `package.json` or a young
`.csv` is then judged on day one by what its kind has always done everywhere it was seen.

  python -I -B commons.py build REPO [REPO ...] [--out commons.json]     read the repositories and write the commons
  python -I -B commons.py show [commons.json]                            the table: law, kind, files keeping it, breaks, undone
  python -I -B commons.py merge A.json B.json [...] --out commons.json   add commons built elsewhere (counts add)

What leaves a repository is counts only: no path, no content, no commit. A file name is listed only when it was seen in
MIN_REPOS repositories or more; everything else is counted under its ending alone. Only laws with no column or key in
their name travel (a column name is the repository's own business). Standard library; reads git, writes one JSON file.
`families()` turns a commons into the family patterns native.judge_file already understands.
"""
import collections as C
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import native  # noqa: E402

MIN_REPOS = 3           # a file name is published only when at least this many repositories hold it
MIN_FILES = 20          # a kind's law is expected of a newborn only when at least this many files were seen
SHARE = 0.9             # ... and at least this share of them keep it
TRAVELS = lambda law: ":" not in law and law not in native.TRIVIAL       # noqa: E731


def empty():
    return dict(repos=0, commits=0, by_kind={}, by_name={})


def add(slot, key, law, keep=0, files=0, broke=0, undone=0):
    d = slot.setdefault(key, {"files": 0, "repos": 0, "laws": {}})
    d["files"] += files
    if law:
        x = d["laws"].setdefault(law, {"keep": 0, "broke": 0, "undone": 0})
        x["keep"] += keep
        x["broke"] += broke
        x["undone"] += undone


def build(repos, say=print):
    """Read each repository's whole history once and add up what its files keep."""
    c = empty()
    names_in = C.defaultdict(set)
    per_name = {}
    for repo in repos:
        repo = pathlib.Path(repo).resolve()
        if native.git(repo, "rev-parse", "HEAD")[0]:
            say(f"  not a git repo, skipped: {repo.name}")
            continue
        m = native.mine(repo, say=lambda *_: None)
        c["repos"] += 1
        c["commits"] += m["commits"]
        seen_kind = set()
        for path in m["versions"]:
            pp = pathlib.PurePosixPath(path)
            ext, name = pp.suffix.lower(), pp.name
            add(c["by_kind"], ext, None, files=1)
            add(per_name, name, None, files=1)
            names_in[name].add(repo.name)
            seen_kind.add(ext)
            for law, held in m["laws"].get(path, {}).items():
                if TRAVELS(law):
                    add(c["by_kind"], ext, law, keep=1)
                    add(per_name, name, law, keep=1)
        for ext in seen_kind:
            c["by_kind"][ext]["repos"] += 1
        for b in m["breaks"]:
            if b["held"] >= native.LAW_AT and TRAVELS(b["law"]):
                pp = pathlib.PurePosixPath(b["path"])
                u = int("repaired" in b or "regrown" in b)
                add(c["by_kind"], pp.suffix.lower(), b["law"], broke=1, undone=u)
                add(per_name, pp.name, b["law"], broke=1, undone=u)
        say(f"  {repo.name}: {m['commits']} commits, {m['files']} files")
    for name, d in per_name.items():                      # a name seen in too few repositories stays home
        if len(names_in[name]) >= MIN_REPOS:
            d["repos"] = len(names_in[name])
            c["by_name"][name] = d
    return c


def merge(parts):
    c = empty()
    for p in parts:
        c["repos"] += p["repos"]
        c["commits"] += p["commits"]
        for slot in ("by_kind", "by_name"):
            for key, d in p[slot].items():
                add(c[slot], key, None, files=d["files"])
                c[slot][key]["repos"] += d["repos"]
                for law, x in d["laws"].items():
                    add(c[slot], key, law, keep=x["keep"], broke=x["broke"], undone=x["undone"])
    return c


def families(c):
    """The commons as family patterns: `*/NAME` for a file name, `**/*.ext` for a kind. Only conditions travel as
    expectations (a newborn has no earlier version to lose a line from), and only when nearly every file keeps them."""
    out = {}
    for slot, pattern in (("by_kind", "**/*{}"), ("by_name", "*/{}")):
        for key, d in c.get(slot, {}).items():
            if d["files"] < MIN_FILES or not key:
                continue
            laws = {law: x["keep"] for law, x in d["laws"].items() if law not in native.EVENTS and law not in native.NOTICE and x["keep"] >= SHARE * d["files"]}
            if laws:
                out[pattern.format(key)] = dict(members=d["files"], laws=laws)
    return out


def load(path=None):
    """The commons beside this file (or at path) as family patterns; {} when there is none."""
    f = pathlib.Path(path) if path else HERE / "commons.json"
    return families(json.loads(f.read_text(encoding="utf8"))) if f.exists() else {}


_RAW = {}


def note(path, law, where=None):
    """What the commons has seen when this law broke in this kind of file: one sentence, or '' when it has seen none."""
    f = pathlib.Path(where) if where else HERE / "commons.json"
    if str(f) not in _RAW:
        _RAW[str(f)] = json.loads(f.read_text(encoding="utf8")) if f.exists() else empty()
    c = _RAW[str(f)]
    ext = pathlib.PurePosixPath(path).suffix.lower()
    x = c["by_kind"].get(ext, {}).get("laws", {}).get(law.split(":")[0] if ":" in law else law)
    if not x or not x["broke"]:
        return ""
    return f"Across {c['repos']} other repositories, {x['undone']} of {x['broke']} such breaks in {ext} files were later undone."


def show(c):
    L = [f"{c['repos']} repositories, {c['commits']} commits. Per kind of file: how many files were seen, how many keep each law today, how often it broke after holding {native.LAW_AT} versions, how often that was undone.", "",
         "| kind | law | files | keep it | broke | undone later |", "|---|---|---|---|---|---|"]
    for ext, d in sorted(c["by_kind"].items(), key=lambda x: -x[1]["files"]):
        for law, x in sorted(d["laws"].items(), key=lambda x: -x[1]["keep"]):
            L.append(f"| {ext or '(none)'} | {law} | {d['files']} | {x['keep']} | {x['broke']} | {x['undone']} |")
    L += ["", f"File names seen in {MIN_REPOS} or more repositories: " + (", ".join(f"`{k}` ({d['files']} files in {d['repos']} repos)" for k, d in sorted(c["by_name"].items(), key=lambda x: -x[1]["files"])[:30]) or "none") + "."]
    fam = families(c)
    L += ["", f"Expected of a newborn file ({len(fam)} patterns; at least {MIN_FILES} files seen and {SHARE:.0%} of them keeping the law):"] + [f"- `{p}`: " + ", ".join(sorted(f["laws"])) for p, f in sorted(fam.items())]
    return "\n".join(L)


def selftest():
    fails = []

    def ok(name, cond, got=""):
        print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  got: {str(got)[:400]!r}"))
        if not cond:
            fails.append(name)
    a = empty()
    a.update(repos=2, commits=10)
    for _ in range(30):
        add(a["by_kind"], ".csv", "rows_match_header", keep=1, files=1)
    add(a["by_kind"], ".csv", "rows_match_header", broke=2, undone=1)
    for i in range(30):
        add(a["by_kind"], ".md", "keeps_its_lines", keep=1, files=1)
        add(a["by_kind"], ".json", "parses", keep=int(i < 20), files=1)
    for _ in range(25):
        add(a["by_name"], "package.json", "parses", keep=1, files=1)
    fam = families(a)
    ok("families: a law nearly every .csv keeps is expected of a newborn .csv", fam.get("**/*.csv") == {"members": 30, "laws": {"rows_match_header": 30}}, fam)
    ok("families: a removal law does not travel (a newborn has no earlier version), nor does one only two thirds keep", "**/*.md" not in fam and "**/*.json" not in fam, fam)
    ok("families: a file name becomes its own pattern", fam.get("*/package.json", {}).get("laws") == {"parses": 25}, fam)
    ok("native reads both patterns: a .csv anywhere, a package.json anywhere, and nothing else", native.family_laws("deep/down/new.csv", fam) == {"rows_match_header": 30}
       and native.family_laws("web/package.json", fam) == {"parses": 25} and native.family_laws("notes/x.txt", fam) == {}, (native.family_laws("deep/down/new.csv", fam), native.family_laws("web/package.json", fam)))
    m = merge([a, a])
    ok("merge: counts add", m["repos"] == 4 and m["by_kind"][".csv"]["files"] == 60 and m["by_kind"][".csv"]["laws"]["rows_match_header"] == {"keep": 60, "broke": 4, "undone": 2}, m["by_kind"][".csv"])
    ok("only structural laws travel: a law that names a column stays home", not TRAVELS("unique:customer_id") and TRAVELS("parses") and not TRAVELS("utf8"))
    judged = native.judge_file("deep/down/new.csv", None, b"id,x\n1,a\n2\n3,c,d\n", None, fam)
    ok("a newborn .csv with a short row is judged by the commons on its first day", [(x[0], x[1]) for x in judged] == [("rows_match_header", -30)], judged)
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        f = pathlib.Path(d) / "commons.json"
        f.write_text(json.dumps(a), encoding="utf8")
        ok("note: the commons' record of a law's breaks is one sentence; a law it never saw break says nothing", note("x/new.csv", "rows_match_header", f) == "Across 2 other repositories, 1 of 2 such breaks in .csv files were later undone."
           and note("x/new.md", "keeps_its_lines", f) == "" and note("x/new.bin", "parses", f) == "", note("x/new.csv", "rows_match_header", f))
    ok("show: renders the table and the patterns", "| .csv | rows_match_header | 30 | 30 | 2 | 1 |" in show(a) and "`**/*.csv`" in show(a), show(a)[:400])
    print("SELFTEST " + ("PASS" if not fails else f"FAIL ({len(fails)})"))
    return 1 if fails else 0


def main(argv):
    sys.stdout.reconfigure(encoding="utf8", errors="replace")
    out = pathlib.Path(argv[argv.index("--out") + 1]) if "--out" in argv else HERE / "commons.json"
    args = [x for i, x in enumerate(argv[1:], 1) if x != "--out" and argv[i - 1] != "--out"]
    if argv[:1] == ["selftest"]:
        return selftest()
    if argv[:1] == ["build"] and args:
        c = build(args)
    elif argv[:1] == ["merge"] and args:
        c = merge([json.loads(pathlib.Path(p).read_text(encoding="utf8")) for p in args])
    elif argv[:1] == ["show"]:
        print(show(json.loads(pathlib.Path(args[0] if args else out).read_text(encoding="utf8"))))
        return 0
    else:
        print(__doc__)
        return 2
    out.write_text(json.dumps(c, indent=1, sort_keys=True) + "\n", encoding="utf8", newline="\n")
    print(f"wrote {out}: {c['repos']} repositories, {c['commits']} commits, {len(c['by_kind'])} kinds, {len(c['by_name'])} shared file names, {len(families(c))} patterns expected of a newborn")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
