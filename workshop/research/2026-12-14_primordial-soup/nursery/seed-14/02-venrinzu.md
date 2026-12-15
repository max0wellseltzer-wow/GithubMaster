<!-- rank 2; operator transposon (L2); generation 1; parents: deck:lace/prophet.py x piece:claims.ahead; roots: deck:lace/prophet.py, piece:claims.ahead; fitness 0.3919 = novelty 0.565 x heredity 0.575 x (0.6 + density 0.45) x (1 + outcross 0.15) -->
# prophed
"""prophet: how many model turns could Deck have answered before the model asked? (branch prediction for tool calls)
Every model turn re-reads the whole context, so a turn whose only job is to fetch something costs about the context
size at the cache-read price, whatever the fetch returns. Many such turns are predictable from the turn before:
a Grep that names 2 files is followed by a Read of one of them; a Read is followed by a Read of the same file further
on. A rule that sees turn N's calls and results and appends the likely next result to turn N would save turn N+1.
This tool replays real transcripts against a set of such rules and prints, per rule: how often it would fire, how
often the model's next turn was exactly the predicted fetch (hit), the context tokens those turns re-read (saved),
and the bytes a fire would add (cost, paid by every later turn until compaction). No rule is switched on here; it
measures which rules would pay.
before it in the turn; then one stderr line.
deck lace prophet [PATH...] [--days N] [--json]
ABOUT = "replays transcripts: which next tool calls were predictable from the turn before, and what answering early saves"
Card 101 (bred from ledger.cite x one-ahead-claims). Stop hook, silent unless an outcome sentence has no tool result
READ_ONLY = ("Read", "Grep", "Glob", "LS")
PATH_RX = re.compile(r"(?:[A-Za-z]:)?[\w./\\-]+\.\w{1,6}")
TEST_RX = re.compile(r"\b(?:pytest|unittest|npm (?:run )?test|cargo test|go test|ctest|make test)\b")
OUT_TURN = 80  # output tokens a fetch-only turn writes (the call itself), at 5x input price
ADD_BYTES = {"grep_read": 6000, "glob_read": 6000, "read_more": 8000, "edit_check": 1500, "fail_read": 3000}
def _turns(path: str) -> list:
"""Transcript -> [{"calls": [(name, input, result_text, error)], "ctx": tokens re-read}], one per assistant id."""
turns, by_id, by_call = [], {}, {}
f = open(path, encoding="utf-8", errors="replace")
if '"message"' not in ln:
Why: a claim needs its evidence first. Cost every session: one hook run a turn, 0 bytes at start. Measured: not measured.
msg = rec.get("message") if isinstance(rec, dict) else None
