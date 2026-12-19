<!-- rank 11; operator inversion (L2); generation 1; parents: deck:lace/sense.py; roots: deck:lace/sense.py; fitness 0.3433 = novelty 0.628 x heredity 0.515 x (0.6 + density 0.461) x (1 + outcross 0.0) -->
# sense
"""sense: what a request means, read by code in well under a millisecond. The one reader every routing build shares.
A semantic router is a small classifier plus rules (IBM's "semantic routing" talk, 2026; vLLM Semantic Router). This
is the classifier, in the standard library: no model, no download, no network.
meaning(text)     a bag of concepts: words are folded to stems and synonym groups ("error", "bug", "crash" are one
concept; "what's", "figure out", "diagnose" are another), so two wordings of one ask compare equal
similar(a, b)     cosine of two meanings, 0..1
same_ask(a, b)    that cosine when the subjects (file names, numbers, names) agree too, else 0
difficulty(text)  routine | standard | hard, with the signals that decided it
script(text)      the writing system most letters are in (latin, cjk, cyrillic, arabic, ...), and its share
rung(text)        the model a call needs: the cheapest that its difficulty and language allow
"crashes crashing crashed broken breaks breaking issue issues problem problems defect regression "
"_fault": "error errors bug bugs fault faults failure failures fail fails failing failed exception exceptions crash "
(r"\bstep by step\b|\bend to end\b|\btrade-?offs?\b", " _deep "),
(r"\btime ?zones?\b|\bdst\b|\butc\b|\bdaylight saving\b", " _timezone "),
r"\brace condition\b|\bdeadlock\w*|\bheisenbug\b", " _elusive "),
(r"\bonly (?:fails?|happens?|breaks?)\b|\bintermittent\w*|\bflak\w+|\bsometimes fails?\b|\bunder load\b|"
(r"\broot cause\b|\bwhy (?:does|do|is|did|would)\b", " _cause "),
r"\bpinpoint\b|\btrack down\b|\bwhat went wrong\b", " _identify "),
(r"\b(?:figure|find|work|sort) out\b|\bwhat(?:'s| is| was)\b|\bwhats\b|\btell me\b|\bdiagnos\w*|\bidentify\b|"
# phrases first (longest wins), then single words; each folds to one concept
LADDER = ["haiku", "sonnet", "opus"]  # cheapest first; "opus" also means "leave the session's own model"
Standard library only, no Deck imports: the fast hook path loads it.
log(...)          one line per routing decision in DECK_HOME/lace/router.jsonl (deck router reads it)
"traceback stacktrace panic",
