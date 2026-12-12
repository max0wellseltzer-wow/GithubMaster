"""minimal_genome - the smallest set of skills that still serves every need we ask of the library
(backs the minimal-genome skill).

Minimal genome: Mycoplasma genitalium lives on ~480 genes, and JCVI-syn3.0 was cut to 473 - the smallest set
that still keeps the cell alive. For a skill library the question is the same: which skills does the work
actually need? Needs default to each skill's own body pitch (route-audit's `pitch`: first prose paragraph,
the skill's name words removed); each need is served by its top-k skill-finder hits (or by a mapping you
provide). Greedy set cover (pick the skill that serves the most uncovered needs, repeat; a ln(n)+1
approximation of the NP-hard optimum) gives a small covering subset. It also lists the skills no need selects
and the needs no skill serves. It reports; it never deletes anything.

    python minimal_genome.py --k 3                # self-pitches of ~/.claude/skills (no args = selftest)
    python minimal_genome.py --k 1 --root DIR
    python minimal_genome.py --needs needs.txt    # one plain-language need per line
    python minimal_genome.py --selftest
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
SK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SK / "skill-finder"))
sys.path.insert(0, str(SK / "route-audit"))
from find_skill import load, search  # noqa: E402
from route_audit import pitch  # noqa: E402

DEFAULT_ROOT = Path.home() / ".claude" / "skills"


def greedy_cover(serves: dict) -> dict:
    """serves = {need: set(skills)}. Returns {'cover': [skills in pick order], 'gain': [needs newly covered per
    pick], 'uncoverable': [needs nobody serves]}. Ties break by skill name, so the answer is deterministic."""
    by_skill = {}
    for need, skills in serves.items():
        for s in skills:
            by_skill.setdefault(s, set()).add(need)
    left = {n for n, s in serves.items() if s}
    cover, gain = [], []
    while left:
        best = min(by_skill, key=lambda s: (-len(by_skill[s] & left), s))
        got = by_skill[best] & left
        if not got:
            break
        cover.append(best)
        gain.append(len(got))
        left -= got
    return {"cover": cover, "gain": gain, "uncoverable": sorted(n for n, s in serves.items() if not s)}


def self_needs(root: Path) -> dict:
    """{skill: its body pitch} - the need each skill says it exists for (skills with no prose pitch skipped)."""
    out = {}
    for s in load(root):
        p = pitch(Path(root) / s["name"] / "SKILL.md", s["name"]) if (Path(root) / s["name"] / "SKILL.md").exists() else None
        if p:
            out[s["name"]] = p
    return out


def minimal_genome(root=DEFAULT_ROOT, needs=None, k: int = 3, serves: dict | None = None) -> dict:
    """needs: list of need texts or {label: text} (default: self pitches); serves: optional {need: [skills]}
    that replaces the skill-finder lookup. Returns cover, unselected skills, uncoverable needs and sizes."""
    root = Path(root)
    skills = load(root)
    library = sorted(s["name"] for s in skills)
    if serves is None:
        if needs is None:
            needs = self_needs(root)
        elif isinstance(needs, list):
            needs = {f"need{i + 1}": t for i, t in enumerate(needs)}
        serves = {label: {h["name"] for h in search(skills, text, top=k)} for label, text in needs.items()}
    else:
        serves = {n: set(v) for n, v in serves.items()}
    res = greedy_cover(serves)
    selected = set().union(*serves.values()) if serves else set()
    return {**res, "library": len(library), "needs": len(serves), "cover_size": len(res["cover"]),
            "unselected": sorted(set(library) - selected), "k": k}


def _selftest() -> bool:
    ok = {}
    s = greedy_cover({"n1": {"A", "B"}, "n2": {"A"}, "n3": {"C"}, "n4": {"A", "C"}, "n5": set()})
    ok["greedy picks the widest server first and covers everything coverable"] = (
        s["cover"] == ["A", "C"] and s["gain"] == [3, 1])
    ok["planted bad input: a need nobody serves is reported, not looped on"] = s["uncoverable"] == ["n5"]
    ok["no needs -> empty cover"] = greedy_cover({}) == {"cover": [], "gain": [], "uncoverable": []}
    tie = greedy_cover({"n1": {"Z", "Y"}})
    ok["ties break by name (deterministic)"] = tie["cover"] == ["Y"]
    root = Path(tempfile.mkdtemp(prefix="mingenome_"))

    def mk(name, desc, body):
        d = root / name
        d.mkdir()
        (d / "SKILL.md").write_text(f"---\nname: {name}\ndescription: {desc}\n---\n\n# {name}\n\n{body}\n",
                                    encoding="utf-8")
    try:
        mk("tide-clock", "Predict ocean tides from lunar phase and harbour geometry for sailing plans.",
           "Sailors need to know when harbour water rises and falls, from the lunar phase and harbour geometry.")
        mk("bread-proof", "Time sourdough fermentation from starter strength, flour and kitchen warmth.",
           "Bakers want sourdough to rise enough: starter strength, flour and kitchen warmth set the fermentation.")
        mk("dough-timer", "Schedule sourdough fermentation from starter strength, flour and kitchen warmth.",
           "Bakers want sourdough to rise enough: starter strength, flour and kitchen warmth set the fermentation.")
        mk("orbit-calc", "Compute satellite orbital period from Kepler's third law.",
           "Mission planners need how long a satellite takes to circle the planet, from Kepler's third law.")
        before = sorted(p.name for p in root.iterdir())
        rep = minimal_genome(root, k=2)
        ok["twin skills (same need) collapse - cover is smaller than the library"] = (
            rep["cover_size"] < rep["library"] and len({"bread-proof", "dough-timer"} & set(rep["cover"])) == 1)
        ok["distinct needs keep their own skill in the cover"] = {"tide-clock", "orbit-calc"} <= set(rep["cover"])
        rep2 = minimal_genome(root, needs=["when is high tide in the harbour"], k=1)
        ok["a provided need list is used; skills no need selects are listed"] = (
            rep2["cover"] == ["tide-clock"] and "orbit-calc" in rep2["unselected"])
        rep3 = minimal_genome(root, serves={"x": ["orbit-calc"], "y": []})
        ok["a provided serves map replaces the search"] = rep3["cover"] == ["orbit-calc"] and rep3["uncoverable"] == ["y"]
        ok["nothing is deleted"] = sorted(p.name for p in root.iterdir()) == before
    finally:
        shutil.rmtree(root, ignore_errors=True)
    for name, v in ok.items():
        print(("PASS " if v else "FAIL ") + name)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    opt = {a: argv[i + 1] for i, a in enumerate(argv[:-1]) if a.startswith("--")}
    root = Path(opt.get("--root", DEFAULT_ROOT))
    needs = None
    if "--needs" in opt:
        needs = [ln.strip() for ln in Path(opt["--needs"]).read_text(encoding="utf-8").splitlines() if ln.strip()]
    serves = json.loads(Path(opt["--serves"]).read_text(encoding="utf-8")) if "--serves" in opt else None
    rep = minimal_genome(root, needs, int(opt.get("--k", 3)), serves)
    print(f"cover {rep['cover_size']} of {rep['library']} skills serves all {rep['needs'] - len(rep['uncoverable'])} "
          f"coverable needs (k={rep['k']}); {len(rep['uncoverable'])} needs unserved")
    multi = [(s, g) for s, g in zip(rep["cover"], rep["gain"]) if g > 1]
    print(f"skills that each serve several needs ({len(multi)}): "
          + ", ".join(f"{s} ({g})" for s, g in multi[:15]))
    print(f"no need selects ({len(rep['unselected'])}): {', '.join(rep['unselected'])}")
    if rep["uncoverable"]:
        print(f"unserved needs: {', '.join(rep['uncoverable'][:20])}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
