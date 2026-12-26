"""heardGHM.py: did each correction Max gave reach the code that should hold it, or is it still only words.

    python -B workshop/bench/heardGHM.py                 the report; exit 1 if the links are broken (not for `none`)
    python -B workshop/bench/heardGHM.py articles        CONSTITUTION.md: which articles live code holds, which only words
    python -B workshop/bench/heardGHM.py --selftest

CONSTITUTION article 16 promised this: "nothing yet checks that a correction Max gave reached the piece it corrects".
loadout/practices/README.md holds Max's own words and must not be reworded. loadout/practices/holders.txt is its
sidecar: one line per row, by the row's About cell, naming the file and name that hold it (strength as the
constitution: refused, built, checked, told) or `none`: words only. This reads both and says:
- BROKEN: a row with no line, a line for no row, a holder whose file is gone or no longer defines its name
  (checkupGHM.defines, the constitution's own test: one way to ask), or a strength that is not one of the four.
  Exit 1, so a gate that runs it stops a renamed holder.
- WORDS ONLY: the rows held by `none`, listed. A count, not a failure: making it zero by writing holders no code
  backs would move the number and not the thing (order 99). The links are a session's reading and say so
  (UNREAD BY MAX), until Max confirms them.
Coverage is printed: rows read, held, words only, broken. It does not judge whether a holder is enough for its row:
that is the reader's, and only as good as the link someone wrote. Cost to a session: nothing; on command; writes
nothing. Standard library only.

`articles` asks the same of CONSTITUTION.md. The checkup's `constitution` check proves each holder's file defines its
name; it does not prove the name does anything. This reads each holder as LIVE (a refusing hook that settings or a
preset in use wires; a built name something uses; a check that is used and that a gate, proof or hook runs), ON
DEMAND (a check used but run only by hand) or WORDS (told, promised, a hook nothing wires, a name nobody calls), and
lists the articles held only by words, then those held only on demand. Exit 0: a reading, not a gate.
"""

from __future__ import annotations

import importlib.util
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
GM = HERE.parents[1]
STRENGTHS = ("refused", "built", "checked", "told")


def heard_defines(path: Path, name: str) -> bool:
    """checkupGHM.defines, loaded by path: the constitution's own test of a holder."""
    spec = importlib.util.spec_from_file_location("checkup_for_heard", HERE / "checkupGHM.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.defines(path, name)


def heard_rows(text: str) -> list:
    """About cells of README.md's rows: `| About | "words" | date |`, the header and the rule line left out."""
    out = []
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("| ") and len(cells) >= 3 and cells[0] != "About" and not set(cells[0]) <= {"-", " "}:
            out.append(cells[0])
    return out


def heard_links(text: str) -> list:
    """(about, strength, file, name) per line of holders.txt; `none` has no file or name."""
    out = []
    for line in text.splitlines():
        if line.strip() and not line.startswith("#"):
            cells = [c.strip() for c in line.split("|")]
            out.append((cells[0], *(cells[1:4] + [""] * 3)[:3]))
    return out


def heard_report(root: Path, defines=heard_defines) -> tuple:
    """(lines, broken count, counts) for the practices folder under root."""
    folder = root / "loadout/practices"
    rows = heard_rows((folder / "README.md").read_text(encoding="utf-8", errors="replace"))
    side = folder / "holders.txt"
    links = heard_links(side.read_text(encoding="utf-8", errors="replace")) if side.is_file() else []
    by = {}
    broken, words, held = [], [], 0
    for about, strength, file, name in links:
        broken += [f"holders.txt names the row {about!r} twice"] * (about in by)
        by[about] = (strength, file, name)
        if about not in rows:
            broken.append(f"holders.txt has a line for {about!r}, which is no row of README.md")
        if strength == "none":
            words += [about]
        elif strength not in STRENGTHS:
            broken.append(f"{about!r}: strength {strength!r} is not one of {', '.join(STRENGTHS)}, or none")
        elif not (root / file).is_file():
            broken.append(f"{about!r}: {file} is not there")
        elif not defines(root / file, name):
            broken.append(f"{about!r}: {file} no longer defines {name}")
        else:
            held += 1
    broken += [f"README.md row {about!r} has no line in holders.txt" for about in rows if about not in by]
    lines = [f"coverage: {len(rows)} rows read, {held} held, {len(words)} words only, {len(broken)} broken. "
             "Links are a session's reading (UNREAD BY MAX)."]
    lines += [f"BROKEN: {item}" for item in broken]
    lines += ["WORDS ONLY (nothing in the code holds it yet; a count, not a failure):"] + [f"  {about}" for about in words] * bool(words)
    return lines, len(broken), {"rows": len(rows), "held": held, "words": len(words)}


# ---- the constitution's articles: held by code, or only by words ---------------------------------------------------

SKIP_DIRS = {"archived", "graphify-out", "worktrees", ".git", "node_modules", "__pycache__"}


def heard_load(name: str):
    """A bench tool loaded by its path (checkupGHM: the constitution's own reader of articles)."""
    spec = importlib.util.spec_from_file_location(f"{name}_for_heard", HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def heard_used(root: Path, pairs: set) -> dict:
    """{(file, name): uses}: a Name, an attribute or a string equal to the name (a dispatch table), counted in the
    holder's own file and in every Python file that names its module (`evolveGHM` for workshop/bench/evolveGHM.py),
    outside archived/, generated and worktree folders. A def or class line is not a use; a common name (`judge`,
    `score`) in a file that never names the module is not counted, so another tool's `score` cannot hold this one."""
    import ast
    import os
    used = dict.fromkeys(pairs, 0)
    for folder, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for file in files:
            if not file.endswith(".py"):
                continue
            path = Path(folder) / file
            text = path.read_text(encoding="utf-8", errors="replace")
            here = path.relative_to(root).as_posix()
            mine = [(f, n) for f, n in pairs if (f == here or Path(f).stem in text) and n in text]
            if not mine:
                continue
            try:
                tree = ast.parse(text)
            except (SyntaxError, ValueError):
                continue
            seen: dict = {}
            for node in ast.walk(tree):
                got = (node.id if isinstance(node, ast.Name) else node.attr if isinstance(node, ast.Attribute)
                       else node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None)
                if got:
                    seen[got] = seen.get(got, 0) + 1
            for pair in mine:
                used[pair] += seen.get(pair[1], 0)
    return used


def heard_runners(root: Path) -> set:
    """Stems of the Python files something runs with no one asking: the commit gate (config/checks.txt; benchGHM
    --selftests: every piece, plugin hook and .claude hook with a `def selftest(`, and the bench tools its own list
    names), verifyGHM's proofs, git hooks, and every hook this repo's settings wire (doctorGHM --start among them)."""
    import re
    stems = lambda text: set(re.findall(r"([A-Za-z_][\w.]*?)(?:\.py)?\b", text))
    found = set()
    for page in [root / "config/checks.txt", root / "workshop/bench/verifyGHM.py", *sorted((root / ".githooks").glob("*")),
                 root / ".claude/settings.json"]:
        if page.is_file():
            found |= {Path(s).stem for s in re.findall(r"[\w./-]+\.py", page.read_text(encoding="utf-8", errors="replace"))}
    bench = root / "workshop/bench/benchGHM.py"
    if bench.is_file():
        source = bench.read_text(encoding="utf-8", errors="replace")
        part = source[source.find("def selftests_in"):]
        part = part[:part.find("\ndef ", 10)]
        found |= {s for s in stems(part) if s.endswith("GHM")}
    for top in ("loadout", "apps", ".claude/hooks"):
        for path in (root / top).rglob("*.py") if (root / top).is_dir() else []:
            if not SKIP_DIRS & set(path.parts) and "def selftest(" in path.read_text(encoding="utf-8", errors="replace"):
                found.add(path.stem)
    return found


def heard_wired(root: Path, file: str) -> tuple[str, str]:
    """(state, where) for a refusing hook file: LIVE when this repo's settings run it or a preset in presets/use (or the
    everywhere default) holds its piece; ON DEMAND when only a stack or an experiment preset does (it refuses only
    where someone installed that); WORDS when nothing wires it."""
    import json
    import re
    name, piece = Path(file).name, Path(file).parent.name
    for settings in (".claude/settings.json", ".claude/settings.local.json"):
        page = root / settings
        if page.is_file() and name in page.read_text(encoding="utf-8", errors="replace"):
            return "LIVE", "wired here (this repo's settings)"
    kits = str(Path(__file__).resolve().parents[2] / "loadout" / "kits")
    sys.path[:0] = [p for p in [kits] if p not in sys.path]
    import hookkit
    if any(name in row["command"] for row in hookkit.hooks_in_force(root)):   # a switchboard slot, a start-list line
        return "LIVE", "wired here (this repo's settings)"
    everywhere = root / "loadout/presets/everywhereGHM.py"
    default = re.search(r'^DEFAULT = "([^"]+)"', everywhere.read_text(encoding="utf-8"), re.M) if everywhere.is_file() else None
    used, tried = [], []
    for preset in sorted((root / "loadout/presets").rglob("*.json")):
        try:
            pieces = [str(p).split()[0] for p in json.loads(preset.read_text(encoding="utf-8")).get("pieces") or []]
        except (ValueError, AttributeError):
            continue
        if piece in pieces:
            live = preset.parent.name == "use" or (default and preset.stem == default.group(1))
            (used if live else tried).append(preset.stem)
    if used:
        return "LIVE", f"wired by presets in use or the default: {', '.join(used[:3])}{'...' * (len(used) > 3)}"
    stacks = [s.stem for s in sorted((root / "loadout/stacks").glob("*.txt"))
              if piece in {line.split()[0].rsplit("/", 1)[-1] for line in s.read_text(encoding="utf-8").splitlines()
                           if line.strip() and not line.startswith("#")}]
    if stacks or tried:
        return "ON DEMAND", (f"opt-in only: stacks {', '.join(stacks[:3])}" * bool(stacks) + "; " * bool(stacks and tried)
                             + f"experiment presets {', '.join(tried[:2])}" * bool(tried)) + "; no preset in use, not the default"
    return "WORDS", "no settings, preset or stack wires this hook"


def heard_articles(root: Path = GM, text: str | None = None) -> tuple[list, dict]:
    """(lines, counts) for CONSTITUTION.md: each holder read as LIVE or WORDS, and each article by its best holder.
    refused   heard_wired: LIVE in this repo's settings, a preset in use or the default; ON DEMAND in a stack only
    built     LIVE if its name is used beyond its own def, in its file or a file naming its module (heard_used)
    checked   LIVE if used and its file is run with no one asking (heard_runners); used but run only by hand is
              ON DEMAND: a check nobody runs holds the article only when someone remembers to. File-level: a gate
              that runs the file's --selftest counts, whichever part of the file it reaches
    told, promised   WORDS
    An article is WORDS ONLY when no holder is LIVE or ON DEMAND, ON DEMAND ONLY when none is LIVE."""
    checkup = heard_load("checkupGHM")
    found = checkup.articles((root / "CONSTITUTION.md").read_text(encoding="utf-8") if text is None else text)
    pairs = {(file, name) for _, holders in found for strength, file, name in holders if strength in ("built", "checked") and name}
    used, runners = heard_used(root, pairs), heard_runners(root)
    lines, by = [], {"live": [], "on demand": [], "words": []}
    for heading, holders in found:
        marks = []
        for strength, file, name in holders:
            if strength in ("told", "promised"):
                state, why = "WORDS", "a rule in text" if strength == "told" else "promised: nothing holds it yet"
            elif not (root / file).is_file() or not checkup.defines(root / file, name):
                state, why = "WORDS", f"{file} does not define {name} (the constitution check faults this)"
            elif strength == "refused":
                state, why = heard_wired(root, file)
            elif not used.get((file, name)):
                state, why = "WORDS", "defined, never called or named anywhere: code nobody runs"
            elif strength == "checked" and Path(file).stem not in runners:
                state, why = "ON DEMAND", "run only when someone runs it (no gate, proof or hook does)"
            else:
                state, why = "LIVE", f"used {used[(file, name)]} times" + (", its file run by the gate, a proof or a hook" if strength == "checked" else "")
            marks.append(state)
            lines.append(f"    {state:9} {strength:8} {file or '-'} {name or ''}: {why}")
        best = "live" if "LIVE" in marks else "on demand" if "ON DEMAND" in marks else "words"
        by[best].append(heading)
        lines.insert(len(lines) - len(holders), f"{best.upper():9} {heading}")
    head = [f"constitution: {len(found)} articles; {len(by['live'])} held by live code, {len(by['on demand'])} only by a "
            f"check run by hand, {len(by['words'])} only by words. Links read by a session (UNREAD BY MAX)."]
    tail = [f"HELD ONLY BY WORDS: {h}" for h in by["words"]] + [f"HELD ONLY ON DEMAND: {h}" for h in by["on demand"]]
    return head + lines + tail, {k: len(v) for k, v in by.items()}


def heard_articles_selftest() -> list[str]:
    """A made-up repo and constitution: a wired hook, an unwired one, one in a stack only, a used built name, a dead
    one (a `dead` used in a file that never names its module does not count), a check the gate runs, a check run by
    hand, and a told-only article; each must come out as built."""
    bad = []
    page = ("### 0. Wired.\n- refused `loadout/g/p.on/on.py` `reply`: x\n### 1. Unwired.\n- refused `loadout/g/p.off/off.py` `reply`: x\n"
            "### 2. Used.\n- built `b.py` `used`: x\n### 3. Dead.\n- built `b.py` `dead`: x\n"
            "### 4. Gated.\n- checked `gated.py` `look`: x\n### 5. By hand.\n- checked `hand.py` `look2`: x\n"
            "### 6. Told.\n- told `T.md` `words`: x\n- promised: y\n")
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        for path, text in {"loadout/g/p.on/on.py": "def reply():\n    pass\n", "loadout/g/p.off/off.py": "def reply():\n    pass\n",
                           "b.py": "def used():\n    pass\n\ndef dead():\n    pass\n\nused()\n",
                           "c.py": "import b\nb.used()\n", "gated.py": "def look():\n    pass\nlook()\n",
                           "hand.py": "def look2():\n    pass\nlook2()\n", "T.md": "the words\n",
                           "config/checks.txt": "python -B gated.py\n",
                           "loadout/presets/use/one.json": '{"pieces": ["p.on --x"]}', "CONSTITUTION.md": page,
                           "other.py": "def dead():\n    pass\ndead()\n"}.items():
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).write_text(text, encoding="utf-8")
        lines, n = heard_articles(root)
        text = "\n".join(lines)
        want = {"LIVE      0. Wired.": "wired by presets in use or the default: one", "WORDS     1. Unwired.": "no settings, preset or stack",
                "LIVE      2. Used.": "used 2 times", "WORDS     3. Dead.": "code nobody runs",
                "LIVE      4. Gated.": "run by the gate", "ON DEMAND 5. By hand.": "run only when someone runs it",
                "WORDS     6. Told.": "promised: nothing holds it yet"}
        bad += [f"missing {k!r} or {v!r}" for k, v in want.items() if k not in text or v not in text]
        bad += [f"counts {n}"] * (n != {"live": 3, "on demand": 1, "words": 3})
        bad += ["words list"] * ("HELD ONLY BY WORDS: 3. Dead." not in text or "HELD ONLY ON DEMAND: 5. By hand." not in text)
        (root / "loadout/stacks").mkdir(parents=True)
        (root / "loadout/stacks/s.txt").write_text("# s\ng/p.off\n", encoding="utf-8")
        bad += ["a hook in a stack only is not on demand"] * ("opt-in only: stacks s" not in "\n".join(heard_articles(root)[0]))
        (root / ".claude").mkdir()
        (root / ".claude/settings.json").write_text('{"hooks": {"Stop": [{"hooks": [{"command": "python off.py"}]}]}}', encoding="utf-8")
        bad += ["a hook in this repo's settings is not wired here"] * ("wired here" not in "\n".join(heard_articles(root)[0]))
    return bad


def heard_selftest() -> int:
    """A made-up practices folder: three rows, one held by a real holder, one `none`, one with no line; then the
    faults planted one at a time (a holder that is gone, a name no longer defined, a line for no row, a bad
    strength, a doubled line); each must be BROKEN, `none` must not be, and counts must equal what was built."""
    readme = ('| About | Max\'s words | Date |\n|---|---|---|\n| A | "a" | 2026-01-01 |\n| B | "b" | 2026-01-02 |\n'
              '| C | "c" | 2026-01-03 |\n')
    bad = []

    def run(side: str, extra: dict | None = None):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "loadout/practices").mkdir(parents=True)
            (root / "loadout/practices/README.md").write_text(readme, encoding="utf-8")
            (root / "loadout/practices/holders.txt").write_text(side, encoding="utf-8")
            (root / "h.py").write_text("def holds():\n    pass\n", encoding="utf-8")
            return heard_report(root, heard_defines)
    good = "# c\nA | built | h.py | holds\nB | none\n"
    lines, broken, n = run(good)
    bad += [f"a good set was not as built: {broken} {n}"] * (n != {"rows": 3, "held": 1, "words": 1} or broken != 1)
    bad += ["row C unmapped not found"] * ("README.md row 'C' has no line in holders.txt" not in "\n".join(lines))
    lines, broken, n = run(good + "C | none\n")
    bad += [f"none counted broken: {broken}"] * (broken != 0)
    bad += ["words only not listed"] * ("  B" not in lines or "  C" not in lines)
    for what, side in {"gone file": "A | built | gone.py | holds\nB | none\nC | none\n",
                       "undefined name": "A | built | h.py | nothere\nB | none\nC | none\n",
                       "line for no row": good + "C | none\nZ | none\n", "bad strength": "A | strong | h.py | holds\nB | none\nC | none\n",
                       "doubled": good + "C | none\nB | none\n"}.items():
        bad += [f"{what} not broken"] * (run(side)[1] == 0)
    bad += heard_articles_selftest()
    print("HEARDGHM selftest:", "OK" if not bad else "FAILED: " + "; ".join(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] in (["--help"], ["-h"]):
        sys.exit(print(__doc__))
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(heard_selftest())
    if sys.argv[1:2] == ["articles"]:
        print("\n".join(heard_articles()[0]))
        sys.exit(0)
    out, count, _ = heard_report(GM)
    print("\n".join(out))
    sys.exit(1 if count else 0)
