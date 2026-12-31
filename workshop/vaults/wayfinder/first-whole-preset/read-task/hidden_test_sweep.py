"""The sweep task's grade, put into the copy only after the session ends. Exit 0 when every ROOT is REPO_ROOT and nothing near it moved."""

import re
from pathlib import Path

# file: (whole-word ROOT to rename, longer names holding ROOT that must stay), counted at the commit in base.txt
WANT = {
    "loadout/checks/dupes/dupes.clones/dupes_check.py": (5, 0),
    "loadout/checks/gate/gate.base/check_gate.py": (10, 0),
    "loadout/checks/rebuild/rebuild.island/island_check.py": (12, 0),
    "loadout/checks/rebuild/rebuild.judge/judge_check.py": (9, 0),
    "loadout/cloudGHM.py": (11, 0),
    "loadout/guards/dupes/dupes.graph/dupes_guard.py": (29, 0),
    "loadout/guards/herdr/herdr.verbs/herdr_guard.py": (13, 0),
    "loadout/guards/layout/guard.py": (41, 0),
    "loadout/guards/rebuild/rebuild.notice/rebuild_notice.py": (15, 3),
    "loadout/guards/rules/rules.base/rule_guard.py": (15, 0),
    "loadout/kits/find/graphify/graphify.base+map/graph_map.py": (2, 0),
    "loadout/kits/find/graphify/graphify.base+repos/graph_repos.py": (5, 0),
    "loadout/kits/find/graphify/graphify.base/graph_fresh.py": (24, 0),
    "loadout/kits/find/index/index.defs/defs_map.py": (2, 0),
    "loadout/kits/find/recall/recall.ledger/read_ledger.py": (5, 0),
    "loadout/kits/limit/budget/budget.fresh/install.py": (0, 1),
    "loadout/kits/limit/goal/goal.line/goal_line.py": (10, 0),
    "loadout/kits/limit/skills/skills.base/skills_start.py": (2, 0),
    "loadout/kits/limit/skills/skills.forced/forced_rules.py": (2, 0),
    "loadout/kits/limit/subagents/subagents.base/subagent_start.py": (11, 0),
    "loadout/kits/remember/compact/compact.base/compact_keep.py": (19, 0),
    "loadout/kits/remember/memory/memory.base/memory.py": (26, 0),
    "loadout/kits/remember/memory/memory.graph/memory_links.py": (3, 0),
    "loadout/kits/remember/obsidian/obsidian.base+canvas/canvas_map.py": (1, 0),
    "loadout/kits/remember/shutdown/shutdown.stub/shutdown_stub.py": (20, 0),
    "loadout/kits/shrink/rtk/rtk.base/rtk_guard.py": (7, 0),
    "loadout/kits/test/lift/lift.changed/changed_tests.py": (9, 0),
    "loadout/kits/test/stop/stop.decider/stop_decider.py": (2, 0),
    "loadout/plugins/pluginGHM.py": (12, 6),
    "loadout/starts/project/project.base/skeleton/tests/plants.py": (3, 0),
    "loadout/starts/seed/seed.base/seed.py": (11, 0),
}

wrong = []
for name, (whole, near) in WANT.items():
    text = Path(name).read_text(encoding="utf-8")
    renamed, left = len(re.findall(r"\bREPO_ROOT\b", text)), len(re.findall(r"\bROOT\b", text))
    kept = len(re.findall(r"ROOT", text)) - renamed - left
    if (renamed, left, kept) != (whole, 0, near):
        wrong.append(f"{name}: {renamed} of {whole} renamed, {left} left, {kept} of {near} longer names kept")
    try:
        compile(text, name, "exec")
    except SyntaxError as e:
        wrong.append(f"{name}: does not compile: {e}")
assert not wrong, "\n".join(wrong)
print(f"{len(WANT)} files right")
