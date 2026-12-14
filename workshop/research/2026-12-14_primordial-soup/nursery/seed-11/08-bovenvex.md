<!-- rank 8; operator apoptosis (L0); generation 1; parents: deck:base/extras.py; roots: deck:base/extras.py; fitness 0.3611 = novelty 0.687 x heredity 0.498 x (0.6 + density 0.456) x (1 + outcross 0.0) -->
# extras
"""`deck more`: the help page below, and helpers the commands in it share (_task_or_active, _max_only).
Each command's code is deck/commands/NAME.py.
premortem [ID]                 imagine the task failed: the likely whys Deck already knows
after ID BEFORE... [--remove]  ID waits for BEFORE (deck start refuses it until they are done)
gate ID STRING | gate ID --off definition of done: deck done runs STRING first and refuses when it fails
andon TEXT | andon | andon clear [NOTE]      stop the line: every working session held until Max clears it
scope FILE... [--task ID]      may this file be edited? which glob lets it in; protected or not
protect [GLOB...] | protect --remove GLOB    Max: files no session may write, whatever the task (tripwire)
circuit [N|off] [--close M]    Max: refuse a session's run of a string after N failures in a row (M passes close it)
review | review KEY ok|stale [NEW TEXT]|gone  spaced re-checking: is a note still true?
doctor [--no-link] [--no-ghm]  health check of this Deck: files, strings, flows, tasks, link, hooks, GithubMaster
bisect --good REV [--bad REV] [--dir D] (--string NAME | CMD...)   the commit that broke it, in a temp worktree
notam TEXT [--hours H] | notam | notam --off ID   a notice every brief shows until it expires (default 24 h)
antigoal [PROJECT] TEXT [--remove]   what the project must not do; every brief shows it
expire [--days N]              Max: drop queued strings waiting longer than N days (7)
blindspots [ID] [--dir D]      files in the task's paths no session ever opened
tag NAME | tags | diff NAME    snapshot the state; what moved since a snapshot
forget-topic WORDS [--yes]     the notes about a dead idea; --yes (Max) archives them all
understand TEXT                reverse brief: say what you think you are doing; Deck checks it
corrections [--days N]         notes revised lately: old text and new
