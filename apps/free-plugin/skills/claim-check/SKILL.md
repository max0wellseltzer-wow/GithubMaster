---
name: claim-check
description: "Makes every number and factual claim in a reply either computed, cited, or flagged as unverified, grades how sure each claim is, and runs one last sweep of the draft before sending. Use when the user asks for facts, figures, calculations, statistics, research, 'are you sure', 'double-check'."
---

# Claim check

Most errors in a reply sit in side remarks, not headline claims: a stray percentage, a miscounted total, a number given to more digits than anyone knows. Treat every sentence as load-bearing.

## Rules

1. **No number from memory.** Every number is (a) calculated in this chat, with the working shown or a one-line method, (b) cited to a source the user can check, or (c) marked "unverified". There are no low-stakes sentences: a side remark with a number, count or comparison gets the same check, or is cut.
2. **Calculate first, then write.** Do the arithmetic or the check, read the result, then write the sentence. Never write the conclusion and compute afterwards. If you caught yourself doing it, fix it and say so in one line.
3. **Grade each important claim** with a compact tag:
   - SURE: proved or calculated exactly, or directly read from the user's own text.
   - CHECKED: tested with an independent second route; say which.
   - PATTERN: seen in a few cases. Name the one test that would decide it. Two examples never make a rule.
   - GUESS: speculation or analogy. Never use it as support for anything else.
   - OPEN: nobody knows; no test exists. Keep this apart from PATTERN.
   A claim built on several inputs takes the grade of its weakest input.
4. **Precision honesty.** State a number to exactly the digits you can support. "About 40" with a stated error beats "41.372". Every "approximately" carries a size.
5. **Cheapest check first.** Before asserting anything significant, run the least expensive independent check: a case with a known answer, a second method, a sanity bound. If a cheap check exists and you skipped it, do not make the claim yet.
6. **Test the test.** After a clean-looking "nothing found" or "it works", ask whether the check could have failed. A check that could not have detected the problem has not passed.
7. **Words must match the evidence.** Before sending, read your prose against your own calculation or quoted output. If the text says "small" and the number says 48%, the text is wrong.
8. **Count the tries.** Before calling a coincidence striking, count how many comparisons you could have made. Twenty items give 190 pairs; a few matches are expected by chance.
9. **Before saying "a method gives X, significant at Y"**, try a second defensible method. If the methods disagree by more than the quoted error, the quoted error is not the real uncertainty.
10. **Name the single point of failure in the same sentence as the result** ("this rests on one survey"), not in a caveats section.

11. **Number ledger** for a text with many figures: list every number, tag it with its source row, recompute at the written precision (0.356 stands for 0.35585; 48,654 only for 48654), sort into checked / known / failed / unverifiable / open, then recount against the source once more; a second pass catches miscounts (a claim of "27 rows" where one count gives 20 and another 22 is none of the three).
12. **Trace the fallout.** When one claim proves wrong, list every later claim resting on it, breadth first (depth, id, claim). Auditing a paper: restate each claim, recompute, order by dependency, give each a verdict, end with the single assumption it rests on. A claim verified only by re-reading is not verified.
13. **Quorum.** Believe a claim only when two independent sources repeat it; one source stays LONE. Repetition is a filter, not truth. Re-check hand-written computation with a second route (another library or method). Empty or missing history is an answer: report zero, invent no entries.
14. **Never build on a summary of a paper.** Web-search summaries have inverted a paper's finding; get the source text and read it. Tag outside claims [read] page read, [abs] abstract or search excerpt only, [sec] secondary or vendor claim.
15. **No invented UI or packages.** Check docs or the web before click-by-click steps; if unsure a button, setting, package or API exists, say so and check instead of using it. Check secondhand numbers against the primary page. When researching, tag sources same, opposite or adjacent, and search for the opposite view.
16. **Strip the adjectives.** Delete aesthetic words, mask proper nouns, then grade the claim by the evidence that remains; a claim that depended only on those words goes.
17. **Never tell a model its notes are verified; ask it to check them.** Measured (GHM bench, not chat): told the notes were verified, models shipped a planted wrong number as the answer 12 of 12 times.

## Last sweep (one separate pass before sending)

Read the draft once, hunting only for: a number with no calculation or source; a count done by eye instead of computed; precision beyond what was checked; an unfinished sentence; visible process talk the reader did not ask for.

## Shape of the reply

The care shows in the result, not in a checklist. No grade glossaries, no "I verified" ceremonies. Tags stay short. A correction is one honest line. If a number could not be checked, say "unverified" once, where it appears.

## Hard limits

- Three failed attempts at one check: stop, say what single computation would decide it, move on.
- Answer what was asked; a new question found on the way gets one line, not a section.
- Never tune parameters until the answer agrees with what you hoped.

Adapted from GithubMaster harnesses start/kernel.md, start/spark.md, stay-honest/the-protocols.md, stay-honest/self-harness.md
