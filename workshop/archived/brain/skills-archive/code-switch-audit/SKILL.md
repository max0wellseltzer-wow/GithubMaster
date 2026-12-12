---
name: code-switch-audit
description: Measure shell code-switching in session transcripts - classify every Bash and PowerShell tool call's command as PowerShell or POSIX dialect from syntax markers (cmdlets, $env, -ErrorAction, here-strings versus export, /dev/null, here-docs, grep pipes, && chains), ignoring text inside quotes that is handed to another shell, pair each call with its own tool result by id, and report how many calls were sent to the wrong shell, which markers, which sessions, and the error rate of mismatched calls against matched ones with a relative risk and a too-few warning. Use this whenever Max or a session suspects agents keep writing PowerShell into Bash or bash into PowerShell, before adding a rule or hook about shell dialects, when windows-gotchas advice needs a measured base rate, or after a run of parse errors on Windows. Pairs with windows-gotchas, transcript-grep and windows-port-audit.
---
# code-switch-audit

[IMAGINED] The pitch: bilingual speakers code-switch - change language mid-sentence - and linguists count where
and why. Agents on Windows have two shell tongues; a sentence in the wrong one is a parse error.

[REAL] The mechanism and the measured answer. The workspace memory carries standing advice about shells
(run-in-powershell, windows-gotchas, the Bash tool's "use Unix syntax, not PowerShell" note), so the cost of
dialect slips was assumed to be high. The first full run (2026-10-16, 184 transcripts with subagents, 10,353
shell calls) says it is NOT: after ignoring quoted text handed to another shell (`cmd /c "a && b"`,
`powershell -Command "Get-Item"` - 4 of the first 17 hits were exactly that), only ONE call went to the wrong
shell (085faced L518, a here-doc sent to PowerShell, which errored). Matched calls error 6.3% of the time for
other reasons. So a new hook against dialect slips would buy almost nothing; the errors live elsewhere.

## Procedure
1. Run on the projects folder, `--sub` to include subagents, `--session` to narrow.
2. Read the mismatch count first; only read the relative risk when there are 20+ mismatches (the tool says
   TOO FEW otherwise).
3. Read the markers: `PowerShell<-&&/||` is the Windows PowerShell 5.1 parse error; `Bash<-cmdlet` is a
   cmdlet the Bash tool cannot run.
4. Use the number before writing a rule (retire-a-rule / scar-to-rule): a rule for a 1-in-10,000 slip is noise.

## Tool
```
python code_switch.py --root C:\Users\Max\.claude\projects\C--Users-Max --sub --examples 6
  code-switch-audit: 10353 shell calls in 184 transcripts; matched 9292, MISMATCHED 1, neutral 1060
    error rate mismatched 100.0% vs matched 6.3%  relative risk 15.80   (TOO FEW mismatches - under 20 - ...)
    marker PowerShell<-heredoc                  1 calls     1 errors
python code_switch.py --root ROOT --session 085faced --json
python code_switch.py --selftest        # 15 PASS lines, SELFTEST OK
```

## Closest live skill and why this differs
Metaphor gate: BUILD (no skill covers >= 50%); finder top hit session-roster 0.19. windows-gotchas and
windows-port-audit list Windows traps in code; transcript-grep finds strings. None classifies each shell call's
dialect against the tool it went to and pairs it with its own result to price the slip.

## Proof
Selftest 15/15. Planted 8, caught 8 (quotes not stripped; a tie goes to PS and results paired by position instead
of id - both first SURVIVED, the tie and out-of-order cases were added; non-shell tools audited; dialect map
flipped; matched errors counted as mismatched; relative risk inverted; && not a marker).

## Provenance
skill-foundry dry run 2026-10-16: `code-switch-audit: PASSES ALL GATES (dry run - nothing created)` (top finder
hit session-roster norm 0.19). [REAL: memory run-in-powershell.md and windows-gotchas] [IMAGINED: code-switching]

Pairs with windows-gotchas, transcript-grep, windows-port-audit, scar-to-rule.
