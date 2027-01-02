"""PostToolUseFailure hook on Bash: a test run that failed is run once more, unchanged; when it then passes, the
session is told the failure is flaky (time, order, environment), not caused by its last edit.

    PostToolUseFailure hook:  python -S -B .claude/hooks/tests_flaky.py
    python tests_flaky.py --selftest

A failed test sends a session to change code. When the same command passes a moment later with nothing changed,
the code was not the cause: a clock, a date, test order or a shared temp file was (a selftest that failed only on
Mondays at 09:xx, 2026-11-30). Only commands that look like a test run are re-run (pytest, `python -m pytest` or
`unittest`, `--selftest`, npm/yarn test, go/cargo/mvn/gradle/make test, rspec, jest, vitest, ctest), and never one
holding a `>` that writes a file (`2>&1` and `>/dev/null` do not), `rm ` or `git push`/`git commit`. The re-run happens in the event's folder, its output is discarded,
with a time limit of GHM_FLAKY_SECONDS (at most 120, default 120). One re-run per command per 10 minutes. Still
failing: silent. State: tests-flaky.json in the git folder. Standard library only.
A command that failed then passed is also appended to flaky.txt in the git folder (never tracked); lift.triage --fails
reads that list and marks a failure seen flaky before.
`python tests_flaky.py --votes N COMMAND...` runs COMMAND N times by hand and prints "k/N passes: PASS|FLAKY|FAIL"
(exit 0 on a majority, 2 of 3). Carries the flaky.txt list from rerun.pair and the --votes tally from flaky.vote
(folded 2026-12-18); cost the same at the hook, +1 small write when a failure proves flaky.
"""

from __future__ import annotations

import hashlib
import os
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

STATE, EVERY = "tests-flaky.json", 600
TEST = re.compile(r"(?<![\w-])(?:pytest|python3?\s+(?:-\w+\s+)*-m\s+(?:pytest|unittest)|--selftest|npm\s+(?:run\s+)?test"
                  r"|yarn\s+test|go\s+test|cargo\s+test|mvn\s+test|gradle\s+test|make\s+test|rspec|jest|vitest|ctest)"
                  r"(?![\w-])")
UNSAFE = re.compile(r">|\brm\s|\bgit\s+(?:-C\s+\S+\s+)?(?:push|commit)\b")
# redirects that write no file (`2>&1`, `>/dev/null`): the commonest way a session runs its tests
HARMLESS = re.compile(r"(?:(?:\d|&)?>>?\s*/dev/null|\d?>&\d)(?![\w./-])")


def limit() -> float:
    try:
        return max(1.0, min(120.0, float(os.environ.get("GHM_FLAKY_SECONDS") or 120)))
    except ValueError:
        return 120.0


def reply(ev: dict, now: float | None = None) -> dict | None:
    if ev.get("hook_event_name") != "PostToolUseFailure" or ev.get("tool_name") != "Bash" or ev.get("is_interrupt"):
        return None
    command = kit.command(ev).strip()
    if not command or not TEST.search(command) or UNSAFE.search(HARMLESS.sub("", command)):
        return None
    now, top = now or time.time(), kit.root(ev)
    state, sign = kit.load(top, STATE), hashlib.sha1(command.encode("utf-8")).hexdigest()[:12]
    if now - float(state.get(sign) or 0) < EVERY:
        return None
    state = {k: v for k, v in state.items() if now - float(v or 0) < EVERY}      # old entries go
    state[sign] = now
    kit.save(top, STATE, state)
    try:
        again = subprocess.run(command, shell=True, cwd=str(ev.get("cwd") or top), stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, timeout=limit())
    except (OSError, subprocess.TimeoutExpired):
        return None
    if again.returncode != 0:
        return None
    try:
        with open(kit.home(top) / "flaky.txt", "a", encoding="utf-8") as out:
            out.write(command[:200].replace("\n", " ") + "\n")       # the list of commands seen flaky
    except OSError:
        pass
    return kit.context("PostToolUseFailure", f"[tests.flaky] `{command[:200]}` failed, then passed unchanged on a "
                       "re-run: the failure depends on time, order or environment, not on the last edit. Find what "
                       "varies (the clock, the date, test order, a shared temp file) before changing code.")


def votes(command: str, times: int, cwd: str) -> tuple:
    """(exit code, text): the command run `times` times; a majority of passes is exit 0 (2 of 3), else 1."""
    times = max(1, times)
    ok = 0
    for _ in range(times):
        try:
            ok += subprocess.run(command, shell=True, cwd=cwd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                 stdin=subprocess.DEVNULL, timeout=limit()).returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            pass
    label = "PASS" if ok == times else "FAIL" if ok == 0 else "FLAKY"
    return (0 if ok * 2 > times else 1), f"{ok}/{times} passes: {label}"


def selftest() -> int:
    top = kit.sandbox()
    (top / "flip.py").write_text("import pathlib, sys\nm = pathlib.Path('marker')\n"
                                 "sys.exit(0 if m.exists() else (m.write_text('x') and 1))\n", encoding="utf-8")
    (top / "never.py").write_text("import sys\nsys.exit(1)\n", encoding="utf-8")
    py = Path(sys.executable).as_posix()
    def fail(cmd, now=None, **more):
        return reply({"hook_event_name": "PostToolUseFailure", "tool_name": "Bash", "cwd": str(top),
                      "tool_input": {"command": cmd}, **more}, now)
    flaky = f'"{py}" flip.py --selftest'
    # the session's run (the one that failed) is this first one: it leaves the marker, so the re-run passes
    first = subprocess.run(flaky, shell=True, cwd=str(top), capture_output=True)
    bad = ["the flaky script did not fail on its first run"] * (first.returncode == 0)
    said = fail(flaky, 1000.0)
    bad += ["a test that passed on its re-run was not called flaky"] * ("[tests.flaky]" not in str(said))
    listed = (kit.home(top) / "flaky.txt")
    bad += ["a flaky command was not listed in flaky.txt"] * (not listed.is_file() or flaky not in listed.read_text(encoding="utf-8"))
    (top / "count.py").write_text("import pathlib, sys\np = pathlib.Path('n.txt')\nn = int(p.read_text()) if p.exists() else 0\n"
                                  "p.write_text(str(n + 1))\nsys.exit(0 if n + 1 <= int(sys.argv[1]) else 1)\n", encoding="utf-8")
    for passes, want in ((3, "3/3"), (2, "2/3"), (1, "1/3"), (0, "0/3")):
        (top / "n.txt").unlink(missing_ok=True)
        code, text = votes(f'"{py}" count.py {passes}', 3, str(top))
        bad += [f"--votes tally for {passes} passes: {code} {text!r}"] * (want not in text or code != (0 if passes >= 2 else 1))
    bad += ["the same command was re-run again within 10 minutes"] * (fail(flaky, 1100.0) is not None)
    bad += ["the same command was not re-run after 10 minutes"] * (fail(flaky, 1700.0) is None)
    bad += ["a test that fails again was answered"] * (fail(f'"{py}" never.py --selftest', 2000.0) is not None)
    (top / "ran").unlink(missing_ok=True)
    bad += ["a command that is not a test was re-run"] * (fail(f'"{py}" -c "open(\'ran\',\'w\')"', 3000.0) is not None
                                                            or (top / "ran").exists())
    bad += ["a test command with a redirect was re-run"] * (fail(f'"{py}" flip.py --selftest > out.txt', 4000.0)
                                                              is not None or (top / "out.txt").exists())
    bad += ["a test command with git commit was re-run"] * (fail("pytest -q && git commit -m x", 5000.0) is not None)
    bad += ["an interrupted run was re-run"] * (fail(flaky, 9000.0, is_interrupt=True) is not None)
    bad += ["another tool was answered"] * (reply({"hook_event_name": "PostToolUseFailure", "tool_name": "Read",
                                                   "cwd": str(top), "tool_input": {"command": flaky}}, 9500.0) is not None)
    bad += ["`pytestx` was taken for a test run"] * bool(TEST.search("pytestx -q"))
    bad += ["`python -m pytest` was not taken for a test run"] * (not TEST.search("python3 -B -m pytest -q"))
    bad += [f"state kept {len(kit.load(top, STATE))} entries, not the ones from the last {EVERY} seconds"] * (len(kit.load(top, STATE)) != 2)
    for safe in ("pytest -q 2>&1", "x.py --selftest 2>/dev/null", "pytest >/dev/null 2>&1", "pytest &> /dev/null"):
        bad += [f"a harmless redirect stopped the re-run: {safe}"] * bool(UNSAFE.search(HARMLESS.sub("", safe)))
    for risky in ("pytest > out.txt", "pytest 2> err.log", "pytest >>log", "pytest >/dev/nullx", "pytest >&out.txt",
                  "pytest 2>&1 > out.txt"):
        bad += [f"a redirect to a file was let through: {risky}"] * (not UNSAFE.search(HARMLESS.sub("", risky)))
    (top / "marker").unlink(missing_ok=True)
    subprocess.run(flaky, shell=True, cwd=str(top), capture_output=True)
    bad += ["a flaky test run with 2>&1 was not re-run"] * (fail(flaky + " 2>&1", 8000.0) is None)
    was = os.environ.get("GHM_FLAKY_SECONDS")
    try:
        for given, want in ((None, 120.0), ("30", 30.0), ("1000", 120.0), ("0.2", 1.0), ("abc", 120.0), ("", 120.0)):
            os.environ.pop("GHM_FLAKY_SECONDS", None) if given is None else os.environ.__setitem__("GHM_FLAKY_SECONDS", given)
            bad += [f"GHM_FLAKY_SECONDS={given!r} gave {limit()}, not {want}"] * (limit() != want)
        os.environ["GHM_FLAKY_SECONDS"] = "1"
        slow = f'"{py}" -c "import time; time.sleep(30)" --selftest'
        began = time.time()
        bad += ["a re-run past the limit was answered"] * (fail(slow, 20000.0) is not None)
        bad += [f"a re-run past the limit was not stopped ({time.time() - began:.0f}s)"] * (time.time() - began > 15)
    finally:
        os.environ.pop("GHM_FLAKY_SECONDS", None) if was is None else os.environ.__setitem__("GHM_FLAKY_SECONDS", was)
    bad += ["not re-run long after the last one"] * (fail(flaky, 30000.0) is None)
    bad += ["re-run again at 599 seconds"] * (fail(flaky, 30599.0) is not None)
    bad += ["not re-run at exactly 600 seconds"] * (fail(flaky, 30600.0) is None)
    bad += ["an event with no command was answered"] * (fail("", 40000.0) is not None)
    bad += ["the wrong event was answered"] * (reply({"hook_event_name": "PostToolUse", "tool_name": "Bash", "cwd": str(top),
                                                        "tool_input": {"command": flaky}}, 50000.0) is not None)
    home = HERE / "install.py"       # in GithubMaster: the installer copies the tool and hookkit and wires PostToolUseFailure on Bash
    if home.is_file():
        import json, tempfile
        repo = Path(tempfile.mkdtemp())
        subprocess.run([sys.executable, "-B", str(home), str(repo)], capture_output=True, timeout=60)
        bad += [f"install did not place {n}" for n in ("tests_flaky.py", "hookkit.py") if not (repo / ".claude" / "hooks" / n).is_file()]
        conf = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8")) if (repo / ".claude" / "settings.json").is_file() else {}
        wired = conf.get("hooks", {}).get("PostToolUseFailure", [{}])[0]
        bad += ["install did not wire PostToolUseFailure on Bash"] * (wired.get("matcher") != "Bash" or "tests_flaky.py" not in json.dumps(wired))
    return kit.report("TESTS FLAKY", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--votes"] and len(sys.argv) > 3 and sys.argv[2].isdigit():     # --votes N COMMAND...
        code, text = votes(" ".join(sys.argv[3:]), int(sys.argv[2]), os.getcwd())
        print(text)
        sys.exit(code)
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
