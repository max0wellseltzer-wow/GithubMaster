"""Strips ANSI escape codes and collapses carriage-return progress rewrites out of a shell output.

    PostToolUse hook for Bash and PowerShell:  python -S -B .claude/hooks/ansi_strip.py
    python ansi_strip.py --selftest

Color codes and progress bars (`50%\r60%\r100%`) cost tokens and say nothing. When they make up at least SHARE of
an output over MIN bytes, the session reads the text without the escape sequences, and of each line rewritten
with \r only the last segment. A note at the end says how many bytes went. Smaller outputs, interrupted
commands, and a command ending ` # all` pass whole. Standard library only.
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

MIN = 2000          # bytes: a smaller output is left alone
SHARE = 0.05        # of the output that must be codes for the cut to be worth it
CODES = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[@-Z\\-_]")


def clean(text: str) -> str:
    lines = []
    for line in CODES.sub("", text).split("\n"):
        parts = [seg for seg in line.rstrip("\r").split("\r") if seg]
        lines.append(parts[-1] if parts else "")
    return "\n".join(lines)


def reply(ev: dict) -> dict | None:
    out, said = ev.get("tool_response"), kit.command(ev)
    if (ev.get("tool_name") not in ("Bash", "PowerShell") or said.rstrip().endswith("# all") or not isinstance(out, dict)
            or not isinstance(out.get("stdout"), str) or out.get("isImage") or out.get("interrupted")):
        return None
    size = len(out["stdout"].encode("utf-8", "replace"))
    if size <= MIN:
        return None
    text = clean(out["stdout"])
    gone = size - len(text.encode("utf-8", "replace"))
    if gone < SHARE * size:
        return None
    return kit.replace(out, text.rstrip("\n") + f"\n[ansi.strip: {gone} bytes of color/progress codes removed]\n")


def selftest() -> int:
    def ev(text, command="make", **more):
        return {"tool_name": "Bash", "tool_input": {"command": command}, "tool_response": {"stdout": text, **more}}
    def got(answer):
        return answer["hookSpecificOutput"]["updatedToolOutput"]["stdout"] if answer else None
    bad = []
    color = "".join(f"\x1b[1;31mFAIL\x1b[0m test_{n}\n" for n in range(120))
    text = got(reply(ev(color)))
    bad += ["color kept"] * (text is None or "\x1b" in text or "FAIL test_5\n" not in text)
    bad += ["note missing"] * (text is None or not re.search(r"\[ansi\.strip: \d+ bytes of color/progress codes removed\]", text))
    bar = "".join(f"download {n}%\r" for n in range(400)) + "download done\n" + "x" * 50 + "\n"
    text = got(reply(ev(bar)))
    bad += ["progress kept"] * (text is None or "download 5%" in text.split("\n")[0] or "download done" not in text)
    bad += ["small output cut"] * (reply(ev("\x1b[31mhi\x1b[0m\n" * 20)) is not None)
    bad += ["clean output cut"] * (reply(ev("plain line\n" * 400)) is not None)
    bad += ["few codes cut"] * (reply(ev("plain line\n" * 400 + "\x1b[0m")) is not None)
    bad += [" # all cut"] * (reply(ev(color, "make # all")) is not None)
    bad += ["interrupted cut"] * (reply(ev(color, interrupted=True)) is not None)
    bad += ["Read cut"] * (reply({**ev(color), "tool_name": "Read"}) is not None)
    edge = "\x1b[31mAB\x1b[0m\n" * 166 + "y" * 8                     # exactly MIN bytes, mostly codes: left alone; one more: cut
    bad += ["MIN bytes cut"] * (reply(ev(edge)) is not None)
    bad += ["MIN+1 bytes kept"] * (reply(ev(edge + "y")) is None)
    share = ("\x1b[0m" + "x" * 75 + "\n") * 30                        # codes are exactly SHARE of 2400 bytes: cut
    bad += ["exact SHARE kept"] * (reply(ev(share)) is None)
    if (HERE / "install.py").is_file():     # the installer copies the hook and wires it (absent once installed)
        import subprocess
        repo = kit.sandbox()
        done = subprocess.run([sys.executable, "-B", str(HERE / "install.py"), str(repo)], capture_output=True, text=True)
        wired = repo / ".claude" / "settings.json"
        bad += ["install.py did not copy and wire ansi_strip.py"] * (
            done.returncode != 0 or not (repo / ".claude" / "hooks" / "ansi_strip.py").is_file()
            or "ansi_strip.py" not in (wired.read_text(encoding="utf-8") if wired.is_file() else ""))
    return kit.report("ANSI STRIP", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
