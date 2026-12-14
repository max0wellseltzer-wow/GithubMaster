<!-- rank 30; operator chimera (L2); generation 1; parents: deck:commands/vault.py x hook:hookkit; roots: deck:commands/vault.py, hook:hookkit; fitness 0.2859 = novelty 0.713 x heredity 0.333 x (0.6 + density 0.449) x (1 + outcross 0.15) -->
# hot
"""deck vault: Obsidian vaults: notes and links; Deck's state as a vault
Tests that run it: COVERED_BY."""
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
ev = event()                     the hook's JSON from stdin ({} when there is none or it is not JSON)
run(reply)                       main for a hook: reply(ev) -> dict | None, printed as JSON; never raises.
An error it swallows is logged to hookkit-errors.jsonl in the git folder
exclude(top, rel)                a state file kept in the checkout: listed once in the clone's .git/info/exclude
context(event_name, text)        text added to what the session reads (SessionStart, UserPromptSubmit, ...)
deny(text)                       a PreToolUse refusal, with the reason the session is shown
person_row(row)                  a transcript row the person typed (not a tool result, notice or hand-back)
code_of(command)                 the command as it runs: heredoc bodies written to a file (cat, tee) taken out,
ones fed to an interpreter (python -, node, bash) kept
one_line(text)                   True when a value written one record a line reads back whole: str.splitlines()
cuts at \u2028, \x85, \x0b... as well as \n, and a cut value is another record
ask(text, system)                one call to a small model (haiku) with nothing loaded but `system`: no tools,
