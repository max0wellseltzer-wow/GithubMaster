"""A check that a repo's skills stay small enough to be read whole, and name no tool of one program.

    python <GithubMaster>/loadout/kits/limit/skills/skills.cap/install.py <repo> [--check]
    python install.py --selftest

Copies skill_cap.py to <repo>/.claude/hooks/ (its docstring gives the cap, where the number comes from, and what is
only a note). With --check it also adds the command to the workspace's check list (config/checks.txt), so a skill
that grows past the cap fails the gate where one runs. Why: a skill's body enters the context whole each time it
is used and stays for the rest of the session; nothing here measured or bounded that.

nearest: skills.lang (copies the language skills into a repo); delta: this reads any repo's skills and says which
is over a byte budget. It changes no skill.
Cost every session: none. No hook, nothing read at start. With --check, one file read a skill when the gate runs.
Quality floor, written before testing (card 019 of ticket 19): "the eight language skills pass or are named."
Measured (cloud, 2026-11-24, on workshop/vaults/languages): 8 skills read; 7 under 8,192 bytes; `longrun` named,
its body 14,590 bytes, 6,398 over; none names a tool of one program. So the floor is met, and the card's kill
test ("no skill here is over the cap and none names a tool") did not fire. Not measured: what a session pays for
the 6,398 bytes, or saves when they move to a reference file; no bench row. Splitting `longrun` is not done
here: the language pages are copies of Max's own skills.
Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

NAME = "skill_cap.py"
CHECK = "python -S -B .claude/hooks/skill_cap.py"


def install(repo: Path, check: bool = False) -> Path:
    dest = settings_merge.place(HERE, repo, NAME)
    if check:
        settings_merge.check(dest.parents[2], [CHECK], "skills.cap")
    return dest


def selftest() -> int:
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    tool = install(repo)
    bad += ["the check was listed without --check"] * (repo / "config" / "checks.txt").exists()
    install(repo, check=True)
    install(repo, check=True)
    bad += ["a second install listed the check twice"] * ((repo / "config" / "checks.txt").read_text(encoding="utf-8").count(CHECK) != 1)
    cap = settings_merge.piece(tool)
    head = "---\nname: \"x\"\ndescription: \"" + "d" * 9000 + "\"\n---\n"            # a long header is not the body
    pages = {"small": head + "Open the file and read it.\n", "edge": head + "x" * 8192, "big": head + "x" * 8193,
             "tools": "Use the Read tool, then TodoWrite. In code: `the Bash tool` and\n```\nuse the Edit tool\n```\nA bash script is fine.\n"}
    for name, text in pages.items():
        (repo / ".claude" / "skills" / name).mkdir(parents=True)
        (repo / ".claude" / "skills" / name / "SKILL.md").write_text(text, encoding="utf-8")
    sizes = {name: cap.judge(repo / ".claude" / "skills" / name / "SKILL.md") for name in pages}
    bad += [f"body sizes: {[sizes[n][0] for n in ('small', 'edge', 'big')]}"] * ([sizes[n][0] for n in ("small", "edge", "big")] != [27, 8192, 8193])
    bad += [f"tool wordings found: {sizes['tools'][1]}"] * (sizes["tools"][1] != ["TodoWrite", "the Read tool"])
    bad += ["a tool name was found in a skill that has none"] * bool(sizes["small"][1])
    run = lambda *args: subprocess.run([sys.executable, "-S", "-B", str(tool), *args], capture_output=True, text=True, cwd=repo)  # noqa: E731
    whole = run()
    bad += [f"the repo's own skills: exit {whole.returncode}, {whole.stdout[-160:]!r}"] * (
        whole.returncode != 1 or "4 skills read, 1 over" not in whole.stdout or not whole.stdout.startswith("big: its body is 8,193 bytes, 1 over")
        or "note: tools: names a tool of one program: TodoWrite, the Read tool" not in whole.stdout)
    bad += ["a skill at the cap exactly was faulted"] * ("edge:" in whole.stdout)
    bad += ["--cap was not obeyed"] * (run("--cap", "9000").returncode != 0)
    vault = repo / "vault"
    vault.mkdir()
    for name in ("one.md", "VAULT.md"):
        (vault / name).write_text("x" * 9000, encoding="utf-8")
    pages_run = run(str(vault))
    bad += [f"a folder of pages: {pages_run.stdout!r}"] * (pages_run.returncode != 1 or "1 skills read, 1 over" not in pages_run.stdout)
    bad += ["a path that is not there was accepted"] * (run(str(repo / "none")).returncode != 2)
    bad += ["a missing path was not named"] * ("REFUSED: not there: " not in run(str(repo / "none")).stdout)
    bad += ["a path given as text was not read"] * (len(cap.skills([str(repo / ".claude" / "skills" / "small" / "SKILL.md")])) != 1)
    bad += ["a misspelled option was accepted"] * (run("--cpa", "1").returncode != 2)
    bad += ["a repo with no skills was faulted"] * (subprocess.run([sys.executable, "-S", "-B", str(install(Path(tempfile.mkdtemp())))],
                                                                  capture_output=True, text=True).returncode != 0)

    for item in bad:
        print("  " + item)
    print("SKILLS CAP FAILED" if bad else "SKILLS CAP OK (the cap at its boundary, a header not counted, tool names found outside code only)")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--check", action="store_true", help="also add the command to the workspace's check list")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    print(f"skills.cap installed: {install(a.repo, a.check)}" + (" (in the check list)" if a.check else ""))
