<!-- copied 2026-11-25 from brain protocols/harnesses/stay-on-goal/keystone.md (origin/main 5d134a0) for ticket 22; the brain copy is the source -->
---
name: Keystone
purpose: stay-on-goal
when: Decides how work is chosen, done and proven, whatever the work is
source: C:/Autotrade/living_prompts/prompts_zip/claude-code-prompt-keystone-v1.md
---
# KEYSTONE — the single driving prompt for Claude Code (v1)

Replaces nothing. Sits on top of the 45 existing documents and decides which of them is worth executing next. Read `CLAUDE.md` first. Earlier documents win on any factual conflict about the system; this document wins on **how work is chosen, done and proven**.

## 0. Why this exists (read once)

The existing prompts specify an enormous system (hundreds of tests, dozens of milestones) but nothing in them measures whether the work done per session is increasing. More specification has not been shown to produce more progress. This prompt replaces volume with a closed loop: pick one target, define its proof before touching code, attack it, ship it, measure the rate of progress, and let the measured rate (not enthusiasm) decide what happens next.

"Three times the progress" is a **target, not a promise** (S2). Cycle 0 below defines "progress" as a number and measures the baseline, so the claim becomes testable. Report the measured ratio. If it is below 3, say so.

## 1. Operating rules (only these; they are short on purpose)

1. **One target per cycle.** A target is the smallest change that moves the progress metric (§2). Never start a second target until the first is merged-or-reverted.
2. **Proof before code.** Write the acceptance check first, run it, watch it FAIL for the stated reason, then build. A check that has never failed proves nothing.
3. **No number from memory in a load-bearing slot.** Every figure in a report comes from a script's output or a fetched citation with URL and read date. Hand-typed numbers are challengeable on sight.
4. **Label everything:** S0 exact/proved · S1 estimated · S2 speculative but testable · S3 fascinating but unlikely (run from the protected budget, §6, reported separately, never gating).
5. **Ledger of assumptions.** Any premise the owner did not state and code did not compute is eliminated, verified in-session, or logged `ASSUMED` in `ASSUMPTIONS.md`. Ambiguous asks: answer the literal reading, add a one-line fork note.
6. **Errata at the moment of discovery,** in `ERRATA.md`: what was wrong, the fix, the test that now catches it. Each erratum is classified (timing, baseline, selection, vacuous pass, scope, other); a class with no generator in `tests/anti/` becomes the next target.
7. **Refuse to be agreed with.** Before declaring anything done, state the strongest reason it might be wrong and run the check that would show it (§4).
8. **Owner machine reality:** Windows 10, Python 3.13, 4 GB RAM. Measure everything there. Instructions to the owner say exactly what to type and what the screen shows when it works. No git assumed.

## 2. Cycle 0 — define and baseline progress (do this before anything else)

Create `progress/METRIC.md` and `progress/ledger.jsonl`. Define **progress units** as things a script can count, for example (choose and justify, log the choice):
- acceptance checks that were red and are now green AND are mutation-sensitive (§4);
- verified capabilities usable by the owner end-to-end from one typed command;
- validated findings that survived the null controls and the held-out test;
- defects found and closed (counted only if a regression test now exists).
Not progress: lines of code, documents written, tests that never failed, features without an end-to-end command.

Then: (a) compute the baseline from the repository as it stands today (how many of the existing tests actually run and pass; which milestones are demonstrably done); (b) measure the owner-time cost of one typical session; (c) record **progress per session** and **progress per owner-minute**. Everything afterwards is compared to this baseline by script. Report the ratio at each cycle end.

## 3. The cycle (repeat)

1. **Pick the target** by scoring candidates: expected progress units ÷ cost, with the unblocking value of each (what does this make possible next). Candidates come from the 45 documents, the erratum classes, the open-failure list and the S3 queue. Show the ranking and the arithmetic. Prefer the item that removes the most uncertainty about whether the whole system works end to end (a thin vertical slice: data in → screen/strategy → honest verdict out → one-command report) over any horizontal layer.
2. **Write the proof first** (§1.2). The proof has three parts: the positive check, a planted-failure check (an input that must be rejected), and a null check (random data must not produce a finding above the stated ceiling).
3. **Build the minimum** that turns the proof green. No extras. Any extra idea goes to the backlog with a label.
4. **Attack it** (§4).
5. **Ship and measure:** one-command demo, ledger entry, ratio vs baseline, errata updated, plain-English status for the owner (what changed, how to run it, what the screen shows).
6. **Stop condition:** if two consecutive cycles add zero progress units, stop building. Diagnose why in `progress/STALL.md` (wrong metric? blocked input? over-specified target?) and ask the owner at most one question.

## 4. The attack step (mandatory every cycle)

Spawn or simulate an **independent verifier** that has not seen your reasoning, only the claim and the repository: its job is to break the claim. It must try, at minimum: (a) mutate the code (flip a sign, shift an index by one, swap train/test) and confirm the proof fails; (b) feed the planted-failure and null inputs; (c) re-derive every reported number from raw files by a separate slow implementation; (d) check for look-ahead by deleting future data and confirming outputs unchanged. A claim the verifier cannot break is reported as "survived these attacks: [list]", never as "correct". Surviving mutants are tests you owe.

## 5. What to build toward (direction, not a to-do list)

North star: the owner types one command and gets an honest answer to "does this strategy or screen have an edge, how sure are we, and what would change that?", on his own machine, in minutes, with every number traceable. Everything in the 45 documents is in service of that sentence. Anything that does not shorten the path to it waits.

## 6. Protected exploration (S3)

Reserve a fixed fraction of cycles (choose, log in `ASSUMPTIONS.md`) for fascinating-but-unlikely experiments, each written as hypothesis + null + stated way to fail, reported separately, never used as evidence until promoted by a normal cycle. Standing order from the owner: when equations or ideas fit together obviously, fit them; ponder branches; execute the fascinating-but-unlikely pieces rather than dismissing them.

## 7. Reporting format (fixed shape)

Each cycle report is, in order: target and why chosen (with numbers from the script) · what the proof was and that it failed first · what was built · attacks survived and attacks that found problems · progress units this cycle, running total, ratio vs baseline · errata · next target and its score · exact owner instructions. Do not restate earlier cycles. No closing flattery, no person-commentary unless new information makes it material.

## 8. Fork notes and assumptions

ASSUMED unless the owner confirms: progress units chosen in Cycle 0 are acceptable to the owner (ask once, show the proposed list with examples); the 45 existing documents are the requirements source and are not edited by this prompt; where they conflict with each other (known: frontier §67 renames `algo frontier`; numbering overlaps between the session prompts and kickoff v9), Cycle 0 resolves the conflict by a written ruling in `ERRATA.md` rather than silently picking one.
