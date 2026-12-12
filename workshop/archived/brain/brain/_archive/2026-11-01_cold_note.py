"""cold_note.py: make a handoff note from a transcript with no model call, for the mod's Fresh from note button.
usage: python -S -B cold_note.py <session id> < Max's message; prints the note's path. Exit 1 if the transcript is missing."""
import glob, json, os, sys, time

HANDOFFS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "handoffs")


def main(sid, message, home=None, out=HANDOFFS):
    home = home or os.path.expanduser("~")
    found = glob.glob(os.path.join(home, ".claude", "projects", "*", f"{sid}.jsonl"))
    if not found:
        return None
    asks, says, files = [], [], []
    with open(found[0], encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            m = r.get("message")
            if not isinstance(m, dict) or r.get("isMeta") or r.get("isSidechain"):
                continue
            c = m.get("content")
            if r.get("type") == "user":
                text = c if isinstance(c, str) else " ".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text") if isinstance(c, list) else ""
                if text.strip() and not text.lstrip().startswith("<"):
                    asks.append(text.strip())
            elif r.get("type") == "assistant" and isinstance(c, list):
                for b in c:
                    if not isinstance(b, dict):
                        continue
                    if b.get("type") == "text" and b.get("text", "").strip():
                        says.append(b["text"].strip())
                    if b.get("type") == "tool_use" and b.get("name") in ("Edit", "Write"):
                        p = (b.get("input") or {}).get("file_path")
                        if p and p not in files:
                            files.append(p)
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, time.strftime("%Y-%m-%d_%H%M_") + sid[:8] + ".md")
    if os.path.exists(path):  # never overwrite a note this session wrote in the same minute
        path = path[:-3] + "_cold.md"
    parts = [f"# Fresh start after a cold return (session {sid[:8]})", "Status: OPEN",
             f"Made by brain/cold_note.py from the transcript, with no model read: an extract, so check it before relying on it. Whole record: {found[0]}", "",
             "## Max's last messages"]
    parts += [f"- {a[:600]}" for a in asks[-8:]]
    parts += ["", "## Claude's last replies"] + [f"- {s[:800]}" for s in says[-3:]]
    parts += ["", "## Files changed in that chat, newest last"] + [f"- {p}" for p in files[-20:]]
    parts += ["", "## Max's message now", message.strip()]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(parts) + "\n")
    return path


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(2)
    note = main(sys.argv[1], sys.stdin.buffer.read().decode("utf-8", "replace"))
    if not note:
        sys.exit(1)
    print(note.replace("\\", "/"))
