"""pocketGHM.py: make the slim "pocket" GithubMaster from this one, and check it. For a session that only makes and applies
workflows, presets, stacks and pieces: no bench, no checkup, no gate, no archive, no apps. Reads this repo; writes only
the folder you name.

    python -B workshop/build/pocketGHM.py build <folder>    copy what the pocket keeps, drop the bench-bound skills, patch
                                                            the texts, write its README and CLAUDE.md. <folder> must be new or empty
    python -B workshop/build/pocketGHM.py check <folder>    every stack still plans, makeGHM runs, nothing names a dropped file
    python -B workshop/build/pocketGHM.py --selftest

Its own words, the only part edited by hand: `workshop/build/pocket/README.pocket.md` and `CLAUDE.pocket.md`.
Keep the pocket current: build into a clone of the pocket repo, check, commit, push. A patch whose text moved here
prints MISSED: fix the pair in PATCHES, do not ship that build. Why it exists: a 13k-file repo is too much for a session
that only makes things; the slim copy is 1k files, and a script (not a memory) keeps it the same as this one.
Cost to a session: 0 bytes at start, no hooks. Not measured.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
GM = HERE.parents[1]
DROP_DIRS = ("workshop/archived/", "workshop/lab/", "workshop/vaults/", "workshop/research/", "workshop/bench/",
             "apps/", "cloud-environment/", "graphify-out/", ".github/", ".devcontainer/", "config/", ".githooks/",
             ".claude/", "install/", ".claude-plugin/", "workshop/build/pocket/", "memory/", "handoffs/",
             "workshop/agents/")      # they are measured by the bench; a report that named its STACKS.md refused wake's commit (2026-12-31)
DROP_FILES = ("CONSTITUTION.md", "conftest.py", "pyproject.toml", ".mcp.json", ".graphifyignore", ".ignore",
              "CLAUDE.md", "README.md", "workshop/maps/DEEPER.md", "workshop/build/pocketGHM.py",
              "workshop/build/recipes/bench-arms.md", "workshop/build/recipes/bet-then-settle.md",
              "workshop/build/recipes/merge-master-in.md",       # merges this repo's generated bench pages
              "workshop/build/forge/cards/2026-12-02_all-work-pushed.md")
SKIP = "(pocket: no bench here; skip this step)"
RECIPES = "workshop/build/recipes/"
PATCHES = {   # file: [(old text, new text)]; every old text must be found
    RECIPES + "contest.md": [("Run rounds with the bench (recipe bench-arms.md).", "Run rounds (no bench in the pocket: compare by hand).")],
    RECIPES + "vary-a-preset.md": [("Bench both on the same sheet and model (recipe bench-arms.md).", "Compare both on the same task and model (no bench in the pocket).")],
    RECIPES + "wayfinder-map.md": [("bench arms, the result pre-registered first (recipe: bench-arms.md)", "compared arms, the result written down first")],
    RECIPES + "README.md": [("| prove something saves usage | `bench-arms.md` |\n", ""), ("| change a piece after a bench result, honestly | `bet-then-settle.md` |\n", ""),
                            ("| bring master into a branch whose pull request conflicts | `merge-master-in.md` |\n", "")],
    RECIPES + "fleet-sweep.md": [("(`recipes/merge-master-in.md`; skill `fleet/stale-branch-update`)", "(skill `fleet/stale-branch-update`)")],
    RECIPES + "find-before-build.md": [("4. Every stack and its proof: `workshop/bench/STACKS.md`. Every preset", "4. Every stack: `loadout/stacks/`. Every preset")],
    RECIPES + "reach-every-piece.md": [("4. A stack changed: `python -B workshop/bench/benchGHM.py --stacks`, then the gate.", "4. A stack changed: `python -B loadout/applyGHM.py <tmp folder> <stack> --plan` must still list its pieces.")],
    "loadout/stacks/README.md": [("Bench cost of each stack: `workshop/bench/STACKS.md`.", "Stack list: this folder. No bench numbers in the pocket.")],
    "workshop/build/README.md": [("| bench | the proof: pairs, stacks, and arms measured against bare | `workshop/bench/` |\n", ""), ("`workshop/maps/PIECES.md`, `workshop/bench/STACKS.md`,", "`workshop/maps/PIECES.md`,")],
    "workshop/maps/README.md": [("| `DEEPER.md` | the long README sections (doctor, clinic, proof, walls, sessions) | by hand |\n", ""),
                                ("`mapGHM.py`, in the background at a session's start; never committed", "copied from the whole GithubMaster; here it is as old as this copy")],
    "workshop/build/makeGHM.py": [("If install.py needs arguments, add them to ARGS in workshop/bench/benchGHM.py.", "(pocket: no bench; skip)"),
                                  ("  5. Measure it against bare (recipes/bench-arms.md):", "  5. (pocket: no bench; measure by hand against bare):"),
                                  ("recipes/bench-arms.md\n", "(pocket: no bench)\n"),
                                  ("recipes/bet-then-settle.md\n", "(pocket: no bench)\n"), ("(recipes/bench-arms.md).", "(compare by hand).")],
}

def tracked() -> list[str]:
    out = subprocess.run(["git", "-C", str(GM), "ls-files", "-z"], capture_output=True, text=True, encoding="utf-8")
    if out.returncode != 0:
        raise SystemExit("REFUSED: git ls-files failed: " + out.stderr.strip()[:120])
    return [n for n in out.stdout.split("\0") if n]


def dropped_skills(names: list[str]) -> set[str]:
    """A skill folder is dropped when a file in it names workshop/bench: its steps run the bench, which is not here."""
    out = set()
    for name in names:
        folder = name.rsplit("/", 1)[0] + "/"
        if name.startswith("loadout/skills/") and folder != "loadout/skills/" and (GM / name).stat().st_size < 1_000_000 \
                and "workshop/bench" in (GM / name).read_text(encoding="utf-8", errors="ignore"):
            out.add(folder)
    return out


def build(dest: Path) -> list[str]:
    if dest.exists() and any(dest.iterdir()):
        raise SystemExit(f"REFUSED: {dest} is not empty")
    names = tracked()
    gone = tuple(DROP_DIRS) + tuple(dropped_skills([n for n in names if (GM / n).is_file()]))
    kept = [n for n in names if (GM / n).is_file() and n not in DROP_FILES and not n.startswith(gone) and "/evals/" not in "/" + n and "/eval/" not in "/" + n]
    for name in kept:
        (dest / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(GM / name, dest / name)
    missed = []
    for name, pairs in PATCHES.items():
        path = dest / name
        if not path.is_file():
            missed.append(f"MISSED {name}: not in the pocket")
            continue
        text = path.read_text(encoding="utf-8")
        for old, new in pairs:
            if old in text:
                text = text.replace(old, new)
            else:
                missed.append(f"MISSED {name}: {old[:60]!r}")
        if name.endswith("makeGHM.py"):   # the numbered steps that run the bench or the checkup
            text = re.sub(r"python -B workshop/bench/\S+.*|\(checkup.*", SKIP, text)
        path.write_text(text, encoding="utf-8")
    for template, target in (("README.pocket.md", "README.md"), ("CLAUDE.pocket.md", "CLAUDE.md")):
        shutil.copy2(HERE / "pocket" / template, dest / target)
    return missed


def check(folder: Path) -> list[str]:
    bad = []
    stacks = sorted(p.stem for p in (folder / "loadout" / "stacks").glob("*.txt"))
    if not stacks:
        return [f"{folder} has no stacks: not a pocket"]
    with tempfile.TemporaryDirectory() as tmp:
        for stack in stacks:
            run = subprocess.run([sys.executable, "-B", str(folder / "loadout" / "applyGHM.py"), tmp, stack, "--plan"],
                                 capture_output=True, text=True, encoding="utf-8", timeout=120)
            if run.returncode != 0 or "PLAN ONLY" not in run.stdout:
                bad.append(f"stack {stack} does not plan: {(run.stdout + run.stderr).strip()[-120:]}")
    made = subprocess.run([sys.executable, "-B", str(folder / "workshop" / "build" / "makeGHM.py")], capture_output=True,
                          text=True, encoding="utf-8", timeout=60)
    bad += ["makeGHM.py does not run"] * (made.returncode != 0)
    for path in sorted(folder.rglob("*.md")) + [folder / "workshop" / "build" / "makeGHM.py"]:
        text = path.read_text(encoding="utf-8", errors="ignore")
        for word in ("DEEPER.md", "bench-arms.md", "bet-then-settle.md", "merge-master-in.md", "workshop/bench/STACKS.md"):
            if word in text and path.name != "PIECES.md":
                bad.append(f"{path.relative_to(folder).as_posix()} names {word}, which is not in the pocket")
    return bad


def selftest() -> int:
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp) / "pocket"
        missed = build(dest)
        bad += missed
        bad += ["bench is in the pocket"] * (dest / "workshop" / "bench").exists()
        bad += ["no README.md in the pocket"] * (not (dest / "README.md").is_file())
        bad += check(dest)
        bad += ["memory/ is in the pocket"] * (dest / "memory").exists()
        bad += ["check passed an empty folder"] * (not check(Path(tmp) / "empty"))
        try:
            build(dest)
            bad.append("a second build into a full folder was not refused")
        except SystemExit:
            pass
    print("POCKET OK" if not bad else "POCKET FAILED\n" + "\n".join(bad))
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if len(argv) == 2 and argv[0] == "build":
        missed = build(Path(argv[1]))
        print("\n".join(missed) or f"built {argv[1]}")
        return 1 if missed else 0
    if len(argv) == 2 and argv[0] == "check":
        bad = check(Path(argv[1]))
        print("\n".join(bad) or "pocket OK")
        return 1 if bad else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
