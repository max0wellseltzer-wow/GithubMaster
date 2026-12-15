<!-- rank 13; operator transposon (L2); generation 1; parents: deck:run/bankcli.py x preset:t20-list-longrun; roots: deck:run/bankcli.py, preset:t20-list-longrun; fitness 0.3286 = novelty 0.665 x heredity 0.409 x (0.6 + density 0.451) x (1 + outcross 0.15) -->
# lin
"""deck bank | deck protocol | deck packet: the commands of the context bank, and the bench that measures it.
Every number these commands print is measured here, from bytes: the bench runs the bank's own answer() over fixed
1. Locate with cards: `fractal.py find`, then `open` one card down. Read by line range, never a whole big file.
fixtures (a control with no repeats included) and over real Claude Code transcripts (`deck bank replay`).
def simulate(events) -> dict:
"""events: (context, key, text) in order, or (context, None, None) for a compaction. The bank's answers, in RAM."""
seen, out = {}, {"outputs": 0, "repeats": 0, "in": 0, "out": 0, "same": 0, "diff": 0, "same_saved": 0,
for ctx, k, text in events:
seen = {c: v for c, v in seen.items() if c[0] != ctx}
size = len(text.encode("utf-8", "replace"))
last = seen.get((ctx, k))
got = bank.answer(last[0], text, bank.sha(text), last[1], 0)
seen[(ctx, k)] = (text, (last[1] if last else 0) + 1)
given = len(got.encode("utf-8", "replace")) if got is not None else size
if got is not None and given < size:
kind = "same" if last[0] == text else "diff"
out[kind + "_saved"] += size - given
def fixtures(seed: int = 7) -> dict:
"""Four fixed sessions; the last has no command run twice (the control: the bank must save 0 there)."""
2. Fewer turns: batch independent reads and commands into one message. Every turn re-reads the whole prefix.
3. Wide reading goes to a subagent (haiku) that returns a card, not the files. Library docs through context7.
rnd = random.Random(seed)
tests = [f"test_{i:03d} ({'deck.tests.T' + str(i % 9)}) ... ok" for i in range(280)]
body[137] = body[137].replace("ok", "FAIL")
runs.append("\n".join(body + ["-" * 70, f"Ran 280 tests in {40 + rnd.random() * 9:.3f}s",
