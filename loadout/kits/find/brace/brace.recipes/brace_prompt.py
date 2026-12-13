"""brace_prompt - put a ready-made step recipe in front of a session, only when the prompt matches one.

A UserPromptSubmit hook. Reads the prompt (JSON on stdin), scores every recipe in braces.txt (next to this
file) by how many of its `when` words the prompt holds, and prints the best one's `do` and `check` lines when
it holds 2 or more (words compared without a trailing s, es, ed or ing). Nothing printed (no tokens) when none match, when the prompt is under 4 words or over 60, or when
that recipe was already shown in this session (one marker file per session in the temp folder). At most one
recipe, at most 450 bytes. Never blocks: any error prints nothing and exits 0.

    python brace_prompt.py --pick "fix the failing test"      # print what a prompt would get, no marker
"""
import json
import os
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAP = 450
NEED = 2
MAXW = 60   # a long prompt is a task spec, not a quick ask: a recipe would steer it wrong (wide-four, 408 words, got find-code)


def recipes(text):
    out, cur = [], None
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = re.fullmatch(r"\[([a-z0-9-]+)\]", line)
        if m:
            cur = {"name": m.group(1), "when": set(), "lines": []}
            out.append(cur)
        elif cur is not None and line.startswith("when:"):
            cur["when"] = {stem(w) for w in line[5:].split()}
        elif cur is not None and line.startswith(("do:", "check:")):
            cur["lines"].append(line)
    return out


def stem(word):
    return re.sub(r"(ing|ed|es|s)$", "", word) if len(word) > 4 else word


def pick(prompt, text):
    words = {stem(w) for w in re.findall(r"[a-z][a-z-]+", prompt.lower())}
    if len(words) < 4 or len(prompt.split()) > MAXW:
        return None
    best = max(((len(r["when"] & words), -i, r) for i, r in enumerate(recipes(text))), default=None,
               key=lambda t: (t[0], t[1]))
    if not best or best[0] < NEED:
        return None
    r = best[2]
    body = f"[brace {r['name']}] follow unless the task says otherwise:\n" + "\n".join(r["lines"])
    return r["name"], body.encode("utf-8")[:CAP].decode("utf-8", "ignore")


def main():
    text = (HERE / "braces.txt").read_text(encoding="utf-8")
    if sys.argv[1:2] == ["--pick"]:
        got = pick(" ".join(sys.argv[2:]), text)
        print(got[1] if got else "")
        return
    data = json.loads(sys.stdin.read() or "{}")
    got = pick(str(data.get("prompt") or ""), text)
    if not got:
        return
    # one marker per session; with no session id, the parent process (the Claude Code run) stands in for it
    sid = re.sub(r"[^A-Za-z0-9_-]", "", str(data.get("session_id") or f"ppid{os.getppid()}"))[:64]
    folder = Path(tempfile.gettempdir()) / f"brace_prompt_{os.getuid() if hasattr(os, 'getuid') else 0}"
    folder.mkdir(mode=0o700, exist_ok=True)
    try:   # O_EXCL: fails if the marker exists; O_NOFOLLOW: never writes through a planted symlink
        fd = os.open(folder / f"{sid}_{got[0]}", os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0), 0o600)
    except OSError:
        return
    os.close(fd)
    print(got[1])


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
