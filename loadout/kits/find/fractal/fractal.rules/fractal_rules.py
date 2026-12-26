"""A folder's card arrives by itself the first time a session touches a file in that folder.

    python fractal_rules.py write [repo]      cards.db -> .claude/rules/fractal/<folder>.md
    python fractal_rules.py --selftest

Claude Code loads a file under .claude/rules/ that has `paths:` in its frontmatter only when the session
reads or edits a file matching one of them, and not before. So one rule file per top folder, holding
that folder's card, costs nothing at session start and puts the card (at most 1,200 bytes) in front of
the session at the moment it starts working there, with no tool call. At most LIMIT folders get one, the
largest first. The folder .claude/rules/fractal/ is ours alone and is rewritten whole; it is rebuilt
from the cards and never committed. Standard library only.
"""

import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(1, str(Path(__file__).resolve().parents[1] / "fractal.base"))
import fractal  # noqa: E402

LIMIT, OUT = 40, ".claude/rules/fractal"


def write(repo: Path) -> int:
    repo = Path(repo).resolve()
    db = fractal.connect(repo)
    if not db:
        return 0
    rows = db.execute("select id, text from cards where kind='dir' and id not like '%/%/' and id not like '.%'").fetchall()
    def size(text: str) -> float:                    # a card whose first line gives no count sorts last
        found = re.search(r"  ([\d.]+)(k?) files", text.split("\n")[0])
        return float(found[1]) * (1000 if found[2] else 1) if found else 0

    rows = sorted(rows, key=lambda row: -size(row[1]))[:LIMIT]
    out = repo / OUT
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    for cid, text in rows:
        name = re.sub(r"[^A-Za-z0-9._-]", "_", cid.strip("/"))
        (out / f"{name}.md").write_text(f'---\npaths:\n  - "{cid}**"\n---\n\nThe fractal card of `{cid}` (python .claude/hooks/fractal.py open "<child id>" goes one step down):\n\n```\n{text}\n```\n',
                                        encoding="utf-8")
    return len(rows)


def selftest() -> int:
    import json
    import tempfile
    bad, tmp = [], Path(tempfile.mkdtemp())
    nodes = [{"id": f"n{d}_{f}", "label": f"fn{f}", "source_file": f"pkg{d:02d}/sub/m{f}.py", "source_location": "L5"}
             for d in range(50) for f in range(1 + d % 3)] + [{"id": "top", "label": "top.py", "source_file": "top.py"}]
    (tmp / "graphify-out").mkdir()
    (tmp / fractal.GRAPH).write_text(json.dumps({"nodes": nodes, "links": []}), encoding="utf-8")
    fractal.build(tmp)
    (tmp / OUT).mkdir(parents=True)
    (tmp / OUT / "stale.md").write_text("old", encoding="utf-8")
    (tmp / ".claude" / "rules" / "mine.md").write_text("Max's rule", encoding="utf-8")
    count = write(tmp)
    files = sorted((tmp / OUT).glob("*.md"))
    one = (tmp / OUT / "pkg02.md").read_text(encoding="utf-8")
    bad += [f"{count} rule files, wanted {LIMIT}"] * (count != LIMIT or len(files) != LIMIT)
    bad += ["a stale rule file was left"] * (tmp / OUT / "stale.md").is_file()
    bad += ["Max's own rule was touched"] * ((tmp / ".claude" / "rules" / "mine.md").read_text(encoding="utf-8") != "Max's rule")
    bad += ["the frontmatter is not the documented form"] * (not one.startswith('---\npaths:\n  - "pkg02/**"\n---\n'))
    bad += ["the rule does not hold the folder's card"] * ("@ pkg02/  dir" not in one)
    bad += ["a largest folder has no rule"] * any(not (tmp / OUT / f"pkg{d:02d}.md").is_file() for d in range(50) if d % 3 == 2)
    bad += [f"a rule file is {max(len(f.read_bytes()) for f in files)} bytes"] * any(len(f.read_bytes()) > fractal.CAP + 250 for f in files)
    for item in bad:
        print("  " + item)
    print("FRACTAL RULES FAILED" if bad else f"FRACTAL RULES OK ({count} rule files)")
    return 1 if bad else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--selftest"]:
        sys.exit(selftest())
    if args[:1] == ["write"]:
        print(f"fractal rules: {write(Path(args[1] if len(args) > 1 else '.'))} folder cards under {OUT}/")
    else:
        print(__doc__)
