"""Says why a file exists: the commit that created it, the latest commits that changed it, and how many there are.

    python -S -B .claude/hooks/guide_why.py <file> [repo]
    python guide_why.py --selftest

Reads git only. Under 15 lines: who made the file, when, and what the commit said (subject and the body's first 3
lines), then the 5 latest subjects that touched it (renames followed) and the total.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]   # installed, then in GithubMaster
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

CUT, END = "\x1e", "\x1d"


def why(top: Path, name: str) -> str:
    log = kit.git(top, "log", "--follow", "--format=%h" + CUT + "%as" + CUT + "%an" + CUT + "%s" + CUT + "%b" + END, "--", name)
    commits = [c.strip("\n") for c in log.split(END) if c.strip()]
    if not commits:
        return f"{name}: no commit touches it (not tracked, or the path is wrong)."
    sha, day, who, subject, body = (commits[-1].split(CUT) + [""] * 5)[:5]
    lines = [f"{name} was created in {sha.strip()} on {day} by {who}: {subject}"]
    lines += ["    " + b.strip() for b in body.strip().splitlines()[:3] if b.strip()]
    lines += ["Latest changes:"] + ["  " + c.split(CUT)[0].strip() + " " + c.split(CUT)[3] for c in commits[:5]]
    lines += [f"{len(commits)} commit(s) in total."]
    return "\n".join(lines)


def selftest() -> int:
    top = kit.sandbox()
    (top / "a.txt").write_text("1\n", encoding="utf-8")
    kit.git(top, "add", "a.txt")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "add a", "-m", "why one\nwhy two\nwhy three\nwhy four")
    for n in range(6):
        (top / "a.txt").write_text(f"{n + 2}\n", encoding="utf-8")
        kit.git(top, "commit", "-q", "--no-verify", "-am", f"edit {n}")
    out = why(top, "a.txt")
    bad = ["creator missing"] * ("add a" not in out or "by t" not in out)
    bad += ["body lines wrong"] * ("why three" not in out or "why four" in out)
    bad += ["not 5 latest"] * (out.count("edit ") != 5 or "edit 5" not in out or "edit 0" in out)
    bad += ["count wrong"] * ("7 commit(s)" not in out)
    bad += ["too long"] * (len(out.splitlines()) >= 15)
    bad += ["silent on unknown file"] * ("no commit" not in why(top, "nope.txt"))
    first = kit.git(top, "log", "--reverse", "--format=%h", "--", "a.txt").split()[0]
    newest = kit.git(top, "log", "-1", "--format=%h", "--", "a.txt").strip()
    bad += ["the creating commit is not the first one"] * (not out.startswith(f"a.txt was created in {first} on "))
    bad += ["the latest-changes lines do not start with the commit"] * (f"  {newest} edit 5" not in out.splitlines())
    bad += ["body lines not indented four"] * ("    why one" not in out.splitlines())
    import subprocess
    me = [sys.executable, "-S", "-B", str(Path(__file__).resolve())]
    cli = subprocess.run([*me, "a.txt", str(top)], capture_output=True, text=True, timeout=60)
    bad += [f"cli: {cli.returncode} {cli.stdout[:80]!r}"] * (cli.returncode != 0 or "7 commit(s) in total." not in cli.stdout)
    usage = subprocess.run(me, capture_output=True, text=True, timeout=60)
    bad += ["no file: not a usage line"] * (usage.returncode == 0 or "usage: guide_why.py" not in usage.stderr + usage.stdout)
    home = HERE / "install.py"       # in GithubMaster: the installer copies the tool and hookkit
    if home.is_file():
        import subprocess, tempfile
        repo = Path(tempfile.mkdtemp())
        subprocess.run([sys.executable, "-B", str(home), str(repo)], capture_output=True, timeout=60)
        bad += [f"install did not place {n}" for n in ("guide_why.py", "hookkit.py") if not (repo / ".claude" / "hooks" / n).is_file()]
    return kit.report("GUIDE WHY", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) < 2:
        sys.exit("usage: guide_why.py <file> [repo]")
    top = kit.root({"cwd": sys.argv[2] if len(sys.argv) > 2 else "."})
    print(why(top, sys.argv[1]))
