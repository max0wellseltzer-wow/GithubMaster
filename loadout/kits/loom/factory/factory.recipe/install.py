"""factory.recipe: The factory's recipe: one file per repo names the checks that code (never the worker) runs after every run, and grades each change low or high risk before anything may merge.

    python -B install.py <repo>          copies factory_recipe.py to <repo>/.claude/hooks/ and writes a first
                                         .claude/factory.json from what the repo shows; safe to run twice
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works

Why: "proof, not promises" is the second of the five promises of the factory Max asked to outdo (2026-12-23), and
the one a model breaks most: it says done while CI is red. GithubMaster's own article 1 is "Claim only what you
checked". So the checks are not the worker's to run or to report: factory_recipe.py runs them on the commit the
worker left, with the tokens out of the environment, and the PR carries that proof with the commit it is for.
Whether a change may merge without the owner is read from the change (paths, size, whether anything was proved),
after the 2026-11-16 software-factory note: "Auto-merge only low-risk changes, and require human review for changes
to APIs or security". A change to the recipe, a workflow, a hook or CLAUDE.md is never low.
What it adds: .claude/hooks/factory_recipe.py, .claude/hooks/hookkit.py, and .claude/factory.json when there is none
(an existing recipe is never touched). `merge.auto` starts as "never": merging without the owner is the owner's switch.
Cost every session: 0 at start, 0 hook runs, 0 model calls. Measured: not measured.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path[:0] = [str(G), str(HERE)]
import settings_merge  # noqa: E402
import factory_recipe  # noqa: E402


def install(repo: Path) -> list:
    repo = Path(repo).resolve()
    recipe = repo / ".claude" / "factory.json"
    settings_merge.ready(repo, ".claude/factory.json")          # asked before the first write: all of it or none
    settings_merge.place(G / "kits", repo, "hookkit.py")
    said = [f"command    {settings_merge.place(HERE, repo, 'factory_recipe.py')}"]
    if recipe.is_file():
        said.append(f"kept       {recipe} (yours; not overwritten)")
    else:
        settings_merge.swap_in(recipe, json.dumps(factory_recipe.detect(repo), indent=1) + "\n")
        said.append(f"recipe     {recipe}")
    return said + [f"fault      {fault}" for fault in factory_recipe.faults(repo)]


def selftest() -> int:
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    (repo / "go.mod").write_text("module x\n", encoding="utf-8")
    first = install(repo)
    recipe = repo / ".claude" / "factory.json"
    bad += ["no first recipe was written"] * (not recipe.is_file() or not first[1].startswith("recipe"))
    wrote = json.loads(recipe.read_text(encoding="utf-8")) if recipe.is_file() else {}
    bad += ["the first recipe does not hold the repo's own check"] * (wrote.get("checks") != {"tests": "go test ./..."})
    bad += ["a first recipe merges without the owner"] * ((wrote.get("merge") or {}).get("auto") != "never")
    recipe.write_text('{"checks": {"mine": "true"}}', encoding="utf-8")
    second = install(repo)
    bad += ["an existing recipe was overwritten"] * ("mine" not in recipe.read_text(encoding="utf-8") or not second[1].startswith("kept"))
    bad += ["install wrote settings (it must not)"] * (repo / ".claude" / "settings.json").exists()
    ran = subprocess.run([sys.executable, "-B", str(repo / ".claude" / "hooks" / "factory_recipe.py"), "show"], cwd=repo,
                         capture_output=True, text=True)
    bad += [f"the installed copy does not show the recipe: {(ran.stdout + ran.stderr).strip()[-200:]}"] * ('"mine": "true"' not in ran.stdout)
    ran = subprocess.run([sys.executable, "-B", str(HERE / "factory_recipe.py"), "--selftest"], capture_output=True, text=True)
    bad += [f"factory_recipe.py selftest: {ran.stdout.strip()[-300:]}"] * (ran.returncode != 0)
    bad += settings_merge.unmade_repo(Path(__file__))
    for item in bad:
        print("  " + item)
    print("factory.recipe FAILED" if bad else "factory.recipe OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    for line in install(settings_merge.repo_arg(sys.argv[1:], __doc__)):
        print(line)
