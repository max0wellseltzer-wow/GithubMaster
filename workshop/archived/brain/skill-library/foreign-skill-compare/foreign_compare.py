"""foreign_compare - is an outside skill already in our library? (backs foreign-skill-compare)

Given outside skills (name + one-line description, e.g. copied from a GitHub README or a search result) and our skills
root, find each one's nearest local skills by shared content words and grade it COVERED / PARTIAL / NEW with the
threshold shown, so the answer to "should we pull this in?" is a comparison, not a feeling. Stdlib only; no network.

    python foreign_compare.py foreign.txt [skills_root] [--top 3]
    python foreign_compare.py --selftest

foreign.txt: one skill per line, `name: description` (or `name | description`); blank lines and # comments ignored.
Score = containment: the share of the foreign skill's content words (hyphens removed, plural s stripped, stop words
out) that the local skill's name + description also contain. Jaccard was tried first and graded everything NEW,
because a 560-char local description swamps a one-line foreign one. Grades: >= 0.5 COVERED, >= 0.25 PARTIAL, else NEW
(set on the 2026-10-20 sample of five known cases). A grade is a lead for reading both SKILL.md files, not a verdict.
"""
from __future__ import annotations

import re
import sys
import tempfile
from pathlib import Path

ROOT = Path.home() / ".claude" / "skills"
COVERED, PARTIAL = 0.5, 0.25
STOP = set("""the a an and or of to in for with on by from this that it its as is are be use when whenever use
this skill claude code agent tool tools skills your you max asks says wants ships pairs any every one into out""".split())


def words(s: str) -> set:
    w = {x.replace("-", "") for x in re.findall(r"[a-z][a-z0-9-]{2,}", s.lower())} - STOP
    return {x[:-1] if x.endswith("s") and len(x) > 4 else x for x in w if len(x) > 2}


def local_skills(root: Path) -> dict:
    out = {}
    for p in root.glob("*/SKILL.md"):
        t = p.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"(?m)^description:\s*(.*)$", t)
        out[p.parent.name] = words(p.parent.name.replace("-", " ") + " " + (m.group(1) if m else ""))
    return out


def parse_foreign(text: str) -> list:
    out = []
    for ln in text.splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("#"):
            continue
        m = re.match(r"([^:|]+)[:|]\s*(.*)", ln)
        out.append((m.group(1).strip(), m.group(2).strip()) if m else (ln, ""))
    return out


def grade(j: float) -> str:
    return "COVERED" if j >= COVERED else "PARTIAL" if j >= PARTIAL else "NEW"


def compare(foreign: list, local: dict, top: int = 3) -> list:
    rows = []
    for name, desc in foreign:
        fw = words(name.replace("-", " ") + " " + desc)
        scored = []
        for ln, lw in local.items():
            scored.append((len(fw & lw) / len(fw) if fw else 0.0, ln))
        scored.sort(reverse=True)
        best = scored[0][0] if scored else 0.0
        rows.append({"foreign": name, "grade": grade(best), "best": round(best, 2),
                     "nearest": [(n, round(s, 2)) for s, n in scored[:top]]})
    return rows


def _selftest() -> bool:
    t = Path(tempfile.mkdtemp())
    for n, d in (("pbo-overfit", "Estimate the probability of backtest overfitting by combinatorial cross validation"),
                 ("plant-the-bug", "Prove a test can fail by planting bugs and watching tests go red")):
        (t / n).mkdir()
        (t / n / "SKILL.md").write_text(f"---\nname: {n}\ndescription: {d}\n---\n")
    local = local_skills(t)
    rows = compare(parse_foreign(
        "backtest-overfit-check: estimate probability that a backtest is overfit, combinatorial cross validation\n"
        "falsifiable-tests | prove a test can fail: break the code and confirm red\n"
        "video-film-styles: make short films in 51 styles with no video model\n"), local)
    g = {r["foreign"]: r for r in rows}
    ok = {"good: near-duplicate is COVERED by the right skill":
          g["backtest-overfit-check"]["grade"] == "COVERED" and g["backtest-overfit-check"]["nearest"][0][0] == "pbo-overfit",
          "good: same idea, different words is at least PARTIAL": g["falsifiable-tests"]["grade"] in ("COVERED", "PARTIAL")
          and g["falsifiable-tests"]["nearest"][0][0] == "plant-the-bug",
          "bad: unrelated skill is NEW": g["video-film-styles"]["grade"] == "NEW",
          "both line formats parse": len(rows) == 3,
          "bad: empty library grades everything NEW": all(r["grade"] == "NEW" for r in compare(parse_foreign("x: y"), {}))}
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    top = int(argv[argv.index("--top") + 1]) if "--top" in argv else 3
    root = Path(argv[1]) if len(argv) > 1 and Path(argv[1]).is_dir() else ROOT
    rows = compare(parse_foreign(Path(argv[0]).read_text(encoding="utf-8", errors="replace")), local_skills(root), top)
    for r in rows:
        near = ", ".join(f"{n} {s}" for n, s in r["nearest"])
        print(f"{r['grade']:8s} {r['foreign']:32s} best {r['best']:.2f}  nearest: {near}")
    c = {k: sum(r["grade"] == k for r in rows) for k in ("COVERED", "PARTIAL", "NEW")}
    print(f"{len(rows)} foreign skills: {c['COVERED']} COVERED, {c['PARTIAL']} PARTIAL, {c['NEW']} NEW "
          f"(containment of the foreign words; thresholds {COVERED}/{PARTIAL})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
