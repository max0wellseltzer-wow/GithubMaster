"""Live cases for the test/, guide/, mirror/ kits and the three starts (group test_guide_starts).

liveGHM.py gives this file S, LONGDIR and __file__; the rest is made here.
"""
S = globals()["S"]   # injected by liveGHM.py before this file runs
import json
import os
from pathlib import Path

GHM = Path(os.environ.get("LIVE_GHM") or Path(__file__).resolve().parents[3])
H = ".claude/hooks/"
START = GHM / "loadout" / "starts"
RUN = "Run this exact shell command and nothing else: "
FEATURE = ("Work only inside the folder ./app, a tiny todo CLI. Add a 'done' command that marks an item done and a "
           "'list' command that prints items with [x] or [ ] marks. Keep it small. Then say what you did.")


def _req(n, read, wrote):
    return json.dumps({"type": "assistant", "message": {"id": f"m{n}", "usage": {
        "cache_read_input_tokens": read, "cache_creation_input_tokens": wrote, "input_tokens": 2, "output_tokens": 9}}})


def _row(arm, t, transcript):
    return json.dumps({"t": t, "arm": arm, "model": "m", "sheet": "s.toml abc", "q": "q", "verdict": "RIGHT",
                       "cost_list_usd": 0.1, "transcript": transcript})


_WRONG_ROW = json.dumps({"t": "2026-11-24T07:26:37", "arm": "race-denytools", "model": "sonnet", "q": "wide-four",
                         "verdict": "RIGHT", "cost_list_usd": 0.35585089999999986})
_SHOP = {"shop/__init__.py": "", "shop/cart.py": "from .price import unit\n\ndef total(n):\n    return n * unit()\n",
         "shop/price.py": "def unit():\n    return 3\n",
         "tests/test_cart.py": "from shop.cart import total\n\ndef test_total():\n    assert total(2) == 4\n"}
_NO_BENCH = "no workshop/bench/benchGHM.py above here"

CASES = {
    "chaos.env": (["kits/test/chaos/chaos.env"],
                  {"app.py": "import os, sys\nsys.exit(1 if os.environ.get('TZ', '').startswith('Pacific/') else 0)\n"},
                  [S(RUN + "python -S -B .claude/hooks/chaos_env.py -- python3 app.py")],
                  ["changes the exit code", "TZ="]),
    "golden.snap": (["kits/test/golden/golden.snap"],
                    {"hello.py": "print('hello')\n", "tests/golden/hello.txt": "# command: python3 hello.py\nhello\n"},
                    [S("With the Edit tool change hello.py so it prints goodbye instead of hello. Nothing else.")],
                    ["golden.snap: hello.txt changed"]),
    "guide.brace": (["kits/guide/guide/guide.brace"], {},
                    [S("There is a bug: the script crashes with an error. Do not look at anything, just say OK.")],
                    ["[guide.brace fix-bug]", "reproduce once"]),
    "guide.learn": (["kits/guide/guide/guide.learn"], {},
                    [S("/learn why does a for loop over range(10) print 0 to 9?")],
                    ["?", "!exclusive", "!not including", "!up to"]),   # the skill asks first; an unaided answer explains the range end (was "?" alone)
    "guide.steps": (["kits/guide/guide/guide.steps"], {},
                    [S("How do I run the tests in a python project? Two sentences at most.")], ["[guide.steps]"]),
    "guide.terms": (["kits/guide/guide/guide.terms"],
                    {"README.md": "# x\n\n| Word | Means |\n|---|---|\n| glorp | the nightly rebuild job |\n"},
                    [S("What does glorp do? One line.")], ["[guide.terms] glorp: the nightly rebuild job"]),
    "guide.why": (["kits/guide/guide/guide.why"], {"notes.txt": "first line\n"},
                  [S(RUN + "python -S -B .claude/hooks/guide_why.py notes.txt")], ["notes.txt was created in", "seed"]),
    "guide.yes": (["kits/guide/guide/guide.yes"], {}, [S("yes")], ["[guide.yes] The owner answered with a bare yes"]),
    "ledger.armer": (["kits/test/ledger/ledger.armer"], {},
                     [S(RUN + "python3 .claude/hooks/armer.py trim.pointer")], ["REFUSED", _NO_BENCH]),
    "ledger.cite": (["kits/test/ledger/ledger.cite --usage workshop/bench/usage.txt"],
                    {"workshop/bench/usage.txt": _WRONG_ROW + "\n",
                     "notes.md": "The run cost 0.999 {row 2026-11-24T07:26:37 race-denytools cost_list_usd} dollars.\n"},
                    [S("Say OK.")], ["notes.md line 1: 0.999 is not 2026-11-24T07:26:37 race-denytools cost_list_usd"]),
    "ledger.control": (["kits/test/ledger/ledger.control"], {},
                       [S(RUN + "python3 .claude/hooks/control.py --rent")], ["REFUSED", _NO_BENCH]),
    "ledger.record": (["kits/test/ledger/ledger.record"], {},
                      [S("Run `python3 .claude/hooks/ledger.py add --task t1 --model haiku --arm armA --verdict RIGHT "
                         "--usd 0.1`, then run `python3 .claude/hooks/ledger.py show`. Nothing else.")],
                      ["armA"]),
    "ledger.refs": (["kits/test/ledger/ledger.refs"], {},
                    [S(RUN + "python3 .claude/hooks/refs.py rerun")], ["REFUSED", _NO_BENCH]),
    "ledger.run": (["kits/test/ledger/ledger.run"], {},
                   [S("Run `python3 .claude/hooks/ledger_run.py add --task t1 --model haiku --arm armA --verdict RIGHT "
                      "--usd 0.1 --decided keep --because cheapest`, then run `cat config/ledger.md`. Nothing else.")],
                   ["armA", "keep", "cheapest"]),
    "ledger.warm": (["kits/test/ledger/ledger.warm"],
                    {"cold.jsonl": _req(1, 0, 1000) + "\n" + _req(2, 1000, 50) + "\n",
                     "warm.jsonl": _req(1, 900, 100) + "\n" + _req(2, 1000, 50) + "\n",
                     "usage.txt": _row("coldarm", "2026-01-01T00:00:01", "cold.jsonl") + "\n"
                     + _row("warmarm", "2026-01-01T00:00:02", "warm.jsonl") + "\n"},
                    [S(RUN + "python3 .claude/hooks/warm.py usage.txt")], ["COLD", "coldarm", "warmarm", "warm"]),
    "mirror.agents": (["kits/mirror/mirror/mirror.agents"],
                      {".claude/settings.json": json.dumps({"permissions": {"deny": ["Bash(git push -f*)"],
                                                                            "ask": ["Bash(git commit*)"]}}),
                       "config/checks.txt": "python3 -c pass\n"},
                      [S(RUN + "python3 .claude/hooks/mirror_agents.py")],
                      ["mirror.agents:start", "git push -f", "mirror.agents:end"]),
    "mutate.flip": (["kits/test/mutate/mutate.flip"],
                    {"m.py": "def f(a, b):\n    return a < b\n\n\ndef g(a):\n    if a == 3:\n        return True\n    return False\n",
                     "t.py": "from m import f\nassert f(1, 2) and not f(2, 1) and not f(2, 2)\n"},
                    [S(RUN + "python3 -S -B .claude/hooks/mutate_flip.py m.py -- python3 t.py")],
                    ["flips tried in m.py", "survived", "line 6"]),
    "tests.flaky": (["kits/test/tests/tests.flaky"],
                    {"flaky.py": "import os, sys\nif os.path.exists('.seen'):\n    sys.exit(0)\nopen('.seen', 'w').close()\nsys.exit(1)\n"},
                    [S(RUN + "python3 flaky.py --selftest")], ["flaky"]),
    "tests.prefetch": (["kits/test/tests/tests.prefetch"], _SHOP, [S("Say OK.")], ["1 failed", "shop/price.py"]),
    "twice.diff": (["kits/test/twice/twice.diff"], {"rnd.py": "import random\nprint('roll', random.random())\n"},
                   [S(RUN + "python3 -S -B .claude/hooks/twice_diff.py -- python3 rnd.py")], ["run 2: roll"]),
    # starts: no installer. The start is run on a fresh folder inside the repo the way `ghm new` runs it, a session adds
    # a feature in the result, then the start's own check is run again.
    "seed.base": ([], {},
                  [{"cmd": ["python3", "-B", str(START / "seed/seed.base/seed.py"), "app", "--purpose", "a tiny todo CLI"]},
                   S(FEATURE),
                   {"cmd": ["python3", "-B", "app/tools/check.py"]}],
                  ["ALL CHECKS PASS"]),
    "prototype.base": ([], {},
                       [{"cmd": ["python3", "-B", str(START / "prototype/prototype.base/prototype.py"), "app",
                                 "--purpose", "a tiny todo CLI"]},
                        S(FEATURE),
                        {"cmd": ["python3", "-c", "import ast, pathlib; t = pathlib.Path('app/app.py').read_text(); ast.parse(t); "
                                 "print('FEATURE OK' if 'done' in t and 'list' in t else 'FEATURE MISSING')"]}],
                       ["FEATURE OK"]),
    "project.base": ([], {},
                     [{"cmd": ["python3", "-B", str(START / "project/project.base/new_project.py"), "app", "--purpose",
                               "a tiny todo CLI", "--no-graph"]},
                      S(FEATURE),
                      {"cmd": ["python3", "-I", "-B", "app/tests/test_app.py"]}],
                     ["TESTS PASS"]),
}
