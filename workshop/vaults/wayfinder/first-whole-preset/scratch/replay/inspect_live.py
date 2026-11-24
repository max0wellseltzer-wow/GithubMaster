"""What happened in the live run, turn by turn: each read, what came back, the prompt size, and any system event."""
import json
import sys
from pathlib import Path

for line in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines():
    try:
        e = json.loads(line)
    except ValueError:
        continue
    kind = e.get("type")
    if kind == "system":
        keep = {k: v for k, v in e.items() if k not in ("tools", "mcp_servers", "slash_commands", "skills", "agents", "plugins", "uuid", "session_id")}
        print("SYSTEM", e.get("subtype"), json.dumps(keep)[:260])
    elif kind == "assistant":
        m = e.get("message") or {}
        u = m.get("usage") or {}
        size = (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0)
        for b in m.get("content") or []:
            if b.get("type") == "tool_use":
                print(f"  prompt {size:>8,}  call {b.get('name')} {json.dumps(b.get('input'))[:110]}")
            elif b.get("type") == "text" and b.get("text", "").strip():
                print(f"  prompt {size:>8,}  says {b['text'][:200]!r}")
    elif kind == "user":
        for b in (e.get("message") or {}).get("content") or []:
            if isinstance(b, dict) and b.get("type") == "tool_result":
                c = b.get("content")
                text = c if isinstance(c, str) else json.dumps(c)
                print(f"      result {len(text):>7,} bytes{' ERROR' if b.get('is_error') else ''}: {text[:150]!r}")
            elif isinstance(b, dict) and b.get("type") == "text":
                print(f"      user text: {b.get('text', '')[:200]!r}")
    elif kind not in ("stream_event",):
        print(kind.upper() if kind else "?", json.dumps({k: v for k, v in e.items() if k in ("subtype", "is_error", "num_turns", "stop_reason", "permission_denials", "terminal_reason")})[:300])
