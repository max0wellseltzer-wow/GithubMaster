import json, os, sys
from pathlib import Path
event = json.loads(sys.stdin.read() or "{}")
repo = Path(os.environ.get("CLAUDE_PROJECT_DIR") or ".")
notes = repo / ".claude" / "notes.json"
notes.parent.mkdir(parents=True, exist_ok=True)
seen = json.loads(notes.read_text()) if notes.is_file() else []
seen.append((event.get("tool_input") or {}).get("file_path"))
notes.write_text(json.dumps(seen))
