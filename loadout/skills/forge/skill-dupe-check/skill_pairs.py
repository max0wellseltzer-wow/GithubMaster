"""skill_pairs.py: near-duplicate skills across ideas (idea #39), by the words of their descriptions. Reads only.
Cost: not measured (reads every SKILL.md frontmatter once).

    python -B skill_pairs.py [DIR ...] [--min 0.30] [--top 20]   default DIR: GithubMaster's loadout/skills and .claude/skills
    python -B skill_pairs.py --bodies [DIR ...]      twins by body text, whatever they are called (needs skill.twin)
    python -B skill_pairs.py --selftest

Variants of one idea (`<idea>.<a>` and `<idea>.<b>`) are meant to differ and are skipped. Each pair prints its
overlap (Jaccard of content words, 0-1), both names and paths: candidates to merge into one skill with variants.

    python -B skill_pairs.py [DIR ...] --route [--cases FILE-or-DIR]

--route asks the other question: does what a person types reach the right skill? Descriptions are ranked against each
prompt by TF-IDF, no model. Without --cases the prompts are the skills' own evals/*/prompt.md (wanted in the top 3).
Exit 1 when a case fails. It matches words, not meaning: a miss says the description lacks the asker's words.
Ranking, stemming and the case-file shape are adapted from addyosmani/agent-skills scripts/run-evals.js (MIT).
"""
from __future__ import annotations

import json
import math
import re
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

GM = Path(__file__).resolve().parents[4]
TWIN_PIECE = GM / "loadout" / "guards" / "skill" / "skill.twin"
STOP = set("a an and the of to for in on or is it its be by as at from with this that when use used uses using "
           "one each any all not no do does what which who how before after so if than then into only".split())
ASKING = {"are", "help", "me", "my", "need", "needs", "our", "want", "you", "your"}    # words of asking, not of the job
SHORT = {"ui", "ux", "ci", "cd", "pr", "db", "qa"}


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


def stem(word: str) -> str:
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):    # the plural first: "findings" is "finding"
        word = word[:-1]
    for suffix in ("ally", "ing", "ation", "ed", "al"):
        if len(word) > len(suffix) + 3 and word.endswith(suffix):
            word = word[:-len(suffix)]
            break
    if len(word) > 4 and word.endswith("e"):
        word = word[:-1]
    if len(word) > 4 and word[-1] == word[-2] and word[-1] not in "aeiou":
        word = word[:-1]
    return word[:-1] + "i" if len(word) > 3 and word.endswith("y") else word


def terms(text: str) -> Counter:
    return Counter(stem(w) for w in re.findall(r"[a-z0-9]+", text.lower())
                   if (len(w) > 2 or w in SHORT) and w not in STOP and w not in ASKING)


def ranker(items: list):
    """prompt -> [(score, idea)] best first: TF-IDF cosine over name (counted twice) and description. Variants of one
    idea are one entry, scored by their best, so a skill's own siblings never push it down."""
    docs = [(idea(f), terms(f"{name} {name} {desc}".replace("-", " "))) for name, desc, f in items]
    df = Counter(w for _, doc in docs for w in doc)

    def vector(bag: Counter) -> dict:
        return {w: n * math.log(1 + len(docs) / (1 + df[w])) for w, n in bag.items()}

    def length(v: dict) -> float:
        return math.sqrt(sum(x * x for x in v.values()))

    vectors = [(key, v, length(v)) for key, v in ((key, vector(doc)) for key, doc in docs)]

    def rank(prompt: str) -> list:
        asked = vector(terms(prompt))
        size, best = length(asked), {}
        for key, v, norm in vectors:
            dot = sum(x * v.get(w, 0) for w, x in asked.items())
            best[key] = max(best.get(key, 0.0), dot / (size * norm) if dot else 0.0)
        return sorted(((score, key) for key, score in best.items()), key=lambda t: (-t[0], t[1]))

    return rank


def routing(items: list, cases: list) -> list[str]:
    """One line for every case (prompt, skill, should, top_k, owner) that fails. `should`: the skill ranks within top_k.
    Not `should`: it is not first, and where another skill is named as owner, that one ranks above it."""
    rank, ideas, bad = ranker(items), {name: idea(f) for name, _, f in items}, []
    for prompt, name, should, top_k, owner in cases:
        unknown = [n for n in (name, owner) if n and n not in ideas]
        if unknown:
            bad.append(f"no skill named {unknown[0]}")
            continue
        found = rank(prompt)
        place = {key: (i + 1 if score else len(found) + 1) for i, (score, key) in enumerate(found)}
        at, said = place[ideas[name]], " ".join(prompt.split())[:90]
        first = found[0][1] if found[0][0] else "nothing"
        if should and at > top_k:
            where = f"#{at}" if at <= len(found) else "not at all"
            bad.append(f"{name}: wanted in the top {top_k}, ranks {where} (first: {first}) for: {said}")
        elif not should and (at == 1 or owner and place[ideas[owner]] >= at):
            bad.append(f"{name}: must rank below {owner or 'another skill'}, ranks #{at} for: {said}")
    return bad


def file_cases(files: list[Path]) -> list:
    """Cases from JSON files in the shape agent-skills uses: skill_name, trigger.positive[], trigger.negative[]."""
    out = []
    for f in files:
        data = json.loads(f.read_text(encoding="utf-8"))
        for should, kind in ((True, "positive"), (False, "negative")):
            for t in data.get("trigger", {}).get(kind, []):
                out.append((t["prompt"], data["skill_name"], should, t.get("top_k", 3) if should else 1, t.get("owner", "")))
    return out


def pair_cases(items: list) -> list:
    """Each skill's own evals/*/prompt.md is a thing a person asks when that skill should be found."""
    def asked(p: Path) -> str:       # without the run settings a case file may open with
        return re.sub(r"\A---\n.*?\n---\n", "", p.read_text(encoding="utf-8-sig", errors="replace"), flags=re.S).strip()

    return [(asked(p), name, True, 3, "")
            for name, _, f in items for p in sorted(f.parent.glob("evals/*/prompt.md"))]


def bodies(dirs: list[str]) -> int:
    if not (TWIN_PIECE / "skill_twin.py").is_file():
        print("--bodies needs the skill.twin piece, which is not here")
        return 2
    sys.path.insert(0, str(TWIN_PIECE))
    import skill_twin
    return skill_twin.main(["--all", *(dirs or [str(GM / "loadout" / "skills"), str(GM / ".claude" / "skills")])])


def selftest() -> int:
    import contextlib
    import io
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
        assert all(stem(w) == stem(w + "s") for w in ("finding", "database", "warning", "phase", "release"))
        put("v/flaky/flaky.base", "flaky", "quarantine nondeterministic specs")
        say = "this test passes sometimes and fails other times"
        miss = [(say, "flaky", True, 3, "")]
        assert len(routing(skills([t]), miss)) == 1, "a description without the asker's words must fail"
        put("v/flaky2/flaky2.base", "flaky-two", "find why a test passes sometimes and fails other times")
        assert routing(skills([t]), [(say, "flaky-two", True, 1, "")]) == []
        assert routing(skills([t]), [("draw charts of the weekly spend", "charts", True, 1, ""),
                                     ("drawing a chart", "handoff", False, 1, "charts")]) == []
        assert routing(skills([t]), [("draw a bar chart", "charts", False, 1, "")]), "a greedy match must fail"
        assert routing(skills([t]), [("draw a bar chart", "no-such", True, 3, "")])
        assert routing(skills([t]), [("the session end note", "endnote-deep", True, 1, "")]) == [], "a sibling variant counts"
        (t / "z/charts/charts.base/evals/one").mkdir(parents=True)
        (t / "z/charts/charts.base/evals/one/prompt.md").write_text("---\nmax_turns: 2\n---\nDraw me a bar chart of spend.\n", encoding="utf-8")
        assert pair_cases(skills([t])) == [("Draw me a bar chart of spend.", "charts", True, 3, "")]
        (t / "c.json").write_text(json.dumps({"skill_name": "charts", "trigger": {
            "positive": [{"prompt": "a chart", "top_k": 1}], "negative": [{"prompt": "x", "owner": "handoff"}]}}), encoding="utf-8")
        assert file_cases([t / "c.json"]) == [("a chart", "charts", True, 1, ""), ("x", "charts", False, 1, "handoff")]
        if (TWIN_PIECE / "skill_twin.py").is_file():
            body = " ".join(f"step {i} open the {i}th log and write down what it says" for i in range(12))
            for name, desc in (("logbook", "keep a ledger of errors"), ("seabird", "count gulls on a cliff")):
                put(f"b/{name}", name, desc)
                with (t / "b" / name / "SKILL.md").open("a", encoding="utf-8") as f:
                    f.write(body)
            said = io.StringIO()
            with contextlib.redirect_stdout(said):
                assert main(["--bodies", str(t / "b")]) == 1
            assert "logbook" in said.getvalue() and "seabird" in said.getvalue(), said.getvalue()
    print("skill_pairs selftest OK")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    if "--bodies" in argv:
        return bodies([a for a in argv if not a.startswith("--")])
    least = float(argv[argv.index("--min") + 1]) if "--min" in argv else 0.30
    top = int(argv[argv.index("--top") + 1]) if "--top" in argv else 20
    flags = {"--min", "--top", "--cases"}
    dirs = [Path(a) for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] not in flags)]
    dirs = dirs or [GM / "loadout" / "skills", GM / ".claude" / "skills"]
    items = skills(dirs)
    if "--route" in argv:
        if "--cases" in argv:
            given = Path(argv[argv.index("--cases") + 1])
            cases = file_cases(sorted(given.glob("*.json")) if given.is_dir() else [given])
        else:
            cases = pair_cases(items)
        bad = routing(items, cases)
        for line in bad:
            print(line)
        print(f"{len(cases) - len(bad)} of {len(cases)} routing cases pass over {len(items)} skills")
        return 1 if bad or not cases else 0
    found = pairs(items, least)
    for j, a, b in found[:top]:
        print(f"{j:.2f}  {a[0]}  ~  {b[0]}\n      {a[2]}\n      {b[2]}")
    print(f"{len(found)} cross-idea pairs at overlap >= {least} (showing {min(top, len(found))})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
