"""Stop and UserPromptSubmit hook: can the owner merge the PR now? Answered by code, from what GitHub and git say.

    Stop, UserPromptSubmit hook:  python -S -B .claude/hooks/watch_merge.py
    python watch_merge.py --selftest

A PR that is ready waits until someone notices; a PR that is not ready gets merged early. This hook checks 7 things:
  1. committed      `git status --porcelain` is empty
  2. pushed         HEAD is the upstream commit
  3. PR open        an open PR has this branch as head (the `gh` CLI, 15 seconds per call at most)
  4. no conflicts   GitHub calls it mergeable (unknown while GitHub is still computing: wait), and does not block the
                    merge: a missing review, changes asked for, a branch behind its base or another rule is named
  5. CI             every check run on HEAD passed or is neutral. A skipped one is never counted as passed: on a
                    draft, or when all were skipped, the full check has not run. Runs GitHub never started for
                    billing ("spending limit", "payments have failed") do not block: CI did not run, it is said so.
                    A run still going: wait. A run that failed on the code: Claude fixes it first. No run at all
                    after 10 minutes, or on a PR with conflicts, is said as such: waiting does not start one.
  6. no workers     no background agent or command the session started is still running (read from the transcript)
  7. owner first    no other 👉 YOU item is open in owner-todo.json (the owner.todo piece), except ones about merging
At Stop, when all 7 hold, the owner is shown, once per HEAD commit, what the merge ships (commits, files, lines)
and the numbered steps to merge (with "Ready for review" first when the PR is a draft). Prompts it answers, from
code, for Claude to pass on as is:
  - "can I merge", "merge yet?", "ready to merge?", "do I merge": the checklist, each line ✅, ⏳ (wait) or ❌
    with who fixes it, and what the merge ships;
  - "merged", "I merged it", "done merging": GitHub is asked. Merged: owner.todo's merge items are ticked off and
    Claude is told to restart the branch from the base. Not merged: the owner is told it is still open;
  - "can I close", "ready to close", "can we stop", "can we archive?", "archive?": the same checklist for ending the session (committed, pushed,
    no workers, nothing left for the owner, the PR merged or its merge left as the one open item).
State: watch-merge.json in the git folder. Never blocks; at Stop silent unless ready; silent without `gh` or a
github.com remote, and on any error.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

STATE, GOOD, TAIL = "watch-merge.json", ("success", "skipped", "neutral"), 64 * 1024 * 1024
REMOTE = re.compile(r"github\.com[:/]([\w.-]+)/([\w.-]+?)(?:\.git)?/?$")
BILLING = re.compile(r"spending limit|payments have failed", re.I)
ASKS = re.compile(r"\b(can (i|we) merge|merge (it )?(yet|now)|ready to merge|(do|should) (i|we) merge|"
                  r"time to merge|is it mergeable)\b", re.I)
MERGED = re.compile(r"^\W*(i\s+)?(merged|i merged it|merged it|done merging|it'?s merged)\W*$", re.I)
CLOSE = re.compile(r"\b(can (i|we) (close|end|stop)( (it|this|the session|now))?|ready to (close|end)|"
                   r"(close( out)?|archive) (the|this) (session|sesh))\b|"             # archive: closing it too
                   r"\b((can|should|shall) (i|we)|(i|we) can|(ready|time) to) (just )?archive( (it|this|now|soon))?\s*([^\w\s]|$)|"
                   r"(?<!the )(?<!an )(?<!our )(?<!your )\barchive\s*\?", re.I)
# how a launch reads: it opens the tool's own result, so the same words inside a file that was read are no worker
LAUNCH = re.compile(r"Command [^\n]{0,160}?\bwith ID: ([0-9a-z]{6,})|"
                    r"Async agent launched successfully\b.{0,400}?\bagentId: ([0-9a-z]{8,})", re.S)
MARKS = ("agentId", "with ID: ", "backgroundTaskId")
ABOUT_MERGE = re.compile(r"\bmerg(?:e|es|ed|ing)\b", re.I)        # a word: "emergency" is not about merging
# a real notification: task-id, then tool-use-id, then a final status (a quote of the tag in code is not one)
ENDED = re.compile(r"<task-id>([0-9a-z]{6,})</task-id>(?:\\n|\n)<tool-use-id>[^<]{0,80}</tool-use-id>.{0,600}?"
                   r"<status>(?:completed|failed|killed|stopped|cancelled)</status>", re.S)
OK, WAIT, NO = "✅", "⏳", "❌"

gh = kit.gh                                               # a selftest replaces this name


def asked(args: list):
    """gh's answer as JSON, None when empty or not JSON."""
    try:
        return json.loads(gh(args) or "null")
    except ValueError:
        return None


def launched(line: str) -> set:
    """The ids of the background agents and commands one transcript line says were started."""
    try:
        row = json.loads(line)
        extra, content = row.get("toolUseResult"), row["message"]["content"]
    except (ValueError, KeyError, TypeError, AttributeError):
        return set()
    extra = extra if isinstance(extra, dict) else {}
    found = {extra.get("backgroundTaskId"), extra.get("agentId") if extra.get("isAsync") else None}
    for block in content if isinstance(content, list) else []:
        if isinstance(block, dict) and block.get("type") == "tool_result":
            text = block.get("content")
            if isinstance(text, list):
                text = "\n".join(str(p.get("text") or "") for p in text if isinstance(p, dict))
            said = LAUNCH.match(str(text).lstrip())
            if said:
                found.add(said[1] or said[2])
    return {str(i) for i in found if i}


def workers(ev: dict) -> int:
    """Background agents and commands the session started that have not reported back (transcript's last 64 MB:
    a worker started hours ago is still a worker)."""
    try:
        with open(str(ev.get("transcript_path")), "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - TAIL))
            text = f.read().decode("utf-8", "replace")
    except OSError:
        return 0
    started = set()
    for line in text.split("\n"):
        if any(mark in line for mark in MARKS):        # only these lines are parsed: the rest of 64 MB is not
            started |= launched(line)
    return len(started - set(ENDED.findall(text)))


def owner_items(top, merge: bool = False) -> list:
    """Open 👉 YOU items (owner.todo's state): about merging when `merge`, else the others."""
    items = kit.load(top, "owner-todo.json").get("items", [])
    return [i for i in items if isinstance(i, dict) and not i.get("done") and
            bool(ABOUT_MERGE.search(str(i.get("text")))) == merge]


def ships(top, pr: dict) -> str:
    """What the merge brings into the base: commits, files and lines, and the newest 3 commit subjects."""
    base = f"origin/{(pr.get('base') or {}).get('ref') or 'main'}"
    subjects = [s for s in kit.git(top, "log", "--format=%s", f"{base}..HEAD").splitlines() if s.strip()]
    if not subjects:
        return ""
    stat = kit.git(top, "diff", "--shortstat", f"{base}...HEAD").strip()
    top3 = "; ".join(s[:70] for s in subjects[:3]) + (f" (+{len(subjects) - 3} more)" if len(subjects) > 3 else "")
    return f"It ships {len(subjects)} commits ({stat or 'no file changes'}): {top3}"


def pushed_as(top) -> tuple:
    """(the remote branch this work goes to, its commit): the upstream; without one (pushed as
    `git push origin local:other`), the newest origin branch already in HEAD's history that is not the base."""
    up = kit.git(top, "rev-parse", "--abbrev-ref", "@{upstream}").strip()
    if not up:
        base = kit.git(top, "symbolic-ref", "-q", "--short", "refs/remotes/origin/HEAD").strip() or "origin/main"
        refs = kit.git(top, "for-each-ref", "--merged", "HEAD", "--sort=-committerdate", "--count=10",
                       "--format=%(refname:short)", "refs/remotes/origin").split()
        up = next((r for r in refs if r not in (base, "origin/HEAD", "origin", "origin/main", "origin/master")), "")
    if not up.startswith("origin/"):
        return "", ""
    return up[len("origin/"):], kit.git(top, "rev-parse", up).strip()


def branch_pr(top, state: str = "open") -> tuple:
    """(owner, repo, the newest PR with this branch as head in `state` or None); ("", "", None) without github."""
    found = REMOTE.search(kit.git(top, "remote", "get-url", "origin").strip())
    branch = pushed_as(top)[0] or kit.git(top, "rev-parse", "--abbrev-ref", "HEAD").strip()
    if not found or branch in ("", "HEAD"):
        return "", "", None
    owner, repo = found.group(1), found.group(2)
    pulls = asked(["api", f"repos/{owner}/{repo}/pulls?head={owner}:{branch}&state={state}"])
    if not isinstance(pulls, list) or not pulls or not isinstance(pulls[0], dict):
        return owner, repo, None
    pr = asked(["api", f"repos/{owner}/{repo}/pulls/{pulls[0].get('number')}"])
    return owner, repo, pr if isinstance(pr, dict) else None


def minutes(run: dict, end=None) -> float | None:
    """A check run's minutes from started_at to completed_at (or to `end`, a datetime), or None."""
    from datetime import datetime
    try:
        start = datetime.fromisoformat(str(run.get("started_at")).replace("Z", "+00:00"))
        stop = end or datetime.fromisoformat(str(run.get("completed_at")).replace("Z", "+00:00"))
        return max((stop - start).total_seconds() / 60, 0.0)
    except (TypeError, ValueError):
        return None


def how_long(owner: str, repo: str, going: list, base: str) -> str:
    """', 6 min so far; on the base it took about 9 min: about 3 min more' (idea of 2026-11-30: a ⏳ says how long)."""
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    so_far = [m for m in (minutes(r, now) for r in going) if m is not None]
    text = f", {round(max(so_far))} min so far" if so_far else ""
    done = asked(["api", f"repos/{owner}/{repo}/commits/{base}/check-runs?per_page=100"]) if base else None
    runs = done.get("check_runs") if isinstance(done, dict) else None
    names = {r.get("name") for r in going}
    took = [m for m in (minutes(r) for r in runs or [] if isinstance(r, dict) and r.get("status") == "completed"
                        and r.get("name") in names) if m is not None]
    if not took:
        return text
    full = max(took)                         # the merge waits for the slowest job
    left = full - max(so_far or [0.0])
    return text + f"; on the base they took about {max(round(full), 1)} min" + (
        f": about {max(round(left), 1)} min more" if left > 0.5 else ": should end any moment")


def never_ran(top, head: str, pr: dict) -> tuple:
    """(mark, line) when the repo has workflows and HEAD has no check run: just pushed (wait), or it will never start."""
    if pr.get("mergeable") is False:
        return NO, "CI: no checks ran on this commit: GitHub starts none on a PR with conflicts"
    from datetime import datetime, timezone
    made = kit.git(top, "log", "-1", "--format=%cI", head).strip()
    ages = [m for m in (minutes({"started_at": t}, datetime.now(timezone.utc)) for t in (made, pr.get("updated_at")))
            if m is not None]                # the PR's own time too: a commit can be pushed hours after it was made
    if ages and min(ages) > 10:
        return NO, "CI: no checks ran on this commit, and waiting starts none: Claude looks why (workflow triggers)"
    return WAIT, "CI: not started yet: wait a minute"


def ci(owner: str, repo: str, head: str, top, pr: dict) -> tuple:
    """(mark, line) for check runs on HEAD; the PR's base commit says how long a running CI usually takes."""
    base = str((pr.get("base") or {}).get("sha") or "") if isinstance(pr.get("base"), dict) else ""
    runs = asked(["api", f"repos/{owner}/{repo}/commits/{head}/check-runs?per_page=100"])
    if not isinstance(runs, dict) or not isinstance(runs.get("check_runs"), list):
        return WAIT, "CI: GitHub did not answer: ask again in a minute"
    runs = [r for r in runs["check_runs"] if isinstance(r, dict)]
    if not runs:
        if (Path(top) / ".github" / "workflows").is_dir():
            return never_ran(top, head, pr)
        return OK, "CI: this repo has none"
    going = [r for r in runs if r.get("status") != "completed"]
    if going:
        return WAIT, f"CI: {len(going)} of {len(runs)} jobs still running{how_long(owner, repo, going, base)}: wait"
    failed = [r for r in runs if r.get("conclusion") not in GOOD]
    if not failed:
        skipped = sum(r.get("conclusion") == "skipped" for r in runs)
        line = f"CI: {len(runs) - skipped} jobs passed" + (f", {skipped} skipped" if skipped else "")
        if skipped and pr.get("draft"):
            return WAIT, line + ': the full check runs after "Ready for review": click it, then wait'
        if skipped == len(runs):
            return NO, line + ": nothing was tested: Claude looks why"
        return OK, line
    for run in failed[:10]:                    # one job stopped for billing says nothing about the others
        notes = asked(["api", f"repos/{owner}/{repo}/check-runs/{run.get('id')}/annotations"])
        notes = " ".join(str(n.get("message")) for n in notes if isinstance(n, dict)) if isinstance(notes, list) else ""
        if not BILLING.search(notes):
            return NO, f"CI: {len(failed)} of {len(runs)} jobs failed, first: {run.get('name')}: Claude fixes it"
    return OK, "CI: did not run (GitHub Actions billing), so not a code failure; the local checks are the proof"


def held_back(owner: str, repo: str, pr: dict) -> tuple:
    """(mark, line) for a PR without conflicts whose merge button GitHub still blocks: what it waits for."""
    if pr.get("mergeable_state") == "behind":
        return NO, "GitHub blocks the merge: the branch is behind its base: Claude updates it and pushes"
    got = asked(["api", f"repos/{owner}/{repo}/pulls/{pr.get('number')}/reviews?per_page=100"])
    last = {}                                      # each reviewer's newest verdict; a comment is none
    for r in got if isinstance(got, list) else []:
        if isinstance(r, dict) and r.get("state") in ("APPROVED", "CHANGES_REQUESTED", "DISMISSED"):
            last[str((r.get("user") or {}).get("login"))] = r["state"]
    against = [who for who, state in last.items() if state == "CHANGES_REQUESTED"]
    if against:
        return NO, f"GitHub blocks the merge: {', '.join(against)} asked for changes: Claude makes them, then they review again"
    if "APPROVED" not in last.values():
        return WAIT, "GitHub blocks the merge: no approving review yet, or a required check has not reported: ask a reviewer"
    return WAIT, "GitHub blocks the merge: a rule of the base branch is not met (one more review, a required check): the PR page names it"


def check(top, ev: dict) -> tuple:
    """(rows, pr): rows are (mark, line) for the checklist; pr is the open PR's dict or None."""
    rows, pr = [], None
    dirty = [ln for ln in kit.git(top, "status", "--porcelain").splitlines() if ln.strip()]
    rows.append((NO, f"committed: {len(dirty)} file(s) not yet: Claude commits them") if dirty else (OK, "committed"))
    head = kit.git(top, "rev-parse", "HEAD").strip()
    pushed = pushed_as(top)[1]
    rows.append((OK, "pushed") if head and head == pushed else (NO, "pushed: not all commits are: Claude pushes"))
    owner, repo, pr = branch_pr(top)
    if owner:
        if pr is None:
            rows.append((NO, "PR open: none for this branch: Claude opens one"))
        else:
            rows.append((OK, f"PR open: #{pr.get('number')}" + (" (a draft)" if pr.get("draft") else "")))
            rows.append({True: (OK, "no conflicts"), False: (NO, "no conflicts: there are: tell Claude \"fix conflicts\"")}
                        .get(pr.get("mergeable"), (WAIT, "no conflicts: GitHub is still checking: ask again in a minute")))
            if pr.get("mergeable") and pr.get("mergeable_state") in ("blocked", "behind"):
                rows.append(held_back(owner, repo, pr))
            rows.append(ci(owner, repo, head, top, pr) if head == pushed else (WAIT, "CI: waits for the push"))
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
        prompt = kit.prompt(ev)                  # a person's words only: not a task notice or wake that says merged
        if MERGED.search(prompt):
            return kit.context("UserPromptSubmit", after_merge(top))
        if CLOSE.search(prompt):
            return kit.context("UserPromptSubmit", closing(top, ev))
        if not ASKS.search(prompt):
            return None
        rows, pr = check(top, ev)
        ready = all(m == OK for m, _ in rows)
        text = "\n".join(f"{m} {line}" for m, line in rows)
        head = f"YES, merge PR #{pr.get('number')} now:" if ready else "NOT YET:"
        shipped = ships(top, pr) if pr else ""
        body = f"[merge.ready] {head}\n{text}" + (f"\n{shipped}" if shipped else "") + \
            (f"\nSteps:\n{steps(pr)}" if ready else "")
        return kit.context("UserPromptSubmit", body + "\nGive the owner this checklist as it is, then do the ❌ items "
                                                       "that are Claude's.")
    # Stop: speak once per commit, only when ready; the cheap local checks go first
    head = kit.git(top, "rev-parse", "HEAD").strip()
    state = kit.load(top, STATE)
    if not head or head in state.get("told", []) or head != pushed_as(top)[1]:
        return None
    rows, pr = check(top, ev)
    if not pr or any(m != OK for m, _ in rows):
        return None
    state["told"] = (state.get("told", []) + [head])[-50:]
    kit.save(top, STATE, state)
    shipped = ships(top, pr)
    return {"systemMessage": f"👉 YOU: PR #{pr.get('number')} is ready to merge." + (f" {shipped}" if shipped else "")
                             + f"\n{steps(pr)}"}


def after_merge(top) -> str:
    """The owner says "merged": GitHub decides. Merged: tick owner.todo's merge items, tell Claude what comes next."""
    owner, repo, pr = branch_pr(top, "closed")
    if pr and pr.get("merged_at"):
        state = kit.load(top, "owner-todo.json")
        ticked = owner_items(top, merge=True)
        for item in state.get("items", []):
            if isinstance(item, dict) and item in ticked:
                item["done"] = True
        if ticked:
            kit.save(top, "owner-todo.json", state)
        base = (pr.get("base") or {}).get("ref") or "main"
        return (f"[merge.ready] GitHub confirms PR #{pr.get('number')} merged at {pr.get('merged_at')}"
                + (f"; {len(ticked)} merge item(s) ticked off the owner's list" if ticked else "") + ". "
                f"Claude: thank the owner in one line; before more work on this branch, restart it from "
                f"origin/{base} (fetch, then reset the branch to it; unmerged commits rebased on top).")
    _, _, still = branch_pr(top)
    if still:
        return (f"[merge.ready] GitHub says PR #{still.get('number')} is NOT merged yet (still open: "
                f"{still.get('html_url')}). Tell the owner so, plainly: the merge did not go through; the steps are: "
                f"open the link, click \"Merge pull request\", then \"Confirm merge\".")
    return "[merge.ready] GitHub shows no merged and no open PR for this branch. Tell the owner so; ask which PR they mean."


def closing(top, ev: dict) -> str:
    """Can the session end? Committed, pushed, no workers, nothing open for the owner but (at most) the merge."""
    rows, pr = check(top, ev)
    keep = [r for r in rows if r[1].split(":")[0] in ("committed", "pushed", "no workers", "no workers running",
                                                     "owner first", "no other 👉 YOU items open")]
    merge_left = owner_items(top, merge=True)
    gone = None if pr else branch_pr(top, "closed")[2]
    if gone and not gone.get("merged_at") and ships(top, gone):
        keep.append((NO, f"PR #{gone.get('number')} was closed without a merge: its commits are not in the base"))
    else:
        keep.append((OK, f"left for the owner: the merge of PR #{pr.get('number')}" if pr else "no open PR waiting"))
    if merge_left and not pr:
        keep.append((NO, f"{len(merge_left)} merge item(s) open with no open PR: say \"merged\" or \"done all\""))
    ok = all(m == OK for m, _ in keep)
    return (f"[merge.ready] {'YES, the session can end' if ok else 'NOT YET, before ending'}:\n"
            + "\n".join(f"{m} {line}" for m, line in keep)
            + "\nGive the owner this checklist as it is, then do the ❌ items that are Claude's.")


def selftest() -> int:
    global gh
    top, bad, real = kit.sandbox(), [], gh
    remote = Path(str(top) + "-remote.git")
    kit.git(top, "init", "--bare", "-q", str(remote))
    kit.git(top, "remote", "add", "origin", str(remote))
    kit.git(top, "push", "-q", "origin", "HEAD:main")
    kit.git(top, "fetch", "-q", "origin")
    (top / "feature.txt").write_text("one\ntwo\n", encoding="utf-8")
    kit.git(top, "add", "feature.txt")
    kit.git(top, "commit", "-q", "-m", "Add the feature")
    kit.git(top, "push", "-q", "-u", "origin", "HEAD:feat")
    kit.git(top, "checkout", "-q", "-B", "feat", "--track", "origin/feat")
    kit.git(top, "remote", "set-url", "--push", "origin", str(remote))
    # origin's fetch url is what is read for owner/repo: point it at github, keep the upstream ref already fetched
    kit.git(top, "config", "remote.origin.url", "https://github.com/acme/app.git")
    head = kit.git(top, "rev-parse", "HEAD").strip()
    answers = {}
    gh = lambda args: answers[max((k for k in answers if k in args[-1]), key=len)] if any(k in args[-1] for k in answers) else ""  # noqa: E731  the closest name answers
    pr = {"number": 12, "html_url": "https://github.com/acme/app/pull/12", "mergeable": True, "draft": True}
    green = {"status": "completed", "conclusion": "success"}
    skip = {"status": "completed", "conclusion": "skipped"}
    answers.update({"feat&state=open": json.dumps([{"number": 12}]), "pulls/12": json.dumps(pr),
                    "check-runs?": json.dumps({"check_runs": [green]})})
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
    bad += [f"what it ships not said: {got}"] * ("It ships 1 commits (1 file changed, 2 insertions(+)): Add the "
                                                  "feature" not in got)
    got = said(dict(ask, prompt="can I close the session?"))
    bad += [f"close not answered yes: {got}"] * ("YES, the session can end" not in got or "merge of PR #12" not in got)
    for asks_it in ("archive?", "so archive? check it well", "can we archive?", "can we archive this session?", "archive??",
                    "fine, we can archive this sesh now?", "is anything left, or should we archive?", "good time to archive?",
                    "so can we close out this session?"):
        bad += [f"not read as a closing question: {asks_it}"] * ("the session can end" not in said(dict(ask, prompt=asks_it)))
    for other in ("what is in the archive?", "can we archive the old notes?", "keep its archives updated", "were the logs archived?"):
        bad += [f"read as a closing question: {other}"] * (reply(dict(ask, prompt=other)) is not None)
    # closed without a merge: the work is in no base, so "no open PR waiting" is no yes
    held = dict(answers)
    answers.update({"feat&state=open": "[]", "feat&state=closed": json.dumps([{"number": 12}]),
                    "pulls/12": json.dumps(dict(pr, merged_at=None, base={"ref": "main"}))})
    got = said(dict(ask, prompt="archive?"))
    bad += [f"a PR closed unmerged let the session end: {got}"] * ("NOT YET" not in got or "#12 was closed without a merge" not in got)
    answers["pulls/12"] = json.dumps(dict(pr, merged_at="2026-11-30T10:00:00Z", base={"ref": "main"}))
    bad += ["a merged PR held the session"] * ("YES, the session can end" not in said(dict(ask, prompt="archive?")))
    answers.clear()
    answers.update(held)
    # "merged" while GitHub says it is still open: the owner is told it did not go through
    got = said(dict(ask, prompt="merged"))
    bad += [f"unmerged claim not caught: {got}"] * ("NOT merged yet" not in got)
    # merged: merge items ticked, other items kept, Claude told to restart the branch
    kit.save(top, "owner-todo.json", {"items": [{"n": 1, "text": "👉 YOU: merge #11", "done": False},
                                                {"n": 2, "text": "👉 YOU: make 4 repos", "done": False}]})
    answers["feat&state=closed"] = json.dumps([{"number": 11}])
    answers["pulls/11"] = json.dumps({"number": 11, "merged_at": "2026-11-30T10:00:00Z", "base": {"ref": "main"}})
    got = said(dict(ask, prompt="I merged it!"))
    items = kit.load(top, "owner-todo.json")["items"]
    bad += [f"merge not confirmed: {got}"] * ("confirms PR #11 merged" not in got or "origin/main" not in got)
    bad += [f"merge item not ticked or other ticked: {items}"] * (not items[0]["done"] or items[1]["done"])
    got = said(dict(ask, prompt="can we stop now"))
    bad += [f"open owner item let the session end: {got}"] * ("NOT YET" not in got)
    kit.save(top, "owner-todo.json", {})
    bad += ["other prompt answered"] * (reply(dict(ask, prompt="merge these two lists")) is not None)
    kit.save(top, STATE, {})
    # a skipped job is no passed job: most of a draft's checks are skipped, so "6 jobs passed" would say too much
    for draft, runs, mark, want in ((True, [green] * 2 + [skip] * 4, WAIT, "CI: 2 jobs passed, 4 skipped: the full check runs after"),
                                    (False, [green] * 2 + [skip] * 4, OK, "CI: 2 jobs passed, 4 skipped"),
                                    (False, [skip] * 3, NO, "CI: 0 jobs passed, 3 skipped: nothing was tested")):
        answers["pulls/12"], answers["check-runs?"] = json.dumps(dict(pr, draft=draft)), json.dumps({"check_runs": runs})
        got = said(ask)
        bad += [f"skipped jobs, draft {draft}: {got}"] * (f"{mark} {want}" not in got or ("YES, merge" in got) != (mark == OK))
    answers["pulls/12"] = json.dumps(pr)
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
    from datetime import datetime, timedelta, timezone
    bad += ["a commit just pushed is not told to wait"] * ("not started yet: wait" not in said(ask))
    # no check ever started: said as such, not "wait a minute" for ever
    answers["pulls/12"] = json.dumps(dict(pr, mergeable=False))
    got = said(ask)
    bad += [f"no checks for a conflict reads as a wait: {got}"] * ("no checks ran on this commit: GitHub starts none on a PR "
                                                                   "with conflicts" not in got or "wait a minute" in got)
    answers["pulls/12"] = json.dumps(pr)
    past = "2026-11-01T10:00:00+00:00"
    aged = kit.git(top, "commit-tree", "HEAD^{tree}", "-m", "old", given={"GIT_COMMITTER_DATE": past}).strip()
    for seen, want in ((past, (NO, "no checks ran on this commit, and waiting")), (None, (NO, "no checks ran")),
                       (datetime.now(timezone.utc).isoformat(), (WAIT, "wait a minute"))):       # an old commit pushed just now
        got = ci("acme", "app", aged, top, {"mergeable": True, "updated_at": seen})
        bad += [f"an old commit without checks, PR updated {seen}: {got}"] * (got[0] != want[0] or want[1] not in got[1])
    (top / ".github" / "workflows").rmdir()
    (top / ".github").rmdir()
    bad += ["no runs without workflows not told"] * (reply(ev) is None)
    kit.save(top, STATE, {})
    # a worker still running waits; its notification ends the wait
    def result(text, **more):
        return json.dumps({"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t",
                           "content": text}]}, **more}) + "\n"
    log.write_text(result('     1\tlog.write_text("agentId: f00dfeed0000cafe")\n     2\trunning in background with ID: abc123def')
                   + '{"x":"agentId: f00dfeed0000dead"}\n', encoding="utf-8")
    bad += [f"a quoted launch line counted as a worker: {workers(ev)}"] * (workers(ev) != 0)
    for text, more in (("Command running in background with ID: bk12345. Output is being written to: /t", {}),
                       ([{"type": "text", "text": "Async agent launched successfully.\nagentId: a1b2c3d4e5 (int"}], {}),
                       ("moved on", {"toolUseResult": {"backgroundTaskId": "bk99999"}})):
        log.write_text(result(text, **more), encoding="utf-8")
        bad += [f"a launched worker not counted: {text}"] * (workers(ev) != 1)
    log.write_text(result("Async agent launched successfully.\nagentId: f00dfeed0000beef (internal"), encoding="utf-8")
    bad += ["running worker told ready"] * (reply(ev) is not None)
    bad += ["worker not in checklist"] * ("1 still running" not in said(ask))
    log.write_text(log.read_text(encoding="utf-8") + '{"x":"<task-id>f00dfeed0000beef</task-id>"}\n', encoding="utf-8")
    bad += ["a quoted tag ended a worker"] * (workers(ev) != 1)
    log.write_text(log.read_text(encoding="utf-8") + '{"x":"<task-id>f00dfeed0000beef</task-id>\\n<tool-use-id>'
                   'toolu_1</tool-use-id>\\n<output-file>/t/x.output</output-file>\\n<status>completed</status>"}\n',
                   encoding="utf-8")
    bad += ["ended worker still waited on"] * (workers(ev) != 0)
    # another owner item waits; one about merging does not
    kit.save(top, "owner-todo.json", {"items": [{"n": 1, "text": "👉 YOU: make 4 repos", "done": False},
                                                {"n": 2, "text": "👉 YOU: merge #12", "done": False}]})
    bad += ["open owner item told ready"] * (reply(ev) is not None)
    bad += ["owner item not in checklist"] * ("1 other 👉 YOU items" not in said(ask))
    kit.save(top, "owner-todo.json", {"items": [{"n": 3, "text": "👉 YOU: call the emergency vet", "done": False}]})
    bad += ["'emergency' was read as an item about merging"] * (len(owner_items(top)) != 1 or owner_items(top, merge=True) != [])
    kit.save(top, "owner-todo.json", {})
    # 3: the first failed job is billing, the second is real: CI is not green
    answers["check-runs?"] = json.dumps({"check_runs": [{"status": "completed", "conclusion": "failure", "id": 71, "name": "a"},
                                                       {"status": "completed", "conclusion": "failure", "id": 72, "name": "unit"}]})
    answers["71/annotations"] = json.dumps([{"message": "The job was not started: spending limit"}])
    answers["72/annotations"] = json.dumps([{"message": "assert 1 == 2"}])
    got = ci("acme", "app", head, top, pr)
    bad += [f"a real failure behind a billing one was passed: {got}"] * (got[0] != NO or "unit" not in got[1])
    answers["72/annotations"] = answers["71/annotations"]
    bad += ["all jobs stopped for billing were not passed"] * (ci("acme", "app", head, top, pr)[0] != OK)
    del answers["71/annotations"], answers["72/annotations"]
    answers["check-runs?"] = json.dumps({"check_runs": [green]})
    answers["pulls/12"] = json.dumps(dict(pr, mergeable=None))
    bad += ["unknown mergeable told ready"] * (reply(ev) is not None)
    answers["pulls/12"] = json.dumps(dict(pr, mergeable=False))
    bad += ["conflicts not named"] * ("fix conflicts" not in said(ask))
    # GitHub blocks the button although nothing conflicts and CI is green: a review is missing, or a rule holds it
    answers["pulls/12"] = json.dumps(dict(pr, draft=False, mergeable_state="blocked"))
    kit.save(top, STATE, {})
    bad += ["a blocked PR told ready"] * (reply(ev) is not None)
    answers["12/reviews"] = json.dumps([{"state": "COMMENTED", "user": {"login": "ana"}}])
    got = said(ask)
    bad += [f"a missing review not named: {got}"] * ("NOT YET" not in got or "no approving review yet" not in got)
    answers["12/reviews"] = json.dumps([{"state": "APPROVED", "user": {"login": "ana"}}, {"state": "CHANGES_REQUESTED", "user": {"login": "bo"}}])
    bad += [f"asked-for changes not named: {said(ask)}"] * ("bo asked for changes" not in said(ask))
    answers["12/reviews"] = json.dumps([{"state": "CHANGES_REQUESTED", "user": {"login": "bo"}}, {"state": "APPROVED", "user": {"login": "bo"}}])
    bad += [f"a rule that holds an approved PR not said: {said(ask)}"] * ("NOT YET" not in said(ask) or "a rule of the base branch" not in said(ask))
    answers["pulls/12"] = json.dumps(dict(pr, draft=False, mergeable_state="behind"))
    bad += [f"a branch behind its base told ready: {said(ask)}"] * ("NOT YET" not in said(ask) or "behind" not in said(ask))
    for state in ("clean", "unstable", "has_hooks", "draft"):       # the button works, or the steps say "Ready for review" first
        answers["pulls/12"] = json.dumps(dict(pr, mergeable_state=state))
        bad += [f"mergeable_state {state} told not ready: {said(ask)}"] * ("YES, merge PR #12" not in said(ask))
    answers["pulls/12"] = json.dumps(pr)
    (top / "dirty.txt").write_text("x", encoding="utf-8")
    bad += ["dirty tree told ready"] * (reply(ev) is not None)
    bad += ["dirty not in checklist"] * ("1 file(s) not yet" not in said(ask))
    (top / "dirty.txt").unlink()
    kit.git(top, "commit", "-q", "--allow-empty", "-m", "unpushed")
    bad += ["unpushed commit told ready"] * (reply(ev) is not None)
    kit.git(top, "reset", "-q", "--hard", head)
    # pushed with no upstream (`git push origin local:feat`): the origin branch in HEAD's history is found
    kit.git(top, "checkout", "-q", "-b", "local-name")
    bad += [f"no-upstream push not found: {pushed_as(top)}"] * (pushed_as(top) != ("feat", head))
    kit.save(top, STATE, {})
    bad += ["no-upstream ready PR not told"] * (reply(ev) is None)
    kit.git(top, "checkout", "-q", "feat")
    answers["feat&state=open"] = "[]"
    bad += ["no PR told ready"] * (reply(ev) is not None)
    # a running CI says how long: minutes so far, and what the same jobs took on the base (idea of 2026-11-30)
    stamp = lambda m: (datetime.now(timezone.utc) - timedelta(minutes=m)).strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
    answers.clear()
    answers.update({"feat&state=open": json.dumps([{"number": 12}]), "pulls/12": json.dumps(dict(pr, base={"sha": "b45e"})),
                    "commits/b45e/check-runs": json.dumps({"check_runs": [
                        {"name": "tests", "status": "completed", "started_at": stamp(30), "completed_at": stamp(21)}]}),
                    f"commits/{head}/check-runs": json.dumps({"check_runs": [
                        {"name": "tests", "status": "in_progress", "started_at": stamp(6)},
                        {"name": "lint", "status": "completed", "conclusion": "success"}]})})
    got = said(ask)
    bad += [f"running CI not timed: {got}"] * ("1 of 2 jobs still running, 6 min so far; on the base they took about "
                                               "9 min: about 3 min more" not in got)
    answers.clear()
    bad += ["no answer from gh spoke"] * (reply(ev) is not None)
    gh = real
    inst = HERE / "install.py"                     # the installer: files it places, hook events it wires
    if inst.is_file():
        import json as js
        import subprocess
        probe = kit.sandbox()
        run = subprocess.run([sys.executable, "-B", str(inst), str(probe)], capture_output=True, text=True)
        have = {x.name for x in (probe / ".claude" / "hooks").glob("*.py")}
        bad += ["install.py failed: " + run.stderr[-200:]] * (run.returncode != 0)
        bad += [f"install.py did not place {n}" for n in ['watch_merge.py', 'hookkit.py'] if n not in have]
        try:
            wired = js.loads((probe / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
        except (OSError, ValueError, KeyError):
            wired = {}
        bad += [f"install.py did not wire {e}" for e in ['Stop', 'UserPromptSubmit'] if "watch_merge.py" not in js.dumps(wired.get(e, []))]
        bad += ["install.py wired a hook into an on-demand piece"] * (not ['Stop', 'UserPromptSubmit'] and bool(wired))
    return kit.report("WATCH.MERGE", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
