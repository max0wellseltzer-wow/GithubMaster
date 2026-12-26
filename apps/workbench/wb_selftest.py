"""The workbench proved on a small throwaway repo, by doing what a person does: open, hunt, dig, edit, check again, watch, compare,
keep, bring in. Run: python apps/workbench/workbench.py --selftest"""
from __future__ import annotations

import http.client
import http.server
import json
import os
import subprocess
import tempfile
import threading
from pathlib import Path

import wb_core
import wb_hunt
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
        for name, text in {"src/price.py": PRICE, "src/bad.py": BAD, "src/till.py": '"""The till."""\nfrom price import order\n\nTOTAL = order(3)\n', "notes.txt": "x\n"}.items():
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
        hold("the dig blamed the test itself", not [f for f in blind if "score" in f["code"]])
        hold("a planted bug was left behind", all(wb_core.plain_text(p / "src/price.py")[0] == PRICE for p in (repo.draft, repo.data / "lanes/1")))
        if edge:
            hold("a blind spot closed by itself", not wait(bench, bench.again(edge["id"]))["result"]["closed"])
            bench.write("src/price.py", PRICE.replace("and order(10) == 15", 'and order(10) == 15 and discount(20, "TEN") == 20'))
            hold("a blind spot stayed open after its check was written", wait(bench, bench.again(edge["id"]))["result"]["closed"])
        hold("the test did not pass", wait(bench, bench.test("src/price.py"))["result"]["ok"])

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
        server.shutdown()
        server.server_close()
        bench.held.close()
    wb_core.DATA = real
    for problem in bad:
        print("FAIL", problem)
    print("WORKBENCH", "FAILED" if bad else "OK")
    return 1 if bad else 0
