"""drift - does what a rule file says match what sessions actually ran?

Takes every backticked template with a <placeholder> in a rule file (e.g. `archive/<branch>`), and finds every
Bash/PowerShell command in the transcripts that uses the template's longest literal part (the anchor, "archive/").
Each token holding the anchor is reduced to a SHAPE (the placeholder part becomes <X>), and the shapes are counted:

  MATCH   the rule's own shape is the commonest one: practice follows the rule
  DRIFT   another shape is commoner (e.g. `refs/tags/archive/<X>` where the rule says `archive/<branch>`): ask Max
          whether the rule or the practice is right - never change either on its own
  UNUSED  no command ever used the anchor

    python drift.py RULEFILE [--days 30] [--project SUBSTR] [--min 2]
    python drift.py --selftest
Stdlib only. Reads only.
"""
from __future__ import annotations

import json
import re
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

PROJECTS = Path.home() / ".claude" / "projects"
TEMPLATE = re.compile(r"`([^`\n]{0,80}?<[A-Za-z_-]+>[^`\n]{0,80}?)`")
PLACE = re.compile(r"<[A-Za-z_-]+>")


def templates(text: str) -> list:
    out = []
    for m in TEMPLATE.finditer(text):
        t = m.group(1).strip()
        lits = [p for p in PLACE.split(t) if len(p.strip(" .:-")) >= 3]
        if lits:
            out.append((t, max(lits, key=len).strip()))
    return list(dict.fromkeys(out))


def shape(token: str, anchor: str) -> str:
    """refs/tags/archive/fix-x -> refs/tags/archive/<X>; keeps what surrounds the anchor, hides names after it."""
    token = token.strip("'\"`,;()")
    i = token.find(anchor)
    tail = token[i + len(anchor):]
    lead = re.search(r"[\w./-]*$", token[:i]).group(0)  # sha:refs/tags/ -> refs/tags/ ; {"x","  -> nothing
    return lead + anchor + ("<X>" if tail else "")


def verb(cmd: str, tok: str) -> str:
    """The first two words of the command piece that holds the token: 'git tag', 'git push'."""
    for piece in re.split(r"&&|\|\||[;|\n]", cmd):
        if tok in piece:
            return " ".join(piece.split()[:2])
    return ""


def uses(cmd: str, anchor: str, needs_tail: bool) -> list:
    """Each place the anchor is used as its own word (not inside skills-archive/), widened to the whole token(s)."""
    out = []
    for m in re.finditer(r"(?<![\w-])" + re.escape(anchor), cmd):
        a, b = m.start(), m.end()
        while a > 0 and not cmd[a - 1].isspace():
            a -= 1
        while b < len(cmd) and not cmd[b].isspace():
            b += 1
        tok = cmd[a:b]
        if not (needs_tail and tok.strip("'\"`,;()").endswith(anchor)):
            out.append(tok)
    return out


def commands(days: float, project: str):
    cutoff = time.time() - days * 86400
    for f in PROJECTS.glob("*/*.jsonl"):
        if f.stat().st_mtime < cutoff or (project and project.lower() not in str(f).lower()):
            continue
        for line in f.open(encoding="utf-8", errors="replace"):
            if '"tool_use"' not in line or '"command"' not in line:
                continue
            try:
                c = (json.loads(line).get("message") or {}).get("content")
            except ValueError:
                continue
            for b in c if isinstance(c, list) else []:
                if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") in ("Bash", "PowerShell"):
                    yield f.stem[:8], str((b.get("input") or {}).get("command", ""))


def judge(tmpl: str, anchor: str, cmds: list) -> tuple:
    own = shape(PLACE.sub("x", tmpl), anchor)
    needs_tail = own.endswith("<X>")  # `registry:<id>`: a bare "registry:" in prose is not a use
    shapes, where, verbs = Counter(), {}, {}
    for sid, cmd in cmds:
        for tok in uses(cmd, anchor, needs_tail):
            s = shape(tok, anchor)
            shapes[s] += 1
            where.setdefault(s, (sid, cmd[:160].replace("\n", " ")))
            verbs.setdefault(s, Counter())[verb(cmd, tok)] += 1
    for s in where:
        where[s] = where[s] + (", ".join(f"{v} {n}x" for v, n in verbs[s].most_common(3) if v),)
    if not shapes:
        return "UNUSED", own, shapes, where
    top = shapes.most_common(1)[0][0]
    return ("MATCH" if shapes[own] >= shapes[top] else "DRIFT"), own, shapes, where


def _selftest() -> bool:
    ok = {}
    ok["template found"] = templates("back up as `archive/<branch>` first") == [("archive/<branch>", "archive/")]
    ok["no placeholder, no template"] = templates("run `git status`") == []
    ok["shape hides the name"] = shape("refs/tags/archive/fix-x", "archive/") == "refs/tags/archive/<X>"
    cm = [("a", "git push origin refs/tags/archive/fix-a"), ("b", "git tag archive/fix-b && git push origin refs/tags/archive/fix-b"),
          ("c", "git push origin refs/tags/archive/fix-c")]
    v, own, sh, _ = judge("archive/<branch>", "archive/", cm)
    ok["tags where rule says archive/<branch> -> DRIFT"] = v == "DRIFT" and own == "archive/<X>"
    v2, *_ = judge("archive/<branch>", "archive/", [("a", "git push origin archive/x:archive/x"), ("b", "git branch archive/y")])
    ok["same shape -> MATCH"] = v2 == "MATCH"
    ok["sha:refs/tags prefix trimmed to refs/tags"] = shape("abc123:refs/tags/archive/x", "archive/") == "refs/tags/archive/<X>"
    ok["verb shown"] = judge("archive/<b>", "archive/", [("a", "cd x && git tag archive/y")])[3]["archive/<X>"][2] == "git tag 1x"
    ok["skills-archive/ is not a use of archive/"] = judge("archive/<branch>", "archive/",
                                                         [("a", "git add skills-archive/x")])[0] == "UNUSED"
    ok["bare anchor in prose is not a use"] = judge("registry:<id>", "registry:", [("a", "printf 'registry: ok'")])[0] == "UNUSED"
    ok["multi-word template matched"] = judge("git fetch origin tag archive/<b>", "git fetch origin tag archive/",
                                              [("a", "git fetch origin tag archive/x")])[0] == "MATCH"
    ok["never used -> UNUSED"] = judge("archive/<branch>", "archive/", [("a", "git status")])[0] == "UNUSED"
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "r.md"
        p.write_text("- Delete only after pushing `archive/<branch>` and checking `<sha>`.", encoding="utf-8")
        ok["placeholder-only template skipped"] = [t for t, _ in templates(p.read_text())] == ["archive/<branch>"]
    for k, val in ok.items():
        print(("PASS " if val else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if not argv or "--selftest" in argv:
        return 0 if _selftest() else 1
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    days, project, least = float(opt("--days", 30)), opt("--project", ""), int(opt("--min", 2))
    tmpls = templates(Path(argv[0]).read_text(encoding="utf-8", errors="replace"))
    if not tmpls:
        print("no backticked <placeholder> templates in", argv[0])
        return 0
    cmds = [c for c in commands(days, project) if any(a in c[1] for _, a in tmpls)]
    for t, a in tmpls:
        v, own, shapes, where = judge(t, a, [c for c in cmds if a in c[1]])
        print(f"{v:<7} `{t}`  (anchor {a!r}, rule shape {own})")
        for s, n in shapes.most_common(5):
            if n >= least or s == own:
                sid, cmd, vs = where[s]
                print(f"    {n:>4}x {s:<34} via {vs}")
                print(f"          e.g. {sid}: {cmd[:120]}")
        if v == "DRIFT":
            top = shapes.most_common(1)[0][0]
            print(f"    QUESTION for Max: the rule says `{t}`, but sessions mostly did `{top}`. Which is right?")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
