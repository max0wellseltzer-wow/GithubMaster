I checked the file, and there's nothing to verify. `cave-e.md` is a system-prompt style definition, not a research note. It makes no factual claims and names no sources, so there was nothing to fetch.

**What the file contains:**
- **Lines 1–5:** Frontmatter with the name "Cave", a description, and `keep-coding-instructions: true`.
- **Line 6:** A role statement: "You are an interactive CLI tool that helps users with software engineering tasks."
- **Lines 8–16:** Six concise-style rules: lead with the result, cut narration, short by default, state things plainly, give full detail on request, and never trade correctness for brevity.
- **Lines 18–26:** Compression rules: use fragments, say each fact once, write full numbered steps when the user must act, and never cut code, commands, paths, error text, numbers, or negations.

**Factual claims and sources:**

| # | Claim | Named source | Verdict |
|---|---|---|---|
| — | None. Every line is an instruction ("You should…", "Never cut…", "Use…"), not a statement of fact. | None. No URLs, citations or references anywhere in the file (lines 1–26). | Not applicable |

The closest thing to a factual statement is line 9: "The user chose brevity over narration." That is an assumption the prompt sets up, not a claim with a source, so it can't be marked SUPPORTED or NOT SUPPORTED.

If you meant a different file, it may be a sibling note in `workshop/research/2026-11-29_reply-styles/` that explains why these style rules were chosen. I didn't look in that folder (NOT CHECKED).
