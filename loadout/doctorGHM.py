"""doctorGHM, GithubMaster's doctor (GHM marks a tool that lives in GithubMaster). Says whether a workspace's pieces are present, current and running. It changes nothing.

    python <GithubMaster>/loadout/doctorGHM.py <repo> [<repo> ...]   one line per fault, exit 1 if any
    python <GithubMaster>/loadout/doctorGHM.py --start <repo>        the same for a SessionStart hook: silent when
                                                                 nothing is wrong, never exit 1. It also tells a new
                                                                 session when the folder already holds uncommitted
                                                                 work, which may be another session's (shared())
    python <GithubMaster>/loadout/doctorGHM.py --ties                what GithubMaster itself needs outside
                                                                 its own folder, and whether it is there

applyGHM.py brings a workspace up to date; this says whether it is. Installed is not the same as working: on
2026-11-16 RTK was installed in no workspace and nobody knew, and a graph was seven commits behind.
    differs       a hook file under .claude/hooks/ is not the copy GithubMaster holds now: an older
                  install, or an edit made in the workspace that never came back here
    not run       a hook file is there, and no hook and no check in the workspace runs it
    broken        a hook in the settings runs a file that is not there
    missing       a piece of a stack the workspace recorded ships a hook file that is not there
    no limit      hooks without the time limit installers now write
    tool          rtk or graphify is not installed; the graph is older than the last commit; git no
                  longer runs graphify's hooks
A piece that ships no hook file (deny rules, templates, vault settings) cannot be judged from outside.
"""

from __future__ import annotations

import ast
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True     # it loads other tools to examine them, and must leave no cache among the code
G = Path(__file__).resolve().parent        # loadout/
sys.path.insert(0, str(G))
import applyGHM as apply  # noqa: E402

RENAMED = {"session_guard.py": "guards/layout/guard.py"}      # the one file an installer copies under another name
SHIPPED = {path.name: path for path in G.glob("*/*/*/*.py")          # only files a piece's installer copies: a
           if path.name != "install.py" and (path.parent / "install.py").is_file()}  # workspace's own alive.py is not ours
TOOLS = ("git", "python", "graphify", "rtk", "claude")


def git(repo: Path, *asks: tuple) -> list[str]:
    """git's answers, asked all at once: on this PC one git start can take a second."""
    runs = [subprocess.Popen(["git", "-C", str(repo), *args], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             text=True, encoding="utf-8", errors="replace") for args in asks]
    return [run.communicate()[0].strip() for run in runs]


def faults(repo: Path) -> list[str]:
    out, hooks = [], repo / ".claude" / "hooks"
    settings = repo / ".claude" / "settings.json"
    if not (repo / ".claude").is_dir():
        return [f"nothing     {repo} has no .claude folder: it is not a workspace, or the path is wrong"]
    wired = settings.read_text(encoding="utf-8-sig", errors="replace") if settings.is_file() else "{}"
    try:
        parsed = json.loads(wired)
    except ValueError:
        parsed = None
    if not isinstance(parsed, dict) or not isinstance(parsed.get("hooks", {}), dict):
        return ["broken      .claude/settings.json does not parse as settings, so no hook in it runs"]
    if repo == G.parent:                       # GithubMaster itself also gets its own checkup (checkupGHM.CHECKS)
        sys.path.insert(0, str(G.parent / "workshop" / "bench"))
        import checkupGHM
        checkupGHM.ask()                       # its git questions are answered while the hooks below are read
    checks = repo / "config" / "checks.txt"
    runs = wired + (checks.read_text(encoding="utf-8", errors="replace") if checks.is_file() else "")
    for path in sorted(hooks.glob("*.py")) if hooks.is_dir() else []:
        source = G / RENAMED[path.name] if path.name in RENAMED else SHIPPED.get(path.name)
        if source and path.read_bytes().replace(b"\r\n", b"\n") != source.read_bytes().replace(b"\r\n", b"\n"):
            out.append(f"differs     {path.name} is not the copy GithubMaster holds ({source.relative_to(G).as_posix()})")
        whole = re.compile(r"(?<![\w.])" + re.escape(path.stem) + r"(?![\w])")     # rule_guard.py is not guard.py
        if source and not whole.search(runs) and not any(whole.search(other.read_text(encoding="utf-8", errors="replace"))
                                                         for other in hooks.glob("*.py") if other != path):
            out.append(f"not run     {path.name} is installed and nothing runs it")
    out += [f"broken      a hook runs {name}, which is not there"
            for name in sorted(set(re.findall(r"\$CLAUDE_PROJECT_DIR/([^\"\\\s]+)", wired))) if not (repo / name).is_file()]
    record = repo / apply.RECORD
    for name in [line.strip() for line in record.read_text(encoding="utf-8").splitlines()
                 if line.strip() and not line.startswith("#")] if record.is_file() else []:
        for piece, _ in apply.read_stack(name):
            out += [f"missing     {path.name} ({piece}, stack {name})" for path in sorted((G / piece).glob("*.py"))
                    if path.name != "install.py" and not (hooks / path.name).is_file()]
    entries = [hook for groups in parsed.get("hooks", {}).values() if isinstance(groups, list) for group in groups
               if isinstance(group, dict) and isinstance(group.get("hooks"), list) for hook in group["hooks"]]
    out += [f"broken      a hook in the settings is not a command: {str(hook)[:60]}" for hook in entries
            if not isinstance(hook, dict) or not isinstance(hook.get("command"), str)]
    bare = [hook["command"][-40:] for hook in entries
            if isinstance(hook, dict) and isinstance(hook.get("command"), str) and "timeout" not in hook]
    if bare:
        out.append(f"no limit    {len(bare)} hooks have no time limit, first: ...{bare[0]}")
    if "rtk_guard.py" in wired and not (shutil.which("rtk") and "rtk hook claude" in wired):
        out.append("tool        RTK is off: rtk is not installed, or `rtk hook claude` is not among the hooks")
    graph = repo / "graphify-out" / "graph.json"
    if "graph_fresh.py" in wired or graph.is_file():
        last, hooks_at = git(repo, ("log", "-1", "--format=%ct"), ("rev-parse", "--git-path", "hooks"))
        if not shutil.which("graphify"):
            out.append("tool        graphify is not installed")
        elif not graph.is_file() or int(last or 0) > graph.stat().st_mtime:
            out.append("tool        the code graph is missing or older than the last commit")
        hook = repo / (hooks_at or ".git/hooks") / "post-commit"
        if "graphify" not in (hook.read_text(encoding="utf-8", errors="replace") if hook.is_file() else ""):
            out.append("tool        git does not run graphify's rebuild after a commit")
        refused = repo / "graphify-out" / ".fresh.refused"
        if refused.is_file():
            out.append("tool        the code graph's last rebuild failed: " + refused.read_text(encoding="utf-8", errors="replace")[:120])
    if repo == G.parent:
        out += checkupGHM.faults()
    return out


def ties() -> list[tuple]:
    """(kind, what, there?, the files that name it): every program GithubMaster runs and every path outside
    its own folder that its code names in a string it uses, read from the code, so nothing is listed by hand."""
    named: dict = {}
    for path in [*G.rglob("*.py"), *(G.parent / "workshop" / "bench").rglob("*.py"), *(G.parent / "workshop" / "vaults").rglob("*.py")]:
        # GithubMaster's own code only: workshop/vendor holds clones of other things, and what they name is theirs
        text = path.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(text)
        docs = {id(node.body[0].value) for node in ast.walk(tree)
                if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef)) and node.body
                and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant)}
        used = [node.value for node in ast.walk(tree)
                if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs]
        whole = [value for value in used if re.fullmatch(r"[A-Za-z]:/[^\"<>|*?\n]+", value)]     # a path may hold a space
        inside_text = [hit for value in used if value not in whole
                       for hit in re.findall(r"(?<![A-Za-z])[A-Za-z]:/(?!/)[^\s\"'<>`]+", value)]
        homes = ["~/" + home for home in re.findall(r"Path\.home\(\)\s*/\s*\"([^\"]+)\"", text)]
        for found in [*whole, *inside_text, *homes]:
            named.setdefault(found.rstrip(".,)"), set()).add(path.name)
    own, out = G.parent.as_posix().lower(), [("tool", tool, bool(shutil.which(tool)), set()) for tool in TOOLS]
    inside = {name: files for name, files in named.items() if name.lower().startswith(own)}
    out += [("path", name, Path(name).expanduser().exists(), files) for name, files in sorted(named.items()) if name not in inside]
    return out + [("itself", f"{G.parent.as_posix()} is written in {len(inside)} strings: moving this folder breaks them",
                   True, set().union(*inside.values()) if inside else set())]


def shared(repo: Path) -> str:
    """What a session is told when it starts in a checkout that already holds uncommitted work: the work may be
    another session's, and two sessions in one folder overwrite each other. Says nothing to a session in a
    worktree of its own, or to one that was resumed or compacted: there the work is its own."""
    try:
        event = json.load(sys.stdin) if not sys.stdin.isatty() else {}
    except (ValueError, OSError, AttributeError):
        event = {}
    here = Path(event.get("cwd") or repo).resolve()
    top = next((p for p in (here, *here.parents) if (p / ".git").exists()), here)
    changed = git(repo, ("status", "--porcelain"))[0].splitlines() if event.get("source") == "startup" and top == repo else []
    return (f"doctorGHM: THIS FOLDER ALREADY HOLDS UNCOMMITTED WORK ({len(changed)} files, first: {changed[0].split(maxsplit=1)[-1]}). "
            "If another session is working here, do not write here: two sessions in one folder overwrite each other. "
            "Start this one in its own worktree (`claude -w <name>`).") if changed else ""


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    args = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
    if "--ties" in sys.argv:
        rows = ties()
        print("".join(f"  {kind:7} {'there' if ok else 'NOT THERE':10} {what}  ({', '.join(sorted(files))})\n".replace("  ()", "")
                      for kind, what, ok, files in rows), end="")
        sys.exit(0 if all(ok for kind, _, ok, _ in rows if kind == "tool") else 1)   # a path may be optional
    if "--start" in sys.argv:
        found, said = [], []
        try:
            if args:
                found, said = faults(Path(args[0]).resolve()), [shared(Path(args[0]).resolve())]
        except Exception as error:      # a doctor that cannot examine says so; it never stops a session from starting
            found = [f"doctor      could not examine this workspace: {type(error).__name__}: {error}"]
        if found:
            said.append(f"doctorGHM: PIECES NOT WORKING IN THIS WORKSPACE ({len(found)}). Tell Max before other work; a recorded stack is "
                        f"re-applied with `python {(G / 'applyGHM.py').as_posix()} <this folder>`.\n" + "\n".join("  " + line for line in found))
        print("".join(line + "\n" for line in said if line), end="")
        sys.exit(0)
    bad = 0
    for repo in map(Path, args):
        found = faults(repo.resolve())
        bad += len(found)
        print(f"{repo}: " + ("alive" if not found else f"{len(found)} faults"))
        print("".join(f"    {line}\n" for line in found), end="")
    print(__doc__ if not args else f"{'ALIVE' if not bad else 'NOT ALIVE'}: {bad} faults")
    sys.exit(1 if bad else 0)
