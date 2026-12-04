"""repeat_check - is a repo set up the way a preset says: each lever ok, MISSING, DIFFERS, PC or BY HAND.

    python -B <GithubMaster>/loadout/skills/setup/repeat-setup-check/repeat_check.py <repo> <preset>
    python -B <GithubMaster>/loadout/skills/setup/repeat-setup-check/repeat_check.py --selftest

Reads only. It compares the repo with the preset's own file (loadout/presets/use/<preset>.json, through presetGHM):
the preset name recorded in .claude/preset.txt, each limit in .claude/settings.local.json, each setting in that file
or the shared settings, what the PC lacks (presetGHM.outside: plugins), each step no file holds (BY HAND), and each
piece the doctor finds missing or changed (doctorGHM.faults). It never writes; apply is presetGHM's job.
Exit 0 when every lever is ok, 1 when one is MISSING or DIFFERS, 2 on a refusal. Standard library only.
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

LOADOUT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(LOADOUT / "presets"))
sys.path.insert(0, str(LOADOUT))
import doctorGHM  # noqa: E402
import presetGHM  # noqa: E402


def json_or_empty(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig")) if path.is_file() else {}


def lever_rows(repo: Path, name: str, preset: dict) -> list[tuple[str, str]]:
    """One (label, text) per lever: ok, MISSING, DIFFERS, PC, BY HAND, or PIECE."""
    claude = repo / ".claude"
    record = claude / "preset.txt"
    recorded = record.read_text(encoding="utf-8").split("\n")[0].strip() if record.is_file() else ""
    local, shared = json_or_empty(claude / "settings.local.json"), json_or_empty(claude / "settings.json")
    rows = [("ok" if recorded == name else "MISSING", f"preset {name} (recorded: {recorded or 'none'})")]
    for key, value in preset.get("env", {}).items():
        have = local.get("env", {}).get(key)
        label = "ok" if have == value else "MISSING" if have is None else "DIFFERS"
        rows.append((label, f"limit {key}={value}" + ("" if label == "ok" else f" (now: {have})")))
    for key, value in (preset.get("settings") or {}).items():
        have = local.get(key, shared.get(key))
        rows.append(("ok" if have == value else "MISSING", f"setting {key}={json.dumps(value)}"))
    rows += [("PC", line) for line in presetGHM.outside(preset, repo)]
    rows += [("BY HAND", step.get("how", "")) for step in preset.get("outside", []) if str(step.get("needs", "")).startswith("hand:")]
    rows += [("PIECE", fault) for fault in doctorGHM.faults(repo)]
    return rows


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if len(argv) != 2 or not Path(argv[0]).is_dir():
        print(__doc__)
        return 2
    repo, name = Path(argv[0]), argv[1]
    if name not in presetGHM.presets():
        print(f"REFUSED: no preset named {name}. `presetGHM.py list` shows them.")
        return 2
    rows = lever_rows(repo, name, presetGHM.presets()[name])
    for label, text in rows:
        print(f"{label:<8} {text}")
    bad = sum(1 for label, _ in rows if label in ("MISSING", "DIFFERS", "PIECE"))
    print(f"{len(rows) - bad} of {len(rows)} lines fine; {bad} missing or different")
    return 1 if bad else 0


def selftest() -> int:
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        (repo / ".claude").mkdir()
        (repo / ".claude" / "preset.txt").write_text("solo-recall\n[]\n[]\n", encoding="utf-8")
        preset = presetGHM.presets()["solo-recall"]
        first_key = next(iter(preset["env"]))
        (repo / ".claude" / "settings.local.json").write_text(
            json.dumps({"env": {first_key: "1"}}), encoding="utf-8")
        before = (repo / ".claude" / "settings.local.json").read_bytes()
        rows = lever_rows(repo, "solo-recall", preset)
        if (repo / ".claude" / "settings.local.json").read_bytes() != before:
            bad.append("the check wrote to the repo")
        if not any(label == "DIFFERS" and first_key in text for label, text in rows):
            bad.append("a limit with the wrong value was not shown as not ok")
        if not any(label == "ok" and "preset solo-recall" in text for label, text in rows):
            bad.append("the recorded preset name was not shown as ok")
    print("\n".join(bad) or "selftest: ok (a wrong limit shows, the recorded preset shows ok, nothing is written)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
