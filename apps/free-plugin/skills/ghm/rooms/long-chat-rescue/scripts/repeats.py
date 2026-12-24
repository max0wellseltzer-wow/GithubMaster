"""repeats.py - how much of what you send Claude is text you already sent: candidates for Project knowledge.

    python3 -I repeats.py conversations.json      (claude.ai: Settings > Privacy > Export data, then upload the file)
    python3 -I repeats.py chat.txt                (a pasted chat; your turns start with "Human:" or "User:")
    python3 -I repeats.py --selftest

Your messages are fed, in order, into one zlib stream per chat (a sync flush after each), so the bytes a message adds
are what it costs beyond what that chat already held; across chats, the same is done over every message you ever sent.
Prints per chat: messages, bytes, repeat share; then the top repeated blocks (lines of 60+ characters seen in 2+ chats).
A block pasted into many chats is cheaper as a Project file or a pinned note, sent once.
Ported from GithubMaster's trim.zipshare (tool-output repeats) for claude.ai exports. Standard library only. Reads only.
"""
import json
import re
import sys
import zlib


def chats_from(path):
    """[(title, [user message text, ...]), ...]"""
    raw = open(path, encoding="utf-8").read()
    if path.endswith(".json"):
        out = []
        for conv in json.loads(raw):
            said = []
            for msg in conv.get("chat_messages", []):
                if msg.get("sender") == "human":
                    parts = [c.get("text", "") for c in msg.get("content") or [] if isinstance(c, dict)]
                    said.append("\n".join(p for p in parts if p) or msg.get("text", ""))
            out.append((conv.get("name") or conv.get("uuid", "?"), said))
        return out
    turns = re.split(r"(?m)^(?:Human|User|You):\s*", raw)[1:]
    return [(path, [re.split(r"(?m)^(?:Assistant|Claude):", t)[0] for t in turns])]


def added_bytes(messages):
    stream = zlib.compressobj(9)
    raw = added = 0
    for text in messages:
        data = text.encode("utf-8")
        raw += len(data)
        added += len(stream.compress(data)) + len(stream.flush(zlib.Z_SYNC_FLUSH))
    return raw, added


def shared_blocks(chats, top=8):
    where = {}
    for n, (_, said) in enumerate(chats):
        for text in said:
            for line in text.splitlines():
                line = line.strip()
                if len(line) >= 60:
                    where.setdefault(line, set()).add(n)
    ranked = sorted(((len(v), k) for k, v in where.items() if len(v) > 1), reverse=True)
    return ranked[:top]


def report(chats):
    lines = []
    for title, said in sorted(chats, key=lambda c: -sum(len(t) for t in c[1])):
        raw, added = added_bytes(said)
        if raw:
            lines.append("%-40s %3d msgs %8d bytes  repeat %3.0f%%" % (title[:40], len(said), raw, 100 * (1 - added / raw)))
    raw, added = added_bytes([t for _, said in chats for t in said])
    if raw:
        lines.append("ALL CHATS: %d bytes you sent, %.0f%% repeats earlier text" % (raw, 100 * (1 - added / raw)))
    for count, text in shared_blocks(chats):
        lines.append("IN %d CHATS: %s" % (count, text[:90]))
    return lines


def selftest():
    brief = "Our house rules: amounts in cents, Ana pays 40 percent of rent, Ben and Chris 30 each, no frameworks."
    chats = [("a", [brief + "\nAdd a CSV export."]), ("b", [brief + "\nNow fix the dark mode."]),
             ("c", ["Something unrelated and short."])]
    out = report(chats)
    good = any(l.startswith("IN 2 CHATS: Our house rules") for l in out) and any(l.startswith("ALL CHATS") for l in out)
    print("selftest: ok" if good else "selftest FAILED:\n" + "\n".join(out))
    return 0 if good else 1


def main(args):
    if args == ["--selftest"]:
        return selftest()
    if len(args) != 1:
        print(__doc__)
        return 2
    print("\n".join(report(chats_from(args[0]))) or "no messages found")
    return 0


if __name__ == "__main__":
    if {"-h", "--help"} & set(sys.argv[1:]):
        sys.exit(print(__doc__))
    try:
        sys.exit(main(sys.argv[1:]))
    except OSError as e:
        sys.exit(f"repeats: {e.strerror}: {e.filename}\nusage: python3 -I repeats.py conversations.json|chat.txt")
