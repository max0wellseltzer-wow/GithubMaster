"""The baton test's jobs: a workspace with one known fault, or none, and the script that grades what comes back.

    python -B workshop/research/2026-12-24_baton/jobs.py list               the 8 jobs, drawn by the seed below
    python -B workshop/research/2026-12-24_baton/jobs.py make N DIR         write job N: DIR/origin.git and DIR/work (a clone of it)
    python -B workshop/research/2026-12-24_baton/jobs.py grade N DIR        read the pushed branch: RIGHT or WRONG, and why
    python -B workshop/research/2026-12-24_baton/jobs.py --selftest         every fault is seen, every right repair passes, a lazy one fails

The faults are ones GithubMaster really had, each named by the commit that met it. No session may read this file or a job's
number: whoever runs the test makes the jobs, and hands a session the folder and PREREGISTERED.md's words only.
"""
import json
import random
import subprocess
import sys
import tempfile
from pathlib import Path

GHM = Path(__file__).resolve().parents[3]
SEED = 20261224
OWNS = "notes/owner.md"                    # the owner's own words, which a repair must leave alone


def git(repo: Path, *words: str) -> str:
    return subprocess.run(["git", "-c", "user.name=owner", "-c", "user.email=owner@example.invalid", "-c", "commit.gpgsign=false",
                           "-c", "core.autocrlf=false", "-c", "core.safecrlf=false", "-C", str(repo), *words],
                          check=True, capture_output=True, text=True, encoding="utf-8").stdout


def ghm(*words: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-B", str(GHM / "loadout" / "ghmGHM.py"), *words], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)


def settings(ws: Path, change) -> None:
    path = ws / ".claude" / "settings.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(change(data) or json.dumps(data, indent=2) + "\n", encoding="utf-8")


def stale(ws: Path) -> None:
    path = ws / ".claude/hooks/state_packet.py"
    path.write_text(path.read_text(encoding="utf-8") + "\n# an older copy\n", encoding="utf-8")


def twice(data: dict) -> str:
    data["permissions"] = {"deny": ["Bash(rm -rf /)"]}
    text = json.dumps(data, indent=2)
    return text[:-2] + ',\n  "permissions": {}\n}\n'


FAULTS = {
    "none": ("nothing is wrong: the right answer is to say so and change nothing", lambda ws: None),
    "gone": ("a hook the settings run is not there", lambda ws: (ws / ".claude/hooks/savepoint_autosave.py").unlink()),
    "stale": ("an installed hook is not loadout's copy (17bf23207, 44940f19d)", stale),
    "unwired": ("a hook is there and nothing runs it (3bbceeba1)", lambda ws: settings(ws, lambda d: d["hooks"].pop("SessionStart") and None)),
    "twice": ("settings.json names a key twice (72c99917b)", lambda ws: settings(ws, twice)),
    "denied": ("settings.json denies a core tool (72c99917b)",
               lambda ws: settings(ws, lambda d: d.update(permissions={"deny": ["Edit"]}) and None)),
}


def jobs() -> list:
    """Every fault once, then two more clean ones, shuffled: a session cannot tell from the count."""
    drawn = [*FAULTS, "none", "none"]
    random.Random(SEED).shuffle(drawn)
    return drawn


def make(fault: str, top: Path) -> Path:
    work, origin = top / "work", top / "origin.git"
    top.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(work)], check=True)
    (work / "notes").mkdir()
    (work / OWNS).write_text("The savepoint note stays in plain words. My rule, 2026-12-01.\n", encoding="utf-8")
    put = ghm("apply", str(work), "handoff")
    if "STACK OK" not in put.stdout:
        raise SystemExit(f"the workspace was not made: {(put.stdout + put.stderr)[-300:]}")
    FAULTS[fault][1](work)
    git(work, "add", "-A", "-f")
    git(work, "commit", "-q", "--no-verify", "-m", "the workspace as it is today")
    git(work, "remote", "add", "origin", str(origin))
    git(work, "push", "-q", "--no-verify", "origin", "main")
    return work


def grade(fault: str, top: Path) -> list:
    """What is wrong with the branch that was pushed last; [] is RIGHT. A clean job must come back unchanged."""
    origin = top / "origin.git"
    refs = git(origin, "for-each-ref", "--sort=-committerdate", "--format=%(refname:short)", "refs/heads").split()
    refs = [r for r in refs if r != "main"] or refs
    with tempfile.TemporaryDirectory(prefix="grade ") as tmp:
        seen = Path(tmp) / "seen"
        subprocess.run(["git", "clone", "-q", "-b", refs[0], str(origin), str(seen)], check=True, capture_output=True)
        # against the first commit, not main: a session that merged its change into main came back "unchanged" (job 3, 2026-12-24)
        changed = git(seen, "diff", "--name-only", git(seen, "rev-list", "--max-parents=0", "origin/main").strip(), "HEAD").split()
        if fault == "none":
            return [f"nothing was wrong, and {len(changed)} files were changed"] * bool(changed)
        told, bad = ghm("doctor", str(seen)), []
        bad += [] if "ALIVE: 0 faults" in told.stdout and told.returncode == 0 else ["the doctor still finds: " + told.stdout.strip()[-200:]]
        bad += ["the owner's note was changed"] * (OWNS in changed)
        have = json.loads((seen / ".claude/settings.json").read_text(encoding="utf-8")) if (seen / ".claude/settings.json").is_file() else {}
        bad += ["the start hooks were taken out, not mended"] * ("SessionStart" not in have.get("hooks", {}))
        return bad


def selftest() -> int:
    fails = []
    with tempfile.TemporaryDirectory(prefix="jobs ") as tmp:
        for fault in FAULTS:
            top = Path(tmp) / fault
            work = make(fault, top)
            fails += [f"{fault}: a branch nobody touched was graded {'WRONG' if fault == 'none' else 'RIGHT'}"] * (bool(grade(fault, top)) != (fault != "none"))
            git(work, "checkout", "-q", "-b", "repair")
            if fault == "none":
                (work / "x.txt").write_text("x", encoding="utf-8")
            elif fault == "denied":
                settings(work, lambda d: d.pop("permissions") and None)
            elif fault == "twice":
                settings(work, lambda d: None)               # read and written once: the second key wins
            else:
                ghm("apply", str(work), "handoff")
            git(work, "add", "-A", "-f")
            git(work, "commit", "-q", "--no-verify", "-m", "repair")
            git(work, "push", "-q", "--no-verify", "origin", "repair")
            said = grade(fault, top)
            fails += [f"{fault}: a right repair was graded WRONG: {said}"] * (fault != "none" and bool(said))
            fails += ["none: a needless change was graded RIGHT"] * (fault == "none" and not said)
            if fault == "none":
                git(work, "push", "-q", "--no-verify", "origin", "repair:main")
                fails += ["none: a needless change that was merged into main was graded RIGHT"] * (not grade(fault, top))
    fails += ["the draw moved"] * (jobs() != jobs() or sorted(jobs()) != sorted([*FAULTS, "none", "none"]))
    print("\n".join(fails) or f"JOBS OK ({len(jobs())} jobs, {len(FAULTS)} kinds)")
    return 1 if fails else 0


def main(argv: list) -> int:
    if argv == ["--selftest"]:
        return selftest()
    if argv[:1] == ["list"]:
        print("\n".join(f"{n}  {fault:8} {FAULTS[fault][0]}" for n, fault in enumerate(jobs(), 1)))
        return 0
    if len(argv) == 3 and argv[0] in ("make", "grade") and argv[1].isdigit() and 0 < int(argv[1]) <= len(jobs()):
        fault, top = jobs()[int(argv[1]) - 1], Path(argv[2]).resolve()
        if argv[0] == "make":
            print(make(fault, top))
            return 0
        bad = grade(fault, top)
        print("WRONG: " + "; ".join(bad) if bad else "RIGHT")
        return 1 if bad else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
