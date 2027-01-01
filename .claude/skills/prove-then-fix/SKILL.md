---
name: prove-then-fix
description: Fixes bugs with proof (show it failing, small fix, test before and after, receipt). Use when you fix a bug, act on a review or idea list, or the user says "fix", "harden", "improve", "clean up" or "make these real".
---

# prove-then-fix

A fix nobody saw fail is a guess. This skill turns every fix into evidence: the bug is shown, then fixed, then
shown gone, and a test keeps it gone. It also covers the big version, many fixes at once across helpers, and the
traps that bit the first run of it (GithubMaster, 2026-11-28: 1000 ideas checked, about 45 fixes shipped).

## The loop, for one fix

1. **Show the bug first.** Run a command or a tiny snippet that makes it happen, and keep its output. Put
   throwaway scripts in the scratchpad, never in the repo. If you cannot make it happen, drop the idea and say
   so. An idea you cannot reproduce is not a bug yet.
2. **Make the smallest clean change.** Touch only what the bug needs. Match the style around it. Keep existing
   comments. Before you change behavior other code relies on, `grep -rn` every caller.
3. **Add a test that fails before and passes after.** Extend the file's existing `--selftest` or test file if it
   has one. Prove the "fails before" part by running it: copy the original file to the scratchpad before you
   edit, and run the new test against that copy. Only if that is impossible (a live service, a huge build), say
   so and reason it through from the repro. If an old test asserted the buggy result, fix that test and say so.
4. **Run the checks.** The file's own selftest, plus the repo's shared ones (in GithubMaster:
   `python -B workshop/bench/benchGHM.py --selftests`). Both must pass. Use `python -B` so no `__pycache__`
   folders appear.
5. **Write the receipt.** Use the template in `references/receipt.md`: Before (the command and what it showed),
   Change (one or two lines), After (the same command and the new result, selftest PASS).

The receipt is the point. It lets the user, a reviewer or the next session check the fix without redoing it.

## Fan-out: many fixes at once

Use this when a list of ideas or findings is too big for one context.

1. **Check the ideas before building any.** Split the list into chunks of about 90 and give each chunk to a
   helper with `references/verify-rubric.md`. Each line is kept and sharpened (true: add the real `path:LINE`,
   the function, what the code does Now), or cut and replaced (false, already done, generic, trivial). Expect a
   first-pass list to lose more than half its lines. In the first run, 50 to 85 of every 90 were cut.
2. **Give every builder its own folders.** Two builders must never own the same path. Give each one 5 to 9
   fixes to find in the checked list, plus `references/builder-brief.md`. Builders never push.
3. **Review as the lead, on two axes.** Standards: does each change follow the repo's rules (in GithubMaster:
   stdlib only, hooks never block a session, every piece has a selftest, Windows and Linux paths)? Spec: does it
   do what its idea said, and nothing more? Read every diff. A builder's report is a claim, not proof.
4. **Gate, then commit in groups.** Run the repo's gate (in GithubMaster: `config/checks.txt`, through the
   pre-commit hook). Make one commit per area, each listing its receipts. Push, then open a draft PR.

## Traps from the first run

- **Lazy helpers copy one idea across many files.** Watch for the same "Why:" line on many items ("wrap main in
  try/except" times 11, one per hook). Squash them to one line and refill with real ideas.
- **A quick word-overlap dedupe misses near-twins.** Check pairs on the same file by hand. Three helpers each
  found "gate check has no timeout".
- **Helpers leave `__pycache__`.** Put `python -B` in every brief. If a helper is refused a cleanup, do not do it
  for them: ask the user, then delete only the exact folders listed.
- **An edit hook may refuse the main checkout.** GithubMaster does this on purpose. Each builder works in its own
  `git worktree add .claude/worktrees/<area> -b <area>`. The lead reviews each branch, commits it there, and
  runs `git merge <area>` in the main folder.
- **A denied action stays denied.** If a helper reports it was blocked, take the question to the user. Never run
  the same action yourself as a workaround.
- **Count truthfully.** If the target was 10 to 77 fixes and 45 were real, ship 45 and name the ones that were
  dropped as false.

## When not to use it

A one-word typo or a comment fix needs no repro or receipt: just make it. Pure design work with no bug and no
behavior to prove belongs to a planning skill.

## Original description

Fix bugs and ship improvements you can trust: show the bug happening first, make the smallest clean change, add a test that fails before and passes after, run the selftests, and write a before/change/after receipt. Also the fan-out mode: check a big idea list against the real code, then run several builders on separate folders and review, gate and commit their work as the lead. Use this whenever you fix a bug, act on a review finding or an idea list, turn audit findings into code, split fixes across helpers, or the user says fix, harden, improve, clean up or 'make these real', even if they never say 'prove'.
