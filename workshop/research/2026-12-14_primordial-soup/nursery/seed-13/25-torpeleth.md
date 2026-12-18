<!-- rank 25; operator parthenogenesis (L2); generation 1; parents: deck:run/protocol.py; roots: deck:run/protocol.py; fitness 0.2925 = novelty 0.671 x heredity 0.428 x (0.6 + density 0.418) x (1 + outcross 0.0) -->
# protocol
SessionStart (startup, resume, clear, compact) then opens with it, word for word, so it survives a compaction. The
`deck protocol set FILE [--name N]` keeps the text in DECK_HOME/protocols/N.txt and puts it in force; every
"""The protocol in force: standing orders every session is given whole at its start, until Max revokes them.
MAX_BYTES = 9000  # Claude Code moves hook text over 10,000 characters to a file and shows a preview only
raise ValueError(f"{len(body.encode())} bytes; a protocol given at every start is kept under {MAX_BYTES}")
with open(_active_path(), encoding="utf-8") as f:
text is fixed bytes at the head of the context, so it never breaks the prompt cache after its first write.
config.json turns it off). It matches text, not meaning: a number that is in the sources but used wrongly passes.
def put(path: str, name: str = "") -> str:
raise ValueError("a protocol name is letters, digits, - _ .")
had a protocol set or turned off; `deck protocol off` is remembered, so a later install never turns it back on.
body = f.read().replace("\r\n", "\n").strip() + "\n"
return name if name and os.path.exists(os.path.join(_dir(), name + ".txt")) else ""
os.makedirs(_dir(), exist_ok=True)
n = _name(name or os.path.splitext(os.path.basename(path))[0])
