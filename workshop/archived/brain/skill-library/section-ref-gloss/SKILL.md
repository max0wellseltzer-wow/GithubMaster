---
name: section-ref-gloss
description: Catch jargon ids - plan-section numbers (§50, §50.4, § 50, § with a no-break space), build-card ids (GT555) and hypothesis ids (H-TREND-1R) - whose first use in a message, reply, handoff or post to Max has no plain gloss beside it, and propose the gloss from the build plan's own heading or the hypotheses chain - '§50 (section 50 of the build plan: function synergy and simplification without a change in behaviour)' - or say UNRESOLVED when no heading exists. Use before sending anything to Max that mentions a plan section, a GT card or an H-* hypothesis, and whenever Max asked what an id is, what a section is or what a card id means ("what is §50?", "WHAT IS §50", "what does GT555 mean?") - unexplained jargon ids Max does not know. On 2026-11-07 a reply said "a new §50 in plans/PLANactive.md, in §34's card format" and Max had to ask three times, "what is s5o?" / "answer me" / "WHAT IS §50". New here: the § pattern and the gloss proposed from the source; beginners-eye already flags GT/H-* ids as undefined coded ids. Pairs with plain-terms, over-the-shoulder and beginners-eye (the hosts) and literal-execution.
---

# section-ref-gloss

**The incident.** At 05:43:54Z the session ended its brainstorm mapping with: *"I add the cards you pick as a new §50
in `plans/PLANactive.md`, in §34's card format. I also add an "extended by" line to each of the 24 existing cards, and
the missing rows to §35."* Max's next three prompts (P07-P09 in
`saved_prompts/originals/2026-11-07_cloud-012R3CnZ_max.md`, 05:53-05:55Z) were *"what is s5o?"*, *"answer me"*,
*"WHAT IS §50"*. The 05:55:58Z answer that finally landed opened with *"§50 means "section 50" (§ is the section
sign). It's the new section I just added at the end of your build plan"*. That opening is the shape this skill
enforces from the start.

**What the existing checkers catch, and what is new** (measured on that passage, 2026-11-07):
- `plain-terms/jargon.py` `scan()` returned no flags: its only id pattern is the D-number.
- `over-the-shoulder` flagged GT555, GT572 and `PLANactive.md`, but not §50, §34 or §35: its `IDS` regex
  `[A-Z]{1,2}\d{1,4}` has no rule for the section sign.
- `beginners-eye` (`beginners_eye.py --kind text`) already does a first-use "defined on the spot" check on coded ids:
  it reported `TERM 'GT555' (coded id) ... NOT defined` and the same for GT572. Its word pattern
  `[A-Za-z][A-Za-z0-9\-']*` cannot start at `§`, so it too missed §50, §34 and §35.
- So what this skill adds is (a) the `§N` / `§ N` / `§N.M` pattern and (b) a gloss **proposed from the plan heading
  or the chain**, where the hosts only say "undefined". GT and H-* ids are already flagged by beginners-eye; here
  they also get a proposed gloss.

## How

1. **First use gets a gloss, in the same sentence.** Accepted: a parenthesis of plain words (two or
   more plain words before any comma or colon - ids and numbers do not count - the first not a status, clause,
   preposition or instruction word - so not "(D191)", "(fix D191)", "(also §51)", "(PR #110)",
   "(plans/PLANactive.md)", "(done)", "(in progress)", "(on hold)", "(still open)", "(waiting on Max)" or "(landed,
   tv-blend only)"); "means / is the / is a / stands for / refers to"; "= ..."; ", i.e. / , meaning / , that is / ,
   which is ..."; a dash, colon or ", the / a / section / card / build card / hypothesis ..." that reads as a
   description (at least three words after a dash or colon, the first not a clause, status, preposition or
   instruction word - so not *if, tomorrow, done, merged, landed, in, take*; an appositive set off by a closing comma,
   or one with no verb - "§50, section 50 of the build plan, adds cards" passes); or the plain name first - in brackets
   after plain words ("section 50 (§50)", "a test that keeps them equal (GT574)"), between commas after "section N" /
   "card N" ("the plan's section 50, §50, is new") or the kind of thing right before the id ("24 new build cards,
   GT555 to GT578", "the build cards GT555, GT556 and GT557", "hypothesis H-TREND-1R"). Two ids of the same kind
   joined by to / through / and / or / a dash share one result, from either side ("GT555 and GT556 (two packaging
   cards)"); a comma list shares only a kind word in front of it, never a gloss after it ("GT555, GT572 (the shadow
   card)" flags GT555). Later uses pass.
2. **Take the gloss from the source, not memory.** Sections and cards come from `plans/PLANactive.md` headings
   (`## 50. Title`, `## §N Title`, `### 50.4 Title`, `### §9.1 ...`, `### GT555: Title`). Only the id's own heading
   counts: an unheaded `§50.9` is UNRESOLVED, with a note naming the nearest headed parent (`§50: ...`) to check by
   hand, never §50's title passed off as §50.9's. H-* ids come from the hypotheses chain's `hypothesis` entries (`statement: "H-X: ..."`, or a
   `hypothesis` + `name` pair), read-only.
3. **UNRESOLVED means write the gloss by hand** - never invent a title for a section the plan does not have.

## The tool (ships with this skill): `section_ref_gloss.py`, pure stdlib (json, re, sys, pathlib, tempfile, io, contextlib), selftest 20/20

```
python section_ref_gloss.py draft.md            # or '-' for stdin; exit 1 on any unglossed first use
python section_ref_gloss.py --text "I add the cards as a new §50."      # literal text goes after --text, never bare
python section_ref_gloss.py draft.md --plan plans/PLANactive.md --chain wild/runs/2026-11-07/hypotheses.chain.jsonl --json
python section_ref_gloss.py --selftest
from section_ref_gloss import scan, jargon_findings, ID_PATTERNS, NEW_IDS
```

A draft path that is not a file (a typo such as `nonexist.md`), a `--plan` / `--chain` path that is not a file, a
flag with no value or an unknown flag exits **2** and scans nothing - never a clean `0 unglossed` on text it never
read. Exit 0 means the text it read has no unglossed first use; exit 1 means findings.

Measured against the real plan, on the verbatim transcript text (lines 278 and 512 of the session's jsonl):
- **05:43:54Z reply, "What happens next" part:** 5 findings, e.g. `UNGLOSSED §50 at 206: first use has no gloss;
  write e.g. §50 (section 50 of the build plan: function synergy and simplification without a change in
  behaviour)`, plus §35, §34, GT555 and GT572. Exit 1.
- **The whole 05:43:54Z reply:** 17 findings, exit 1. One of them is `GT39` in *"is GT39 (landed, tv-blend only)
  plus GT61"*: a status note in brackets, not a gloss (before the second 2026-11-07 fix it passed, giving 16).
- **05:55:58Z answer:** its first paragraph gives 0 findings. The **whole** answer gives 2, exit 1:
  `§35` in *"5 new rows in the §35 table of code to merge"* and `GT576` in *"**GT576:** should tv-desk use the
  screener's ..."* - neither says it is a plan section or a build card, so both flags stand. (Before the 2026-11-07
  fix the whole answer gave 5; GT555, GT578 and GT574 were false positives on the plain-name-first form.)

The selftest replays both passages verbatim against fixture headings copied from the plan and proves it can fail:
each of these 28 mutations drops it below 20/20 (17-19/20) with exit 1 - over-the-shoulder's old `IDS` in place of
`NEW_IDS`; dropping the kind-before rule, the name-then-bracket rule, the name-then-comma rule, the kind-word
appositive, the range rule, the forward pair rule, the comma-list rule, the same-kind check, the `§ 50` space or the
no-break space; skipping the dash/colon/", the" judgement entirely, or accepting any dash or colon that clears the
first-word check (`if dash: return True`); lowering the dash minimum from three words to one; treating a range as a
gloss; the old `=\b` rule; reading any bracket as a gloss; letting a bracket count with one plain word, or count ids
as words; dropping the status, preposition or instruction word sets (or judging a dash's first word by clause words
only); letting `§50.9` borrow `§50`'s title; the old "a sealed hypothesis" wording; letting a comma list borrow the
earlier id's own gloss; reading a missing draft path as text; and ignoring a missing `--plan`. Two guards survive
mutation because no natural sentence tells them apart: a comma list keeps its kind-word-only walk across a range,
and a forward pair is followed only from the id itself.

## Merging into the hosts (proposed, not applied: this skill was built touching nothing else)

- **beginners-eye:** its word pattern `[A-Za-z][A-Za-z0-9\-']*` cannot see `§50`; add `ID_PATTERNS["section"]`
  beside it, and append `propose(ident, load_sources())` to its "NOT defined" line for §, GT and H-* ids.
- **plain-terms:** add `ID_PATTERNS` beside `_pattern`'s D-number rule, or call `jargon_findings(text)`, which already
  returns jargon's `{term, at, suggest}` shape.
- **over-the-shoulder, one line:** replace `IDS` with `section_ref_gloss.NEW_IDS`, i.e.
  `IDS = re.compile(r"(?<![\w#])(?:[A-Z]{1,2}\d{1,4}|#\d+)\b|§[ \u00a0\u202f]?\d+(?:\.\d+)*|\bH-[A-Z0-9]+(?:-[A-Z0-9]+)*\b|\b[0-9a-f]{7,40}\b")`

## What it does NOT do

- It does not judge whether a gloss is good, only whether one sits beside the first use. Known looseness:
  "§50 is the one" passes; the kind word alone passes ("card GT555" says only that it is a card); ", which" passes
  only with a describing verb (is, covers, holds, ...), and an appositive running to the sentence end passes unless
  it contains a common verb, both word-list heuristics. A dash, colon or bracket is judged by its first word against
  fixed lists (clause, status, preposition, instruction words) and its word count: a status phrase that opens with a
  word outside those lists ("§50: big win today") still passes. A pair shares the gloss after its second id even when
  that gloss fits only the second ("§50 and §51 means the old one" passes §50).
- Known false positives (exit 1 on a fine message): a comma list glossed only after its last id ("GT555, GT556 and
  GT557 (three packaging cards)" flags GT555 and GT556 - put the kind word in front instead); an article-less
  appositive that does not open with section / card / build card / hypothesis.
- It does not know D-numbers, PR numbers, shas or file names: plain-terms and over-the-shoulder own those.
- A heading's title can itself be jargon (`§9.1` resolves to "GT37"), and an H-* proposal is the chain's own statement
  cut at 110 characters - for H-TREND-1R it brings in another H-id and parameter names (`n=20, tv=0.005`) and ends
  "earns a ...". Treat every proposal as raw material: rewrite it in plain words before pasting, and use
  beginners-eye when the whole message is for a newcomer.
- The bracket rule is a word-shape heuristic: it counts plain words and checks the first one, not the meaning.
- Finding this skill with the librarian: `find.py -n 10 what is section 50`, `what does GT555 mean` and `explain plan
  section ids to Max` rank it first, but `find.py` drops `§50` and words under three letters, so Max's literal
  "WHAT IS §50" reduces to "what" and does not reach it (a find.py limit, outside this folder). Put `-n` before the
  words.
- It reads the plan and the chain; it never writes either, and it skips a torn chain line rather than repairing it.
