"""weeklyGHM - one page for the owner, in plain words: what landed this week, what is waiting on him, how sessions
are going. On command. Writes one markdown file (weekly.md in the repo, or --out) and nothing else. Never refuses:
a part it cannot read (no network, no gh, no transcripts) is named on the page and the rest is still written.

    python <GithubMaster>/loadout/weeklyGHM.py <repo>              # writes <repo>/weekly.md, prints its path
    python <GithubMaster>/loadout/weeklyGHM.py <repo> --out page.md --days 7
    python <GithubMaster>/loadout/weeklyGHM.py --selftest

Where it reads. Landed: git log of master (local, works offline). Waiting: open pull requests through `gh api` (REST
only), handoff lines in workshop/vaults/perm handoffs/, and the pieces sleep.rent proposes for removal (its night list). Sessions: scoreGHM.py's own board, not recounted here,
and what run.cpu (`ghm cpu score`) and dupes.graph (its question before something new) say of their own refusals.
Agents: each bounded agent's receipt (workshop/agents/receipts/, what it moved), and the counts agentsGHM.py measures
that only the owner can lower (UNDONE.md items waiting on him, ASKED.md asks answered partly or not, vows still owed).
Health: doctorGHM on this repo and on each workspace fleetGHM counts as the fleet, one line each with its first fault.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
REMOTE = re.compile(r"github\.com[:/]+([^/\s]+)/([^/\s]+?)(?:\.git)?/?\s*$")
MERGE = re.compile(r"Merge pull request #(\d+)\b")
NEEDS_MAX = re.compile(r"still waiting on your|waiting on (you|max)|needs max|needs your|your (yes|no|ok|call)\b", re.I)


def run(cmd: list[str], cwd: Path) -> str:
    done = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    if done.returncode:
        raise RuntimeError((done.stderr or done.stdout).strip()[:200] or f"exit {done.returncode}")
    return done.stdout


def slug_of(url: str) -> str | None:
    found = REMOTE.search(url.strip())
    return f"{found.group(1)}/{found.group(2)}" if found else None


def repo_slug(repo: Path) -> str:
    """OWNER/NAME of this repo on GitHub. None is an error: until 2026-12-24 it was GithubMaster's, so the page of a
    repo with no GitHub remote listed GithubMaster's open pull requests as waiting there."""
    try:
        found = slug_of(run(["git", "remote", "get-url", "origin"], repo))
    except Exception:
        found = None
    if not found:
        raise RuntimeError("this repo has no GitHub remote named origin")
    return found


def plain_lines(raw: str) -> list[str]:
    """One plain line per change from `--format=%s%x1f%b%x1e`: a merge shows its PR title and number."""
    lines = []
    for record in raw.split("\x1e"):
        subject, _, body = record.strip().partition("\x1f")
        subject = subject.strip()
        if not subject:
            continue
        merged = MERGE.match(subject)
        title = next((b.strip() for b in body.splitlines() if b.strip()), "") if merged else ""
        lines.append(f"{title} (PR {merged.group(1)})" if merged and title else subject)
    return lines


def main_branch(repo: Path) -> str:
    """The branch work lands on: what origin calls its own, else main or master, at origin first."""
    for ref in ("origin/HEAD", "origin/master", "origin/main", "master", "main"):
        if subprocess.run(["git", "rev-parse", "--verify", "-q", ref], cwd=repo, capture_output=True).returncode == 0:
            return ref
    return "HEAD"


def read_log(repo: Path, days: int) -> list[str]:
    ref = main_branch(repo)
    out = run(["git", "log", ref, "--first-parent", f"--since={days} days ago", "--format=%s%x1f%b%x1e"], repo)
    return plain_lines(out)


def read_prs(repo: Path) -> list[dict]:
    """Open, not-draft pull requests, each with ci: 'green', 'not green' or 'unknown'."""
    slug = repo_slug(repo)
    prs = []
    for n in range(1, 100):
        chunk = json.loads(run(["gh", "api", f"repos/{slug}/pulls?state=open&per_page=100&page={n}"], repo))
        prs += chunk
        if len(chunk) < 100:
            break
    for pr in prs:
        try:
            runs = json.loads(run(["gh", "api", f"repos/{slug}/commits/{pr['head']['sha']}/check-runs?per_page=100"], repo))["check_runs"]
            pr["ci"] = "none" if not runs else "unknown" if all(r.get("conclusion") == "skipped" for r in runs) else ("green" if all(r.get("conclusion") in ("success", "skipped", "neutral")
                                                                  for r in runs) else "not green")
        except Exception:
            pr["ci"] = "unknown"
    return prs


def read_handoffs(repo: Path, newest: int = 2) -> list[str]:
    files = sorted((repo / "workshop" / "vaults" / "perm handoffs").glob("20*.md"))[-newest:]
    return [f"{line.strip(' -*>')[:160]} ({f.name[:10]})" for f in files
            for line in f.read_text(encoding="utf-8", errors="replace").splitlines() if NEEDS_MAX.search(line)]


def read_score(repo: Path) -> list[str]:
    import scoreGHM, usageGHM
    paths = [p for folder in usageGHM.project_dirs(repo) for p in folder.glob("*.jsonl")]
    if not paths:
        raise RuntimeError("no session transcripts found for this repo")
    return scoreGHM.board(scoreGHM.scored(paths, usageGHM.stubs(repo)), 8)


def read_rent(repo: Path) -> list[str]:
    """The pieces sleep.rent proposes for removal: ghm-night/rent.txt in the git folder, without its heading."""
    listed = Path(run(["git", "rev-parse", "--absolute-git-dir"], repo).strip()) / "ghm-night" / "rent.txt"
    return [line.strip() for line in listed.read_text(encoding="utf-8").splitlines()[1:] if line.strip()] if listed.is_file() else []


def read_grades(repo: Path) -> list[str]:
    """What the pieces that refuse things say of themselves: run.cpu's verdict on this PC, and how often dupes.graph's question
    about something new changed anything in this repo. Nothing from one that never ran."""
    out, said = [], run([sys.executable, "-B", str(HERE / "kits/limit/run/run.cpu/run_cpu.py"), "score"], repo).splitlines()
    if " 0 hooks" not in said[0]:
        out.append(f"Sessions taking turns on this PC (run.cpu): {said[-1]}.")
    kept = Path(run(["git", "rev-parse", "--absolute-git-dir"], repo).strip()) / "dupes-asked.json"
    asked = json.loads(kept.read_text(encoding="utf-8")) if kept.is_file() else []
    if asked:
        made = sum(key.endswith(" =") for key in asked)
        out.append(f"Before something new was made, sessions were shown what exists {len(asked)} times (the last 200 are kept). "
                   f"{made} times they made it anyway.")
    return out


AGENT_WORDS = {"undone.waits_max": "items in UNDONE.md wait on you",
               "asked.open": "of your asks in ASKED.md are answered partly or not at all",
               "vows.owed": "written promises (vows) are still owed their measurement"}


def agents_tool(repo: Path):
    """workshop/agents/agentsGHM.py of the repo read (this GithubMaster's when that repo has none), loaded by its path."""
    import importlib.util
    path = repo / "workshop" / "agents" / "agentsGHM.py"
    path = path if path.is_file() else HERE.parent / "workshop" / "agents" / "agentsGHM.py"
    spec = importlib.util.spec_from_file_location("agentsGHM", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_agents(repo: Path, measured: dict | None = None) -> list[str]:
    """One line per agent receipt (what it moved, from before to after), then the counts only the owner can lower.
    `measured` stands in for agentsGHM's own meters in the selftest."""
    out = []
    for path in sorted((repo / "workshop" / "agents" / "receipts").glob("*.json")):
        try:
            rec = json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            continue
        before, after = rec.get("before") or {}, rec.get("after") or {}
        moved = [f"{key} {before[key].get('value')} to {after[key].get('value')}" for key in rec.get("targets") or {}
                 if isinstance(before.get(key), dict) and isinstance(after.get(key), dict)]
        out.append(f"Agent {rec.get('agent', path.stem)} ended {rec.get('status', 'with no status')}"
                   + (f" ({'; '.join(moved)})" if moved else "") + (f", on {rec['branch']}" if rec.get("branch") else "") + ".")
    if measured is None:
        tool = agents_tool(repo)
        measured = tool.measure(list(AGENT_WORDS), tool.context(repo))
    for key, words in AGENT_WORDS.items():
        value = (measured.get(key) or {}).get("value")
        if value:
            out.append(f"{value} {words}.")
    return out


def doctor_line(name: str, said: str) -> str | None:
    """doctorGHM's answer as one plain line: None for an alive workspace, else its fault count and the first fault."""
    lines = said.strip().splitlines()
    found = re.search(r":\s*(\d+) faults?", lines[0]) if lines else None
    if not found:
        return None if lines and re.search(r"\balive\b", lines[0]) else f"{name}: the doctor gave no answer"
    first = next((" ".join(l.split()) for l in lines[1:] if l.startswith(" ") and not l.split()[0] == "resting"), "")
    return f"{name}: {found.group(1)} fault{'s' if found.group(1) != '1' else ''}" + (f" (first: {first[:140]})" if first else "")


def read_health(repo: Path, folders: list | None = None, doctor=None) -> list[str]:
    """Is each workspace alive: doctorGHM on this repo and on every folder fleetGHM counts as the fleet (the workspaces
    ghm tracks, else the repos beside this one), at most 12. Reads only. `folders` and `doctor` stand in for the selftest."""
    if folders is None:
        import fleetGHM
        folders = [f for f in fleetGHM.fleet_of([]) if Path(f).resolve() != repo.resolve()]
    doctor = doctor or (lambda folder: subprocess.run([sys.executable, "-B", str(HERE / "doctorGHM.py"), str(folder)],
                                                      capture_output=True, text=True, encoding="utf-8", errors="replace",
                                                      timeout=120).stdout)
    seen = [Path(f) for f in [repo, *folders][:12]]
    bad = [line for line in (doctor_line(p.name or str(p), doctor(p)) for p in seen) if line]
    return bad or [f"All {len(seen)} workspace{'s' if len(seen) != 1 else ''} the doctor looked at are alive."]


def part(read, *args):
    """(value, None) or (None, why): one unreadable part never stops the page."""
    try:
        return read(*args), None
    except BaseException as error:      # noqa: BLE001 - a missing gh is FileNotFoundError, a bad key is anything
        return None, str(error) or type(error).__name__


def sentence(rows: list[str]) -> str:
    """Plain words from the scoreboard's table rows (| week | sessions | one goal % | ...)."""
    cells = [[c.strip() for c in r.strip("|").split("|")] for r in rows if re.match(r"\| \d{4}-\d\d-\d\d \|", r)]
    cells = [c for c in cells if len(c) > 2]
    if not cells:
        return "There are no dated sessions yet."
    def counts(c):
        n = int(c[1])
        return n, round(int(c[2].rstrip("%")) * n / 100)
    n, one = counts(cells[-1])
    text = f"This week {n} session{'s' if n != 1 else ''}; {one} of {n} had one clear goal"
    if len(cells) > 1:
        m, was = counts(cells[-2])
        text += f", against {was} of {m} the last week with sessions"
        if min(n, m) < 5:
            text += ". With so few sessions the comparison means little"
    return text + "."


def page(log, prs, handoffs, score, days: int = 7, rent=((), None), grades=((), None), agents=((), None),
         health=((), None)) -> str:
    """Each argument is (value, why-not). Plain short sentences."""
    out = ["# Your week", "", "## What landed this week", ""]
    if log[1]:
        out.append(f"I could not read what landed. ({log[1]})")
    elif not log[0]:
        out.append(f"Nothing landed on the main branch in the last {days} days.")
    else:
        out += [f"{len(log[0])} change{'s' if len(log[0]) != 1 else ''} landed in the last {days} days.", ""]
        out += [f"- {s}" for s in log[0]]
    out += ["", "## What is waiting on you", ""]
    if prs[1]:
        out.append(f"I could not read the open pull requests. ({prs[1]})")
    else:
        mine = [p for p in prs[0] if not p.get("draft")]
        for p in mine:
            ci = {"green": "The checks are green. It waits for your merge.", "not green": "The checks are not green yet.",
                  "unknown": "I could not tell if the checks are green.",
                  "none": "GitHub runs no checks (no Actions): the local gate is its proof."}[p["ci"]]
            out.append(f"- Pull request {p['number']}: {p['title']}. {ci}")
        if not mine:
            out.append("No open pull request is waiting on you.")
    if handoffs[1]:
        out.append(f"I could not read the handoffs. ({handoffs[1]})")
    else:
        out += [f"- From a handoff: {line}" for line in handoffs[0]]
        if not handoffs[0]:
            out.append("No handoff asks for you.")
    if rent[1]:
        out.append(f"I could not read which pieces have no proof. ({rent[1]})")
    elif rent[0]:
        many = "s have no fresh proof that they help" if len(rent[0]) != 1 else " has no fresh proof that it helps"
        out += ["", f"{len(rent[0])} installed piece{many}. "
                "Nothing was removed; you decide.", ""] + [f"- {line}" for line in rent[0]]
    if agents[1]:
        out.append(f"I could not read the agents' receipts. ({agents[1]})")
    elif agents[0]:
        out += ["", "From the agents and the lists only you can shorten:", ""] + [f"- {line}" for line in agents[0]]
    out += ["", "## How sessions are going", ""]
    if score[1]:
        out.append(f"I could not read the sessions. ({score[1]})")
    else:
        rows = score[0]
        out += [sentence(rows), ""]
        out.append(rows[-1] if rows and rows[-1].startswith("Week of") else "Only one week has sessions so far, so there is nothing to compare.")
        out += ["", "Full table:", ""] + rows[2:-2] if len(rows) > 3 and rows[-1].startswith("Week of") else []
    if grades[1]:
        out += ["", f"I could not read how the guards grade themselves. ({grades[1]})"]
    elif grades[0]:
        out += [""] + [f"- {line}" for line in grades[0]]
    if health[1]:
        out += ["", "## Are the workspaces alive", "", f"I could not ask the doctor. ({health[1]})"]
    elif health[0]:
        out += ["", "## Are the workspaces alive", ""] + [f"- {line}" for line in health[0]]
    return "\n".join(out) + "\n"


def selftest() -> int:
    problems = []
    log = (["Merge PR 152: exam freeze", "Fix the gate"], None)
    prs = ([{"number": 9, "title": "Add a page", "draft": False, "ci": "green"},
            {"number": 10, "title": "Half done", "draft": True, "ci": "green"}], None)
    hand = (["Still waiting on your yes or no (2026-12-01)"], None)
    score = (["Scoreboard", "", "| h |", "|---|", "| 2026-11-23 | 1 | 100% | 0% | 0% | 0% | 0 | 0 | 0 |", "| 2026-11-30 | 4 | 50% | 0% | 0% | 0% | 0 | 0 | 0 |", "",
              "Week of 2026-11-30 against week of 2026-11-23: one goal 50% (was 100%)."], None)
    text = page(log, prs, hand, score)
    raw = "Merge pull request #168 from o/claude/x\x1f\nAdd the weekly page\n\nmore\x1e" "Plain fix\x1f\x1e"
    if plain_lines(raw) != ["Add the weekly page (PR 168)", "Plain fix"]:
        problems.append(f"merge titles came out {plain_lines(raw)}")
    if "2 changes landed in the last 7 days." not in text:
        problems.append("the count of changes is missing")
    if slug_of("git@github.com:me/Repo.git") != "me/Repo" or slug_of("https://github.com/me/Repo") != "me/Repo":
        problems.append("the slug was not read from the remote url")
    if "This week 4 sessions; 2 of 4 had one clear goal, against 1 of 1" not in text or "means little" not in text:
        problems.append("the plain sentence is missing")
    # a fake `run`, not a fake `gh` script on PATH: Windows cannot run a #!/bin/sh file and found the real gh (CI, PR 193)
    def fake_run(cmd, cwd):
        if cmd[0] != "gh":
            return "https://github.com/me/Repo.git"
        url = cmd[-1]
        if url.endswith("&page=1"):
            return json.dumps([{"number": i, "head": {"sha": "s"}} for i in range(100)])
        if url.endswith("&page=2"):
            return json.dumps([{"number": i, "head": {"sha": "s"}} for i in range(100, 120)])
        return '{"check_runs": []}'
    global run
    real_run, run = run, fake_run
    try:
        got = part(read_prs, Path("."))
    finally:
        run = real_run
    if got[1] or len(got[0]) != 120:
        problems.append(f"paging read {len(got[0] or [])} pull requests, not 120 ({got[1]})")
    for want in ("- Merge PR 152: exam freeze", "- Pull request 9: Add a page. The checks are green. It waits for your merge.",
                 "From a handoff: Still waiting on your yes or no", "one goal 50% (was 100%)"):
        if want not in text:
            problems.append(f"the page does not say {want!r}")
    if "Half done" in text:
        problems.append("a draft pull request was listed")
    if "no fresh proof" in text:
        problems.append("a week with no list from sleep.rent speaks of one")
    with_rent = page(log, prs, hand, score, rent=(["old_piece: no receipt"], None))
    if "1 installed piece has no fresh proof" not in with_rent or "- old_piece: no receipt" not in with_rent:
        problems.append("the pieces sleep.rent proposes are not on the page")
    import tempfile
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp)
        subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], capture_output=True)
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty",
                        "--no-verify", "-m", "Made it"], cwd=repo, capture_output=True)
        if part(read_log, repo, 7) != (["Made it"], None):
            problems.append(f"a repo whose branch is main was not read: {part(read_log, repo, 7)}")
        if "no GitHub remote" not in str(part(read_prs, repo)[1]):
            problems.append("a repo with no GitHub remote was given another repo's pull requests")
        none = read_rent(repo)
        (repo / ".git" / "ghm-night").mkdir()
        (repo / ".git" / "ghm-night" / "rent.txt").write_text("Proposed for removal:\na: no receipt\nb: old\n", encoding="utf-8")
        if none != [] or read_rent(repo) != ["a: no receipt", "b: old"]:
            problems.append(f"sleep.rent's list was read as {none} and {read_rent(repo)}")
        import os
        before = os.environ.get("GHM_DATA")
        os.environ["GHM_DATA"] = str(repo / "data")
        quiet = read_grades(repo)
        (repo / "data").mkdir(exist_ok=True)
        (repo / "data" / "cpu.json").write_text('{"score": {"hooks": 5, "since": 1, "kinds": {"file": {"refused": 2, "right": 2}}}}', encoding="utf-8")
        (repo / ".git" / "dupes-asked.json").write_text('["s1 lib", "s1 lib2 ="]', encoding="utf-8")
        said = page(log, prs, hand, score, grades=part(read_grades, repo))
        os.environ.pop("GHM_DATA") if before is None else os.environ.update(GHM_DATA=before)
        if quiet or "EARNS ITS PLACE: 2 collisions stopped." not in said or "exists 2 times" not in said or "1 times they made it" not in said:
            problems.append(f"the guards' own grades came out {quiet} and {said[-400:]!r}")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        folder = Path(tmp) / "workshop" / "agents" / "receipts"
        folder.mkdir(parents=True)
        (folder / "wake.json").write_text(json.dumps({"agent": "wake", "status": "DONE", "branch": "agents/wake-1",
            "targets": {"ladder.p3plus": [">=", 75]}, "before": {"ladder.p3plus": {"value": 15}},
            "after": {"ladder.p3plus": {"value": 80}}}), encoding="utf-8")
        (folder / "broken.json").write_text("{", encoding="utf-8")
        said = page(log, prs, hand, score, agents=part(read_agents, Path(tmp), {"undone.waits_max": {"value": 165},
                                                                              "asked.open": {"value": 0}}))
        for want in ("- Agent wake ended DONE (ladder.p3plus 15 to 80), on agents/wake-1.", "- 165 items in UNDONE.md wait on you."):
            if want not in said:
                problems.append(f"the agents part does not say {want!r}")
        if "ASKED.md" in said or "broken" in said:
            problems.append("a zero count or an unreadable receipt reached the page")
    told = {"a": ".: 1 faults\n    tool        RTK is off\n", "b": "../b: alive\n",
            "c": "../c: 7 faults\n    resting     18 hooks off\n    differs     guard.py is older\n"}
    well = page(log, prs, hand, score, health=part(read_health, Path("a"), ["b", "c"], lambda p: told[p.name]))
    for want in ("## Are the workspaces alive", "- a: 1 fault (first: tool RTK is off)",
                 "- c: 7 faults (first: differs guard.py is older)"):
        if want not in well:
            problems.append(f"the health part does not say {want!r}")
    if "- b:" in well or read_health(Path("b"), [], lambda p: told[p.name]) != ["All 1 workspace the doctor looked at are alive."]:
        problems.append("an alive workspace was listed, or all-alive was not said")
    bad = page(log, (None, "gh failed"), hand, (None, "no transcripts"))
    for want in ("I could not read the open pull requests. (gh failed)", "I could not read the sessions.", "- Merge PR 152"):
        if want not in bad:
            problems.append(f"with parts unreadable the page does not say {want!r}")
    if NEEDS_MAX.search("all done") or not NEEDS_MAX.search("Needs Max to merge"):
        problems.append("the handoff marker is wrong")
    if part(read_prs, Path("/nonexistent-dir"))[1] is None:
        problems.append("an unreadable gh was not reported")
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("WEEKLY " + ("FAILED" if problems else "OK"))
    return 1 if problems else 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        return selftest()
    ap = argparse.ArgumentParser(description="one plain-words page: what landed, what waits on you, how sessions go")
    ap.add_argument("repo", nargs="?", default=".")
    ap.add_argument("--out", help="the page's file (default: <repo>/weekly.md)")
    ap.add_argument("--days", type=int, default=7)
    a = ap.parse_args()
    repo = Path(a.repo).resolve()
    text = page(part(read_log, repo, a.days), part(read_prs, repo), part(read_handoffs, repo), part(read_score, repo), a.days, part(read_rent, repo), part(read_grades, repo),
                part(read_agents, repo), part(read_health, repo))
    out = Path(a.out) if a.out else repo / "weekly.md"
    out.write_text(text, encoding="utf-8")
    print(out.as_posix())
    return 0


if __name__ == "__main__":
    sys.exit(main())
