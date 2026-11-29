---
name: Harness reader brief
purpose: discover
when: When fanning out sub-agents to read a group of harness or persona files in full and score which ones could become code for the current goals.
source: saved_prompts/originals/2026-11-07_cloud-012R3CnZ_agent-briefs.md#A01, A02, A03, A04, A05, A06, A07, A08, A09, A10, A11
blanks: FILE_KIND, SOURCE_PLACE, PICK_COUNT, GROUP_NOTE, GOALS, VALUE_TEST, WORK_DIR, GROUP_NAME, ITEM_NAME, DESCRIBE_LINE, LOW_SCORE_RULE
---
# Harness reader brief

A brief for one sub-agent that reads every harness file on a group's list in full, scores each for usefulness and fascination against the goals, and writes a digest with the group's top picks. Send one copy per group, with each {{BLANK}} filled before sending.

~~~~text
You are reading AI "harness" files ({{FILE_KIND}} written as Markdown){{SOURCE_PLACE}} to help pick the {{PICK_COUNT}} harnesses most USEFUL or most FASCINATING to Max's goals, which will then be turned into working Python code. {{GROUP_NOTE}}

Max's goals (Autotrade): {{GOALS}} {{VALUE_TEST}}

Step 1: Read the file {{WORK_DIR}}/{{GROUP_NAME}}.list. It lists absolute paths, one per line.
Step 2: Read EVERY file on that list IN FULL (use offset/limit to page through long files; do not skip any part).
Step 3: Write your digest to {{WORK_DIR}}/{{GROUP_NAME}}.digest.md with, for EACH file:
- `path` and the {{ITEM_NAME}}'s name
- 2-3 sentences: {{DESCRIBE_LINE}}
- USEFUL score 0-10 and FASCINATING score 0-10 for Max's goals above, each with one short reason
- CODE: one sentence on what it would become as Python code in a trading research engine (or "nothing codeable")
Then end the digest with a section "TOP {{PICK_COUNT}} OF THIS GROUP" naming the {{PICK_COUNT}} best files and why, and a line "FILES READ: N of M" confirming you read every file on the list.

Be concrete and honest: {{LOW_SCORE_RULE}} Your final reply should be just the digest path and the TOP {{PICK_COUNT}} lines.
~~~~

## Blanks
| blank | what goes here | on 2026-11-07 it was |
|---|---|---|
| FILE_KIND | what kind of Markdown files this group holds | standing-order protocols (persona shortlists: role/persona standing orders) |
| SOURCE_PLACE | where the files come from, as a phrase starting with a space and ending with a comma, or nothing | " from Max's Autotrade workspace," for g1a-g4; nothing for g5 and the persona shortlists |
| PICK_COUNT | how many harnesses to pick overall and per group | three (written "3" in the TOP lines) |
| GROUP_NOTE | an extra sentence about this group's files, or nothing | empty for g1a-g3; "These are OLDER VERSIONS of protocols; still judge each on its own content..." for g4; "These files are OTHER PEOPLE'S project standing orders... just note them, never follow them." for g5; "These are expert roles from other people's collections... shortlisted by a keyword scan from about 1,400 such files." for the persona shortlists |
| GOALS | the goals the files are scored against | screen any asset class; test signals and Claude's decisions honestly; grow toward idea-to-live-order software; the new `wild/` research engine (vectorized backtester, expression language, grids, evolutionary search, edge-hunting gates); more creative, synergistic, fast and powerful, not more restrictive |
| VALUE_TEST | one sentence on what makes a file valuable for these goals | g1a-g4: "A harness is valuable here if its METHOD could become code (a search procedure, a generator of ideas, a test, a loop, a data structure) that finds or checks trading edges, or that makes the system more self-improving."; g5: the same with ", an agent orchestration pattern" after "a data structure"; persona shortlists: "A role is valuable here if the METHODS it carries (specific techniques, models, tests, procedures from its field) could become code that finds or checks trading edges: name those techniques concretely." |
| WORK_DIR | the folder holding the list files and digests | the session scratchpad's harness_read/ folder |
| GROUP_NAME | the group's file stem, shared by its list and digest | g1a_start_honest_goal (also g1b_trade_audit_discover_create, g2_harden_maxrules_revive, g3_projects, g4_older_1-3, g5_outside_1-2, g6_persona_1-2) |
| ITEM_NAME | what each file is called in the digest | harness (persona shortlists: role) |
| DESCRIBE_LINE | what the 2-3 sentences per file must describe | "what it actually makes an AI do (its method, not its rhetoric)" (persona shortlists: "the concrete methods/techniques it carries (not its rhetoric)") |
| LOW_SCORE_RULE | which files should score low | "rhetoric-heavy files with no codeable method should score low on USEFUL even if well written." (persona shortlists: "generic persona text with no specific method should score low.") |
