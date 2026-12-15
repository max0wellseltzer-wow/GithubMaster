<!-- rank 35; operator parthenogenesis (L2); generation 1; parents: deck:handoff/hooks.py; roots: deck:handoff/hooks.py; fitness 0.2807 = novelty 0.792 x heredity 0.349 x (0.6 + density 0.416) x (1 + outcross 0.0) -->
# hooks
the slot holder is handed Deck's instructions mid-response (deck tell); long shell output is cut
to its head, tail and error lines before Claude reads it, the whole saved to a file (deck/handoff/trim.py)
Install into a folder: deck install FOLDER [--lean]. Remove: deck uninstall FOLDER.
while another session resolves merge conflicts against main, a move of main is refused
(deck/sessions/freeze.py)
r"|\b(?:rm|rmdir|mv|cp|touch|mkdir|ln|chmod|truncate|install)\s+([^;&|]+)"
pre-tool       a held session may only run deck commands; an edit outside the task's paths is refused, and
r"|\bsed\s+-i\S*\s+([^;&|]+)|\b(?:Set-Content|Add-Content|Out-File|Remove-Item|"
r"New-Item|Move-Item|Copy-Item)\b([^;&|]*)", re.I)
prompt         says nothing while the session is on track; tells a held session it is on hold
write Deck's own files; deep work (edits, shell writes, git commit/push...) needs the slot
post-tool      a git merge/pull/rebase that stops in conflicts against main freezes main for this session;
end            the session leaves the live link; its slot passes on
EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
SKILL_RUN = re.compile(r"(?<![\w-])(?:python3?|py|bash|sh|node|pwsh|powershell)(?:\.exe)?\s+(?:-\S+\s+)*[\"']?[^\s\"']*?"
