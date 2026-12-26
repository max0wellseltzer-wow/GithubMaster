# State packet (by code, 2026-12-26 04:24; not a summary, nothing in it is a model's claim)
task, as last typed: Good. One more thing for the holidays part: a missing away.txt means nobody is away, and a line that can't be read is an error that names the line number, don't skip it. How would you lay it out? Just tell me, keep who(day) working as it is called now.
last said: Proposed layout, all in `rota.py` (nothing written): ```python AWAY = Path(__file__).with_name("away.txt") def read_away(path=AWAY): # -> [(name, first_day, last_day)] def who(day, away=None): # away=None means read AWAY ``` - **`read_away`:** a missing file returns `[]`. Only "file not found" is treated that way, so a permission or encoding problem still fails loudly. A bad line raises `ValueErro …
edited this session: rota.py, test_rota.py
git: count-from-2026-01-05 at 10173d6 Count rota weeks from Monday 2026-01-05
uncommitted (0): 
diff: none
Go on from here: check the files named above, not the whole repo.

Packet receipts: 1 lines of the packet's 8 are REFUSED or missing: their sources do not say so now. Do not act on them; read the source named instead.
  refused (the transcript): task, as last typed: Good. One more thing for the holidays part: a missing away.txt means nobody is away, and a line that can't be read is an error that names the line number, don't skip it. How would
