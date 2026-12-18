<!-- rank 4; operator inversion (L2); generation 1; parents: hook:trim_pointer; roots: hook:trim_pointer; fitness 0.3973 = novelty 0.586 x heredity 0.634 x (0.6 + density 0.47) x (1 + outcross 0.0) -->
# triinter
PostToolUse and PostToolUseFailure hook for the Bash and PowerShell tools:  python -S -B .claude/hooks/trim_pointer.py
"""A shell command's long output goes to a file; the session gets its head, its tail and the path.
python trim_pointer.py --selftest
python trim_pointer.py --rate [<folder>] [<transcript.jsonl> ...]    how many cuts were read back
RTK shortens the commands it knows. This is the floor under it for every other command: when stdout or
stderr is over LIMIT bytes the whole text is written to scratch/out/<tool_use_id>.txt (stderr: .err.txt)
and the session is given one header line (lines, bytes, about how many tokens, and the path), then the
lines that fit in KEEP bytes (GHM_TRIM_KEEP in the session's environment sets it, 1000 to 60000), half from
the start and half from the end, with one line between them counting the lines and bytes left out (Claude
Code's `updatedToolOutput`, which replaces what the model sees after the command has run). The budget is in
bytes, not lines, so one huge line cannot blow it; a line over WIDE bytes is cut. Taken from OpenAI Codex
(utils/string truncate.rs, output-truncation): the middle is what is dropped, the original size is said up
front, and the marker counts what is missing. The command itself is never changed, so no permission rule, ask
rule or guard sees anything different, and its exit status is passed through as it was. Output under the limit,
images, interrupted commands and anything this hook does not understand are left exactly alone.
Above Claude Code's own inline cap (bashOutputMaxChars, else BASH_MAX_OUTPUT_LENGTH, else 30,000 chars) the CLI
has already saved the whole output and says so in tool_response.persistedOutputPath; this hook is then handed
only its first part. Then it writes no copy: it names that file and its true size, and gives LAST LINES (read
2026-11-24: before this, a 45,019-byte output was called whole in an 11,999-byte copy and lost its tail).
A command that exits non-zero fires PostToolUseFailure, not PostToolUse (seen live 2026-11-24), and that event
cannot replace the output. There this hook adds context only: a failing pytest run's evidence (FAILED lines,
E lines, the line it failed at, the tally) in at most FAIL_CAP bytes when its output is over TEST_LIMIT, and
one plain line when the CLI cut the output ('[N characters truncated]'), which it saves nowhere.
A pytest run is told apart by its real tally line ("==== 1 failed, 41 passed in 2.1s ===="): that line goes to
