"""Finds the prompts in Autotrade and every SLOP folder and lists them for the 💬 Prompts button.

Only reads files, never changes them. Writes one index, OUT, that the button loads: each prompt is a file path, a
label and an emoji group, and pasting one reads the whole file. Files with the same text are listed once.
Run it again whenever new prompts land:  python scan_prompts.py  (add --review to also print every pick and its score).
"""
import hashlib
import json
import os
import re
import sys
from pathlib import Path

OUT = Path(r"C:\Users\Max\.claude\mods-data\max-buttons\found_prompts.json")
NEVER = re.compile(r"^c:\\users\\max\\private\b", re.I)  # holds a wallet seed phrase: never walked, never read

# (emoji, group name, folder, everything: True keeps every text file there; False keeps only files that read as prompts)
# Earlier rows win when the same text sits in two places, and a folder inside an earlier one is skipped by later ones.
SOURCES = [
    ("📜", "Living prompts", r"C:\Autotrade\living_prompts", True),
    ("🧪", "SLOP protocols", r"C:\SLOPprotocols", True),
    ("📋", "SLOP plans", r"C:\Autotrade\SLOPplans", False),
    ("🏺", "SLOPOG", r"C:\SLOPOG", False),
    ("🌐", "Others' formats", r"C:\SLOPGITREPOS_andOtherpeoplesFormats", False),
    ("🗂", "Autotrade prompts", r"C:\Autotrade", False),
]
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "data", "cache", "skills-archive", ".claude-flow",
             "handoffs", "harnesses", "logs", "out", "results", "receipts", "site-packages"}
SKIP_NAMES = re.compile(r"^(readme|license|changelog|manifest|contributing|code_of_conduct|security)\b", re.I)
EXTS = {".md", ".txt"}
MAX_BYTES = 150_000

PATH_HINT = re.compile(r"prompt|protocol|spark|harness|loadout|persona|\bLP-\d", re.I)
SIGNS = [  # (pattern over the first 6000 characters, points)
    (re.compile(r"^\s*(?:#+\s*)?you are (?:an?|the|my|now)\b", re.I | re.M), 3),
    (re.compile(r"\bact as\b|\bpretend (?:to be|you are)\b|\bplay the role\b", re.I), 2),
    (re.compile(r"\byour (?:task|job|role|goal|mission) (?:is|here)\b", re.I), 2),
    (re.compile(r"\b(?:paste|drop) (?:this|the following|it) (?:in|into)\b|\bcopy.{0,20}paste\b", re.I), 2),
    (re.compile(r"^#+\s*(?:system )?prompt\b|^prompt\s*:", re.I | re.M), 2),
    (re.compile(r"^#+\s*(?:role|rules|instructions|constraints|output format|steps|task)\b", re.I | re.M), 1),
    (re.compile(r"\b(?:do not|don't|never|always|must)\b.{0,60}\b(?:answer|reply|respond|output|write|say)\b", re.I), 1),
    (re.compile(r"\b(?:claude|chatgpt|grok|gemini|the model|the ai|assistant)\b", re.I), 1),
]
THRESHOLD = 4


def score(path: Path, text: str) -> int:
    head = text[:6000]
    s = THRESHOLD if PATH_HINT.search(str(path)) else 0
    s += sum(p for rx, p in SIGNS if rx.search(head))
    words = re.findall(r"[A-Za-z']+", head)
    if words and sum(w.lower() in ("you", "your") for w in words) / len(words) > 0.02:
        s += 1
    return s


def label(path: Path, root: Path) -> str:
    name = re.sub(r"[-_]+", " ", path.stem).strip()
    parent = path.parent.name if path.parent != root else ""
    return f"{name}  · {parent}" if parent else name


def walk(root: Path, claimed: list[Path]):
    for dirpath, dirs, files in os.walk(root):
        here = Path(dirpath)
        dirs[:] = [d for d in dirs if d.lower() not in SKIP_DIRS and not NEVER.match(str(here / d))
                   and not any((here / d) == c for c in claimed)]
        for f in files:
            p = here / f
            if p.suffix.lower() in EXTS and not SKIP_NAMES.match(f):
                yield p


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    review = "--review" in sys.argv
    seen: dict[str, str] = {}
    prompts, groups, counts = [], [], {}
    claimed: list[Path] = []
    for emoji, name, folder, everything in SOURCES:
        root = Path(folder)
        groups.append({"emoji": emoji, "name": name})
        counts[emoji] = 0
        if root.exists():
            for p in walk(root, claimed):
                try:
                    if p.stat().st_size > MAX_BYTES or p.stat().st_size < 80:
                        continue
                    text = p.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue
                s = score(p, text)
                if not everything and s < THRESHOLD:
                    continue
                h = hashlib.sha256(re.sub(r"\s+", " ", text).strip().encode()).hexdigest()
                if h in seen:
                    continue
                seen[h] = str(p)
                prompts.append({"file": str(p).replace("\\", "/"), "label": label(p, root), "group": emoji})
                counts[emoji] += 1
                if review:
                    print(f"{s:3} {emoji} {p}")
        claimed.append(root)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"groups": groups, "prompts": prompts}, ensure_ascii=False, indent=0), encoding="utf-8")
    print(" · ".join(f"{g['emoji']} {g['name']} {counts[g['emoji']]}" for g in groups), f"· total {len(prompts)} → {OUT}")


if __name__ == "__main__":
    main()
