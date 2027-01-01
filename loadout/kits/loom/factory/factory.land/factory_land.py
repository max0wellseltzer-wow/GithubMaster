"""factory land: what happens to a run's result. The only part of the factory that writes to GitHub, and it never
runs the worker's code. Pushing, the PR and the look at its checks are ship.py's (breath.ship); this file decides.

    python .claude/hooks/factory_land.py deliver --issue N --from DIR   take DIR/result.json (and DIR/job.bundle) of
                                                                       factory_work.py: ledger, push, PR
    python .claude/hooks/factory_land.py look --issue N                 one look at job N's PR (plan does this)
    python .claude/hooks/factory_land.py watch --issue N                one look at main after job N's merge
    python factory_land.py --selftest

deliver   the run is written to the ledger (state, cost, tokens). Then one of:
            a question        the job waits at needs-you and the owner is asked on the issue; the branch is pushed
            a red proof       the job goes back to a run with the failing check's last lines; the branch is pushed
            a green proof     the branch is pushed and a PR opened (or its body renewed) with the proof and the risk.
                              Tickets in a folder (FACTORY_HUB) have no PR: the branch is pushed, the job waits at
                              needs-you for the owner to merge it, and GitHub is not called
look      merged by a person: recorded. Closed unmerged: the owner is asked. Checks red (ship.look says STOP, after
          its one re-run of a flake): back to a run with what failed. A check that did not run (cancelled, waiting
          for an approval; ship re-runs one no runner took, once): never merged here, the owner is told, and no run
          is spent on what a run cannot fix. Green: merged by the factory only when the
          recipe says `merge.auto: "low"`, the change was graded low, the PR body's proof is for the PR's head commit
          (a commit pushed by anyone after the proof ends that) and GitHub calls it mergeable; else the owner is told
          once that it is ready, with the risk and why.
watch     after a merge: main's checks at the merge commit. Green closes the ticket. Red (not a flake, re-run once)
          makes a revert branch and PR; `revert: "merge"` merges it and sends the job back to a run with main's
          failure, `revert: "pr"` (default) asks the owner to merge it. A check that did not run (cancelled, waiting
          for an approval, stale) is neither: nothing is reverted and the ticket stays open. One no runner took is re-run
          once (the same one re-run a flake gets); else the owner is told once which checks, and main is still watched.
          No check on main within `watch_minutes` (GitHub Actions starts none on Max's account since 2026-12-31): main
          is green when the merge commit holds exactly the files the factory's own proof ran on (the base had not
          moved), and the ticket closes. Otherwise main was not proved: the owner is told to run
          `factory_recipe.py prove` on it, and the ticket stays open. Land never runs the checks itself: they run the
          worker's code, and land holds the GitHub token. Nothing here starts a workflow.
Never force-pushes; never pushes to the trunk: a revert is a PR like any other change.
Cost: 0 model calls of its own (ship.look asks the small model once for a red job: flake or real).
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = next((p for p in HERE.parents if p.name == "loadout"), None)
sys.path[:0] = [str(HERE)] + ([str(LOADOUT / "kits"), str(LOADOUT / "kits" / "loom" / "factory" / "factory.line")] if LOADOUT else [])
import hookkit  # noqa: E402
import factory  # noqa: E402

PORTS = {"gives": [], "needs": ["result.json", "job.bundle", "factory.json"]}
NO_CI = 20          # minutes a PR may show no check at all before it is handed to the owner as it is (never merged here)
WHO = ("-c", "user.name=factory", "-c", "user.email=factory@users.noreply.github.com", "-c", "commit.gpgsign=false")


def tools():
    ship, recipe = factory.beside("ship", "kits/limit/breath/breath.ship"), factory.beside("factory_recipe")
    if not ship or not recipe:
        raise SystemExit(f"factory land: {'ship.py (breath.ship)' if not ship else 'factory.recipe'} is not installed")
    return ship, recipe


def wait(job, question: str, said: str = "") -> None:
    """Hand the job to the owner: the stage, and one comment that says what is asked of them."""
    job.add("asked", question=question)
    job.tell(said or f"**The factory needs you on this one** (nothing runs, and nothing is billed, until you answer here):\n\n> {question}")


def keep(ship, top: Path, branch: str, trunk: str = "") -> str:
    """Push a branch that is not ready for a PR, so a run's work outlives the machine it ran on."""
    if not branch:
        return ""
    try:
        with factory.checkout(top, branch) as tree:
            ship.push(tree, trunk)
    except (ship.Stop, OSError) as stop:
        return str(stop)
    return ""


def words(job, result: dict, recipe_mod) -> str:
    said = "\n".join("> " + line for line in (result.get("said") or "").splitlines()[-8:])
    return "\n\n".join([f"Refs #{job.id}. Made by the factory's worker in an isolated run; pushed and opened by code.",
                        recipe_mod.block(result["proof"], tuple(result["risk"])),
                        f"<details><summary>the worker's last words (a claim, not a proof)</summary>\n\n{said}\n</details>" if said else "",
                        f"Run {job.state['tries']} · ${job.state['cost']:.2f} · {job.state['tokens']:,} tokens so far"])


def mine(job, branch: str) -> bool:
    """Is this the job's own branch? A run's result names the branch to push, and the run's machine is the worker's."""
    return bool(re.fullmatch(rf"factory/{job.id}-[a-z0-9-]+", branch or ""))


def ready(job, branch: str, sha: str, risk: list) -> str:
    """Tickets in a folder: the proved branch is on origin, and what is left is the owner's. A wait, not a failure."""
    why = f" ({'; '.join(risk[1])[:200]})" if risk[1] else ""
    text = (f"branch `{branch}` is proved and pushed: commit {sha}, risk {risk[0].upper()}{why}. Merging it is your move. "
            "`/factory stop` closes the job; a comment sends it back for another run.")
    wait(job, text, f"**Proved, and yours to merge** (nothing runs, and nothing is billed, until you comment here):\n\n> {text}")
    return "proved"


def deliver(job, top: Path, result: dict) -> str:
    """asked, red, landed, proved (tickets in a folder: pushed, the owner merges) or stopped. The ledger holds everything said here. The result comes from the machine the
    worker ran on, so what code here can know for itself it does not take from it: the branch must be the job's own,
    the proof must be for the commit the branch holds, and the risk is graded again here, from the change."""
    ship, recipe_mod = tools()
    trunk = "" if job.hub.prs else factory.trunk(top)       # named here, ship does not ask GitHub for it
    branch = result.get("branch") or ""
    if branch and not mine(job, branch):
        result = {**result, "branch": "", "proof": None, "why": f"the run named a branch that is not this job's: {branch[:80]!r}"}
        branch = ""
    job.add("worked", state=result.get("state", "failed"), why=result.get("why", ""), cost=result.get("cost", 0),
            tokens=result.get("tokens", 0), branch=branch, commits=result.get("commits", 0))
    if result.get("asked"):
        keep(ship, top, branch, trunk)
        wait(job, result["asked"])
        return "asked"
    proof = result.get("proof")
    if not proof or not proof.get("ok"):
        keep(ship, top, branch, trunk)
        job.add("proved", ok=False, sha=(proof or {}).get("sha", ""),
                red=(proof or {}).get("red") or result.get("why") or f"the run ended {result.get('state')} and left nothing to prove")
        return "red"
    job.add("proved", ok=True, sha=proof["sha"])
    try:
        with factory.checkout(top, branch) as tree:
            if hookkit.git(tree, "rev-parse", "HEAD").strip() != proof["sha"]:
                raise ship.Stop("the proof is for another commit than the branch holds")
            result = {**result, "risk": list(recipe_mod.risk(recipe_mod.touched(tree, factory.trunk(top, ref=True)), recipe_mod.load(top), proof))}
            ship.push(tree, trunk)
            if not job.hub.prs:
                if hookkit.git(tree, "rev-parse", "HEAD").strip() != proof["sha"]:
                    raise ship.Stop("origin's copy of the branch held commits the proof does not cover; they are merged into it, unproved")
                return ready(job, branch, proof["sha"], result["risk"])
            body = words(job, result, recipe_mod)
            pr = ship.pr(tree, title=f"{' '.join(job.ticket['title'].split())} (#{job.id})", body=body)
            if (pr.get("body") or "") != body:
                ship.api(f"repos/{'/'.join(ship.slug(top))}/pulls/{pr['number']}", "-f", f"body={body}", method="PATCH")
    except ship.Stop as stop:
        wait(job, f"the proved branch `{branch}` could not be delivered: {stop}")
        return "stopped"
    job.add("landed", pr=pr["number"], url=pr.get("html_url", ""), sha=proof["sha"], risk=result["risk"][0])
    return "landed"


def look(job, top: Path) -> str:
    """One look at the job's PR. Returns what it found: merged, closed, waiting, red, ready or told."""
    ship, recipe_mod = tools()
    state, recipe = job.state, recipe_mod.load(top)
    repo = "/".join(ship.slug(top))
    pr = ship.api(f"repos/{repo}/pulls/{state['pr']}")
    if not isinstance(pr, dict) or "head" not in pr:
        return "waiting"                                     # GitHub did not answer: the next plan looks again
    if pr.get("merged"):
        job.add("merged", sha=pr.get("merge_commit_sha") or "", by=(pr.get("merged_by") or {}).get("login", ""))
        return "merged"
    if pr.get("state") == "closed":
        wait(job, f"PR #{state['pr']} was closed without a merge. Say what should change and it gets another run, or `/factory stop`.")
        return "closed"
    branch, head = pr["head"]["ref"], pr["head"]["sha"]
    hookkit.git(top, "fetch", "-q", "origin", f"+{branch}:{branch}")
    flakes = sum(1 for e in job.events if e.get("ev") == "ci" and e.get("state") == "flake" and e.get("sha") == head)
    with factory.checkout(top, branch) as tree:
        verdict, text = ship.look(tree, rerun=not flakes)    # the one re-run is counted here: ship does not spend a second
    unchecked = verdict == "WAITING" and text.startswith("no checks") and job.now() - state["since"] > NO_CI * 60
    # a check that ended without passing or failing (cancelled, waiting for an approval) is no fault of the code: no run
    # can fix it. Ship re-runs one no runner took, once; after that it stops, and the PR is the owner's to settle
    halted = verdict == "STOP" and "did not run" in text
    if verdict == "WAITING" and "re-run once" in text:
        verdict = "STOP" if flakes else verdict             # ship's memory of a re-run does not outlive a runner: the ledger's does
        job.add("ci", state="red" if flakes else "flake", sha=head, detail=text)
        return "red" if flakes else "waiting"
    if verdict == "STOP" and not halted:
        job.add("ci", state="red", sha=head, detail=text)
        return "red"
    if verdict == "WAITING" and not unchecked:
        return "waiting"
    vouched = recipe_mod.vouched(pr.get("body"), head) and state["sha"] == head
    # ship's look calls a PR ready when nothing failed. A check that was cancelled or never got a runner did not fail and
    # did not pass (the first ticket on GitHub, 2026-12-25: 14 green, 1 cancelled, and the owner was told "green").
    runs = (ship.api(f"repos/{repo}/commits/{head}/check-runs?per_page=100") or {}).get("check_runs") or []
    unrun = sorted({r.get("name", "?") for r in ship.unrun(runs)})
    blocks = [why for why, bad in (("the recipe says `merge.auto` is \"never\"", recipe["merge"]["auto"] != "low"),
                                   (f"{len(unrun)} check(s) did not run to an end: {', '.join(unrun[:4])}", bool(unrun)),
                                   (f"the change was graded {state['risk'] or 'high'} risk", state["risk"] != "low"),
                                   ("the PR's head is not the commit the proof is for", not vouched),
                                   ("no check ran on it but the factory's own, made on the worker's machine", unchecked),
                                   ("it is a draft", bool(pr.get("draft"))),
                                   ("GitHub does not call it mergeable (yet)", pr.get("mergeable") is not True)) if bad]
    blocks += [text] * (halted and not unrun)                # ship stopped for it and the count above no longer sees it
    if not blocks:
        made = ship.api(f"repos/{repo}/pulls/{state['pr']}/merge", "-f", f"sha={head}", "-f",
                        f"merge_method={recipe['merge']['method']}", method="PUT") or {}
        if made.get("merged"):
            job.add("merged", sha=made.get("sha", ""), by="factory")
            return "merged"
        blocks = ["GitHub refused the merge (a branch rule, or the head moved)"]
    if any(e.get("ev") == "ci" and e.get("state") == "green" and e.get("sha") == head for e in job.events):
        return "ready"                                       # told once already for this commit
    job.add("ci", state="green", sha=head, detail="no check ran on the PR; the factory's proof is the only one" if unchecked else text)
    green = "" if unchecked else f"; {len(runs) - len(unrun)} of its {len(runs)} checks are green" if unrun else " and its checks are green"
    job.tell(f"**Ready for you:** {pr.get('html_url', 'the PR')} is proved{green}. "
             f"The factory did not merge it because {'; '.join(blocks)}. Merge it when you are satisfied; the factory then watches main.")
    return "told"


def revert(job, top: Path, sha: str, detail: str) -> str:
    """A red main after a merge: a revert branch and PR. Merged here only when the recipe says so."""
    ship, recipe_mod = tools()
    state, recipe, trunk = job.state, recipe_mod.load(top), factory.trunk(top)
    branch, repo = f"factory/revert-{job.id}-{sha[:7]}", "/".join(ship.slug(top))
    job.add("main", state="red", sha=sha, detail=detail)
    try:
        ship.git(top, "fetch", "-q", "origin", trunk, check=True)
        ship.git(top, "branch", "-f", branch, "FETCH_HEAD", check=True)
        with factory.checkout(top, branch) as tree:
            parents = len(ship.git(tree, "rev-list", "--parents", "-n", "1", sha, check=True).stdout.split()) - 1
            ship.git(tree, *WHO, "revert", "--no-edit", *(["-m", "1"] if parents > 1 else []), sha, check=True)
            ship.push(tree)
            pr = ship.pr(tree, title=f"Revert \"{' '.join(job.ticket['title'].split())}\" (#{job.id}): main went red",
                         body=f"Refs #{job.id}. Main went red after PR #{state['pr']} merged as `{sha[:10]}`:\n\n> {detail}\n\n"
                              "This takes that merge out again. Opened by the factory; the job goes on with the failure as its brief.")
    except ship.Stop as stop:
        wait(job, f"main went red after PR #{state['pr']} merged ({detail}), and the revert could not be made: {stop}")
        return "stopped"
    if recipe["revert"] == "merge":
        made = ship.api(f"repos/{repo}/pulls/{pr['number']}/merge", "-f", "merge_method=squash", method="PUT") or {}
        if made.get("merged"):
            job.add("reverted", pr=pr["number"], why=f"main went red after the merge and it was reverted (PR #{pr['number']}): {detail}")
            job.tell(f"**Main went red after the merge, so it was taken out again** (PR #{pr['number']}).\n\n> {detail}\n\n"
                     "The job goes back to a run with that failure.")
            return "reverted"
    wait(job, f"main went red after PR #{state['pr']} merged ({detail}). The revert is PR #{pr['number']}: merge it (or fix main "
              "another way), then answer here and the job goes on with the failure as its brief.")
    return "asked"


def unproved(job, sha: str, detail: str) -> str:
    """Main has a check that did not run: the owner is told once for each such finding, and the job stays merged, so a
    re-run by hand that ends green still closes the ticket. No revert: an unrun check says nothing against the change."""
    detail = detail[:500]
    if not any(e.get("ev") == "main" and e.get("state") == "unrun" and e.get("sha") == sha and e.get("detail") == detail for e in job.events):
        job.add("main", state="unrun", sha=sha, detail=detail)
        job.tell(f"**Main is not proved.** Merged as `{sha[:10]}`, but {detail}. That says nothing against the change, so nothing was "
                 "reverted, and this ticket stays open. Run the recipe's checks on main (`python .claude/hooks/factory_recipe.py "
                 "prove` in a checkout of it), or re-run the check(s) where the repo's CI runs: the factory closes the ticket when "
                 "main is green. `/factory stop` ends the watch without that.")
    return "unrun"


def watch(job, top: Path) -> str:
    """One look at main after the job's merge: green, flake (re-run once), unrun (the owner's), waiting, unwatched, or
    what revert made of a red one."""
    ship, recipe_mod = tools()
    state, recipe = job.state, recipe_mod.load(top)
    owner, name = ship.slug(top)
    sha = state["merged"]
    runs = ship.live((ship.api(f"repos/{owner}/{name}/commits/{sha}/check-runs?per_page=100") or {}).get("check_runs") or []) if sha else []
    reruns = [e for e in job.events if e.get("ev") == "main" and e.get("state") == "flake"]
    failed = [r for r in runs if r.get("conclusion") in ship.FAILED]
    if failed:
        verdicts = [ship.judge(owner, name, r) for r in failed]
        again = [r for r in failed if "/actions/runs/" in (r.get("details_url") or "")]
        if all(v.startswith("FLAKE") for v in verdicts) and len(again) == len(failed) and not reruns:
            for r in again:
                run_id = r["details_url"].split("/actions/runs/")[1].split("/")[0]
                ship.api(f"repos/{owner}/{name}/actions/runs/{run_id}/rerun-failed-jobs", method="POST")
            job.add("main", state="flake", sha=sha, detail=verdicts[0])
            return "flake"
        detail = "; ".join(f"{r.get('name', 'a check')}: {v or 'failed'}" for r, v in zip(failed, verdicts))[:500]
        return revert(job, top, sha, detail)
    miss, pending = ship.missed(runs), [r.get("name", "a check") for r in runs if r.get("status") != "completed"]
    here = [e.get("at", 0.0) for e in reruns if e.get("sha") == sha]                # a re-run gets the whole window again
    late = job.now() - max([state["since"], *here]) > recipe["watch_minutes"] * 60
    if miss and not pending and not reruns:                 # GitHub re-runs nothing in a run that still has a job going
        idle = [ship.unmanned(owner, name, r) for r in ship.unrun(runs)]
        if all(idle):
            for run_id in dict.fromkeys(idle):
                ship.api(f"repos/{owner}/{name}/actions/runs/{run_id}/rerun-failed-jobs", method="POST")
            job.add("main", state="flake", sha=sha, detail=f"{miss}: no runner took it, re-run once")
            return "flake"
    if (miss and (late or not pending)) or (pending and here and late):
        slow = f"{len(pending)} of {len(runs)} checks still not finished ({', '.join(pending[:4])}{', ...' if len(pending) > 4 else ''})"
        return unproved(job, sha, "; ".join([miss] * bool(miss) + [slow] * bool(pending)))
    if runs and not pending:
        job.add("main", state="green", sha=sha)
        job.tell(f"**Done.** Merged as `{sha[:10]}`, and main's {len(runs)} check(s) are green there.")
        job.add("closed")
        return "green"
    if late and not runs:                   # no CI at all: the factory's own proof speaks for main when the files are the same
        proof = next((e.get("sha", "") for e in reversed(job.events) if e.get("ev") == "proved" and e.get("ok")), "")
        ship.git(top, "fetch", "-q", "origin", factory.trunk(top))
        tree = lambda ref: ship.git(top, "rev-parse", "-q", "--verify", f"{ref}^{{tree}}").stdout.strip() if ref else ""  # noqa: E731
        if sha and proof and tree(sha) and tree(sha) == tree(proof):
            job.add("main", state="green", sha=sha, detail="no CI; main holds exactly the proved files")
            job.tell(f"**Done.** Merged as `{sha[:10]}`. No CI ran on main, but main holds exactly the files the factory proved "
                     f"at `{proof[:10]}`, so that proof is main's.")
            job.add("closed")
            return "green"
        return unproved(job, sha, f"no check ran on main within {recipe['watch_minutes']} minutes, and main holds other files "
                                  "than the factory proved (the base moved on)")
    if late:
        job.add("main", state="unwatched", sha=sha)
        job.tell(f"**Merged** as `{sha[:10]}`. No check finished on main within {recipe['watch_minutes']} minutes, so main was not "
                 "proved by anything; the ticket is closed.")
        job.add("closed")
        return "unwatched"
    return "waiting"


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    verb = argv[0] if argv else ""
    if verb not in ("deliver", "look", "watch") or "--issue" not in argv:
        print(__doc__.split("\n\n")[1])
        return 0 if verb in ("", "-h", "--help") else 2
    top = Path(hookkit.git(Path.cwd(), "rev-parse", "--show-toplevel").strip() or Path.cwd())
    place, number = factory.hub(top), int(argv[argv.index("--issue") + 1])
    ticket = next((t for t in place.tickets() if t["id"] == number), None)
    if not ticket:
        print(f"factory land: no open ticket #{number} carries the label")
        return 1
    job = factory.Job(place, ticket)
    if verb != "deliver":
        print(f"factory land: #{number} {globals()[verb](job, top)}")
        return 0
    folder = Path(argv[argv.index("--from") + 1]) if "--from" in argv else top / ".git" / "factory-out"
    try:
        result = json.loads((folder / "result.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        result = {"state": "failed", "why": "the run left no result (it crashed, or was cancelled)"}
    if mine(job, result.get("branch") or "") and (folder / "job.bundle").is_file():
        got = subprocess.run(["git", "fetch", "-q", str(folder / "job.bundle"), f"+{result['branch']}:{result['branch']}"],
                             cwd=str(top), capture_output=True, text=True)
        if got.returncode:
            result = {**result, "branch": "", "proof": None, "why": f"the run's branch could not be read: {got.stderr.strip()[-200:]}"}
    print(f"factory land: #{number} {deliver(job, top, result)}")
    return 0


class Fake:
    """GitHub, as far as ship.py and this file ask it, over a bare repo on disk: the selftest's `gh`."""

    def __init__(self, top: Path, scratch: Path):
        self.top, self.scratch, self.prs, self.runs, self.said, self.log_text = top, scratch, {}, {}, [], ""
        self.jobs: dict = {}                                 # an Actions job by its id, as ship's look asks for it

    def __call__(self, args: list) -> str:
        method, path = args[2], args[3]
        fields = dict(a.split("=", 1) for a in args[4:] if a != "-f")
        self.said.append(f"{method} {path}")
        got = self.answer(method, path.split("?")[0].split("/")[3:], path, fields)
        return json.dumps(got) if got is not None else ""

    def answer(self, method, parts, path, fields):
        if not parts:
            return {"default_branch": "main"}
        if parts[0] == "pulls" and len(parts) == 1 and method == "GET":
            branch = path.split("head=")[1].split("&")[0].split(":")[1]
            return [p for p in self.prs.values() if p["head"]["ref"] == branch and p["state"] == "open"]
        if parts[0] == "pulls" and len(parts) == 1:
            number = len(self.prs) + 1
            self.prs[number] = {"number": number, "html_url": f"https://example.test/pull/{number}", "state": "open", "merged": False,
                                "draft": False, "mergeable": True, "body": fields["body"], "title": fields["title"],
                                "head": {"ref": fields["head"], "sha": self.tip(fields["head"])}}
            return self.prs[number]
        if parts[0] == "pulls" and len(parts) == 2:
            pr = self.prs[int(parts[1])]
            pr["head"]["sha"] = self.tip(pr["head"]["ref"]) if pr["state"] == "open" else pr["head"]["sha"]
            pr.update(fields if method == "PATCH" else {})
            return pr
        if parts[0] == "pulls" and parts[2:] == ["merge"]:
            pr = self.prs[int(parts[1])]
            git = lambda *a: subprocess.run(["git", *WHO, *a], cwd=self.scratch, capture_output=True, text=True, check=True).stdout   # noqa: E731
            git("fetch", "-q", "origin")
            git("checkout", "-q", "-B", "main", "origin/main")
            git("merge", "-q", "--squash", f"origin/{pr['head']['ref']}")
            git("commit", "-q", "-m", f"{pr['title']} (squash)")
            git("push", "-q", "origin", "main")
            pr.update(state="closed", merged=True, merge_commit_sha=git("rev-parse", "HEAD").strip())
            return {"merged": True, "sha": pr["merge_commit_sha"]}
        if parts[0] == "commits":
            return {"check_runs": self.runs.get(parts[1], [])}
        if parts[:2] == ["actions", "jobs"]:
            return self.jobs.get(parts[2]) if len(parts) == 3 else None
        return {}

    def tip(self, branch: str) -> str:
        return subprocess.run(["git", "ls-remote", "origin", f"refs/heads/{branch}"], cwd=self.top, capture_output=True, text=True).stdout.split()[0]


def whole(tmp: Path, top: Path, place, hub, clock) -> list:
    """The line from end to end in one process (factory.tick): a ticket in; triage, a run by awayGHM with a stand-in
    claude, proof, PR, green checks, the factory's own merge, a green main; the ticket closed. Three ticks."""
    import os
    work = factory.beside("factory_work")
    ghm = work.home() if work else None
    if not ghm:
        return ["factory.work or GithubMaster's awayGHM is not here: the whole line was not run"]
    sys.path.insert(0, str(ghm / "loadout"))
    import awayGHM
    fake = tmp / "fake_claude.py"
    fake.write_text(work.FAKE, encoding="utf-8")
    quiet = lambda share, usage=None, probe=False: ""           # noqa: E731
    runner = type("Away", (), {"tail": staticmethod(awayGHM.tail),
                               "run": staticmethod(lambda task, repo, **kw: awayGHM.run(task, repo, **{**kw, "plan_check": quiet}))})
    run, asker = work.run, work.ask
    work.run, work.ask = (lambda job, folder: run(job, folder, runner)), (lambda text, system="": "CLEAR")
    os.environ.update(AWAY_CLAUDE=f'"{sys.executable}" "{fake}"', FAKE_WORK="good")
    bad, now = [], (lambda: clock[0])
    try:
        number = place.file("Count the votes", "Add vote.py with ok = True.")
        state = lambda: factory.Job(place, place._read(number), now).state       # noqa: E731
        factory.tick(place, top, number, now)
        bad += [f"tick 1 did not end with a PR: {state()['stage']}"] * (state()["stage"] != "pr")
        pr = hub.prs[max(hub.prs)]
        hub.runs[pr["head"]["sha"]] = [{"name": "tests", "status": "completed", "conclusion": "success"}]
        factory.tick(place, top, number, now)
        bad += [f"tick 2 did not merge the green, proved, low-risk PR: {state()['stage']}"] * (state()["stage"] != "merged" or not pr["merged"])
        hub.runs[state()["merged"]] = [{"name": "tests", "status": "completed", "conclusion": "success"}]
        factory.tick(place, top, number, now)
        end = place._read(number)
        bad += ["tick 3 did not close the ticket on a green main"] * (end["open"] or "factory:done" not in end["labels"])
        kinds = [e["ev"] for e in factory.parse(next(c["body"] for c in end["comments"] if c["body"].startswith(factory.LEDGER)))]
        bad += [f"the ledger does not tell the whole story: {kinds}"] * (kinds != ["filed", "picked", "worked", "proved", "landed", "merged", "main", "closed"])
    finally:
        work.run, work.ask = run, asker
        for name in ("AWAY_CLAUDE", "FAKE_WORK"):
            os.environ.pop(name, None)
    return bad


def in_folder(folder: Path, top: Path, hub, worked) -> list:
    """Tickets in a folder: no PR, no call to GitHub, a plain wait; and a delivery that did fail is the mirror's fault."""
    mirror, bad, said = factory.beside("factory_mirror"), [], len(hub.said)
    place = factory.Folder(folder)
    job = factory.Job(place, place._read(place.file("Add a vote label")))
    job.add("picked")
    bad += ["folder: a red proof did not go back to a run"] * (deliver(job, top, worked("import nothing_here\n")) != "red")
    job.add("picked")
    result = worked("ok = True\nplain = True\n")
    sha, got = result["proof"]["sha"], deliver(job, top, result)
    told = place.comments(job.id)[-1]["body"]
    bad += [f"folder: a proved change does not wait for the owner: {got}, {job.state['stage']}"] * (got != "proved" or job.state["stage"] != "needs-you")
    bad += ["folder: the proved branch was not pushed"] * (hub.tip(result["branch"]) != sha)
    bad += [f"folder: the owner is not told {word!r}: {told}" for word in
            (result["branch"], sha, "risk LOW", "Merging it is your move", "`/factory stop`", "another run") if word not in told]
    bad += [f"folder: the wait is worded as a failure: {told}"] * ("could not" in told or "needs you on this" in told)
    bad += ["the mirror counts the wait as a fault"] * any(f["kind"] == "asked" for f in mirror.walk(job.events)["faults"])
    factory.spoken(place, job.id, "Name it plainly.")
    bad += ["folder: a comment did not send the job back for a run"] * (factory.plan(place, top)[0][1] != "work")
    job = factory.Job(place, place._read(job.id))
    job.add("picked")
    broken = {**result, "proof": {**result["proof"], "sha": "0" * 40}}
    bad += ["a proof for another commit was delivered"] * (deliver(job, top, broken) != "stopped")
    names = [f["name"] for f in mirror.walk(job.events)["faults"] if f["kind"] == "asked"]
    bad += [f"the mirror does not see a delivery that failed: {names}"] * (names != ["the proof is for another commit than the branch holds"])
    factory.spoken(place, job.id, "/factory stop")
    bad += ["folder: /factory stop did not stop the job"] * (factory.plan(place, top)[0][0].state["stage"] != "stopped")
    bad += [f"folder: GitHub was called: {hub.said[said:]}"] * (len(hub.said) != said)
    return bad


def selftest() -> int:
    import os
    import tempfile
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    ship, recipe_mod = tools()
    bad, clock = [], [1000.0]
    real, real_url, ship.sleep = ship.gh, ship.origin_url, (lambda seconds: None)
    with tempfile.TemporaryDirectory(prefix="factory-land-", ignore_cleanup_errors=True) as tmp:
        tmp = Path(tmp)
        top, origin, scratch = tmp / "repo", tmp / "acme" / "proj.git", tmp / "scratch"
        git = lambda *args: subprocess.run(["git", *WHO, *args], cwd=top, capture_output=True, text=True).stdout     # noqa: E731
        origin.parent.mkdir()
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
        subprocess.run(["git", "init", "-q", "-b", "main", str(top)], check=True)
        (top / ".claude").mkdir()
        check = f'"{sys.executable}" -c "import vote"'
        recipe_file = top / ".claude" / "factory.json"
        recipe_file.write_text(json.dumps({"checks": {"tests": check}, "merge": {"auto": "low"}, "revert": "merge"}), encoding="utf-8")
        git("add", ".claude/factory.json")
        git("commit", "-q", "-m", "base")
        git("remote", "add", "origin", str(origin))
        git("push", "-q", "-u", "origin", "main")
        subprocess.run(["git", "clone", "-q", str(origin), str(scratch)], check=True)
        hub = Fake(top, scratch)
        ship.gh, ship.origin_url = hub, (lambda top: "https://github.com/acme/proj.git")
        try:
            place = factory.Folder(tmp / "hub", None)
            place.prs = True                                 # files stand in for GitHub's issues, Fake for its pull requests
            number = place.file("Add a vote label")
            job = factory.Job(place, place.tickets()[0], now=lambda: clock[0])
            job.add("picked")

            def worked(text: str) -> dict:                   # what factory_work.run would hand over, made by hand
                git("checkout", "-q", *([] if git("branch", "--list", "factory/1-add-a-vote-label") else ["-b"]), "factory/1-add-a-vote-label")
                (top / "vote.py").write_text(text, encoding="utf-8")
                git("add", "vote.py")
                git("commit", "-q", "-m", "vote: " + text.strip())
                git("checkout", "-q", "main")
                with factory.checkout(top, "factory/1-add-a-vote-label") as tree:
                    proof = recipe_mod.prove(tree, recipe_mod.load(top))
                    grade = recipe_mod.risk(recipe_mod.touched(tree, "main"), recipe_mod.load(top), proof)
                return {"state": "done", "cost": 0.25, "tokens": 900, "branch": "factory/1-add-a-vote-label", "commits": 1,
                        "proof": proof, "risk": list(grade), "said": "all done, trust me"}

            # a red proof never becomes a PR, and the work is still pushed
            bad += ["a red proof was delivered as a PR"] * (deliver(job, top, worked("import nothing_here\n")) != "red" or bool(hub.prs))
            bad += ["a red run's branch was not kept on origin"] * (not hub.tip("factory/1-add-a-vote-label"))
            bad += ["a red proof did not send the job back to a run"] * (factory.due(job.state, clock[0], factory.knobs(top))[0] != "work")
            # a green proof: pushed, a PR with the proof for its commit, CI started on the branch
            job.add("picked")
            result = {**worked("ok = True\n"), "risk": ["high", ["said by the run"]]}     # the run's own grade is not taken
            bad += ["a green proof did not land"] * (deliver(job, top, result) != "landed" or job.state["stage"] != "pr")
            pr = hub.prs.get(1) or {"body": "", "head": {"sha": ""}}
            bad += ["the PR does not carry the proof for its head commit"] * (not recipe_mod.vouched(pr["body"], pr["head"]["sha"]) or "Risk: LOW" not in pr["body"])
            bad += ["the PR closes the issue by itself (main must be watched first)"] * ("closes #" in pr["body"].lower() or "Refs #1" not in pr["body"])
            bad += ["a workflow was started (Actions runs nothing)"] * any("/dispatches" in line for line in hub.said)
            # no check yet: wait. A red check: back to a run with what failed.
            bad += ["a PR with no checks yet was not waited on"] * (look(job, top) != "waiting")
            clock[0] += (NO_CI + 1) * 60                      # no CI ever came: the owner's to merge, never the factory's
            bad += ["a PR that no CI checked was merged on the word of the worker's machine"] * (look(job, top) != "told" or hub.prs[1]["merged"])
            hub.runs[pr["head"]["sha"]] = [{"name": "tests", "status": "completed", "conclusion": "failure", "details_url": ""}]
            bad += ["a red check did not send the job back"] * (look(job, top) != "red" or job.state["stage"] != "working" or "tests failed" not in job.state["red"])
            # the fix run: same PR, new proof; green and low risk: merged by the factory, then main is watched
            job.add("picked")
            bad += ["the fix did not land on the same PR"] * (deliver(job, top, worked("ok = True\nfixed = True\n")) != "landed" or len(hub.prs) != 1)
            head = hub.prs[1]["head"]["sha"] = hub.tip("factory/1-add-a-vote-label")
            bad += ["the PR body's proof was not renewed for the new commit"] * (not recipe_mod.vouched(hub.prs[1]["body"], head))
            hub.runs[head] = [{"name": "tests", "status": "completed", "conclusion": "success"}]
            hub.prs[1]["mergeable"] = None
            bad += ["a PR GitHub has not called mergeable was merged"] * (look(job, top) != "told" or hub.prs[1]["merged"])
            bad += ["the owner was told twice for one commit"] * (look(job, top) != "ready")
            # ship's look no longer calls a check that did not run green. No runner took it: one re-run, by the ledger's
            # count; after that, or when a person must settle it, the PR stays the owner's and no run is spent on it
            hub.prs[1]["mergeable"], hub.jobs["88"] = True, {"runner_name": None, "steps": []}
            mac = {"name": "mac", "status": "completed", "conclusion": "cancelled", "app": {"slug": "github-actions"},
                   "details_url": "https://github.com/acme/proj/actions/runs/77/job/88"}
            asked = lambda: sum("runs/77/rerun-failed-jobs" in line for line in hub.said)                # noqa: E731
            for what, runs, want, posts in (("no runner took a check", [mac], "waiting", 1), ("no runner took it twice", [mac], "ready", 1),
                                            ("a check waits for an approval", [{**mac, "conclusion": "action_required"}], "ready", 1)):
                hub.runs[head] = [{"name": "tests", "status": "completed", "conclusion": "success"}] + runs
                got = look(job, top)
                bad += [f"{what}: look said {got}, re-runs asked {asked()}, stage {job.state['stage']}"] * (
                    got != want or asked() != posts or job.state["stage"] != "pr" or hub.prs[1]["merged"])
            hub.runs[head] = [{"name": "tests", "status": "completed", "conclusion": "success"}]
            hub.prs[1]["mergeable"] = True
            hub.runs[head] = [{"name": "tests", "status": "completed", "conclusion": "success"},
                              {"name": "mac", "status": "completed", "conclusion": "cancelled"}]
            bad += ["a PR with a check that never ran (cancelled) was merged as green"] * (look(job, top) != "ready" or hub.prs[1]["merged"])
            hub.runs[head] = [{"name": "tests", "status": "completed", "conclusion": "success"}]
            bad += ["a proved, green, low-risk PR was not merged"] * (look(job, top) != "merged" or job.state["stage"] != "merged")
            merged = job.state["merged"]
            bad += ["main was called green before any check ran"] * (watch(job, top) != "waiting")
            # main goes red: a revert PR, merged because the recipe says so; the job goes back with main's failure
            hub.runs[merged] = [{"name": "tests", "status": "completed", "conclusion": "failure", "details_url": ""}]
            bad += ["a red main was not reverted"] * (watch(job, top) != "reverted" or job.state["stage"] != "working" or job.state["reverts"] != 1)
            tree_now = subprocess.run(["git", "ls-tree", "--name-only", "-r", hub.tip("main")], cwd=scratch, capture_output=True, text=True)
            subprocess.run(["git", "fetch", "-q", "origin"], cwd=scratch)
            names = subprocess.run(["git", "ls-tree", "--name-only", "-r", "origin/main"], cwd=scratch, capture_output=True, text=True).stdout
            bad += [f"main still holds the reverted change: {names} {tree_now.stderr}"] * ("vote.py" in names)
            bad += ["the revert was pushed to main instead of merged as a PR"] * (len(hub.prs) != 2 or "Revert" not in hub.prs[2]["title"])
            bad += ["the job did not keep main's failure for the next run"] * ("main went red" not in job.state["red"])
            # a commit nobody proved: never merged by the factory, even green
            job.add("picked")
            deliver(job, top, worked("ok = True\nfixed = 2\n"))
            git("checkout", "-q", "factory/1-add-a-vote-label")
            (top / "sneak.py").write_text("x = 1\n", encoding="utf-8")
            git("add", "sneak.py")
            git("commit", "-q", "-m", "pushed by hand after the proof")
            git("push", "-q", "origin", "factory/1-add-a-vote-label")
            git("checkout", "-q", "main")
            hub.runs[hub.tip("factory/1-add-a-vote-label")] = [{"name": "tests", "status": "completed", "conclusion": "success"}]
            bad += ["a commit pushed after the proof was merged by the factory"] * (look(job, top) != "told" or hub.prs[3]["merged"])
            # merged by the owner, main green: the ticket closes
            hub.prs[3].update(state="closed", merged=True, merge_commit_sha="f" * 40, merged_by={"login": "max"})
            bad += ["the owner's merge was not recorded"] * (look(job, top) != "merged")
            # a check on main that did not run: never green, never a closed ticket, never a revert. No runner took it: one
            # re-run, by the ledger's count. Else the owner is told once which checks, and main is still watched
            good, sha3 = {"name": "tests", "status": "completed", "conclusion": "success"}, "f" * 40
            idle, taken = {"runner_name": None, "steps": []}, {"runner_name": "mac-3", "steps": [{"name": "Set up job"}]}
            told = lambda: [c["body"] for c in place.comments(number) if "Main is not proved" in c["body"]]   # noqa: E731
            before = asked()
            for what, runs, its_job, later, want, posts, tells, named in (
                    ("cancelled after a runner took it", [good, mac], taken, 0, "unrun", 0, 1, "mac: cancelled"),
                    ("the same, looked at again", [good, mac], taken, 0, "unrun", 0, 1, "mac: cancelled"),
                    ("waits for an approval", [good, {**mac, "name": "deploy", "conclusion": "action_required"}], idle, 0, "unrun", 0, 2, "deploy: action_required"),
                    ("stale", [good, {**mac, "name": "old", "conclusion": "stale"}], idle, 0, "unrun", 0, 3, "old: stale"),
                    ("one with no runner beside one that had an approval to wait for", [mac, {**mac, "name": "gate", "conclusion": "action_required"}],
                     idle, 0, "unrun", 0, 4, "gate: action_required"),
                    ("no runner, another check still going", [{**good, "status": "in_progress", "conclusion": None}, {**mac, "name": "win"}], idle, 0,
                     "waiting", 0, 4, ""),
                    ("no runner took it", [good, {**mac, "name": "win"}], idle, 61, "flake", 1, 4, ""),
                    ("the re-run waits for a runner", [good, {**mac, "name": "win", "status": "queued", "conclusion": None}], idle, 0, "waiting", 1, 4, ""),
                    ("the re-run never got one either", [good, {**mac, "name": "win", "status": "queued", "conclusion": None}], idle, 61, "unrun", 1, 5, "win"),
                    ("no runner took it twice", [good, {**mac, "name": "win"}], idle, 0, "unrun", 1, 6, "win: cancelled")):
                hub.runs[sha3], hub.jobs["88"] = runs, its_job
                clock[0] += later * 60
                got = watch(job, top)
                bad += [f"main, {what}: watch said {got}, re-runs asked {asked() - before}, told {len(told())}, stage {job.state['stage']}"] * (
                    got != want or asked() - before != posts or len(told()) != tells or named not in (told() or [""])[-1]
                    or job.state["stage"] != "merged" or not place._read(number)["open"] or len(hub.prs) != 3)
            # merged green in the end: a cancelled run that a newer suite ran again does not count
            hub.runs[sha3] = [{**mac, "check_suite": {"id": 1}}, {**mac, "conclusion": "success", "check_suite": {"id": 2}}, good]
            bad += ["a green main did not close the ticket"] * (watch(job, top) != "green" or place._read(number)["open"])
            # a question: the job waits, and says so once on the issue
            two = place.file("Let people comment")
            job2 = factory.Job(place, place.tickets()[0], now=lambda: clock[0])
            job2.add("picked")
            bad += ["a question did not make the job wait"] * (deliver(job2, top, {"state": "done", "asked": "Where do comments show?", "cost": 0.01}) != "asked"
                                                              or job2.state["stage"] != "needs-you")
            bad += ["the owner was not asked on the issue"] * (sum("Where do comments show?" in c["body"] and c["body"].startswith(factory.MARK)
                                                                   for c in place.comments(two)) != 1)
            # a result that names a branch that is not the job's: nothing of it is pushed
            tip = hub.tip("main")
            forged = {"state": "done", "branch": "main", "commits": 1, "proof": {"ok": True, "sha": tip, "checks": []}, "risk": ["low", []]}
            bad += ["a run that named main as its branch was delivered"] * (deliver(job2, top, forged) != "red" or hub.tip("main") != tip or mine(job2, "factory/1-x")
                                                                             or not mine(job, "factory/1-add-a-vote-label"))
            bad += ["the spend is not in the ledger"] * (abs(job.state["cost"] - 1.0) > 1e-9)
            bad += whole(tmp, top, place, hub, clock)
            bad += in_folder(tmp / "plain", top, hub, worked)            # tickets in a folder, origin on GitHub
            ship.origin_url = real_url
            bad += in_folder(tmp / "plainer", top, hub, worked)          # and origin a folder too: no GitHub at all
        finally:
            ship.gh, ship.origin_url = real, real_url
    return hookkit.report("factory land", bad)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
