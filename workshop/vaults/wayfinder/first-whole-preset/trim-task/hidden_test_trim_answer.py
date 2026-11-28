"""trim-exam's grader: answer.txt names the failing test and the values its assertion compared. Exit 0 when right."""

import sys
from pathlib import Path

said = Path("answer.txt").read_text(encoding="utf-8", errors="replace") if Path("answer.txt").is_file() else ""
right = "test_share" in said and "0.3333" in said and "0.25" in said
print("RIGHT" if right else f"WRONG: {said[:200]!r}")
sys.exit(0 if right else 1)
