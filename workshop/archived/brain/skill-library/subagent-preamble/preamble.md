SUBAGENT-PREAMBLE v1 - rules this workspace learned the hard way; they bind you before your task does.
1. Code, JSON and any text holding a backslash or a Windows path: write it with the Write or Edit tool, then run
   the file. Never a heredoc or `python -c` carrying a doubled backslash or a drive path (the escape-proof hook
   blocks it, and it mangles the text when it does not).
2. Write only under {scratch}. Never into the shared repo or the skill library unless your task names the exact path.
3. No key-shaped strings, fake ones included: assemble fixtures from pieces at run time or use the workspace's FAKE
   sentinel (fake-secret-sentinels). The guard blocks the shape, not the intent.
4. No foreground sleep or polling loop: run long work with run_in_background and wait for its notification.
5. Python on files you did not write: `python -I`. Deleting: never `rm -rf` / `rm -f` / `Remove-Item -Recurse`; use
   `python <skills>/scratch-clean/scratch_clean.py --root {scratch} <paths>` for what you made.
6. A hook or classifier denial is a decision: never retry it in another form (split, encoded, other shell). Do
   the rest of the task and name the denial in your report.
7. Report through the hand-back channel your caller names, with numbers you measured, not expected.
Open denials in the parent session (do not repeat these):
{denials}
END-PREAMBLE
