"""Check the shape of every hybrid in brain/hybrids/: the brain's record of a cross between one of its files and something from outside.

A hybrid is one markdown file with a fixed shape, so a later session reads every hybrid the same way and the claims a
hybrid makes can be checked against the brain itself: that its brain parent still reads as it did at the cross, that
its lineage line was really written, and that its verdict is one the cross-breed skill knows.

The shape (README.md has the template):
  - a title line  `# Hybrid: <child> = <parent A> x <parent B> [<operator>]`
  - `Status: KEEP | STERILE | DEPRESSION | MIMICRY | UNTESTED`  (cross-breed's verdicts, plus UNTESTED for a cross
    whose vigor was never measured) and a `Born:` line
  - these sections, in this order: Parent A (the brain file), Parent B (from outside), Operator, Where the parents
    clash, The child, Vigor, Expression, Lineage, What it still does not do
  - Parent A names a path inside the repo and its sha256 (12 hex or more). A sha that no longer matches the file is
    STALE: the parent changed after the cross and the hybrid must be re-read against it.
  - Parent B has at least one http(s) source, and every line with a source carries an evidence tag: [read] the page
    was read, [abs] abstract or search excerpt only, [sec] secondary or vendor claim.
  - Vigor has a `verdict:` line that agrees with Status.
  - Lineage quotes the line that was added to brain/_lineage.md, and that line is really there.
  - Expression is not empty when Status is KEEP: a KEEP needs a receipt of where the child did work.

Reads only brain/hybrids/*.md, brain/_lineage.md and each Parent A path (refused unless inside the repo). Nothing under
the home folder's Private is ever read. Changes nothing except with `new`, which writes one template file and refuses
to overwrite. Standard library only; works on Windows and Linux.

    python brain/hybrids/check.py                  # every hybrid; exit 0 when all are well-formed
    python brain/hybrids/check.py FILE [FILE ...]  # just these
    python brain/hybrids/check.py new <slug>       # write brain/hybrids/<today>_<slug>.md from the template
    python brain/hybrids/check.py --selftest       # a good file passes; nine planted bugs each go red
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # the repo: brain/hybrids/check.py -> brain -> root
HYBRIDS = Path(__file__).resolve().parent
LINEAGE = HYBRIDS.parent / "_lineage.md"

STATUSES = ("KEEP", "STERILE", "DEPRESSION", "MIMICRY", "UNTESTED")
SECTIONS = ("Parent A (the brain file)", "Parent B (from outside)", "Operator", "Where the parents clash", "The child",
            "Vigor", "Expression", "Lineage", "What it still does not do")

TITLE = re.compile(r"^# Hybrid: (?P<child>[^=]+?) = (?P<a>.+?) x (?P<b>.+?) \[(?P<op>[^\]]+)\]\s*$")
STATUS = re.compile(r"^Status:\s*([A-Z]+)\s*$", re.MULTILINE)
BORN = re.compile(r"^Born:\s*\S", re.MULTILINE)
HEADING = re.compile(r"^## (.+?)\s*$", re.MULTILINE)
SHA = re.compile(r"sha256:?\s*`?([0-9a-f]{12,64})`?", re.IGNORECASE)
PATH = re.compile(r"`([^`\s]+\.[A-Za-z0-9]{1,6})`")
URL = re.compile(r"https?://\S+")
TAG = re.compile(r"\[(read|abs|sec)\]")
VERDICT = re.compile(r"^\s*(?:[-*]\s*)?verdict:\s*([A-Z]+)", re.MULTILINE | re.IGNORECASE)
LINEAGE_LINE = re.compile(r"^- \d{4}-\d{2}-\d{2}: .+$", re.MULTILINE)


def _sections(text: str) -> dict[str, str]:
    """{heading: body} for every `## ` heading, in file order (a dict keeps insertion order)."""
    heads = list(HEADING.finditer(text))
    out: dict[str, str] = {}
    for i, h in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        out[h.group(1)] = text[h.end():end]
    return out


def _inside(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def _squash(s: str) -> str:
    return " ".join(s.split())


def _entries(body: str) -> list[str]:
    """Lines, with each indented continuation line joined to the line above it, so a wrapped source bullet is one entry."""
    out: list[str] = []
    for line in body.splitlines():
        if line[:1].isspace() and line.strip() and out:
            out[-1] += " " + line.strip()
        else:
            out.append(line)
    return out


def _today() -> str:
    """Today's date on this machine's clock, as the brain writes it (YYYY-MM-DD)."""
    return _dt.datetime.now(_dt.timezone.utc).astimezone().date().isoformat()


def check_text(text: str, root: Path, lineage_text: str) -> list[str]:
    """Every problem with one hybrid's text, in plain words. Empty means well-formed."""
    problems: list[str] = []
    first = text.lstrip("﻿").splitlines()[0] if text.strip() else ""
    if not TITLE.match(first):
        problems.append("title: the first line must be `# Hybrid: <child> = <parent A> x <parent B> [<operator>]`")
    m = STATUS.search(text)
    status = m.group(1) if m else None
    if status is None:
        problems.append("Status line missing (Status: KEEP | STERILE | DEPRESSION | MIMICRY | UNTESTED)")
    elif status not in STATUSES:
        problems.append(f"Status {status!r} is not one of {', '.join(STATUSES)}")
    if not BORN.search(text):
        problems.append("Born line missing (date, session, whose words asked for the cross)")

    secs = _sections(text)
    present = [h for h in secs if h in SECTIONS]
    missing = [h for h in SECTIONS if h not in secs]
    if missing:
        problems.append("sections missing: " + "; ".join(missing))
    elif present != list(SECTIONS):
        problems.append("sections out of order: the shape is " + " > ".join(SECTIONS))

    a = secs.get(SECTIONS[0], "")
    sha_m = SHA.search(a)
    paths = [p for p in PATH.findall(a) if not URL.match(p)]
    if not sha_m:
        problems.append("Parent A: no sha256 (12 hex or more) recorded")
    if not paths:
        problems.append("Parent A: no path in backticks (e.g. `brain/ideas/<note>.md`)")
    else:
        p = root / paths[0]
        if not _inside(p, root):
            problems.append(f"Parent A: {paths[0]} is not inside the repo; a parent must be a brain or repo file")
        elif not p.is_file():
            problems.append(f"Parent A: {paths[0]} does not exist")
        elif sha_m:
            now = hashlib.sha256(p.read_bytes()).hexdigest()
            if not now.startswith(sha_m.group(1).lower()):
                problems.append(f"Parent A STALE: recorded sha {sha_m.group(1)[:12]}, the file is now {now[:12]}; "
                                "re-read the hybrid against it")

    b = secs.get(SECTIONS[1], "")
    if not URL.search(b):
        problems.append("Parent B: no http(s) source; the outside parent must be reachable")
    for entry in _entries(b):
        if URL.search(entry) and not TAG.search(entry):
            problems.append("Parent B: a source without an evidence tag [read], [abs] or [sec]: " + _squash(entry)[:70])

    v = secs.get(SECTIONS[5], "")
    vm = VERDICT.search(v)
    if not vm:
        problems.append("Vigor: no `verdict:` line")
    elif status and vm.group(1).upper() != status:
        problems.append(f"Vigor: verdict {vm.group(1).upper()} disagrees with Status {status}")

    if status == "KEEP":
        body = [ln for ln in secs.get(SECTIONS[6], "").splitlines() if ln.strip() and not ln.strip().startswith("(")]
        if not body:
            problems.append("Expression: empty, but a KEEP needs a receipt of where the child did work")

    lm = LINEAGE_LINE.search(secs.get(SECTIONS[7], ""))
    if not lm:
        problems.append("Lineage: no `- YYYY-MM-DD: ...` line quoted")
    elif _squash(lm.group(0)) not in _squash(lineage_text):
        problems.append("Lineage: the quoted line is not in brain/_lineage.md; a hybrid cannot claim a birth it never recorded")
    return problems


def check_file(path: Path, root: Path = ROOT, lineage: Path = LINEAGE) -> list[str]:
    text = path.read_text(encoding="utf-8", errors="replace")
    ltext = lineage.read_text(encoding="utf-8", errors="replace") if lineage.is_file() else ""
    return check_text(text, root, ltext)


def hybrid_files(folder: Path = HYBRIDS) -> list[Path]:
    return sorted(p for p in folder.glob("*.md") if p.name != "README.md" and not p.name.startswith("_"))


TEMPLATE = """# Hybrid: <child name> = <parent A, a brain file> x <parent B, from outside> [<operator from cross-breed>]
Status: UNTESTED
Born: {today}, session <id>, at <whose> request (chooser: Max | Claude). Words, verbatim: "<the ask>".

## Parent A (the brain file)
- path: `brain/<folder>/<file>`, sha256: `<first 12 hex of sha256sum>`
- what it is for:
- its hardest limit:
- its state at the cross (opened, ripe, still, dormant):

## Parent B (from outside)
What it is, in plain words. Then every source on its own line with an evidence tag:
- [abs] Author Year, Journal, https://doi.org/...
- what it is for:
- its hardest limit:

## Operator
<one of cross-breed's table: crossover, mediant, heterosis, pollination, grafting, conjugation / horizontal transfer,
reassortment, symbiogenesis, meiosis> and why it fits. The brain's cross rule: the goal of one parent, the hardest
limit of the other.

## Where the parents clash
| invariant | Parent A | Parent B | the child's answer |
|---|---|---|---|

## The child
What it claims or adds. Not an average, not a copy of either parent.

## Vigor
The metric, each parent's score, the child's score, the command that produced them.
- verdict: UNTESTED   (KEEP beats both parents; STERILE sits between; DEPRESSION is worse than both; MIMICRY looks like a parent to borrow its authority)
- owed:

## Expression
Where the child did work in Autotrade (a file, a test, a rule proposal). Empty means junk until it is expressed.

## Lineage
- {today}: `hybrids/<file>` bred from `<parent A>` crossed with <parent B> [<operator>], at <whose> request ("<words>").

## What it still does not do
-
"""


def write_new(slug: str, folder: Path = HYBRIDS) -> Path:
    slug = re.sub(r"[^a-z0-9-]+", "-", slug.lower()).strip("-") or "hybrid"
    path = folder / f"{_today()}_{slug}.md"
    if path.exists():
        raise FileExistsError(f"{path} exists; a hybrid is never overwritten")
    path.write_text(TEMPLATE.format(today=_today()), encoding="utf-8", newline="\n")
    return path


GOOD = """# Hybrid: child = parent-note x an outside thing [grafting]
Status: KEEP
Born: 2026-01-01, session abcd1234, at Max's request (chooser: Max). Words, verbatim: "breed it".

## Parent A (the brain file)
- path: `brain/ideas/parent.md`, sha256: `{sha}`
- what it is for: a test

## Parent B (from outside)
A paper.
- [abs] Someone 2020, Journal, https://doi.org/10.1000/example

## Operator
grafting

## Where the parents clash
| invariant | Parent A | Parent B | the child's answer |
|---|---|---|---|
| x | 1 | 2 | 3 |

## The child
A thing neither parent says.

## Vigor
- verdict: KEEP

## Expression
It is used in a test.

## Lineage
- 2026-01-01: `hybrids/child.md` bred from `ideas/parent.md` crossed with a paper [grafting].

## What it still does not do
- nothing automatic
"""


def _selftest() -> bool:
    ok: list[tuple[str, bool]] = []
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        parent = root / "brain" / "ideas" / "parent.md"
        parent.parent.mkdir(parents=True)
        parent.write_text("the parent note\n", encoding="utf-8")
        sha = hashlib.sha256(parent.read_bytes()).hexdigest()[:12]
        good = GOOD.format(sha=sha)
        lineage = "# lineage\n\n- 2026-01-01: `hybrids/child.md` bred from `ideas/parent.md` crossed with a paper [grafting].\n"
        ok.append(("a well-formed hybrid has no problems", check_text(good, root, lineage) == []))
        wrapped = good.replace("- [abs] Someone 2020, Journal, https://doi.org/10.1000/example",
                               "- [abs] Someone 2020, Journal,\n  https://doi.org/10.1000/example")
        ok.append(("a source wrapped over two lines, tag first and link second, is one tagged entry",
                   check_text(wrapped, root, lineage) == []))

        plants = [
            ("Status line removed", good.replace("Status: KEEP\n", ""), "Status"),
            ("a wrapped source with no tag on any of its lines", wrapped.replace("- [abs] Someone", "- Someone"), "evidence tag"),
            ("verdict says STERILE under Status KEEP", good.replace("verdict: KEEP", "verdict: STERILE"), "disagrees"),
            ("parent file edited after the cross", good.replace(sha, "0" * 12), "STALE"),
            ("a source with no evidence tag", good.replace("[abs] ", ""), "evidence tag"),
            ("lineage line never written", good.replace("crossed with a paper", "crossed with a book"), "_lineage.md"),
            ("sections out of order (Vigor before The child)",
             good.replace("## The child\nA thing neither parent says.\n\n## Vigor\n- verdict: KEEP\n",
                          "## Vigor\n- verdict: KEEP\n\n## The child\nA thing neither parent says.\n"), "order"),
            ("Expression emptied under KEEP", good.replace("It is used in a test.\n", ""), "Expression"),
            ("Parent A path outside the repo", good.replace("`brain/ideas/parent.md`", "`../outside.md`"), "inside the repo"),
        ]
        for name, text, word in plants:
            probs = check_text(text, root, lineage)
            hit = any(word in p for p in probs)
            ok.append((f"RED on a planted bug: {name} -> {word}", hit))
            if not hit:
                print("   problems were:", probs)
        try:
            out = write_new("Selftest Slug", root)
            fresh = out.read_text(encoding="utf-8")
            ok.append(("new writes a template that fails the check until filled in",
                       out.name.endswith("_selftest-slug.md") and check_text(fresh, root, lineage) != []))
            try:
                write_new("Selftest Slug", root)
                ok.append(("new refuses to overwrite", False))
            except FileExistsError:
                ok.append(("new refuses to overwrite", True))
        except Exception as e:  # noqa: BLE001 - the selftest reports, it does not raise
            ok.append((f"new: {e}", False))
    for name, good_ in ok:
        print(("PASS " if good_ else "FAIL ") + name)
    n = sum(1 for _, g in ok if g)
    print(f"check selftest: {n}/{len(ok)} " + ("PASS" if n == len(ok) else "FAIL"))
    return n == len(ok)


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv and argv[0] == "new":
        if len(argv) < 2:
            print("usage: check.py new <slug>")
            return 2
        path = write_new(argv[1])
        print(f"wrote {path.relative_to(ROOT)}; fill it in, then run check.py")
        return 0
    files = [Path(a) for a in argv] if argv else hybrid_files()
    if not files:
        print("no hybrids in brain/hybrids/ yet (README.md is the kind, not a hybrid)")
        return 0
    bad = 0
    for f in files:
        probs = check_file(f)
        rel = f.resolve().relative_to(ROOT) if _inside(f, ROOT) else f
        if probs:
            bad += 1
            print(f"FAIL {rel}: {len(probs)} problem(s)")
            for p in probs:
                print("  - " + p)
        else:
            print(f"OK   {rel}")
    print(f"{len(files) - bad} of {len(files)} hybrids well-formed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
