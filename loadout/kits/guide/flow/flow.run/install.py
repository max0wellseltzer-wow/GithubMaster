"""Work each block of a flow plan as one burst: a helper given only that block's brief (the flow skill).

    python <GithubMaster>/loadout/kits/guide/flow/flow.run/install.py <repo>
    python install.py --selftest

Why: Max, 2026-12-11: "Claude will think and feel about one thing ... in one burst, and then a hook will be in
charge of making sure the other burst is coordinated". Stratagem 2 of the flow protocol. flow.split cuts a big ask
into flow/plan.md; this runs it, one Agent call per block, each started clean with only its brief.
Writes .claude/hooks/flow_run.py (with flow_split.py, whose plan reader it uses, and hookkit.py) and one skill,
.claude/skills/flow/SKILL.md. No hook is wired: flow_split.py is copied only as a library; flow.split wires it.
Cost every session: the skill's name and one sentence in the skill list; the rest is read only when it is used.
Measured: not measured. Stacks on anything. Safe to run again.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

FOLDER = ".claude/skills/flow"
RUN = "python -B .claude/hooks/flow_run.py"
SKILL = f"""---
name: flow
description: Work a split ask (flow/plan.md) one block at a time, each block as one helper burst started with only its brief. Use when flow/plan.md exists, or the owner says flow.
---
The plan is flow/plan.md (flow.split makes it: 3-7 blocks, each with out, check, effort).
Loop until it prints ALL DONE:
1. `{RUN} next` prints the next block's brief: the ask, the map, the block, what the last block handed back.
2. Give that brief, word for word and nothing else, to ONE Agent call. Add no summary of this conversation:
   the clean start is the point.
3. Read what it hands back. Run the block's check yourself; if it fails, send the same brief once more with the
   failure under it.
4. `{RUN} done <n> "<what it made, what the check said, what the next block should push on>"`
5. Tell the owner one line: B<n> <subject>: done, check <passed/failed>.
`{RUN} status` shows where the flow stands. `{RUN} brief <n>` reprints one brief.
The helper does the work; you keep the thread between bursts. Never work two blocks in one burst.
"""


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    settings_merge.place(HERE.parent / "flow.split", repo, "flow_split.py")
    settings_merge.place(HERE, repo, "flow_run.py")
    settings_merge.place(HERE.parents[2], repo, "hookkit.py")
    dest = repo / FOLDER
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "SKILL.md").write_text(SKILL, encoding="utf-8", newline="\n")


def selftest() -> int:
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    install(repo)
    install(repo)
    hooks = repo / ".claude" / "hooks"
    bad += [f"{n} not copied" for n in ("flow_run.py", "flow_split.py", "hookkit.py") if not (hooks / n).is_file()]
    bad += ["no SKILL.md"] * (not (repo / FOLDER / "SKILL.md").is_file())
    settings = repo / ".claude" / "settings.json"
    wired = json.loads(settings.read_text(encoding="utf-8")).get("hooks", {}) if settings.is_file() else {}
    bad += ["a hook was wired"] * bool(wired)
    (repo / "flow").mkdir()
    (repo / "flow" / "plan.md").write_text("# Flow: t\n" + "".join(
        f"## B{n} s{n}\nout: o\ncheck: c\neffort: low\n" for n in (1, 2, 3)), encoding="utf-8")
    ran = subprocess.run([sys.executable, "-B", str(hooks / "flow_run.py"), "next"], cwd=repo, capture_output=True, text=True)
    bad += [f"the copied flow_run.py did not run: {ran.stdout[-200:]}{ran.stderr[-300:]}"] * (
        not ran.stdout.startswith("FLOW BURST B1 of 3: s1"))
    bad += settings_merge.unmade_repo(Path(__file__))
    for item in bad:
        print("  " + item)
    print("FLOW RUN INSTALL FAILED" if bad else "FLOW RUN INSTALL OK (3 files, 1 skill, no hook)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("flow.run installed")
