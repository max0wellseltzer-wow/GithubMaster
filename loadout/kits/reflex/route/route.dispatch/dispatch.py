"""dispatch.py "<task>": names one preset for a task from a table of rules, and says why. No model, no network.

    python -S -B dispatch.py "rename the helper in utils"      -> lean-short  (why: ...)
    python -S -B dispatch.py --selftest

Reads the task's words and the repo's size (tracked files, one `ls-files` call). First rule that fits wins.
"""

import re
import subprocess
import sys

RULES = [  # (preset, words that name it, least tracked files, why)
    ("lean-long", r"refactor|migrate|across|every|all (the )?files|rewrite|port\b", 0, "wide change over many files"),
    ("deep-read", r"explain|understand|trace|why does|how does|audit|review", 300, "reading a large repo before acting"),
    ("lean-short", r"typo|rename|one line|comment|bump|fix the test|small", 0, "a small, local edit"),
]
FALLBACK = ("lean-short", "no rule fits: the cheapest preset")


def size(top: str = ".") -> int:
    try:
        out = subprocess.run(["git", "ls-files"], cwd=top, capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        return 0
    return len(out.split())


def pick(task: str, files: int) -> tuple[str, str]:
    for preset, words, least, why in RULES:
        if re.search(words, task.lower()) and files >= least:
            return preset, f"{why}; {files} tracked files"
    if files > 3000:
        return "lean-long", f"no word fits but {files} tracked files"
    return FALLBACK


def selftest() -> int:
    bad = []
    bad += ["wide"] * (pick("refactor the auth module across services", 50)[0] != "lean-long")
    bad += ["read big"] * (pick("explain how the cache works", 900)[0] != "deep-read")
    bad += ["read small"] * (pick("explain how the cache works", 20)[0] == "deep-read")
    bad += ["small"] * (pick("fix a typo in README", 900)[0] != "lean-short")
    bad += ["fallback"] * (pick("hello", 10) != FALLBACK)
    bad += ["huge"] * (pick("hello", 5000)[0] != "lean-long")
    for item in bad:
        print("  " + item)
    print("ROUTE DISPATCH FAILED" if bad else "ROUTE DISPATCH OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    name, why = pick(" ".join(sys.argv[1:]), size())
    print(f"{name}  (why: {why})")
