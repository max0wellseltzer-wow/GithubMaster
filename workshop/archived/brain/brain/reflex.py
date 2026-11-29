"""The brain's reflexes: scars turned into one-line warnings that fire while an agent works, before the mistake repeats.

The brain is a library nobody consults under pressure. A reflex needs no consulting: it is a row in brain/reflexes.tsv (a
trigger, where it looks, the warning, the scar it comes from), and it fires on its own when a command, a path or a read matches.
  match TEXT...   print the warnings for a piece of text (what a session would see)
  hook            read a Claude Code PreToolUse event on stdin and answer with the matching warnings as additionalContext, which the
                  model reads next to the tool result. It never blocks (proof gates suggest, never require) and prints nothing when
                  nothing matches, which is almost always, so a session pays nothing for the reflexes it does not need. The same
                  reflex stays quiet for QUIET_MIN minutes after firing in the same session.
  rent            every fire is one line in _reflex/fired.tsv: which reflexes earned their place in the last 30 and 90 days, which never did
  retire          a reflex silent for PATIENCE x 3 days in a row is a candidate; --apply moves it to _reflex/retired.tsv (apoptosis:
                  a sustained silence, not one quiet week). This is the brain forgetting on its own; a retired row can be put back.
  learn           read the scar sources (savings, landing, who-max-is, GRAVEYARD, errata, open handoffs) and propose rows for scars
                  that have no reflex yet; a session adds the good ones to reflexes.tsv
Standard library only. Hook line (Max's call; PreToolUse, matcher Bash|Write|Edit|MultiEdit|Read|Glob|Grep):
  python -S -B C:/Autotrade/brain/reflex.py hook
Run: python -I -B brain/reflex.py match TEXT... | hook | rent | retire [--apply] | learn | --selftest
"""
import datetime
import json
import re
import sys
import tempfile
import time
from pathlib import Path

BRAIN = Path(__file__).resolve().parent
QUIET_MIN = 30          # minutes a reflex stays quiet after firing in the same session
PATIENCE = 30           # days; three windows of silence in a row retire a reflex
WINDOWS = 3
WHERE = ("bash", "path", "read", "glob", "grep", "any")
SCAR = re.compile(r"\b(never|do not|don't|dont|instead|trap|gotcha|blocked|cannot|can't|fails?|failed|bit us|wrong|refus\w*|"
                  r"died|dies|takes about|only|silently|not .{0,20}\bagain)\b", re.IGNORECASE)
TICK = re.compile(r"`([^`\n]{3,80})`")


def load(brain=BRAIN):
    """Rows of reflexes.tsv: dicts with id, where, trigger (compiled), warning, source, born, text (the raw trigger)."""
    rows = []
    path = brain / "reflexes.tsv"
    if not path.is_file():
        return rows
    for n, line in enumerate(path.read_text(encoding="utf-8-sig", errors="replace").splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) < 6 or parts[1] not in WHERE:
            continue
        try:
            rx = re.compile(parts[2], re.IGNORECASE | re.DOTALL)
        except re.error:
            continue
        rows.append(dict(id=parts[0], where=parts[1], trigger=rx, text=parts[2], warning=parts[3], source=parts[4], born=parts[5], line=n))
    return rows


def matches(text, where, rows):
    return [r for r in rows if (r["where"] == where or r["where"] == "any") and r["trigger"].search(text)]


def event_text(event):
    """(text, where) for a hook event, or (None, None) for a tool no reflex looks at."""
    tool = event.get("tool_name", "")
    inp = event.get("tool_input") or {}
    if tool == "Bash":
        return str(inp.get("command", "")), "bash"
    if tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        return str(inp.get("file_path") or inp.get("notebook_path") or ""), "path"
    if tool == "Read":
        return f"{inp.get('file_path', '')} limit={inp.get('limit') or 'none'} offset={inp.get('offset') or 0}", "read"
    if tool == "Glob":
        return f"GLOB {inp.get('pattern', '')} path={inp.get('path') or 'none'}", "glob"
    if tool == "Grep":
        return f"GREP {inp.get('pattern', '')} path={inp.get('path') or 'none'}", "grep"
    return None, None


def fired_rows(brain):
    f = brain / "_reflex" / "fired.tsv"
    out = []
    if f.is_file():
        for line in f.read_text(encoding="utf-8-sig", errors="replace").splitlines():
            if line and not line.startswith("#"):
                p = line.split("\t")
                if len(p) >= 4:
                    out.append(p)
    return out


def recently_fired(brain, rid, session, now):
    """Did this reflex fire for this session within QUIET_MIN minutes? Reads only the tail of the log."""
    f = brain / "_reflex" / "fired.tsv"
    if not f.is_file():
        return False
    try:
        size = f.stat().st_size
        with f.open("rb") as fh:
            fh.seek(max(0, size - 65536))
            tail = fh.read().decode("utf-8", "replace")
    except OSError:
        return False
    for line in reversed(tail.splitlines()):
        p = line.split("\t")
        if len(p) >= 4 and p[1] == rid and p[2] == session:
            try:
                when = datetime.datetime.strptime(p[0], "%Y-%m-%d %H:%M:%S").timestamp()
            except ValueError:
                continue
            return now - when < QUIET_MIN * 60
    return False


def log_fire(brain, rid, session, tool, text, now):
    d = brain / "_reflex"
    try:
        d.mkdir(parents=True, exist_ok=True)
        f = d / "fired.tsv"
        head = "" if f.is_file() else "# when\treflex\tsession\ttool\tsnippet\n"
        snippet = " ".join(text.split())[:80].replace("\t", " ")
        with f.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(head + "\t".join((datetime.datetime.fromtimestamp(now).strftime("%Y-%m-%d %H:%M:%S"), rid, session, tool, snippet)) + "\n")
    except OSError:
        pass


def hook(event, brain=BRAIN, now=None, rows=None):
    """The hook's answer for one event: a dict to print as JSON, or None (print nothing)."""
    now = now or time.time()
    text, where = event_text(event)
    if text is None:
        return None
    rows = load(brain) if rows is None else rows
    session = str(event.get("session_id", ""))[:12]
    hits = [r for r in matches(text, where, rows) if not recently_fired(brain, r["id"], session, now)]
    if not hits:
        return None
    for r in hits:
        log_fire(brain, r["id"], session, event.get("tool_name", ""), text, now)
    lines = [f"REFLEX {r['id']}: {r['warning']} (scar: {r['source']})" for r in hits]
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": "\n".join(lines)}}


def rent(brain=BRAIN, now=None):
    now = now or time.time()
    rows = load(brain)
    fires = fired_rows(brain)
    counts = {r["id"]: [0, 0, None] for r in rows}
    for p in fires:
        try:
            when = datetime.datetime.strptime(p[0], "%Y-%m-%d %H:%M:%S").timestamp()
        except ValueError:
            continue
        c = counts.setdefault(p[1], [0, 0, None])
        age = (now - when) / 86400
        c[0] += age <= 30
        c[1] += age <= 90
        c[2] = max(c[2] or 0, when)
    L = [f"{len(rows)} reflexes, {len(fires)} fires on record.", f"{'reflex':22} {'30d':>4} {'90d':>4}  last fired   born        where"]
    for r in rows:
        c = counts[r["id"]]
        last = datetime.datetime.fromtimestamp(c[2]).strftime("%Y-%m-%d") if c[2] else "never"
        L.append(f"{r['id']:22} {c[0]:>4} {c[1]:>4}  {last:11}  {r['born']:10}  {r['where']}")
    never = [r["id"] for r in rows if counts[r["id"]][2] is None]
    L.append(f"Never fired: {len(never)}" + (f" ({', '.join(never)})" if never else ""))
    return "\n".join(L), counts


def retire(brain=BRAIN, now=None, apply=False):
    """Reflexes silent for WINDOWS x PATIENCE days since they were born or last fired. With apply, move them to retired.tsv."""
    now = now or time.time()
    rows = load(brain)
    _, counts = rent(brain, now)
    limit = WINDOWS * PATIENCE * 86400
    out = []
    for r in rows:
        try:
            born = datetime.datetime.strptime(r["born"], "%Y-%m-%d").timestamp()
        except ValueError:
            continue
        last = counts[r["id"]][2] or born
        if now - last >= limit:
            out.append((r, int((now - last) / 86400)))
    if apply and out:
        path = brain / "reflexes.tsv"
        keep = []
        gone = {r["id"] for r, _ in out}
        for line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
            if line.split("\t")[0] not in gone:
                keep.append(line)
        path.write_text("\n".join(keep) + "\n", encoding="utf-8", newline="\n")
        d = brain / "_reflex"
        d.mkdir(parents=True, exist_ok=True)
        ret = d / "retired.tsv"
        head = "" if ret.is_file() else "# retired\treason\tid\twhere\ttrigger\twarning\tsource\tborn\n"
        with ret.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(head)
            for r, silent in out:
                fh.write("\t".join((datetime.datetime.fromtimestamp(now).strftime("%Y-%m-%d"), f"silent {silent} d", r["id"], r["where"],
                                    r["text"], r["warning"], r["source"], r["born"])) + "\n")
    return out


def learn(root=None, brain=BRAIN, code=False):
    """Candidate rows from the scar sources: a line with a backticked token and a scar word, whose token no trigger covers yet.
    The errata (code-level scars) join in only with code=True: their tokens are mostly names inside the code, not things typed."""
    root = root or brain.parent
    rows = load(brain)
    have = " ".join(r["text"].lower() for r in rows)
    sources = sorted(brain.glob("savings/*.md")) + [brain / "_me" / "landing.md", brain / "_me" / "who-max-is.md", root / "GRAVEYARD.md"]
    sources += sorted(brain.glob("handoffs/*.md")) + (sorted(root.glob("*/errata.md")) if code else [])
    have_core = re.sub(r"[^a-z0-9]", "", have)
    out, seen = [], set()
    for src in sources:
        if not src.is_file():
            continue
        try:
            lines = src.read_text(encoding="utf-8-sig", errors="replace").splitlines()
        except OSError:
            continue
        for n, line in enumerate(lines, 1):
            if not SCAR.search(line):
                continue
            for tok in TICK.findall(line):
                t = tok.strip()
                core = re.sub(r"[^a-z0-9]", "", t.lower())
                # A trigger must look like something an agent types: a command, a flag, a path or a file, not a code name.
                if len(t) < 4 or (" " in t and len(t) > 40) or t.lower() in seen or not re.search(r"[A-Za-z]{3}", t):
                    continue
                if not re.search(r"[-/\\. ]", t) or re.match(r"^[A-Za-z_][A-Za-z0-9_]*\.[A-Za-z_][A-Za-z0-9_]*$", t):
                    continue
                if re.escape(t).lower() in have or t.lower() in have or (len(core) >= 6 and core in have_core):
                    continue
                seen.add(t.lower())
                where = "path" if (("/" in t or "\\" in t) and " " not in t) else "bash"
                try:
                    rel = src.resolve().relative_to(Path(root).resolve()).as_posix()
                except ValueError:
                    rel = src.name
                warning = " ".join(line.strip().lstrip("-*0123456789. ").split())[:160]
                out.append((f"r-{re.sub(r'[^a-z0-9]+', '-', t.lower()).strip('-')[:24]}", where, re.escape(t), warning, f"{rel}:{n}"))
                if len(out) >= 30:
                    return out
    return out


# ---- selftest ---------------------------------------------------------------------------------------------------------

def selftest():
    fails = []

    def check(name, ok):
        print(("PASS " if ok else "FAIL ") + name)
        if not ok:
            fails.append(name)

    real = load(BRAIN)
    if real:
        cases = [("bash", "./check_all.bat", "r-checkall", True), ("bash", "git add -A", "r-addall", True),
                 ("bash", "git add brain/doubt.py", "r-addall", False), ("bash", "git push --force origin main", "r-force", True),
                 ("bash", "git push -u origin main", "r-force", False), ("bash", 'claude -p "/usage"', "r-usage", True),
                 ("bash", 'MSYS_NO_PATHCONV=1 claude -p "/usage"', "r-usage", False), ("bash", "python -I -m exec status", "r-isolated", True),
                 ("bash", "python -I -B brain/doubt.py", "r-isolated", False), ("bash", "cat DECISIONS.md", "r-decisions-cat", True),
                 ("bash", "grep -n D207 DECISIONS.md", "r-decisions-cat", False), ("read", "C:/Autotrade/DECISIONS.md limit=none offset=0", "r-decisions-read", True),
                 ("read", "C:/Autotrade/DECISIONS.md limit=40 offset=200", "r-decisions-read", False), ("path", "C:/Autotrade/tv-exec/limits.toml", "r-limits", True),
                 ("path", "C:/Autotrade/plans/MAX_EVO_APPLY_2026-11-02.md", "r-maxtexts", True), ("bash", "find / -name x", "r-findroot", True),
                 ("bash", "find brain -name x", "r-findroot", False), ("bash", "cat > C:\\tmp\\x.py <<'EOF'\nprint('a\\\\b')\nEOF", "r-heredoc", True),
                 ("bash", "cat > x.py <<'EOF'\nprint('ab')\nEOF", "r-heredoc", False), ("glob", "GLOB **/*.py path=none", "r-glob-root", True),
                 ("glob", "GLOB **/*.py path=C:/Autotrade/brain", "r-glob-root", False), ("bash", "sleep 30 && cat out.txt", "r-wait", True),
                 ("bash", "curl https://example.com/PRN.csv -o data/PRN.part", "r-prn", True), ("bash", "python tools/mutants_fast.py tv-core", "r-heavy", True)]
        for where, text, rid, want in cases:
            got = any(r["id"] == rid for r in matches(text, where, real))
            check(f"seed {rid} {'fires' if want else 'stays quiet'} on {text.splitlines()[0][:40]!r}", got == want)
        check("every seed row has a source with a file and a born date", all(":" in r["source"] or r["source"].startswith("D") for r in real)
              and all(re.match(r"\d{4}-\d{2}-\d{2}$", r["born"]) for r in real))
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        brain = t / "brain"
        (brain / "savings").mkdir(parents=True)
        (brain / "reflexes.tsv").write_text(
            "# id\twhere\ttrigger\twarning\tsource\tborn\n"
            "r-one\tbash\tgit add (-A|\\.)(\\s|$)\tadd files by name\tx.md:1\t2026-10-01\n"
            "r-old\tbash\tnever-used-command\tan old warning\tx.md:2\t2026-01-01\n"
            "r-path\tpath\tlimits\\.toml\treal money\tx.md:3\t2026-10-01\n", encoding="utf-8")
        now = datetime.datetime(2026, 11, 5, 12, 0).timestamp()
        ev = {"tool_name": "Bash", "tool_input": {"command": "git add -A"}, "session_id": "s1"}
        out = hook(ev, brain, now)
        check("a matching Bash command answers with additionalContext that names the warning and the scar",
              out and out["hookSpecificOutput"]["hookEventName"] == "PreToolUse" and "add files by name" in out["hookSpecificOutput"]["additionalContext"]
              and "x.md:1" in out["hookSpecificOutput"]["additionalContext"])
        check("the fire is logged", (brain / "_reflex" / "fired.tsv").is_file() and "r-one\ts1\tBash" in (brain / "_reflex" / "fired.tsv").read_text())
        check("the same reflex stays quiet for the same session inside the quiet window", hook(ev, brain, now + 60) is None)
        check("it fires again after the window, and at once for another session",
              hook(ev, brain, now + QUIET_MIN * 60 + 1) is not None and hook(dict(ev, session_id="s2"), brain, now + 90) is not None)
        check("a command that matches nothing prints nothing", hook({"tool_name": "Bash", "tool_input": {"command": "ls"}, "session_id": "s1"}, brain, now) is None)
        check("a tool no reflex looks at prints nothing", hook({"tool_name": "Agent", "tool_input": {"prompt": "git add -A"}}, brain, now) is None)
        check("a Write to a matching path fires the path reflex",
              "real money" in hook({"tool_name": "Write", "tool_input": {"file_path": "C:/x/limits.toml", "content": ""}, "session_id": "s3"}, brain, now)
              ["hookSpecificOutput"]["additionalContext"])
        text, counts = rent(brain, now + 100)
        check("rent counts fires per reflex and names the never-fired", counts["r-one"][0] == 3 and "Never fired: 1 (r-old)" in text)
        cands = retire(brain, now)
        check("a reflex silent for three patience windows is a retire candidate; a firing one is not",
              [r["id"] for r, _ in cands] == ["r-old"])
        retire(brain, now, apply=True)
        left = [r["id"] for r in load(brain)]
        check("retire --apply moves the row to retired.tsv and keeps the rest",
              left == ["r-one", "r-path"] and "r-old" in (brain / "_reflex" / "retired.tsv").read_text(encoding="utf-8"))
        (brain / "savings" / "2026-11-05_x.md").write_text("- Never run `frobnicate --all` on the PC: it ate 3 GB.\n- Fine: `ls` works.\n", encoding="utf-8")
        (brain / "_me").mkdir()
        got = learn(t, brain)
        check("learn proposes a row for a scar with no reflex, and not for a token already covered",
              any(c[2] == re.escape("frobnicate --all") and c[1] == "bash" for c in got) and not any("git add" in c[2] for c in got))
        check("learn names the source line", any(c[4].endswith("2026-11-05_x.md:1") for c in got))
    print(f"{'FAIL' if fails else 'PASS'} reflex selftest: {len(fails)} failure(s)")
    return 1 if fails else 0


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--selftest":
        return selftest()
    brain = BRAIN
    if "--brain" in argv:
        i = argv.index("--brain")
        brain = Path(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    cmd, rest = argv[0], argv[1:]
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    if cmd == "hook":
        try:
            event = json.load(sys.stdin)
        except ValueError:
            return 0
        out = hook(event, brain)
        if out:
            print(json.dumps(out))
        return 0
    if cmd == "match":
        text = " ".join(rest)
        rows = load(brain)
        hits = [r for w in ("bash", "path", "read", "glob", "grep") for r in matches(text, w, rows)]
        seen = set()
        for r in hits:
            if r["id"] not in seen:
                seen.add(r["id"])
                print(f"REFLEX {r['id']}: {r['warning']} (scar: {r['source']})")
        if not hits:
            print("no reflex fires")
        return 0
    if cmd == "rent":
        print(rent(brain)[0])
        return 0
    if cmd == "retire":
        out = retire(brain, apply="--apply" in rest)
        for r, silent in out:
            print(f"{'RETIRED' if '--apply' in rest else 'CANDIDATE'} {r['id']}: silent {silent} d (born {r['born']}); {r['warning'][:70]}")
        if not out:
            print(f"nothing to retire: every reflex fired, or was born, within {WINDOWS * PATIENCE} days")
        return 0
    if cmd == "learn":
        got = learn(None, brain, code="--code" in rest)
        print("# id\twhere\ttrigger\twarning\tsource\tborn   (candidates; paste the good ones into reflexes.tsv)")
        today = datetime.date.today().isoformat()
        for c in got:
            print("\t".join((*c, today)))
        if not got:
            print("no new scars without a reflex")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
