"""HEURISTIC, WEAK: agreed with a blind scorer (a separate session) on 9/40 skills first, 17/40 after tuning on
those same 40 (so 17 is optimistic). Use the class to pick candidates, never as a verdict.

Reverse engineer every catalogued skill by reading it: which ONE mechanism does the work, and its key line.

Usage: mechanism.py            writes reverse-log.tsv beside this file (ours + found), prints counts per class
       mechanism.py --selftest

Classes (first that fits wins; order script, check-by-checkboxes, workflow, format, check, rule):
  script    ships code and tells Claude to run it: the work is the script, not the prose
  check     a verify / audit / review pass with a checklist or pass-fail criteria
  format    fixes the SHAPE of the output (template, required sections, output format)
  workflow  an ordered procedure (5+ numbered steps)
  rule      standing guidance: do / never / always lines, a persona, domain knowledge
  unread    no local text (found skill not copied: license or vetting) - catalogued only
Columns: skill, origin (ours | found:<repo>), class, chars (SKILL.md size = load cost when read), key (the line
that most carries the mechanism), bench_row, verdict, removed. bench_row and verdict stay empty until a 5 v 5
race of the class's representative is run (ticket 22 of GithubMaster); removed is 'never installed' because
reading is enough to take a skill apart; a throwaway install is done only for the bench.
"""
import csv
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OURS = HERE.parents[1] / "skill-library"
SCRIPT_EXT = {".py", ".sh", ".js", ".ts", ".mjs", ".ps1", ".rb", ".go"}
RUN = re.compile(r"\b(python3?|bash|node|npx|uv run|pwsh|sh)\s+\S+\.(py|sh|js|ts|mjs|ps1)\b|scripts?/\S+\.(py|sh|js|ts)")
CHECK = re.compile(r"\b(verify|validate|audit|review|lint|check(list)?|pass(es)?/fail|must pass|red flags?)\b", re.I)
BOX = re.compile(r"^\s*[-*] \[ \]", re.M)
FORMAT = re.compile(r"output format|response format|required sections|use this (structure|format)|format your"
                    r"|(respond|reply|answer) (with|in) (this|the following)", re.I)
STEP = re.compile(r"^\s*(\d+)[.)]\s+\S|^#{2,4}\s*(step|phase|stage)\s*\d+", re.M | re.I)
KEY = re.compile(r"^\s*(?:[-*]\s*)?(?:\*\*)?(always|never|must|do not|don't|only|before|every)\b.{12,200}$", re.I | re.M)


def classify(text, has_scripts):
    body = re.sub(r"^---.*?---", "", text, count=1, flags=re.S)
    steps = len(STEP.findall(body))
    if has_scripts and RUN.search(body):
        return "script", RUN.search(body).group(0)
    boxes = len(BOX.findall(body))
    if boxes >= 3 and boxes * 2 >= steps:
        return "check", body[BOX.search(body).start():].splitlines()[0]
    if steps >= 5:
        return "workflow", f"{steps} numbered steps"
    if FORMAT.search(body) and len(body) < 6000:
        return "format", FORMAT.search(body).group(0)
    if boxes or len(CHECK.findall(body[:3000])) >= 6:
        return "check", CHECK.search(body).group(0) if CHECK.search(body) else "checklist"
    return "rule", ""


def key_line(text, fallback):
    m = KEY.search(re.sub(r"^---.*?---", "", text, count=1, flags=re.S))
    return " ".join((m.group(0) if m else fallback).split())[:200]


def rows():
    for md in sorted(OURS.glob("*/SKILL.md")):
        has = any(f.suffix in SCRIPT_EXT for f in md.parent.iterdir() if f.is_file())
        text = md.read_text(encoding="utf-8", errors="replace")
        cls, why = classify(text, has)
        yield dict(skill=md.parent.name, origin="ours", cls=cls, chars=len(text), key=key_line(text, why))
    cat = HERE / "catalogue.tsv"
    csv.field_size_limit(1 << 20)
    with cat.open(encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            repo = r["source"].split("@")[0]
            copy = HERE / "copies" / repo.replace("/", "__", 1) / r["path"] / "SKILL.md"
            if not copy.is_file():
                yield dict(skill=r["name"], origin="found:" + repo, cls="unread", chars="", key="")
                continue
            text = copy.read_text(encoding="utf-8", errors="replace")
            cls, why = classify(text, int(r["scripts"] or 0) > 0)
            yield dict(skill=r["name"], origin="found:" + repo, cls=cls, chars=len(text), key=key_line(text, why))


def selftest():
    fm = "---\nname: x\ndescription: y\n---\n"
    assert classify(fm + "Run `python scripts/go.py`", True)[0] == "script"
    assert classify(fm + "Run `python scripts/go.py`", False)[0] != "script"   # no code shipped
    assert classify(fm + "Review the diff.\n- [ ] tests pass\n- [ ] no secrets\n- [ ] lint\n", False)[0] == "check"
    assert classify(fm + "".join(f"### Step {i}\ndo\n" for i in range(1, 6)), False)[0] == "workflow"
    assert classify(fm + "## Output format\nTitle, then bullets.", False)[0] == "format"
    assert classify(fm + "".join(f"{i}. step\n" for i in range(1, 7)), False)[0] == "workflow"
    assert classify(fm + "Be kind.", False)[0] == "rule"
    assert key_line(fm + "intro\n- Never push to main without a PR review.\n", "") .startswith("- Never push")
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
        sys.exit()
    out = list(rows())
    cols = ["skill", "origin", "cls", "chars", "key", "bench_row", "verdict", "removed"]
    with (HERE / "reverse-log.tsv").open("w", encoding="utf-8", newline="") as f:
        f.write("\t".join(cols) + "\n")
        for r in out:
            r.update(bench_row="", verdict="", removed="never installed")
            f.write("\t".join(str(r[c]).replace("\t", " ") for c in cols) + "\n")
    from collections import Counter
    for origin in ("ours", "found"):
        c = Counter(r["cls"] for r in out if r["origin"].startswith(origin))
        print(origin, sum(c.values()), dict(c.most_common()))
