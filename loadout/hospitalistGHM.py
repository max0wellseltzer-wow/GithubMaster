"""hospitalistGHM, GithubMaster's hospitalist (GHM marks a tool that lives in GithubMaster). Grades the HANDOFFS
between shifts: a note written for the next session is worth what the next session did with it.
It reads only: it changes nothing, ever, and it runs on demand only (no start hook, nothing to install).

    python <GithubMaster>/loadout/hospitalistGHM.py <repo> [<repo> ...] [--last N]   findings, exit 1 if any
    python <GithubMaster>/loadout/hospitalistGHM.py --selftest

NOTES it reads, in the repo: `handoffs/*.md` (cache.handoff, `deck handoff`), `memory/working/*.md` and
`memory/handoff/*.md`, and the shutdown stubs in the git common dir (`ghm-shutdown/*_*.md`, usageGHM.stubs' files).
A note's TIME is its `date:` header, else the date in its file name, else its modified time; its WRITER is its
`session:` header or the id in its file name (8 characters).
The NEXT session is the first top-level transcript of the repo and its worktrees (allergistGHM.collect, the newest
LAST) whose first line is later than the note and is not its writer. A next session still RUNNING (its last line under
LIVE_MINUTES old) is not graded yet: it has not finished reading. A next session over GAP_DAYS after the note is not
graded either: the note's real reader ran on another machine or in another container. NAMES are what the note tells a session to
touch: each file name (a word with an extension) and each command's key (audiologistGHM.obey_key) in its
`backticks` and its plain text, at most NAMES_MAX, the generic ones (README.md, python) left out.
A name is USED when the next session's tool calls, or the first thing the person typed, carry it. Grade = used / names.
A call that writes (Write, Edit) counts: quoting a name while writing is still having read it.

Findings (each line reads `<point>  <what is wrong>  needle: <the smallest fix>`):
  unused      a note with at least NAMES_MIN names, none used by its next session. needle: the note is not read, or says
              nothing a session acts on: put the one next step first, in a line starting `Next:` with the command
  thin        the same, but used in under THIN_SHARE of its names. needle: cut the note to the names that were used
The last line is a summary: notes graded, the mean grade, notes with no next session yet (not graded), and, when
there are any, notes whose next session here came too late to be their reader. Thresholds are
round numbers, the owner's to change. Cost to a session: 0 bytes.
"""

from __future__ import annotations

import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import usageGHM  # noqa: E402
from allergistGHM import collect  # noqa: E402
from audiologistGHM import SPAN, obey_key  # noqa: E402

LAST = 60
NAMES_MIN = 3
NAMES_MAX = 12
THIN_SHARE = 0.25
LIVE_MINUTES = 20
GAP_DAYS = 2
PATTERNS = ("handoffs/*.md", "memory/working/*.md", "memory/handoff/*.md")
FILENAME = re.compile(r"(?<![\w./-])((?:[\w.-]+/)*[\w-]+\.(?:py|sh|js|ts|md|txt|json|toml|ya?ml|base))\b")
GENERIC = {"readme.md", "claude.md", "settings.json", "package.json", "memory.md", "concept.md"}
DATE = re.compile(r"(\d{4}-\d{2}-\d{2})[ _T]?(\d{2}):?(\d{2})?")


def note_time(path: Path, text: str) -> dt.datetime:
    head = re.search(r"^date:\s*(.+)$", text[:600], re.M)
    found = DATE.search(head.group(1)) if head else DATE.search(path.name)
    if found:
        return dt.datetime.fromisoformat(found.group(1)).replace(hour=int(found.group(2)), minute=int(found.group(3) or 0),
                                                                tzinfo=dt.timezone.utc)
    return dt.datetime.fromtimestamp(path.stat().st_mtime, dt.timezone.utc)


def note_writer(path: Path, text: str) -> str:
    head = re.search(r"^session:\s*([0-9a-f]{8})", text[:600], re.M | re.I)
    if head:
        return head.group(1).lower()
    found = re.search(r"(?:^|_)([0-9a-f]{8})(?:_|\.md$)", path.name)
    return found.group(1) if found else ""


def notes_of(repo: Path) -> list[Path]:
    out = [p for pattern in PATTERNS for p in sorted(repo.glob(pattern)) if p.name.lower() != "readme.md"]
    done = subprocess.run(["git", "-C", str(repo), "rev-parse", "--git-common-dir"], capture_output=True, text=True)
    common = (repo / done.stdout.strip()).resolve() if done.returncode == 0 and done.stdout.strip() else None
    return out + (sorted(common.glob("ghm-shutdown/*_*.md")) if common else [])


def handoff_names(text: str) -> list[str]:
    """What the note tells a session to touch: file names first, then command keys; at most NAMES_MAX."""
    body = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S)
    files = [m.group(1).rsplit("/", 1)[-1] for m in FILENAME.finditer(body)]
    keys = [obey_key(s) for s in SPAN.findall(body)]
    seen: dict[str, None] = {}
    for name in files + keys:
        if name and name.lower() not in GENERIC and not re.match(r"^\d", name):
            seen.setdefault(name, None)
    return list(seen)[:NAMES_MAX]


def session_blob(path: Path) -> dict:
    """First time of a transcript, its id, and everything its calls and its first typed message carry."""
    lines, _ = usageGHM.read_jsonl(path)
    first, last, calls, typed = None, None, [], ""
    for item in lines:
        at = usageGHM.when(item)
        first = first or at
        last = at or last
        msg = item.get("message")
        content = msg.get("content") if isinstance(msg, dict) else None
        if item.get("type") == "assistant" and isinstance(content, list):
            calls += [json.dumps(b.get("input"), ensure_ascii=False) for b in content
                      if isinstance(b, dict) and b.get("type") == "tool_use"]
        elif item.get("type") == "user" and not typed and isinstance(content, str) and not item.get("isMeta"):
            typed = content
    return {"id": path.stem, "first": first, "last": last or first, "blob": "\n".join(calls + [typed])}


def grade(repo: Path, paths: list[Path], now: dt.datetime | None = None) -> tuple[list[dict], int, int]:
    """Graded notes, notes waiting (no next session yet, or it is still running), notes whose reader ran elsewhere."""
    now = now or dt.datetime.now(dt.timezone.utc)
    sessions = sorted((f for f in (session_blob(p) for p in paths if p.parent.name != "subagents") if f["first"]),
                      key=lambda f: f["first"])
    graded, waiting, elsewhere = [], 0, 0
    for note in notes_of(repo):
        text = note.read_text(encoding="utf-8", errors="replace")
        at, writer = note_time(note, text), note_writer(note, text)
        names = handoff_names(text)
        nxt = next((s for s in sessions if s["first"] > at and not (writer and s["id"].startswith(writer))), None)
        if nxt is None or now - nxt["last"] < dt.timedelta(minutes=LIVE_MINUTES):
            waiting += 1
            continue
        if nxt["first"] - at > dt.timedelta(days=GAP_DAYS):
            elsewhere += 1
            continue
        used = [n for n in names if n in nxt["blob"]]
        graded.append({"note": note.name, "names": names, "used": used, "next": nxt["id"][:8],
                       "share": len(used) / len(names) if names else None})
    return graded, waiting, elsewhere


def findings(graded: list[dict]) -> list[str]:
    out = []
    for g in graded:
        if len(g["names"]) < NAMES_MIN:
            continue
        shown = ", ".join(g["names"][:4])
        if not g["used"]:
            out.append(f"{'unused':<12}  {g['note']}: next session {g['next']} used 0 of {len(g['names'])} names ({shown})  "
                       "needle: put the one next step first in a line starting `Next:` with the command; the rest is not read")
        elif g["share"] < THIN_SHARE:
            out.append(f"{'thin':<12}  {g['note']}: next session {g['next']} used {len(g['used'])} of {len(g['names'])} names "
                       f"(used: {', '.join(g['used'][:3])})  needle: cut the note to the names that were used")
    return out


def summary(graded: list[dict], waiting: int, elsewhere: int = 0) -> str:
    shares = [g["share"] for g in graded if g["share"] is not None]
    mean = f"{100 * sum(shares) / len(shares):.0f}%" if shares else "n/a"
    return (f"{'summary':<12}  {len(graded)} handoffs graded, mean {mean} of names used; {waiting} with no next session yet"
            + (f"; {elsewhere} whose reader ran elsewhere (next session here over {GAP_DAYS} days later)" if elsewhere else ""))


def selftest() -> int:
    import tempfile
    cases = []

    def session(root, name, stamp, calls, typed="go on"):
        rows = [json.dumps({"type": "user", "timestamp": stamp, "message": {"role": "user", "content": typed}})]
        rows += [json.dumps({"type": "assistant", "timestamp": stamp, "message": {"role": "assistant", "content": [
            {"type": "tool_use", "id": "x", "name": "Bash", "input": {"command": c}}]}}) for c in calls]
        path = root / f"{name}.jsonl"
        path.write_text("\n".join(rows) + "\n", encoding="utf-8")
        return path

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = Path(tmp)
        repo = root / "repo"
        (repo / "handoffs").mkdir(parents=True)
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        body = "---\ndate: {d}\nsession: {s}\n---\n# Handoff\nRun `python tools/alpha.py --go`, then edit beta.py and gamma.sh. Also README.md and `git log --stat`.\n"
        (repo / "handoffs/2026-12-01_1000_aaaaaaaa_handoff.md").write_text(body.format(d="2026-12-01 10:00", s="aaaaaaaa"), encoding="utf-8")
        (repo / "handoffs/2026-12-02_1000_bbbbbbbb_handoff.md").write_text(body.format(d="2026-12-02 10:00", s="bbbbbbbb"), encoding="utf-8")
        (repo / "handoffs/2026-12-03_1000_cccccccc_handoff.md").write_text(body.format(d="2026-12-03 10:00", s="cccccccc"), encoding="utf-8")
        (repo / "handoffs/2026-12-09_1000_dddddddd_handoff.md").write_text(body.format(d="2026-12-09 10:00", s="dddddddd"), encoding="utf-8")
        (repo / "handoffs/README.md").write_text("`x.py` `y.py` `z.py`", encoding="utf-8")
        cases.append(("names are files and command keys, generic left out",
                      handoff_names(body) == ["alpha.py", "beta.py", "gamma.sh", "git log"]))
        paths = [session(root, "s1", "2026-12-01T12:00:00Z", ["python tools/alpha.py --go", "vim beta.py", "bash gamma.sh", "git log --stat"]),
                 session(root, "s2", "2026-12-02T12:00:00Z", ["ls"], typed="nothing relevant"),
                 session(root, "s3", "2026-12-03T12:00:00Z", ["echo beta.py"]),
                 session(root, "bbbbbbbb-writer", "2026-12-02T09:00:00Z", ["ls"])]
        sub = root / "s1" / "subagents" / "agent-1.jsonl"
        sub.parent.mkdir(parents=True)
        sub.write_text("{}\n", encoding="utf-8")
        graded, waiting, elsewhere = grade(repo, paths + [sub])
        by = {g["note"][:10]: g for g in graded}
        cases.append(("a note's next session is the first later one", by["2026-12-01"]["next"] == "s1"))
        cases.append(("a note fully used grades 1", by["2026-12-01"]["share"] == 1.0))
        cases.append(("the writer is never its own next session", by["2026-12-02"]["next"] == "s2"))
        cases.append(("a note nobody used is unused", any(f.startswith("unused") and "2026-12-02" in f and "needle:" in f for f in findings(graded))))
        cases.append(("a quarter-used note is thin", any(f.startswith("thin") and "2026-12-03" in f for f in findings(graded))
                      or by["2026-12-03"]["share"] >= THIN_SHARE))
        cases.append(("a used note is no finding", not any("2026-12-01" in f for f in findings(graded))))
        cases.append(("a note with no later session waits", waiting == 1 and "1 with no next" in summary(graded, waiting)))
        cases.append(("README in handoffs is not a note", not any(g["note"] == "README.md" for g in graded)))
        cases.append(("no transcripts grades nothing", grade(repo, []) == ([], 4, 0)))
        live = session(root, "s9", "2026-12-09T12:00:00Z", ["ls"])
        g9 = lambda now: [g for g in grade(repo, paths + [live], now)[0] if g["note"].startswith("2026-12-09")]  # noqa: E731
        noon = dt.datetime(2026, 12, 9, 12, 5, tzinfo=dt.timezone.utc)
        cases.append(("a next session still running is not graded yet", g9(noon) == [] and grade(repo, paths + [live], noon)[1] == 1))
        cases.append(("a next session that has ended is graded", len(g9(noon + dt.timedelta(hours=1))) == 1))
        far = grade(repo, [session(root, "s20", "2026-12-20T12:00:00Z", ["ls"])], dt.datetime(2026, 12, 21, tzinfo=dt.timezone.utc))
        cases.append(("a next session days later is not the note's reader", far[0] == [] and far[2] == 4
                      and "4 whose reader ran elsewhere" in summary(*far)))
    problems = [label for label, held in cases if not held]
    for p in problems:
        print("  " + p, file=sys.stderr)
    print("HOSPITALIST " + ("FAILED" if problems else f"OK ({len(cases)} cases)"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:2] in (["--help"], ["-h"]):
        sys.exit(print(__doc__))
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    argv = sys.argv[1:]
    last = LAST
    if "--last" in argv:
        i = argv.index("--last")
        try:
            last = int(argv[i + 1])
            del argv[i:i + 2]
        except (IndexError, ValueError):
            sys.exit("hospitalistGHM: --last needs a number")
    code = 0
    for folder in [Path(a) for a in argv if not a.startswith("--")]:
        paths = collect(folder, last)
        if not paths:
            print(f"hospitalistGHM: {folder}: no Claude Code transcripts found for this workspace")
            continue
        graded, waiting, elsewhere = grade(folder.resolve(), paths)
        found = findings(graded)
        print("\n".join(found + [summary(graded, waiting, elsewhere)]))
        code = 1 if found else code
    sys.exit(code)
