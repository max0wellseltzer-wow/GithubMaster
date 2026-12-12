"""price - what keeping a skill, a branch or a file costs, next to what it is used for.

"Keep it, it's free" and "cut it, it's clutter" are both guesses until priced. This prices each target from this
PC's transcripts (one pass over the window) and git:

  skill    listing tokens it adds at each session start (its own line in the newest initial skill_listing, chars/4;
           0 if the listing no longer shows it) x session starts per day; Skill calls in the window; last call
  branch   commits not on main (what cutting would lose), age of its last commit, transcript lines that name it
  file     size, tokens to read it once (chars/4), Read calls on it in the window -> tokens spent reading it

  verdict  KEEP (used in the window) | CHEAP (unused, costs under 1,000 tokens a day) | PRICEY (unused, costs more)
           | AT-RISK (branch with commits not on main: cutting it loses work)

    python price.py --skill NAME [--skill NAME ...] [--branch REPO:NAME ...] [--file PATH ...] [--days 14]
    python price.py --all-skills [--days 14] [--top 25]      # every listed skill, PRICEY first
    python price.py --selftest
Stdlib only. Reads only; prices are candidates for Max, never actions.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

HOME = Path.home()
SKILLS = HOME / ".claude" / "skills"
PRICEY = 1000  # tokens a day


def scan(projects: Path, days: float, needles: list) -> dict:
    cutoff = time.time() - days * 86400
    starts, newest, newest_t = 0, "", 0.0
    calls, last, reads, named = Counter(), {}, Counter(), Counter()
    for f in projects.glob("*/*.jsonl"):
        mt = f.stat().st_mtime
        if mt < cutoff:
            continue
        for line in f.open(encoding="utf-8", errors="replace"):
            for n in needles:
                if n in line:
                    named[n] += 1
            if '"skill_listing"' in line:
                try:
                    a = json.loads(line).get("attachment") or {}
                except ValueError:
                    continue
                if a.get("type") == "skill_listing" and a.get("isInitial", True):
                    starts += 1
                    if mt >= newest_t:
                        newest, newest_t = a.get("content") or "", mt
            elif '"tool_use"' in line and ('"Skill"' in line or '"Read"' in line):
                try:
                    msg = json.loads(line)
                except ValueError:
                    continue
                for c in (msg.get("message") or {}).get("content") or []:
                    if not isinstance(c, dict) or c.get("type") != "tool_use":
                        continue
                    inp = c.get("input") or {}
                    if c.get("name") == "Skill":
                        s = str(inp.get("skill", "")).lstrip("/")
                        calls[s] += 1
                        last[s] = max(last.get(s, ""), str(msg.get("timestamp", ""))[:10])
                    elif c.get("name") == "Read":
                        reads[norm(str(inp.get("file_path", "")))] += 1
    return {"starts": starts, "listing": newest, "calls": calls, "last": last, "reads": reads, "named": named}


def norm(p: str) -> str:
    return p.replace("\\", "/").lower()


def listing_line(listing: str, name: str) -> str:
    m = re.search(rf"^- {re.escape(name)}(?::.*)?$", listing, re.M)
    return m.group(0) if m else ""


def price_skill(name: str, s: dict, days: float) -> tuple:
    tok = round(len(listing_line(s["listing"], name)) / 4, 1)
    per_day = round(tok * s["starts"] / days)
    n = s["calls"].get(name, 0)
    reads = sum(c for p, c in s["reads"].items() if p.endswith(f"/skills/{name.lower()}/skill.md"))
    v = "KEEP" if n or reads else ("PRICEY" if per_day >= PRICEY else "CHEAP")
    local = (SKILLS / name / "SKILL.md").is_file()
    return (v, "skill", name, f"{tok} tok/start x {s['starts'] / days:.1f} starts/day = {per_day} tok/day; "
                              f"{n} call(s), {reads} SKILL.md read(s), last call {s['last'].get(name, 'none in window')}"
                              + ("" if local else "; not in ~/.claude/skills (built-in or plugin: not cut here)"))


def git(repo: str, *a) -> str:
    return subprocess.run(["git", "-C", repo, *a], capture_output=True, text=True, encoding="utf-8",
                          errors="replace").stdout.strip()


def price_branch(repo: str, br: str, s: dict) -> tuple:
    ref = br if git(repo, "rev-parse", "--verify", "-q", br) else f"origin/{br}"
    if not git(repo, "rev-parse", "--verify", "-q", ref):
        return ("?", "branch", f"{repo}:{br}", "no such branch")
    ahead = git(repo, "rev-list", "--count", f"origin/main..{ref}") or "?"
    age = (time.time() - int(git(repo, "log", "-1", "--format=%ct", ref) or 0)) / 86400
    v = "AT-RISK" if ahead not in ("0", "?") else ("KEEP" if s["named"].get(br) else "CHEAP")
    return (v, "branch", f"{repo}:{br}", f"{ahead} commit(s) not on origin/main; last commit {age:.0f} days ago; "
                                         f"named on {s['named'].get(br, 0)} transcript line(s)")


def price_file(path: str, s: dict) -> tuple:
    p = Path(path)
    if not p.is_file():
        return ("?", "file", path, "no such file")
    tok = round(len(p.read_text(encoding="utf-8", errors="replace")) / 4)
    n = s["reads"].get(norm(str(p)), 0) + s["reads"].get(norm(path), 0) * (norm(str(p)) != norm(path))
    v = "KEEP" if n else ("PRICEY" if tok >= PRICEY else "CHEAP")
    return (v, "file", path, f"{p.stat().st_size:,} bytes = {tok:,} tok per read; {n} Read call(s) "
                             f"= {n * tok:,} tok spent in window")


def _selftest() -> bool:
    ok = {}
    with tempfile.TemporaryDirectory() as td:
        pr = Path(td) / "projects" / "p"
        pr.mkdir(parents=True)
        f = Path(td) / "big.md"
        f.write_text("x" * 8000, encoding="utf-8")
        lines = [{"attachment": {"type": "skill_listing", "isInitial": True, "content": "- alpha: does a thing\n- beta\n"}},
                 {"attachment": {"type": "skill_listing", "isInitial": True, "content": "- alpha: does a thing\n- beta\n"}},
                 {"timestamp": "2026-10-20T01:00:00Z", "message": {"content": [
                     {"type": "tool_use", "name": "Skill", "input": {"skill": "alpha"}}]}},
                 {"message": {"content": [{"type": "tool_use", "name": "Read", "input": {"file_path": str(f)}}]}},
                 {"note": "see branch feat/x here"}]
        (pr / "s.jsonl").write_text("\n".join(json.dumps(l) for l in lines), encoding="utf-8")
        s = scan(Path(td) / "projects", 30, ["feat/x"])
        a, b = price_skill("alpha", s, 1), price_skill("beta", s, 1)
        ok["two initial listings counted"] = s["starts"] == 2
        ok["called skill -> KEEP, last date"] = a[0] == "KEEP" and "2026-10-20" in a[3]
        ok["listing tokens from its own line"] = "5.2 tok/start" in a[3]
        ok["unused cheap skill -> CHEAP"] = b[0] == "CHEAP" and "1.5 tok/start" in b[3]
        ok["skill not in listing costs 0"] = "0.0 tok/start" in price_skill("gamma", s, 1)[3]
        ok["read file -> KEEP with tokens spent"] = price_file(str(f), s)[0] == "KEEP" and "2,000 tok spent" in price_file(str(f), s)[3]
        ok["branch name mention counted"] = s["named"]["feat/x"] == 1
        sk = dict(s, reads=Counter({"c:/users/max/.claude/skills/beta/skill.md": 1}))
        ok["SKILL.md read counts as use"] = price_skill("beta", sk, 1)[0] == "KEEP"
        big = dict(s, starts=1000)  # 1.5 tok x 1000 starts/day = 1,500 >= PRICEY
        ok["unused skill listed often -> PRICEY"] = price_skill("beta", big, 1)[0] == "PRICEY"
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--selftest" in argv:
        return 0 if _selftest() else 1
    vals = lambda k: [argv[i + 1] for i, a in enumerate(argv) if a == k and i + 1 < len(argv)]
    days = float((vals("--days") or [14])[0])
    skills, branches, files = vals("--skill"), [b.rsplit(":", 1) for b in vals("--branch")], vals("--file")
    if not (skills or branches or files or "--all-skills" in argv):
        print(__doc__)
        return 2
    s = scan(HOME / ".claude" / "projects", days, [b for _, b in branches])
    if "--all-skills" in argv:
        skills = re.findall(r"^- ([\w.:-]+?)(?::\s|$)", s["listing"], re.M)
    rows = [price_skill(n, s, days) for n in skills] + [price_branch(r, b, s) for r, b in branches] + \
           [price_file(p, s) for p in files]
    order = ("AT-RISK", "PRICEY", "CHEAP", "KEEP", "?")
    rows.sort(key=lambda r: (order.index(r[0]), -float(re.search(r"= ([\d,]+) tok", r[3]).group(1).replace(",", ""))
                             if re.search(r"= ([\d,]+) tok", r[3]) else 0))
    top = int((vals("--top") or [len(rows)])[0])
    for v, kind, name, note in rows[:top]:
        print(f"{v:<8} {kind:<6} {name:<34} {note}")
    print(f"{s['starts']} session starts in {days:g} days; " + ", ".join(f"{k} {n}" for k, n in Counter(r[0] for r in rows).items()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
