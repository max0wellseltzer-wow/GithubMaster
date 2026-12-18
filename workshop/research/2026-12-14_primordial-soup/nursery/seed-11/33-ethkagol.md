<!-- rank 33; operator mediant (L0); generation 1; parents: deck:lace/speechact.py x preset:t20-list-longrun; roots: deck:lace/speechact.py, preset:t20-list-longrun; fitness 0.2759 = novelty 0.466 x heredity 0.478 x (0.6 + density 0.478) x (1 + outcross 0.15) -->
# speechast
"""speechact: the promises, questions and assumptions in a session's last message are filed in Deck by code.
What it removes: the turn where a session (or Max) reads the final report back and copies its "I'll do X later",
"should I...?" and "I assumed..." into the seed bank or the question list, and the turn a later session spends
finding them again. A sentence is a speech act (J. L. Austin, How to Do Things with Words, 991; J. R. Searle,
"A classification of illocutionary acts", Language in Society 4(2), 988): commissives (a promise or deferral),
directives (a question to Max) and assertives with a hedge (an assumption). KQML (Finin et al., 999) typed agent
messages the same way. Here the type comes from a few regexes, not a model call.
At stop (not when the stop hook is already active) it reads ev.last_words, else the last assistant text of the
transcript (read from the end), and files:
follow-ups / deferrals -> seeds      (core op seed_add)
open questions to Max  -> questions  (core op question_ask)
assumptions            -> notes tagged "assumption" (core op note_set)
Each sentence is filed once per session (text hash). Max sees one line; the stop is never blocked.
Escape: `deck lace off speechact`; drop a wrong one with `deck seed --drop S3` or `deck answer KEY TEXT`.
Risk: regexes miss some acts and catch some that are not (a quoted "TODO:" in a code sample). Lines inside code
fences are skipped, and at most a few of each kind are filed per stop.
ABOUT = "files the last message's follow-ups (seeds), questions to Max and assumptions in Deck, no model call"
r"\bI(?:'ll|\s+will)\b[^.?!]*\b(?:later|next\s+(?:session|time)|tomorrow|afterwards|in\s+a\s+follow[- ]?up)\b"
r"|\bnext\s+session\s+(?:should|can|must|will)\b|\bleft\s+(?:for|to)\s+(?:later|a\s+later|the\s+next)\b"
r"|\bTODO:|\bnot\s+done\s+yet\b|\bout\s+of\s+scope\b|\bfollow[- ]?ups?\b|\b(?:deferred|parked)\s+(?:for|until|to)\b"
r"|\bstill\s+(?:to\s+do|open|missing)\b", re.I)
ASK = re.compile(r"\b(?:should\s+I|shall\s+I|do\s+you\s+want|would\s+you\s+(?:like|prefer)|want\s+me\s+to"
r"|let\s+me\s+know|which\s+(?:one\s+)?do\s+you|can\s+you|could\s+you|Max\b)", re.I)
YOU = re.compile(r"\b(?:you|your|Max)\b", re.I)
