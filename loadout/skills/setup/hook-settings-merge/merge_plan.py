"""merge_plan - what an append-only change to a repo's .claude/settings.json would add, and the change itself on --apply.

    python -B <GithubMaster>/loadout/skills/setup/hook-settings-merge/merge_plan.py <repo> <spec.json>          # plan only
    python -B <GithubMaster>/loadout/skills/setup/hook-settings-merge/merge_plan.py <repo> <spec.json> --apply  # writes
    python -B <GithubMaster>/loadout/skills/setup/hook-settings-merge/merge_plan.py --selftest

spec.json is one object with any of: "hooks" (event -> list of hook groups), "deny" and "ask" (lists of rules).
These are the three arguments of settings_merge.merge(). Nothing is ever removed. The plan runs the same merge
on a copy, so the repo is not touched. --apply first keeps the old file in a new folder and prints its path.
Standard library only; settings_merge does the work.
"""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

LOADOUT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(LOADOUT))
import settings_merge  # noqa: E402

FILE = Path(".claude") / "settings.json"
KEYS = {"hooks", "deny", "ask"}


def read_settings(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig")) if path.is_file() else {}


def summary(before: dict, after: dict) -> list[str]:
    """One line per change: each new rule, each event whose hook groups changed, and the owner's name if it changed."""
    lines = []
    for kind in ("deny", "ask"):
        old = before.get("permissions", {}).get(kind, [])
        lines += [f"+ {kind}: {rule}" for rule in after.get("permissions", {}).get(kind, []) if rule not in old]
    old_hooks, new_hooks = before.get("hooks", {}), after.get("hooks", {})
    for event in sorted(new_hooks):
        if new_hooks[event] != old_hooks.get(event, []):
            lines.append(f"+ hooks {event}: {len(old_hooks.get(event, []))} -> {len(new_hooks[event])} groups")
    if before.get("env", {}).get("GHM_OWNER") != after.get("env", {}).get("GHM_OWNER") and "GHM_OWNER" in after.get("env", {}):
        lines.append("+ env: GHM_OWNER (this PC's owner name)")
    return lines


def preview(repo: Path, spec: dict) -> tuple[dict, dict]:
    """Run the merge on a copy of the file; the repo is not written."""
    before = read_settings(repo / FILE)
    with tempfile.TemporaryDirectory() as tmp:
        if (repo / FILE).is_file():
            (Path(tmp) / ".claude").mkdir()
            shutil.copyfile(repo / FILE, Path(tmp) / FILE)
        after = settings_merge.merge(Path(tmp), spec.get("hooks"), spec.get("deny"), spec.get("ask"))
    return before, after


def apply_merge(repo: Path, spec: dict) -> tuple[dict, dict, Path | None]:
    """The real merge. The old file is copied to a new folder first; its path is returned."""
    old = None
    if (repo / FILE).is_file():
        old = Path(tempfile.mkdtemp(prefix="settings-before-")) / "settings.json"
        shutil.copyfile(repo / FILE, old)
    before = read_settings(repo / FILE)
    settings_merge.merge(repo, spec.get("hooks"), spec.get("deny"), spec.get("ask"))
    return before, read_settings(repo / FILE), old


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if len(argv) < 2 or argv[0].startswith("-"):
        print(__doc__)
        return 2
    repo, spec_file = Path(argv[0]), Path(argv[1])
    if not repo.is_dir():
        print(f"REFUSED: {repo} is not a folder")
        return 2
    spec = json.loads(spec_file.read_text(encoding="utf-8-sig"))
    if set(spec) - KEYS:
        print("REFUSED: unknown keys " + ", ".join(sorted(set(spec) - KEYS)) + " (allowed: hooks, deny, ask)")
        return 2
    if "--apply" not in argv:
        before, after = preview(repo, spec)
        print("\n".join(summary(before, after)) or "PLAN: nothing new: every entry is already there")
        print("PLAN ONLY: nothing was written. Ask the owner before --apply.")
        return 0
    before, after, old = apply_merge(repo, spec)
    print("\n".join(summary(before, after)) or "APPLIED: nothing new: every entry was already there")
    print(f"APPLIED to {repo / FILE}. The old file is at {old or '(there was none)'}")
    return 0


def selftest() -> int:
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        (repo / ".claude").mkdir()
        (repo / FILE).write_text(json.dumps({"permissions": {"deny": ["Bash(rm -rf *)"]}}), encoding="utf-8")
        spec_file = repo / "spec.json"
        spec = {"deny": ["Bash(git push --force*)"],
                "hooks": {"SessionStart": [{"matcher": "", "hooks": [{"type": "command", "command": "python -B x.py"}]}]}}
        spec_file.write_text(json.dumps(spec), encoding="utf-8")
        untouched = (repo / FILE).read_text(encoding="utf-8")
        before, after = preview(repo, spec)
        if (repo / FILE).read_text(encoding="utf-8") != untouched:
            bad.append("the plan wrote to the repo")
        if not any("git push --force" in line for line in summary(before, after)):
            bad.append("the plan did not list the new deny rule")
        apply_merge(repo, spec)
        if "Bash(git push --force*)" not in read_settings(repo / FILE)["permissions"]["deny"]:
            bad.append("--apply did not write the deny rule")
        before, after, _ = apply_merge(repo, spec)
        if summary(before, after):
            bad.append("a second apply was not a no-op")
    print("\n".join(bad) or "selftest: ok (plan writes nothing, apply adds once, a second apply adds nothing)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
