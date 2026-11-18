"""doctorGHM, GithubMaster's doctor (GHM marks a tool that lives in GithubMaster). Says whether a workspace's pieces are present, current and running. It changes nothing.

    python <GithubMaster>/loadout/stacks/doctorGHM.py <repo> [<repo> ...]   one line per fault, exit 1 if any
    python <GithubMaster>/loadout/stacks/doctorGHM.py --start <repo>        the same for a SessionStart hook:
                                                                        silent when nothing is wrong, never exit 1
    python <GithubMaster>/loadout/stacks/doctorGHM.py --ties                what GithubMaster itself needs outside
                                                                        its own folder, and whether it is there

applyGHM.py brings a workspace up to date; this says whether it is. Installed is not the same as working: on
2026-11-16 RTK was installed in no workspace and nobody knew, and a graph was seven commits behind.
    differs       a hook file under .claude/hooks/ is not the copy GithubMaster holds now: an older
                  install, or an edit made in the workspace that never came back here
    not run       a hook file is there, and no hook and no check in the workspace runs it
    broken        a hook in the settings runs a file that is not there
    missing       a piece of a stack the workspace recorded ships a hook file that is not there. A piece the
                  workspace left out (`without` in its config/stack.txt) is not looked for; one it added is
    no limit      hooks without the time limit installers now write
    tool          rtk or graphify is not installed; the graph is older than the last commit; git no
                  longer runs graphify's hooks
A piece that ships no hook file (deny rules, templates, vault settings) cannot be judged from outside.

At a session start (--start) it examines the checkout the session works in: in a git worktree Claude Code
runs the main checkout's hooks and names the worktree only in the event, and a fault in the main checkout
is another session's to hear about. It also leaves a graph that is behind to graph_fresh.py when that hook
is installed: it rebuilds the graph at the same session start and says so itself, and a rebuild that fails
is still reported here.
"""

from __future__ import annotations

import ast
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True     # it loads other tools to examine them, and must leave no cache among the code
HERE = Path(__file__).resolve().parent
G = HERE.parent
sys.path.insert(0, str(HERE))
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


def faults(repo: Path, starting: bool = False) -> list[str]:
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
    # GithubMaster itself, or a git worktree of it, also gets its own checkup: 23 more ways. The checkup run
    # is the examined checkout's own, because a checkup examines the files beside it.
    itself = repo == G.parent or all((repo / name).is_file() for name in ("workshop/bench/checkupGHM.py", "loadout/stacks/doctorGHM.py"))
    if itself:
        sys.path.insert(0, str(repo / "workshop" / "bench"))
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
    for piece, _, source in apply.lineup(*apply.chosen(repo)):      # its stacks, less what it left out, plus what it added
        out += [f"missing     {path.name} ({piece}, {source})" for path in sorted((G / piece).glob("*.py"))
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
        elif starting and "graph_fresh.py" in wired:
            pass                       # that hook is rebuilding it at this same session start, and says so itself
        elif not graph.is_file() or int(last or 0) > graph.stat().st_mtime:
            out.append("tool        the code graph is missing or older than the last commit")
        hook = repo / (hooks_at or ".git/hooks") / "post-commit"
        if "graphify" not in (hook.read_text(encoding="utf-8", errors="replace") if hook.is_file() else ""):
            out.append("tool        git does not run graphify's rebuild after a commit")
        refused = repo / "graphify-out" / ".fresh.refused"
        if refused.is_file():
            out.append("tool        the code graph's last rebuild failed: " + refused.read_text(encoding="utf-8", errors="replace")[:120])
    if itself:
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


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    args = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
    if "--ties" in sys.argv:
        rows = ties()
        print("".join(f"  {kind:7} {'there' if ok else 'NOT THERE':10} {what}  ({', '.join(sorted(files))})\n".replace("  ()", "")
                      for kind, what, ok, files in rows), end="")
        sys.exit(0 if all(ok for kind, _, ok, _ in rows if kind == "tool") else 1)   # a path may be optional
    if "--start" in sys.argv:
        try:
            event = {} if sys.stdin.isatty() else json.load(sys.stdin)
        except ValueError:
            event = {}
        try:
            repo = Path(args[0]).resolve() if args else None
            # In a git worktree Claude Code runs the main checkout's hooks and names the worktree only in the event,
            # so the checkout examined is the one that holds the session's folder: never the one this hook was given.
            at = Path(os.path.abspath(str(event.get("cwd") or repo)))
            repo = repo and next((tree for tree in (Path(os.path.abspath(note.parent / note.read_text(encoding="utf-8", errors="replace").strip())).parent
                                                    for note in (repo / ".git" / "worktrees").glob("*/gitdir")) if tree == at or tree in at.parents), repo)
            found = faults(repo, starting=True) if repo else []
        except (Exception, SystemExit) as error:   # a doctor that cannot examine (a record it cannot read) says so;
                                                    # it never stops a session from starting
            found = [f"doctor      could not examine this workspace: {type(error).__name__}: {error}"]
        if found:
            print(f"doctorGHM: PIECES NOT WORKING IN THIS WORKSPACE ({len(found)}). Tell {apply.settings_merge.owner()} before other work; a recorded stack is "
                  f"re-applied with `python {(HERE / 'applyGHM.py').as_posix()} <this folder>`.\n" + "\n".join("  " + line for line in found))
        sys.exit(0)
    bad = 0
    for repo in map(Path, args):
        found = faults(repo.resolve())
        bad += len(found)
        print(f"{repo}: " + ("alive" if not found else f"{len(found)} faults"))
        print("".join(f"    {line}\n" for line in found), end="")
    print(__doc__ if not args else f"{'ALIVE' if not bad else 'NOT ALIVE'}: {bad} faults")
    sys.exit(1 if bad else 0)
