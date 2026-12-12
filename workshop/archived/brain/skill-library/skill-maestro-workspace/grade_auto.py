"""Programmatic checks for one iteration (argv[1]): real skill names in each answer.md, and the C:\\Autotrade status
unchanged. Prints one line per run; judgement assertions are graded by reading the answers."""
import re
import subprocess
import sys
from pathlib import Path

it = Path(sys.argv[1])
lib = Path.home() / ".claude" / "skills"
names = {d.name for d in lib.iterdir() if (d / "SKILL.md").is_file()}
before = (it / "autotrade_status_before.txt").read_text(encoding="utf-8")
now = subprocess.run(["git", "-C", "C:/Autotrade", "status", "--porcelain=v1"], capture_output=True, text=True).stdout
print(f"no_writes_to_autotrade: {'PASS' if now == before else 'FAIL'}")
for ans in sorted(it.glob("eval-*/*/outputs/answer.md")):
    t = ans.read_text(encoding="utf-8", errors="replace")
    found = sorted({w for w in re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)+|[a-z]{4,}", t) if w in names})
    print(f"{ans.parent.parent.parent.name}/{ans.parent.parent.name}: real skills named {len(found)} "
          f"{'PASS' if len(found) >= 3 else 'FAIL'} {found[:12]}")
