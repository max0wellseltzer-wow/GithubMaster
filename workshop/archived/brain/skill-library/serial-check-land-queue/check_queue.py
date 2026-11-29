"""serial-check-land-queue: run project checks one at a time on a busy 4 GB PC, then land only the ones that passed.

For each queued project, in order:
  1. wait until no other heavy check runs (python processes whose command line matches busy_pattern);
  2. run the project's check with output to a log; PASSED needs exit 0 AND the pass line (default "CHECK PASSED")
     in the last lines - an exit 0 with no pass line is NO_PASS_LINE, never a pass;
  3. PASSED only: land it. In a project that is its own git repo: add the named files, commit (message file),
     fetch and refuse if the project's upstream has commits we lack (a peer pushed), push. Then the root:
     fetch, fast-forward to upstream (other instances push root main), refuse if the root's pointer for the
     project is not an ancestor of what we land (a peer moved it), `git add -- <project>` BY NAME (never -A),
     commit, push; a rejected push is fetched, rebased (only our one commit) and retried once.
     A project folder that is not a repo (tv-lens, tv-forge) has its named files committed in the root.
State is a JSON file: rerunning the same queue skips items already LANDED or CHECKED-and-unchanged.

    python check_queue.py plan QUEUE.json                  # what would run, in order; changes nothing
    python check_queue.py run QUEUE.json --state STATE.json --go [--log-dir DIR]
    python check_queue.py --selftest                       # temp git repos + fake checks; no project check runs

QUEUE.json:
  {"root": "C:/Autotrade", "poll_seconds": 30,
   "busy_pattern": "tv_core\\\\.checklog|lens\\\\.check|forge\\\\.check|run_experiments|pytest|check_all",
   "items": [{"project": "tv-blend", "files": ["tv_blend/ask.py", "tests/test_ask.py"], "msg_file": "msg_ask.txt",
              "check": ["cmd", "/c", "check.bat"], "pass_regex": "CHECK PASSED", "root_msg": "optional"}]}
  "files" empty or absent: nothing is committed in the project (already committed); it is still pushed and bumped.
  "land": false checks without landing.
Exit: 0 every item PASSED (and landed if asked), 1 a check failed / NO_PASS_LINE, 3 LAND_BLOCKED (queue stopped).
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

DEFAULT_BUSY = r"tv_core\.checklog|lens\.check|forge\.check|run_experiments|pytest|check_all"
PS_BUSY = ["powershell", "-NoProfile", "-NonInteractive", "-Command",
           "Get-CimInstance Win32_Process | Where-Object { $_.Name -like 'python*' } | "
           "ForEach-Object { [string]$_.ProcessId + ' ' + $_.CommandLine }"]


class Blocked(Exception):
    pass


def sh(cmd: list[str], cwd: Path) -> tuple[int, str]:
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.returncode, (p.stdout + p.stderr).strip()


def git(cwd: Path, *args: str) -> str:
    code, out = sh(["git", *args], cwd)
    if code:
        raise Blocked(f"git {' '.join(args)} in {cwd.name}: {out[-300:]}")
    return out


def has_upstream(cwd: Path) -> bool:
    return sh(["git", "rev-parse", "--abbrev-ref", "@{u}"], cwd)[0] == 0


# ---------- waiting ----------
def busy_lines(q: dict) -> list[str]:
    cmd = q.get("busy_cmd") or PS_BUSY
    code, out = sh(cmd, Path(q.get("root", ".")))
    pat = re.compile(q.get("busy_pattern", DEFAULT_BUSY))
    me = str(os.getpid())
    return [ln for ln in out.splitlines() if pat.search(ln) and not ln.startswith(me + " ")]


def wait_free(q: dict, log=print) -> int:
    waits = 0
    while True:
        busy = busy_lines(q)
        if not busy:
            return waits
        if waits == 0:
            log(f"WAIT  {len(busy)} heavy process(es) running: {busy[0][:110]}")
        waits += 1
        time.sleep(float(q.get("poll_seconds", 30)))


# ---------- checking ----------
def run_check(q: dict, item: dict, log_dir: Path) -> tuple[str, str]:
    proj = Path(q["root"]) / item["project"]
    cmd = item.get("check") or (["cmd", "/c", "check.bat"] if (proj / "check.bat").is_file() else ["sh", "check.sh"])
    log_dir.mkdir(parents=True, exist_ok=True)
    logf = log_dir / f"{item['project']}_{time.strftime('%Y%m%d-%H%M%S')}.log"
    t0 = time.monotonic()
    with logf.open("w", encoding="utf-8") as fh:
        p = subprocess.run(cmd, cwd=proj, stdout=fh, stderr=subprocess.STDOUT,
                           env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    tail = [ln for ln in logf.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()][-15:]
    passed_line = any(re.search(item.get("pass_regex", r"CHECK PASSED"), ln) for ln in tail)
    verdict = ("PASSED" if p.returncode == 0 and passed_line else
               "NO_PASS_LINE" if p.returncode == 0 else "FAILED")
    return verdict, f"exit {p.returncode} in {time.monotonic() - t0:.0f}s, log {logf}"


# ---------- landing ----------
def root_commit(root: Path, item: dict, out: dict, own_repo: bool) -> bool:
    """fetch + fast-forward the root, check the pointer, add BY NAME, commit only those paths. True if committed."""
    if has_upstream(root):
        git(root, "fetch")
        code, msg = sh(["git", "merge", "--ff-only", "@{u}"], root)
        if code:
            raise Blocked(f"root cannot fast-forward to upstream: {msg[-200:]}")
    files = item.get("files") or []
    if own_repo:
        ptr = sh(["git", "rev-parse", f"HEAD:{item['project']}"], root)
        if ptr[0] == 0 and sh(["git", "merge-base", "--is-ancestor", ptr[1], out["project_sha"]],
                              root / item["project"])[0] != 0:
            raise Blocked(f"root's pointer for {item['project']} ({ptr[1][:7]}) is not in what we land: a peer moved it")
        paths = [item["project"]]
        msg_args = ["-m", item.get("root_msg") or f"{item['project']} {out['project_sha'][:7]}: pointer bump (check passed)"]
    else:
        paths = [f"{item['project']}/{f}" for f in files]
        msg_args = ["-F", item["msg_file"]] if item.get("msg_file") else ["-m", f"{item['project']}: queued change (check passed)"]
    if not paths:
        return False
    git(root, "add", "--", *paths)
    if sh(["git", "diff", "--cached", "--quiet", "--", *paths], root)[0] == 0:
        return False
    git(root, "commit", "-q", *msg_args, "--", *paths)       # only these paths, whatever else is staged
    return True


def land(q: dict, item: dict, before_root_push=None) -> dict:
    root = Path(q["root"])
    proj = root / item["project"]
    msg_file = item.get("msg_file")
    files = item.get("files") or []
    own_repo = (proj / ".git").exists()
    out: dict = {}
    if own_repo:
        if files:
            git(proj, "add", "--", *files)
            if sh(["git", "diff", "--cached", "--quiet"], proj)[0] != 0:
                git(proj, "commit", "-F", msg_file) if msg_file else git(proj, "commit", "-m", f"{item['project']}: queued change")
        if has_upstream(proj):
            git(proj, "fetch")
            if sh(["git", "merge-base", "--is-ancestor", "@{u}", "HEAD"], proj)[0] != 0:
                raise Blocked(f"{item['project']}: its upstream has commits this tree lacks (a peer pushed); "
                              "integrate them and re-check")
            git(proj, "push")
        out["project_sha"] = git(proj, "rev-parse", "HEAD")
    committed = root_commit(root, item, out, own_repo)
    if has_upstream(root):
        if before_root_push:
            before_root_push()
        if sh(["git", "push", "-q"], root)[0] != 0:
            # another instance pushed root main meanwhile: undo OUR one commit (working tree untouched), fast-forward,
            # redo the same commit on top, push once more. Never a rebase: the live root always has dirty files.
            if not committed:
                raise Blocked("root push rejected and there is no commit of ours to redo")
            git(root, "reset", "-q", "--soft", "HEAD~1")   # --soft: the index (and anything others staged) is kept
            root_commit(root, item, out, own_repo)
            git(root, "push", "-q")
    out["root_sha"] = git(root, "rev-parse", "HEAD")
    return out


# ---------- the queue ----------
def plan(q: dict) -> list[str]:
    rows = [f"wait for no process matching /{q.get('busy_pattern', DEFAULT_BUSY)}/ before each check"]
    for i, it in enumerate(q["items"], 1):
        own = (Path(q.get("root", ".")) / it["project"] / ".git").exists()
        what = ", ".join(it.get("files") or [])
        landing = (("land " + (what or "(already committed)") + " + root pointer") if own else
                   (f"commit {what} in the root" if what else "nothing to commit (not its own repo)"))
        rows.append(f"{i}. check {it['project']} ({' '.join(it.get('check') or ['check.bat'])}) -> "
                    + (landing if it.get("land", True) else "no landing"))
    return rows


def run_queue(q: dict, state_path: Path, log_dir: Path, log=print, before_root_push=None) -> int:
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.is_file() else {}
    worst = 0
    for it in q["items"]:
        name = it["project"]
        st = state.get(name, {})
        if st.get("stage") == "LANDED" or (st.get("stage") == "PASSED" and not it.get("land", True)):
            log(f"SKIP  {name}: already {st['stage']} ({st.get('root_sha', '')[:7]})")
            continue
        waited = wait_free(q, log)
        verdict, info = run_check(q, it, log_dir)
        st = {"stage": verdict, "info": info, "waited_polls": waited, "at": time.strftime("%Y-%m-%dT%H:%M:%S")}
        log(f"{verdict:12} {name}: {info}")
        if verdict == "PASSED" and it.get("land", True):
            try:
                st.update(land(q, it, before_root_push))
                st["stage"] = "LANDED"
                log(f"LANDED       {name}: project {st.get('project_sha', '-')[:7]} root {st['root_sha'][:7]}")
            except Blocked as e:
                st["stage"] = "LAND_BLOCKED"
                st["why"] = str(e)
                log(f"LAND_BLOCKED {name}: {e}")
                state[name] = st
                state_path.write_text(json.dumps(state, indent=1), encoding="utf-8")
                return 3
        elif verdict != "PASSED":
            worst = 1
        state[name] = st
        state_path.write_text(json.dumps(state, indent=1), encoding="utf-8")
    return worst


# ---------- selftest ----------
def _selftest() -> int:
    ok: dict[str, bool] = {}
    env_keys = {"GIT_AUTHOR_NAME": "q", "GIT_AUTHOR_EMAIL": "q@example.invalid", "GIT_COMMITTER_NAME": "q",
                "GIT_COMMITTER_EMAIL": "q@example.invalid"}
    saved = {k: os.environ.get(k) for k in env_keys}
    os.environ.update(env_keys)
    try:
        with tempfile.TemporaryDirectory(prefix="queue_selftest_") as t:
            t = Path(t)
            py = sys.executable

            def g(cwd, *a):
                code, out = sh(["git", "-c", "protocol.file.allow=always", *a], cwd)
                assert code == 0, out
                return out
            for name in ("root.git", "x.git"):
                g(t, "init", "-q", "--bare", "-b", "main", name)
            for name, remote in (("xsrc", "x.git"), ("rootsrc", "root.git")):
                (t / name).mkdir()
                g(t / name, "init", "-q", "-b", "main")
                (t / name / "README").write_text(name, encoding="utf-8")
                g(t / name, "add", "README")
                g(t / name, "commit", "-q", "-m", "init")
                g(t / name, "remote", "add", "origin", str(t / remote))
                g(t / name, "push", "-q", "-u", "origin", "main")
            g(t, "clone", "-q", str(t / "root.git"), "root")
            root = t / "root"
            g(root, "submodule", "add", "-q", str(t / "x.git"), "tv-x")
            for d in ("tv-y", "tv-z", "tv-w"):
                (root / d).mkdir()
                (root / d / "m.py").write_text("v = 1\n", encoding="utf-8")
            g(root, "add", ".")
            g(root, "commit", "-q", "-m", "projects")
            g(root, "push", "-q")
            g(root / "tv-x", "checkout", "-q", "main")
            (root / "tv-x" / "a.py").write_text("print('new')\n", encoding="utf-8")
            (root / "tv-y" / "m.py").write_text("v = 2\n", encoding="utf-8")
            (root / "tv-z" / "m.py").write_text("v = 3\n", encoding="utf-8")
            (root / "unrelated.txt").write_text("someone else's dirty file\n", encoding="utf-8")
            (root / "tv-w" / "m.py").write_text("v = 4\n", encoding="utf-8")
            (root / "staged_by_peer.txt").write_text("staged by another session\n", encoding="utf-8")
            g(root, "add", "staged_by_peer.txt")
            (t / "msg_w.txt").write_text("tv-w: v = 4\n", encoding="utf-8")
            (t / "msg.txt").write_text("tv-x: add a.py\n", encoding="utf-8")
            g(t, "clone", "-q", str(t / "root.git"), "peer")                 # another instance pushes root main
            (t / "peer" / "PLAN.md").write_text("peer plan commit\n", encoding="utf-8")
            g(t / "peer", "add", "PLAN.md")
            g(t / "peer", "commit", "-q", "-m", "peer: plan")
            g(t / "peer", "push", "-q")
            counter = t / "busy_count"
            busy_script = t / "busy.py"
            busy_script.write_text(
                "import pathlib, sys\np = pathlib.Path(sys.argv[1])\nn = int(p.read_text()) if p.exists() else 0\n"
                "p.write_text(str(n + 1))\nprint('4242 python -m pytest -q tests' if n < 2 else '')\n", encoding="utf-8")
            q = {"root": str(root), "poll_seconds": 0, "busy_cmd": [py, str(busy_script), str(counter)],
                 "items": [
                     {"project": "tv-x", "files": ["a.py"], "msg_file": str(t / "msg.txt"),
                      "check": [py, "-c", "print('ok'); print('CHECK PASSED')"]},
                     {"project": "tv-y", "files": ["m.py"], "check": [py, "-c", "import sys; print('CHECK FAILED'); sys.exit(1)"]},
                     {"project": "tv-z", "files": ["m.py"], "check": [py, "-c", "print('done')"]},
                     {"project": "tv-w", "files": ["m.py"], "msg_file": str(t / "msg_w.txt"),
                      "check": [py, "-c", "print('CHECK PASSED')"]}]}
            head0 = g(root, "rev-parse", "HEAD")
            ok["plan lists every item and changes nothing"] = len(plan(q)) == len(q["items"]) + 1 and g(root, "rev-parse", "HEAD") == head0
            logs: list[str] = []

            def peer_pushes_again():
                if (t / "peer_once").exists():
                    return
                (t / "peer_once").write_text("x", encoding="utf-8")
                (t / "peer" / "PLAN.md").write_text("peer plan commit 2\n", encoding="utf-8")
                g(t / "peer", "commit", "-q", "-am", "peer: plan 2")
                g(t / "peer", "push", "-q")
            state = t / "state.json"
            rc = run_queue(q, state, t / "logs", logs.append, before_root_push=peer_pushes_again)
            st = json.loads(state.read_text(encoding="utf-8"))
            ok["waited while a fake pytest process was busy (2 polls)"] = st["tv-x"]["waited_polls"] == 2
            ok["tv-x PASSED and LANDED"] = st["tv-x"]["stage"] == "LANDED"
            if st["tv-x"]["stage"] != "LANDED":
                print("  tv-x:", st["tv-x"].get("why") or st["tv-x"].get("info"))
                st["tv-x"].setdefault("project_sha", "")
                st["tv-x"].setdefault("root_sha", "")
            remote_x = g(t, "--git-dir", str(t / "x.git"), "rev-parse", "main")
            ok["the project commit reached its remote"] = remote_x == st["tv-x"]["project_sha"]
            ptr = g(t, "--git-dir", str(t / "root.git"), "rev-parse", "main:tv-x")
            ok["root remote's pointer is the landed project sha"] = ptr == st["tv-x"]["project_sha"]
            log_root = g(t, "--git-dir", str(t / "root.git"), "log", "--format=%s", "main")
            ok["a plain project folder (no .git) is committed in the root with its message"] = (
                st["tv-w"]["stage"] == "LANDED" and "tv-w: v = 4" in g(t, "--git-dir", str(t / "root.git"), "log",
                                                                        "--format=%s", "main"))
            ok["a file another session staged in the root is NOT swept into our commits"] = (
                "A  staged_by_peer.txt" in g(root, "status", "--porcelain"))
            ok["both peer commits survived (fetch + ff before, redo-on-top after a rejected push)"] = (
                "peer: plan" in log_root and "peer: plan 2" in log_root)
            ok["tv-y FAILED and was not committed"] = (st["tv-y"]["stage"] == "FAILED" and
                                                      "tv-y/m.py" in g(root, "status", "--porcelain"))
            ok["tv-z exit 0 without a pass line is NO_PASS_LINE, not landed"] = st["tv-z"]["stage"] == "NO_PASS_LINE"
            ok["an unrelated dirty root file stays unstaged (add by name)"] = "?? unrelated.txt" in g(root, "status", "--porcelain")
            ok["queue exit is 1 (a check failed)"] = rc == 1
            head1 = g(root, "rev-parse", "HEAD")
            logs.clear()
            q["items"] = q["items"][:1]
            rc2 = run_queue(q, state, t / "logs", logs.append)
            ok["rerun skips the LANDED item and makes no commit"] = (rc2 == 0 and logs[0].startswith("SKIP")
                                                                    and g(root, "rev-parse", "HEAD") == head1)
            # a peer moves tv-x's pointer: our next landing must refuse
            g(t, "clone", "-q", str(t / "x.git"), "xpeer")
            (t / "xpeer" / "b.py").write_text("peer\n", encoding="utf-8")
            g(t / "xpeer", "add", "b.py")
            g(t / "xpeer", "commit", "-q", "-m", "peer x")
            g(t / "xpeer", "push", "-q")
            (root / "tv-x" / "c.py").write_text("ours\n", encoding="utf-8")
            st2 = t / "state2.json"
            q["items"] = [{"project": "tv-x", "files": ["c.py"], "check": [py, "-c", "print('CHECK PASSED')"]}]
            rc3 = run_queue(q, st2, t / "logs", logs.append)
            ok["a peer push to the project blocks the landing (exit 3, nothing pushed)"] = (
                rc3 == 3 and json.loads(st2.read_text(encoding="utf-8"))["tv-x"]["stage"] == "LAND_BLOCKED"
                and g(t, "--git-dir", str(t / "root.git"), "rev-parse", "main:tv-x") == ptr)
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    n = sum(ok.values())
    print(f"[serial-check-land-queue] selftest {n}/{len(ok)} PASS")
    return 0 if n == len(ok) else 1


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return _selftest()
    if len(argv) >= 2 and argv[0] in ("plan", "run"):
        q = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
        if argv[0] == "plan" or "--go" not in argv:
            print("\n".join(plan(q)))
            if argv[0] == "run":
                print("(dry: add --go to run the checks and land)")
            return 0
        state = Path(argv[argv.index("--state") + 1]) if "--state" in argv else Path(argv[1]).with_suffix(".state.json")
        logs = Path(argv[argv.index("--log-dir") + 1]) if "--log-dir" in argv else Path(argv[1]).parent / "queue_logs"
        return run_queue(q, state, logs)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
