"""One owner for start text: fold every SessionStart hook under one runner with one byte budget and a resume diet.

    python "<GithubMaster>/loadout/kits/shrink/briefs/briefs.base/install.py" <repo> [--budget <bytes>]
    python "<GithubMaster>/loadout/kits/shrink/briefs/briefs.base/install.py" <repo> --undo
    python "<GithubMaster>/loadout/kits/shrink/briefs/briefs.base/install.py" --selftest

The Deep Work report's rank-7 piece (workshop/vaults/sources/research/2026-11-20_deep-work-for-ai-workflows/).
It moves every SessionStart hook in <repo>/.claude/settings.json into <repo>/.claude/briefs.json, in a fixed
order (stable text first, changing text last), and wires .claude/hooks/briefs.py in their place: what it does
at a start is in that file's docstring. settings.local.json is not touched.

Unlike other installers it takes other pieces' hooks out of settings.json, so it is made to be undone: --undo
puts every folded hook back as its own entry and removes briefs.json and its own hook. Put it LAST in a stack:
a piece installed after it adds its start hook beside the runner, outside the budget; running this again folds
it in. Safe to run again. In no stack: its saving is unmeasured (`benchGHM.py --stack ... briefs.base` reports
the start bytes).
"""

import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

SCRIPT = "briefs.py"
STABLE = ("rule_guard", "guard", "fractal_rules", "fractal", "graph_map")          # same text every start: first
CHANGING = ("graph_fresh", "rtk_guard", "memory", "goal_line", "capsule_date", "doctorGHM", "readyGHM",
            "state_packet", "shutdown_stub")                                         # what moves: last, the newest at the end


def rank(part: dict) -> tuple:
    found = re.findall(r"([\w.-]+)\.py\b", part["command"])       # the script a hook runs, as briefs.py names it
    stem = found[0] if found else ""
    for at, names in ((0, STABLE), (2, CHANGING)):
        if stem in names:
            return at, names.index(stem)
    return 1, 0


def settings_of(repo: Path) -> tuple:
    target = repo / ".claude" / "settings.json"
    return target, json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}


def install(repo: Path, budget: int = 0) -> dict:
    repo = settings_merge.repo_folder(repo).resolve()
    target, settings = settings_of(repo)
    parts_file = repo / ".claude" / "briefs.json"
    held = json.loads(parts_file.read_text(encoding="utf-8")) if parts_file.is_file() else {"budget": 9000, "parts": []}
    seen = {(p["command"], p.get("matcher", "")) for p in held["parts"]}
    for group in settings.get("hooks", {}).get("SessionStart", []):
        for hook in group.get("hooks", []):
            line = hook.get("command", "")
            if SCRIPT in line or (line, group.get("matcher", "")) in seen:
                continue
            seen.add((line, group.get("matcher", "")))
            held["parts"].append({"command": line, "matcher": group.get("matcher", ""),
                                  **({"timeout": hook["timeout"]} if hook.get("timeout") else {})})
    held["parts"].sort(key=rank)                     # sort is stable: unranked parts keep their order
    held["budget"] = budget or held.get("budget") or 9000
    parts_file.parent.mkdir(parents=True, exist_ok=True)
    parts_file.write_text(json.dumps(held, indent=2) + "\n", encoding="utf-8")
    settings.setdefault("hooks", {}).pop("SessionStart", None)
    settings_merge.save(target, settings)
    settings_merge.kit(HERE, repo, SCRIPT, {"SessionStart": ""})
    return held


def undo(repo: Path) -> int:
    """Every folded hook back as its own SessionStart entry; briefs.json and the runner's hook gone."""
    repo = Path(repo).resolve()
    parts_file = repo / ".claude" / "briefs.json"
    held = json.loads(parts_file.read_text(encoding="utf-8")) if parts_file.is_file() else {"parts": []}
    settings_merge.unhook(repo, f".claude/hooks/{SCRIPT}")
    target, settings = settings_of(repo)
    settings.setdefault("hooks", {}).setdefault("SessionStart", []).extend(
        {**({"matcher": p["matcher"]} if p.get("matcher") else {}),
         "hooks": [{"type": "command", "command": p["command"], **({"timeout": p["timeout"]} if p.get("timeout") else {})}]}
        for p in held["parts"])
    settings_merge.save(target, settings)
    parts_file.unlink(missing_ok=True)
    return len(held["parts"])


def selftest() -> int:
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp(prefix="briefs-"))
    subprocess.run(["git", "init", "-q"], cwd=repo, capture_output=True)
    hooks = repo / ".claude" / "hooks"
    hooks.mkdir(parents=True)
    (repo / "packet.txt").write_text("PACKET one", encoding="utf-8")
    scripts = {"state_packet": "import json,pathlib,os;print(json.dumps({'hookSpecificOutput':{'hookEventName':'SessionStart',"
                               "'additionalContext':pathlib.Path(os.environ['CLAUDE_PROJECT_DIR'],'packet.txt').read_text()}}))",
               "fractal": "print('CARD stable')",
               "after": "print('AFTER COMPACT')",
               "big": "print('B' * 400)"}
    for stem, code in scripts.items():
        (hooks / f"{stem}.py").write_text(code + "\n", encoding="utf-8")
    run = lambda stem: f'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/{stem}.py"'  # noqa: E731
    settings_merge.merge(repo, {"SessionStart": [{"hooks": [{"type": "command", "command": run("state_packet")}]},
                                                 {"hooks": [{"type": "command", "command": run("fractal")}]},
                                                 {"matcher": "compact", "hooks": [{"type": "command", "command": run("after")}]}]})
    install(repo)
    install(repo)
    _, settings = settings_of(repo)
    starts = settings["hooks"].get("SessionStart", [])
    held = json.loads((repo / ".claude" / "briefs.json").read_text(encoding="utf-8"))
    bad += ["SessionStart does not hold the runner alone"] * (len(starts) != 1 or SCRIPT not in json.dumps(starts))
    bad += ["two installs did not fold each hook once"] * (len(held["parts"]) != 3)
    bad += ["the stable card is not ordered before the packet"] * (
        [Path(p["command"].split('"')[1]).stem for p in held["parts"]] != ["fractal", "after", "state_packet"])

    def start(source: str, session: str = "s1") -> str:
        done = subprocess.run([sys.executable, "-S", "-B", str(hooks / SCRIPT)], cwd=repo, capture_output=True, text=True,
                              input=json.dumps({"hook_event_name": "SessionStart", "source": source, "session_id": session,
                                                "cwd": str(repo)}), env={**__import__("os").environ, "CLAUDE_PROJECT_DIR": str(repo)})
        try:
            return json.loads(done.stdout)["hookSpecificOutput"]["additionalContext"] if done.stdout.strip() else ""
        except (ValueError, KeyError):
            return "BAD OUTPUT: " + done.stdout + done.stderr

    first = start("startup")
    bad += ["a fresh start did not show the card, then the packet"] * (not (
        "CARD stable" in first and "PACKET one" in first and first.index("CARD") < first.index("PACKET")))
    bad += ["a part matched to compact was shown at a fresh start"] * ("AFTER COMPACT" in first)
    bad += ["after a compaction the compact-only part was not shown"] * ("AFTER COMPACT" not in start("compact", "s2"))
    bad += ["a resume with nothing changed repeated the start text"] * (start("resume") != "")
    (repo / "packet.txt").write_text("PACKET two", encoding="utf-8")
    again = start("resume")
    bad += ["a resume did not show only the part that changed"] * ("PACKET two" not in again or "CARD" in again)
    settings_merge.merge(repo, {"SessionStart": [{"hooks": [{"type": "command", "command": run("big")}]}]})
    install(repo, budget=300)
    small = start("startup", "s3")
    bad += ["a hook added after the install was not folded in by a second run"] * (
        len(settings_of(repo)[1]["hooks"]["SessionStart"]) != 1)
    bad += ["the part over the budget was not left out whole and named"] * ("B" * 400 in small or "big" not in small)
    bad += ["the parts under the budget were dropped with it"] * ("CARD stable" not in small or "PACKET two" not in small)
    sys.path.insert(0, str(HERE))
    import briefs  # noqa: E402
    bad += ["a part's name is not its script, else its first word, else ?"] * (
        briefs.name("python x/state_packet.py --a") != "state_packet" or briefs.name("echo hi") != "echo" or briefs.name("") != "?")
    bad += ["the default budget is not 9000"] * (held["budget"] != 9000)
    bad += ["only the matched part keeps a matcher"] * ([p.get("matcher") for p in held["parts"]] != ["", "compact", ""])
    bad += ["a part no list names does not sit between stable and changing text"] * (
        rank({"command": run("zzz")}) != (1, 0) or rank({"command": run("fractal")})[0] != 0 or rank({"command": run("state_packet")})[0] != 2)
    shown = subprocess.run([sys.executable, "-S", "-B", str(hooks / SCRIPT), "show", str(repo)], capture_output=True, text=True,
                           env={**__import__("os").environ, "CLAUDE_PROJECT_DIR": str(repo)}).stdout
    bad += ["show did not list each part with its name and matcher"] * (
        "--- fractal  matcher=*" not in shown or "--- after  matcher=compact" not in shown or "CARD stable" not in shown)
    back = undo(repo)
    starts = settings_of(repo)[1]["hooks"]["SessionStart"]
    bad += ["--undo lost a matcher or gave one to a hook without"] * (
        sorted(g.get("matcher", "") for g in starts) != ["", "", "", "compact"] or sum("matcher" in g for g in starts) != 1)
    bad += ["--undo with nothing folded did not return 0"] * (undo(repo) != 0)
    bad += ["--undo did not put every folded hook back"] * (back != 4 or len(starts) != 4 or SCRIPT in json.dumps(starts)
                                                             or (repo / ".claude" / "briefs.json").exists())
    for item in bad:
        print("  " + item)
    print("BRIEFS FAILED" if bad else "BRIEFS OK")
    return 1 if bad else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--selftest"]:
        sys.exit(selftest())
    if not args or args[0].startswith("-"):
        sys.exit("usage: install.py <repo> [--budget <bytes>] | <repo> --undo | --selftest")
    if "--undo" in args:
        print(f"briefs.base undone: {undo(Path(args[0]))} start hooks put back")
    else:
        held = install(Path(args[0]), int(args[args.index("--budget") + 1]) if "--budget" in args else 0)
        print(f"briefs.base installed: {len(held['parts'])} start hooks under one runner, {held['budget']:,}-byte budget")
