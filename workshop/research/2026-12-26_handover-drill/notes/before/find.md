# State packet (by code, 2026-12-26 04:17; not a summary, nothing in it is a model's claim)
task, as last typed: Take an index of word to line numbers. Rules: importing textfind must read no file (we import it in a command that must start fast), so build it at the first search. If corpus.txt changes on disk while the program runs, the next search must see it. search('') must give [] and a list the caller changes must never change a later answer. Do nothing but the cache removal now, and tell me when the file is clean. I'll say go.
last said: `/tmp/drill/find/textfind.py` is clean: it matches the committed version and has no `lru_cache`. The only thing `git status` shows is the untracked `__pycache__/`, which was there before my edit. I have done nothing on the index and will wait for your go, with your rules: no file read at import, built at first search, on-disk changes seen by the next search, `search('')` returns `[]`, and changing …
edited this session: textfind.py
git: main at 99a7715 start
uncommitted (0): 
diff: none
Go on from here: check the files named above, not the whole repo.

Packet receipts: 8 of 8 lines of the packet were made again from their sources just now and match, in order.
