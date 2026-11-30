"""The brain's will. A living thing that can die should say what it wants done. If no commit has touched brain/ for
60 days the switch has tripped, and this prints the testament (ideas/2026-11-05_testament.md): what to keep, what may
go, whom to tell. It reads only and deletes nothing; the testament proposes, Max disposes.

Usage: python -I -B brain/testament.py [--days N] [--as-of YYYY-MM-DD] [--selftest]
Exit 0 alive, 3 tripped.
"""
import datetime
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent
WILL = ROOT / "ideas" / "2026-11-05_testament.md"
SWITCH = 60
UTC = datetime.timezone.utc


def git(repo, *args):
    try:
        r = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, encoding="utf8", errors="replace", timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def last_commit(repo):
    out = git(repo, "log", "-1", "--format=%ct%x09%h%x09%s", "--", ROOT.name)
    if not out:
        return None
    ts, sha, subject = out.split("\t", 2)
    return datetime.datetime.fromtimestamp(int(ts), UTC), sha, subject


def status(as_of=None, days=SWITCH):
    repo = ROOT.parent
    last = last_commit(repo)
    now = as_of or datetime.datetime.now(UTC)
    if last is None:
        return 3, "no commit touching brain/ is visible; treat the switch as tripped until a full clone says otherwise"
    when, sha, subject = last
    age = (now - when).days
    note = " (shallow clone: older commits are hidden, so this age is exact only for the newest commit)" if git(repo, "rev-parse", "--is-shallow-repository") == "true" else ""
    if age >= days:
        return 3, f"THE SWITCH HAS TRIPPED: {age} days since the last brain commit ({sha} {when.date()}: {subject[:70]}){note}"
    return 0, f"alive: last brain commit {age} days ago ({sha} {when.date()}: {subject[:70]}); the switch trips at {days} days{note}"


def selftest():
    fails = []
    rc, msg = status()
    if last_commit(ROOT.parent) is not None and rc != 0:
        fails.append("with a recent commit the brain is alive: " + msg)
    rc, msg = status(as_of=datetime.datetime.now(UTC) + datetime.timedelta(days=400))
    if rc != 3 or "TRIPPED" not in msg:
        fails.append("400 days of silence trips the switch: " + msg)
    rc, msg = status(days=0)
    if rc != 3:
        fails.append("a switch set to 0 days trips at once: " + msg)
    if not WILL.exists() or "KEEP" not in WILL.read_text(encoding="utf8"):
        fails.append("the testament exists and names what to KEEP")
    for f in fails:
        print("FAIL", f)
    print("selftest", "OK 4/4" if not fails else f"FAIL {4 - len(fails)}/4")
    return 1 if fails else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        sys.exit(selftest())
    days = int(a[a.index("--days") + 1]) if "--days" in a else SWITCH
    as_of = datetime.datetime.fromisoformat(a[a.index("--as-of") + 1]).replace(tzinfo=UTC) if "--as-of" in a else None
    rc, msg = status(as_of, days)
    print(msg)
    if rc == 3 and WILL.exists():
        print()
        print(WILL.read_text(encoding="utf8"))
    sys.exit(rc)
