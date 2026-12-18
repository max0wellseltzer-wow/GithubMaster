<!-- rank 12; operator inversion (L2); generation 1; parents: deck:lace/uptake.py; roots: deck:lace/uptake.py; fitness 0.3397 = novelty 0.64 x heredity 0.514 x (0.6 + density 0.433) x (1 + outcross 0.0) -->
# uptake
"""uptake: which Deck features real sessions actually use, from the transcripts and Deck's own logs.
census says where the turns go; uptake says which of Deck's parts took part. For each session (one transcript):
Deck's start text seen (brief, card, recall, protocol), deck MCP tools called, `deck ...` commands run in a shell,
the deck skill opened, and output the bank shortened. Brace verdicts come from DECK_HOME/lace/fired.jsonl.
Every feature that exists and was never used in the window is listed last: that list is the work.
deck lace uptake [PATH...] [--days N] [--json]
Reads files only; calls nothing; standard library.
ABOUT = "which Deck features real sessions used (start text, MCP tools, deck commands, braces, bank) and which never"
MARKS = {  # feature: text that only Deck puts in a session's context
"instruction": "DECK instructs",
"protocol": "PROTOCOL IN FORCE",
"bank": "the same output as your run",
PROBE = re.compile(r"[A-Za-z0-9 ,.:;()/_-]{40,}")
BENCH = "Reply with only the word ok."  # bench/hw/tokcount.py's ASK: scripted claude -p runs, hooks off by design
GROUPS = {"x", "lace", "q", "router", "memory", "lib", "graph", "bank", "packs", "vault"}  # counted with their 2nd word
DECK_CMD = re.compile(r"(?:^|[\s;&|(\"'])(?:deck(?:\.exe)?|python3?\s+(?:-\w+\s+)*-m\s+deck)\s+([a-z][\w-]*)(?:\s+([a-z][\w-]*))?")
def _probe(text: str) -> str:
"""A stretch of the handoff that survives JSON escaping, to find it in a later transcript."""
m = PROBE.search(" ".join(str(text or "").split()))
return m.group(0)[:60].strip() if m else ""
def handoffs(by_sid: dict, days: float) -> dict:
"""Every handoff written in the window (task handoffs in Deck's state, rebirth handoffs in DECK_HOME/handoffs/),
and whether a later session's start carried it: the proof that a handoff reached the next session."""
cut = time.time() - days * 86400 if days else 0
