---
name: Skill digester brief
purpose: discover
when: When fanning out sub-agents to read a group of SKILL.md files in full and turn each into one concrete, costed change for a research engine.
source: saved_prompts/originals/2026-11-07_cloud-012R3CnZ_agent-briefs.md#A12, A13, A14, A15
blanks: ENGINE, ENGINE_PATH, ENGINE_CONTEXT, KEY_FINDING, GROUP_NOTE, WORK_DIR, GROUP_NAME, EXAMPLE_CHANGE, ENGINE_STEM, GOALS, TOP_COUNT
---
# Skill digester brief

A brief for one sub-agent that reads every SKILL.md on a group's list in full and writes a digest naming the one concrete change each skill implies for the engine, with cost, value and exact procedure. Send one copy per group, with each {{BLANK}} filled before sending.

~~~~text
You are reading SKILL.md files from Max's Autotrade skill library to turn each into a concrete improvement for a research engine called `{{ENGINE}}` (in {{ENGINE_PATH}}). Context on {{ENGINE}}: {{ENGINE_CONTEXT}} Today's key finding: {{KEY_FINDING}} {{GROUP_NOTE}}

Step 1: Read {{WORK_DIR}}/{{GROUP_NAME}}.list (absolute paths, one per line).
Step 2: Read EVERY SKILL.md on it in full. If a skill names a script beside it, you may read that script too when it is short.
Step 3: Write {{WORK_DIR}}/{{GROUP_NAME}}.digest.md with, for each skill: name; its method in 1-2 sentences; THE ONE concrete change it implies for {{ENGINE}} (name the file and function, e.g. "{{EXAMPLE_CHANGE}}"), or "already covered by <{{ENGINE_STEM}} file>" or "no change"; COST S/M/L; VALUE 0-10 for Max's goals ({{GOALS}}); and any formula or exact procedure needed to implement it (be precise: equations, thresholds, defaults the skill states). End with "TOP {{TOP_COUNT}} CHANGES BY VALUE/COST" and "SKILLS READ: N of M".
Reply with only the digest path and the TOP {{TOP_COUNT}} lines.
~~~~

## Blanks
| blank | what goes here | on 2026-11-07 it was |
|---|---|---|
| ENGINE | the engine's folder name as written in the brief | wild/ |
| ENGINE_PATH | the engine's absolute folder path | /home/user/Autotrade/wild/ |
| ENGINE_CONTEXT | a dense paragraph on what the engine already has, module by module | "a vectorized, numba-backed backtester with an expression language (P parameter axes), TradingView-exact indicators, EVO ..., Market Fire (five gates ...), Apex ..., power.py ..., universe.py (38 Kraken weekly USD markets ...), observatory.py ..., integrate.py (joints to tv-tests' door, tv-core ..., tv-blend, tv-screener)." |
| KEY_FINDING | the day's key finding and the state of open hypotheses | "the binding constraint is statistical POWER (hourly tests could only see Sharpe > 16; the pooled 38-market weekly test can see Sharpe >= 0.93 out of sample); the trend family was positive out of sample ... underpowered; one hypothesis (H-TREND-1) is sealed for a 52-week forward test." |
| GROUP_NOTE | an extra sentence about this group's skills, or nothing | empty for groups 1-3; for group 4: "Some skills in your list were chosen because they are FASCINATING rather than obviously useful: for those, look hard for the non-obvious way they could reveal something about markets or about wild's own blind spots." |
| WORK_DIR | the folder holding the list files and digests | the session scratchpad's skills/ folder |
| GROUP_NAME | the group's file stem, shared by its list and digest | g1 (also g2, g3, g4) |
| EXAMPLE_CHANGE | a sample of a concrete change, naming a file and function | fire.py G1: add X |
| ENGINE_STEM | the engine's short name, used in "<... file>" | wild |
| GOALS | the goals each change's VALUE is scored against | finding real trading edges honestly, more power, faster, one composable system |
| TOP_COUNT | how many top changes the digest ends with | 6 |
