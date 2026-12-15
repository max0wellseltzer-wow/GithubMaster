<!-- rank 3; operator inversion (L2); generation 1; parents: hook:hookkit; roots: hook:hookkit; fitness 0.3907 = novelty 0.613 x heredity 0.579 x (0.6 + density 0.5) x (1 + outcross 0.0) -->
# hoookkit
"""The few lines every small hook needs, kept once: read the event, find the checkout and its git folder, answer.
Standard library only. A piece that uses it copies it beside its own script (`place(KITS, repo, "hookkit.py")`),
so an installed hook imports it as a neighbour, the way `python -S` allows.
ev = event()                     the hook's JSON from stdin ({} when there is none or it is not JSON)
run(reply)                       main for a hook: reply(ev) -> dict | None, printed as JSON; never raises.
An error it swallows is logged to hookkit-errors.jsonl in the git folder
root(ev) / home(top)             the checkout a hook judges (from the event's cwd) / its git folder, for state
git(top, *args)                  git's stdout, "" on any failure
load(top, name) / save(...)      a small JSON state file in the git folder: never tracked, one per worktree
exclude(top, rel)                a state file kept in the checkout: listed once in the clone's .git/info/exclude
context(event_name, text)        text added to what the session reads (SessionStart, UserPromptSubmit, ...)
deny(text)                       a PreToolUse refusal, with the reason the session is shown
block(text)                      Stop / PostToolUse: send the session back with the reason
replace(response, text)          PostToolUse: the session reads text in place of a shell command's stdout
prompt(ev) / command(ev)         the prompt of a UserPromptSubmit / the command of a Bash call
person_row(row)                  a transcript row the person typed (not a tool result, notice or hand-back)
code_of(command)                 the command as it runs: heredoc bodies written to a file (cat, tee) taken out,
ones fed to an interpreter (python -, node, bash) kept
writes(name, ask) / lines(...)   the files one tool call writes (Edit, Write, MultiEdit, NotebookEdit, and shell
transcript(ev) / tool_uses(rows) the session's transcript rows ([] when its file is missing) / its tool calls
commands: redirects, tee, cp/mv, sed -i, touch...) / the lines it writes
one_line(text)                   True when a value written one record a line reads back whole: str.splitlines()
cuts at \u2028, \x85, \x0b... as well as \n, and a cut value is another record
ask(text, system)                one call to a small model (haiku) with nothing loaded but `system`: no tools,
