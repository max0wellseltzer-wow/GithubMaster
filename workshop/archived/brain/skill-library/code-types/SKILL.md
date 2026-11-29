---
name: code-types
description: The front door of the CODE types family - coding split by PURPOSE into 16 kinds (Keelwright strategic foundations, Quind quick finished code, Rootmend bug fixing, Whetstone speed with the same answers, Trapsetter tests, Intact data intake, Assayer honest research, Wardsmith guards, Splicer wiring and landing, Pruner removal, Spatch throwaway sketches, Marvey read-only survey, Ferryman porting, Crace human-facing output, Nightwatch unattended jobs, Loomwright skills and prompts), each switching on its own planning depth, tempo, protocol, tools, memory and done-check over one shared base. Use this whenever Claude is about to write, change or review code, whenever Max types a type marker (keelwright, quind, rootmend ... or type plus a number), asks which kind of coding a task is, says plan this properly or just get it done quickly, or a request mixes several kinds of work, even if nobody says "type". Pairs with skill-maestro, reading-dial, epigenetic-switch and the 16 type skills.
---

# code-types

Max, 2026-10-19: *"We partition the act of coding into 12 or more types of coding that gets a new made up name ... so
we can customize our personality, strategy, protocols, actions, STATE, Brainwave pattern, abilities, memory, toolset,
context, harness, build and everything"*. And: *"so short sighted thinking doesn't hamper us when we need to plan and
create strategic code and so we do not over plan the code that needs to be, simple, efficent, and finished quickly."*

**The model.** A honeybee queen and a worker share one genome. What they are fed switches which genes are expressed.
Every Claude instance is the same genome: `types.json` "genome" holds the rules no type can switch off (paper only,
keys, the pen, literal reading, numbers-pass, plain words, this PC's limits). Each type is an overlay of marks on top
of it. `profile()` returns effective(genome, marks) through epigenetic-switch, and the base is never edited.
`types.json` is the single source of truth: the 16 type skills are rendered from it by `build_family.py`, so they
cannot drift apart.

## Choosing the type

1. **A marker always wins.** `#rootmend` applies to one prompt. `#rootmend on` keeps it until `#off`. `#type 3`
   also works. This is the reading-dial pattern.
2. **Otherwise read the request by meaning.** Match the PURPOSE of the work against the 16 purposes below, not its
   words. A request with several steps is a CHAIN, one type per step ("check what is merged, then land it" =
   Marvey -> Splicer). Switch profile at each step.
3. **No type** for questions, status and coordination. Answer them.
4. **An open mandate** ("do whatever is most productive") is not typed. Pick the work first, then type the piece.
5. `python code_types.py detect "<request>"` is a **hint, not the judge**. Its cue words agree with a labelled
   sample on 19 of 42 coding prompts. Two independent model readers using the definitions agree on 29 of 40
   (kappa 0.69) and on coding vs not-coding for 58 of 60. Say which type you chose and why, in one line.

| # | type | purpose | plan | tempo | strategy |
|---|---|---|---|---|---|
| 1 | Keelwright | strategic, long-lived code many things stand on | deep | delta | K |
| 2 | Quind | small, clear code finished fast | none | gamma | clone |
| 3 | Rootmend | make broken behaviour correct | light | beta | K |
| 4 | Whetstone | faster or cheaper, same answers | light | beta | K |
| 5 | Trapsetter | tests that fail when something is wrong | medium | beta | r |
| 6 | Intact | outside data in, correctly | medium | beta | K |
| 7 | Assayer | research that answers a question honestly | medium | theta | r |
| 8 | Wardsmith | guards that block bad actions | deep | beta | K |
| 9 | Splicer | connect pieces and land them | light | alpha | clone |
| 10 | Pruner | remove or simplify, same behaviour | medium | alpha | K |
| 11 | Spatch | throwaway sketch of an idea | none | theta | r |
| 12 | Marvey | read and audit, no edits | none | alpha | clone |
| 13 | Ferryman | port to another platform | light | beta | clone |
| 14 | Crace | human-facing output | medium | alpha | r |
| 15 | Nightwatch | unattended jobs that survive the night | deep | delta | K |
| 16 | Loomwright | skills, prompts, harness | medium | theta | r |

**Tempo** is the brainwave pattern of the work:
- gamma: fast and narrow.
- beta: focused problem-solving.
- alpha: calm and steady.
- theta: open and associative.
- delta: slow, long horizon.

**Strategy** is reproductive-strategy's measured regime map:
- clone: reuse a known pattern.
- K: few careful candidates.
- r: many cheap variants.

## The tool

```
python code_types.py detect "<request>"          # hint: type or chain + why (markers handled, sticky state kept)
python code_types.py profile <type>              # the switched-on profile + the type's last lessons
python code_types.py check <type> --repo <path>  # the type's done-check on the working diff
python code_types.py learn <type> "<lesson>"     # the type's own memory (~/.claude/code-types-memory/<type>.md)
python code_types.py list | distinct | validate
python code_types.py eval LABELS PROMPTS [--rows]
python code_types.py --selftest                  # 23 checks
python build_family.py [--write] | --selftest    # render the 16 type skills from types.json (5 checks)
```

Mechanical done-checks run on the working diff (tracked changes plus untracked files):
- Marvey: `no-edits`.
- Trapsetter: `tests-only`.
- Pruner: `net-negative`.
- Spatch: `disposable-path` (a scratch or sketch folder, or a DISPOSABLE marker).
- Rootmend: `minimal-diff` (WARN above 3 files or 60 lines).

The other 11 types are ADVISORY. They have a done line but no mechanical check yet, and the report must say so.
This follows rules-binding-audit's principle: every rule names its mechanism or is labelled advisory.

## Evidence (2026-10-19; files in code-types-workspace and the session scratchpad)

- **Distinct.** chimera over all 120 pairs: every pair clashes on at least 2 of 6 invariants (plan, tempo,
  strategy, scope, horizon, proof). The closest pairs are Keelwright x Nightwatch and Rootmend x Whetstone.
- **Covers real work.** A seeded sample of 60 of Max's real prompts was used:
  - 42 asked for code, and 38 of those fit a type.
  - The other 4 were open mandates.
  - 18 were not coding at all.
- **Clear.** Two blind readers agreed on coding vs not-coding for 58 of 60 prompts, and on the type for 29 of 40
  (kappa 0.69).
- **Hooks (live since 2026-10-19, Max's OK).** `type_guard.py` is wired in `~/.claude/settings.json`:
  - UserPromptSubmit: a marker in Max's prompt (`#marvey on`, `#type 12`, `#off`) switches the sticky type, and each
    prompt then carries the type's profile line.
  - PreToolUse on Edit, Write, MultiEdit and NotebookEdit: while Marvey, Trapsetter or Spatch is sticky, edits
    outside the type's scope exit 2 (blocked). Scratch, Temp and memory folders always stay writable.
  - It fails open on its own errors.
  - Bash writes are not guarded.
  - Proof: selftest 10/10; hook-preflight FAIL 0; a live Marvey edit to code was blocked (exit 2) and cleared by `#off`.
  - To turn it off, delete the two type_guard entries from `~/.claude/settings.json`, or type `#off`.
