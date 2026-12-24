"""The memory a session loads at every start: which files, in what order, and a byte budget for each.

    python <GithubMaster>/loadout/kits/remember/memory/memory.tiers/install.py <repo> [--tier "<bytes> <path> [indra]" ...] [--check]
    python install.py --selftest

Installs memory.indra (the layered form and its loader), copies tiers.py to <repo>/.claude/hooks/ (its docstring is
the two commands and the list's form), makes <repo>/config/tiers.txt with any --tier lines, and adds one
SessionStart hook that prints the tiers in the list's order. The list is the owner's: sessions cannot edit it
(what loads at every start steers every session). With --check, `tiers.py check` joins the workspace's check list,
so a tier that outgrows its budget fails the gate where one runs.
Why: what is loaded at every start is paid for in every request of every session, so it should be a short list
somebody wrote down, with a size each part may not pass; and the parts that never change should come first, so a
change to a later one leaves the cache of everything before it readable.

nearest: memory.indra --load (one layered file at start); delta: several files in a stated order, each with a budget,
the list protected, and one check for all of them.
Cost every session: one hook run at start, and the tiers' bytes in every session's context: that is the budget
column of config/tiers.txt, which is the point of the file. No tokens beyond the tiers themselves but one header
line a tier.
Quality floor, written before testing (card 017 of ticket 19): "the loaded bytes are identical across two starts."
Measured (the selftest): two starts print the same bytes; the order is the list's; an indra tier loads L0 and L1
only; a tier over its budget fails `check` and is still loaded whole, with one line saying so. NOT measured: the
card's kill test (blind recall against the same memory loaded in one block), and any cache write saved; no bench row.
Safe to run again: a --tier line already in the list is not added twice; the hook is not doubled.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

NAME = "tiers.py"
LIST = "config/tiers.txt"
FORM = settings_merge.find_piece("memory.indra") / "install.py"
HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/tiers.py"'
CHECK = "python -S -B .claude/hooks/tiers.py check ."


def install(repo: Path, tier_lines: list | None = None, check: bool = False) -> Path:
    for line in tier_lines or []:
        words = line.split()
        if not (len(words) in (2, 3) and words[0].isdigit() and int(words[0]) > 0 and words[2:] in ([], ["indra"])):
            raise SystemExit(f"REFUSED: a tier is `<bytes> <path> [indra]`, not {line!r}. Nothing was written.")
    repo = settings_merge.repo_folder(repo).resolve()
    settings_merge.piece(FORM).install(repo)
    dest = settings_merge.place(HERE, repo, NAME)
    have = {line.split()[1] for line in ((repo / LIST).read_text(encoding="utf-8").splitlines() if (repo / LIST).is_file() else [])
            if len(line.split()) > 1 and not line.startswith("#")}
    settings_merge.append_lines(repo / LIST, [" ".join(line.split()) for line in tier_lines or [] if line.split()[1] not in have],
                                f"# <bytes> <path> [indra]: loaded at every start, in this order. {settings_merge.owner()} changes this file; sessions cannot.", repo=repo)
    settings_merge.append_lines(repo / "config" / "do-not-edit.txt", [LIST], repo=repo)
    settings_merge.merge(repo, {"SessionStart": [{"hooks": [{"type": "command", "command": HOOK + " start"}]}]},
                         [f"Edit({LIST})", f"Write({LIST})"])
    if check:
        settings_merge.check(repo, [CHECK], "memory.tiers")
    return dest


def whose_list(repo: Path, tool: Path) -> list:
    """With no repo named: the hook event's folder, then the project's, then where the tool is installed, or the folder it is run in."""
    import os
    import subprocess
    import tempfile
    bad, other = [], Path(tempfile.mkdtemp())
    for place, tiers in ((repo, "9 a.md\n9 b.md\n"), (other, "9 c.md\n")):
        (place / LIST).parent.mkdir(exist_ok=True)
        (place / LIST).write_text(tiers, encoding="utf-8")
    (repo / "sub").mkdir()
    bare = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}

    def said(where: Path, project: Path | None = None, event: str = "", tool: Path = tool) -> str:
        ran = subprocess.run([sys.executable, "-S", "-B", str(tool), "check"], input=event, cwd=where, capture_output=True, text=True,
                             encoding="utf-8", env={**bare, **({"CLAUDE_PROJECT_DIR": str(project)} if project else {})})
        return (ran.stdout.splitlines() or [ran.stderr[-200:]])[-1]

    event = lambda cwd: json.dumps({"cwd": str(cwd)})  # noqa: E731
    two, one = "memory tiers: 2 tiers, 2 faults", "memory tiers: 1 tiers, 1 faults"
    for what, wanted, got in (
            ("the installed tool, run from another folder, did not read its own repo", two, said(other)),
            ("the tool run from GithubMaster did not read the folder it was run in", two, said(repo, tool=HERE / NAME)),
            ("a session in a subfolder did not get the project's list", two, said(other, repo, event(repo / "sub"))),
            ("a session in a worktree with its own list got the project's", one, said(repo, repo, event(other))),
            ("a hook event that is not JSON lost the project's list", two, said(other, repo, "{"))):
        bad += [f"{what}: {got!r}"] * (got != wanted)
    waits = subprocess.Popen([sys.executable, "-S", "-B", str(tool), "check", str(repo)], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL)
    try:
        waits.wait(timeout=5)
    except subprocess.TimeoutExpired:
        bad.append("with a repo named, it waited for input that never came")
        waits.kill()
    waits.stdin.close()
    return bad


def selftest() -> int:
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    (repo / "memory").mkdir()
    (repo / "memory" / "rules.md").write_text("never edit off backup\n", encoding="utf-8")
    (repo / "memory" / "project.md").write_text("## L0 bindu\na film, 52 min\n\n## L1 sutra\n[runtime] 52 min; because the slot\nindex: acts\n\n"
                                                "## L2 bhashya\n### [acts]\nthe long detail nobody needs at start\n", encoding="utf-8")
    (repo / "memory" / "notes.md").write_text("x" * 500 + "\n", encoding="utf-8")
    lines = ["100 memory/rules.md", "400 memory/project.md indra", "200  memory/notes.md"]
    tool = install(repo, lines, check=True)
    install(repo, lines, check=True)
    listed = (repo / LIST).read_text(encoding="utf-8")
    bad += [f"two installs left {listed.count('memory/')} tier lines for three tiers"] * (listed.count("memory/") != 3)
    settings = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
    starts = settings["hooks"]["SessionStart"]
    bad += [f"two installs left {sum(len(g['hooks']) for g in starts)} start hooks"] * (sum(len(g["hooks"]) for g in starts) != 1)
    bad += ["the list is not protected from a session's edits"] * (f"Edit({LIST})" not in settings["permissions"]["deny"])
    bad += ["the check is listed twice or not at all"] * ((repo / "config" / "checks.txt").read_text(encoding="utf-8").count(CHECK) != 1)
    run = lambda *args: subprocess.run([sys.executable, "-S", "-B", str(tool), *args], capture_output=True, text=True, encoding="utf-8", cwd=repo)  # noqa: E731
    one, two = run("start", str(repo)).stdout, run("start", str(repo)).stdout
    bad += ["two starts printed different bytes"] * (one != two or not one)
    order = [one.find("never edit off backup"), one.find("[runtime] 52 min"), one.find("x" * 500)]
    bad += [f"the tiers are not in the list's order: {order}"] * (order != sorted(order) or -1 in order)
    bad += ["an indra tier loaded its L2"] * ("the long detail nobody needs" in one)
    bad += ["an indra tier does not say how to page a section"] * ("indra_check.py page memory/project.md <id>" not in one)
    bad += ["a tier over its budget was cut or not marked"] * ("x" * 500 not in one or "[memory tier memory/notes.md; OVER ITS BUDGET" not in one)
    bad += ["a tier inside its budget was marked over"] * ("memory/rules.md; OVER" in one or "OVER" in one.split("[memory tier memory/notes.md")[0])
    checked = run("check", str(repo))
    bad += [f"check: exit {checked.returncode}, {checked.stdout!r}"] * (
        checked.returncode != 1 or "memory/notes.md: 501 bytes loaded at every start, 301 over its budget of 200" not in checked.stdout
        or "3 tiers, 1 faults" not in checked.stdout)
    (repo / "memory" / "notes.md").write_text("short\n", encoding="utf-8")
    bad += ["check failed tiers that are inside their budgets"] * (run("check", str(repo)).returncode != 0)
    (repo / "memory" / "notes.md").write_bytes(b"caf\xe9 at noon\n")          # Notepad's ANSI: one such byte took every tier out of the start
    odd = run("start", str(repo)).stdout
    bad += [f"one byte that is not UTF-8 lost the tiers: {odd!r}"] * ("never edit off backup" not in odd or "at noon" not in odd)
    bad += ["check does not name the byte"] * ("memory/notes.md: byte 3 is not UTF-8" not in run("check", str(repo)).stdout)
    (repo / "memory" / "notes.md").write_text("short\n", encoding="utf-8")
    (repo / "memory" / "rules.md").unlink()
    gone = run("check", str(repo))
    bad += ["a missing tier passed the check"] * (gone.returncode != 1 or "memory/rules.md: the file is missing" not in gone.stdout)
    bad += ["a missing tier is not said at start"] * ("[memory tier memory/rules.md: the file is missing]" not in run("start", str(repo)).stdout)
    with (repo / LIST).open("a", encoding="utf-8") as handle:
        handle.write("lots memory/notes.md\n50 memory/notes.md\n")
    odd = run("check", str(repo)).stdout
    bad += [f"a malformed line and a tier listed twice were not named: {odd!r}"] * ("not `<bytes> <path> [indra]`: lots" not in odd or "twice" not in odd)
    for line in ("memory/rules.md", "0 memory/rules.md", "10 a b c", "10 memory/rules.md layered"):
        try:
            install(Path(tempfile.mkdtemp()), [line])
            bad.append(f"the tier line {line!r} was accepted")
        except SystemExit:
            pass
    bad += ["a misspelled command was accepted"] * (run("strat").returncode != 2)
    bad += whose_list(repo, tool)

    for item in bad:
        print("  " + item)
    print("MEMORY TIERS FAILED" if bad else "MEMORY TIERS OK (two starts the same bytes, the list's order, an indra tier without its L2, "
          "a tier over budget failed by check and still loaded whole)")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--tier", action="append", metavar='"BYTES PATH [indra]"', help="one tier; give it again for more, in load order")
    ap.add_argument("--check", action="store_true", help="also add `tiers.py check` to the workspace's check list")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    print(f"memory.tiers installed: {install(a.repo, a.tier, a.check)}")
