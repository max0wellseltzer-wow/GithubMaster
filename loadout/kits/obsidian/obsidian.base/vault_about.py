"""SessionStart hook: tell the session what this vault is for. Installed by obsidian.base as
.claude/hooks/vault_about.py. Prints VAULT.md from the repo root, at most CAP bytes."""

import sys
from pathlib import Path

CAP = 1_200
about = Path(__file__).resolve().parents[2] / "VAULT.md"
if about.is_file():
    sys.stdout.reconfigure(encoding="utf-8")
    print(about.read_text(encoding="utf-8", errors="replace").encode()[:CAP].decode(errors="ignore").strip())
