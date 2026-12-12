"""SessionStart hook: tell the session what this vault is for. Installed by obsidian.base as
.claude/hooks/vault_about.py. Prints VAULT.md from the repo root, at most CAP bytes."""

import sys
from pathlib import Path

CAP = 1_200
HERE = Path(__file__).resolve()      # the root, whether this was copied into .claude/hooks/ or runs where it lives
about = next((p for p in HERE.parents if (p / ".git").exists() or (p / ".claude").is_dir()), HERE.parent) / "VAULT.md"
if about.is_file():
    sys.stdout.reconfigure(encoding="utf-8")
    print(about.read_text(encoding="utf-8", errors="replace").encode()[:CAP].decode(errors="ignore").strip())
