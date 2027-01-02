"""Closes a memory note that is no longer true, when a newer note about the same thing is proven: no model.

    python .claude/hooks/retire.py [repo]            the pairs: old note (its proof fails) -> newer note (its proof holds)
    python .claude/hooks/retire.py [repo] --write    and adds, per pair, a note that replaces the old one
    python retire.py --selftest                      proves it on a temp repo; exit 0 means it works

memory.base marks a note WRONG when its proof fails, but only a `--replaces` that someone writes closes it, and a
proof result stays in the clone that ran it: every other clone is still told the old fact. This finds the successor.
From graphiti (graphiti_core edge_operations.resolve_edge_contradictions, Apache-2.0): a newer fact closes the older
one and the old one is kept. Graphiti asks a model whether two facts contradict; here the proofs decide which is
true, and three plain marks decide whether they are about the same thing, all of them needed:
  1. both proofs name at least one same file of the repo (a script the proof runs does not count);
  2. the titles share two words or more, and more than half the words of the shorter title (numbers aside);
  3. where both proofs look for a `key = value` or `key: value`, they look for the same key.
A tie between two successors says nothing. Only a proof this clone has already run is run again (a proof that came
with a pull is a stranger's command), and before anything is written both are run once more. A proof that could not
run is not a proof of anything. Nothing is edited or deleted.

Cost every session: nothing; it runs when someone runs it. Measured on 28 written cases, 2027-01-01 (12 to choose the
rule, 16 run once after): 13 of 16 superseded notes closed and 0 of 12 others; "newer note closes older" closed 15
and 8 of the others; proofs alone close none. The cases were written with the rule in mind, not taken from history.
"""

from __future__ import annotations

import argparse
import contextlib
import importlib.util
import io
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROGRAM = re.compile(r"\b(?:python[\d.]*(?:\.exe)?|py|bash|sh|node)\"?(?:\s+-\S+)*\s+\"?[\w./\\-]+\"?")   # interpreter + script
KEY = re.compile(r"([A-Za-z_][\w.\-]*)[\"']?\s*[=:](?![\\/=])")
NOT_RUN = ("could not run", "command not found", "is not recognized", ": not found")


def load_memory():
    """memory.base's script: installed beside this one, or in GithubMaster's memory.base folder."""
    path = next(p for p in (HERE / "memory.py", HERE.parent / "memory.base" / "memory.py") if p.is_file())
    spec = importlib.util.spec_from_file_location("ghm_memory", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


memory = load_memory()


def about(note: dict) -> tuple[set, set, set]:
    """(the repo files its proof reads, the keys its proof looks for, the words of its title)."""
    asked = PROGRAM.sub(" ", note["proof"])
    files = {name for name in re.findall(r"[\w./-]+", asked) if (memory.ROOT / name).is_file()}
    words = {w for w in re.findall(r"[a-z]+", note["title"].lower()) if len(w) > 1 and w not in memory.STOP}
    return files, {key.lower() for key in KEY.findall(asked)}, words


def shared(old: dict, new: dict) -> int:
    """How many title words the two share when they pass all three marks, else 0."""
    (files_a, keys_a, words_a), (files_b, keys_b, words_b) = about(old), about(new)
    both = len(words_a & words_b)
    same = files_a & files_b and both >= 2 and 2 * both > min(len(words_a), len(words_b))
    return both if same and not (keys_a and keys_b and not keys_a & keys_b) else 0


def pairs() -> list[tuple[dict, dict]]:
    """(old, successor) for each live note whose proof failed here and one newer note, proven here, about the same."""
    rows = memory.kept(memory.PROOFS)
    judged = [(note, rows[note["path"]]) for note in memory.notes()
              if note["proof"] and not note["replaced"] and (rows.get(note["path"]) or {}).get("cmd") == note["proof"]]
    false = [note for note, row in judged if not row.get("ok") and not any(s in row.get("answer", "") for s in NOT_RUN)]
    true = [note for note, row in judged if row.get("ok")]
    out = []
    for old in false:
        found = sorted(((shared(old, new), new["path"], new) for new in true if new["date"] > old["date"]), reverse=True,
                       key=lambda hit: hit[:2])
        if found and found[0][0] and (len(found) == 1 or found[0][0] > found[1][0]):
            out.append((old, found[0][2]))
    return out


def write(old: dict, new: dict) -> bool:
    """Both proofs once more, then the note that replaces the old one. False when they no longer say the same."""
    if memory.run_proof(old["proof"])["ok"] or not memory.run_proof(new["proof"])["ok"]:
        return False
    note = argparse.Namespace(type=old["type"], title=f"retired: {old['title']}", by="memory.retire", source=[], stale_after="",
                              replaces=old["path"], ask="", proof="", half="", when="",
                              body=f"Its proof fails. What holds now: {new['title']} ({new['path']}).")
    return memory.add(note) == 0


def selftest() -> int:
    has = "import sys\nsys.exit(0 if sys.argv[2] in open(sys.argv[1]).read() else 1)\n"
    problems = []

    def case(files: dict, old: tuple, new: tuple) -> tuple[Path, list]:
        """A temp repo where `old` was true, then the files changed and `new` was written."""
        root = Path(tempfile.mkdtemp()).resolve()
        memory.ROOT = root
        (root / "config").mkdir()
        (root / memory.TYPES).write_text("facts = memory/facts\n", encoding="utf-8")
        (root / "has.py").write_text(has, encoding="utf-8")
        for stamp, (title, name, text) in (("2026-01-01", old), ("2026-02-01", new)):
            (root / name).write_text(files.get(name, "") if stamp > "2026-01-01" else text + "\n", encoding="utf-8")
            proof = f'"{sys.executable}" has.py {name} "{text}"'
            path = root / "memory" / "facts" / f"{stamp}_{len(title)}{stamp[5:7]}.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"---\ntype: facts\ndate: {stamp}\nproof: {proof}\n---\n# {title}\n", encoding="utf-8")
        (root / ".git").mkdir()
        (root / ".git" / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            memory.prove([], True, True)
        return root, pairs()

    flip = ({"app.toml": "port = 9090"}, ("The API listens on port 8080", "app.toml", "port = 8080"),
            ("The API listens on port 9090", "app.toml", "port = 9090"))
    root, got = case(*flip)
    if len(got) != 1:
        problems.append(f"a flipped fact with a proven successor was not paired: {len(got)}")
    else:
        with contextlib.redirect_stdout(io.StringIO()):
            done = write(*got[0])
        live = [note["title"] for note in memory.notes() if not note["replaced"]]
        if not done or "The API listens on port 8080" in live or len(live) != 2:
            problems.append(f"--write did not close the old note: {live}")
        if pairs():
            problems.append("a closed note was paired again")
    for why, files, old, new in (
            ("another setting of one file", {"app.toml": "upload_mb = 50\nretries = 3"},
             ("Max upload size is 10 MB", "app.toml", "upload_mb = 10"), ("Max upload retries is 3", "app.toml", "retries = 3")),
            ("a successor whose proof fails too", {"ci.yml": "python: 3.13"},
             ("CI tests run on Python 3.10", "ci.yml", "3.10"), ("CI tests run on Python 3.12", "ci.yml", "3.12")),
            ("proofs of different files", {"a.yml": "x", "b.yml": "team blue"},
             ("Release owner team is red", "a.yml", "red"), ("Release owner team is blue", "b.yml", "blue"))):
        if case(files, old, new)[1]:
            problems.append(f"paired: {why}")
    root, got = case(*flip)
    (root / "app.toml").write_text("port = 8080\n", encoding="utf-8")      # the world went back after the proofs ran
    if got and write(*got[0]):
        problems.append("a note was closed on a stale proof result")
    for item in problems:
        print("  " + item)
    print("memory.retire FAILED" if problems else "memory.retire OK")
    return 1 if problems else 0


def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    names = [a for a in argv if not a.startswith("-")]
    if names:
        memory.ROOT = Path(names[0]).resolve()
    found = pairs()
    for old, new in found:
        print(f"{old['path']} ({old['title']}) -> {new['path']} ({new['title']})")
        if "--write" in argv and not write(old, new):
            print("  not closed: the proofs no longer say so, or the note was refused")
    print(f"retire: {len(found)} notes have a proven successor" + ("" if found else " (run memory.py prove first)"))
    return 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else main(sys.argv[1:]))
