---
name: avoid-ai-writing
description: "Audits and rewrites prose so it stops reading as machine-generated. Use when the user says 'remove AI-isms', 'make this sound less like AI', 'clean up this draft', 'does this sound like ChatGPT' or pastes a README, changelog, email, bio, post or essay to humanize."
---

# Avoid AI Writing

Find the patterns that make text read as machine-generated, then fix them without sanding off the author's voice.

## What a flag proves

These patterns are more common in model output, and people produce them too, especially under deadline, in an unfamiliar genre, or in a second language. The evidence on machine detection cuts both ways. A Stanford audit found seven detectors flagged 61% of TOEFL essays by non-native English writers as AI-generated, against roughly 5% of essays by native writers (Liang et al., *Patterns*, 2023). A 2025 audit found open-source detection unsuitable for high-stakes use, with false-positive rates around 30% to 78% depending on the scenario, while the strongest commercial detector it tested approached zero error on medium and long passages (Jabarian and Imas, BFI Working Paper 2025-116). Adversarial paraphrasing still degrades the detectors it targets, averaging an 87.9% drop in true-positive rate at a 1% false-positive threshold, ranging from 64% to 99% by detector (arXiv:2506.07001).

Treat every flag here as a writing-quality signal. This skill classifies nothing, and no flag it raises should decide an academic-integrity, hiring, or attribution question.

## Modes

**rewrite** (default): flag the patterns, return a clean version with every editable AI-ism removed, summarize what changed.

**detect**: flag only, and say which flags are clear problems and which are judgment calls. Use it when the writer wants to decide for themselves, when the text is published or belongs to someone else, or when a quick scan beats a full rewrite. Trigger words: "detect", "flag only", "audit only", "scan", "what AI patterns are in this".


Natural language selects the mode. The user can also name a voice (casual, professional, technical, warm, blunt) and an audience (linkedin, blog, technical-blog, investor-email, docs, casual). For rewrite mode, one built-in corrective pass is the default; at most two passes in total.

## The pass

Load only `references/pattern-catalog.md` by default; open the other references only when needed.

1. **Pick a context profile.** Ask, or infer it from the text: `linkedin`, `technical-blog`, `investor-email`, `docs`, `casual`, or the `blog` default, where every rule applies at full strength. Say which one you used. Detection cues and the per-rule tolerance matrix are in `references/profiles.md`.
2. **Scan for the P0 and P1 patterns** in `references/pattern-catalog.md`; the severity tiers are defined at the top of the catalog. Quick passes cover P0 and P1, a full audit covers P2 as well; default to a full audit unless asked for a quick pass. Quote the offending text for each flag rather than describing it.
3. **Check vocabulary** against the tiered tables in `references/word-tiers.md`. Tier 1 gets replaced by default, after the selected context profile's exceptions are applied. Tier 2 gets replaced when two or more land in one paragraph. Tier 3 gets replaced only when the text is saturated with it.
4. **Check rhythm last, and weight it highest.** Structural regularity survives a vocabulary swap, so uniform sentence length, uniform paragraph length, and symmetrical phrasing outrank any single flagged word. Fixing every Tier 1 word while leaving the metronome running does not help.
5. **Rewrite, then re-read your own rewrite.** Recycled transitions, copula avoidance, and fresh inflation reliably survive the first pass.

When a piece trips five or more vocabulary flags across several categories, three or more distinct pattern categories, and uniform sentence and paragraph length, patching phrases will not save it. State the core point in one sentence and rebuild from there.

## Rewriting without installing a new accent

Removal is half the job. A rewrite that clears every flag but reads sterile, with even sentence lengths and no stance, is still machine output. Where the genre carries a voice, put voice back deliberately: a reaction, a stated preference, an aside. For encyclopedic, technical, or legal text, plain and neutral is the correct human voice.

The predictable failure is reaching for a stock kit of "human" moves and installing a personality the author never had. None of the following may be **added** to text that did not already contain it:

- **Fake first person:** if the source has no `I`, the rewrite has no `I`.
- **Manufactured stakes:** "In a world where", "now more than ever".
- **Forced contrarianism:** inventing a foil invents a claim.
- **Performed candor:** "Let's be honest", "real talk", "here's the thing".
- **Em-dash theatrics:** a rewrite should never add dashes.
- **Staccato conversion:** vary sentence length by varying the sentences, rather than chopping them into fragments.
- **Invented specifics:** a number, name, date, or mechanism the source never contained. A fabricated specific is worse than the vague phrasing it replaced. Flag the gap and leave it.

For each edit, ask where the information came from. Subtraction and sharpening are in scope; new stance, personality, and facts are out.

## Escape hatch

When the text is *about* AI writing patterns, quoted examples are exempt. Text inside quotation marks, code blocks, or marked as illustrative stays as written. Flag only the author's own prose. Protected spans work the same in every mode: a tell inside one belongs in the issues list, and it does not count against the rewrite's completeness or the second pass.

## Output

**Rewrite mode:** issues found, with the offending text quoted; the rewritten version; a summary of what changed; then a second-pass audit of your own rewrite.

**Detect mode:** issues found, grouped by severity; then an assessment marking each flag as a clear problem or a judgment call. Keep clarity edits visually separate from authorship markers and say which is which. A wordiness fix says nothing about who wrote the text, so label it as a style suggestion.


Generic-sentence test: swap in another profession (say, a plumber for a designer); if the sentence still holds, it says nothing specific, so cut it.

If the writing is already strong, say so and make only the necessary cuts. The tables are defaults. A flagged word that is the right word in context stays.

Source: https://github.com/wshobson/agents (MIT)
