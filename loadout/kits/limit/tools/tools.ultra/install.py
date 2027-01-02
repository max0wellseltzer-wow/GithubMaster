"""Give ultra code its tools only while it is on: Workflow, Agent and Task stay denied in every other session.

    python <GithubMaster>/loadout/kits/limit/tools/tools.ultra/install.py <repo>
    python install.py --selftest

Max, 2026-12-26: "keel should allow ultracode its tools ONLY when ultra code is in use." tools.core --no-agents denies the
three for good, so in a keel folder ultra code was told to use Workflow and had none. Install this after the piece that
denies them: it moves the three rules from .claude/settings.json, which git shares, to .claude/settings.local.json, which
is this clone's own, and the hook (tools_ultra.py: how it knows, and what it does beside a second session) opens and
closes them there. A tool named in config/tools-kept.txt stays the owner's. Safe to run again.

Seen in Claude Code 2.1.358 against a stand-in model: the tools reach an ultra session one or two steps after its first
tool call, not at its first step, and leave again after ultra code is switched off. A fresh clone has no
settings.local.json yet, so its first session carries the definitions (about 11,000 characters) until it ends; a call is
refused there all the same.
Cost every session: 0 bytes at start; one python -S run at the start, the end, each prompt and each tool call. Tokens and
money: not measured. Projects cloud threads run no repo hooks, so there it neither opens nor closes anything.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

EVENTS = {"SessionStart": "", "UserPromptSubmit": "", "PreToolUse": "", "SessionEnd": ""}
LOCAL = ".claude/settings.local.json"


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "tools_ultra.py", EVENTS, "--hook")
    hook = settings_merge.piece(HERE / "tools_ultra.py")
    target = Path(repo).resolve() / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8-sig"))
    deny = settings.get("permissions", {}).get("deny", [])
    if set(deny) & set(hook.TOOLS):
        settings["permissions"]["deny"] = [rule for rule in deny if rule not in hook.TOOLS]
        settings_merge.save(target, settings)
    hook.rules(target.parent, lifted=False)
    settings_merge.ignore(repo, [LOCAL], "tools.ultra: its rules are this clone's own")


def selftest() -> int:
    import tempfile
    bad = []
    core = settings_merge.piece(settings_merge.find_piece("tools.core") / "install.py")
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        read = lambda name: json.loads((repo / ".claude" / name).read_text(encoding="utf-8"))  # noqa: E731
        for turn in ("first", "second"):                     # a preset applied again runs both installers again
            core.install(repo, no_agents=True)
            install(repo)
            shared, own = read("settings.json"), read("settings.local.json")["permissions"]["deny"]
            bad += [f"{turn} install: a rule stayed in settings.json, where no session can lift it"] * bool(
                {"Workflow", "Agent", "Task"} & set(shared["permissions"]["deny"]))
            bad += [f"{turn} install: the three are not denied once each"] * (sorted(own) != ["Agent", "Task", "Workflow"])
            bad += [f"{turn} install: tools.core's other rules were lost"] * ("NotebookEdit" not in shared["permissions"]["deny"])
            bad += [f"{turn} install: the hook is not wired once an event"] * any(
                json.dumps(shared["hooks"].get(event, [])).count("tools_ultra.py") != 1 for event in EVENTS)
        bad += ["git would offer settings.local.json for a commit"] * (LOCAL not in (repo / ".gitignore").read_text(encoding="utf-8"))
        # the installed hook as it is started: any other tool in silence, the three refused, a broken event let by
        import subprocess
        subprocess.run(["git", "init", "-q", str(repo)], capture_output=True)
        ask = lambda text: subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude" / "hooks" / "tools_ultra.py"), "--hook"], input=text,  # noqa: E731
                                          capture_output=True, text=True, encoding="utf-8", cwd=repo)
        call = lambda tool: json.dumps({"hook_event_name": "PreToolUse", "tool_name": tool, "session_id": "s", "cwd": str(repo), "transcript_path": ""})  # noqa: E731
        for text, said in ((call("Bash"), False), (call("Workflow"), True), (call("Agent"), True), ("{broken", False), ("[]", False)):
            done = ask(text)
            bad += [f"the installed hook on {text[:70]}: exit {done.returncode}, {done.stdout[:80]!r}"] * (done.returncode != 0 or ('"deny"' in done.stdout) != said)
        bad += ["the light way kept no trace of the session"] * (not (repo / ".git" / "ghm-ultra" / "s.json").is_file())
    bad += settings_merge.unmade_repo(Path(__file__))
    for item in bad:
        print("  " + item)
    print("TOOLS ULTRA INSTALL FAILED" if bad else "TOOLS ULTRA INSTALL OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("tools.ultra installed")
