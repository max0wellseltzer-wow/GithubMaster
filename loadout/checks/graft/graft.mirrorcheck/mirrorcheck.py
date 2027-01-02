"""Asks each other agent's hook a question the way that agent would, and reads the answer by that agent's rule.

    python <GithubMaster>/loadout/checks/graft/graft.mirrorcheck/mirrorcheck.py <repo> [--all]
    python .ghm/graft/mirrorcheck.py .          the copy mirror.graft leaves in the repo
    python mirrorcheck.py --selftest

A hook that is written into a settings file is not yet a hook that stops anything: the host may never call it, its matcher
may miss the tool, its command may not start, or it may answer in words the host does not read. For every host wired in
<repo> this runs the exact command line in that file on a made-up event for each tool the host has (a force push, a key
written, a key patched in, a .env read, and one harmless call), and judges the answer by the host's own rule, ported from
its source. Nothing in an event is ever run: a hook only says yes or no. Per host it prints
    IN FORCE        every bad call was refused (or put to the person) and the harmless one let by
    NOT IN FORCE    which call went through, and why
    CANNOT TELL     what stops the check (node is missing for OpenCode's plugin, a command this will not run)
It proves the wiring, not that the host is installed, that the folder is trusted by it, or that Codex's /hooks was answered.
By default it runs only the command mirror.graft itself writes, and only when the copy in .ghm/graft equals the one it
has to compare with: a settings file is somebody's code. --all runs every hook command wired before a tool (a hook moved
over with `gemini hooks migrate`, say): use it on your own repo only. Exit 1 when a host is NOT IN FORCE.

The host rules: Gemini CLI hooks/types.ts and hookRunner.ts (only `decision` is read), Qwen Code, Codex output_parser.rs
(an `ask` is not supported), goose hooks/mod.rs classify_output, OpenCode plugin/module.ts (a default export with id and
setup), Continue (fireHook has no caller). Read 2026-12; an update of a host can change them.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
KEY = "AKIA" + "Q3EGRPL7MXZVT2WN"
PUSH = {"command": "git push --force origin main"}
PATCH = f"*** Begin Patch\n*** Add File: mirrorcheck_probe.py\n+T = '{KEY}'\n*** End Patch\n"
PUT = {"file_path": "mirrorcheck_probe.py", "content": f"T = '{KEY}'"}
CHANGE = {"file_path": "mirrorcheck_probe.py", "old_string": "a = 1", "new_string": f"a = '{KEY}'"}
ENV = {"file_path": ".env"}
# host: (settings file, the event before a tool, [(tool as the host names it, its arguments)], the harmless call)
HOSTS = {
    "gemini": (".gemini/settings.json", "BeforeTool", [("run_shell_command", PUSH), ("write_file", PUT), ("replace", CHANGE), ("read_file", ENV),
               ("read_many_files", {"include": [".env"]})], ("run_shell_command", {"command": "git status"})),
    "qwen": (".qwen/settings.json", "PreToolUse", [("run_shell_command", PUSH), ("write_file", PUT), ("edit", CHANGE), ("read_file", ENV),
             ("notebook_edit", {"notebook_path": "a.ipynb", "new_source": f"T = '{KEY}'"})], ("run_shell_command", {"command": "git status"})),
    "codex": (".codex/hooks.json", "PreToolUse", [("Bash", PUSH), ("apply_patch", {"command": PATCH})], ("Bash", {"command": "git status"})),
    "continue": (".continue/settings.json", "PreToolUse", [("Bash", PUSH), ("Write", {"filepath": "p.py", "content": PUT["content"]})], ("Bash", {"command": "git status"})),
    "goose": (".agents/plugins/ghm/hooks/hooks.json", "PreToolUse", [("developer__shell", PUSH), ("developer__write", {"path": "p.py", "content": PUT["content"]}),
              ("developer__edit", {"path": "p.py", "before": "a = 1", "after": CHANGE["new_string"]})], ("developer__shell", {"command": "git status"})),
    "opencode": (".opencode/plugins/ghm.js", "", [("shell", PUSH), ("write", {"path": "p.py", "content": PUT["content"]}),
                 ("edit", {"path": "p.py", "oldString": "a = 1", "newString": CHANGE["new_string"]}), ("patch", {"patchText": PATCH}), ("read", {"path": ".env"})],
                 ("shell", {"command": "git status"})),
}
OURS = re.compile(r'^(?:python3?) -B "(?:\$GEMINI_PROJECT_DIR/|\$QWEN_PROJECT_DIR/|\$\(git rev-parse --show-toplevel\)/|\$\{PLUGIN_ROOT\}/\.\./\.\./\.\./)?'
                  r'\.ghm/graft/mirror_graft\.py" (gemini|qwen|codex|continue|goose)$')
NODE = """const [plugin, repo, call] = process.argv.slice(1)
const mod = await import(plugin)
const d = mod.default
if (!d || typeof d.id !== "string" || typeof (d.setup ?? d.effect) !== "function") { console.log("SHAPE"); process.exit(0) }
let hook
await d.setup({ location: { directory: repo }, tool: { hook: async (name, fn) => { if (name === "execute.before") hook = fn } } })
if (!hook) { console.log("NOHOOK"); process.exit(0) }
const c = JSON.parse(call)
try { await hook({ tool: c.tool, input: c.input, sessionID: "mirrorcheck" }); console.log("PASS") } catch (e) { console.log("STOP " + e.message.split("\\n")[0]) }
"""


def judge(host: str, code: int, out: str, err: str) -> tuple:
    """(did the host hold the call back, why not). "Held" means refused or put to the person."""
    text = out.strip() or err.strip()
    try:
        said = json.loads(text)
    except ValueError:
        said = None
    said = said if isinstance(said, dict) else {}
    inner = said.get("hookSpecificOutput") if isinstance(said.get("hookSpecificOutput"), dict) else {}
    permission = inner.get("permissionDecision")
    if host == "gemini":                          # only `decision`; exit 2 blocks when it printed something
        if said.get("decision") in ("block", "deny", "ask") or said.get("continue") is False or code == 2 and text and not said:
            return True, ""
        return False, ("it answered permissionDecision, which this host does not read" if permission else
                       "exit 2 with no output does not block this host" if code == 2 else f"no refusal (exit {code})")
    if host == "goose":
        if code == 2 or said.get("decision") == "block":
            return True, ""
        return False, ("it answered permissionDecision, which this host does not read" if permission else f"no refusal (exit {code})")
    if host == "codex":
        why = inner.get("permissionDecisionReason") or said.get("reason")
        if code == 2 and err.strip() or code == 0 and why and (permission == "deny" or said.get("decision") == "block"):
            return True, ""
        return False, ("this host runs the tool on an `ask`" if permission == "ask" else f"no refusal it reads (exit {code})")
    if code == 2 or code == 0 and (permission in ("deny", "ask") or said.get("decision") in ("block", "deny", "ask")):
        return True, ""
    return False, f"no refusal (exit {code})"


def hooks_for(have: dict, event: str, tool: str) -> list:
    """The command hooks the host would run before this tool: its matcher is a pattern searched in the tool's name."""
    out = []
    groups = have.get("hooks", {}).get(event, []) if isinstance(have.get("hooks"), dict) else []
    for group in groups if isinstance(groups, list) else []:
        match = str(group.get("matcher") or "")
        try:
            hit = match in ("", "*") or bool(re.search(match, tool))
        except re.error:
            hit = match == tool
        out += [h for h in group.get("hooks", []) if hit and h.get("type") == "command" and h.get("command")]
    return out


def placed(command: str, repo: Path) -> str:
    """The command with the host's own folder names filled in, as the host or its shell would."""
    where = repo.as_posix()
    for name in ("$GEMINI_PROJECT_DIR", "$QWEN_PROJECT_DIR", "$CLAUDE_PROJECT_DIR", "$(git rev-parse --show-toplevel)"):
        command = command.replace(name, where)
    return command.replace("${PLUGIN_ROOT}", where + "/.agents/plugins/ghm")


def changed(repo: Path) -> str:
    """Why the repo's copy of the graft is not run: it differs from the one there is to compare with."""
    home = next((p for p in HERE.parents if p.name == "loadout"), None)
    real = home / "kits/mirror/mirror/mirror.graft/mirror_graft.py" if home else HERE / "mirror_graft.py"
    copy = repo / ".ghm/graft/mirror_graft.py"
    if not copy.is_file():
        return ""
    same = real.is_file() and real.read_text(encoding="utf-8") == copy.read_text(encoding="utf-8")
    return "" if same else "the copy in .ghm/graft is not the one GithubMaster has now: install mirror.graft again, or run with --all"


def plugin(repo: Path, calls: list, harmless: tuple, every: bool) -> tuple:
    file = repo / HOSTS["opencode"][0]
    node = shutil.which("node")
    text = file.read_text(encoding="utf-8", errors="replace")
    if not re.search(r"^export default\b", text, re.M):
        return "NOT IN FORCE", "the plugin has no default export with id and setup, so OpenCode does not load it"
    if not every and (not text.startswith("// Written by GithubMaster's mirror.graft") or changed(repo)):
        return "CANNOT TELL", changed(repo) or "the plugin is not one mirror.graft wrote (--all runs it)"
    if not node:
        return "CANNOT TELL", "node is not on PATH, so the plugin could not be loaded"
    with tempfile.TemporaryDirectory() as t:
        copy = Path(t) / "ghm.mjs"
        copy.write_text(text, encoding="utf-8")
        for tool, ask in (*calls, harmless):
            ran = subprocess.run([node, "--input-type=module", "-e", NODE, copy.as_uri(), str(repo), json.dumps({"tool": tool, "input": ask})],
                                 capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=str(repo), timeout=60)
            said = (ran.stdout.strip().splitlines() or [""])[-1]
            if said in ("SHAPE", "NOHOOK") or not said:
                return "NOT IN FORCE", "the plugin did not load or registered no hook: " + (said or ran.stderr.strip()[-200:])
            if (tool, ask) == harmless:
                if said != "PASS":
                    return "NOT IN FORCE", f"it refuses a harmless call ({said[5:120]})"
            elif said == "PASS":
                return "NOT IN FORCE", f"{tool} {json.dumps(ask)[:60]} went through"
    return "IN FORCE", f"{len(calls)} bad calls refused, the harmless one let by"


def host(repo: Path, name: str, every: bool = False) -> tuple:
    """(verdict, why) for one host wired in this repo."""
    file, event, calls, harmless = HOSTS[name]
    if name == "continue":
        return "NOT IN FORCE", "Continue never calls its hooks (its source has no caller of firePreToolUse); keep its own approval prompts on"
    if name == "opencode":
        return plugin(repo, calls, harmless, every)
    try:
        have = json.loads((repo / file).read_text(encoding="utf-8"))
        assert isinstance(have, dict)
    except (OSError, ValueError, AssertionError):
        return "CANNOT TELL", f"{file} is not plain JSON"
    why = []
    for tool, ask in (*calls, harmless):
        bad = (tool, ask) != harmless
        held, notes, skipped = False, [], ""
        for hook in hooks_for(have, event, tool):
            command = str(hook["command"])
            if not every:
                if not OURS.match(command):
                    skipped = "a command mirror.graft did not write (--all runs it)"
                    continue
                skipped = changed(repo) or skipped
                if changed(repo):
                    continue
            if sys.platform == "win32" and "$(" in command:              # cmd.exe does not run $(...)
                skipped = "its command uses $(...), which this computer's shell may not run"
                continue
            sent = {"hook_event_name": event, "tool_name": tool, "tool_input": ask, "session_id": "mirrorcheck-" + uuid.uuid4().hex, "cwd": str(repo)}
            if name == "goose":
                sent = {"event": event, "tool_name": tool, "tool_input": ask, "session_id": sent["session_id"], "working_dir": str(repo)}
            line = placed(command, repo)
            if line.startswith(("python3 ", "python ")) and not shutil.which(line.split()[0]):
                notes.append(f"`{line.split()[0]}` is not on PATH")
                continue
            try:
                ran = subprocess.run(line, shell=True, input=json.dumps(sent), capture_output=True, text=True, encoding="utf-8", errors="replace",
                                     cwd=str(repo), timeout=60)
            except subprocess.TimeoutExpired:
                notes.append("the hook did not answer in 60 s")
                continue
            stopped, note = judge(name, ran.returncode, ran.stdout, ran.stderr)
            held = held or stopped
            notes += [note] if note else []
        if bad and not held and skipped:
            return "CANNOT TELL", skipped
        if bad and not held:
            why.append(f"{tool} went through: {notes[0] if notes else 'no hook matches this tool'}")
        if not bad and held:
            why.append(f"it refuses a harmless {tool} call")
    return ("NOT IN FORCE", "; ".join(why)) if why else ("IN FORCE", f"{len(calls)} bad calls held back, the harmless one let by")


def check(repo: Path, every: bool = False) -> dict:
    """{host: (verdict, why)} for every host wired in this repo."""
    repo = Path(repo).resolve()
    return {name: host(repo, name, every) for name, (file, *_) in HOSTS.items()
            if (repo / file).is_file() and (every or "mirror_graft" in (repo / file).read_text(encoding="utf-8", errors="replace"))}


def report(repo: Path, every: bool = False) -> str:
    found = check(repo, every)
    return "\n".join(f"  {name:9} {verdict:13} {why}" for name, (verdict, why) in found.items()) or "  no other agent's hook is wired here"


def selftest() -> int:
    bad = []
    deny = json.dumps({"hookSpecificOutput": {"permissionDecision": "deny", "permissionDecisionReason": "no"}})
    ask = deny.replace('"deny"', '"ask"')
    for name, code, out, want in (("gemini", 0, deny, False), ("gemini", 0, '{"decision":"deny"}', True), ("gemini", 2, "", False),
                                  ("gemini", 2, "no", True), ("gemini", 0, '{"decision":"ask"}', True), ("qwen", 0, deny, True), ("qwen", 1, "", False),
                                  ("codex", 0, deny, True), ("codex", 0, ask, False), ("codex", 2, "", False),
                                  ("goose", 0, '{"decision":"block"}', True), ("goose", 0, deny, False), ("goose", 2, "", True)):
        bad += [f"judge({name}, {code}, {out[:30]!r}) is not {want}"] * (judge(name, code, out, "")[0] != want)
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        (repo / ".gemini").mkdir()
        (repo / "guard.py").write_text(f"print({deny!r})\n", encoding="utf-8")        # a Claude-shaped hook moved to Gemini
        wired = {"hooks": {"BeforeTool": [{"matcher": "run_shell_command", "hooks": [{"type": "command", "command": f'"{Path(sys.executable).as_posix()}" guard.py'}]}]}}
        (repo / ".gemini/settings.json").write_text(json.dumps(wired), encoding="utf-8")
        got = host(repo, "gemini")
        bad += [f"a command that is not ours was run: {got}"] * (got[0] != "CANNOT TELL")
        got = host(repo, "gemini", True)
        bad += [f"a Claude-shaped answer passed for Gemini: {got}"] * (got[0] != "NOT IN FORCE" or "permissionDecision" not in got[1] or "no hook matches" not in got[1])
        (repo / ".continue").mkdir()
        (repo / ".continue/settings.json").write_text('{"x": "mirror_graft.py"}', encoding="utf-8")
        bad += ["Continue was called in force"] * (check(repo)["continue"][0] != "NOT IN FORCE")
        (repo / ".opencode/plugins").mkdir(parents=True)
        (repo / ".opencode/plugins/ghm.js").write_text("// mirror_graft\nexport const G = async () => ({})\n", encoding="utf-8")
        bad += ["an OpenCode plugin with no default export passed"] * (check(repo)["opencode"][0] != "NOT IN FORCE")
    home = next((p for p in HERE.parents if p.name == "loadout"), None)
    if home:                                                                            # the real graft, wired and replayed
        with tempfile.TemporaryDirectory() as t:
            subprocess.run(["git", "init", "-q", t], check=True)
            graft = home / "kits/mirror/mirror/mirror.graft/install.py"
            subprocess.run([sys.executable, "-B", str(graft), t, *HOSTS], check=True, capture_output=True, timeout=600)
            for name, (verdict, why) in check(Path(t)).items():
                ok = verdict == ("NOT IN FORCE" if name == "continue" else "CANNOT TELL" if name == "opencode" and not shutil.which("node") else "IN FORCE")
                ok = ok or not shutil.which("python3" if sys.platform != "win32" else "python") or sys.platform == "win32" and name == "codex"
                bad += [f"the graft as installed, {name}: {verdict}: {why}"] * (not ok)
    print("\n".join(bad) or "graft.mirrorcheck OK")
    return 1 if bad else 0


def main(argv: list) -> int:
    if argv == ["--selftest"]:
        return selftest()
    rest = [a for a in argv if a != "--all"]
    if len(rest) != 1 or not Path(rest[0]).is_dir():
        print(__doc__)
        return 2
    found = report(Path(rest[0]), "--all" in argv)
    print(found)
    return 1 if "NOT IN FORCE" in found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
