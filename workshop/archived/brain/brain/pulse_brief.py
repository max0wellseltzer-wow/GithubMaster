"""The SessionStart hook: same lines as pulse.ps1 -Brief, without starting PowerShell (about 1 s, far more when memory is short).
Reads only. A change to what -Brief prints goes in both files."""
import datetime
import os
import re
import subprocess
import sys
from pathlib import Path

BRAIN = Path(__file__).resolve().parent
HOME = Path(os.environ.get("USERPROFILE") or Path.home())   # USERPROFILE exists only on Windows; elsewhere the home folder
NOW = datetime.datetime.now().timestamp()
# Commits the nightly makes by itself carry no news for CONTEXT.md. They are recognised by WHAT they change, never by
# their message (review, 2026-11-07: a reworded subject would have broken it silently): a commit is news unless every
# file it changed is a record file (the versions registry, or an append-only chain).
RECORD = re.compile(r"(?:^|/)(?:VERSIONS\.(?:json|md)|[^/]+\.chain\.jsonl)$")


def newest_work(brain=BRAIN, limit=500):
    """YYYY-MM-DD of the newest commit on HEAD's first-parent line that changed a file other than a record file
    (a merge is read as its diff against its first parent); None when git cannot say or there is none."""
    cmd = ["git", "-C", str(brain), "log", f"-{limit}", "--first-parent", "-m", "--name-only", "--format=%x00%cs", "HEAD"]
    try:
        done = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
    except (OSError, subprocess.SubprocessError):
        return None
    if done.returncode:
        return None
    for block in done.stdout.split("\x00")[1:]:
        lines = [x.strip() for x in block.splitlines() if x.strip()]
        if lines and any(not RECORD.search(f) for f in lines[1:]):
            return lines[0]
    return None


def context_line(brain=BRAIN):
    """CONTEXT STALE when CONTEXT.md's newest dated line is a day or more behind the newest commit on HEAD that a session
    or Max made. Brain-uses 2026-11-06: CONTEXT.md ended on 11-02 while Wave 1, D203-D206 and the new limits had landed,
    and nothing said so. None when it is current, or when git cannot say (a brain copy outside the repo)."""
    try:
        text = (brain / "CONTEXT.md").read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return "CONTEXT    MISSING: brain/CONTEXT.md is what is true now and next"
    dates = []
    for d in re.findall(r"(?m)^- (\d{4}-\d{2}-\d{2})\b", text):
        try:
            dates.append(datetime.date.fromisoformat(d))
        except ValueError:
            pass
    if not dates:
        return "CONTEXT    NO DATED LINE: brain/CONTEXT.md lines start '- YYYY-MM-DD'"
    try:
        work = datetime.date.fromisoformat(newest_work(brain) or "")
    except ValueError:
        return None
    behind = (work - max(dates)).days
    if behind < 1:
        return None
    return (f"CONTEXT    STALE: its newest line is {max(dates)}, HEAD has work from {work} ({behind} d behind); "
            "add what is true now to brain/CONTEXT.md")


def main():
    out = []
    live, copy = HOME / ".claude" / "CLAUDE.md", BRAIN / "_me" / "global-CLAUDE.md"
    if not live.exists():
        out.append("GENOME     MISSING live file")
    elif not copy.exists():
        out.append("GENOME     NO BACKUP: run snapshot.ps1")
    elif live.read_bytes() != copy.read_bytes():
        out.append("GENOME     DRIFTED: run snapshot.ps1")
    stale = context_line(BRAIN)
    if stale:
        out.append(stale)

    ideas = [p for p in (BRAIN / "ideas").iterdir() if p.is_file() and p.name != ".gitkeep"]
    ripe = [p for p in ideas if (NOW - p.stat().st_mtime) / 86400 >= 14]
    if ripe:
        out.append(f"SEEDS      {len(ideas)} in ideas/, {len(ripe)} ripe")
    for p in ripe:
        out.append(f"  {p.name}  {round((NOW - p.stat().st_mtime) / 86400)} d  RIPE (bud, cross or compost)")

    # Handoffs come from handoff.py's own pulse view, so this hook and pulse.ps1 -Brief print one thing (2026-11-07: the
    # copy here dropped a note whose title ended in "closed", listed notes a later note continued, and read file times,
    # which in a fresh clone are checkout times). A failure prints a status line, never a silent gap.
    hdir = Path(os.environ.get("HANDOFF_DIR") or BRAIN / "handoffs")
    if hdir.is_dir():                       # no folder: nothing was handed off, which is not a fault
        try:
            sys.path.insert(0, str(BRAIN))
            import handoff
            out.extend(handoff.view_pulse(handoff.notes(hdir)))
        except Exception as e:  # noqa: BLE001 - the session-start hook must still print the rest
            out.append(f"HANDOFFS   unreadable: handoff.py failed ({type(e).__name__}: {str(e)[:100]}); "
                       "run python brain/handoff.py brief")
    checks = BRAIN / "_doubt" / "checks.tsv"
    if checks.exists():
        rows = [x for x in checks.read_text(encoding="utf-8-sig", errors="replace").splitlines() if x and not x.startswith("#")]
        if rows:
            d = rows[-1].split("\t")
            core = int(d[9]) if len(d) > 9 and d[9].isdigit() else 0
            new_due = int(d[11]) if len(d) > 11 and d[11].isdigit() else 0
            if core or new_due:      # a wrong claim in the core, or a date come due, asks for action; the rest waits in _doubt/
                out.append(f"DOUBT      {core} wrong claim(s) in the core, {new_due} date(s) due: brain/_doubt/{d[8]}")
            fresh = d[13].split() if len(d) > 13 and d[13] not in ("", "-") else []
            if fresh:                # the antibody: a ruling DECISIONS.md lacks, cited for the first time, may be made up
                out.append(f"DOUBT      newly cited with no row in DECISIONS.md: {' '.join(fresh[:8])}"
                           f"{' and more' if len(fresh) > 8 else ''}; brain/_doubt/{d[8]}")
    if out:
        sys.stdout.reconfigure(encoding="utf-8")
        print("\n".join(out))


if __name__ == "__main__":
    if sys.argv[1:] == ["--newest-work"]:      # pulse.ps1 asks this, so both files read one rule
        print(newest_work() or "")
    else:
        main()
