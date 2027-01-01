"""ci_triage: every check on a PR's head that is not green, sorted by what to do about it.

Usage: python ci_triage.py OWNER/REPO#N      (or a PR URL)
       python ci_triage.py --selftest

Classes, in the order they are tested (each was met on GithubMaster or brain PRs, 2026-12-04):
  NEVER RAN     cancelled with no runner and no step: a runner shortage, not code. On Max's account Actions starts
                nothing since 2026-12-31 (billing): no rerun, prove the PR locally (verifyGHM). On a repo whose
                Actions run: one `rerun-failed-jobs`, no more (#226: both macOS jobs waited 35 min; the rerun passed).
  RED ON BASE   the same check is red on the base branch's head too, and every failing line of this PR's log is in the
                base's log: not this PR's. Say so once; port a fix if one exists. A failing line the base does not
                have is this PR's own (one job holds 900 selftests): it gets a class below, and the line is printed.
  EXTERNAL      a commit status or an app other than GitHub Actions (Vercel): a service the diff may not touch. Say so
                once on the PR, naming what the diff does touch (brain#33: Vercel's root is a folder no PR touches).
  MACOS ONLY    fails on macOS, passes elsewhere: suspect /var vs /private/var (a resolved path compared with an
                unresolved one). Reproduce on Linux: run the test with TMPDIR set to a symlink to a real folder.
  WINDOWS ONLY  fails on Windows only: a path git cannot check out there (: * ? " < > | or CON/NUL/AUX), CRLF, or a
                timing line under load (physiotherapist's 600 ms line, #220). A selftest that fails beside others
                and passes alone is load-sensitive.
  RED           the rest: read the log (the command is printed) and find the root cause. "Flake" is not one.
Reads only (gh api GET). Changes nothing.
"""
import json, re, subprocess, sys

ACTIONS = "github-actions"
JOB = re.compile(r"/actions/runs/(\d+)/job/(\d+)")
FAILS = re.compile(r"^(FAIL|FAILED|ERROR|not ok|error)\b|^##\[error\]|^E  |^[\w.]*(Error|Exception)\b|\bFAILED$")
SUMMARY = re.compile(r"Process completed with exit code|\(\d+ of \d+\)")


def gh(path):
    out = subprocess.run(["gh", "api", path], capture_output=True, text=True)
    if out.returncode:
        raise SystemExit(f"ci_triage: gh api {path} failed: {out.stderr.strip()[:200]}")
    return json.loads(out.stdout or "null")


def log(repo, run):
    """The text of a check run's Actions log, "" when it has none or GitHub does not give it (logs expire)."""
    m = JOB.search(run.get("details_url") or "")
    if not m or (run.get("app") or {}).get("slug") != ACTIONS:
        return ""
    return subprocess.run(["gh", "api", f"repos/{repo}/actions/jobs/{m.group(2)}/logs"], capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stdout or ""


def failing(text):
    """{what a line says, without its time, colors and numbers: the line} for each line of a log that names a failure."""
    out = {}
    for line in text.splitlines():
        line = re.sub(r"^\S+Z ", "", re.sub(r"\x1b\[[0-9;]*m", "", line.lstrip("\ufeff"))).strip()
        if FAILS.search(line) and not SUMMARY.search(line):
            out.setdefault(re.sub(r"0x[0-9a-f]+|(?<![\w.])((/|[A-Z]:\\)\S*[/\\]|\d+(\.\d+)?s?\b)", "#", line), line)
    return out


def own_lines(text, base_text):
    """The failing lines of `text` that the base's log does not have; None when either log names no failure."""
    mine, theirs = failing(text), failing(base_text)
    return [line for key, line in mine.items() if key not in theirs] if mine and theirs else None


def classify(run, job, base_red, others_green, own=None):
    """run: a check run (or a commit status as {'name','conclusion','app':None}); job: its Actions job or None;
    base_red: names of checks red on the base head; others_green: names green on this head; own: own_lines()."""
    name = run.get("name") or ""
    if run.get("conclusion") == "cancelled" and job is not None and not job.get("runner_name") and not job.get("steps"):
        return "NEVER RAN"
    if name in base_red and not own:
        return "RED ON BASE"
    if (run.get("app") or {}).get("slug") != ACTIONS:
        return "EXTERNAL"
    twin = lambda os_: re.sub(r"(macos|windows|ubuntu)-latest", os_, name)  # noqa: E731
    if "macos" in name and twin("ubuntu-latest") in others_green:
        return "MACOS ONLY"
    if "windows" in name and twin("ubuntu-latest") in others_green:
        return "WINDOWS ONLY"
    return "RED"


ADVICE = {
    "NEVER RAN": "no runner was assigned. Max's repos (Actions off since 2026-12-31): do not rerun, prove it locally "
                 "(GithubMaster: python -B workshop/bench/verifyGHM.py). Elsewhere, rerun once: "
                 "gh api -X POST repos/{repo}/actions/runs/{run_id}/rerun-failed-jobs",
    "RED ON BASE": "red on {base} too; not this PR's: say so once on the PR",
    "EXTERNAL": "a service outside Actions; check whether the diff touches what it builds, then say so once",
    "MACOS ONLY": "suspect /var vs /private/var: rerun the failing test on Linux with TMPDIR set to a symlinked folder",
    "WINDOWS ONLY": "suspect a path Windows refuses, CRLF, or a timing line under load: rerun that test alone",
    "RED": "read the log and find the root cause",
}


def triage(spec):
    m = re.search(r"([\w.-]+/[\w.-]+)(?:#|/pull/)(\d+)", spec)
    if not m:
        raise SystemExit("usage: python ci_triage.py OWNER/REPO#N")
    repo, n = m.groups()
    pr = gh(f"repos/{repo}/pulls/{n}")
    sha, base = pr["head"]["sha"], pr["base"]["ref"]
    runs = gh(f"repos/{repo}/commits/{sha}/check-runs?per_page=100")["check_runs"]
    statuses = [{"name": s["context"], "conclusion": s["state"], "app": None, "details_url": s.get("target_url")}
                for s in gh(f"repos/{repo}/commits/{sha}/status").get("statuses", [])]
    base_sha = gh(f"repos/{repo}/branches/{base}")["commit"]["sha"]
    base_runs = gh(f"repos/{repo}/commits/{base_sha}/check-runs?per_page=100")["check_runs"]
    base_red = {r["name"]: r for r in base_runs if r.get("conclusion") in ("failure", "timed_out")}
    green = {r["name"] for r in runs if r.get("conclusion") in ("success", "skipped", "neutral")}
    bad = [r for r in runs + statuses if r.get("conclusion") not in ("success", "skipped", "neutral", None, "pending")]
    pending = sum(1 for r in runs if r.get("status") != "completed")
    print(f"{repo}#{n} head {sha[:8]}: {len(runs) + len(statuses)} checks, {len(bad)} not green, {pending} still running,"
          f" mergeable={pr.get('mergeable')} ({pr.get('mergeable_state')})")
    if pr.get("mergeable") is False:
        print("  CONFLICT     merge the base into the head (no rebase on a shared branch), rerun the gate, push")
    for r in bad:
        job = None
        url = r.get("details_url") or ""
        jm = JOB.search(url)
        if jm and (r.get("app") or {}).get("slug") == ACTIONS:
            job = gh(f"repos/{repo}/actions/jobs/{jm.group(2)}")
        own = own_lines(log(repo, r), log(repo, base_red[r["name"]])) if jm and r["name"] in base_red else []
        kind = classify(r, job, base_red, green, own)
        print(f"  {kind:12} {r['name']} ({r.get('conclusion')})")
        print("               " + ADVICE[kind].format(repo=repo, run_id=jm.group(1) if jm else "RUN_ID", base=base))
        if own is None and kind == "RED ON BASE":
            print("               only the job's name was compared: read both logs before you say so")
        for line in (own or [])[:3]:
            print(f"               not in {base}'s log: {line[:200]}")
        if jm and kind not in ("NEVER RAN", "EXTERNAL"):
            print(f"               log: gh api repos/{repo}/actions/jobs/{jm.group(2)}/logs | tail -60")
    return 0


def whole(run, base_run, text, base_text):
    """What triage prints for one red check on a planted PR and base: no network."""
    import contextlib, io
    global gh, log
    keep, out = (gh, log), io.StringIO()
    run = {**run, "status": "completed", "details_url": "https://github.com/o/r/actions/runs/1/job/9"}
    answers = {"pulls/": {"head": {"sha": "a" * 40}, "base": {"ref": "master"}, "mergeable": True}, "/status": {},
               "branches/": {"commit": {"sha": "b" * 40}}, "a/check-runs": {"check_runs": [run]},
               "b/check-runs": {"check_runs": [base_run]}, "jobs/": {"runner_name": "r", "steps": [1]}}
    gh = lambda path: next(v for k, v in answers.items() if k in path)  # noqa: E731
    log = lambda repo, r: text if r is run else base_text  # noqa: E731
    try:
        with contextlib.redirect_stdout(out):
            triage("o/r#1")
    finally:
        gh, log = keep
    return out.getvalue()


def selftest():
    act = {"slug": ACTIONS}
    green = {"checks (ubuntu-latest, python 3.12)"}
    cases = [
        ({"name": "checks (macos-latest, python 3.12)", "conclusion": "cancelled", "app": act},
         {"runner_name": "", "steps": []}, set(), "NEVER RAN"),
        ({"name": "checks (macos-latest, python 3.12)", "conclusion": "failure", "app": act},
         {"runner_name": "m1", "steps": [1]}, set(), "MACOS ONLY"),
        ({"name": "checks (windows-latest, python 3.12)", "conclusion": "failure", "app": act}, None, set(), "WINDOWS ONLY"),
        ({"name": "Vercel", "conclusion": "failure", "app": None}, None, set(), "EXTERNAL"),
        ({"name": "lint", "conclusion": "failure", "app": act}, None, {"lint"}, "RED ON BASE"),
        ({"name": "lint", "conclusion": "failure", "app": act}, None, set(), "RED"),
        ({"name": "checks (macos-latest, python 3.12)", "conclusion": "failure", "app": act}, None, set(), "MACOS ONLY"),
    ]
    for run, job, base_red, want in cases:
        got = classify(run, job, base_red, green)
        assert got == want, (run["name"], got, want)
    # a macOS failure with no Linux twin green is not called platform-only
    assert classify({"name": "checks (macos-latest, py)", "conclusion": "failure", "app": act}, None, set(), set()) == "RED"
    # the same job red on the base for another reason: the failing line decides, not the job's name (one job, 900 selftests)
    stamp = "2026-12-24T07:00:0{}.1234567Z {}"
    logs = lambda *names: "\n".join(stamp.format(n, x) for n, x in enumerate(  # noqa: E731
        ["ok      a.py", *(f"FAILED  {x}" for x in names), f"SELFTESTS FAILED ({len(names)} of 900): x",
         "##[error]Process completed with exit code 1."]))
    win = {"name": "checks (windows-latest, python 3.12)", "conclusion": "failure", "app": act}
    assert own_lines(logs("b.py", "mine.py"), logs("b.py", "c.py")) == ["FAILED  mine.py"]
    assert own_lines(logs("b.py"), logs("c.py", "b.py")) == [] and own_lines(logs("b.py"), "") is None
    assert own_lines("ValueError: 3 of /tmp/x1/a", "ValueError: 4 of /tmp/y22/a") == []
    assert own_lines("FAILED x/a/t.py::test_1", "FAILED x/b/t.py::test_1\nFAILED x/a/t.py::test_2")     # a name is not a number
    red = {win["name"]: {**win, "details_url": "https://github.com/o/r/actions/runs/1/job/2"}}
    got = classify(win, None, red, green, own_lines(logs("mine.py"), logs("c.py")))
    assert got == "WINDOWS ONLY", got
    assert classify(win, None, red, green, own_lines(logs("c.py"), logs("c.py"))) == "RED ON BASE"
    said = whole(win, red[win["name"]], logs("mine.py"), logs("c.py"))
    assert "RED ON BASE" not in said and "not in master's log: FAILED  mine.py" in said, said
    said = whole(win, red[win["name"]], logs("mine.py"), "")
    assert "RED ON BASE" in said and "only the job's name was compared" in said, said
    print("ci_triage selftest: ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(triage(sys.argv[1]))
