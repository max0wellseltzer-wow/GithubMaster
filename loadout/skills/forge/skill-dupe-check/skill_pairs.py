"""skill_pairs.py: near-duplicate skills across ideas (idea #39), by the words of their descriptions. Reads only.
Cost: not measured (reads every SKILL.md frontmatter once).

    python -B skill_pairs.py [DIR ...] [--min 0.30] [--top 20]   default DIR: GithubMaster's loadout/skills and .claude/skills
    python -B skill_pairs.py --selftest

Variants of one idea (`<idea>.<a>` and `<idea>.<b>`) are meant to differ and are skipped. Each pair prints its
overlap (Jaccard of content words, 0-1), both names and paths: candidates to merge into one skill with variants.
"""
from __future__ import annotations

import re
import sys
from itertools import combinations
from pathlib import Path

GM = Path(__file__).resolve().parents[4]
STOP = set("a an and the of to for in on or is it its be by as at from with this that when use used uses using "
           "one each any all not no do does what which who how before after so if than then into only".split())


def skills(dirs: list[Path]) -> list[tuple[str, str, Path]]:
    out = []
    for d in dirs:
        for f in sorted(d.rglob("SKILL.md")) if d.is_dir() else []:
            if "evals" in f.parts:
                continue
            text = f.read_text(encoding="utf-8", errors="replace")
            name = re.search(r"^name:\s*(.+)$", text, re.M)
            desc = re.search(r"^description:\s*(.+)$", text, re.M)
            out.append((name.group(1).strip() if name else f.parent.name, desc.group(1) if desc else "", f))
    return out


def words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z][a-z-]{2,}", text.lower()) if w not in STOP}


def idea(path: Path) -> str:
    return path.parent.name.split(".")[0] if "." in path.parent.name else path.parent.name


def pairs(items: list, least: float) -> list[tuple[float, tuple, tuple]]:
    bag = [(it, words(it[0].replace("-", " ") + " " + it[1])) for it in items]
    out = []
    for (a, wa), (b, wb) in combinations(bag, 2):
        if idea(a[2]) == idea(b[2]) or a[0].rsplit("-", 1)[0] == b[0].rsplit("-", 1)[0] or not wa or not wb:
            continue
        j = len(wa & wb) / len(wa | wb)
        if j >= least:
            out.append((round(j, 2), a, b))
    return sorted(out, key=lambda t: -t[0])


def selftest() -> int:
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        def put(rel: str, name: str, desc: str) -> None:
            (t / rel).mkdir(parents=True)
            (t / rel / "SKILL.md").write_text(f"---\nname: {name}\ndescription: {desc}\n---\n")
        put("x/handoff/handoff.base", "handoff", "write the session handoff with done left watch for the next session")
        put("y/endnote/endnote.base", "endnote", "write the session end note with done left watch for the next session")
        put("y/endnote/endnote.deep", "endnote-deep", "write the session end note with done left watch for next session")
        put("z/charts/charts.base", "charts", "draw a bar chart of spend per week")
        found = pairs(skills([t]), 0.30)
        names = [{a[0], b[0]} for _, a, b in found]
        assert {"handoff", "endnote"} in names and {"endnote", "endnote-deep"} not in names, found
        put("w/handoff-quick", "handoff-quick", "write the session handoff with done left watch for the next session")
        put("w/handoff-deep", "handoff-deep", "write the session handoff with done left watch for the next session")
        names = [{a[0], b[0]} for _, a, b in pairs(skills([t]), 0.30)]
        assert {"handoff-quick", "handoff-deep"} not in names, names
        assert not any("charts" in n for n in names), found
    print("skill_pairs selftest OK")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    least = float(argv[argv.index("--min") + 1]) if "--min" in argv else 0.30
    top = int(argv[argv.index("--top") + 1]) if "--top" in argv else 20
    flags = {"--min", "--top"}
    dirs = [Path(a) for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] not in flags)]
    dirs = dirs or [GM / "loadout" / "skills", GM / ".claude" / "skills"]
    found = pairs(skills(dirs), least)
    for j, a, b in found[:top]:
        print(f"{j:.2f}  {a[0]}  ~  {b[0]}\n      {a[2]}\n      {b[2]}")
    print(f"{len(found)} cross-idea pairs at overlap >= {least} (showing {min(top, len(found))})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
