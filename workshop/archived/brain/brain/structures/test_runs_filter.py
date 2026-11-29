"""The run ledger executes skill-written commands through a shell, so its read-only filter is the only wall.
Reads ALLOW and DENY out of runs.py without running it (runs.py executes at import). Run: python -I -B this file."""
import ast
import re
import sys
from pathlib import Path

src = (Path(__file__).resolve().parent / "runs.py").read_text(encoding="utf-8")
pats = {}
for node in ast.parse(src).body:
    if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") in ("ALLOW", "DENY"):
        pats[node.targets[0].id] = re.compile(node.value.args[0].value)


def runs(cmd):
    return not pats["DENY"].search(cmd) and bool(pats["ALLOW"].match(cmd))


WRITES = ['python -c "import pathlib; pathlib.Path(\'CLAUDE.md\').write_text(\'\')"', "python3 -I -c \"open('x','w')\"",
          "git branch -D main", "git tag -d v1", "git diff --output=CLAUDE.md", "git branch new", "rm -rf brain",
          "grep x > out.txt", "git push origin main"]
READS = ["grep -c fact brain/CONTEXT.md", "wc -l DECISIONS.md", "git log --oneline -5", "ls brain",
         "python -I -B brain/map_check.py", "git diff --stat HEAD~1"]
fails = [c for c in WRITES if runs(c)] + [c for c in READS if not runs(c)]
for c in fails:
    print("FAIL", c)
print(f"{len(WRITES) + len(READS) - len(fails)}/{len(WRITES) + len(READS)} " + ("ok" if not fails else "FAILED"))
sys.exit(1 if fails else 0)
