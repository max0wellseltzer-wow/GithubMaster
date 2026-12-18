"""guide.brace: a prompt that matches a brace (a short thinking scaffold in .claude/braces/) is handed its steps.

    python -B install.py <repo>          copies guide_brace.py and hookkit.py to .claude/hooks/, wires the hook,
                                         and puts the starter braces in <repo>/.claude/braces/
    python -B install.py --selftest

Why: a model derives its route afresh at every task, and a small one derives a worse route; steps that already worked
cost a few hundred bytes to hand over. brain has had this since its fractal-memory (fz.py brace, prompt_brace.py)
and Max asked on 2026-12-04 to "focus a little more on harnessing bracing and enhancing" Claude, "all models":
this makes brain's brace a piece any workspace can take. The text names no model, so every model gets the same route.

The starters (braces/ beside this file): fix-bug is brain's own; edit-many comes from the closed brace.recipes
(PR 238); review-change is new here; rules-ledger and rule-sweep are the spark layer's. Cut 2026-12-18 (Max: rules to
the bone): prove-first, read-big, resume-long, find-code and add-feature said again what a preset line, the state
packet or the graph map already say (find-code said grep first, against the graph map). A brace that is already in the repo is never written over, so a brace its owner changed stays changed and
running this again only adds the starters that are missing. Braces are the owner's: tracked files, edited by hand.

Cost every session: nothing at start. One hook run per prompt (UserPromptSubmit), which reads the braces folder;
silent unless a prompt holds 2 of a brace's @when words, then at most 900 bytes.
Measured: not measured. Whether a brace changes what a model does, and for which model, has no bench row yet.
Stacks on anything. Safe to run again.
"""

import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def seed(repo: Path) -> list[str]:
    """Copy each starter the repo does not have. Returns the names it added."""
    folder = repo / ".claude" / "braces"
    folder.mkdir(parents=True, exist_ok=True)
    added = []
    for brace in sorted((HERE / "braces").glob("*.brace")):
        if not os.path.lexists(folder / brace.name):    # a link that points nowhere is still the owner's
            shutil.copyfile(brace, folder / brace.name)
            added.append(brace.stem)
    return added


def install(repo: Path) -> list[str]:
    settings_merge.kit(HERE, repo, "guide_brace.py", {'UserPromptSubmit': ''}, "--hook")
    return seed(repo)


def selftest() -> int:
    import json
    import subprocess
    sys.path[:0] = [str(HERE), str(next(p for p in HERE.parents if p.name == "kits"))]
    import hookkit as kit
    repo = kit.sandbox()
    first = install(repo)
    mine = repo / ".claude" / "braces" / "fix-bug.brace"
    mine.write_text("@when bug fix\n@do my own way\n", encoding="utf-8")
    (repo / ".claude" / "braces" / "edit-many.brace").unlink()
    again = install(repo)
    hook = repo / ".claude" / "hooks" / "guide_brace.py"

    def ask(prompt: str) -> str:
        out = subprocess.run([sys.executable, "-S", "-B", str(hook), "--hook"], capture_output=True, text=True,
                             input=json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": str(repo), "prompt": prompt}),
                             encoding="utf-8").stdout
        return json.loads(out)["hookSpecificOutput"]["additionalContext"] if out.strip() else ""

    names = sorted(p.stem for p in (HERE / "braces").glob("*.brace"))
    bad = [f"the first run added {first}, not every starter"] * (first != names)
    bad += [f"the second run added {again}, not only the missing one"] * (again != ["edit-many"])
    bad += ["a brace its owner changed was written over"] * ("my own way" not in mine.read_text(encoding="utf-8"))
    bad += ["the installed hook did not give the owner's brace"] * ("my own way" not in ask("fix this bug"))
    for prompt, name in (("rename it across files", "edit-many"), ("review the diff of this pr", "review-change")):
        bad += [f"{prompt!r} did not call {name}: {ask(prompt)[:60]!r}"] * (f"[guide.brace {name}]" not in ask(prompt))
    for quiet in ("thanks", "where do I paste this", "write a note about lunch", "add it to the list"):
        bad += [f"a starter spoke on {quiet!r}"] * bool(ask(quiet))
    for brace in (HERE / "braces").glob("*.brace"):
        text = brace.read_text(encoding="utf-8")
        bad += [f"{brace.name} lacks {tag}" for tag in ("@when ", "@do ", "@check ", "@stop ") if f"\n{tag}" not in "\n" + text]
    shown = subprocess.run([sys.executable, "-S", "-B", str(hook), "fix", "the", "bug"], cwd=repo, capture_output=True, text=True)
    bad += ["the command line form did not print the brace"] * (shown.returncode != 0 or "my own way" not in shown.stdout)
    none = subprocess.run([sys.executable, "-S", "-B", str(hook), "paint", "the", "fence"], cwd=repo, capture_output=True, text=True)
    bad += ["the command line form found a brace for nothing"] * (none.returncode != 1)
    return kit.report("guide.brace install", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    added = install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("guide.brace installed" + (f" (starters added: {', '.join(added)})" if added else ""))
