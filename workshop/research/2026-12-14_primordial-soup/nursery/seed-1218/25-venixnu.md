<!-- rank 25; operator inversion (L2); generation 1; parents: deck:handoff/trim.py; roots: deck:handoff/trim.py; fitness 0.2961 = novelty 0.503 x heredity 0.573 x (0.6 + density 0.427) x (1 + outcross 0.0) -->
# trim
"""Long shell output, cut before Claude reads it (PostToolUse updatedToolOutput). Costs no tokens: done by code.
A Bash/PowerShell result over DECK_TRIM_LINES lines (default 120) or DECK_TRIM_BYTES bytes (default 12000) is saved
whole to DECK_HOME/out/ and Claude gets the head, the tail, the lines that look like errors, and the file's path (Read
it with offset/limit for the middle). Colour codes go, and runs of the same line become one line with a count.
A test run that passed (unittest's "Ran N tests ... OK", pytest's "N passed" with nothing failed, jest's "Tests: N
passed") is cut to its summary lines: a green run says nothing a count does not. A failed run keeps the failures:
pytest's FAILURES/ERRORS section is kept whole when it fits, otherwise the usual head, error lines and tail.
Off: `deck trim off` ("trim": false in DECK_HOME/config.json); one command: DECK_TRIM=0 in it. No Deck imports: the fast hook path loads it too.
HEAD, TAIL, HITS, WIDE = 15, 40, 20, 2000
r"\bexit (?:code|status) \d+|\b\d+ faults?\b)|^(?:OK|FAILED)(?: \(.*\))?\s*$", re.M)
SUMMARYISH = re.compile(r"(?i:\bRan \d+ tests? in\b|\bcollected \d+ items?\b|\b\d+ (?:passed|failed|errors?)\b|"
# tail alone (SLOPOG LEX-C: trimblind, cliphits).
# The lines that say whether a run passed: kept from the cut part too, so a trimmed run is never judged on its head and
ERRORISH = re.compile(r"error|fail|exception|traceback|panic|fatal|assert|warning: unused|^\s*E\s|\bERR!", re.I)  # npm ERR!
ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b\][^\x07]*\x07|\r(?!\n)")
return importlib.import_module("deck.handoff.scrub" if __package__ else "scrub").scrub
"""deck/handoff/scrub.py's scrub: from the package on the full path, from deck/ on sys.path on the fast one (hookrun.py)."""
def _num(env: str, default: int) -> int:
return int(os.environ.get(env) or default)
return os.environ.get("DECK_HOME") or os.path.join(os.path.expanduser("~"), ".deck")
with open(os.path.join(_home(), "config.json"), encoding="utf-8") as f:
return json.load(f).get("trim", True) is not False
except (OSError, ValueError, AttributeError):
def squeeze(text: str) -> list:
