## The description now

`apps/caveman-plugin/skills/explain/SKILL.md:3-5`:

> Explain something fully, in plain words, for someone new to it. Use for /caveman:explain, "explain", "what does that mean", "I don't get it", "why", or when Max seems confused.

### What's wrong with it

1. **It doesn't say what the skill does.** The body is a format for Claude's next chat reply: a one-sentence answer, then numbered reasons, plain words for every term, one example from this repo, and `👉 YOUR TURN` if Max must act (`SKILL.md:10-17`). The description reads like a general "explain anything" skill.
2. **The single words "explain" and "why" match too much.** "Why is the test failing, fix it" is a debugging job. "Add a comment explaining X" is a code edit. Both would match.
3. **It doesn't say how it differs from `steps`.** `steps` is for doing things, triggered by "walk me through" or "when Max asked how twice" (`skills/steps/SKILL.md:4-5`). The caveman rules send "asks the same thing twice" to explain (`skills/caveman/SKILL.md:57`). Neither description says which repeat goes where.
4. **It doesn't exclude saved text.** The rules say anything saved (comments, commits, PRs, docs) is written in normal prose (`skills/caveman/SKILL.md:55`). So "write an explanation into the README" should not pick this format.

## The new description

```yaml
description: >
  Shapes Claude's next chat reply as a plain-words explanation for Max, who may be new to the topic: the answer
  in one sentence first, then why as short numbered points, a few plain words for every term, id, file or tool
  he may not know, and one example from this repo or chat. Use when Max wants to understand something:
  /caveman:explain, "explain X", "what does that mean", "what do you mean", "I don't get it", a "why does/did X"
  asked to understand rather than to fix, or a what/why question asked twice. Not for: how-to or what-to-click
  questions (use /caveman:steps); fixing or debugging, even when the request starts with "why"; explanations
  written into saved text (code comments, docs, commits, PRs: normal prose); turning caveman off or checking it
  (/caveman:off, /caveman:status).
```

Nothing else needs to change. The selftest only checks that the frontmatter has `name: explain` and a `description:` line (`hooks/cave.py:184-187`).

## 8 requests that should find it

| # | Request | Why it fits |
|---|---|---|
| 1 | `/caveman:explain` | The switch itself (`README.md:35`) |
| 2 | "explain the cache cost" | An explain prompt from the selftest (`hooks/cave.py:165`) |
| 3 | "what does that mean?" (after a reply that mentioned compaction) | Asking to understand something just said |
| 4 | "I don't get it, what's a SessionStart hook?" | Confused, and the term needs plain words (`SKILL.md:14-15`) |
| 5 | "why did the chain exam call caveman a LOSS?" | A "why" asked to understand a finding (`README.md:14`) |
| 6 | "what do you mean, merged is not pushed?" | Asks what a rule means (`skills/caveman/SKILL.md:35`) |
| 7 | "explain it like I'm new: what is a plugin marketplace?" | The "someone new to it" case |
| 8 | "you said GHM_CAVE again and I still don't follow" | A what question asked twice, so explain, not steps |

## 8 near misses that should not find it

| # | Request | Where it belongs |
|---|---|---|
| 1 | "walk me through installing the plugin" | `steps` (`skills/steps/SKILL.md:5`) |
| 2 | "how do I turn caveman on in another repo?" | `steps`: it asks how to do something |
| 3 | "why is the selftest failing? fix it" | Debugging. The "why" is about fixing, not understanding |
| 4 | "add a docstring to answer() in cave.py explaining it" | A code edit. Saved text uses normal prose (`skills/caveman/SKILL.md:55`) |
| 5 | "write a README section explaining the switches" | A saved doc, so normal prose |
| 6 | "stop caveman, talk normally" | `off` (`skills/off/SKILL.md:4-5`) |
| 7 | "is caveman on?" | `status` (`skills/status/SKILL.md:4-5`) |
| 8 | "be brief, fewer tokens" | `caveman` (`skills/caveman/SKILL.md:5`) |

## Why this wording

- **It opens with what the skill does** ("Shapes Claude's next chat reply…"). That tells the finder this is about the format of a reply, not a task to carry out. Misses 3–5 are tasks.
- **"Asked to understand rather than to fix"** keeps the useful "why" trigger (should-find 5) and drops the debugging "why" (miss 3).
- **A "Not for" list that names the other skills**, so the finder picks between five switches that sound alike by what each one does, not by shared words like "explain" or "how".
- **The twice rule is split**: a repeated what/why goes to explain, a repeated how goes to steps. That settles the overlap between `skills/caveman/SKILL.md:57` and `skills/steps/SKILL.md:5`.

## A limit of this fix

The description only steers the skill finder. The prompt hook works separately. It adds the explain line to the reply instructions whenever the prompt matches `\bexplain\b` or `why (is|did|does|...)` (`hooks/cave.py:43-44`, `hooks/cave.py:128-129`). So misses 3, 4 and 5 still get that line. Making the hook match this description would mean changing that pattern and adding near misses to the selftest, which currently has none for explain (`hooks/cave.py:165-166`).

NOT CHECKED:
- How the skill finder actually ranks descriptions, and whether it has a length limit.
- Whether a `skills/` folder exists beyond the five named in `README.md:45-46`. I could not list the folder.
- No skill finder was run against these 16 requests.
