"""The workbench proved on a small throwaway repo, by doing what a person does: open, hunt, dig, edit, check again, watch, compare,
keep, bring in. Run: python apps/workbench/workbench.py --selftest"""
from __future__ import annotations

import contextlib
import http.client
import http.server
import io
import json
import os
import subprocess
import tempfile
import threading
from pathlib import Path

import wb_core
import wb_hunt
import wb_itself
import wb_lab
import wb_moments
import wb_parts
import workbench
from wb_core import GHM, Refused, Repo, git, run

PRICE = '''"""What an order costs. Discounts first, then delivery."""
FREE_OVER = 50      # orders over this ship free
SIZE, WAIT = 3, 0.5


def discount(total, code):
    """The total after a code."""
    if code == "TEN" and total > 20:
        return total * 0.9
    return total


def order(total, code=""):
    now = discount(total, code)
    return now if now > FREE_OVER else now + 5


def selftest():
    ok = discount(100, "TEN") == 90 and order(100) == 100 and order(10) == 15
    print("score: 7" if ok else "score: 0")
    return 0 if ok else 1


if __name__ == "__main__":
    import sys
    sys.exit(selftest() if "--selftest" in sys.argv else 0)
'''
BELL = '''"""The bell. Its selftest is a file of its own."""
import sys
import ring

if __name__ == "__main__":
    if "--selftest" in sys.argv:
        import bell_selftest
        sys.exit(bell_selftest.main())
'''
RING = "def loud(n):\n    return n > 3 and n > 1\n\n\ndef twice(n):\n    return n * 2\n"
BELL_TEST = "import ring\n\n\ndef main():\n    return 0 if ring.loud(5) and not ring.loud(0) else 1\n"
BAD = '''"""One of each fault the quick look names."""


def twice():
    return 1


def twice():
    return 2


def pile(thing, seen=[]):
    seen.append(thing)
    return seen


def nobody_calls_this_one():
    try:
        return {"a": 1, "a": 2}
        print("never")
    except Exception:
        pass


def check(x):
    assert (x, "is here")
    return open("notes.txt").read() if x is "yes" else twice() + pile(x) + check(x)
'''


def refused(act, *args) -> str:
    try:
        act(*args)
    except Refused as no:
        return str(no)
    return ""


def wait(bench, answer: dict) -> dict:
    job = bench.jobs[answer["job"]]
    job.thread.join(300)
    return job.told()


def missed_before(bench, root: Path, tmp: Path, hold) -> None:
    """Bugs the workbench planted in itself and this test once let through, one check for each. The first is one it really had."""
    repo, stop = bench.repo, threading.Event()

    # a function that blew up was shown as one that gave back None, and a crashed test as one that ended well
    crash = tmp / "crash.py"
    crash.write_text("import sys\n\n\ndef fine():\n    return None\n\n\ndef gives():\n    yield None\n\n\ndef blows():\n    fine()\n    list(gives())\n    raise ValueError('no')\n\n\nif sys.argv[1:] == ['--selftest']:\n    blows()\n", encoding="utf-8")
    ended = run([repo.python(), "-B", str(GHM / "apps/workbench/wb_watch.py"), "run", str(tmp / "crash.json"), str(crash), "--", "--selftest"], tmp, repo.env(tmp), 60)
    seen = wb_core.load(tmp / "crash.json", {"calls": []})
    outs = {c["name"]: c["calls"][0]["out"] for c in seen["calls"]}
    hold(f"an error coming out of a function was shown as an answer: {outs}", outs == {"blows": "an error came out", "fine": "None", "gives": "None"} and ended["code"] == 1 == seen["code"])

    # edits
    bench.write("src/new.py", "X = 1\n", new=True)
    hold("a new file is not an edit", repo.changed() == ["src/new.py"])
    bench.undo("src/new.py")
    hold("undoing a new file left it there", not (repo.draft / "src/new.py").exists() and repo.changed() == [])
    was = wb_core.plain_text(repo.draft / "notes.txt")[0]
    bench.write("notes.txt", was + "more\n")
    bench.write("notes.txt", was)
    hold("a file typed back to how it was still counts as edited", repo.changed() == [])
    (repo.draft / "left-by-a-test.txt").write_text("x", encoding="utf-8")
    bench.throw_away()
    hold("throwing edits away left what a test had dropped", not (repo.draft / "left-by-a-test.txt").exists())
    lane = repo.lane(1)
    (lane / "left-by-a-test.txt").write_text("x", encoding="utf-8")
    hold("a spare copy kept what the last test dropped in it", not (repo.lane(1) / "left-by-a-test.txt").exists())

    # a test that fails, and one that cannot make up its mind
    kept_temp, kept_env = tempfile.tempdir, {k: os.environ.get(k) for k in ("TMPDIR", "TEMP", "TMP")}
    tempfile.tempdir = str(tmp / "temp")
    os.environ.update(dict.fromkeys(kept_env, tempfile.tempdir))
    (tmp / "temp").mkdir()
    for text, kind in (("import tempfile\n\n\ndef selftest():\n    tempfile.mkdtemp()\n    return 1\n\n\nif __name__ == '__main__':\n    import sys\n    sys.exit(selftest() if '--selftest' in sys.argv else 0)\n", "failing"),
                       ("import os\n\n\ndef selftest():\n    seen = os.path.exists('mark')\n    os.remove('mark') if seen else open('mark', 'w').close()\n    return int(seen)\n\n\n"
                        "if __name__ == '__main__':\n    import sys\n    sys.exit(selftest() if '--selftest' in sys.argv else 0)\n", "flaky")):
        bench.write("src/new.py", text)
        wait(bench, bench.dig(1, "src/new.py"))
        hold(f"a {kind} test was not told as one", [f["kind"] for f in bench.findings()["rows"] if f["path"] == "src/new.py" and f["kind"] in ("failing", "flaky", "blind")] == [kind])
    hold("a dig left its tests' temporary files behind", not list((tmp / "temp").iterdir()))
    tempfile.tempdir = kept_temp
    for key, value in kept_env.items():
        os.environ.pop(key, None) if value is None else os.environ.update({key: value})
    bench.undo("src/new.py")
    bench.fresh()

    # a merge that clashes, and what an experiment refuses
    bench.write("notes.txt", "mine\n")
    branch = repo.keep("a clash")["branch"]
    (root / "notes.txt").write_text("theirs\n", encoding="utf-8", newline="\n")
    subprocess.run(["git", "-C", str(root), "commit", "-q", "-am", "theirs"], check=True)
    head = git(root, "rev-parse", "HEAD").strip()
    hold("a clash was not taken back whole", "as it was" in refused(repo.bring_in, branch) and git(root, "rev-parse", "HEAD").strip() == head and not git(root, "status", "--porcelain").strip())
    repo.open()
    part = bench.one("src/price.py")
    for plan, word in (({"vary": "dial", "dial": "FREE_OVER", "values": "1 2 3 4 5 6 7"}, "Seven numbers"), ({"vary": "dial", "dial": "FREE_OVER", "values": ""}, "at least one"), ({"vary": "stacks", "stacks": ["a"]}, "two to four"),
                       ({"vary": "edits"}, "no edits"), ({"vary": "dial", "dial": "FREE_OVER", "values": "1", "measure": "guess"}, "what to measure"),
                       ({"vary": "dial", "dial": "FREE_OVER", "values": "1", "measure": "command"}, "Type the command"), ({"vary": "dial", "dial": "FREE_OVER", "values": "1", "measure": "test", "number": "("}, "does not work")):
        hold(f"an experiment did not refuse: {word}", word in refused(wb_lab.experiment, repo, {part["path"]: part}, {"path": part["path"], **plan}, stop))
    same = [{"name": n, "passed": 5, "of": 5, "secs": wb_lab.spread([1.0] * 5), "number": wb_lab.spread([3.0] * 5)} for n in "ab"]
    hold("runs that all gave one number were not called the same", wb_lab.verdict(same, "number", True, "lower")[1] == "same")

    # the folders opened, newest first
    recent = wb_core.load(wb_core.DATA / "recent.json", [])
    hold("a repo that was opened is not remembered", recent[:1] == [str(root)] and bench.hello()["recent"][:1] == [str(root)])

    # taking the copies away: only when told twice, and never while it is open
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        hold("copies in use were taken away", "Close it first" in refused(workbench.forget, root, True) and repo.data.is_dir())
        bench.held.close()
        workbench.forget(root, False)
        hold("forget without a yes took something", (repo.draft / ".git").is_file() and "--yes" in said.getvalue())
        workbench.forget(root, True)
    hold("forget left the copies, or touched the project or a kept branch", not repo.data.exists() and "draft" not in git(root, "worktree", "list") and git(root, "rev-parse", "HEAD").strip() == head and branch in git(root, "branch"))

    # the long hunt with no page
    with contextlib.redirect_stdout(said):
        hold("a dig with no page failed", workbench.main(["dig", str(root / "src/hall"), "--minutes", "0.05"]) == 0 and workbench.main(["dig", str(tmp / "nowhere"), "--minutes", "0.05"]) == 1)
    hold("a folder inside a repo was not dug alone", set(wb_hunt.Book(repo).dug) == {"src/hall/bell.py", "src/hall/ring.py"})


def main() -> int:
    bad: list[str] = []

    def hold(what: str, ok) -> None:
        if not ok:
            bad.append(what)
    real, stop = wb_core.DATA, threading.Event()
    with tempfile.TemporaryDirectory(prefix="workbench-test-", ignore_cleanup_errors=True) as tmp:
        wb_core.DATA = Path(tmp).resolve() / "data" / "workbench"
        root = Path(tmp).resolve() / "my shop"               # a space in the name, as on many a PC
        root.mkdir()
        for name, text in {"src/price.py": PRICE, "src/bad.py": BAD, "src/till.py": '"""The till."""\nfrom price import order\n\nTOTAL = order(3)\n', "notes.txt": "x\n",
                           "src/hall/bell.py": BELL, "src/hall/ring.py": RING, "src/hall/bell_selftest.py": BELL_TEST}.items():
            wb_core.write_text(root / name, text, "\r\n" if name.endswith("till.py") else "\n")
        who = ["-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "core.autocrlf=false"]
        subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
        for key, value in (("user.name", "t"), ("user.email", "t@example.invalid"), ("core.autocrlf", "false")):
            subprocess.run(["git", "-C", str(root), "config", key, value], check=True)
        subprocess.run(["git", "-C", str(root), *who, "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(root), *who, "commit", "-q", "-m", "fix the shop"], check=True)
        first = git(root, "rev-parse", "HEAD").strip()

        # the wall
        os.environ["ANTHROPIC_API_KEY"] = "x"
        try:
            repo = Repo(root)
            env = repo.env(root)
        finally:
            os.environ.pop("ANTHROPIC_API_KEY")
        said = run("claude -p hello", root, env, 20)
        hold("claude could be run from the workbench", said["code"] == 1 and wb_core.NO_CLAUDE in said["err"])
        hold("a key reached a program", "ANTHROPIC_API_KEY" not in env and env["HOME"] != str(Path.home()))
        slow = run([repo.python(), "-c", "import time; time.sleep(30)"], root, env, 0.5)
        hold("a program past its time was not ended", slow["late"] and slow["secs"] < 15)

        # opening and reading
        bench = workbench.Bench(root)
        opened = wait(bench, bench.open(str(root)))
        hold(f"open: {opened['error']}", opened["done"] and not opened["error"])
        repo, parts = bench.repo, bench.parts
        hold("a second workbench could open the same repo", wb_core.only_one(repo.data) is None)
        hold("till.py was not seen to use price.py", ["src/price.py", "imports"] in parts["src/till.py"]["uses"] and parts["src/price.py"]["used_by"])
        hold("price.py's words, test or fixes were misread", parts["src/price.py"]["does"] == "What an order costs" and parts["src/price.py"]["test"] == "its own selftest" and parts["src/price.py"]["fixes"] == 1)
        for path in ("../outside.txt", ".git/config", "src/../../x"):
            hold(f"{path} could be written", refused(repo.write, path, "x"))

        # the quick look
        wait(bench, bench.quick())
        got = {(f["kind"], f["line"]) for f in bench.findings()["rows"] if f["path"] == "src/bad.py"}
        lines = BAD.split("\n")
        for kind, code in (("bug", "def twice():"), ("bug", "def pile(thing"), ("unused", "def nobody_calls"), ("bug", '"a": 1, "a": 2'), ("bug", 'print("never")'), ("hides", "except Exception:"),
                           ("bug", "assert (x"), ("bug", 'x is "yes"'), ("windows", 'open("notes.txt")')):
            at = max(i for i, row in enumerate(lines, 1) if code in row)
            hold(f"the quick look missed {code!r}", (kind, at) in got)
        hold("the quick look blamed good code", not [f for f in bench.findings()["rows"] if f["path"] == "src/price.py"])

        # the dig, a blind spot, and closing it
        done = wait(bench, bench.dig(1, "src/price.py"))
        hold(f"dig: {done['error']}", not done["error"] and done["result"]["tried"] > 5 and done["result"]["caught"] > 3)
        blind = [f for f in bench.findings()["rows"] if f["kind"] == "blind"]
        edge = next((f for f in blind if f["was"] == ">" and "total > 20" in f["code"]), None)
        hold("the dig missed that nothing tests the edge of the discount", edge)
        two = "def f(a, b):\n    return 1 if a else 2 if b else 3\n\n\ndef g(a, b):\n    return 1 if a else 2 if b else 3\n"
        spots = [s for s in wb_hunt.sites(two) if s[2:] == ("cond", "True")]
        hold("two blind spots on one line, or on two lines that read the same, were taken for one",
             len(spots) == 4 == len({wb_hunt.finding("blind", "x.py", 2, "", two.split("\n")[1], now="True", nth=1 + (s[0] > two.index("def g")), turn=wb_hunt.places_before(two, spots, s))["id"] for s in spots}))
        hold("the dig blamed the test itself", not [f for f in blind if "score" in f["code"]])
        hold("a planted bug was left behind", all(wb_core.plain_text(p / "src/price.py")[0] == PRICE for p in (repo.draft, repo.data / "lanes/1")))
        if edge:
            hold("a blind spot closed by itself", not wait(bench, bench.again(edge["id"]))["result"]["closed"])
            bench.write("src/price.py", PRICE.replace("and order(10) == 15", 'and order(10) == 15 and discount(20, "TEN") == 20'))
            hold("a blind spot stayed open after its check was written", wait(bench, bench.again(edge["id"]))["result"]["closed"])
        hold("the test did not pass", wait(bench, bench.test("src/price.py"))["result"]["ok"])

        # a selftest in a file of its own, a folder dug whole, and the workbench told what its own tests missed
        hold("a selftest in a file of its own was not found", {n: parts[f"src/hall/{n}.py"]["test"] for n in ("bell", "ring")} == dict.fromkeys(("bell", "ring"), "the selftest of bell.py")
             and parts["src/hall/bell_selftest.py"]["is_test"])
        done = wait(bench, bench.dig(2, "src/hall"))
        hall = {p: d for p, d in bench.book.dug.items() if p.startswith("src/hall/")}
        hold(f"a folder was not dug to its end: {done['error']} {hall}", len(hall) >= 1 and hall["src/hall/ring.py"]["next"] == hall["src/hall/ring.py"]["of"])
        missed = [f for f in bench.findings()["rows"] if f["path"] == "src/hall/ring.py" and f["kind"] == "blind"]
        hold("the untested half of ring.py was not found", any("n * 2" in f["code"] for f in missed))
        once = (hall["src/hall/ring.py"]["tried"], hall["src/hall/ring.py"]["caught"])
        wait(bench, bench.dig(2, "src/hall"))
        again = bench.book.dug["src/hall/ring.py"]
        hold(f"a part dug to its end and dug again counted its bugs twice: {once} {again}", (again["tried"], again["caught"]) == once)
        bench.write("src/hall/bell_selftest.py", BELL_TEST.replace("ring.loud(5) and", "ring.loud(5) and ring.twice(4) == 8 and"))
        wait(bench, bench.dig(2, "src/hall"))
        hold("a second time over did not notice what the test now catches", not [f for f in bench.findings()["rows"] if "n * 2" in f["code"]] and bench.book.dug["src/hall/ring.py"]["caught"] > once[1])
        bench.undo("src/hall/bell_selftest.py")
        bench.book.found, bench.book.dug = {}, {}
        wait(bench, bench.dig(2, "src/hall"))
        was_own = wb_itself.OWN, wb_itself.RECORD, wb_itself.GHM
        wb_itself.OWN, wb_itself.RECORD, wb_itself.GHM = "src/hall", Path(tmp) / "missed.json", root
        try:
            first_said = missed[0]["id"]
            bench.book.mark(first_said, "not a problem")
            wb_itself.write(bench.book)
            here, bench.book.found, bench.book.dug, bench.book.said = bench.itself(), {}, {}, {}
            away = bench.itself()
            ids = {f["id"] for f in missed[1:]}
            hold("the front page does not tell what the workbench's own tests missed", here["here"] and not away["here"] and ids == {f["id"] for f in here["rows"]} == {f["id"] for f in away["rows"]}
                 and here["tried"] == away["tried"] == hall["src/hall/ring.py"]["tried"] + hall.get("src/hall/bell.py", {"tried": 0})["tried"])
            wb_itself.take_in(bench.book, repo)
            hold("the record was not taken into the notebook, or what was set aside came back", {f["id"] for f in bench.itself()["rows"]} == ids and bench.book.said == {first_said: "not a problem"})
            (root / "src/hall/ring.py").write_text(RING.replace("n * 2", "n + n"), encoding="utf-8", newline="\n")
            bench.book.found, bench.book.dug = {}, {}
            hold("a missed bug outlived the line it was about", not [f for f in bench.itself()["rows"] if "n * 2" in f["code"]] and bench.itself()["rows"])
        finally:
            subprocess.run(["git", "-C", str(root), "checkout", "-q", "--", "src/hall/ring.py"], check=True)
            wb_itself.OWN, wb_itself.RECORD, wb_itself.GHM = was_own

        # seeing it work
        seen = wait(bench, bench.watch("src/price.py"))
        calls = {c["name"]: c for c in (seen["result"] or {}).get("calls", [])}
        hold(f"watching showed nothing: {seen['error']}", calls.get("discount", {}).get("calls", [{}])[0].get("in") == [["total", "100"], ["code", "'TEN'"]] and calls["discount"]["calls"][0]["out"] == "90.0")
        hold("a line got the wrong answer", (wait(bench, bench.line("src/price.py", 'order(30, "TEN")'))["result"]["answer"] or {}).get("value") == "32.0")

        # experiments
        plan = {"path": "src/price.py", "vary": "dial", "dial": "FREE_OVER", "values": "500", "measure": "test", "times": 2, "guess": "50 (now)"}
        told = wait(bench, bench.experiment(plan))
        hold(f"a dial that breaks the test did not lose: {told['error']}", told["result"] and told["result"]["winner"] == "50 (now)" and told["result"]["guess"]["right"])
        bench.write("src/price.py", wb_core.plain_text(repo.draft / "src/price.py")[0].replace("score: 7", "score: 9"))
        told = wait(bench, bench.experiment({"path": "src/price.py", "vary": "edits", "measure": "command", "command": "python src/price.py --selftest" if os.name == "nt" else f'"{repo.python()}" src/price.py --selftest',
                                             "number": r"score: (\d+)", "better": "higher", "times": 5}))
        hold(f"my edits against before: {told['error'] or told['result']['says']}", told["result"] and told["result"]["winner"] == "Your version" and [a["number"]["mid"] for a in told["result"]["arms"]] == [7, 9])
        hold("two numbers on one line were misread", wb_lab.turned(PRICE, "WAIT", "0.25").split("\n")[2] == "SIZE, WAIT = 3, 0.25" and refused(wb_lab.turned, PRICE, "SIZE", "__import__('os')"))
        arm = lambda name, *secs, ok=True: {"name": name, "passed": len(secs) if ok else 0, "of": len(secs), "secs": wb_lab.spread(list(secs)), "number": None}      # noqa: E731
        for arms, want in (([arm("a", 1, 1, 1, 1, 1), arm("b", 2, 2, 2, 2, 2)], "a"), ([arm("a", 1, 1, 1, 1, 3), arm("b", 2, 2, 2, 2, 2)], "same"), ([arm("a", 1, 1), arm("b", 2, 2)], None),
                           ([arm("a", 1, 1, 1, 1, 1, ok=False), arm("b", 2, 2, 2, 2, 2)], "b")):
            hold(f"the verdict should be {want}", wb_lab.verdict(arms, "secs", False, "lower")[1] == want)

        # GHM's own hooks, asked in a practice project
        shop = wb_lab.Practice(repo, GHM, [("guards/secrets/secrets.write", [])], stop)
        try:
            word = {m["says"]: shop.play(m, i, stop) for i, m in enumerate(wb_moments.practice()) if m["says"] in ("Save a cloud key in code", "Write ordinary code")}
            hold(f"secrets.write did not answer as it should: {word} {shop.absent}", word["Save a cloud key in code"]["word"] == "stop" and word["Save a cloud key in code"]["by"] == "secrets.write" and word["Write ordinary code"]["word"] == "go")
        finally:
            shop.close()
        past = Path(tmp) / "projects" / "p"
        past.mkdir(parents=True)
        (past / "s.jsonl").write_text("\n".join(json.dumps(r) for r in [
            {"type": "user", "message": {"role": "user", "content": "mend the till"}},
            {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "ls"}}]}},
            {"type": "user", "toolUseResult": {"stdout": "a"}, "message": {"content": [{"type": "tool_result", "tool_use_id": "t1"}]}}]) + "\nnot json\n", encoding="utf-8")
        hold("past moments were misread", [m["event"] for m in wb_moments.past(9, past.parent)] == ["UserPromptSubmit", "PreToolUse", "PostToolUse"])

        # keeping it
        hold("the person's own checkout was touched", git(root, "rev-parse", "HEAD").strip() == first and not git(root, "status", "--porcelain").strip())
        bench.write("src/till.py", wb_core.plain_text(repo.draft / "src/till.py")[0] + "MORE = 1\n")
        hold("nothing to say was let through", refused(repo.keep, "  "))
        kept = wait(bench, bench.keep("Test the edge of the discount"))
        hold(f"keep: {kept['error']}", kept["result"] and kept["result"]["files"] == ["src/price.py", "src/till.py"])
        hold("keep changed the person's own files", git(root, "rev-parse", "HEAD").strip() == first and not repo.changed())
        if kept["result"]:
            (root / "notes.txt").write_text("unsaved work\n", encoding="utf-8")
            hold("a merge onto uncommitted files was let through", refused(repo.bring_in, kept["result"]["branch"]))
            subprocess.run(["git", "-C", str(root), "checkout", "-q", "--", "notes.txt"], check=True)
            hold("a branch not kept here was let in", refused(repo.bring_in, "main"))
            repo.bring_in(kept["result"]["branch"])
            hold("the kept change did not arrive, or its line ends changed", b"MORE = 1\r\n" in (root / "src/till.py").read_bytes() and b"\n" in (root / "src/price.py").read_bytes())
            hold("a brought in change cannot be taken back", repo.kept()[0]["back"])
            repo.take_back(kept["result"]["branch"])
            hold("taking it back left something", git(root, "rev-parse", "HEAD").strip() == first and not git(root, "status", "--porcelain").strip() and refused(repo.take_back, kept["result"]["branch"]))
            bench.write("src/till.py", repo.before("src/till.py", kept["result"]["branch"], root))
            bench.write("src/price.py", repo.before("src/price.py", kept["result"]["branch"], root))
            repo.bring_in(kept["result"]["branch"])
            hold("edits already in the project still count as edits", repo.open()["changed"] == [])
        repo.open()
        was_env = {k: os.environ.get(k) for k in ("GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM")}
        os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull)         # a PC where git was never told a name
        try:
            for key in ("user.name", "user.email"):
                git(root, "config", "--unset", key)
            bench.write("notes.txt", "y\n")
            hold("Keep without a name did not ask for one", "who you are" in refused(repo.keep, "a note") and repo.changed() == ["notes.txt"])
            hold("a wrong email was taken", refused(repo.sign_as, "Sam", "sam"))
            repo.sign_as("Sam", "sam@example.invalid")
            hold("Keep failed once git had a name", repo.keep("a note")["files"] == ["notes.txt"])
        finally:
            for key, value in was_env.items():
                os.environ.pop(key, None) if value is None else os.environ.update({key: value})
        bench.write("src/price.py", "broken(")
        bench.throw_away()
        hold("a thrown away edit is still there", not repo.changed())

        # the door
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), workbench.door(bench, "the-key"))
        threading.Thread(target=server.serve_forever, daemon=True).start()

        def knock(way: str, path: str, **headers) -> int:
            link = http.client.HTTPConnection("127.0.0.1", server.server_address[1], timeout=20)
            try:
                link.request(way, path, b"{}" if way == "POST" else None, headers)
                return link.getresponse().status
            finally:
                link.close()
        for what, status, want in (("the page", knock("GET", "/"), 200), ("a file above the page", knock("GET", "/../workbench.py"), 404), ("no key", knock("POST", "/api/hello"), 401),
                                   ("the key", knock("POST", "/api/hello", **{"X-Workbench": "the-key"}), 200), ("another site's name", knock("POST", "/api/hello", Host="evil.example", **{"X-Workbench": "the-key"}), 401),
                                   ("a call that is not one", knock("POST", "/api/need", **{"X-Workbench": "the-key"}), 404)):
            hold(f"the door answered {status} to {what}, not {want}", status == want)
        for name in ("%2e%2e/workbench.py", "..\\workbench.py", "nothing.js", "style.py"):
            hold(f"the door gave {name}", knock("GET", "/" + name) == 404)
        for what, status, want in (("a call given wrong", knock("POST", "/api/part", **{"X-Workbench": "the-key"}), 400), ("a body past its size", knock("POST", "/api/hello", **{"X-Workbench": "the-key", "Content-Length": "9000000"}), 413)):
            hold(f"the door answered {status} to {what}, not {want}", status == want)
        server.shutdown()
        server.server_close()
        missed_before(bench, root, Path(tmp).resolve(), hold)
        bench.held.close()
    wb_core.DATA = real
    for problem in bad:
        print("FAIL", problem)
    print("WORKBENCH", "FAILED" if bad else "OK")
    return 1 if bad else 0
