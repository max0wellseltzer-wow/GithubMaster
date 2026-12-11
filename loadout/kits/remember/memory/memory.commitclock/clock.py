"""Fact lines that carry the commit where they became true and the commit where they stopped.

    python clock.py stamp FILE            every line without `born` gets ` | born <HEAD>`
    python clock.py end FILE N [COMMIT]   line N (1-based) gets ` | ended <COMMIT or HEAD>`; a commit that does not exist is refused
    python clock.py check FILE            every born/ended commit exists, and ended is not before born
    python clock.py at FILE COMMIT        the facts true at COMMIT (born at or before it, not yet ended)
    python clock.py --selftest

A fact line is `text | born <sha> | ended <sha>` in a flat file; `#` lines and blank lines are left alone. Standard
library only; the repo is the one around FILE.
"""

import re
import subprocess
import sys
import tempfile
from pathlib import Path

CLOCK = re.compile(r" \| (born|ended) (\S+)")


def git(cwd: Path, *args: str) -> tuple:
    done = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    return done.returncode, done.stdout.strip()


def exists(cwd: Path, commit: str) -> bool:
    return git(cwd, "cat-file", "-e", commit + "^{commit}")[0] == 0


def before(cwd: Path, one: str, other: str) -> bool:
    """True when `one` is `other` or an ancestor of it."""
    return git(cwd, "merge-base", "--is-ancestor", one, other)[0] == 0


def facts(lines: list) -> list:
    return [(n, line, dict(CLOCK.findall(line))) for n, line in enumerate(lines, 1) if line.strip() and not line.startswith("#")]


def stamp(path: Path) -> int:
    head = git(path.parent, "rev-parse", "--short", "HEAD")[1]
    if not head:
        raise SystemExit("REFUSED: no commit to stamp with")
    lines, count = path.read_text(encoding="utf-8").splitlines(), 0
    for n, line, clock in facts(lines):
        if "born" not in clock:
            lines[n - 1], count = f"{line} | born {head}", count + 1
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return count


def end(path: Path, n: int, commit: str) -> str:
    lines = path.read_text(encoding="utf-8").splitlines()
    commit = commit or git(path.parent, "rev-parse", "--short", "HEAD")[1]
    if not exists(path.parent, commit):
        return f"REFUSED: {commit} is not a commit of this repo"
    if not 1 <= n <= len(lines) or "ended" in dict(CLOCK.findall(lines[n - 1])):
        return f"REFUSED: line {n} is not a fact that is still true"
    lines[n - 1] += f" | ended {commit}"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return f"line {n} ended at {commit}"


def check(path: Path) -> list:
    bad = []
    for n, line, clock in facts(path.read_text(encoding="utf-8").splitlines()):
        bad += [f"line {n}: {k} {c} is not a commit" for k, c in clock.items() if not exists(path.parent, c)]
        if "born" in clock and "ended" in clock and not bad and not before(path.parent, clock["born"], clock["ended"]):
            bad.append(f"line {n}: ended {clock['ended']} is before born {clock['born']}")
    return bad


def at(path: Path, commit: str) -> list:
    out = []
    for n, line, c in facts(path.read_text(encoding="utf-8").splitlines()):
        if "born" in c and before(path.parent, c["born"], commit) and not ("ended" in c and before(path.parent, c["ended"], commit)):
            out.append(CLOCK.sub("", line))
    return out


def selftest() -> int:
    import os
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")   # a throwaway repo takes no config of the machine
    top = Path(tempfile.mkdtemp(prefix="clock-"))
    for a in (("init", "-q"), ("config", "user.email", "t@t"), ("config", "user.name", "t"), ("config", "commit.gpgsign", "false")):
        git(top, *a)
    f = top / "facts.md"
    f.write_text("# facts\nport is 80\n", encoding="utf-8")
    git(top, "add", "."), git(top, "commit", "-q", "--no-verify", "-m", "one")
    first = git(top, "rev-parse", "--short", "HEAD")[1]
    bad = []
    stamp(f)
    bad += ["stamp did not add born"] * (f"port is 80 | born {first}" not in f.read_text(encoding="utf-8"))
    bad += ["stamp wrote twice"] * (stamp(f) != 0)
    with (top / "other").open("w") as o:
        o.write("x")
    git(top, "add", "."), git(top, "commit", "-q", "--no-verify", "-m", "two")
    bad += ["a made-up commit was accepted"] * (not end(f, 2, "deadbeefdead").startswith("REFUSED"))
    bad += ["end failed on a real commit"] * (end(f, 2, "").startswith("REFUSED"))
    bad += ["check failed a sound file"] * bool(check(f))
    bad += ["at first commit lost the fact"] * (at(f, first) != ["port is 80"])
    bad += ["at HEAD kept an ended fact"] * bool(at(f, "HEAD"))
    f.write_text("a | born nonesuch\n", encoding="utf-8")
    bad += ["check passed a missing commit"] * (not check(f))
    return report(bad)


def report(bad: list) -> int:
    for item in bad:
        print("  " + item)
    print("memory.commitclock FAILED" if bad else "memory.commitclock OK")
    return 1 if bad else 0


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if len(argv) < 2 or argv[0] not in ("stamp", "end", "check", "at"):
        print(__doc__)
        return 2
    path = Path(argv[1])
    if argv[0] == "stamp":
        print(f"stamped {stamp(path)} lines")
    elif argv[0] == "end":
        said = end(path, int(argv[2]), argv[3] if len(argv) > 3 else "")
        print(said)
        return 1 if said.startswith("REFUSED") else 0
    elif argv[0] == "check":
        errs = check(path)
        print("\n".join(errs) or "clock OK")
        return 1 if errs else 0
    else:
        print("\n".join(at(path, argv[2])))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
