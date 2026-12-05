"""watch.state: a session in a repo that starts background gates gets one line of its checkout's git state (branch, HEAD,
changed and untracked counts, ahead and behind, stash, merge or rebase), from one batched git call, in place of the
repeated `git log; git status; ps` polls it sends while a gate runs.

    python -B install.py <repo>          copies state.py and SKILL.md to .claude/skills/worktree-state/ where the repo
                                         starts background gates; elsewhere it writes nothing. Safe to run twice
    python -B install.py --selftest      proves it on a temp repo; exit 0 means it works

Why (evidence, counted on 2026-12-04 by this build from ~/.claude/projects/-home-user/**/*.jsonl, Bash tool_use commands):
agent a0171c9449f1f6a90 of workflow wf_b2c53a2c-d7d made 55 Bash calls with both `git log` and `git status`; 22 of them
share their first 60 characters, `git log --oneline -1; git status --short; echo "--- bg:"; cu`. Across all 53 transcript
files the count is 126 calls in 21 files (109 calls in 52 subagent files). The design's 113-in-17-of-47 figure and its
18-poll figure were not reproduced here, and its 720-token figure is dropped: no gate run has measured it.

What it adds: .claude/skills/worktree-state/state.py and SKILL.md, and one line each in config/allowed-new.txt and that
folder's README (settings_merge.allow_new). No hook, no permission rule, no settings write. The gate test is a proxy: the
slow-command check (slow.background) is wired in .claude/settings.json, which sends a slow command to the background.

Cost every session: 0 bytes at start in a repo without that gate. In a gate repo, the skill's name and one sentence sit in
the skill list: about 40 tokens (ESTIMATE, 160 characters / 4, not counted). SKILL.md is read only when a session uses it.
Per poll, the output is one line of at most 200 characters in place of a bundled Bash result; the per-result size of the
design (mean 917 characters) is the design's own figure and is not re-measured here, and the turn cost of each poll is not removed.

Measured: not measured. Not benched, in no stack and no preset until a bench row shows it pays.
Caveats: (1) allow_new registers the folder for the layout guard only; it writes no Bash permission rule, so a run with no
prompt is NOT delivered here (settings_merge has no allow function). (2) A session can start a background job in a repo
without slow.background, and that repo gets nothing. (3) Whether a workflow subagent loads the skill list of its repo is NOT IN
CONTEXT. (4) /proc is Linux only: --proc prints "proc: not checked" elsewhere. Max's PC OS is NOT IN CONTEXT.
"""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402   merge, allow_new, repo_arg: never write settings by hand

FOLDER = ".claude/skills/worktree-state"
GATE = "slow_background.py"     # the slow-command check: a session's slow command is sent to the background
SKILL = """---
name: worktree-state
description: One line of this checkout's git state (branch, HEAD, changed and untracked counts, ahead and behind, stash, merge or rebase), in place of repeated git and ps polls while a background gate runs.
---

Run, from the repo root:

    python -I -B .claude/skills/worktree-state/state.py

It prints one line, at most 200 characters, in this order:
`branch | HEAD short-hash subject | changed N untracked N | ahead N behind N | stash N | op ...`

- `ahead N behind N` is against the upstream; `no upstream` when the branch has none.
- `op none` means no merge or rebase is in progress; otherwise `op merge`, `op rebase` or `op cherry-pick`.
- No path is printed: run `git status` to see which files.
- Exit 0. Outside a git repo it prints `NOT A GIT REPO` and exits 2.

Two flags, each bounded:

- `--out FILE` also prints the last 160 bytes of FILE, for a background job's output file.
- `--proc PATTERN` also prints `proc: alive (N)` or `proc: gone` for a process whose command line holds PATTERN.
  Where there is no /proc it prints `proc: not checked`, and that answer is not a guess.

The line reports git's facts. Whether a changed file belongs to the task, and what a gate's result means, is still yours to judge.
"""


def install(repo: Path) -> bool:
    """Copy state.py and SKILL.md and register the folder, where the repo starts background gates (its settings wire the
    slow-command check). Returns False and writes nothing elsewhere."""
    repo = Path(repo).resolve()
    settings = repo / ".claude" / "settings.json"
    if not (settings.is_file() and GATE in settings.read_text(encoding="utf-8-sig", errors="replace")):
        return False
    dest = repo / FOLDER
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "state.py", dest / "state.py")
    (dest / "SKILL.md").write_text(SKILL, encoding="utf-8", newline="\n")
    settings_merge.allow_new(repo, [FOLDER + "/*"], "watch.state")
    return True


def selftest() -> int:
    bad, top = [], Path(tempfile.mkdtemp(prefix="watchstate-"))
    try:
        repo = top / "repo"
        repo.mkdir()
        if install(repo):
            bad.append("a repo with no background gate got the skill")
        bad += ["a repo with no background gate got a folder"] * (repo / FOLDER).exists()
        settings_merge.merge(repo, {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command":
                             'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/slow_background.py"'}]}]})
        bad += ["a repo with the gate was not installed"] * (not install(repo))
        bad += ["install did not copy state.py"] * (not (repo / FOLDER / "state.py").is_file())
        skill = (repo / FOLDER / "SKILL.md").read_text(encoding="utf-8") if (repo / FOLDER / "SKILL.md").is_file() else ""
        bad += ["SKILL.md has no name in its front matter"] * (not skill.startswith("---\nname: worktree-state\n"))
        bad += ["the folder is not registered in config/allowed-new.txt"] * (
            FOLDER + "/*" not in (repo / "config" / "allowed-new.txt").read_text(encoding="utf-8").splitlines())
        install(repo)                                   # twice: nothing is added twice
        allowed = (repo / "config" / "allowed-new.txt").read_text(encoding="utf-8").splitlines()
        bad += ["a second install added the folder again"] * (allowed.count(FOLDER + "/*") != 1)
        run = subprocess.run([sys.executable, "-I", "-B", str(repo / FOLDER / "state.py"), "--selftest"],
                             capture_output=True, text=True, encoding="utf-8", errors="replace")
        bad += ["the installed state.py does not pass its own selftest"] * (run.returncode != 0)
    except (OSError, subprocess.SubprocessError) as stop:
        bad.append(f"the selftest could not run: {stop}")
    finally:
        shutil.rmtree(top, ignore_errors=True)
    for item in bad:
        print("  " + item)
    print("watch.state FAILED" if bad else "watch.state OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    repo = settings_merge.repo_arg(sys.argv[1:], __doc__)
    done = install(repo)
    print("watch.state installed" if done else
          f"watch.state not installed in {repo}: no background gate there (slow.background is not wired in .claude/settings.json)")
