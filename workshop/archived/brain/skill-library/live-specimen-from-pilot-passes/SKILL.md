---
name: live-specimen-from-pilot-passes
description: Use this whenever a pilot result lists passing names and you want one guess about one of them taken to a gate in the same turn, with a second frame that makes the fact a discovery or a joke.
---

# live-specimen-from-pilot-passes

1. Run `tail -n 1 brain/ideas/2026-11-01_primordial-soup/pilot/RESULT.md | sed 's/.*passes: //' | awk -F', ' '{print NF" names, first "$1}'` to count the sample B names.
2. Pick the first name and write one falsifiable guess about it in a single sentence.
3. Name a second frame, such as a library catalogue or a kitchen rota, where the same pass count is either absurd or a discovery.
4. Take the guess to its gate before the turn ends and report pass or fail. Edit nothing.

Born from: register. Lens: Koestler bisociation. Parents: one-ahead-claims, pilot-pass-giveback-check.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 2, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
