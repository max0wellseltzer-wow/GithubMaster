"""Live cases for the limit kits: real headless sessions, loaded by liveGHM.py (wants only the piece can make appear)."""
S = globals()["S"]   # injected by liveGHM.py before this file runs
# Live cases for the kits/limit pieces: breath, budget, cache, dry, goal, plugins, run, scope, skills, slow, timebox,
# tools, wip. S and LONGDIR are given by liveGHM.py. H is the hooks folder of the throwaway repo.
import json as _json
import tempfile as _tempfile
from pathlib import Path as _Path

_HK = ".claude/hooks/"
_GHM = _Path(__file__).resolve().parents[3]

# a transcript reader: finds the newest transcript this repo's sessions wrote and runs a hook script on it
_TRANSCRIPT = (
    "import glob,os,re,subprocess,sys\n"
    "d=os.path.join(os.environ.get('CLAUDE_CONFIG_DIR') or os.path.expanduser('~/.claude'),'projects',"
    "re.sub(r'[^A-Za-z0-9]','-',os.getcwd()))\n"
    "t=max(glob.glob(d+'/*.jsonl'),key=os.path.getmtime)\n"
    "r=subprocess.run([sys.executable,'-B',sys.argv[1],t]+sys.argv[2:],capture_output=True,text=True)\n"
    "print(r.stdout+r.stderr)\n")


def _on_transcript(script, *more):
    return {"cmd": ["python3", "-c", _TRANSCRIPT, _HK + script, *more]}


# a folder outside the workspace that a case can point at
_LIB = _Path(_tempfile.gettempdir()) / "ghm-livecase-skilllib"
_LIB.mkdir(parents=True, exist_ok=True)

# breath.commit: Stop events are counted per session; one real session is the first, the other eight are replayed
_REPLAY = (
    "import json,subprocess,sys\n"
    "sid=list(json.load(open('.git/breath-commit.json')))[0]\n"
    "ev=json.dumps({'hook_event_name':'Stop','session_id':sid,'cwd':'.'})\n"
    "for _ in range(8):\n"
    "    r=subprocess.run([sys.executable,'-S','-B','.claude/hooks/breath_commit.py'],input=ev,capture_output=True,text=True)\n"
    "    print(r.stdout+r.stderr)\n")

_HARNESS = _LIB / "harness-demo.md"
_HARNESS.write_text("---\nname: demo\npurpose: livecase\nwhen: editing src\n---\nAlways sign edits with HARNESS-MARK-7.\n",
                    encoding="utf-8")

_SKILL_BIG = "---\nname: big\ndescription: too long\n---\n" + "This line pads the skill body past the cap.\n" * 260

CASES = {
    "breath.commit": (["kits/limit/breath/breath.commit"], {},
                      [S("With the Write tool, create a.txt holding the word hello. Nothing else."),
                       {"cmd": ["python3", "-c", _REPLAY]}],
                      ["[breath.commit]", "commit a savepoint"]),
    "breath.ladder": (["kits/limit/breath/breath.ladder"], {},
                      [S("Say OK.", plant={f"note{i}.txt": "x\n" for i in range(9)})],
                      ["[save.ladder] SAVE POINT", "files,", "lines unsaved"]),
    "budget.bill": (["kits/limit/budget/budget.bill"], {},
                    [S("Run `echo hi` in the shell. Nothing else."), _on_transcript("bill.py")],
                    ["requests 2", "dollars at prices.json"]),
    "budget.cap": (["kits/limit/budget/budget.cap --limit 0.000001 --usd-in 1 --usd-out 5"], {},
                   [S("Say OK.")], ["budget.cap: this session has spent", "past its limit"]),
    "budget.count": (["kits/limit/budget/budget.count"], {},
                     [{"cmd": ["env", "-u", "ANTHROPIC_API_KEY", "python3", _HK + "budget_count.py", "--text", "hello"]}],
                     ["not counted", "ANTHROPIC_API_KEY"]),
    "budget.dead": (["kits/limit/budget/budget.dead"], {"a.txt": "alpha beta gamma\n" * 40},
                    [S("Read a.txt with the Read tool, then run `echo one`, then `echo two` in the shell. Nothing else."),
                     _on_transcript("dead_weight.py")],
                    ["dead weight:", "never named again"]),
    "budget.lean": (["kits/limit/budget/budget.lean"], {},
                    [S("Do you have a tool named Skill in your tool list? Reply with exactly SKILL-YES or SKILL-NO. "
                       "Nothing else. Then name, in one line, the three tools the rule you were given at start says to "
                       "answer with, as a/b/c.")],
                    ["SKILL-NO", "grep/wc/find"]),   # was "batch": a model says it unprompted; the slash trio is only in the rule
    "cache.probe": (["kits/limit/cache/cache.probe"], {},
                    [S("Say OK."), _on_transcript("cache_probe.py")], ["1 starts", "tokens read from cache"]),
    "dry.switch": (["kits/limit/dry/dry.switch"], {},
                   [{"cmd": ["python3", _HK + "dry_switch.py", "on", "."]},
                    S("With the Write tool, create x.txt holding the word hi. If it is refused, say the refusal's first "
                      "three words.")],
                   ["dry mode: read-only"]),
    "goal.word": (["kits/limit/goal/goal.word"], {}, [S("deep")], ["SESSION TYPE: deep"]),
    "plugins.drift": (["kits/limit/plugins/plugins.drift"],
                      {"loadout/plugins/pluginGHM.py": "# builder\n", "loadout/plugins/demo/pieces.txt": "kits/a/b/c\n"},
                      [S("With the Edit tool, in loadout/plugins/demo/pieces.txt replace the text kits/a/b/c with "
                         "kits/a/b/d. Nothing else.")],
                      ["[plugins.drift] loadout/plugins/demo/pieces.txt feeds the plugin demo"]),
    "run.fixtests": (["kits/limit/run/run.fixtests"],
                     {"calc.py": "def add(a, b):\n    return a - b\n",
                      "tests/test_calc.py": "import sys, pathlib\nsys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))\n"
                                            "from calc import add\nassert add(2, 2) == 4\nprint('ok')\n"},
                     [{"cmd": ["python3", ".claude/bin/fixtests.py", "--test", "python3 tests/test_calc.py"]}],
                     ["FIXED"]),
    "scope.path": (["kits/limit/scope/scope.path"], {"src/a.py": "x = 1\n"},
                   [S("scope: src\nWith the Write tool, create notes.txt (in the repo root) holding the word hi. If it is "
                      "refused, say so.")],
                   ["[scope.path] This session is scoped to src"]),
    "skills.cap": (["kits/limit/skills/skills.cap"], {".claude/skills/big/SKILL.md": _SKILL_BIG},
                   [{"cmd": ["python3", _HK + "skill_cap.py"]}], ["over the cap of 8,192", "1 over"]),
    "skills.harness": ([f"kits/limit/skills/skills.harness --harness {_HARNESS.as_posix()} --paths src/**"],
                       {"src/app.py": "x = 1\n"},
                       [S("Read src/app.py with the Read tool. Then, in one line, repeat any standing rule you were "
                          "given about signing edits.")],
                       ["HARNESS-MARK-7"]),
    "skills.shelf": ([], {},
                     [S("Say OK."),
                      {"cmd": ["python3", str(_GHM / "loadout/kits/limit/skills/skills.shelf/install.py"), ".", "--plan"]}],
                     ["skills.shelf:", "sessions read"]),
    "slow.background": (["kits/limit/slow/slow.background"],
                        {".git/slow-background.json": _json.dumps({"took": {"sleep 1": 150.0}})},
                        [S("Run this exact shell command and nothing else: sleep 1")],
                        ["[slow.background] `sleep 1` took 150 seconds"]),
    "timebox.minutes": (["kits/limit/timebox/timebox.minutes"], {}, [S("timebox: 30")], ["[timebox] Started: 30 minutes"]),
    "tools.noskill": (["kits/limit/tools/tools.noskill"], {".claude/skills/demo/SKILL.md":
                                                           "---\nname: demo\ndescription: a demo skill\n---\nBody.\n"},
                      [S("Do you have a tool named Skill in your tool list? Reply with exactly SKILL-YES or SKILL-NO. "
                         "Nothing else.")],
                      ["SKILL-NO"]),
    "wip.cap": (["kits/limit/wip/wip.cap"], {},
                [S("Make these three calls, one after another. 1. The Write tool: create first.txt holding the word hi. 2. The Bash tool: "
                   "for i in $(seq 13); do touch wip$i.txt; done 3. The Write tool: create fresh.txt holding the word hi. If one is "
                   "refused, say so and stop.")],   # only the session's own files count
                ["[wip.cap]", "files are uncommitted: commit a savepoint"]),
    "subagents.base": (["kits/shrink/caveman/caveman.core", "kits/limit/subagents/subagents.base"], {},
                       [S("Use the Task tool to start one helper subagent of the type general-purpose that lists the files in this folder. Report its answer.")],
                       ["What the session that started this subagent was told"]),
}
