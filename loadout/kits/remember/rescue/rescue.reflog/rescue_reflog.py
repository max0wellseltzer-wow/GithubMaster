"""PostToolUse hook (Bash): after a command that throws work away, the session is told the one command that gets it back.

    PostToolUse hook (Bash):  python -S -B .claude/hooks/rescue_reflog.py
    python rescue_reflog.py --selftest

A guard refuses before; this is its opposite and speaks after, never refuses. Each case gives the exact way back:
  git reset --hard / git rebase / git commit --amend   the commit HEAD was on before: git reset --hard <sha>
  git branch -D <name>                                 git branch <name> <sha>   (sha from git's own output)
  git stash drop / clear                               git stash apply <sha>     (sha from git's own output)
  git checkout -- / git restore / git clean / rm -rf   uncommitted changes are not in git: named as gone
One line of context, nothing when the command is anything else or the sha cannot be found.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

MOVED = re.compile(r"\bgit\s+(reset\s+--hard|rebase\b|commit\b.*--amend)")
BRANCH = re.compile(r"Deleted branch (\S+) \(was ([0-9a-f]{7,40})\)")
STASH = re.compile(r"Dropped (\S+) \(([0-9a-f]{7,40})\)")
GONE = re.compile(r"\bgit\s+(checkout\s+(\S+\s+)?--\s|restore\b|clean\s+-\S*f)|\brm\s+-\S*r\S*f|\brm\s+-\S*f\S*r")


def way_back(top: Path, cmd: str, out: str) -> str:
    found = [f"git branch {name} {sha}" for name, sha in BRANCH.findall(out)]
    found += [f"git stash apply {sha}" for _, sha in STASH.findall(out)]
    if MOVED.search(cmd):
        before = kit.git(top, "rev-parse", "--short", "HEAD@{1}").strip()
        found += [f"git reset --hard {before}   (HEAD@{{1}}, where HEAD was before)"] * bool(before)
    if found:
        return "[rescue.reflog] To undo what that command threw away: " + "; ".join(found)
    if GONE.search(cmd):
        return ("[rescue.reflog] That command removed files or uncommitted changes. git cannot bring back what was "
                "never committed; a committed file comes back with: git checkout HEAD -- <path>")
    return ""


def reply(ev: dict) -> dict | None:
    cmd = kit.command(ev)
    if not cmd:
        return None
    res = ev.get("tool_response") or {}
    out = (str(res.get("stdout") or "") + "\n" + str(res.get("stderr") or "")) if isinstance(res, dict) else str(res)
    text = way_back(kit.root(ev), cmd, out)
    return kit.context("PostToolUse", text) if text else None


def selftest() -> int:
    top, bad = kit.sandbox(), []
    first = kit.git(top, "rev-parse", "--short", "HEAD").strip()
    (top / "b.txt").write_text("b\n", encoding="utf-8")
    kit.git(top, "add", "b.txt")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "second")
    second = kit.git(top, "rev-parse", "--short", "HEAD").strip()
    kit.git(top, "reset", "-q", "--hard", first)
    ev = lambda c, out="": {"cwd": str(top), "tool_input": {"command": c}, "tool_response": {"stdout": out}}  # noqa
    said = lambda e: str((reply(e) or {}).get("hookSpecificOutput", {}).get("additionalContext", ""))  # noqa
    bad += [f"reset: no way back to {second}"] * (second not in said(ev(f"git reset --hard {first}")))
    kit.git(top, "checkout", "-q", "--detach")                # detached HEAD: HEAD@{1} must still name the lost commit
    (top / "c.txt").write_text("c\n", encoding="utf-8")
    kit.git(top, "add", "c.txt")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "third")
    third = kit.git(top, "rev-parse", "--short", "HEAD").strip()
    kit.git(top, "reset", "-q", "--hard", first)
    bad += [f"detached HEAD: no way back to {third}"] * (f"git reset --hard {third}" not in said(ev(f"git reset --hard {first}")))
    bad += ["branch -D: sha lost"] * ("git branch x abc1234" not in said(ev("git branch -D x",
                                                                           "Deleted branch x (was abc1234).")))
    bad += ["stash drop: sha lost"] * ("git stash apply 0123abcd" not in said(ev("git stash drop",
                                                                              "Dropped refs/stash@{0} (0123abcd)")))
    bad += ["rm -rf not named"] * ("cannot bring back" not in said(ev("rm -rf build")))
    bad += ["checkout -- not named"] * ("cannot bring back" not in said(ev("git checkout -- a.py")))
    bad += ["a text response (not a dict) lost the sha"] * ("git branch y def5678" not in said(
        {"cwd": str(top), "tool_input": {"command": "git branch -D y"}, "tool_response": "Deleted branch y (was def5678)."}))
    bad += ["git clean not named"] * ("cannot bring back" not in said(ev("git clean -fd")))
    bad += ["spoke on ls"] * (reply(ev("ls -la")) is not None)
    bad += ["spoke on no command"] * (reply({"cwd": str(top)}) is not None)
    if (HERE / "install.py").is_file():     # the installer copies the hook and wires it (absent once installed)
        import subprocess
        repo = kit.sandbox()
        done = subprocess.run([sys.executable, "-B", str(HERE / "install.py"), str(repo)], capture_output=True, text=True)
        wired = repo / ".claude" / "settings.json"
        bad += ["install.py did not copy and wire rescue_reflog.py"] * (
            done.returncode != 0 or not (repo / ".claude" / "hooks" / "rescue_reflog.py").is_file()
            or "rescue_reflog.py" not in (wired.read_text(encoding="utf-8") if wired.is_file() else ""))
    return kit.report("RESCUE.REFLOG", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
