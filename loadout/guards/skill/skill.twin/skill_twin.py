"""Refuses a new SKILL.md whose body repeats a skill that is already here, whatever it is now called.

    PreToolUse hook (Write):  python -S -B .claude/hooks/skill_twin.py
    python skill_twin.py FILE [DIR ...]      the closest skill to FILE and its score; exit 1 when it is a twin
    python skill_twin.py --all [DIR ...]     every twin pair under the folders
    python skill_twin.py --selftest

The score is the share of the shorter body's 8-word runs that the other body also has (0 to 1), after taking both
skills' own name words out of both texts. So a renamed copy, a copy with the product name swapped, a cut-down copy
and a copy with new text added all stay twins. At 0.40 or more the Write of a new SKILL.md is refused. Looked at:
.claude/skills and loadout/skills in the checkout, and ~/.claude/skills. Let through: a file that already exists,
the same skill name (a move or an install), `<idea>.<variant>` folders of one idea, a body under 37 words, and a
new skill whose frontmatter says `variant-of: <name of the skill it repeats>`. Not seen: a copy made with cp, and a
text rewritten in other words.
The 8-word runs and the 0.40 line come from msitarzewski/agency-agents scripts/check-agent-originality.sh (MIT).
"""

from __future__ import annotations

import os
import re
import sys
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

RUN, TWIN, LEAST = 8, 0.40, 30     # words in a run; the share that makes a twin; runs the shorter body must have
SHARED = 0.3                       # skip a pair sharing fewer distinct words than this. A shortcut, not a proof: the
                                   # lowest twin in 2849 random splices of real skills shared 0.40
PLACES = (".claude/skills", "loadout/skills")


class Skill:
    def __init__(self, text: str, path: Path):
        head, body = "", text.lstrip("\ufeff")
        front = re.match(r"---\s*\n(.*?)\n---\s*(?:\n|$)", body, re.S)
        if front:
            head, body = front.group(1), body[front.end():]
        field = lambda key: (re.findall(rf"^{key}:[ \t]*[\"']?([^\"'\r\n]+)", head, re.M) or [""])[0].strip()
        self.path, self.name = path, field("name") or path.parent.name
        self.variant_of = field("variant-of")
        self.words = re.findall(r"[^\W_]+", body.lower())
        self.vocab = set(self.words)
        self.own = set(re.findall(r"[^\W_]{3,}", self.name.lower()))

    def runs(self, without: set) -> set:
        w = [x for x in self.words if x not in without]
        return set(zip(*(w[i:] for i in range(RUN))))


def score(a: Skill, b: Skill) -> float:
    """Share of the shorter body's 8-word runs found in the other one."""
    # Bodies that share few words cannot share many runs of them: skip the costly part.
    if len(a.vocab & b.vocab) < SHARED * min(len(a.vocab), len(b.vocab)):
        return 0.0
    ra, rb = a.runs(a.own | b.own), b.runs(a.own | b.own)
    short = min(len(ra), len(rb))
    return len(ra & rb) / short if short >= LEAST else 0.0


def read(path: Path) -> Skill:
    return Skill(path.read_text(encoding="utf-8", errors="replace"), path)


def library(folders: list) -> list:
    found = {}
    for folder in folders:
        for top, dirs, files in os.walk(folder):
            dirs[:] = [d for d in dirs if d != "evals"]
            if "SKILL.md" in files:
                found[(Path(top) / "SKILL.md").resolve()] = None
    return [read(p) for p in sorted(found)]


def kin(a: Path, b: Path) -> bool:
    """`x.quick` and `x.deep` side by side are variants of one idea, meant to share text."""
    one, two = a.parent, b.parent
    return one.parent == two.parent and "." in one.name and one.name.split(".")[0] == two.name.split(".")[0]


def closest(new: Skill, old: list) -> tuple:
    """(score, skill) of the most alike skill that `new` is not allowed to repeat; (0.0, None) when there is none."""
    best = (0.0, None)
    for other in old:
        if other.path == new.path or other.name in (new.name, new.variant_of) or kin(new.path, other.path):
            continue
        s = score(new, other)
        if s > best[0]:
            best = (s, other)
    return best


def reply(ev: dict) -> dict | None:
    given = ev.get("tool_input") or {}
    target, text = str(given.get("file_path") or ""), given.get("content")
    if ev.get("tool_name") != "Write" or Path(target).name != "SKILL.md" or not isinstance(text, str):
        return None
    top = Path(kit.root(ev) or ev.get("cwd") or ".")
    path = (Path(ev.get("cwd") or top) / target).resolve()
    if path.exists():
        return None                                  # an edit of a skill that is already counted
    s, twin = closest(Skill(text, path), library([top / p for p in PLACES] + [Path.home() / PLACES[0]]))
    if s < TWIN:
        return None
    return kit.deny(f"skill.twin: this new skill repeats '{twin.name}' ({twin.path}): {s:.0%} of the shorter body's "
                    f"8-word runs are shared. Edit that skill instead. If a second version is wanted, add "
                    f"`variant-of: {twin.name}` to the frontmatter.")


def selftest() -> int:
    import contextlib
    import io
    import json
    import tempfile
    base = " ".join(f"step {i} open the {i}th log and write down what deploybot says there" for i in range(12))
    other = " ".join(f"item {i} weigh the {i}th parcel then print its label for the courier" for i in range(12))
    doc = lambda name, body, extra="": f"---\nname: {name}\ndescription: about {name}\n{extra}---\n{body}\n"
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp).resolve()
        kept = {k: os.environ.get(k) for k in ("HOME", "USERPROFILE")}      # Path.home() reads either, by system
        os.environ.update({k: str(repo / "nohome") for k in kept})
        old = repo / ".claude/skills/deploybot/SKILL.md"
        old.parent.mkdir(parents=True)
        old.write_text(doc("deploybot", base), encoding="utf-8", newline="\n")

        def ask(name: str, body: str, extra: str = "", rel: str = "", tool: str = "Write") -> dict | None:
            path = repo / (rel or f".claude/skills/{name}/SKILL.md")
            return reply({"tool_name": tool, "cwd": str(repo),
                          "tool_input": {"file_path": str(path), "content": doc(name, body, extra)}})
        try:
            got = ask("release-helper", base)
            assert got and "deploybot" in json.dumps(got), "a renamed copy"
            assert ask("shipbot", base.replace("deploybot", "shipbot")), "the name swapped in the body"
            assert ask("short", base[:len(base) // 2]), "a cut-down copy"
            assert ask("padded", base + " " + other), "a copy with new text added"
            assert ask("parcels", other) is None, "a different skill"
            assert ask("tiny", "run it then report") is None
            assert ask("release-helper", base, "variant-of: deploybot\n") is None, "said to be a variant"
            assert ask("release-helper", base, "variant-of: parcels\n"), "a variant of something else"
            assert ask("deploybot", base, rel="loadout/skills/deploybot/SKILL.md") is None, "same name: a move"
            assert ask("deploybot", base, rel=".claude/skills/deploybot/SKILL.md") is None, "the file exists"
            assert ask("release-helper", base, rel="notes.md") is None and ask("release-helper", base, tool="Edit") is None
            assert reply({}) is None and reply({"tool_name": "Write", "tool_input": None}) is None
            new = repo / "draft/SKILL.md"
            new.parent.mkdir()
            new.write_text(doc("draft", base), encoding="utf-8", newline="\n")
            said = io.StringIO()
            with contextlib.redirect_stdout(said):
                assert main([str(new), str(repo / ".claude/skills")]) == 1
                assert main(["--all", str(repo)]) == 1
            assert "deploybot" in said.getvalue()
        finally:
            for k, v in kept.items():
                os.environ.pop(k)
                if v is not None:
                    os.environ[k] = v
    for a, b, same in (("x.quick", "x.deep", True), ("x.quick", "y.deep", False), ("ab", "cd", False)):
        assert kin(Path("s") / a / "SKILL.md", Path("s") / b / "SKILL.md") is same
    print("skill_twin selftest OK")
    return 0


def main(argv: list) -> int:
    if argv == ["--selftest"]:
        return selftest()
    if not argv:
        kit.run(reply)
        return 0
    every = argv[0] == "--all"
    folders = [Path(a) for a in argv[1:]] or [Path(p) for p in PLACES]
    old = library(folders)
    if not every:
        new = read(Path(argv[0]).resolve())
        s, twin = closest(new, old)
        print(f"{s:.2f}  {twin.name}  {twin.path}" if twin else "no skill shares 8-word runs with it")
        return int(s >= TWIN)
    found = [(score(a, b), a, b) for a, b in combinations(old, 2)
             if a.name != b.name and not kin(a.path, b.path)]      # one name twice is an installed copy
    found = sorted((f for f in found if f[0] >= TWIN), key=lambda f: -f[0])
    for s, a, b in found:
        print(f"{s:.2f}  {a.name}  ~  {b.name}\n      {a.path}\n      {b.path}")
    print(f"{len(found)} twin pairs among {len(old)} skills")
    return int(bool(found))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
