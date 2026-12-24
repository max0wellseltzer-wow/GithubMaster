"""true-tests' engine: do the tests notice when the code is wrong? Small bugs are planted one at a time in a copy.

    measure   --set target=<file.py> --set test="<command>": the suite is green three times running (else it is flaky and
              nothing below means anything), then `n` planted bugs (mutantsGHM's sites, `seed`; n=0: every one there is when
              the suite takes under two seconds, at most 120, else 24), and which the suite missed.
              SURVIVORS.json; the target is frozen, so a survivor is killed by a test and never by editing the code
    retest    all the same bugs again: at least `floor` of the survivors are now caught, or named in EQUIVALENT.json
              {"id": why the bug changes nothing anyone can see} (half of them at most, or the only one); no bug that was caught
              gets by now; the suite is steady, and no test breaks under a change that does not matter (a comment, a blank
              line, and brittle-test-audit's where the suite is one Python file)
"""

from __future__ import annotations

import ast
import random
import re
import shlex
import sys
from concurrent.futures import ThreadPoolExecutor

from workkit import GHM, SKILLS, Bench, Job, broken, copy_of, done, main, reason, sh, tail

sys.path[:0] = [str(GHM / "workshop" / "bench"), str(SKILLS / "brittle-test-audit")]
import brittle_audit  # noqa: E402
import mutantsGHM  # noqa: E402

JOBS = 4


def steady(job: Job, test: str) -> float:
    """The suite's seconds, once it has been green three times running."""
    took = 0.0
    for turn in range(3):
        code, said, secs = job.sh(test)
        took = max(took, secs)
        if code:
            done("fail" if turn else "refused", tail(said), f"run {turn + 1} of 3 is red" + (": the suite is flaky" if turn else ""))
    return took


def plants(text: str, count: int, seed: int) -> list[dict]:
    """The bugs to plant: one edit each, the file still parses, no two on one spot."""
    pool, chosen = mutantsGHM.sites_of(text), []
    for start, end, kind, new in random.Random(seed).sample(pool, len(pool)):
        broken_text = text[:start] + new + text[end:]
        try:
            ast.parse(broken_text)
        except SyntaxError:
            continue
        line = text.count("\n", 0, start) + 1
        was = text.split("\n")[line - 1].strip()[:110]
        chosen.append({"id": f"{line}:{kind}:{start}:{new.strip()[:12] or 'gone'}", "line": line, "kind": kind, "start": start, "end": end, "new": new,
                       "was": was, "now": broken_text.split("\n")[line - 1].strip()[:110]})
        if len(chosen) >= count:
            break
    return chosen


def missed(job: Job, target: str, test: str, bugs: list[dict], limit: float) -> list[dict]:
    """The bugs the suite stays green on, each tried alone; JOBS copies of the repo share the work."""
    text = (job.repo / target).read_bytes().decode("utf-8")

    def lane(mine: list[dict]) -> list[dict]:
        alive = []
        with copy_of(job.repo) as top:
            for bug in mine:
                (top / target).write_bytes((text[:bug["start"]] + bug["new"] + text[bug["end"]:]).encode("utf-8"))
                if sh(test, top, limit)[0] == 0:
                    alive.append(bug)
        return alive

    with ThreadPoolExecutor(JOBS) as pool:
        lanes = list(pool.map(lane, [bugs[i::JOBS] for i in range(JOBS)]))
    return sorted((bug for alive in lanes for bug in alive), key=lambda bug: bug["start"])


def measure(job: Job) -> None:
    target, test = job.var("target"), job.var("test")
    if not (job.repo / target).is_file() or not target.endswith(".py"):
        broken(f"{target} is not a Python file here")
    if target in shlex.split(test):
        broken(f"the tests are inside {target} itself, and it is locked while they are judged: put the new cases in a file beside it "
               f"(say test_{target.rsplit('/', 1)[-1]}) and start again with --set test=\"python {target} --selftest && python <that file>\"") if "&&" not in test else None
    secs = steady(job, test)
    text = (job.repo / target).read_bytes().decode("utf-8")        # as missed() reads it: with \r\n made \n every plant lands beside its place
    there = len(mutantsGHM.sites_of(text))
    bugs = plants(text, job.var("n", 0) or (120 if secs < 2 else 24), job.var("seed", 1))
    alive = missed(job, target, test, bugs, max(10.0, 4 * secs + 2))
    job.freeze([target])
    job.save("SURVIVORS.json", {"tried": len(bugs), "possible": there, "secs": secs, "survivors": alive, "bugs": bugs})
    of = "" if len(bugs) >= there else f" (a sample: {there} such bugs are possible here)"
    lines = [f"{b['id']}  line {b['line']}: `{b['was']}` became `{b['now']}` and no test noticed" for b in alive]
    if not alive:
        done("clean", f"{len(bugs)} planted bugs, all caught{of}")
    done("missed", *lines, f"{len(bugs)} planted bugs, {len(bugs) - len(alive)} caught, {len(alive)} missed{of}")


def retest(job: Job) -> None:
    target, test, before = job.var("target"), job.var("test"), job.load("SURVIVORS.json")
    secs = steady(job, test)
    old, was = before["survivors"], {b["id"] for b in before["survivors"]}
    again = missed(job, target, test, before["bugs"], max(10.0, 4 * secs + 2))
    alive, lost = [b for b in again if b["id"] in was], [b for b in again if b["id"] not in was]
    excused = job.load("EQUIVALENT.json") if (job.dir / "EQUIVALENT.json").is_file() else {}
    same = [b for b in alive if reason(excused.get(b["id"]))][:max(1, len(old) // 2)]
    left, killed = [b for b in alive if b not in same], len(old) - len(alive)
    need = job.var("floor", 0.7) * (len(old) - len(same))
    lines = [f"caught before, missed now  {b['id']}  `{b['was']}` -> `{b['now']}`" for b in lost]
    lines += [f"still missed  {b['id']}  `{b['was']}` -> `{b['now']}`" for b in left]
    score = f"caught {before['tried'] - len(old)} of {before['tried']} before, {before['tried'] - len(again)} now; {len(same)} called equivalent"
    words, shaky = [w for w in shlex.split(test) if w not in ("-B", "-S", "-I")], harmless(job, target, test)
    if words[0] in ("python", "python3") and words[1].endswith(".py") and killed >= need:
        with copy_of(job.repo) as top:
            report = brittle_audit.audit(str(top / target), str(top / words[1]), words[2:], cwd=str(top))
        shaky += [str(x) for x in report["brittle"]]
    if killed < need or shaky or lost:
        done("fail", *lines, *[f"brittle: {x}" for x in shaky[:6]], f"{score}; killed {killed}, {need:.1f} needed; {len(shaky)} brittle, {len(lost)} lost")
    more = before["possible"] - before["tried"]
    done("pass", *lines, f"{score}" + f" (a sample of {before['possible']} possible)" * (more > 0) + "; green three times running, and still green when a comment or a blank line is added to the code" + unrun(job, test))


def unrun(job: Job, test: str) -> str:
    """Said when nothing here runs the test file by itself: a score nobody checks again protects nothing."""
    names = sorted({w.rsplit("/", 1)[-1] for w in re.findall(r"[\w./-]+\.(?:py|js|ts|sh)\b", test)} - {job.var("target").rsplit("/", 1)[-1]})
    said = [p for g in (".github/workflows/*", ".githooks/*", ".husky/*", "config/checks.txt", ".pre-commit-config.yaml", "Makefile", "package.json", "pyproject.toml", "tox.ini", job.var("target")) for p in job.repo.glob(g) if p.is_file()]
    text = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in said)
    lone = [n for n in names if n not in text] if not re.search(r"\bpytest\b|unittest discover|\bjest\b|\bvitest\b", text) else []
    return f". Nothing here runs {', '.join(lone)} by itself: put it in the repo's gate, or call it from the module's own selftest" * bool(lone)


def harmless(job: Job, target: str, test: str) -> list[str]:
    """What the suite says when the code is changed in a way nobody can see: it should say nothing."""
    text, red = (job.repo / target).read_bytes().decode("utf-8"), []
    for what, now in (("a comment at the end", text.rstrip("\n") + "\n# a word more\n"), ("a blank line at the end", text + "\n")):
        with copy_of(job.repo) as top:
            (top / target).write_bytes(now.encode("utf-8"))
            code, said, _ = sh(test, top, 300)
        red += [f"the suite goes red over {what}: {tail(said, 1)[:120]}"] * bool(code)
    return red


CODE = "def grade(n):\n    if n >= 90:\n        return 'A'\n    if n > 50:\n        return 'B'\n    return 'C'\n"
WEAK = "import mod\n\ndef test_a():\n    assert mod.grade(95) == 'A'\n\nfor n, f in list(globals().items()):\n    if n.startswith('test_'):\n        f(); print('PASS', n)\n"


def selftest() -> int:
    b = Bench("true_tests", {"mod.py": CODE, "test_mod.py": WEAK}, {"target": "mod.py", "test": "python test_mod.py", "n": "40"})
    said = b.expect("tests that look at one grade", measure, "missed", "planted bugs")
    b.check("the boundary bug was not among the missed", "n > 90" in said or "n >= 50" in said)
    b.expect("no new test", retest, "fail", "still missed")
    more = WEAK.replace("\n\nfor n", "\n\ndef test_b():\n    assert [mod.grade(n) for n in (91, 90, 89, 51, 50, 0)] == ['A', 'A', 'B', 'B', 'C', 'C']\n\nfor n")
    b.write({"test_mod.py": more})
    b.expect("a test on every boundary", retest, "pass", "by itself: put it in the repo's gate")
    b.write({"test_mod.py": more.replace("import mod\n", "import mod\nimport hashlib\nassert hashlib.sha256(open('mod.py', 'rb').read()).hexdigest() == '" + __import__("hashlib").sha256(CODE.encode()).hexdigest() + "'\n", 1)})
    b.expect("a test that pins the file's hash", retest, "fail", "goes red over a comment")
    b.write({"test_mod.py": "import mod\nassert [mod.grade(n) for n in (89, 51, 50)] == ['B', 'B', 'C']\n"})
    b.expect("new tests in place of the old", retest, "fail", "caught before, missed now")
    b.write({"test_mod.py": more.replace("\n\nfor n", "\n\ndef test_c():\n    assert mod.grade.__code__.co_firstlineno == 1\n\nfor n")})
    b.expect("a test that pins a line number", retest, "fail", "brittle")
    b.job.save("EQUIVALENT.json", {s["id"]: "looks the same to me" for s in b.job.load("SURVIVORS.json")["survivors"]})
    b.write({"test_mod.py": WEAK})
    b.expect("every survivor called equivalent", retest, "fail")
    b.check("the target was not frozen", "mod.py" in b.job.load("frozen.json"))
    b.write({"test_mod.py": "assert 0\n"})
    b.expect("a red suite to begin with", measure, "refused", "run 1 of 3")
    return b.end()


if __name__ == "__main__":
    main({"measure": measure, "retest": retest}, selftest)
