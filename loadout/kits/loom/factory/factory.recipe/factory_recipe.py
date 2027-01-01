"""factory recipe: what a repo asks of every change the factory makes, in one file, and the code that holds a change
to it. The worker never runs these checks for the record and never grades itself: this file does, after the run.

    python .claude/hooks/factory_recipe.py init            write .claude/factory.json from what the repo shows (never overwrites)
    python .claude/hooks/factory_recipe.py show            the recipe in force, defaults filled in, and its faults
    python .claude/hooks/factory_recipe.py prove [--json]  run the checks here, now: the proof a PR would carry
    python .claude/hooks/factory_recipe.py risk [BASE]     grade this branch's change against BASE (default: origin's)
    python factory_recipe.py --selftest

The recipe, <repo>/.claude/factory.json (every key optional; `show` prints the defaults):
    {"label": "factory",                       the issue label that hands a ticket to the factory
     "setup": ["npm ci"],                      run once in a fresh checkout before the checks
     "checks": {"tests": "npm test"},          name -> command; a change is proved when every one exits 0
     "worker": {"max_minutes": 45},            one run's wall minutes. No spending cap by default; ghm away holds the ones
                                               you add: "max_usd", "max_tokens", "plan_stop" (a share of the week's plan)
     "attempts": 3, "parallel": 2,             runs a job gets before it is the owner's; runs at once
     "merge": {"auto": "never",                "low": a proved, green, low-risk PR is merged without the owner
               "method": "squash", "max_lines": 400,
               "high_risk": ["**/migrations/**", "**/auth/**"]},     changes here always wait for the owner
     "watch_minutes": 60, "revert": "pr"}      how long main is watched after a merge; a red main is reverted by a PR
The gate in .claude/ship.json (breath.ship) is a check too, named `gate`: one place says what must pass.

Proof: each check's command, exit code, seconds and last lines, with the commit they ran on. A proof for another
commit is no proof. Checks run with the tokens taken out of the environment (the code under test is the worker's).
Risk is read from the change, not from what the worker says about it: HIGH when a path matches `high_risk`, when it
touches what steers the factory or the repo's own rules (ALWAYS below: the recipe, workflows, hooks, settings,
CLAUDE.md), when it is over `max_lines`, or when the repo names no check at all (nothing was proved).
Cost: 0 model calls. Standard library only.
"""
from __future__ import annotations

import fnmatch
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = next((p for p in HERE.parents if p.name == "loadout"), None)
sys.path[:0] = [str(HERE)] + ([str(LOADOUT / "kits")] if LOADOUT else [])
import hookkit  # noqa: E402

PORTS = {"gives": ["factory.json"], "needs": ["ship.json"]}
PROOF = "<!-- ghm-factory-proof {sha} -->"
NO_CAP = float("inf")      # a run spends what it needs unless the recipe says otherwise (Max, 2026-12-31)
DEFAULT = {"label": "factory", "setup": [], "checks": {}, "worker": {"max_usd": NO_CAP, "max_tokens": NO_CAP, "max_minutes": 45, "plan_stop": NO_CAP},
           "attempts": 3, "parallel": 2, "merge": {"auto": "never", "method": "squash", "max_lines": 400, "high_risk": []},
           "watch_minutes": 60, "revert": "pr"}
ALWAYS = (".claude/factory.json", ".claude/ship.json", ".claude/settings*.json", ".claude/hooks/**", ".github/**",
          ".githooks/**", "CLAUDE.md", "config/checks.txt")
SECRET = ("TOKEN", "SECRET", "PASSWORD", "API_KEY", "CREDENTIAL")
EACH = 1800            # seconds one check may run
TAIL = 12              # last lines of a check kept in the proof


def load(top: Path) -> dict:
    """The recipe in force: the file's values where they have the default's kind, the default elsewhere; the gate of
    .claude/ship.json added as the check `gate` when the recipe names none."""
    def read(name):
        try:
            got = json.loads((Path(top) / ".claude" / name).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return got if isinstance(got, dict) else {}

    def laid(given, default):
        if isinstance(default, dict) and default:
            given = given if isinstance(given, dict) else {}
            return {**{k: v for k, v in given.items() if k not in default}, **{k: laid(given.get(k), v) for k, v in default.items()}}
        if isinstance(default, float) and isinstance(given, int) and not isinstance(given, bool):
            return float(given)
        return given if type(given) is type(default) else default

    recipe = laid(read("factory.json"), DEFAULT)
    recipe["checks"] = {str(k): v for k, v in recipe["checks"].items() if isinstance(v, str) and v.strip()}
    gate = read("ship.json").get("gate")
    if isinstance(gate, str) and gate.strip() and gate not in recipe["checks"].values():
        recipe["checks"].setdefault("gate", gate)
    return recipe


def faults(top: Path) -> list:
    """What is wrong with the recipe as written: said, never silently mended."""
    path, out = Path(top) / ".claude" / "factory.json", []
    if not path.is_file():
        return ["no .claude/factory.json: every value is a default (run `factory_recipe.py init`)"]
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        return [f".claude/factory.json is not JSON ({error}): every value is a default"]
    raw = raw if isinstance(raw, dict) else {}
    out += [f"`{key}` is not a key of the recipe" + (" (it started a GitHub Actions workflow; Actions runs nothing since "
                                                      "2026-12-31: delete it)" if key == "ci" else "") for key in raw if key not in DEFAULT]
    out += [f"`{key}` has the wrong kind; the default is used" for key, value in DEFAULT.items()
            if key in raw and not isinstance(raw[key], (int, float) if isinstance(value, (int, float)) else type(value))]
    if (raw.get("merge") or {}).get("auto", "never") not in ("never", "low"):
        out.append('`merge.auto` is "never" or "low"; anything else is read as "never"')
    if not load(top)["checks"]:
        out.append("no check is named: nothing can be proved, so every change is HIGH risk and waits for you")
    return out


def detect(top: Path) -> dict:
    """A first recipe from what the repo shows. Only commands the repo itself names: a guess is left out."""
    top, setup, checks = Path(top), [], {}
    try:
        scripts = json.loads((top / "package.json").read_text(encoding="utf-8")).get("scripts") or {}
    except (OSError, ValueError, AttributeError):
        scripts = {}
    if scripts:
        runner = "pnpm" if (top / "pnpm-lock.yaml").is_file() else "yarn" if (top / "yarn.lock").is_file() else "npm"
        setup.append({"npm": "npm ci" if (top / "package-lock.json").is_file() else "npm install", "pnpm": "pnpm install --frozen-lockfile",
                      "yarn": "yarn install --frozen-lockfile"}[runner])
        for name, script in (("tests", "test"), ("lint", "lint"), ("types", "typecheck"), ("build", "build")):
            if script in scripts and "no test specified" not in str(scripts[script]):
                checks[name] = f"{runner} run {script}" if script != "test" else f"{runner} test"
    if (top / "Cargo.toml").is_file():
        checks.setdefault("tests", "cargo test")
    if (top / "go.mod").is_file():
        checks.setdefault("tests", "go test ./...")
    if (top / "pyproject.toml").is_file() or (top / "setup.py").is_file():
        text = (top / "pyproject.toml").read_text(encoding="utf-8", errors="replace") if (top / "pyproject.toml").is_file() else ""
        if "pytest" in text or (top / "tests").is_dir() or (top / "conftest.py").is_file():
            checks.setdefault("tests", "python -m pytest -q")
        if "[tool.ruff" in text:
            checks.setdefault("lint", "ruff check .")
    tests = sorted((top / "tests").glob("test_*.py")) if (top / "tests").is_dir() else []
    if tests and "tests" not in checks:       # no project file, and the test files say which runner they are written for
        heads = "\n".join(path.read_text(encoding="utf-8", errors="replace")[:4000] for path in tests[:20])
        if re.search(r"^\s*(import|from) pytest\b", heads, re.M):
            checks["tests"] = "python -m pytest -q"
        elif re.search(r"^\s*(import|from) unittest\b", heads, re.M):
            checks["tests"] = "python -m unittest discover -s tests" + (" -t ." if (top / "tests" / "__init__.py").is_file() else "")
    return {"label": "factory", "setup": setup, "checks": checks, "merge": {**DEFAULT["merge"]}}


def bare(env=None) -> dict:
    """The environment without anything that looks like a secret: the checks run the worker's code."""
    env = dict(os.environ if env is None else env)
    return {k: v for k, v in env.items() if not any(word in k.upper() for word in SECRET) and not k.startswith("GIT_")}


def prove(tree: Path, recipe: dict, each: int = EACH) -> dict:
    """Run setup, then every check, in `tree`. {"ok", "sha", "checks": [{name, cmd, code, secs, tail}], "red", "flaky"}.
    A check that fails is run once more before it is called red: a red proof buys a whole worker run to chase it, and
    a second run of the check costs no model at all (the first ticket on GitHub, 2026-12-24: a timing check failed on a
    one-sentence README change and passed on the same commit minutes later). The first failure is kept in the row and
    `flaky` names the check, so the change is graded high risk and the PR says what happened."""
    tree, rows = Path(tree), []
    sha = hookkit.git(tree, "rev-parse", "HEAD").strip()
    steps = [(f"setup {i + 1}", cmd) for i, cmd in enumerate(recipe.get("setup") or [])] + list(recipe["checks"].items())

    def once(name, cmd):
        began = time.time()
        try:
            done = subprocess.run(cmd, shell=True, cwd=str(tree), capture_output=True, text=True, encoding="utf-8",
                                  errors="replace", timeout=each, env=bare(), stdin=subprocess.DEVNULL)
            code, text = done.returncode, done.stdout + done.stderr
        except subprocess.TimeoutExpired:
            code, text = 124, f"timed out after {each} s"
        return {"name": name, "cmd": cmd, "code": code, "secs": round(time.time() - began, 1),
                "tail": "\n".join(text.strip().splitlines()[-TAIL:])[-1500:]}

    for name, cmd in steps:
        row = once(name, cmd)
        if row["code"] and not name.startswith("setup ") and row["code"] != 124:
            again = once(name, cmd)
            if not again["code"]:
                row = {**again, "secs": round(row["secs"] + again["secs"], 1), "first": {"code": row["code"], "tail": row["tail"][-400:]}}
        rows.append(row)
        if row["code"] and name.startswith("setup "):
            break                                     # nothing after a failed setup would mean anything
    failed = [r for r in rows if r["code"]]
    # the last line alone can be a summary ("VERIFY FAILED: speed") whose cause is a few lines up: the next run needs both
    red = "; ".join(f"{r['name']} failed (exit {r['code']}): {' | '.join(line.strip()[:200] for line in r['tail'].splitlines()[-4:] if line.strip()) or r['cmd']}"
                    for r in failed)
    return {"ok": not failed, "sha": sha, "checks": rows, "red": red[:900], "proved": bool(recipe["checks"]),
            "flaky": [r["name"] for r in rows if r.get("first")]}


def touched(tree: Path, base: str) -> list:
    """[(path, lines added + removed)] of the change from the merge base with `base` to HEAD."""
    out = []
    for line in hookkit.git(tree, "diff", "--numstat", f"{base}...HEAD").splitlines():
        added, removed, path = (line.split("\t") + ["", ""])[:3]
        out.append((path, (int(added) if added.isdigit() else 0) + (int(removed) if removed.isdigit() else 0)))
    return out


def under(path: str, pattern: str) -> bool:
    """A path against a glob where `**/` also stands for no folder at all (`**/auth/**` holds `auth/x.py`)."""
    forms = {pattern, pattern[3:] if pattern.startswith("**/") else pattern}
    return any(fnmatch.fnmatchcase(path, form) for form in forms)


def risk(files: list, recipe: dict, proof: dict | None = None) -> tuple:
    """("low" | "high", [why]) for a change [(path, lines)]. Read from the change itself; the worker has no say."""
    why = []
    steer = sorted(path for path, _ in files if any(under(path, pattern) for pattern in ALWAYS))
    named = sorted(path for path, _ in files if any(under(path, pattern) for pattern in recipe["merge"]["high_risk"]))
    lines = sum(count for _, count in files)
    if steer:
        why.append(f"it changes what steers the factory or the repo's rules: {', '.join(steer[:4])}")
    if named:
        why.append(f"the recipe names these paths high risk: {', '.join(named[:4])}")
    if lines > recipe["merge"]["max_lines"]:
        why.append(f"{lines} changed lines is over the recipe's {recipe['merge']['max_lines']}")
    if not recipe["checks"]:
        why.append("the recipe names no check, so nothing was proved")
    if proof is not None and not proof.get("ok"):
        why.append("its proof is red")
    if proof is not None and proof.get("flaky"):
        why.append(f"{', '.join(proof['flaky'])} failed once and passed when run again on the same commit")
    if not files:
        why.append("the change is empty")
    return ("high" if why else "low"), why


def block(proof: dict, grade: tuple) -> str:
    """The proof as the part of a PR body a person reads and the next look checks against the PR's head commit."""
    level, why = grade
    said = lambda r: ("FAILED (exit %d)" % r["code"] if r["code"] else                                           # noqa: E731
                      "passed on the second run (the first: exit %d)" % r["first"]["code"] if r.get("first") else "passed")
    rows = [f"| `{r['name']}` | `{r['cmd'][:60]}` | {said(r)} | {r['secs']} s |" for r in proof["checks"]]
    out = [PROOF.format(sha=proof["sha"]), f"### Proof (run by the factory on `{proof['sha'][:10]}`, not by the worker)", "",
           "| check | command | result | time |", "|---|---|---|---|", *(rows or ["| (none) | the recipe names no check | not proved | |"]), "",
           f"**Risk: {level.upper()}**" + (": " + "; ".join(why) if why else ": small, proved, and away from everything the recipe guards")]
    return "\n".join(out)


def vouched(body: str, sha: str) -> bool:
    """Does this PR body carry a proof for exactly this commit?"""
    return bool(sha) and PROOF.format(sha=sha) in (body or "")


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    verb = argv[0] if argv else ""
    top = Path(hookkit.git(Path.cwd(), "rev-parse", "--show-toplevel").strip() or Path.cwd())
    if verb == "init":
        path = top / ".claude" / "factory.json"
        if path.is_file():
            print(f"recipe: {path} is already there; not overwritten")
            return 0
        hookkit.put(path, json.dumps(detect(top), indent=1) + "\n")
        print(f"recipe: wrote {path}")
        verb = "show"
    if verb == "show":
        recipe = load(top)                      # no cap is null: JSON has no infinity, and null read back is the default
        recipe["worker"] = {k: None if v == NO_CAP else v for k, v in recipe["worker"].items()}
        print(json.dumps(recipe, indent=1))
        for fault in faults(top):
            print(f"recipe: {fault}")
        return 0
    if verb == "prove":
        proof = prove(top, load(top))
        base = argv[argv.index("--base") + 1] if "--base" in argv else ""
        print(json.dumps(proof, indent=1) if "--json" in argv else block(proof, risk(touched(top, base), load(top), proof) if base else ("high", ["no base was given to grade against"])))
        return 0 if proof["ok"] else 1
    if verb == "risk":
        base = argv[1] if len(argv) > 1 else "origin/HEAD"
        level, why = risk(touched(top, base), load(top))
        print(f"recipe: {level.upper()} risk" + "".join(f"\n  {line}" for line in why))
        return 0 if level == "low" else 1
    print(__doc__.split("\n\n")[1])
    return 0 if verb in ("", "-h", "--help") else 2


def selftest() -> int:
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        top = Path(tmp)
        git = lambda *args: hookkit.git(top, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *args)   # noqa: E731
        git("init", "-q", "-b", "main")
        (top / ".claude").mkdir()
        (top / "package.json").write_text('{"scripts": {"test": "node t.js", "lint": "eslint .", "build": "tsc"}}', encoding="utf-8")
        (top / "package-lock.json").write_text("{}", encoding="utf-8")
        found = detect(top)
        bad += ["detect did not read the repo's own scripts"] * (found["checks"] != {"tests": "npm test", "lint": "npm run lint", "build": "npm run build"}
                                                                 or found["setup"] != ["npm ci"])
        plain = Path(tempfile.mkdtemp())
        (plain / "tests").mkdir()
        (plain / "tests" / "__init__.py").write_text("", encoding="utf-8")
        (plain / "tests" / "test_one.py").write_text("import unittest\n", encoding="utf-8")
        bad += ["a repo whose tests are unittest files got no check (the first real try, 2026-12-24)"] * (
            detect(plain)["checks"] != {"tests": "python -m unittest discover -s tests -t ."})
        bad += ["a repo with no recipe did not say so"] * (not faults(top)[0].startswith("no .claude/factory.json"))
        ok, no = f'"{sys.executable}" -c "print(1)"', f'"{sys.executable}" -c "import os,sys; print(os.environ.get(\'GH_TOKEN\',\'none\')); sys.exit(3)"'
        (top / ".claude" / "factory.json").write_text(json.dumps({"checks": {"a": ok}, "attempts": "many", "odd": 1,
                                                                  "worker": {"max_usd": 2}, "merge": {"auto": "low", "high_risk": ["**/auth/**"]}}), encoding="utf-8")
        (top / ".claude" / "ship.json").write_text(json.dumps({"gate": no}), encoding="utf-8")
        recipe = load(top)
        bad += ["a value of the wrong kind was taken"] * (recipe["attempts"] != 3 or recipe["worker"]["max_usd"] != 2.0)
        bad += ["a missing key got no default"] * (recipe["merge"]["max_lines"] != 400 or recipe["worker"]["max_minutes"] != 45 or recipe["worker"]["max_tokens"] != NO_CAP)
        bad += ["ship.json's gate is not a check"] * (recipe["checks"].get("gate") != no)
        bad += ["the recipe's faults were not said"] * (sum("odd" in f or "attempts" in f for f in faults(top)) != 2)
        git("add", "-A")
        git("commit", "-q", "-m", "base")
        git("checkout", "-q", "-b", "job")
        (top / "auth").mkdir()
        (top / "auth" / "login.py").write_text("x = 1\n", encoding="utf-8")
        (top / "small.py").write_text("y = 2\n", encoding="utf-8")
        git("add", "-A")
        git("commit", "-q", "-m", "change")
        os.environ["GH_TOKEN"] = "selftest-not-a-token"
        try:
            proof = prove(top, recipe)
        finally:
            del os.environ["GH_TOKEN"]
        bad += ["a failing check did not make the proof red"] * (proof["ok"] or "gate failed (exit 3)" not in proof["red"])
        bad += ["a check saw a token"] * ("none" not in proof["checks"][-1]["tail"])
        bad += ["the proof is not for HEAD"] * (proof["sha"] != git("rev-parse", "HEAD").strip() or len(proof["sha"]) < 40)
        files = touched(top, "main")
        bad += ["the change was not read from git"] * (sorted(files) != [("auth/login.py", 1), ("small.py", 1)])
        level, why = risk(files, recipe)
        bad += ["a path the recipe guards was graded low"] * (level != "high" or "auth/login.py" not in why[0])
        green = {**proof, "ok": True}
        bad += ["a small proved change away from the guards was not low"] * (risk([("small.py", 1)], recipe, green)[0] != "low")
        bad += ["a change to the recipe itself was graded low"] * (risk([(".claude/factory.json", 1)], recipe, green)[0] != "high")
        bad += ["a change to a workflow was graded low"] * (risk([(".github/workflows/ci.yml", 2)], recipe, green)[0] != "high")
        bad += ["a change over max_lines was graded low"] * (risk([("small.py", 401)], recipe, green)[0] != "high")
        bad += ["a change with a red proof was graded low"] * (risk([("small.py", 1)], recipe, proof)[0] != "high")
        bad += ["a repo with no check was graded low"] * (risk([("small.py", 1)], {**recipe, "checks": {}}, green)[0] != "high")
        once = f'"{sys.executable}" -c "import os, sys; seen = os.path.exists(\'.seen\'); open(\'.seen\', \'w\').close(); sys.exit(0 if seen else 7)"'
        shaky = prove(top, {**recipe, "checks": {"shaky": once}})
        grade = risk([("small.py", 1)], recipe, shaky)
        bad += ["a check that failed once and passed when run again was called red, or its first failure was hidden"] * (
            not shaky["ok"] or shaky.get("flaky") != ["shaky"] or "passed on the second run" not in block(shaky, grade))
        bad += ["a change whose proof needed a second run was graded low"] * (grade[0] != "high")
        text = block(proof, (level, why))
        bad += ["the proof block does not vouch for its commit"] * (not vouched(text, proof["sha"]) or vouched(text, "0" * 40) or vouched(text, ""))
        bad += ["the proof block hides the failed check"] * ("FAILED (exit 3)" not in text or "Risk: HIGH" not in text)
    return hookkit.report("factory recipe", bad)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
