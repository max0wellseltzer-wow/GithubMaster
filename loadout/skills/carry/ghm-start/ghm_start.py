"""ghm-start: the read-only start-of-session ritual for a GHM workspace, in one call and at most 15 lines.

    python ghm_start.py brief [REPO] [--no-doctor] [--offline]   the whole ritual; anything that needs Max comes first
    python ghm_start.py decisions [REPO] [N]      the newest N decision notes (default 8); exit 1 on a clash
    python ghm_start.py mailbox FILE              posts in saved mailbox text that need Max
    python ghm_start.py header FILE               does a draft post carry FROM/TO/TOPIC/NEEDS, each filled
    python ghm_start.py --selftest

Ported from the Autotrade start ritual (brain skill-library/autotrade-start, start_brief.py), mapped onto what GHM
already has, so it adds no second way of doing their work: rules are CLAUDE.md and `ghm contract` (CONSTITUTION.md is
not loaded into sessions, its tally line is shown); the briefing is `ghm sync` and `ghm doctor`; the mailbox is the
repo's open issues (the merge queue board and the rest) read by REST; decisions are the dated notes in
memory/decisions/ (no D-numbers here: a note is corrected by a new one with `replaces:`, so the clash to catch is one
note replaced twice, or two live notes with near-equal titles); the one-writer rule is GHM's worktree rule (the
layout guard refuses edits to tracked files in the main checkout). Questions for Max also come from memory notes
with `waiting_on: max` and no answer. Reads only: no file is written, nothing is posted. Standard library only.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

GHM = Path(__file__).resolve().parents[4]          # loadout/skills/carry/ghm-start/ghm_start.py -> GithubMaster
HEADER_KEYS = ("FROM", "TO", "TOPIC", "NEEDS")
LINES = 15
WIDTH = 140
# GHM's board posts are prose ("I have asked Max to confirm the handover"), not headers; these say the same thing.
ASK_MAX = re.compile(r"\b(?:ask(?:ed|ing|s)?|need(?:s|ed)?|waiting on|wait(?:s|ing)? for|until) Max\b"
                     r"|\bMax(?:'s)? (?:to |must |should |needs to )?(?:confirm|decide|approve|answer|choose)s?\b"
                     r"|\bif Max agrees\b|\bMax's (?:call|decision|go-ahead|answer)\b", re.I)
# Where a sentence ends: not after an abbreviation, not before a lower-case word (after Kokoro's splitter, Apache-2.0).
SENTENCE = re.compile(r"(?<=[.!?])(?<!\be\.g\.)(?<!\bi\.e\.)(?<!\bvs\.)(?<!\bcf\.)(?<!\bMr\.)(?<!\bMrs\.)(?<!\bMs\.)(?<!\bDr\.)"
                      r"\s+(?![a-z])|\n")
STOP = {"a", "an", "the", "to", "of", "and", "or", "in", "on", "for", "it", "is", "be", "he", "him", "when", "once",
        "unless", "max", "s", "ghm"}


def run(cmd: list, cwd: Path, timeout: int = 60) -> str:
    try:
        done = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=timeout, stdin=subprocess.DEVNULL)
        return done.stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


# ---- step 4: decisions -------------------------------------------------------------------------------------------
def head_fields(text: str) -> dict:
    m = re.match(r"---\n(.*?)\n---\n", text.replace("\r\n", "\n"), re.S)
    pairs = (line.split(":", 1) for line in (m.group(1).splitlines() if m else []) if ":" in line[:14])
    return {k.strip(): v.strip() for k, v in pairs}


def read_notes(folder: Path) -> list:
    """Every note under folder: {path, date, title, replaces, fields}, oldest first (by date, then name)."""
    out = []
    for path in sorted(folder.rglob("*.md")) if folder.is_dir() else []:
        if path.name.lower() == "readme.md":
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        f = head_fields(text)
        title = next((l[2:].strip() for l in text.splitlines() if l.startswith("# ")), path.stem)
        out.append({"path": path.as_posix(), "name": path.name, "date": f.get("date") or path.stem[:15], "title": title,
                    "replaces": Path(f.get("replaces", "")).name if f.get("replaces") else "", "fields": f})
    return sorted(out, key=lambda n: (n["date"], n["name"]))


def words(title: str) -> set:
    return {w for w in re.findall(r"[a-z0-9]+", title.lower()) if w not in STOP}


def clashes(notes: list) -> list:
    """One note replaced by two (rival corrections), and two live notes whose titles share most words."""
    out, by = [], {}
    for n in notes:
        if n["replaces"]:
            by.setdefault(n["replaces"], []).append(n["name"])
    out += ["%s replaced by %d notes: %s" % (old, len(new), ", ".join(new)) for old, new in by.items() if len(new) > 1]
    live = [n for n in notes if n["name"] not in by]
    for i, a in enumerate(live):
        for b in live[i + 1:]:
            wa, wb = words(a["title"]), words(b["title"])
            if wa and wb and len(wa & wb) / len(wa | wb) >= 0.6:
                out.append("near-equal live titles: %s | %s" % (a["name"], b["name"]))
    return out


def asks(notes: list) -> list:
    """Memory notes holding a question for Max that has no answer yet."""
    return [n for n in notes if n["fields"].get("waiting_on", "").lower() == "max" and not n["fields"].get("answer")]


# ---- step 3: mailbox ---------------------------------------------------------------------------------------------
def split_posts(text: str) -> list:
    """A post starts at a FROM: line or at GHM's prose opening `Who (session_...), HH:MM UTC`; else the text is one."""
    posts, cur = [], []
    for line in text.splitlines():
        start = re.match(r"^\s*\**FROM\**\s*:", line, re.I) or re.match(r"^\S.*\(session_\w+\), \d\d:\d\d UTC", line)
        if start and any(l.strip() for l in cur):
            posts.append("\n".join(cur))
            cur = []
        cur.append(line)
    if any(l.strip() for l in cur):
        posts.append("\n".join(cur))
    return posts


def max_line(post: str) -> str:
    """The line that asks Max, or '' : a NEEDS header naming Max, else a prose ask (GHM's board style)."""
    m = re.search(r"^[ \t]*\**NEEDS\**[ \t]*:(.*)$", post, re.I | re.M)
    if m:
        return m.group(0).strip() if re.search(r"\bmax\b", m.group(1), re.I) else ""
    for sentence in SENTENCE.split(post):
        if ASK_MAX.search(sentence):
            return sentence.strip()
    return ""


def needs_max(text: str) -> list:
    return [p for p in split_posts(text) if max_line(p)]


def header_problems(post: str) -> list:
    missing = []
    for key in HEADER_KEYS:     # [ \t]* keeps the match on the key's own line (an empty TO: must not read TOPIC's value)
        m = re.search(r"^[ \t]*\**" + key + r"\**[ \t]*:[ \t]*(\S.*)?$", post, re.M)
        if not m or not (m.group(1) or "").strip():
            missing.append(key)
    return missing


def gh_json(path: str, cwd: Path):
    out = run(["gh", "api", path], cwd, timeout=30)
    try:
        return json.loads(out) if out.strip() else None
    except ValueError:
        return None


def live_mailbox(slug: str, cwd: Path) -> tuple:
    """(issues read, posts read, [(where, line)]) from the open issues and their comments; None when unreachable."""
    issues = gh_json("repos/%s/issues?state=open&per_page=20" % slug, cwd)
    if not isinstance(issues, list):
        return None
    issues = [i for i in issues if "pull_request" not in i][:10]
    posts, hits = 0, []
    for issue in issues:
        items = [("#%d" % issue["number"], issue.get("body") or "")]
        if issue.get("comments"):
            for k, c in enumerate(gh_json("repos/%s/issues/%d/comments?per_page=100" % (slug, issue["number"]), cwd) or []):
                items.append(("#%d c%d %s" % (issue["number"], k + 1, (c.get("created_at") or "")[:16]), c.get("body") or ""))
        for where, body in items:
            for post in split_posts(body):
                posts += 1
                line = max_line(post)
                if line:
                    hits.append((where, line))
    return len(issues), posts, hits


# ---- steps 1, 2, 5 and the brief ---------------------------------------------------------------------------------
def handoff_line(repo: Path) -> str:
    """The newest note in handoffs/: the newest date in the name, then the latest commit time (mtime if untracked)."""
    files = sorted((repo / "handoffs").glob("*.md")) if (repo / "handoffs").is_dir() else []
    files = [f for f in files if f.name.lower() != "readme.md"]
    if not files:
        return "none"
    day = max(f.name[:10] for f in files)

    def when(f: Path) -> float:
        out = run(["git", "log", "-1", "--format=%ct", "--", str(f.relative_to(repo))], repo).strip()
        return float(out) if out.isdigit() else f.stat().st_mtime
    path = max((f for f in files if f.name[:10] == day), key=when)
    title = next((l.lstrip("# ").strip() for l in path.read_text(encoding="utf-8", errors="replace").splitlines()
                  if l.startswith("# ")), "")
    return "%s: %s" % (path.name, title[:80])


def free_ram_mb() -> str:
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                return "%d MB free" % (int(line.split()[1]) // 1024)
    except (OSError, ValueError, IndexError):
        pass
    return "free RAM n/a"


def writer_line(repo: Path) -> str:
    wt = [l for l in run(["git", "worktree", "list", "--porcelain"], repo).splitlines() if l.startswith("worktree ")]
    main = Path(wt[0].split(" ", 1)[1]) if wt else repo
    dirty = [l for l in run(["git", "status", "--porcelain", "--untracked-files=no"], main).splitlines() if l.strip()]
    here_is_main = main.resolve() == repo.resolve()
    say = "%d worktree(s); main checkout has %d edited tracked file(s)" % (len(wt), len(dirty))
    if dirty and here_is_main:
        say += ": another session may be writing here; work in a worktree (`claude -w <name>`)"
    elif not here_is_main:
        say += "; you are in a worktree: write here"
    return say


def github_slug(repo: Path) -> str:
    """owner/repo of origin, read by breath.ship's origin_slug (one parser for remote URLs in GHM)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("ghm_ship", GHM / "loadout" / "kits" / "limit" / "breath" / "breath.ship" / "ship.py")
    ship = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ship)
    url = run(["git", "remote", "get-url", "origin"], repo).strip()
    found = ship.origin_slug(url) if "github.com" in url else None
    return "/".join(found) if found else ""


def brief(repo: Path, doctor: bool = True, offline: bool = False) -> list:
    py = sys.executable
    dec_notes = read_notes(repo / "memory" / "decisions")
    all_notes = read_notes(repo / "memory")
    top, rest = [], []
    for n in asks(all_notes):
        top.append("memory ask %s: %s" % (n["name"][:15], n["fields"].get("question", "")[:90]))
    slug = "" if offline else github_slug(repo)
    box = live_mailbox(slug, repo) if slug else None
    if box:
        for where, line in box[2]:
            top.append("%s: %s" % (where, line[:100]))
    lines = ["NEEDS Max: %d" % len(top)] + ["  " + t for t in top[:4]] + (["  (+%d more)" % (len(top) - 4)] if len(top) > 4 else [])
    tally = next((l for l in (repo / "CONSTITUTION.md").read_text(encoding="utf-8", errors="replace").splitlines()
                  if l.startswith("Tally:")), "") if (repo / "CONSTITUTION.md").is_file() else ""
    rest.append("1 rules: CLAUDE.md, then `ghm contract`; CONSTITUTION %s" % (tally[7:].split(".")[0] if tally else "absent"))
    sync = [l.strip() for l in run([py, "-B", str(GHM / "apps" / "mcp" / "ghm_sync.py")], repo).splitlines() if l.strip()]
    advice = [l for l in sync[1:] if not l.startswith(("SYNC", "ghm ", "deck "))]
    rest.append("2 sync: %s%s" % (sync[-1] if sync else "n/a", ("; " + advice[0][:90]) if advice else ""))
    if doctor:
        doc = [l.strip() for l in run([py, "-B", str(GHM / "loadout" / "ghmGHM.py"), "doctor", str(repo)], repo, 180).splitlines() if l.strip()]
        fault = next((l for l in doc if not l.endswith(("alive", "faults")) and not l.startswith(("ALIVE", "NOT ALIVE"))), "")
        fault = " ".join(fault.split())
        rest.append("  doctor: %s%s | %s" % (doc[-1] if doc else "n/a", ("; " + fault[:80]) if fault else "", free_ram_mb()))
    else:
        rest.append("  doctor: skipped (`ghm doctor`) | %s" % free_ram_mb())
    rest.append("  handoff: %s" % handoff_line(repo))
    rest.append("3 mailbox: %s" % ("offline" if offline else "no GitHub origin" if not slug else "unreachable (gh api)" if box is None
                                   else "%d open issue(s), %d post(s) read on %s" % (box[0], box[1], slug)))
    last = dec_notes[-8:]
    bad = clashes(dec_notes)
    rest.append("4 decisions: %d notes, newest: %s" % (len(dec_notes), last[-1]["title"][:80] if last else "none"))
    if bad:
        rest.append("  CLASH: %s%s" % (bad[0][:110], " (+%d)" % (len(bad) - 1) if len(bad) > 1 else ""))
    rest.append("5 writer: %s" % writer_line(repo))
    rest.append("next: fill the fence from `ghm brief`; depth: `ghm clinic`")
    return [l if len(l) <= WIDTH else l[:WIDTH - 3] + "..." for l in (lines + rest)[:LINES]]


def selftest() -> int:
    ok = True

    def check(cond, desc):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + desc)
        ok = ok and bool(cond)

    import tempfile
    tmp = Path(tempfile.mkdtemp(prefix="ghm-start-"))
    d = tmp / "memory" / "decisions" / "2026"
    d.mkdir(parents=True)

    def note(name, title, extra=""):
        (d / name).write_text("---\ntype: decisions\ndate: %s\n%s---\n# %s\n\nbody\n" % (name[:15], extra, title), encoding="utf-8")
    note("2026-12-14_1855_prs.md", "PRs open ready, and merge after the readiness check")
    note("2026-12-15_0430_never.md", "Never mention Max's plan, limit or window to him unless he asks")
    note("2026-12-16_1402_never2.md", "Never mention Max's plan, limit, window or run costs unless he asks",
         "replaces: memory/decisions/2026/2026-12-15_0430_never.md\n")
    note("2026-12-18_0157_merge.md", "Merge it yourself when Max asked", "replaces: memory/decisions/2026/2026-12-14_1855_prs.md\n")
    notes = read_notes(tmp / "memory" / "decisions")
    check([n["name"][:15] for n in notes][-1] == "2026-12-18_0157" and len(notes) == 4, "decision notes read, oldest first")
    check(clashes(notes) == [], "a note replaced once, and a replaced near-twin, are no clash")
    note("2026-12-18_1212_ci.md", "Merge before CI", "replaces: memory/decisions/2026/2026-12-14_1855_prs.md\n")
    check(any("replaced by 2 notes" in c for c in clashes(read_notes(tmp / "memory" / "decisions"))),
          "one note replaced by two rival notes is CAUGHT (GHM's duplicate-id accident)")
    note("2026-12-19_0100_rtk.md", "RTK on in every session, every preset")
    note("2026-12-19_0200_rtk2.md", "RTK on in every preset and every session")
    check(any("near-equal" in c for c in clashes(read_notes(tmp / "memory" / "decisions"))),
          "two live notes with near-equal titles are CAUGHT")
    (d / "2026-12-19_0300_ask.md").write_text("---\nwaiting_on: max\nquestion: keel default?\nanswer:\n---\n# q\n", encoding="utf-8")
    (d / "2026-12-19_0301_done.md").write_text("---\nwaiting_on: max\nquestion: x?\nanswer: yes\n---\n# q\n", encoding="utf-8")
    check([n["name"] for n in asks(read_notes(tmp / "memory"))] == ["2026-12-19_0300_ask.md"],
          "an unanswered memory ask needs Max; an answered one does not")

    mail = ("FROM: cloud-a\nTO: pc\nTOPIC: C4 done\nNEEDS: nothing\nbody\n"
            "FROM: pc\nTO: all\nTOPIC: keys\nNEEDS: Max - approve spend\nbody2\n"
            "FROM: cloud-b\nTO: pc\nTOPIC: maximum drawdown\nNEEDS: pc\nI asked the coordinator.\n")
    nm = needs_max(mail)
    check(len(split_posts(mail)) == 3 and len(nm) == 1 and "approve spend" in nm[0],
          "header posts: only NEEDS naming Max is surfaced ('maximum' in TOPIC does not count)")
    board = ("Coordinator (session_012ABC), 02:12 UTC, to session_013XYZ: your handover arrived. I have asked Max to "
             "confirm the handover; until then I keep to his last instruction.\n\n"
             "Helper (session_014DEF), 02:40 UTC, to coordinator: #464 merged master in, pushed. Max, 2026-12-18 said keep it.\n")
    posts = split_posts(board)
    check(len(posts) == 2 and [bool(max_line(p)) for p in posts] == [True, False],
          "GHM board prose: 'asked Max to confirm' is surfaced; an attribution 'Max, 2026-12-18' is not")
    check(max_line("I talked to Mr. Smith and asked Max to decide i.e. the port. Then I left.")
          == "I talked to Mr. Smith and asked Max to decide i.e. the port.", "an abbreviation does not end the sentence that asks Max")
    check(max_line("v2 is out. We ship, e.g. asked Max for the keys.") == "We ship, e.g. asked Max for the keys."
          and max_line("Plan B. Max to confirm it.") == "Max to confirm it.", "a real full stop still does")
    check(header_problems("FROM: pc\nTO: all\nTOPIC: x\nNEEDS: none") == [] and
          header_problems("FROM: pc\nTO: \nTOPIC: C4 done\nNEEDS: nothing") == ["TO"] and
          header_problems("FROM: pc\nTOPIC: x\nNEEDS:") == ["TO", "NEEDS"], "header check names missing and empty keys")
    lines = brief(tmp, doctor=False, offline=True)
    check(lines[0] == "NEEDS Max: 1" and "keel default?" in lines[1] and len(lines) <= LINES,
          "brief: NEEDS Max first, at most %d lines, runs with no git and no network" % LINES)
    check(any(l.startswith("  CLASH:") for l in lines), "brief shows a decision clash")
    import shutil
    shutil.rmtree(tmp, ignore_errors=True)
    return 0 if ok else 1


def main(argv: list) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if argv else 2
    if argv[0] == "--selftest":
        return selftest()
    cmd, flags = argv[0], [a for a in argv[1:] if a.startswith("--")]
    args = [a for a in argv[1:] if not a.startswith("--")]
    if cmd == "brief":
        repo = Path(args[0] if args else ".").resolve()
        print("\n".join(brief(repo, doctor="--no-doctor" not in flags, offline="--offline" in flags)))
        return 0
    if cmd == "decisions":
        repo = Path(args[0] if args else ".").resolve()
        notes = read_notes(repo / "memory" / "decisions")
        n = int(args[1]) if len(args) > 1 else 8
        replaced = {x["replaces"] for x in notes}
        for x in notes[-n:]:
            print("%s  %s%s" % (x["date"][:16], x["title"][:90], "  (replaced)" if x["name"] in replaced else ""))
        print('new decision: python .claude/hooks/memory.py add decisions "<title>" [--replaces <path>]')
        bad = clashes(notes)
        for c in bad:
            print("CLASH: " + c)
        return 1 if bad else 0
    if not args:
        print(__doc__)
        return 2
    text = Path(args[0]).read_text(encoding="utf-8", errors="replace")
    if cmd == "mailbox":
        posts = needs_max(text)
        print("%d post(s) NEED Max" % len(posts))
        for p in posts:
            print("--- " + max_line(p))
        return 0
    if cmd == "header":
        miss = header_problems(text)
        print("header OK" if not miss else "missing: " + ", ".join(miss))
        return 0 if not miss else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
