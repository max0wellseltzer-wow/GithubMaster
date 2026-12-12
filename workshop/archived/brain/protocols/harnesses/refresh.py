"""Keeps the copies of Max's own live rule files in step with their originals. Run by brain/snapshot.ps1.
Only projects/ and max-rules/ follow their source; the other folders hold deliberate fixed copies, some of them repaired by hand."""
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
FOLLOW = ("projects", "max-rules")
HEAD = re.compile(r"^---\n.*?\n---\n", re.S)
SOURCE = re.compile(r"^source: (.+)$", re.M)


def main():
    changed, gone = [], []
    for folder in FOLLOW:
        here = os.path.join(ROOT, folder)
        for name in sorted(os.listdir(here)) if os.path.isdir(here) else []:
            path = os.path.join(here, name)
            with open(path, encoding="utf-8", errors="replace", newline="") as f:
                text = f.read()
            head = HEAD.match(text)
            src = SOURCE.search(head.group(0)) if head else None
            if not src:
                continue
            if not os.path.isfile(src.group(1).strip()):
                gone.append(f"{folder}/{name}")
                continue
            with open(src.group(1).strip(), encoding="utf-8", errors="replace", newline="") as f:
                now = f.read()
            if text[head.end():] != now:
                with open(path, "w", encoding="utf-8", newline="") as f:
                    f.write(head.group(0) + now)
                changed.append(f"{folder}/{name}")
    print(f"HARNESSES  {len(changed)} refreshed{': ' + ', '.join(changed) if changed else ''}; {len(gone)} with no original{': ' + ', '.join(gone) if gone else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
