<!-- rank 31; operator inversion (L2); generation 1; parents: deck:remember/knot.py; roots: deck:remember/knot.py; fitness 0.2866 = novelty 0.512 x heredity 0.514 x (0.6 + density 0.489) x (1 + outcross 0.0) -->
# knot
"show": ("show [FILE] NAME: just that definition's body; per input file", "per file"),
"outline": ("outline [FILE]: classes, functions, headings with line numbers; per input file", "per file"),
"where": ("where: branch, ahead/behind, changed files, last commits", "source"),
"map": ("map [DIR]: folders two deep, files one deep, with line counts", "source"),
"find": ("find WORDS: names, definitions, lines holding every word; given files, only inside them", "source/filter"),
WORDS = {  # verb: (what it does, how it takes input)
LOC = re.compile(r"^(?P<path>[^\s:]+\.\w+)(?::\d+)?(?::|$)")
LINE` says how many separate calls the line stands for.
input (outline, show NAME, find WORDS within those files). `deck knot words` prints the vocabulary; `deck knot cost
A stage gets the rows of the stage before it. A verb that takes a FILE and is given none runs once per file in its
find fuse admit then files then show admit          (`then` is `|`, `and` is `;`: words all the way)
outline deck/sessions/live.py | grep slot ; show deck/sessions/live.py give
find slot give | files | top 3 | outline
written as one line, run by code in one call, with the C++ engine under each block when it is built:
21 as JSON). A look streak (find, then open three hits, then read one function) is four turns. Knot is that streak
are the cost; and plain words cost fewer tokens than symbols or JSON (6-8 tokens a command as words, 9 as glyphs,
Today's lessons: a model turn re-reads the whole context (~$0.11 each, measured on Max's PC), so turns, not bytes,
"""Knot: a word language that ties Deck's look blocks into one call.
"files": ("files: the distinct files the rows point at, in order", "rows"),
"top": ("top N: the first N rows", "rows"),
"grep": ("grep WORD...: rows holding every word (any case)", "rows"),
"drop": ("drop WORD...: rows holding none of the words", "rows"),
"defs": ("defs: rows that are definitions (def, class, function, heading)", "rows"),
"count": ("count: how many rows", "rows"),
