"""Find a custom skill in skill-library/ by the words of a task, without installing it.

Usage: find.py WORDS...          best matches (top 8)
       find.py -n 20 WORDS...    more matches
       find.py --name NAME       one skill by exact name
"""
import os
import re
import sys
from pathlib import Path

CANDIDATES = [os.environ.get("SKILL_LIBRARY", ""), Path(__file__).resolve().parents[3] / "skill-library",
              "C:/Autotrade/skill-library"]
LIB = next(Path(p) for p in CANDIDATES if p and Path(p).is_dir())


def head(path):
    """Return (name, description) from a SKILL.md frontmatter."""
    text = path.read_text(encoding="utf-8", errors="replace")[:4000]
    name = re.search(r"^name:\s*(.+)$", text, re.M)
    desc = re.search(r"^description:\s*(.+?)(?=^\w[\w-]*:|^---)", text, re.M | re.S)
    return (name.group(1).strip() if name else path.parent.name,
            " ".join(desc.group(1).split()).strip("\"'") if desc else "")


def stems(text):
    return {w[:5] for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2}


def main(argv):
    top = 8
    if argv[:1] == ["-n"]:
        top, argv = int(argv[1]), argv[2:]
    if argv[:1] == ["--name"]:
        path = LIB / argv[1] / "SKILL.md"
        print(f"Read and follow {path.as_posix()}" if path.is_file() else f"NO SKILL named {argv[1]}")
        return 0 if path.is_file() else 1
    want = stems(" ".join(argv))
    if not want:
        print(__doc__)
        return 2
    hits = []
    for path in LIB.glob("*/SKILL.md"):
        name, desc = head(path)
        in_name, in_desc = want & stems(name.replace("-", " ")), want & stems(desc)
        score = 3 * len(in_name) + len(in_desc)
        if score:
            hits.append((score, name, path, desc))
    hits.sort(key=lambda h: (-h[0], h[1]))
    for score, name, path, desc in hits[:top]:
        print(f"{score:3}  {name}  {path.as_posix()}  - {desc[:160]}")
    if not hits:
        print("NO MATCH. Try other words.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
