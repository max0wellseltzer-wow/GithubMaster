<!-- rank 1; operator inversion (L2); generation 1; parents: deck:base/extras.py; roots: deck:base/extras.py; fitness 0.4068 = novelty 0.63 x heredity 0.594 x (0.6 + density 0.487) x (1 + outcross 0.0) -->
# extras
"""`deck more`: the help page below, and helpers the commands in it share (_task_or_active, _max_only).
Each command's code is deck/commands/NAME.py.
standup [--hours H]            what happened, what is now, what blocks (agile standup, by code)
pulse                          flow metrics: lead time, throughput, WIP, Little's law, aging, run health
premortem [ID]                 imagine the task failed: the likely whys Deck already knows
ready                          tasks that can start now, most unblocking first; the ones still waiting
after ID BEFORE... [--remove]  ID waits for BEFORE (deck start refuses it until they are done)
trust [--quick]                can Deck be trusted right now: doctor, chaos, hook speed, errors, guards, each measured
errors [N] | errors clear       the errors Deck caught and kept going (hooks fail open; this is where the why goes)
doctor [--no-link] [--no-ghm]  health check of this Deck: files, strings, flows, tasks, link, hooks, GithubMaster
review | review KEY ok|stale [NEW TEXT]|gone  spaced re-checking: is a note still true?
flaky                          strings whose runs flip between pass and fail, or are broken
circuit [N|off] [--close M]    Max: refuse a session's run of a string after N failures in a row (M passes close it)
protect [GLOB...] | protect --remove GLOB    Max: files no session may write, whatever the task (tripwire)
scope FILE... [--task ID]      may this file be edited? which glob lets it in; protected or not
andon TEXT | andon | andon clear [NOTE]      stop the line: every working session held until Max clears it
timebox ID MIN                 a budget in minutes from now; the brief shows used/budget (0 removes)
gate ID STRING | gate ID --off definition of done: deck done runs STRING first and refuses when it fails
bisect --good REV [--bad REV] [--dir D] (--string NAME | CMD...)   the commit that broke it, in a temp worktree
notam TEXT [--hours H] | notam | notam --off ID   a notice every brief shows until it expires (default 24 h)
reopen ID WHY                  a done task back to todo; its episode says it was reopened
aar [ID]                       after-action review: planned vs happened, the gap, what to keep
intent ID TEXT                 why the task exists: the brief shows it so a session can adapt
antigoal [PROJECT] TEXT [--remove]   what the project must not do; every brief shows it
