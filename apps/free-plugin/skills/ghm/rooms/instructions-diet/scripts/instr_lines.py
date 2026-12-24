"""instr_lines.py - tag each line of an instructions file (Project instructions, CLAUDE.md, a style guide).

    python3 -I instr_lines.py instructions.md [repo_folder]
    python3 -I instr_lines.py --selftest

Instructions are paid on every message, so each line has to earn its place. Tags:
  STALE    names a `path` in backticks that is not in repo_folder (only when a folder is given): fix or cut
  CODE     names a `path` that exists: the files already say it; a candidate to cut
  REPEAT   the same line (case and spacing ignored) appeared earlier: cut
  DEFAULT  only asks for what Claude does anyway ("be helpful", "be concise", "think step by step"): cut
  KEEP     a rule, a reason, a preference: only the owner can say these
Prints: line number, bytes, tag, text; then totals and the bytes (and ~tokens) the cut tags would save.
Ported from GithubMaster's claude-md-diet line sorter for the claude.ai sandbox. Standard library only. Reads only.
"""
import os
import re
import sys

TICKED = re.compile(r"`([\w./-]+/[\w./-]*|[\w-]+\.(?:py|md|json|txt|sh|yml|yaml|toml|js|ts|csv))`")
FILLER = re.compile(
    r"(?i)^\W*(?:please\s+)?(?:always\s+)?(?:be (?:helpful|concise|clear|accurate|polite|thorough)"
    r"|think step by step|you are (?:a|an) (?:helpful )?(?:ai )?assistant|do your best|answer the question)\W*$")
CUT = ("STALE", "CODE", "REPEAT", "DEFAULT")


def tag_lines(text, repo=None):
    rows, seen = [], set()
    for no, line in enumerate(text.splitlines(), 1):
        body = line.strip()
        if not body or body.startswith("#") and len(body) < 40:
            continue
        key = " ".join(body.lower().split())
        paths = TICKED.findall(body)
        if key in seen:
            tag = "REPEAT"
        elif FILLER.match(body):
            tag = "DEFAULT"
        elif repo and paths:
            tag = "CODE" if all(os.path.exists(os.path.join(repo, p)) for p in paths) else "STALE"
        else:
            tag = "KEEP"
        seen.add(key)
        rows.append((no, len(line.encode("utf-8")) + 1, tag, body))
    return rows


def selftest():
    import tempfile
    folder = tempfile.mkdtemp()
    open(os.path.join(folder, "app.py"), "w").close()
    text = "\n".join([
        "# Rules", "Be concise.", "Entry point is `app.py`.", "Config lives in `conf/old.yml`.",
        "Never email the client without asking.", "never email the client  without asking.",
    ])
    tags = [r[2] for r in tag_lines(text, folder)]
    want = ["DEFAULT", "CODE", "STALE", "KEEP", "REPEAT"]
    print("selftest: ok" if tags == want else "selftest FAILED: %r" % tags)
    return 0 if tags == want else 1


def main(args):
    if args == ["--selftest"]:
        return selftest()
    if not 1 <= len(args) <= 2:
        print(__doc__)
        return 2
    rows = tag_lines(open(args[0], encoding="utf-8").read(), args[1] if len(args) == 2 else None)
    for no, size, tag, body in rows:
        print("%4d %5d %-7s %s" % (no, size, tag, body[:100]))
    counts = {}
    for _, size, tag, _ in rows:
        counts[tag] = counts.get(tag, 0) + 1
    saved = sum(size for _, size, tag, _ in rows if tag in CUT)
    print("TOTAL " + " ".join("%s=%d" % kv for kv in sorted(counts.items())))
    print("CUT SAVES %d bytes, about %d tokens on every message" % (saved, saved // 4))
    return 1 if counts.get("STALE") else 0


if __name__ == "__main__":
    if {"-h", "--help"} & set(sys.argv[1:]):
        sys.exit(print(__doc__))
    try:
        sys.exit(main(sys.argv[1:]))
    except OSError as e:
        sys.exit(f"instr_lines: {e.strerror}: {e.filename}\nusage: python3 -I instr_lines.py instructions.md [repo_folder]")
