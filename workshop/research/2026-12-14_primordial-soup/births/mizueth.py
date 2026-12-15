"""mizueth: a draft hook hatched from the primordial soup (workshop/research/2026-12-14_primordial-soup).
DNA: added>=4 & streak>=2
Past: fired 356 times, a fix followed 67 (19%). Future (held out): fired 136, a fix followed 24 (18%),
base rate 1.5%. Temperament: warn. A DRAFT: no bench rows; not installed anywhere.

PostToolUse on Edit|Write: measures the edited file from git history the way the soup did and, when the DNA holds,
adds one line of context. `streak` and `added` are measured live (added: lines the working tree adds to the file
against HEAD). An atom it cannot measure mid-edit (the commit's words, size, hour) counts as NOT holding: the hook
stays quiet rather than guess (2026-12-14: a skeptic found the first draft fired on every edit). Fails open.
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
    try:
        added = sum(int(r.split("\t")[0]) for r in git("diff", "--numstat", "HEAD", "--", rel).splitlines()
                    if r.split("\t")[0].isdigit())
        if not pos and not added and os.path.isfile(rel):
            added = sum(1 for _ in open(rel, "rb"))
    except Exception:
        added = None
    return {"streak": sum(1 for i in pos if i < 10), **({"added": added} if added is not None else {}),
            "churn50": sum(1 for i in pos if i < 50), "churn200": sum(1 for i in pos if i < 200),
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
            if h is None or h == neg:   # unknown is not a yes
                return
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext":
            "mizueth: in this repo's history, edits like this one to " + rel + " were followed within 8 commits "
            "by a commit whose subject says fix 18% of the time (base 1.5%); mostly because the file gets "
            "edited again soon. Re-read the change and run its check."}}))
    except Exception:
        pass


if __name__ == "__main__":
    main()
