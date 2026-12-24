"""fast-proof's engine: a command is faster only when the clock says so past the noise, and it still says the same.

    clock    --set command="...": what it prints must be the same every time (numbers that name time or a temp folder are
             masked only when they do differ from run to run), and so must its exit code (--set code=1 when 1 is its normal one);
             the time of `n` runs, and where the time goes when it is a Python script (profile-first's hot.py)
    race     the code as commit `base` had it against the code now, run turn by turn on the same machine: `faster` when
             the output, the exit code and the files it writes are the same, the median gain is at least `gain` percent, and shuffling which run was which gives a
             gap that big less than once in twenty. --set also="<command>": the same code on another input, which must
             answer the same too: a faster answer that was only remembered does not
"""

from __future__ import annotations

import itertools
import random
import re
import shlex
from statistics import median

from workkit import SKILLS, Bench, Job, broken, copy_of, done, flow, git, main, sh, tail

TESTY = re.compile(r"--selftest|\b(?:pytest|unittest|jest|vitest)\b|\btest\b|\btest_|_test\b|cargo test|go test")
MASK = re.compile(r"\b\d+(?:\.\d+)?\s?(?:ms|s|sec|seconds|us|µs)\b|\d\d:\d\d:\d\d|/tmp/\S+|works-\w+")


def said(text: str, extra: str, times: bool = True) -> str:
    text = MASK.sub("#", text) if times else text
    return re.sub(extra, "#", text) if extra else text


def clock(job: Job) -> None:
    command, extra, times, raw = job.var("command"), job.vars.get("mask", ""), [], []
    if job.var("n", 7) < 4:
        broken("--set n=4 or more: with fewer runs no gain, however big, is past luck")
    base = job.var("base", "HEAD")                 # the code that is clocked is the code to beat: a commit made on the way must not move it
    base = git(job.repo, "stash", "create").strip() * (base == "HEAD") or git(job.repo, "rev-parse", "--verify", "-q", f"{base}^{{commit}}").strip()
    if not base:
        broken("the race needs the old code: this repo has no commit yet. Commit once, then `flow.py next --again`")
    for _ in range(job.var("n", 7)):
        code, text, secs = job.sh(command)
        if code not in (0, int(job.var("code", 0))):
            broken(f"`{command}` exits {code}: {tail(text)}. If that is its normal end: `flow.py next --again --set code={code}`")
        times.append(secs)
        raw.append(text)
    timed = len({said(t, extra, False) for t in raw}) > 1          # it prints its own time: only then are such numbers masked
    seen = {said(t, extra, timed) for t in raw}
    if len(seen) > 1:
        a, b = sorted(seen)[:2]
        odd = next((f"{x!r} / {y!r}" for x, y in itertools.zip_longest(a.splitlines(), b.splitlines()) if x != y), "")
        broken(f"it does not print the same twice, so a faster one could be a wrong one: --set mask=<regex>. First: {odd[:200]}")
    words, profile = shlex.split(command), ""
    if words[0] in ("python", "python3") and (at := next((i for i, w in enumerate(words) if i and not w.startswith("-")), 0)) and words[at].endswith(".py"):
        script = words[at:]
        profile = job.sh(f'python -B "{(SKILLS / "profile-first" / "hot.py").as_posix()}" -n 12 -- {shlex.join(script)}')[1]
    told = re.search(r"^hot:", profile, re.M)
    job.save("CLOCK.json", {"command": command, "times": times, "said": seen.pop(), "timed": timed, "code": code, "base": base})
    job.save("PROFILE.txt", profile if told else "NO PROFILE: this is no Python script, or it ends or works in a way cProfile cannot see (os._exit, child processes).\n"
             "Find the slow place by hand: time its parts, or the programs it starts.\n")
    done("done", tail(profile, 14) if told else "no profile: see PROFILE.txt for what to do", f"median {median(times):.3f} s of {len(times)} runs ({min(times):.3f} to {max(times):.3f})")


def chance(old: list[float], new: list[float], rounds: int = 4000) -> float:
    """How often dealing the same times out at random gives a gap in medians this big."""
    gap, both, rng = median(old) - median(new), old + new, random.Random(1)
    hits = 0
    for _ in range(rounds):
        rng.shuffle(both)
        hits += median(both[:len(old)]) - median(both[len(old):]) >= gap
    return (hits + 1) / (rounds + 1)


def written(top) -> dict:
    """{file: hash} of everything in a copy that is not as its commit has it."""
    names = [x[3:] for x in git(top, "status", "--porcelain", "-uall").splitlines()]
    return {n: flow.sha((top / n).read_bytes()) if (top / n).is_file() else "gone" for n in names}


def race(job: Job) -> None:
    was, extra, n = job.load("CLOCK.json"), job.vars.get("mask", ""), job.var("n", 7)
    base = was.get("base") or job.var("base", "HEAD")
    old, new, files = [], [], {}
    with copy_of(job.repo, base) as then, copy_of(job.repo) as now:
        before = {then: written(then)}
        code, text, _ = sh(was["command"], then)
        if said(text, extra, was["timed"]) != was["said"] or code != was["code"]:
            broken(f"the old code does not say in a clean copy what it said here when it was clocked (a file git ignores, like node_modules or .env, is not in the copy): {tail(text, 2)[:200]}")
        for name in {k for k, v in written(then).items() if before[then].get(k) != v}:       # what it left here when it was clocked is not the new code's work
            if not git(job.repo, "ls-files", "--", name).strip():
                (now / name).unlink(missing_ok=True)
        before[now] = written(now)
        for turn in range(n + 1):                              # the first pair warms the disk and is not counted
            for top, times in ((then, old), (now, new)) if turn % 2 else ((now, new), (then, old)):
                code, text, secs = sh(was["command"], top)
                if said(text, extra, was["timed"]) != was["said"] or code != was["code"]:
                    if top is then:
                        broken(f"the code as {base[:8]} had it does not say in a clean copy what it said here when it was clocked: {tail(text, 2)[:200]}")
                    done("slower", tail(text, 3), f"it says something else now (exit {code}): a different answer is not a faster one")
                left = {k: v for k, v in written(top).items() if before[top].get(k) != v}
                files.setdefault(top, []).append(left)
                if turn:
                    times.append(secs)
        if job.vars.get("also"):                              # an answer kept in a file is quick, and wrong as soon as the input is another
            (a, one, _), (b, two, _) = (sh(job.vars["also"], top) for top in (then, now))
            if a != b or said(one, extra) != said(two, extra):
                done("slower", tail(one, 2), tail(two, 2), f"`{job.vars['also']}` answers something else than the old code does: it is quick because it no longer looks")
        steady = {k: v for k, v in files[then][-1].items() if files[then][-2].get(k) == v}        # a file that holds the time differs anyway
        for turn in files[now]:
            lacks = [k for k in files[then][-1] if k not in turn] + [k for k, v in steady.items() if k in turn and turn[k] != v and k not in before[now]]
            if lacks:
                done("slower", *lacks[:5], "it no longer writes these files, or writes something else in them: a different result is not a faster one")
    gain, luck = 100 * (1 - median(new) / median(old)), chance(old, new)
    line = f"{median(old):.3f} s to {median(new):.3f} s, {gain:.0f}% less, {n} runs each, turn by turn; by luck {luck:.4f}"
    line += "; another input was asked too, and answered the same" if job.vars.get("also") else "; only this one input was compared (--set also=\"<command>\" tries another)"
    if TESTY.search(was["command"]):               # a test gutted to `print("ok")` is quick and says the same
        line += "; it is a test, and the same words do not show that it still tests: `true-tests` before and after does"
    done("faster" if gain >= job.var("gain", 10) and luck < 0.05 else "slower", line)


def selftest() -> int:
    slow = "import time\ntime.sleep(0.12)\nprint('answer 42')\nprint('took 0.12 s')\n"
    b = Bench("fast_proof", {"job.py": slow}, {"command": "python job.py", "n": "5"})
    b.expect("a steady command", clock, "done", "median")
    b.expect("no change", race, "slower", "less")
    b.write({"job.py": slow.replace("0.12)", "0.01)")})
    b.expect("a real gain, its own timing line aside", race, "faster")
    b.write({"job.py": slow.replace("0.12)", "0.0)").replace("42", "41")})
    b.expect("fast and wrong", race, "slower", "something else")
    b.write({"job.py": slow.replace("0.12)", "0.0)") + "raise SystemExit(1)\n"})
    b.expect("fast because it crashes at the end", race, "slower", "exit 1")
    b.write({"job.py": slow})
    b.expect("clocked", clock, "done")
    b.write({"job.py": slow.replace("0.12)", "0.01)")})
    b.commit("the faster code, committed before the race")
    b.expect("a gain that was committed on the way", race, "faster")
    b.write({"job.py": slow})
    b.commit("slow again")
    saves = slow + "open('out.txt', 'w').write('42')\n"
    b.write({"job.py": saves})
    b.commit("it saves")
    b.expect("a command that writes a file", clock, "done")
    b.write({"job.py": slow.replace("0.12)", "0.0)")})
    b.expect("fast because it saves nothing", race, "slower", "out.txt")
    b.write({"job.py": saves.replace("0.12)", "0.0)")})
    b.expect("fast, and the file is written", race, "faster")
    limit = "import time\ntime.sleep(0.1)\nprint('the limit is 30 s')\n"
    b.write({"job.py": limit})
    b.commit("limit")
    b.expect("an answer that names a time", clock, "done")
    b.write({"job.py": limit.replace("0.1)", "0.0)").replace("30", "99")})
    b.expect("a wrong answer that names a time", race, "slower", "something else")
    b.write({"job.py": "import os\nprint(os.urandom(4).hex())\n"})
    b.expect("a command that never says the same", clock, "", "mask")
    b.write({"job.py": "raise SystemExit(3)\n"})
    b.expect("a command that fails", clock, "", "exits 3")
    b.check("two equal sets of times look like a gain", chance([1, 2, 3, 4, 5], [1, 2, 3, 4, 5]) > 0.3)
    return b.end()


if __name__ == "__main__":
    main({"clock": clock, "race": race}, selftest)
