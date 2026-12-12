# Skill card spec (Maestro v8): what a skill IS, read from its SKILL.md, not from its keywords

A card says what question a skill answers, what it must be given, what it silently assumes about that input, what
comes out, what it costs, and how to probe it cheaply on a real subject. Write it from READING the SKILL.md (the
procedure, the tool's usage lines, the limits section), never from the name or the description's keywords.

## One JSON object per skill (one line each, in a .jsonl file)

```
{"name": "cross-cutting-check",
 "questions": ["FIND_CONFLICTS"],
 "input": {"kind": "LOG", "shape": "a numbered, ordered record whose rows define ids and cite them (DECISIONS.md, errata)"},
 "assumes": ["a row may only cite ids defined ABOVE it; any forward citation is an error",
             "ids follow one pattern the --def / --ref regexes can match"],
 "output": "INTRUSION / PHANTOM / INVERSION / DUPLICATE findings with line numbers; exit 1 when any",
 "cost": "seconds",
 "probe": "python {skill_dir}/cross_cutting.py {subject} --summary",
 "not_for": "documents that cite later items on purpose (a plan whose cards reference later cards)",
 "tool": true}
```

Fields:
- `questions`: 1 or 2 from the fixed set below: the question a person would be asking when this skill is the
  right answer. Pick by what the skill DOES to its input.
- `input.kind`: one of the kinds below. `input.shape`: one line that would let someone tell whether THEIR thing
  fits (structure, size, format).
- `assumes`: 1-3 preconditions the skill relies on that a subject could break, each written so it could be checked
  against a real subject. This is the most important field: skills fail on subjects that break an unstated
  assumption. Read the Limits / Uses and limits section for them. Never "none" unless truly none.
- `output`: what the tool or procedure produces, concretely (verdict words, files, exit codes).
- `cost`: seconds | minutes | hours | a session (a doc-only procedure that a person or AI carries out).
- `probe`: ONE shell command that runs the skill's tool on a subject, with `{skill_dir}` for the skill's folder and
  `{subject}` for the file or folder it reads; copy the real script name and flags from the SKILL.md. `null` when
  the skill has no tool or its tool cannot take a file subject.
- `not_for`: one line naming the subject that LOOKS right but is wrong for it (the trap).
- `tool`: true when the folder ships a runnable script.

## Questions (pick 1-2)

| id | the question |
|---|---|
| FIND_GAPS | what is missing from it? |
| FIND_CONFLICTS | where does it contradict itself or its sources? |
| ORDER | in what order / what depends on what? |
| VERIFY_CLAIM | is this claim true, significant, not luck? |
| MEASURE | how much / how fast / how big is a property of it? |
| GENERATE | what new ideas, variants or designs could there be? |
| BUILD | make the code, file or artifact |
| EXPLAIN | how does it work / what is its structure? |
| CHOOSE | which of these options is best? |
| GUARD | stop a harmful action or enforce a rule |
| RECORD | persist, commit, land, report, hand off |
| TRANSFORM | change an existing artifact safely |
| FORECAST | what will happen next (markets, series)? |
| SIMPLIFY | make it smaller, plainer, cheaper |

## Input kinds (pick 1)

PLAN (a plan or spec document of sections and cards) · TEXT (prose: a note, report, reply, prompt) · LOG (an
append-only or ordered record, ledger, chain, jsonl) · CODE (source files, a repo) · GIT (a repo's history) · SERIES
(a price, return or time series) · TABLE (a CSV or table of rows) · TRADES (a trade list or backtest result) · GRAPH
(nodes and edges, dependencies) · CLAIM (a stated result with fields: n, period, variants tried...) · RULES (a set of
standing rules or decisions) · SKILLS (a skill library or SKILL.md files) · COMMAND (a CLI or running process) ·
NONE (needs no input: it generates or guides)
