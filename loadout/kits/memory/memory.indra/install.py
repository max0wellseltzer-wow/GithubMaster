"""A memory file in indra's layers, loaded in parts: its core at every start, a detail section only when asked for.

    python <GithubMaster>/loadout/kits/memory/memory.indra/install.py <repo> [--load <file in the repo>]
    python install.py --selftest

Copies indra.py to <repo>/.claude/hooks/ (its docstring is the three commands, check, load and page, and every fault
`check` names). With --load it also adds one SessionStart hook that prints the named file's L0 and L1, and one line
saying how to page an L2 section by its id. Until now the indra form was a skill a session was asked to follow and
nothing held a file to it; a memory file was loaded whole or not at all.
--load is refused, before anything is written, when the file is missing or fails `check`: a memory that is loaded
at every start steers every session, so a broken one is not wired in.

nearest: memory.base (dated notes in folders, their newest shown at start); delta: one file in layers, its always-loaded
part separated by code from its details, and the form checked.
Cost every session: none without --load. With it, one hook run at start and the file's L0 and L1 in every
session's context (for `TESTS.md` of the first-whole-preset map: 3,270 of its 5,444 bytes, by `wc -c`, 2026-11-24).
The text is the same at every start until the file changes (cache.lint's question).
Quality floor, written before testing (card 018 of ticket 19): "every fact answerable from the whole file is
answerable after paging, on 20 questions."
Measured (the selftest): 20 of 20 planted facts, each in its own L2 section, come back by `page` and none is in
what `load` prints; 9 ways of breaking the form are each named. `check` on the real `TESTS.md`: the form holds.
NOT measured: the floor as worded (questions put to a session), and the card's kill test (do sessions page so
often that paging costs more than loading the file once); no bench row.
Safe to run again: the copy is replaced, the hook is not doubled.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

NAME = "indra.py"
HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/indra.py" load "$CLAUDE_PROJECT_DIR/{file}"'


def install(repo: Path, load: str = "") -> Path:
    repo = Path(repo).resolve()
    if load:
        target = repo / load
        if not target.is_file():
            raise SystemExit(f"REFUSED: {target} is not a file. Nothing was written.")
        faults, _notes = settings_merge.piece(HERE / NAME).check(target.read_text(encoding="utf-8-sig"))
        if faults:
            raise SystemExit(f"REFUSED: {load} fails the indra form ({len(faults)} faults, first: {faults[0]}). Nothing was written.")
    dest = settings_merge.place(HERE, repo, NAME)
    if load:
        settings_merge.merge(repo, {"SessionStart": [{"hooks": [{"type": "command", "command": HOOK.format(file=Path(load).as_posix())}]}]})
    return dest


GOOD = """# A project's memory

## L0 bindu
a film for Northlight, 52 min; lock Jan 15

## L1 sutra
[runtime] 52 min; was 90 until Sep 3 because Northlight requires a 52 min slot
[voice] no narration, interviews only; because the pilot audience trusted one voice
term: drift = scope creep
index: {index}

## L2 bhashya
{sections}"""


def selftest() -> int:
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    tool = install(repo)
    indra = settings_merge.piece(tool)
    ids = ("alpha bravo charlie delta echo foxtrot golf hotel india juliet kilo lima mike november oscar papa quebec romeo "
           "sierra tango").split()                                              # twenty ids, none one character from another
    facts = {name: f"planted fact {n}: the value is {n * 37 + 11}" for n, name in enumerate(ids)}
    good = GOOD.format(index=" ".join(ids), sections="\n".join(f"### [{name}]\n{fact}\nsecond line of {name}\n" for name, fact in facts.items()))
    memory = repo / "memory.md"
    memory.write_text(good, encoding="utf-8")
    faults, notes = indra.check(good)
    bad += [f"a sound file was faulted: {faults[:3]}"] * bool(faults)
    loaded = indra.load(good)
    bad += ["what `load` prints holds L2 text"] * any(fact in loaded for fact in facts.values())
    bad += ["what `load` prints lacks L0 or an L1 line"] * ("lock Jan 15" not in loaded or "[voice] no narration" not in loaded or "index:" not in loaded)
    book = indra.read(good)
    back = sum(facts[name] in "\n".join(book["L2"].get(name, [])) for name in ids)
    bad += [f"{back} of 20 planted facts came back by their id"] * (back != 20)

    broken = {
        "no L0": (good.replace("## L0 bindu\na film for Northlight, 52 min; lock Jan 15\n", ""), "no L0 layer"),
        "an L0 of two lines": (good.replace("lock Jan 15", "lock Jan 15\nand more"), "L0 is 2 lines"),
        "an id on two lines": (good.replace("[voice] no", "[runtime] 60 min\n[voice] no"), "stands on 2 L1 lines"),
        "an L1 line with no id": (good.replace("[voice] no narration", "no narration"), "has no [id]"),
        "ids one character apart": (good.replace("[voice]", "[runtimes]"), "one character apart"),
        "an index id with no section": (good.replace("index: ", "index: ghost "), "names ghost"),
        "a section the index lacks": (good + "\n### [orphan]\nnobody points here\n", "[orphan] is not in"),
        "a was-until with no because": (good.replace(" because Northlight requires a 52 min slot", ""), "with no `because`"),
        "a relative date": (good.replace("interviews only;", "interviews only from next week;"), "relative date"),
    }
    for what, (body, names) in broken.items():
        got = indra.check(body)[0]
        bad += [f"{what}: not named ({got[:2]})"] * (not any(names in fault for fault in got) or body == good)
    bad += ["a 41-line section drew no note"] * (not indra.check(good.replace("second line of " + ids[0], "\n".join(["more"] * 41)))[1])
    bad += ["`near` is wrong"] * (not indra.near("cost", "costs") or not indra.near("cast", "cost") or indra.near("cost", "cost")
                                   or indra.near("cost", "coasts") or indra.near("abcd", "abdc"))

    run = lambda *args: subprocess.run([sys.executable, "-S", "-B", str(tool), *args], capture_output=True, text=True, encoding="utf-8")  # noqa: E731
    paged = run("page", str(memory), ids[7])
    bad += [f"`page` did not print the section asked for: {paged.stdout[:80]!r}"] * (
        paged.returncode != 0 or facts[ids[7]] not in paged.stdout or facts[ids[8]] in paged.stdout)
    missing = run("page", str(memory), "nosuchid")
    bad += ["`page` of an id the file lacks did not say `not in memory`"] * (missing.returncode != 1 or "not in memory" not in missing.stdout)
    wrong = repo / "wrong.md"
    wrong.write_text(broken["an id on two lines"][0], encoding="utf-8")
    bad += ["`check` passed a broken file"] * (run("check", str(wrong)).returncode != 1)
    bad += ["`check` failed a sound file"] * (run("check", str(memory)).returncode != 0)
    bad += ["a misspelled command was accepted"] * (run("chekc", str(memory)).returncode != 2)

    for name in ("wrong.md", "nothing.md"):
        try:
            install(repo, name)
            bad.append(f"--load {name} was wired in")
        except SystemExit:
            pass
    bad += ["a refused --load still wrote the settings"] * (repo / ".claude" / "settings.json").exists()
    install(repo, "memory.md")
    install(repo, "memory.md")
    wired = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["SessionStart"]
    bad += [f"two installs left {sum(len(g['hooks']) for g in wired)} start hooks"] * (sum(len(g["hooks"]) for g in wired) != 1)
    command = wired[0]["hooks"][0]["command"].replace("python", f'"{sys.executable}"', 1).replace("$CLAUDE_PROJECT_DIR", repo.as_posix())
    starts = [subprocess.run(command, shell=True, capture_output=True, text=True, encoding="utf-8").stdout for _ in range(2)]
    bad += ["the start hook did not print L0 and L1"] * ("lock Jan 15" not in starts[0] or facts[ids[0]] in starts[0])
    bad += ["the start hook's text differs between two starts"] * (starts[0] != starts[1])
    bad += ["the start hook does not say how to page a section"] * (" page " not in starts[0])

    for item in bad:
        print("  " + item)
    print("MEMORY INDRA FAILED" if bad else f"MEMORY INDRA OK (20 of 20 planted facts paged by id, none loaded at start; {len(broken)} broken forms named)")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--load", default="", metavar="FILE", help="a memory file in the repo whose L0 and L1 every session start prints")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    print(f"memory.indra installed: {install(a.repo, a.load)}" + (f"; every start prints L0 and L1 of {a.load}" if a.load else ""))
