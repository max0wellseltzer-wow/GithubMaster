"""pulse - is it alive? One table for skills, sessions, scheduled tasks and branches.

  skills    last Skill tool call / typed /name in any transcript (days ago), and how many other skills mention it
  sessions  last user/assistant message time per transcript (tail read only)
  tasks     schtasks Last Run Time / Last Result / Next Run Time (non-Microsoft tasks)
  branches  last commit date and whether merged into main, per repo given

Each row gets ALIVE / QUIET / DEAD and, for DEAD, the undo-safe next step (archive, never delete).

    python pulse.py skills [--days 60] [--top 30]
    python pulse.py sessions [--top 20]
    python pulse.py tasks
    python pulse.py branches [REPO ...]          # default C:/Autotrade
    python pulse.py --selftest
Stdlib only. Reads; changes nothing.
"""
from __future__ import annotations

import csv
import io
import json
import re
import subprocess
import sys
import tempfile
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

HOME = Path.home()
PROJECTS = HOME / ".claude" / "projects"
SKILLS = HOME / ".claude" / "skills"
SKILL_CALL = re.compile(r'"name":"Skill","input":\{"skill":"([^"]+)"')
TYPED = re.compile(r'"content":"/([a-z][\w:-]+)')
QUEUED = re.compile(r'"prompt":"/([a-z][\w:-]+)')       # a /name typed while Claude worked: a queued_command row


def state(age_days, quiet=7, dead=30) -> str:
    if age_days is None:
        return "DEAD"
    return "ALIVE" if age_days < quiet else "QUIET" if age_days < dead else "DEAD"


def skill_last_use(files) -> dict:
    last = {}
    for f in files:
        mt = f.stat().st_mtime
        try:
            fh = f.open(encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                queued = '"queued_command"' in line and '"prompt":"/' in line   # typed mid-turn (2026-10-27)
                if '"Skill"' not in line and '"content":"/' not in line and not queued:
                    continue
                for rx in (SKILL_CALL, TYPED) + ((QUEUED,) if queued else ()):
                    for m in rx.finditer(line.replace(" ", "") if rx is SKILL_CALL else line):
                        n = m.group(1).split(":")[-1]
                        last[n] = max(last.get(n, 0), mt)
    return last


def dependents(names, root: Path) -> Counter:
    c = Counter()
    for d in root.iterdir():
        if not d.is_dir():
            continue
        try:
            text = " ".join(p.read_text(encoding="utf-8", errors="replace") for p in d.glob("*.md"))
        except OSError:
            continue
        for n in names:
            if n != d.name and n in text:
                c[n] += 1
    return c


def tail_time(f: Path):
    size = f.stat().st_size
    with f.open("rb") as fh:
        fh.seek(max(0, size - 65536))
        chunk = fh.read().decode("utf-8", "replace")
    for line in reversed(chunk.splitlines()):
        if '"type":"user"' in line or '"type":"assistant"' in line or '"queued_command"' in line:
            m = re.search(r'"timestamp":"([^"]+)"', line)
            if m:
                try:
                    return datetime.fromisoformat(m.group(1).replace("Z", "+00:00")).timestamp()
                except ValueError:
                    pass
    return None


def parse_tasks(text: str) -> list:
    rows = []
    for r in csv.DictReader(io.StringIO(text)):
        name = r.get("TaskName", "")
        if not name or name.startswith("\\Microsoft") or name == "TaskName":
            continue
        rows.append((name, r.get("Last Run Time", ""), r.get("Last Result", ""), r.get("Next Run Time", "")))
    return sorted(set(rows))


def task_verdict(last_run: str, result: str) -> str:
    if result not in ("0", "267009", "267011"):  # 267009 running, 267011 never run yet
        return "FAILING"
    try:
        age = (time.time() - datetime.strptime(last_run, "%m/%d/%Y %I:%M:%S %p").timestamp()) / 86400
    except ValueError:
        return "NEVER-RAN"
    return state(age, 2, 14)


def branches(repo: str) -> list:
    def git(*a):
        return subprocess.run(["git", "-C", repo, *a], capture_output=True, text=True).stdout
    merged = {l.strip(" *") for l in git("branch", "--merged", "main").splitlines()}
    out = []
    for l in git("for-each-ref", "--format=%(refname:short)|%(committerdate:unix)", "refs/heads").splitlines():
        b, _, ts = l.partition("|")
        if b == "main" or not ts:
            continue
        age = (time.time() - int(ts)) / 86400
        out.append((b, age, b in merged))
    return out


def _selftest() -> bool:
    ok = {}
    ok["state bands"] = (state(1), state(10), state(40), state(None)) == ("ALIVE", "QUIET", "DEAD", "DEAD")
    with tempfile.TemporaryDirectory() as td:
        t = Path(td) / "a.jsonl"
        t.write_text('{"type":"assistant","message":{"content":[{"type":"tool_use","name":"Skill","input":{"skill":"guard-respect"}}]},"timestamp":"2026-10-26T10:00:00Z"}\n'
                     '{"type":"user","message":{"content":"/plugin:token-thrift now"},"timestamp":"2026-10-26T11:00:00Z"}\n', encoding="utf-8")
        last = skill_last_use([t])
        ok["Skill call and typed /name both count"] = set(last) == {"guard-respect", "token-thrift"}
        ok["tail time = last message"] = tail_time(t) == datetime.fromisoformat("2026-10-26T11:00:00+00:00").timestamp()
        with t.open("a", encoding="utf-8") as fh:
            fh.write('{"type":"attachment","attachment":{"type":"queued_command","prompt":"/momentum go","commandMode":"prompt",'
                     '"origin":{"kind":"human"},"timestamp":"2026-10-26T12:00:00Z"},"timestamp":"2026-10-26T12:00:00Z"}\n')
        ok["a /name typed while Claude worked counts, and is the last message"] = (
            "momentum" in skill_last_use([t])
            and tail_time(t) == datetime.fromisoformat("2026-10-26T12:00:00+00:00").timestamp())
        root = Path(td) / "skills"
        for n, body in (("a", "uses guard-respect"), ("b", "nothing"), ("guard-respect", "self guard-respect")):
            (root / n).mkdir(parents=True)
            (root / n / "SKILL.md").write_text(body, encoding="utf-8")
        ok["dependents exclude self"] = dependents(["guard-respect"], root)["guard-respect"] == 1
    csvt = ('"HostName","TaskName","Next Run Time","Status","Last Run Time","Last Result"\n'
            '"PC","\\AutotradeNightly","10/27/2026 2:00:00 AM","Ready","10/24/2026 2:00:01 AM","0"\n'
            '"PC","\\Microsoft\\X","N/A","Ready","N/A","0"\n'
            '"PC","\\YahooOnce","N/A","Ready","10/20/2026 11:55:00 PM","1"\n')
    rows = parse_tasks(csvt)
    ok["Microsoft tasks skipped"] = [r[0] for r in rows] == ["\\AutotradeNightly", "\\YahooOnce"]
    ok["non-zero result is FAILING"] = task_verdict(rows[1][1], rows[1][2]) == "FAILING"
    ok["bad date is NEVER-RAN"] = task_verdict("N/A", "0") == "NEVER-RAN"
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    top = int(argv[argv.index("--top") + 1]) if "--top" in argv else 30
    now = time.time()
    if argv[0] == "skills":
        days = float(argv[argv.index("--days") + 1]) if "--days" in argv else 60
        files = [f for f in PROJECTS.glob("*/*.jsonl") if f.stat().st_mtime >= now - days * 86400]
        last = skill_last_use(files)
        names = sorted(d.name for d in SKILLS.iterdir() if (d / "SKILL.md").is_file())
        dead = [n for n in names if n not in last]
        deps = dependents(dead, SKILLS)
        print(f"{len(names)} skills; used in last {days:g} days: {sum(1 for n in names if n in last)}; never: {len(dead)}")
        for n in sorted(names, key=lambda n: -last.get(n, 0))[:top]:
            age = (now - last[n]) / 86400 if n in last else None
            print(f"  {state(age):<6} {('%.1f d' % age) if age is not None else 'never':>8}  {n}")
        print("never used, fewest dependents first (archive with skill-retire; undo = move back):")
        for n in sorted(dead, key=lambda n: deps[n])[:top]:
            print(f"  DEAD   deps {deps[n]:>3}  {n}")
    elif argv[0] == "sessions":
        rows = []
        for f in PROJECTS.glob("*/*.jsonl"):
            if f.stat().st_mtime < now - 3 * 86400:
                continue
            t = tail_time(f)
            rows.append(((now - t) / 3600 if t else None, f))
        for age, f in sorted(rows, key=lambda r: r[0] if r[0] is not None else 1e9)[:top]:
            s = "ALIVE" if age is not None and age < 1 else "QUIET" if age is not None and age < 24 else "DEAD"
            print(f"  {s:<6} {('%.1f h' % age) if age is not None else '?':>8}  {f.parent.name[:25]:<25} {f.stem[:8]}")
    elif argv[0] == "tasks":
        r = subprocess.run(["schtasks", "/query", "/fo", "csv", "/v"], capture_output=True, text=True)
        for name, lr, res, nr in parse_tasks(r.stdout):
            print(f"  {task_verdict(lr, res):<9} result {res:<8} last {lr:<24} next {nr:<24} {name}")
    elif argv[0] == "branches":
        for repo in (argv[1:] if len(argv) > 1 and not argv[1].startswith("--") else ["C:/Autotrade"]):
            print(repo)
            for b, age, m in sorted(branches(repo), key=lambda r: -r[1]):
                v = "MERGED" if m else state(age, 7, 30)
                hint = "  -> archive/<branch> then delete (only if Max lists it)" if m or v == "DEAD" else ""
                print(f"  {v:<6} {age:>6.1f} d  {b}{hint}")
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
