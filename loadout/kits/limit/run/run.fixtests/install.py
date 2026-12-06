"""run.fixtests: a command that fixes failing tests with one lean headless Claude session, then checks the tests pass and are untouched, and reports the cost.

    python <GithubMaster>/loadout/kits/limit/run/run.fixtests/install.py <repo>
    python -B install.py --selftest

Copies fixtests.py to <repo>/.claude/bin/fixtests.py. Then, from the repo: python .claude/bin/fixtests.py
[--test "<command>"] [--model sonnet] [--settings]. It runs the test command; if it fails, one headless session with
Read, Edit, Write, Bash, Grep and Glob (no MCP, no slash commands or skill listing, no setting sources) is asked to fix
the code and not the tests. Then the command runs again and every test file is compared with its hash from before.
One line out: PASS, FIXED, NOT FIXED, TESTS TOUCHED or NO RUN, with $, turns and seconds.
Why: Max, 2026-12-06, "proceed fully and execute every evolution", the fix-tests command to be built from the lace
results (workshop/research/2026-12-06_lace-6-size-threshold, lace-7-lean-open, lace-8-tool-value):
- lace-6, haiku: this session shape was right 190 of 192 times on bug fixtures padded from 20 KB to 480 KB, at $0.0026
  to $0.0033 a run, flat with size. Sending the whole project in one call cost more on every first run (1.4 to 85
  times) and fell to 1 of 18 right when stale copies of the buggy file were present.
- lace-3/4: about 60% of a default session's price for the same right answers; lace-8: 12/12 fix runs right in every
  arm, a default session at $0.0049 a run against $0.0025 to $0.0031 for lean with one tool added.
- lace-8: Task, Skill, Monitor, WebSearch, Workflow and NotebookEdit were never called on these tasks and only added
  start tokens (Workflow +8,349), so the tool list stays at six. --settings keeps the repo's settings and MCP, and then
  adds ToolSearch so MCP tools stay deferred (start 9,771 tokens with it, 25,042 without, lace-8b).
What it adds to a workspace: one file, .claude/bin/fixtests.py. No hook, no setting, no deny rule.
Cost every session: 0 at start (nothing is read before anyone types); it costs only when run.
Measured: lace-9 (workshop/research/2026-12-06_lace-9-fixtests), the command itself, unchanged, haiku, 3 runs on each
of 8 bug fixtures (the 4 lace-4 ones and their 480 KB versions with stale copies of the buggy files): 24/24 FIXED with
exactly the reference files changed, mean $0.0028 a run. The guarded-file check is proven by its selftest only. The repo's own deny rules apply to the session, plus a floor: no push, no rm -rf, no curl or gh.
Safe to run again: a fixtests.py already there with other text is left as it is and said.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def install(repo: Path) -> str:
    if not Path(repo).is_dir():
        raise SystemExit(f"REFUSED: {repo} is not a folder. Nothing was written.\nusage:\n"
                         + "\n".join(line for line in (__doc__ or "").splitlines() if line.startswith("    python ")))
    dest = Path(repo).resolve() / ".claude" / "bin"
    dest.mkdir(parents=True, exist_ok=True)
    target, source = dest / "fixtests.py", HERE / "fixtests.py"
    if target.is_file() and target.read_text(encoding="utf-8") != source.read_text(encoding="utf-8"):
        return f"kept       {target} (it differs from this piece's; not overwritten)"
    shutil.copyfile(source, target)
    return f"command    {target}"


def selftest() -> int:
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        first, second = install(repo), install(repo)
        target = repo / ".claude" / "bin" / "fixtests.py"
        bad += ["not copied"] if not target.is_file() or target.read_bytes() != (HERE / "fixtests.py").read_bytes() else []
        bad += ["twice"] if not first.startswith("command") or not second.startswith("command") else []
        target.write_text("# mine\n", encoding="utf-8")
        bad += ["overwrote a different file"] if not install(repo).startswith("kept") or target.read_text() != "# mine\n" else []
        try:
            install(repo / "missing")
            bad.append("a missing folder was made")
        except SystemExit:
            pass
        bad += ["no settings written"] if (repo / ".claude" / "settings.json").exists() else []
    run = subprocess.run([sys.executable, "-I", "-B", str(HERE / "fixtests.py"), "--selftest"], capture_output=True, text=True)
    bad += [f"fixtests: {run.stdout.strip()} {run.stderr.strip()[-300:]}"] if run.returncode != 0 else []
    for item in bad:
        print("  " + item)
    print("run.fixtests FAILED" if bad else "run.fixtests OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    print(install(Path(sys.argv[1])))
