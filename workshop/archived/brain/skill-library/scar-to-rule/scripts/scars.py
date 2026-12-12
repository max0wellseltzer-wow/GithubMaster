"""Read every project's errata.md and turn the scars into rule candidates: which failure classes recur, which themes cross
projects, and which mistakes were fixed in words only (no test, guard, check or commit named) - those come back.

    python scars.py <workspace root> [--min 3] [--since 2026-10-01]

An entry starts with `- E<n>` and runs until the next entry or heading; its class is the first [UPPERCASE] tag.
"Mechanism" means the entry names one of: a test (test_...), a guard/hook, a check/sweep/scanner, a commit sha, or a
tests.json id. It is a lens for a human, not a verdict: an entry can name a test that later went away.
"""
from __future__ import annotations

import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

ENTRY = re.compile(r"^- (E\d+)\b")
CLASS = re.compile(r"\[([A-Z][A-Z-]+)\]")
DATE = re.compile(r"20\d\d-\d\d-\d\d")
MECHANISM = re.compile(r"\btest_\w+|\btests?/\w+|\bguard\b|\bhook\b|\bcheck(?:er|s)?\b|\bsweep\b|\bscanner\b|"
                       r"\b[0-9a-f]{7,12}\b|\btests\.json\b|\bnow (?:refuses|raises|fails|blocks)\b", re.I)
STOP = set("""the a an and or of to in on for with was is it its by as at be this that from were not no but so than then
when which who what into out up all any one two now only also has have had are been their there they them our we i my
our you your same each other more most less after before over under about because did does done just new old
first last once its could would should may might can cannot will make made makes found fix fixed fixes test tests
session claude max opus sonnet caught every never real runs file files code failed nothing while both read review
like into only still even such these those where there here then once without within same over under between still
check checks checked wrong right gave give gives took take takes used uses using shows showed called line lines
says said kept keep keeps went goes come came back again does didn""".split())


@dataclass
class Scar:
    project: str
    eid: str
    klass: str
    date: str
    text: str

    @property
    def has_mechanism(self) -> bool:
        return bool(MECHANISM.search(self.text))


def parse(project: str, text: str) -> list[Scar]:
    out: list[Scar] = []
    current: list[str] = []

    def flush() -> None:
        if current:
            body = " ".join(s.strip() for s in current)
            m = CLASS.search(body)
            d = DATE.search(body)
            out.append(Scar(project, ENTRY.match(current[0]).group(1), m.group(1) if m else "UNCLASSED",  # type: ignore[union-attr]
                            d.group(0) if d else "", body))
            current.clear()
    for line in text.splitlines():
        if ENTRY.match(line):
            flush()
            current.append(line)
        elif current and (line.startswith(("  ", "\t")) and line.strip()):
            current.append(line)
        elif current:
            flush()
    flush()
    return out


def gather(root: Path) -> list[Scar]:
    scars: list[Scar] = []
    for f in sorted(root.glob("*/errata.md")) + ([root / "errata.md"] if (root / "errata.md").exists() else []):
        project = f.parent.name if f.parent != root else "root"
        scars += parse(project, f.read_text(encoding="utf-8", errors="replace"))
    return scars


def words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z][a-z_]{3,}", text.lower()) if w not in STOP}


def themes(scars: list[Scar], minimum: int) -> list[tuple[str, int, list[str]]]:
    """Words that appear in at least `minimum` entries from at least two projects: (word, entries, projects)."""
    seen: dict[str, list[Scar]] = defaultdict(list)
    for s in scars:
        for w in words(s.text):
            seen[w].append(s)
    out = [(w, len(ss), sorted({s.project for s in ss})) for w, ss in seen.items()
           if len(ss) >= minimum and len({s.project for s in ss}) >= 2]
    return sorted(out, key=lambda t: (-t[1], t[0]))


def report(scars: list[Scar], minimum: int) -> str:
    lines = [f"# Scars: {len(scars)} errata entries from {len({s.project for s in scars})} project(s)", "",
             "| class | entries | with a mechanism | words only |", "|---|---|---|---|"]
    by_class: dict[str, list[Scar]] = defaultdict(list)
    for s in scars:
        by_class[s.klass].append(s)
    for k, ss in sorted(by_class.items(), key=lambda kv: -len(kv[1])):
        mech = sum(s.has_mechanism for s in ss)
        lines.append(f"| {k} | {len(ss)} | {mech} | {len(ss) - mech} |")
    lines += ["", f"## Themes across projects (in >= {minimum} entries, >= 2 projects)"]
    for w, n, projects in themes(scars, minimum)[:25]:
        lines.append(f"- **{w}**: {n} entries ({', '.join(projects)})")
    lines += ["", "## Fixed in words only (no test, guard, check or commit named) - candidates to give a mechanism"]
    for s in scars:
        if not s.has_mechanism:
            lines.append(f"- {s.project} {s.eid} [{s.klass}] {s.date}: {s.text[len(s.eid) + 2:][:160]}")
    lines += ["", "## Per class: the rule each cluster suggests is yours to write; cite the entries above."]
    return "\n".join(lines) + "\n"


def _selftest() -> bool:
    """Synthetic errata files in a temp workspace; never reads a real one."""
    import shutil
    import tempfile
    ok: dict[str, bool] = {}
    alpha = ("# errata\n"
             "- E1 [STALE-DATA] 2026-10-02 cache served yesterday's bars; test_freshness now refuses it\n"
             "- E2 [STALE-DATA] 2026-10-05 the cache was stale again, fixed by hand\n"
             "  continued: nobody wrote it down\n"
             "## other heading\n")
    beta = ("- E7 [ENCODING] 2026-09-20 cache read as cp1252; commit abc1234 adds encoding\n"
            "- E8 no tag 2026-10-09 cache path wrong\n")
    tmp = tempfile.mkdtemp(prefix="scars_selftest_")
    try:
        root = Path(tmp)
        for name, text in (("alpha", alpha), ("beta", beta)):
            (root / name).mkdir()
            (root / name / "errata.md").write_text(text, encoding="utf-8")
        (root / "errata.md").write_text("- E3 [ROOT-ONLY] 2026-10-10 root scar with a guard\n", encoding="utf-8")
        scars = gather(root)
        by = {(s.project, s.eid): s for s in scars}
        ok["gathers every project plus root"] = sorted(by) == [("alpha", "E1"), ("alpha", "E2"), ("beta", "E7"),
                                                                ("beta", "E8"), ("root", "E3")]
        ok["class = first [UPPERCASE] tag, else UNCLASSED"] = (by[("alpha", "E1")].klass == "STALE-DATA"
                                                               and by[("beta", "E8")].klass == "UNCLASSED")
        ok["indented continuation joins its entry"] = "nobody wrote it down" in by[("alpha", "E2")].text
        ok["mechanism found (test_, sha, guard)"] = all(by[k].has_mechanism for k in
                                                        [("alpha", "E1"), ("beta", "E7"), ("root", "E3")])
        ok["planted words-only fix is caught"] = not by[("alpha", "E2")].has_mechanism
        ok["cross-project theme 'cache' found"] = any(w == "cache" for w, _, _ in themes(scars, 3))
        rep = report(scars, 3)
        ok["report lists the words-only entry"] = "- alpha E2 [STALE-DATA]" in rep and "- alpha E1 " not in rep
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main([tmp, "--since", "2026-10-01"])
        out = buf.getvalue()
        ok["--since drops older entries (CLI)"] = rc == 0 and "# Scars: 4 errata entries" in out and "ENCODING" not in out
        empty = root / "empty"
        empty.mkdir()
        with contextlib.redirect_stdout(io.StringIO()):
            ok["no errata -> exit 1"] = main([str(empty)]) == 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if not argv:
        print(__doc__)
        return 2
    minimum = int(argv[argv.index("--min") + 1]) if "--min" in argv else 3
    since = argv[argv.index("--since") + 1] if "--since" in argv else ""
    scars = [s for s in gather(Path(argv[0])) if not since or (s.date and s.date >= since)]
    if not scars:
        print("no errata entries found")
        return 1
    print(report(scars, minimum))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
