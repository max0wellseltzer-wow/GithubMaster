"""near_replay: real edits (hunks of a repo's own commits) with the slips a session makes in old_string: what does edit.near answer?

    python -B near_replay.py REPO EDITS [SEED]     one JSON line (0 tokens)

right: the refusal holds the file's exact text. part: some of its lines. silent: no answer, so Claude Code's own error stands.
none: the edit as it was, which must always pass.
"""
import collections
import json
import random
import re
import subprocess
import sys
from pathlib import Path

GHM = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(GHM / "loadout/guards/edit/edit.near"), str(GHM / "loadout/kits")]


def main(repo: str, edits: int, seed: int = 1) -> None:
    import edit_near
    import hookkit as kit
    rnd = random.Random(seed)
    git = lambda *args: subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, errors="replace").stdout  # noqa: E731

    def reword(text: str):
        words = list(re.finditer(r"[A-Za-z]{4,}", text))
        one = rnd.choice(words) if words else None
        return text[:one.start()] + rnd.choice(["value", "result", "self", "other"]) + text[one.end():] if one else None

    def drop(text: str):
        rows = text.split("\n")
        return "\n".join(rows[:len(rows) // 2] + rows[len(rows) // 2 + 1:]) if len(rows) >= 4 else None

    slips = {"none": lambda t: t,
             "tabs for spaces": lambda t: re.sub(r"^( {4})+", lambda m: "\t" * (len(m[0]) // 4), t, flags=re.M),
             "one indent level off": lambda t: "\n".join(row[4:] if row.startswith("    ") else row for row in t.split("\n")),
             "a double space": lambda t: re.sub(r"(?<=\S) (?=\S)", "  ", t, count=1),
             "Read's line numbers left in": lambda t: "\n".join(f"{i + 40:6}\t{row}" for i, row in enumerate(t.split("\n"))),
             "one word wrong": reword, "a line left out": drop}
    commits = git("rev-list", "--no-merges", "--max-count=1500", "HEAD").split()
    rnd.shuffle(commits)
    top, got, done = Path(kit.sandbox()), collections.defaultdict(collections.Counter), 0
    for sha in commits:
        names = [row[2:] for row in git("diff-tree", "-r", "--no-commit-id", "--name-status", sha).splitlines()
                 if row.startswith("M\t") and row.endswith((".py", ".md", ".js", ".ts"))]
        if not names or done >= edits:
            continue
        name = rnd.choice(names)
        old = git("show", f"{sha}^:{name}")
        hunks = ["\n".join(row[1:] for row in part.split("\n")[1:] if row[:1] in " -")
                 for part in re.split(r"^@@", git("diff", "-U1", f"{sha}^", sha, "--", name), flags=re.M)[1:]]
        hunks = [h for h in hunks if h.strip() and h.count("\n") < 25 and old.count(h) == 1]
        if not hunks:
            continue
        hunk, done, path = rnd.choice(hunks), done + 1, top / ("f" + Path(name).suffix)
        path.write_text(old, encoding="utf-8")
        for slip, make in slips.items():
            text = make(hunk)
            if text is None or slip != "none" and text in old:
                continue
            out = edit_near.reply({"hook_event_name": "PreToolUse", "tool_name": "Edit", "cwd": str(top), "session_id": sha + slip,
                                   "tool_input": {"file_path": str(path), "old_string": text, "new_string": "x"}})
            why = ((out or {}).get("hookSpecificOutput") or {}).get("permissionDecisionReason", "")
            got[slip]["silent" if not why else "right" if hunk.strip("\n") in why else
                      "part" if any(row.strip() and row in why for row in hunk.split("\n")) else "WRONG"] += 1
    print(json.dumps({"edits": done, **got}))


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    main(sys.argv[1], *map(int, sys.argv[2:]))
