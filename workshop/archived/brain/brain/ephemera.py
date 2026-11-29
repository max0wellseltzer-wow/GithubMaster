"""Notes that know when to die. A note whose first lines carry `reads-left: N` is ephemeral: once sessions have opened it
N times (the count ideas/INDEX.md shows, from note_reads.json, which the PC's transcript scan refreshes), it is DUE, and
`--burn` moves it to _archive/ under a dated name and logs the burn in _archive/ephemera.tsv. Without `--burn` this only
reports: no brain script moves a file on its own (sleep.py moves nothing, snapshot.ps1 only copies, a compost is a
session's act), and the council of 2026-11-05 held that line, so the move is a session's act here too; the note's
author consented in advance by writing the reads-left line. `reads-left: 0` makes a canary: a note nobody should ever
open; an open is reported as a fault and the note stays, so the fault stays visible. Every other organ of the brain
grows it. This one forgets on purpose, and it forgets a note for being used up, not for being ignored: brain_2 in PR #84
sheds the least-read, this sheds the most-read once its job is done.

What the count can and cannot see (verified 2026-11-05 against index_notes.py, the keys of note_reads.json and git):
the counter was committed once, in 91c5926d on 2026-11-01 (session db02b806, which called its own figure "unopened by
path; reads through search are undercounted"), by a transcript scan that is not in the repo, and it has not been
refreshed since. Its keys are path strings cut from transcript text by an extension-anchored pattern, so an "open" is
any mention of the path in a session's transcript (a tool call, a printed result, a file write), a glob or folder read
("*.md", "ideas/*.md") is a key of its own and is never credited to the files it matched, and script reads (ask.py,
sleep.py, doubt.py) leave no transcript text, so they never count. Until a producer exists in the repo, this organ runs
against a counter someone refreshes by hand. It reports two numbers: opens, from a key equal to the path, and sweeps,
from wildcard keys that match it. A sweep is the indiscriminate reading a canary exists to catch, so it is a canary fault too; it does
not count toward an ephemeral note's reads-left, since nobody chose that note. The counts carry no dates, so a note born
after the counter's last commit is reported as such and never faulted: a sweep recorded before a file existed did not
read it (the first real run blamed the canary for two "*.md" sweeps older than the canary; this check came from that).
In a shallow clone git dates the counter at the clone's oldest commit, later than the truth; the conclusion holds either way.

Usage: python -I -B brain/ephemera.py [--burn] [--reads FILE.json] [--selftest]
Exit 1 when a canary has been opened or swept. With --burn it moves files and commits nothing: add the move by name.
"""
import datetime
import fnmatch
import json
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent
TTL = re.compile(r"^reads-left:\s*(\d+)\s*$", re.I | re.M)


def reads_of(reads, rel):
    """(opens, sweeps): opens from a key equal to the path (double slashes collapsed, a leading brain/ dropped, comma
    lists split), sweeps from keys holding a wildcard that matches the path."""
    rel = rel.replace("//", "/")
    opened = swept = 0
    for key, v in reads.items():
        for k in str(key).split(","):
            k = k.strip().replace("//", "/")
            if k.startswith("brain/"):
                k = k[6:]
            if k == rel:
                opened += v
            elif any(ch in k for ch in "*?[") and fnmatch.fnmatchcase(rel, k):
                swept += v
    return opened, swept


def git_time(root, rel, first=False):
    """Unix time of a file's first commit (first=True) or last commit, by git; None when git does not know the file."""
    try:
        args = ["git", "log", "--format=%ct"] + (["--diff-filter=A"] if first else ["-1"]) + ["--", rel]
        r = subprocess.run(args, cwd=root, capture_output=True, text=True, timeout=60)
        lines = [x for x in r.stdout.split() if x.isdigit()]
        return int(lines[-1] if first else lines[0]) if r.returncode == 0 and lines else None
    except (OSError, subprocess.SubprocessError):
        return None


def born(root, rel):
    """When the note was born: its first commit, or its mtime when git has not seen it."""
    t = git_time(root, rel, first=True)
    return t if t is not None else (root / rel).stat().st_mtime


def ephemerals(root):
    for p in sorted(root.rglob("*.md")):
        rel = p.relative_to(root).as_posix()
        if rel.startswith("_archive/") or rel.startswith("library/texts/"):
            continue
        head = "\n".join(p.read_text(encoding="utf8", errors="replace").splitlines()[:8])
        m = TTL.search(head)
        if m:
            yield p, rel, int(m.group(1))


def run(root, reads, burn=False, today=None, counted=None):
    """counted: unix time of the counter's last commit; a note born after it has no reads yet, whatever the keys say."""
    today = today or datetime.date.today().isoformat()
    faults, burned = 0, []
    for p, rel, ttl in ephemerals(root):
        n, swept = reads_of(reads, rel)
        if counted is not None and born(root, rel) > counted:
            when = datetime.datetime.fromtimestamp(counted).date()
            print(f"{'CANARY' if ttl == 0 else 'EPHEMERAL'}  {rel}: born after the last count ({when}); nothing can have read it yet")
            continue
        if ttl == 0:
            if n or swept:
                print(f"CANARY FAULT  {rel}: opened {n} times, swept {swept} times; something reads what nobody should")
                faults += 1
            else:
                print(f"CANARY        {rel}: silent, 0 opens and 0 sweeps as of the last count")
        elif n >= ttl:
            dest = root / "_archive" / f"{today}_ephemera_{p.name}"
            if burn:
                print(f"BURN          {rel}: {n}/{ttl} opens -> {dest.relative_to(root).as_posix()}")
            else:
                print(f"DUE           {rel}: {n}/{ttl} opens; run with --burn to move it to {dest.relative_to(root).as_posix()}")
            if burn:
                dest.parent.mkdir(exist_ok=True)
                p.replace(dest)
                log = root / "_archive" / "ephemera.tsv"
                line = f"{today}\t{rel}\t{n}\t{ttl}\t{dest.relative_to(root).as_posix()}\n"
                if not log.exists():
                    line = "date\tnote\topens\treads_left\tmoved_to\n" + line
                with log.open("a", encoding="utf8", newline="\n") as f:
                    f.write(line)
            burned.append(rel)
        else:
            print(f"EPHEMERAL     {rel}: {n}/{ttl} opens, {ttl - n} left" + (f" (swept {swept} times, not counted)" if swept else ""))
    return faults, burned


def selftest():
    fails = []
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        (root / "ideas").mkdir()
        (root / "ideas/a.md").write_text("# a\nreads-left: 2\nbody\n", encoding="utf8")
        (root / "ideas/b.md").write_text("# b\n\nreads-left: 3\n", encoding="utf8")
        (root / "_canary").mkdir()
        (root / "_canary/c.md").write_text("reads-left: 0\n", encoding="utf8")
        (root / "_canary/d.md").write_text("# d\n\nreads-left: 0\n", encoding="utf8")
        (root / "ideas/plain.md").write_text("# no ttl\n", encoding="utf8")
        reads = {"ideas/a.md": 1, "brain/ideas//a.md": 1, "ideas/b.md": 1, "ideas/*.md": 3, "_canary/c.md": 1, "*.md,tools/*.py": 2}
        if reads_of(reads, "ideas/b.md") != (1, 5) or reads_of(reads, "_canary/d.md") != (0, 2):
            fails.append(f"opens come from the exact key, sweeps from matching wildcards: {reads_of(reads, 'ideas/b.md')} {reads_of(reads, '_canary/d.md')}")
        faults, burned = run(root, reads, today="2026-01-01")
        if (faults, burned) != (2, ["ideas/a.md"]) or not (root / "ideas/a.md").exists() or (root / "_archive").exists():
            fails.append(f"without --burn the run reports DUE and the faults and moves nothing: {faults} {burned}")
        faults, burned = run(root, reads, burn=True, today="2026-01-01")
        if not (root / "_archive/2026-01-01_ephemera_a.md").exists() or (root / "ideas/a.md").exists():
            fails.append("a note opened as often as its reads-left moves to _archive under a dated name")
        if not (root / "ideas/b.md").exists() or "ideas/b.md" in burned:
            fails.append("a note with reads left stays; sweeps do not count toward reads-left")
        if not (root / "_canary/c.md").exists() or not (root / "_canary/d.md").exists() or faults != 2:
            fails.append("an opened canary and a swept canary are faults and are not moved")
        (root / "ideas/a.md").write_text("# a\nreads-left: 2\n", encoding="utf8")
        faults, burned = run(root, reads, burn=True, today="2026-01-02", counted=1)
        if (faults, burned) != (0, []) or not (root / "ideas/a.md").exists():
            fails.append(f"a note born after the counter's last commit has no reads, so no fault and no burn: {faults} {burned}")
        log = (root / "_archive/ephemera.tsv").read_text(encoding="utf8").splitlines()
        if len(log) != 2 or not log[1].startswith("2026-01-01\tideas/a.md\t2\t2\t"):
            fails.append(f"the burn is logged once, under a header: {log}")
    for f in fails:
        print("FAIL", f)
    print("selftest", "OK 7/7" if not fails else f"FAIL {7 - len(fails)}/7")
    return 1 if fails else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        sys.exit(selftest())
    reads_file = pathlib.Path(a[a.index("--reads") + 1]) if "--reads" in a else ROOT / "note_reads.json"
    reads = json.loads(reads_file.read_text(encoding="utf8")) if reads_file.exists() else {}
    counted = git_time(ROOT, reads_file.name) if reads_file.exists() else None
    if counted is None and reads_file.exists():
        counted = reads_file.stat().st_mtime
    faults, _ = run(ROOT, reads, burn="--burn" in a, counted=counted)
    sys.exit(1 if faults else 0)
