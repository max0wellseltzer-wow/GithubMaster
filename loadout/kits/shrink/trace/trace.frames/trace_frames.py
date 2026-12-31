"""Cuts the library frames out of a Python traceback in a shell output; the checkout's own frames stay.

    PostToolUse hook for Bash and PowerShell:  python -S -B .claude/hooks/trace_frames.py
    python trace_frames.py --selftest

A deep traceback through site-packages or the standard library is mostly frames nobody edits. Frames whose file
is inside the checkout (or is a relative path) are kept with their code line, unless it is an installed package kept
there (LIBRARY: site-packages, a virtual environment, node_modules); each run of other frames becomes
one line, `  ... N library frames ...`. The exception line(s) after the frames stay whole. Only when the cut saves
MIN bytes or more. A command ending ` # all`, an interrupted command and other tools pass untouched.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]   # installed, then in GithubMaster
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

MIN = 1000          # bytes the cut must save
FRAME = re.compile(r'^  File "([^"]*)", line \d+')
LIBRARY = {"site-packages", "dist-packages", "node_modules", ".venv", "venv", ".tox", ".nox"}   # folders of a checkout that hold others' code


def inside(path: str, top: Path) -> bool:
    """A frame's file is the repo's own: relative, or under the repo as written or once both are resolved (on macOS
    /var is /private/var; on Windows a temp folder can be the short RUNNER~1; a traceback names files as invoked)."""
    rooted = Path(path).is_absolute() or re.match(r"[A-Za-z]:[\\/]|[\\/]", path)   # /usr/... is not absolute to Windows
    if not rooted:
        return own(Path(path))
    if top in Path(path).parents:
        return own(Path(path).relative_to(top))
    try:
        return own(Path(path).resolve().relative_to(top.resolve()))
    except (OSError, ValueError):
        return False


def own(rel: Path) -> bool:
    """A path in the checkout is its own code, not a package installed there. Only the part below the checkout counts:
    a project may itself live under a folder called venv."""
    return not LIBRARY.intersection(rel.parts)


def shorten(text: str, top: Path) -> str:
    out, run, frames = [], 0, text.split("\n")
    i = 0
    while i < len(frames):
        line = frames[i]
        found = FRAME.match(line)
        if not found:
            if run:
                out.append(f"  ... {run} library frames ...")
                run = 0
            out.append(line)
            i += 1
            continue
        j = i + 1
        while j < len(frames) and frames[j].startswith("    "):
            j += 1                                    # the code line and the carets belong to the frame
        if inside(found.group(1), top):
            if run:
                out.append(f"  ... {run} library frames ...")
                run = 0
            out += frames[i:j]
        else:
            run += 1
        i = j
    return "\n".join(out)


def reply(ev: dict) -> dict | None:
    out = ev.get("tool_response")
    if (ev.get("tool_name") not in ("Bash", "PowerShell") or kit.command(ev).rstrip().endswith("# all")
            or not isinstance(out, dict) or out.get("isImage") or out.get("interrupted")):
        return None
    for key in ("stdout", "stderr"):
        text = out.get(key)
        if isinstance(text, str) and "Traceback (most recent call last)" in text:
            short = shorten(text, kit.root(ev))
            if len(text.encode("utf-8", "replace")) - len(short.encode("utf-8", "replace")) >= MIN:
                return {"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                               "updatedToolOutput": {**out, key: short}}}
    return None


def selftest() -> int:
    top = kit.sandbox()
    lib = "".join(f'  File "/usr/lib/python3/site-packages/pkg/mod{n}.py", line {n}, in run\n    return call_{n}(x, y, z, extra=1)\n'
                  for n in range(14))
    mine = f'  File "{top}/app/main.py", line 7, in main\n    run(config)\n'
    trace = f"Traceback (most recent call last):\n{mine}{lib}  File \"util.py\", line 2, in f\n    g()\nValueError: bad\n  detail"

    def hear(text, command="pytest", key="stdout", **more):
        return reply({"cwd": str(top), "tool_name": "Bash", "tool_input": {"command": command},
                      "tool_response": {"stdout": "", "stderr": "", key: text, **more}})
    answer = hear(trace)
    text = answer["hookSpecificOutput"]["updatedToolOutput"]["stdout"] if answer else ""
    bad = ["library frames kept or note missing"] * (not answer or "  ... 14 library frames ..." not in text or "mod3.py" in text)
    bad += ["own frame lost"] * ("app/main.py" not in text or "run(config)" not in text or 'File "util.py"' not in text)
    bad += ["exception cut"] * (not text.endswith("ValueError: bad\n  detail"))
    bad += ["stderr not handled"] * (hear(trace, key="stderr") is None)
    bad += ["small saving cut"] * (hear(f"Traceback (most recent call last):\n{lib[:300]}ValueError: x") is not None)
    bad += ["no traceback cut"] * (hear("plain\n" * 500) is not None)
    bad += [" # all cut"] * (hear(trace, "pytest # all") is not None)
    bad += ["interrupted cut"] * (hear(trace, interrupted=True) is not None)
    f_lib = lambda n: f'  File "/usr/lib/python3/x{n}.py", line 1, in f\n    call_{n}()\n'
    split = f"Traceback (most recent call last):\n{f_lib(1)}{f_lib(2)}{mine}{f_lib(3)}ValueError: z"
    bad += ["runs of library frames not counted apart"] * (shorten(split, top).split("\n")[1:2] != ["  ... 2 library frames ..."]
                                                           or shorten(split, top).count("library frames") != 2
                                                           or "  ... 1 library frames ..." not in shorten(split, top))
    for folder in (".venv/lib/python3.11/site-packages/pkg", "node_modules/x", "venv/lib/python3.11"):
        for at in (f"{top}/{folder}", folder):
            deep = "".join(f'  File "{at}/mod{n}.py", line {n}, in run\n    return call_{n}(x, y, z, extra=1)\n' for n in range(14))
            cut = shorten(f"Traceback (most recent call last):\n{mine}{deep}ValueError: bad", top)
            bad += [f"a library kept in the project ({at}) was taken for its own code"] * ("... 14 library frames" not in cut or "app/main.py" not in cut)
    here = kit.sandbox() / "venv" / "app"                    # a project that lives under a folder called venv is not a library
    bad += ["a project under a folder called venv lost its own frames"] * (not inside(f"{here}/main.py", here))

    def sized(pad):
        return f'Traceback (most recent call last):\n  File "/usr/lib/python3/x.py", line 1, in f\n    {"c" * pad}\nValueError: z'
    pad = next(n for n in range(1, 3000) if len(sized(n)) - len(shorten(sized(n), top)) >= MIN)
    bad += ["saving of exactly MIN not cut"] * (len(sized(pad)) - len(shorten(sized(pad), top)) != MIN or hear(sized(pad)) is None)
    bad += ["saving of MIN-1 cut"] * (hear(sized(pad - 1)) is not None)
    if (HERE / "install.py").is_file():     # the installer copies the hook and wires it (absent once installed)
        import subprocess
        repo = kit.sandbox()
        done = subprocess.run([sys.executable, "-B", str(HERE / "install.py"), str(repo)], capture_output=True, text=True)
        wired = repo / ".claude" / "settings.json"
        bad += ["install.py did not copy and wire trace_frames.py"] * (
            done.returncode != 0 or not (repo / ".claude" / "hooks" / "trace_frames.py").is_file()
            or "trace_frames.py" not in (wired.read_text(encoding="utf-8") if wired.is_file() else ""))
    return kit.report("TRACE FRAMES", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
