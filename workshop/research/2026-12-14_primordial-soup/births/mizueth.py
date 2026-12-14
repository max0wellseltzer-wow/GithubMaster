"""mizueth: a draft hook hatched from the primordial soup (workshop/research/2026-12-14_primordial-soup).
DNA: added>=4 & streak>=2
Past: fired 356 times, a fix followed 67 (19%). Future (held out): fired 136, a fix followed 24 (18%),
base rate 1%. Temperament: warn. A DRAFT: no bench rows; not installed anywhere.

PostToolUse on Edit|Write: measures the edited file from git history the way the soup did and, when the DNA holds,
adds one line of context. Atoms about the commit (its words, size, hour) are unknown mid-edit and do not block.
Fails open.
"""
import json
import os
import re
import subprocess
import sys

DNA = [(False, 'added>=4'), (False, 'streak>=2')]
FIX = re.compile(r"""\b(fix|fixes|fixed|revert|reverts|repair|repairs|broke|broken|restore|restores|regression|hotfix|undo|put back|wrong)\b""", re.I)


def git(*a):
    try:
        return subprocess.run(["git", *a], capture_output=True, text=True, timeout=5).stdout
    except Exception:
        return ""


def facts(rel):
    shas = git("log", "--no-merges", "--format=%H", "-n", "300").splitlines()
    mine = git("log", "--no-merges", "--format=%H|%s", "-n", "300", "--", rel).splitlines()
    where = {h: i for i, h in enumerate(shas)}
    pos = [where[m.split("|", 1)[0]] for m in mine if m.split("|", 1)[0] in where]
    fixes = [where[m.split("|", 1)[0]] for m in mine if m.split("|", 1)[0] in where and FIX.search(m)]
    parts = rel.split("/")
    return {"churn50": sum(1 for i in pos if i < 50), "churn200": sum(1 for i in pos if i < 200),
            "since_last": (pos[0] + 1) if pos else 1000, "since_fix": (fixes[0] + 1) if fixes else 1000,
            "fixes_before": len(fixes), "born": not pos, "age": (pos[-1] + 1) if pos else 0,
            "top": parts[0] if len(parts) > 1 else "(root)", "sub": "/".join(parts[:2]) if len(parts) > 2 else parts[0],
            "ext": parts[-1].rsplit(".", 1)[-1].lower() if "." in parts[-1] else "(none)", "depth": len(parts),
            "path": rel.lower()}


def holds(atom, f):
    m = re.match(r"(\w+)>=(\d+)$", atom)
    if m:
        return f[m.group(1)] >= int(m.group(2)) if m.group(1) in f else None
    m = re.match(r"(top|sub|ext)=(.+)$", atom)
    if m:
        return str(f[m.group(1)]) == m.group(2)
    if atom.startswith("path~"):
        return atom[5:] in f["path"]
    if atom == "born":
        return f["born"]
    return None


def main():
    try:
        ev = json.load(sys.stdin)
        path = (ev.get("tool_input") or {}).get("file_path", "")
        root = git("rev-parse", "--show-toplevel").strip().replace("\\", "/")
        if not path or not root:
            return
        rel = os.path.realpath(path).replace("\\", "/").replace(os.path.realpath(root).replace("\\", "/") + "/", "")
        f = facts(rel)
        for neg, atom in DNA:
            h = holds(atom, f)
            if h is not None and h == neg:
                return
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext":
            "mizueth: edits like this one to " + rel + " were followed by a fix within 8 commits "
            "18% of the time in this repo's history (base 1%). Re-read the change and run its check."}}))
    except Exception:
        pass


if __name__ == "__main__":
    main()
