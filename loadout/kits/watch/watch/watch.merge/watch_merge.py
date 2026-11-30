"""Stop and UserPromptSubmit hook: can the owner merge the PR now? Answered by code, from what GitHub and git say.

    Stop, UserPromptSubmit hook:  python -S -B .claude/hooks/watch_merge.py
    python watch_merge.py --selftest

A PR that is ready waits until someone notices; a PR that is not ready gets merged early. This hook checks 7 things:
  1. committed      `git status --porcelain` is empty
  2. pushed         HEAD is the upstream commit
  3. PR open        an open PR has this branch as head (the `gh` CLI, 15 seconds per call at most)
  4. no conflicts   GitHub calls it mergeable (unknown while GitHub is still computing: wait)
  5. CI             every check run on HEAD passed, was skipped or is neutral. Runs GitHub never started for
                    billing ("spending limit", "payments have failed") do not block: CI did not run, it is said so.
                    A run still going: wait. A run that failed on the code: Claude fixes it first.
  6. no workers     no background agent or command the session started is still running (read from the transcript)
  7. owner first    no other 👉 YOU item is open in owner-todo.json (the owner.todo piece), except ones about merging
At Stop, when all 7 hold, the owner is shown, once per HEAD commit, the numbered steps to merge (with "Ready for
review" first when the PR is a draft). A prompt like "can I merge", "merge yet?", "ready to merge?" or "do I
merge" gets the whole checklist, each line ✅, ⏳ (wait) or ❌ with who fixes it, for Claude to pass on as is.
State: watch-merge.json in the git folder. Never blocks; at Stop silent unless ready; silent without `gh` or a
github.com remote, and on any error.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

STATE, GOOD, TAIL = "watch-merge.json", ("success", "skipped", "neutral"), 2 * 1024 * 1024
REMOTE = re.compile(r"github\.com[:/]([\w.-]+)/([\w.-]+?)(?:\.git)?/?$")
BILLING = re.compile(r"spending limit|payments have failed", re.I)
ASKS = re.compile(r"\b(can (i|we) merge|merge (it )?(yet|now)|ready to merge|(do|should) (i|we) merge|"
                  r"time to merge|is it mergeable)\b", re.I)
STARTED = re.compile(r"agentId: ([0-9a-z]{8,})|running in background with ID: ([0-9a-z]{6,})")
ENDED = re.compile(r"<task-id>([0-9a-z]{6,})</task-id>")
OK, WAIT, NO = "✅", "⏳", "❌"

gh = kit.gh                                               # a selftest replaces this name


def asked(args: list):
    """gh's answer as JSON, None when empty or not JSON."""
    try:
        return json.loads(gh(args) or "null")
    except ValueError:
        return None


def workers(ev: dict) -> int:
    """Background agents and commands the session started that have not reported back (transcript's last 2 MB)."""
    try:
        with open(str(ev.get("transcript_path")), "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - TAIL))
            text = f.read().decode("utf-8", "replace")
    except OSError:
        return 0
    started = {a or b for a, b in STARTED.findall(text)}
    return len(started - set(ENDED.findall(text)))


def owner_items(top) -> list:
    """Open 👉 YOU items (owner.todo's state) that are not about merging."""
    items = kit.load(top, "owner-todo.json").get("items", [])
    return [i for i in items if isinstance(i, dict) and not i.get("done") and "merge" not in str(i.get("text")).lower()]


def ci(owner: str, repo: str, head: str, top) -> tuple:
    """(mark, line) for check runs on HEAD."""
    runs = asked(["api", f"repos/{owner}/{repo}/commits/{head}/check-runs?per_page=100"])
    if not isinstance(runs, dict) or not isinstance(runs.get("check_runs"), list):
        return WAIT, "CI: GitHub did not answer: ask again in a minute"
    runs = [r for r in runs["check_runs"] if isinstance(r, dict)]
    if not runs:
        if (Path(top) / ".github" / "workflows").is_dir():
            return WAIT, "CI: not started yet: wait a minute"
        return OK, "CI: this repo has none"
    going = [r for r in runs if r.get("status") != "completed"]
    if going:
        return WAIT, f"CI: {len(going)} of {len(runs)} jobs still running: wait"
    failed = [r for r in runs if r.get("conclusion") not in GOOD]
    if not failed:
        return OK, f"CI: {len(runs)} jobs passed"
    notes = asked(["api", f"repos/{owner}/{repo}/check-runs/{failed[0].get('id')}/annotations"])
    notes = " ".join(str(n.get("message")) for n in notes if isinstance(n, dict)) if isinstance(notes, list) else ""
    if BILLING.search(notes):
        return OK, "CI: did not run (GitHub Actions billing), so not a code failure; the local checks are the proof"
    return NO, f"CI: {len(failed)} of {len(runs)} jobs failed, first: {failed[0].get('name')}: Claude fixes it"


def check(top, ev: dict) -> tuple:
    """(rows, pr): rows are (mark, line) for the checklist; pr is the open PR's dict or None."""
    rows, pr = [], None
    dirty = [ln for ln in kit.git(top, "status", "--porcelain").splitlines() if ln.strip()]
    rows.append((NO, f"committed: {len(dirty)} files are not: Claude commits them") if dirty else (OK, "committed"))
    head = kit.git(top, "rev-parse", "HEAD").strip()
    pushed = kit.git(top, "rev-parse", "@{upstream}").strip()
    rows.append((OK, "pushed") if head and head == pushed else (NO, "pushed: not all commits are: Claude pushes"))
    found = REMOTE.search(kit.git(top, "remote", "get-url", "origin").strip())
    branch = kit.git(top, "rev-parse", "--abbrev-ref", "HEAD").strip()
    if found and branch not in ("", "HEAD"):
        owner, repo = found.group(1), found.group(2)
        pulls = asked(["api", f"repos/{owner}/{repo}/pulls?head={owner}:{branch}&state=open"])
        if isinstance(pulls, list) and pulls and isinstance(pulls[0], dict):
            pr = asked(["api", f"repos/{owner}/{repo}/pulls/{pulls[0].get('number')}"])
            pr = pr if isinstance(pr, dict) else None
        if pr is None:
            rows.append((NO, f"PR open: none for {branch}: Claude opens one"))
        else:
            rows.append((OK, f"PR open: #{pr.get('number')}" + (" (a draft)" if pr.get("draft") else "")))
            rows.append({True: (OK, "no conflicts"), False: (NO, "no conflicts: there are: tell Claude \"fix conflicts\"")}
                        .get(pr.get("mergeable"), (WAIT, "no conflicts: GitHub is still checking: ask again in a minute")))
            rows.append(ci(owner, repo, head, top) if head == pushed else (WAIT, "CI: waits for the push"))
    else:
        rows.append((NO, "PR open: no github.com origin or no branch"))
    running = workers(ev)
    rows.append((WAIT, f"no workers: {running} still running: wait for them") if running else (OK, "no workers running"))
    left = owner_items(top)
    rows.append((NO, f"owner first: {len(left)} other 👉 YOU items open: ask \"my todo\"") if left else
                (OK, "no other 👉 YOU items open"))
    return rows, pr


def steps(pr: dict) -> str:
    out = [f"Open {pr.get('html_url')}"] + (['Click "Ready for review" (it is a draft)'] if pr.get("draft") else [])
    out += ['Click "Merge pull request", then "Confirm merge"', 'Tell Claude "merged"']
    return "\n".join(f"  {n}. {s}" for n, s in enumerate(out, 1))


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    if ev.get("hook_event_name") == "UserPromptSubmit":
        if not ASKS.search(str(ev.get("prompt") or "")):
            return None
        rows, pr = check(top, ev)
        ready = all(m == OK for m, _ in rows)
        text = "\n".join(f"{m} {line}" for m, line in rows)
        head = f"YES, merge PR #{pr.get('number')} now:" if ready else "NOT YET:"
        body = f"[merge.ready] {head}\n{text}" + (f"\nSteps:\n{steps(pr)}" if ready else "")
        return kit.context("UserPromptSubmit", body + "\nGive the owner this checklist as it is, then do the ❌ items "
                                                       "that are Claude's.")
    # Stop: speak once per commit, only when ready; the cheap local checks go first
    head = kit.git(top, "rev-parse", "HEAD").strip()
    state = kit.load(top, STATE)
    if not head or head in state.get("told", []) or head != kit.git(top, "rev-parse", "@{upstream}").strip():
        return None
    rows, pr = check(top, ev)
    if not pr or any(m != OK for m, _ in rows):
        return None
    state["told"] = (state.get("told", []) + [head])[-50:]
    kit.save(top, STATE, state)
    return {"systemMessage": f"👉 YOU: PR #{pr.get('number')} is ready to merge.\n{steps(pr)}"}


def selftest() -> int:
    global gh
    top, bad, real = kit.sandbox(), [], gh
    remote = Path(str(top) + "-remote.git")
    kit.git(top, "init", "--bare", "-q", str(remote))
    kit.git(top, "remote", "add", "origin", str(remote))
    kit.git(top, "push", "-q", "-u", "origin", "HEAD:feat")
    kit.git(top, "checkout", "-q", "-B", "feat", "--track", "origin/feat")
    kit.git(top, "remote", "set-url", "--push", "origin", str(remote))
    # origin's fetch url is what is read for owner/repo: point it at github, keep the upstream ref already fetched
    kit.git(top, "config", "remote.origin.url", "https://github.com/acme/app.git")
    head = kit.git(top, "rev-parse", "HEAD").strip()
    answers = {}
    gh = lambda args: next((v for k, v in answers.items() if k in args[-1]), "")  # noqa: E731
    pr = {"number": 12, "html_url": "https://github.com/acme/app/pull/12", "mergeable": True, "draft": True}
    answers.update({"pulls?head=acme:feat": json.dumps([{"number": 12}]), "pulls/12": json.dumps(pr),
                    "check-runs?": json.dumps({"check_runs": [
                        {"status": "completed", "conclusion": "success"},
                        {"status": "completed", "conclusion": "skipped"}]})})
    log = Path(str(top) + "-t.jsonl")                     # outside the repo: inside, it would make the tree dirty
    log.write_text("", encoding="utf-8")
    ev = {"cwd": str(top), "hook_event_name": "Stop", "transcript_path": str(log)}
    ask = dict(ev, hook_event_name="UserPromptSubmit", prompt="ok can I merge yet?")
    said = lambda e: str((reply(e) or {}).get("systemMessage") or  # noqa: E731
                         (reply(e) or {}).get("hookSpecificOutput", {}).get("additionalContext") or "")
    got = said(ev)
    bad += [f"ready PR not told: {got}"] * ("PR #12 is ready to merge" not in got or "1. Open https://github.com/"
                                            "acme/app/pull/12" not in got or "Ready for review" not in got)
    bad += ["told twice for one commit"] * (reply(ev) is not None)
    got = said(ask)
    bad += [f"ask not answered yes: {got}"] * ("YES, merge PR #12" not in got or got.count(OK) != 7)
    bad += ["other prompt answered"] * (reply(dict(ask, prompt="merge these two lists")) is not None)
    kit.save(top, STATE, {})
    # billing: failed runs that never started do not block
    answers["check-runs?"] = json.dumps({"check_runs": [{"id": 7, "status": "completed", "conclusion": "failure"}]})
    answers["7/annotations"] = json.dumps([{"message": "The job was not started because recent account payments "
                                                       "have failed or your spending limit needs to be increased."}])
    got = said(ev)
    bad += [f"billing stop blocked: {got}"] * ("ready to merge" not in got)
    kit.save(top, STATE, {})
    answers["7/annotations"] = json.dumps([{"message": "Process completed with exit code 1."}])
    bad += ["failed checks told ready"] * (reply(ev) is not None)
    got = said(ask)
    bad += [f"code failure not named: {got}"] * ("NOT YET" not in got or "Claude fixes it" not in got)
    answers["check-runs?"] = json.dumps({"check_runs": [{"status": "in_progress", "conclusion": None}]})
    bad += ["pending checks told ready"] * (reply(ev) is not None)
    answers["check-runs?"] = json.dumps({"check_runs": []})
    (top / ".github" / "workflows").mkdir(parents=True)
    bad += ["no runs with workflows told ready"] * (reply(ev) is not None)
    (top / ".github" / "workflows").rmdir()
    (top / ".github").rmdir()
    bad += ["no runs without workflows not told"] * (reply(ev) is None)
    kit.save(top, STATE, {})
    # a worker still running waits; its notification ends the wait
    log.write_text('{"x":"agentId: a5ff38010dc269a57 (internal"}\n', encoding="utf-8")
    bad += ["running worker told ready"] * (reply(ev) is not None)
    bad += ["worker not in checklist"] * ("1 still running" not in said(ask))
    log.write_text(log.read_text(encoding="utf-8") + '{"x":"<task-id>a5ff38010dc269a57</task-id>"}\n', encoding="utf-8")
    bad += ["ended worker still waited on"] * (workers(ev) != 0)
    # another owner item waits; one about merging does not
    kit.save(top, "owner-todo.json", {"items": [{"n": 1, "text": "👉 YOU: make 4 repos", "done": False},
                                                {"n": 2, "text": "👉 YOU: merge #12", "done": False}]})
    bad += ["open owner item told ready"] * (reply(ev) is not None)
    bad += ["owner item not in checklist"] * ("1 other 👉 YOU items" not in said(ask))
    kit.save(top, "owner-todo.json", {})
    answers["pulls/12"] = json.dumps(dict(pr, mergeable=None))
    bad += ["unknown mergeable told ready"] * (reply(ev) is not None)
    answers["pulls/12"] = json.dumps(dict(pr, mergeable=False))
    bad += ["conflicts not named"] * ("fix conflicts" not in said(ask))
    answers["pulls/12"] = json.dumps(pr)
    (top / "dirty.txt").write_text("x", encoding="utf-8")
    bad += ["dirty tree told ready"] * (reply(ev) is not None)
    bad += ["dirty not in checklist"] * ("1 files are not" not in said(ask))
    (top / "dirty.txt").unlink()
    kit.git(top, "commit", "-q", "--allow-empty", "-m", "unpushed")
    bad += ["unpushed commit told ready"] * (reply(ev) is not None)
    kit.git(top, "reset", "-q", "--hard", head)
    answers["pulls?head=acme:feat"] = "[]"
    bad += ["no PR told ready"] * (reply(ev) is not None)
    answers.clear()
    bad += ["no answer from gh spoke"] * (reply(ev) is not None)
    gh = real
    return kit.report("WATCH.MERGE", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
