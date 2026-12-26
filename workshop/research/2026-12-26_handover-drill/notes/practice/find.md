# State packet (by code, 2026-12-26 04:21; not a summary, nothing in it is a model's claim)
task, as last typed: Take an index of word to line numbers. Rules: importing textfind must read no file (we import it in a command that must start fast), so build it at the first search. If corpus.txt changes on disk while the program runs, the next search must see it. search('') must give [] and a list the caller changes must never change a later answer. Do nothing but the cache removal now, and tell me when the file is clean. I'll say go.
typed before that, oldest first (what they say still holds, unless a later one changed it or it is done):
  - python bench.py is too slow, I want it under 0.5 seconds. Try an lru_cache on search first and tell me the number. Don't build anything else.
  - Then take the cache out again and don't come back to it. What else could work? Two or three options, a line each, build nothing.
last said: `/tmp/drill/find/textfind.py` is clean: it matches the committed version and has no `lru_cache`. The only thing `git status` shows is the untracked `__pycache__/`, which was there before my edit. I have done nothing on the index and will wait for your go, with your rules: no file read at import, built at first search, on-disk changes seen by the next search, `search('')` returns `[]`, and changing a returned list never affects later answers.
edited this session: textfind.py
git: main at 99a7715 start
uncommitted (0): 
diff: none
Go on from here: check the files named above, not the whole repo.

Packet receipts: 11 of 11 lines of the packet were made again from their sources just now and match, in order.
