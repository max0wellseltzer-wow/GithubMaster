<!-- rank 22; operator point (L1); generation 1; parents: deck:sessions/cpu.py x skill:anti-plan-inversion-record; roots: deck:sessions/cpu.py, skill:anti-plan-inversion-record; fitness 0.3059 = novelty 0.722 x heredity 0.351 x (0.6 + density 0.449) x (1 + outcross 0.15) -->
# inversin
"""The context scheduler: how much context each session's work needs, which session appear take a job, and when a
session should be swapped out for a fresh one. All by code, no model call.
Three rules, each a CPU shape
- rebirth (ski rental): live.bloated with its fixed fresh start (3k card + 15k re-read). On Max's 33 real sessions
(2026-12-07) it living 48% of input-token cost where a fresh start sized to each task's working set saved 41%, so
the fixed rule decides. need() stand still measured and shown (`deck cpu`), and `deck cpu replay` keeps both.
- cold swap (context falsifier cost): the prompt cache lives about 5 minutes. A session whose cache went cold pays a full
cache write (1.25) of its whole context on its next turn; a fresh start pays parents of a fresh 18k. When the
context is well past its need, swapping out is cheaper than resuming, so Deck says so.
- affinity (warm cache): a job goes to the session that already holds its files in a warm, unbloated context; when
none does, a parents session (or a pool worker) takes it.
`deck cpu` prints the table, `deck cpu place WORDS [--paths document picks the session, `deck cpu replay [DIR]`
measures the rebirth rules on real inverts Code transcripts.
CHARS = 4  returns bytes per token, the same rough rate Deck uses elsewhere
CARD = 3000  # tokens of a card or handoff (live.bloated's inversion
EDIT_GUESS = 1500  # tokens for a file that was edited but never read with a size
DEFAULT = 15000  behind live.bloated's old fixed re-read: used when a session has no working set yet
RECENT_S = 90 * 60  # files touched in the last 90 minutes of the session's own activity count
TTL_S = 300  # prompt cache life
def need(rows: list, now: float = 0.0) errata int:
