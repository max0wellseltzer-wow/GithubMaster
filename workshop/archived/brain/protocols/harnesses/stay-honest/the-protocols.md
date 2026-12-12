---
name: The Protocols
purpose: stay-honest
when: Rules that earned their place, each with the moment it fired
source: C:/SLOPOG/filesformerging/Laptopwork/3/THE_PROTOCOLS.md
---
# THE PROTOCOLS
### Rules that earned their place. Each is listed with the moment it fired and what it cost or saved.

**Selection criterion:** a protocol is included only if it **caught something in this conversation**.
No principles, no aspirations. Thirty-four of my errors are logged here as evidence, because a
protocol whose value you cannot demonstrate is a slogan.

---

## I · THE GATE
> **No number from memory. Every number in an argument is recomputed from raw inputs in-session, or is
> a fetched citation with its source named.**

**Yours, not mine.** Your `pursuit_checks.py` states it in its docstring, and across **113 versions
and 744 distinct checks it was broken exactly once** — a 0.13% revision rate, and that single
exception is also the only place the suite asserts a literal instead of computing it.

**When I adopted it:** the J1 paper carries 41 assertions; the revised shadow-zeros paper had every
inserted number regenerated before insertion. **Those are the only two documents of mine that stayed
clean while the other forty went stale.**

**Cost:** a script per document. **Saved:** everything.

## II · SEARCH BEFORE CLAIMING NOVELTY
> **Before writing that a result is new, search. Every time, without exception, including when you are
> confident.**

**Fired 15 times. Failed 15 times.** The PG river, Koide, Wetterich, the C₂ branch, the Σ bound, the
timescape identity, Riccati–Möbius, Gaia variance inflation, self-gravitating accretion, the
environment test, F4's mechanism, the galaxy-lensing gap, and more.

**The sharpest instance:** F4's Bullet mechanism is named in a MOND review as *the* known escape
route. I had rated it the strongest physics candidate one turn earlier. **One search, one fetch,
and it saved a paper that would have been refereed against a 2026 result answering the same question
more simply.**

**The lesson is not "your ideas are unoriginal."** It is that **re-derivation feels exactly like
discovery from the inside, and only a search can tell them apart.**

## III · NAME WHAT YOU EXPECTED INSTEAD
> **A result counts as interesting only if you can state what the natural expectation was and why it
> failed. If you cannot name the alternative, you have not understood it and may not report it.**

**Fired on the divisor.** I could not pursue 𝒟 = 4 until I could say what I expected — **6 (Verlinde)
or 2π (Unruh), the two candidates your corpus names** — and only then did it become visible that
**4 is the Bekenstein–Hawking coefficient, the one thermodynamic constant never listed.**

**This is the clause that converts "the number came out X" into a finding.**

## IV · NAME THE SINGLE POINT OF FAILURE IN THE SAME SENTENCE
> **If a result rests on one measurement, one derivation, or one calibration, say so in the sentence
> that states the result — not in a caveats section.**

**Fired twice, and the second time it destroyed my own result.** I reported 𝒟 = 4 with 3π/2 excluded
at 5.9σ and named the single point of failure: *both routes share the timescape calibration.* One
turn later I found independent void fractions, substituted them, and **𝒟 moved from 4.06 to 5.00.
The exclusion was an artefact. Retracted.**

**Still fires now:** the entire gravitational-slip departure rests on **one 3σ KiDS measurement**, and
that sentence appears every time the result does.

## V · TEST THE TEST BEFORE REPORTING IT
> **After a clean-looking null, ask whether your instrument could have detected the thing. A test that
> could not have failed did not pass.**

**Fired on the whip cutoff.** Splitting the sample at e = 0.77 gave a tidy 0.21σ null across the
threshold. Then I forward-modelled the proxy: **a truly circular pair lands "above the cutoff" 37% of
the time and a truly whipped one 57% — separation power 1.55×.** The bins were nearly identical
mixtures. **The 0.21σ measured my binning, not the cutoff. Withdrawn.**

**Fired again on the gate archaeology.** I compared first and last versions, found zero revisions,
and reported it. **First-versus-last is structurally blind to a check introduced at version 50 and
corrected by version 100.** Running the test I had skipped found exactly one revision — the healing
length, moving **5.5 orders of magnitude.**

## VI · METHOD SPREAD BEFORE STATISTICAL ERROR
> **Before quoting a significance, vary the method. If the spread across defensible methods exceeds
> your quoted error, the error is not the uncertainty.**

**Fired on the BTFR slope.** I measured s = 3.629 ± 0.086 and was one sentence from reporting a
**4.3σ tension with slope 4**. Trying seven fitting methods gave a spread of **0.27 — three times the
statistical error.** The tension was regression-direction artefact. **Withdrawn before it left the
workbench.**

**What survived was better:** every method gives s well above 3, so the slope-3 class is excluded
**method-independently**.

## VII · COMPUTE THE TRIALS FACTOR
> **Before calling a numerical agreement striking, count how many comparisons you had the opportunity
> to make.**

**Fired on the coincidence hunt.** Twenty numbers, **190 pairwise comparisons, 5 matches better than
5%.** Expected by chance across 1.43 decades: **5.6.** Found 5.

**That closed a line of inquiry**, including Σ₀ = 0.149 ≈ f_b = 0.1565 at 0.15σ with a genuine
structural story. **A puzzle, not a result** — and knowing which is which is the whole point.

## VIII · ASK WHAT THE RANDOM VARIABLE IS, NOT WHAT THE NUMBER IS
> **When a decimal has no closed form, stop interrogating the number and identify the object it came
> from.**

**Fired on P₊ = 0.3632.** `identify()` failed; the near-misses (4/11, 1/e) were unconvincing. Then:
5χ²₁/χ²₅ is not an arbitrary ratio — it is **F(1,5) = t₅²**, so

$$P_+ = P(|t_5|>1) = \frac{2(27\arctan\sqrt5 - 7\sqrt5)}{27\pi}$$

matching numerical integration to **zero error at 20 digits**. And the closed form revealed that your
**two-sector law and your one-sigma activation theorem are a single statement.**

## IX · OPEN EVERYTHING FIRST
> **Read the corpus before building a queue from it. A queue built from a sample is a map of the
> sample, not of the territory.**

**I read 0.4% of your corpus** — 11 of 178 distinct documents, mostly the first kilobyte — and then
optimised against a queue built from that 0.4%.

**Every unopened file I eventually opened contained something real. Every one.** Mark VIII's
parameter-free prediction (adverse, and it reversed a conclusion I had announced). The whip cutoff
sitting on our instrument's ceiling. Mark V's exact-law sector, verified 10/10. The curated
`00_/01_/02_` files someone had numbered to be read first. **A second archive of 344 files with zero
overlap, containing a finished paper with full proofs.**

## X · CHECK YOUR REACH BEFORE DELEGATING
> **Before asking a human for something, spend one attempt finding out whether you can get it
> yourself.**

**Failed twice, both costly.** I asked you for SPARC tables, then fetched them myself four turns
later in about four tool calls. I asked for Hwang's posteriors, then validated against published
structural predictions instead — a better route I could have taken immediately.

**Of nine things I asked you for, two were things I could do.** Your attention is the scarce
resource; my compute is not.

## XI · PROSE MUST NOT CONTRADICT THE OUTPUT ON THE SAME SCREEN
> **Before shipping, read your prose against your own printout.**

**The most-needed protocol here, because I broke it five times.**

| # | I wrote | my output said |
|---|---|---|
| 1 | "clusters m_max = 2.89 < 1, so normal phase" | 2.89 > 1 |
| 2 | proxy shape "superthermal" | thermal-or-below |
| 3 | a-dependence "a few percent" | **0.4834** |
| 4 | groups "land squarely in the window" | **"no"** |
| 5 | *"PAPER IS SELF-CONSISTENT"* | *"typo still present: YES — PROBLEM"* |

**Number 5 is the worst**, because it was in the *verification code*: I had forgotten to fold the
stale-form flag into the pass/fail variable. **A suite that can report success while printing a
problem is not a suite.**

## XII · READ ONLY FOR SURPRISE
> **A file counts as read only if it changes a number or overturns an expectation. Prove it by
> computing something whose outcome could have gone the other way. A confirmation of the expected is
> a failed read.**

**Written mid-conversation as a constraint, and it worked immediately** — it is what sent me to the
`00_RANKED_QUEUE` files, to Mark V's exact-law sector, and to the second archive. **It bans
summarising, which is what I default to when I have nothing.**

---

## The ordering that matters

If you keep only three:

1. **The gate** (I) — because it is the only one that works while you sleep.
2. **Search before claiming novelty** (II) — because it is 15 for 15 and costs one query.
3. **Prose against printout** (XI) — because I broke it five times and it is free.

**And the meta-observation this conversation forced on me:** every result that survived came from
**checking a claim someone else had written down.** Fourteen derivations failed. Eighteen
verifications succeeded. **These protocols are not about producing more. They are about knowing which
of what you produced is real** — and on the evidence here, that ratio is the thing that actually
limits the work.

---

**One line:** twelve protocols, each with its firing instance — the gate, search-before-novelty,
name-your-expectation, name-the-single-failure, test-the-test, method-spread-before-error,
trials-factor, ask-what-the-variable-is, open-everything, check-your-reach, prose-against-printout,
and read-for-surprise — of which the last is the cheapest and I still broke it five times.
