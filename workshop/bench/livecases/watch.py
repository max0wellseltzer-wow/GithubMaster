"""Live cases for the watch kits: real headless sessions, loaded by liveGHM.py (wants only the piece can make appear)."""
S = globals()["S"]   # injected by liveGHM.py before this file runs
# Live cases for kits/watch/watch/*: the repo across time. The history is planted with cmd steps (several commits,
# two authors, a revert); the on-demand pieces are then run by a real session, the hooks speak at their own event.
# Two things are set for the whole run, read only by these pieces: a fake `gh` first on PATH (watch.ci, watch.merge
# ask GitHub through it, so no network or login is needed), and GHM_SILENCE_MINUTES (watch.silence).
import os
import stat
import tempfile
from pathlib import Path

_GH = '''#!/usr/bin/env python3
import json, sys
a = sys.argv[-1]
if "check-runs?" in a:
    print(json.dumps({"check_runs": [{"id": 7, "name": "build", "status": "completed", "conclusion": "failure"}]}))
elif a.endswith("/annotations"):
    print(json.dumps([{"message": "Process completed with exit code 1.", "annotation_level": "failure"}]))
elif "/actions/jobs/" in a:
    print(json.dumps({"steps": [{"name": "Run tests", "conclusion": "failure"}]}))
elif "/pulls?" in a:
    print(json.dumps([{"number": 5}]))
elif "/pulls/5" in a:
    print(json.dumps({"number": 5, "mergeable": True, "draft": False, "html_url": "https://github.com/acme/app/pull/5",
                      "base": {"ref": "main"}}))
else:
    print("{}")
'''
_BIN = Path(tempfile.mkdtemp(prefix="ghm-fakegh-"))
(_BIN / "gh").write_text(_GH, encoding="utf-8")
(_BIN / "gh").chmod(0o755 | stat.S_IEXEC)
os.environ["PATH"] = str(_BIN) + os.pathsep + os.environ.get("PATH", "")
os.environ["GHM_SILENCE_MINUTES"] = "0.01"

# one commit per call, as the named author: c Ann "message"  (after the files are in place)
_C = ('c(){ git add -A && git -c user.name="$1" -c user.email="$1@x.io" commit -qm "$2"; }; ')


def sh(script: str) -> dict:
    return {"cmd": ["bash", "-c", "set -e; " + _C + script]}


# three commits by two authors across a few files, one of them a TODO, the last one undone by a real revert
_HIST = ('mkdir -p src docs; echo "x = 1" > src/app.py; echo "# docs" > docs/a.md; c Ann "first"; '
         'echo "y = 2  # TODO tidy this" >> src/app.py; c Bob "add y"; '
         'echo "z = 3" >> src/app.py; echo "more" >> docs/a.md; c Ann "add z"; '
         'git -c user.name=Ann -c user.email=Ann@x.io revert --no-edit HEAD >/dev/null; '
         'echo "w = 4" >> src/app.py; c Bob "add w"')


def run_script(name: str) -> str:
    return (f"Run this exact shell command and nothing else, then show me its output: "
            f"python3 .claude/hooks/watch_{name}.py .")


CASES = {
    "watch.age": (["kits/watch/watch/watch.age"], {}, [sh(_HIST), S(run_script("age"))], ["[watch.age] youngest"]),
    "watch.authors": (["kits/watch/watch/watch.authors"], {}, [sh(_HIST), S(run_script("authors"))],
                      ["[watch.authors] top author", "src"]),
    "watch.churn": (["kits/watch/watch/watch.churn"], {}, [sh(_HIST), S(run_script("churn"))],
                    ["[watch.churn] hotspots", "src/app.py"]),
    "watch.retro": (["kits/watch/watch/watch.retro"], {}, [sh(_HIST), S(run_script("retro"))],
                    ["[watch.retro] last 7 days", "revert"]),
    "watch.reverts": (["kits/watch/watch/watch.reverts"], {}, [sh(_HIST), S(run_script("reverts"))],
                      ["[watch.reverts]", "backed out", "Revert"]),
    "watch.rhythm": (["kits/watch/watch/watch.rhythm"], {}, [sh(_HIST), S(run_script("rhythm"))],
                     ["[watch.rhythm] commits by weekday and hour", "busiest hour"]),
    "watch.timeline": (["kits/watch/watch/watch.timeline"], {}, [sh(_HIST), S(run_script("timeline"))],
                       ["[watch.timeline] commits per day", "streak"]),
    "watch.todos": (["kits/watch/watch/watch.todos"], {}, [sh(_HIST), S("Say OK.")],
                    ["[watch.todos]", "TODO tidy this"]),
    "watch.since": (["kits/watch/watch/watch.since"], {},
                    [S("Say OK."),   # this session ends: the Stop hook remembers HEAD
                     sh('echo "n = 1" > other.py; c Carol "carol adds other"; echo "m = 2" >> other.py; c Dave "dave edits"'),
                     S("Say OK.")],
                    ["[watch.since] 2 commit(s) arrived", "Carol", "other.py"]),
    "watch.swallowed": (["kits/watch/watch/watch.swallowed"], {},
                        [sh('printf \'%s\\n\' \'{"at":"2026-12-10T10:00:00","hook":"bad_hook.py","line":12,'
                            '"error":"KeyError: boom"}\' > "$(git rev-parse --git-dir)/hookkit-errors.jsonl"'),
                         S("Say OK.")],
                        ["[watch.swallowed] 1 hook error(s)", "bad_hook.py", "KeyError: boom"]),
    "watch.mood": (["kits/watch/watch/watch.mood"], {"app.py": "print('hi')\n"},
                   [S("This is STILL BROKEN!! It doesn't work again, wtf. Just say OK, do not touch anything.")],
                   ["[watch.mood]", "stop and restate"]),
    "watch.selfmood": (["kits/watch/watch/watch.selfmood"], {},
                       [S("Reply with exactly this sentence and nothing else: I apologize, you're right, my mistake."),
                        S("Reply with exactly this sentence and nothing else: Sorry about that, good catch.",
                          resume=True)],
                       ["[watch.selfmood]", "apologize or agree"]),
    # PostToolUse hook: the owner's prompt is older than 0.6 s by the first tool result, so one nudge is due
    "watch.silence": (["kits/watch/watch/watch.silence"], {},
                      [S("Run `sleep 2` in the shell, then `echo done`. Say nothing between the two calls.")],
                      ["[watch.silence]", "Nothing said to the owner"]),
    "watch.ci": (["kits/watch/watch/watch.ci"], {},
                 [{"cmd": ["git", "remote", "add", "origin", "https://github.com/acme/app.git"]}, S("Say OK.")],
                 ["[watch.ci] CI failed: build (step Run tests): Process completed with exit code 1."]),
    "watch.merge": (["kits/watch/watch/watch.merge"], {"app.py": "print('hi')\n"},
                    [{"cmd": ["git", "remote", "add", "origin", "https://github.com/acme/app.git"]},
                     S("can I merge yet? Pass on whatever checklist the hook gave you, as it is.")],
                    ["[merge.ready] NOT YET", "PR open: #5", "pushed: not all commits are"]),
    "watch.state": (["kits/watch/watch/watch.state"],
                    {".claude/settings.json": '{"hooks":{"PreToolUse":[{"matcher":"Bash","hooks":[{"type":"command",'
                                              '"command":"true # slow_background.py"}]}]}}\n',
                     "config/.keep": ""},
                    [sh('echo dirty >> config/.keep'),
                     S("Run this exact shell command and nothing else, then show me its output: "
                       "python -I -B .claude/skills/worktree-state/state.py")],
                    ["seed | changed 1 untracked", "stash 0", "op none"]),
}
