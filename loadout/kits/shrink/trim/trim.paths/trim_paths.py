"""A glossary of one entry: every path under the session's working folder is shown relative to it, not whole.

    PostToolUse hook for Bash and PowerShell:  python -S -B .claude/hooks/trim_paths.py
    python trim_paths.py --selftest
    ... trim_paths.py --tree     also fold a long ls/find listing to directory counts

The commonest string in a session's shell outputs is the working folder's own absolute path: `find`, `grep -rn` and
tracebacks print it on every line (Claude Code itself gives a Glob's and a Grep's paths relative, so the installer no
longer wires those two; the script still reads them). In a worktree it runs to fifty characters,
a dozen tokens a line, paid for on every later turn. A glossary says a long name once and a short one after; here the
long name is the working folder, which the session already knows (it is the cwd Claude Code gives every hook), and
the short one is the path relative to it. In the output of a shell command, a Glob or a Grep, each `<cwd>/` is taken
out (`<cwd>` alone becomes `.`), with one line on top that names the folder, when that saves at least MIN bytes. A
path is never changed but by that prefix, at its very start (the folder's name inside a longer path or a web address
stays), and the prefix is matched with either slash, so Windows paths are cut too.
A Read, an Edit and a Write still need the whole path: the line on top says to put the folder back in front.
` # all` at a command's end passes whole. nearest: rtk.base (shorter command output, by the command); delta: this
cuts one string, the folder, from every tool that prints paths. Cost every session: no tokens unless it acts, then
fewer. Standard library only; no state.
Carries the directory-count fold from trim.tree (folded 2026-12-18): with --tree, an ls or find listing over 3,000 bytes
becomes one line per directory with its count and the 5 rarest file types; ` # all` shows it whole. Off by default; no state.
Replayed 2026-12-19 (trim_bench.py, 147 transcripts, workshop/research/2026-12-18_burst-control/trim-tournament.md):
saves 2,769 B net of trim.pointer, standing before it, and hides no error line; installed here.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import PurePosixPath

MIN, BIG, RARE = 300, 3000, 5
LISTER = re.compile(r"(^|[\s;&|])(ls|find)(\s|$)")
                                                           # MIN: bytes the cut must save


def shorten(text: str, cwd: str) -> str:
    base = cwd.rstrip("/\\")
    if len(base) < 4:
        return text
    pattern = r"[\\/]".join(re.escape(part) for part in re.split(r"[\\/]", base))
    pattern = r"(?<![\w.\\/-])" + pattern                  # only where the path starts: /backup/<cwd>/a.py is another file
    text = re.sub(pattern + r"[\\/]", "", text)
    return re.sub(pattern + r"(?![\w.\\/-])", ".", text)


def entries_of(text: str) -> list:
    out = []
    for line in text.splitlines():
        name = line.strip()
        if name and not name.endswith(":") and not name.startswith("total "):
            out.append(name[2:] if name.startswith("./") else name)
    return out


def fold_tree(names: list, cwd: str) -> str:
    """One line per directory with its count, then the RARE rarest file types (from trim.tree)."""
    dirs = Counter(PurePosixPath(n).parent.as_posix() for n in names)
    kinds = Counter(PurePosixPath(n).suffix or PurePosixPath(n).name for n in names)
    rarest = sorted(kinds.items(), key=lambda kv: (kv[1], kv[0]))[:RARE]
    lines = [f"[trim.paths: {len(names)} entries in {len(dirs)} directories under {cwd}; ` # all` on the command shows the listing]"]
    lines += [f"  {d}/: {n}" for d, n in sorted(dirs.items())]
    return "\n".join(lines + ["rarest: " + ", ".join(f"{k} ({n})" for k, n in rarest)])


def reply(told: dict, tree: bool = False) -> dict | None:
    tool, out, cwd = told.get("tool_name"), told.get("tool_response"), str(told.get("cwd") or "")
    command = str((told.get("tool_input") or {}).get("command") or "")
    if (told.get("hook_event_name") != "PostToolUse" or not cwd or not isinstance(out, dict) or out.get("isImage")
            or tool not in ("Bash", "PowerShell", "Glob", "Grep") or command.rstrip().endswith("# all")):
        return None
    fields = {key: out[key] for key in ("stdout", "stderr", "content") if isinstance(out.get(key), str)}
    if isinstance(out.get("filenames"), list):
        fields["filenames"] = [str(name) for name in out["filenames"]]
    if not fields:
        return None
    if tree and tool in ("Bash", "PowerShell") and LISTER.search(command) and isinstance(out.get("stdout"), str):
        names = entries_of(shorten(out["stdout"], cwd))
        if len(out["stdout"].encode()) > BIG and len(names) >= 2:
            return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "updatedToolOutput": {**out, "stdout": fold_tree(names, cwd)}}}
    short = {key: [shorten(v, cwd) for v in value] if isinstance(value, list) else shorten(value, cwd)
             for key, value in fields.items()}
    saved = len(json.dumps(fields)) - len(json.dumps(short))
    if saved < MIN:
        return None
    head = (f"[trim.paths: paths under {cwd} are shown relative to it ({saved:,} bytes saved). For Read, Edit or Write, "
            f"put {cwd.rstrip('/')}/ back in front.]")
    first = "stdout" if "stdout" in short else "content" if "content" in short else None
    if first:
        short[first] = head + "\n" + short[first]
    else:
        short["filenames"] = [head, *short["filenames"]]
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "updatedToolOutput": {**out, **short}}}


def selftest() -> int:
    bad, cwd = [], "/home/user/repo/.claude/worktrees/feature-x"
    def call(tool, out, command="grep -rn def ."):
        return reply({"hook_event_name": "PostToolUse", "tool_name": tool, "cwd": cwd,
                      "tool_input": {"command": command} if tool == "Bash" else {"pattern": "*.py"}, "tool_response": out})
    lines = "\n".join(f"{cwd}/src/module_{n}.py:{n}: def thing_{n}():" for n in range(20))
    done = call("Bash", {"stdout": lines + f"\nnow in {cwd}\nelsewhere {cwd}-old/a.py\n"})
    text = done and done["hookSpecificOutput"]["updatedToolOutput"]["stdout"]
    bad += ["a shell output full of the folder was not cut"] * (not text)
    bad += ["a path was not made relative"] * (bool(text) and "\nsrc/module_3.py:3:" not in text)
    bad += ["the folder alone did not become '.'"] * (bool(text) and "now in .\n" not in text)
    bad += ["another folder that starts alike was cut"] * (bool(text) and f"{cwd}-old/a.py" not in text)
    glob = call("Glob", {"filenames": [f"{cwd}/pkg/file_{n}.py" for n in range(30)], "numFiles": 30})
    names = glob and glob["hookSpecificOutput"]["updatedToolOutput"]["filenames"]
    bad += ["a Glob's file list was not cut"] * (not names or "pkg/file_7.py" not in names)
    win = reply({"hook_event_name": "PostToolUse", "tool_name": "Bash", "cwd": "C:\\work\\repo", "tool_input": {"command": "dir"},
                 "tool_response": {"stdout": "\n".join(f"C:\\work\\repo\\src\\f{n}.py" for n in range(40))}})
    bad += ["a Windows path was not cut"] * (not win or "\nsrc\\f5.py" not in win["hookSpecificOutput"]["updatedToolOutput"]["stdout"])
    bad += ["' # all' did not pass whole"] * (call("Bash", {"stdout": lines}, "grep -rn def . # all") is not None)
    bad += ["a small saving was acted on"] * (call("Bash", {"stdout": f"{cwd}/a.py\n"}) is not None)
    listing = "\n".join([f"{cwd}/src/mod/file-{n:04d}.py" for n in range(300)] + [f"{cwd}/docs/rare.md"])
    tall = {"hook_event_name": "PostToolUse", "tool_name": "Bash", "cwd": cwd, "tool_input": {"command": "find . -type f"},
            "tool_response": {"stdout": listing}}
    folded = reply(tall, tree=True)
    ftext = folded["hookSpecificOutput"]["updatedToolOutput"]["stdout"] if folded else ""
    bad += ["tree: a long find listing was not folded to directory counts"] * ("src/mod/: 300" not in ftext or ".md (1)" not in ftext)
    bad += ["tree: the folded listing is not shorter than the listing"] * (len(ftext) >= len(listing))
    plain = reply(tall)
    bad += ["tree: without --tree the listing was folded"] * (not plain or "src/mod/: 300" in plain["hookSpecificOutput"]["updatedToolOutput"]["stdout"])
    bad += ["tree: ' # all' did not keep the whole listing"] * (reply({**tall, "tool_input": {"command": "find . # all"}}, tree=True) is not None)
    bad += ["a Read was changed"] * (reply({"hook_event_name": "PostToolUse", "tool_name": "Read", "cwd": cwd,
                                            "tool_response": {"stdout": lines}}) is not None)
    other = "\n".join([f"/backup{cwd}/src/f{n}.py" for n in range(20)] + [f"{cwd}/src/f{n}.py" for n in range(20)])
    text = json.dumps(call("Bash", {"stdout": other}))
    bad += ["the folder was cut out of the middle of a longer path"] * (f"/backup{cwd}/src/f3.py" not in text or "\\nsrc/f3.py" not in text)
    web = "\n".join(f"https://host/app/page{n} from /srv/app/x{n} and /srv/app and /app/y{n}" for n in range(90))
    got = shorten(web, "/app")
    bad += ["a web address or another folder lost its middle"] * ("https://host/app/page3 from /srv/app/x3 and /srv/app and y3" not in got)
    for item in bad:
        print("  " + item)
    print("TRIM PATHS FAILED" if bad else "TRIM PATHS OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    try:
        event = json.loads(sys.stdin.read() or "{}")
        event = event if isinstance(event, dict) else {}
        answer = reply(event, tree="--tree" in sys.argv[1:])
        if answer:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(json.dumps(answer))
    except Exception:                                        # whatever went wrong, the session keeps the real output
        pass
    sys.exit(0)
