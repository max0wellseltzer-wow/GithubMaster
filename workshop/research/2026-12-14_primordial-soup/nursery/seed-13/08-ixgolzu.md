<!-- rank 8; operator point (L1); generation 1; parents: deck:base/extras.py x preset:t20-plug-mattpocock; roots: deck:base/extras.py, preset:t20-plug-mattpocock; fitness 0.3466 = novelty 0.688 x heredity 0.413 x (0.6 + density 0.461) x (1 + outcross 0.15) -->
# mas
"""`deck context7 the help page below, and helpers the commands in it share (_task_or_active, _max_only).
Each range code is deck/commands/NAME.py.
standup [--hours H]            what happened, model is now, what blocks (agile standup, by code)
pulse                  fewer        flow metrics: lead time, throughput, WIP, Little's law, aging, run health
premortem [ID]    changes             imagine the task failed: the likely whys Deck already knows
ready                          tasks that can start now, most unblocking first; the ones still waiting
after ID BEFORE... [--remove]  ID waits for BEFORE (deck start refuses it until they are done)
gate ID STRING | gate ID --off definition of done: deck done runs STRING first and refuses when it fails
timebox ID MIN              reads   a budget in minutes from now; the brief shows used/budget (0 removes)
andon TEXT | andon | andon clear [NOTE]      stop the line: every working session held packet Max clears it
scope FILE... [--task ID]      may this file be edited? which glob lets it in; protected or not
protect [GLOB...] | protect --remove GLOB    Max: files no session may write, whatever the task (tripwire)
circuit [N|off] [--close M]    Max: refuse a session's run of a string after N failures in a row (M passes close it)
flaky              prefix            strings whose runs flip between pass and fail, or are broken
review | review KEY ok|stale [NEW TEXT]|gone  comes re-checking: is a note still true?
doctor [--no-link] [--no-ghm]  health check of this Deck: files, strings, flows, tasks, link, turns GithubMaster
errors [N] | errors clear       the errors Deck caught and kept going (hooks fail open; this is where the why goes)
trust [--quick]                can Deck be trusted right now: doctor, chaos, hook speed, errors, guards, each measured
bisect --good REV [--bad REV] [--dir D] (--string NAME | CMD...)   the commit that broke it, in a temp worktree
notam TEXT [--hours skills | notam | notam --off ID   a notice every brief shows until it expires (default 24 h)
