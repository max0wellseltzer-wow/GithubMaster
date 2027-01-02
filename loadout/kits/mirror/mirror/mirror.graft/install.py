"""GithubMaster's guards, standing before the tools of other coding agents too (Gemini, Qwen, Codex, Continue, goose, OpenCode).

    python <GithubMaster>/loadout/kits/mirror/mirror/mirror.graft/install.py <repo> [<agent> ...]
    python <GithubMaster>/loadout/kits/mirror/mirror/mirror.graft/install.py <repo> --undo
    python install.py --selftest

With no agent named it grafts the ones this folder or this computer already has (a .gemini folder, a `codex` on PATH).
Copies mirror_graft.py, kits/hookkit.py and the guards into <repo>/.ghm/graft/ and adds one hook to each agent's own
settings; what was there stays, and a settings file that is not plain JSON is refused, not written over. --undo takes out
what it added and nothing else. Codex asks once, by `/hooks`, whether you trust the hook. Nothing is wired for Claude Code:
the guards' own installers do that. Aider has no hook before a tool and skips git's own (--no-verify); for it, .aider.conf.yml
gets `git-commit-verify: true` when it does not speak of it, so that secrets.githook and the gate see its commits.
Then graft.mirrorcheck replays a bad call through each wired hook and prints, per host, IN FORCE, NOT IN FORCE or why it
cannot tell. Stacks on anything. Safe to run again.
"""

import json
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
sys.path.insert(1, str(HERE))
import settings_merge  # noqa: E402

CHECK = settings_merge.LOADOUT / "checks" / "graft" / "graft.mirrorcheck" / "mirrorcheck.py"
PY, MARK, VERIFY = "python" if os.name == "nt" else "python3", "mirror_graft.py", "git-commit-verify: true    # mirror.graft: git's hooks see Aider's commits"
# agent: (its settings file, the event, the tools, how its command finds the project)
AGENTS = {
    "gemini": (".gemini/settings.json", "BeforeTool", "run_shell_command|write_file|replace|read_file|read_many_files|grep_search", '"$GEMINI_PROJECT_DIR/.ghm/graft/mirror_graft.py"'),
    "qwen": (".qwen/settings.json", "PreToolUse", "run_shell_command|write_file|edit|notebook_edit|read_file|read_many_files|grep_search|Bash|Write|Edit", '"$QWEN_PROJECT_DIR/.ghm/graft/mirror_graft.py"'),
    "codex": (".codex/hooks.json", "PreToolUse", "", '"$(git rev-parse --show-toplevel)/.ghm/graft/mirror_graft.py"'),
    "continue": (".continue/settings.json", "PreToolUse", "Bash|Write|Edit|MultiEdit|Read", '".ghm/graft/mirror_graft.py"'),
    "goose": (".agents/plugins/ghm/hooks/hooks.json", "PreToolUse", "", '"${PLUGIN_ROOT}/../../../.ghm/graft/mirror_graft.py"'),
}
STOPS = ("goose", "codex", "qwen")                  # the ones whose Stop hook can send the agent back: mirror_stop.py
HOMES = {"gemini": ".gemini", "qwen": ".qwen", "codex": ".codex", "continue": ".continue", "goose": ".goosehints", "opencode": ".opencode", "aider": ".aider.conf.yml"}
PROGRAMS = {"continue": "cn"}
PLUGIN = """// Written by GithubMaster's mirror.graft: its guards see every command before OpenCode runs it.
import { spawnSync } from "node:child_process"
import { join } from "node:path"

export default { id: "ghm", setup: async (ctx) => {
  await ctx.tool.hook("execute.before", (event) => {
    const directory = ctx.location.directory
    const call = JSON.stringify({ tool_name: event.tool, tool_input: event.input, session_id: event.sessionID, cwd: directory })
    const run = spawnSync("%s", [join(directory, ".ghm/graft/mirror_graft.py"), "opencode"], { input: call, encoding: "utf8", timeout: 20000 })
    if (run.error || run.status !== 0) throw new Error("ghm graft did not run, so nothing checked this call: " + (run.error?.message ?? run.stderr))
    const said = run.stdout.trim() ? JSON.parse(run.stdout) : {}
    if (said.deny) throw new Error(said.deny)
  })
} }
""" % PY


def here(repo: Path) -> list:
    return [a for a, home in HOMES.items() if (repo / home).exists() or shutil.which(PROGRAMS.get(a, a))]


def read(path: Path) -> dict:
    if not path.is_file() or not path.read_text(encoding="utf-8").strip():
        return {}
    try:
        have = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise SystemExit(f"REFUSED: {path} is not plain JSON ({error}); add the hook there by hand, or mend the file")
    if not isinstance(have, dict) or not isinstance(have.get("hooks", {}), dict):
        raise SystemExit(f"REFUSED: {path} does not hold settings with a `hooks` object")
    return have


def without(have: dict, event: str, mark: str = MARK) -> dict:
    """The settings with our hook taken out; an entry of somebody else's is not touched."""
    hooks = have.get("hooks", {})
    left = [g for g in hooks.get(event, []) if mark not in json.dumps(g)]
    hooks.pop(event, None)
    if left:
        hooks[event] = left
    if not hooks:
        have.pop("hooks", None)
    return have


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def install(repo: Path, agents: list) -> list:
    import mirror_graft
    wanted = {a: read(repo / AGENTS[a][0]) for a in agents if a in AGENTS}            # every file is read before one is written
    home = repo / ".ghm" / "graft"
    home.mkdir(parents=True, exist_ok=True)
    ender = settings_merge.LOADOUT / "checks" / "gate" / "gate.base" / "check_gate.py"    # mirror_stop runs its list
    for file in (HERE / MARK, HERE / "mirror_stop.py", ender, CHECK, settings_merge.LOADOUT / "kits" / "hookkit.py", *map(mirror_graft.find, mirror_graft.GUARDS)):
        shutil.copyfile(file, home / file.name)
    done = []
    for agent in agents:
        if agent == "opencode":
            write(repo / ".opencode/plugins/ghm.js", PLUGIN)
        elif agent == "aider":
            conf = repo / ".aider.conf.yml"
            have = conf.read_text(encoding="utf-8") if conf.is_file() else ""
            if "git-commit-verify" not in have:
                write(conf, have + ("\n" if have and not have.endswith("\n") else "") + VERIFY + "\n")
        else:
            file, event, match, script = AGENTS[agent]
            have = without(wanted[agent], event)
            closed = {"goose": {"on_failure": "block"}, "qwen": {"onFailure": "block"}, "codex": {"onFailure": "block"}}     # a hook that dies refuses
            run = {"type": "command", "command": f"{PY} -B {script} {agent}", **closed.get(agent, {})}
            have.setdefault("hooks", {}).setdefault(event, []).append({**({"matcher": match} if match else {}), "hooks": [run]})
            if agent in STOPS:
                end = {"type": "command", "command": f"{PY} -B {script.replace(MARK, 'mirror_stop.py')} {agent}", "timeout": settings_merge.LIMIT}
                without(have, "Stop", "mirror_stop.py").setdefault("hooks", {}).setdefault("Stop", []).append({"hooks": [end]})
            write(repo / file, json.dumps(have, indent=2, ensure_ascii=False) + "\n")
            if agent == "goose":
                write(repo / ".agents/plugins/ghm/plugin.json", json.dumps({"name": "ghm", "version": "1.0.0", "description": "GithubMaster's guards before every tool"}, indent=2) + "\n")
        done.append(agent)
    return done


def undo(repo: Path) -> list:
    gone = []
    for agent, (file, event, *_) in AGENTS.items():
        path = repo / file
        if path.is_file() and MARK in path.read_text(encoding="utf-8"):
            have = without(without(read(path), event), "Stop", "mirror_stop.py")
            write(path, json.dumps(have, indent=2, ensure_ascii=False) + "\n") if have else path.unlink()
            gone.append(agent)
    (repo / ".agents/plugins/ghm/plugin.json").unlink(missing_ok=True)
    plug, conf = repo / ".opencode/plugins/ghm.js", repo / ".aider.conf.yml"
    if plug.is_file():
        plug.unlink()
        gone.append("opencode")
    if conf.is_file() and VERIFY in conf.read_text(encoding="utf-8"):
        left = conf.read_text(encoding="utf-8").replace(VERIFY + "\n", "")
        write(conf, left) if left.strip() else conf.unlink()
        gone.append("aider")
    shutil.rmtree(repo / ".ghm" / "graft", ignore_errors=True)
    return gone


def selftest() -> int:
    import subprocess
    import tempfile
    every = [*AGENTS, "opencode", "aider"]
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        write(repo / ".gemini/settings.json", json.dumps({"theme": "x", "hooks": {"BeforeTool": [{"hooks": [{"type": "command", "command": "mine"}]}]}}))
        write(repo / ".aider.conf.yml", "dark-mode: true\n")
        first = {p: p.read_bytes() for p in repo.rglob("*") if p.is_file()}
        install(repo, every)
        snap = {p: p.read_bytes() for p in repo.rglob("*") if p.is_file() and "__pycache__" not in str(p)}
        install(repo, every)
        assert {p: p.read_bytes() for p in repo.rglob("*") if p.is_file() and "__pycache__" not in str(p)} == snap, "a second run changed something"
        gemini = json.loads((repo / ".gemini/settings.json").read_text())
        assert gemini["theme"] == "x" and len(gemini["hooks"]["BeforeTool"]) == 2, gemini
        event = json.dumps({"tool_name": "run_shell_command", "tool_input": {"command": "git push --force origin main"}, "cwd": str(repo)})
        ran = subprocess.run([sys.executable, "-B", str(repo / ".ghm/graft" / MARK), "gemini"], input=event, capture_output=True, text=True, cwd=t)
        assert json.loads(ran.stdout)["decision"] == "deny", (ran.stdout, ran.stderr)
        goose = json.loads((repo / AGENTS["goose"][0]).read_text())
        assert "mirror_stop.py" in json.dumps(goose["hooks"]["Stop"]), goose
        assert (repo / ".ghm/graft/mirror_stop.py").is_file() and (repo / ".ghm/graft/check_gate.py").is_file()
        write(repo / "config/checks.txt", f'"{sys.executable}" -c "raise SystemExit(3)"\n')
        (repo / ".git").mkdir()
        stop = subprocess.run([sys.executable, "-B", str(repo / ".ghm/graft/mirror_stop.py"), "goose"], input=json.dumps({"working_dir": str(repo)}),
                              capture_output=True, text=True, cwd=t)
        assert json.loads(stop.stdout)["decision"] == "block", (stop.stdout, stop.stderr)
        shutil.rmtree(repo / ".git")
        shutil.rmtree(repo / "config")
        assert sorted(undo(repo)) == sorted(every)
        assert {p: p.read_bytes() for p in repo.rglob("*") if p.is_file() and p.suffix != ".json"} == {p: b for p, b in first.items() if p.suffix != ".json"}, "undo left something"
        assert json.loads((repo / ".gemini/settings.json").read_text()) == json.loads(first[repo / ".gemini/settings.json"])
        write(repo / ".qwen/settings.json", "{ // a comment\n}")
        try:
            install(repo, ["gemini", "qwen"])
        except SystemExit as stop:
            assert str(stop).startswith("REFUSED"), stop
            assert not (repo / ".ghm/graft").exists(), "it wrote before it refused"
        else:
            raise AssertionError("a settings file that is not plain JSON was written over")
    print("selftest ok")
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--selftest"]:
        sys.exit(selftest())
    repo = Path(settings_merge.repo_arg(args[:1], __doc__)).resolve()
    if args[1:] == ["--undo"]:
        print("mirror.graft taken out of: " + (", ".join(undo(repo)) or "nothing, it was not here"))
        sys.exit(0)
    unknown = [a for a in args[1:] if a not in HOMES]
    if unknown:
        raise SystemExit(f"REFUSED: no such agent: {', '.join(unknown)}. Known: {', '.join(HOMES)}")
    chosen = args[1:] or here(repo)
    done = install(repo, chosen) if chosen else []
    print(f"mirror.graft installed for: {', '.join(done)}" if done else
          f"mirror.graft not installed: no other agent found here. Name one: {', '.join(HOMES)}")
    if done:                                                 # written is not the same as run: replay a bad call through each
        sys.path.insert(2, str(CHECK.parent))
        import mirrorcheck
        print(mirrorcheck.report(repo))
