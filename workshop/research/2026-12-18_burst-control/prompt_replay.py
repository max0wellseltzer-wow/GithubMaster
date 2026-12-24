"""prompt_replay: the owner's real prompts from transcripts, through every UserPromptSubmit hook of a workspace
(benchGHM.run_hooks, prompt=), counted per hook: prompts it spoke on, bytes it added. The before/after stick for
hook trigger fixes in this folder's LEDGER.md. Reads only.

    python prompt_replay.py <repo> <transcript.jsonl> [...]
    python prompt_replay.py <repo> --show HOOKWORD <transcript.jsonl> [...]   each prompt that hook spoke on
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "bench"))
import benchGHM  # noqa: E402


def prompts(paths) -> list:
    """Typed prompts: plain user messages and messages queued mid-turn; not tool results, hook text or notices."""
    out = []
    for p in paths:
        for line in Path(p).read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            text = None
            if r.get("type") == "user" and isinstance(r.get("message", {}).get("content"), str):
                text = r["message"]["content"]
            elif r.get("type") == "queue-operation" and r.get("operation") == "enqueue" and isinstance(r.get("content"), str):
                text = r["content"]
            if text and not text.lstrip().startswith("<") and text not in out:
                out.append(text)
    return out


def name(command: str) -> str:
    words = [w.strip('"') for w in command.split() if w.strip('"').endswith(".py")]
    return Path(words[-1]).name if words else command[:30]


def main(a: list) -> int:
    repo, show = Path(a.pop(0)).resolve(), None
    if a and a[0] == "--show":
        show, a = a[1], a[2:]
    ps, spoke, size = prompts(a), Counter(), Counter()
    for t in ps:
        texts = []
        benchGHM.run_hooks(repo, "UserPromptSubmit", texts=texts, prompt=t, runs=1)
        for command, out in texts:
            if out.strip():
                spoke[name(command)] += 1
                size[name(command)] += len(out.encode())
                if show and show in name(command):
                    print("   ", repr(t[:80]))
    print(f"{len(ps)} prompts")
    for k in sorted(set(spoke) | set(size)):
        print(f"{k:28} spoke {spoke[k]:3}/{len(ps)}  {size[k]:6} bytes")
    print(f"{'TOTAL':28} spoke {sum(spoke.values()):3}      {sum(size.values()):6} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
