## Description now

apps/caveman-plugin/skills/steps/SKILL.md:3-5:

> Make the next reply a complete step-by-step guide Max can follow without guessing. Use for /caveman:steps, "step by step", "walk me through", "exactly what do I click", or when Max asked how twice.

Problems with it:

1. **It doesn't say what kind of reply it is for.** The body (lines 12-22) is for actions Max does himself: clicks, keys, menus, commands, "what Max will see", and "how Max knows it worked". The description never says that. So a request like "walk me through how this code works" matches on wording alone, but that is a request for an explanation.
2. **"Asked how twice" clashes with another skill.** caveman/SKILL.md:57 sends "asks the same thing twice" to /caveman:explain. If Max asks the same question twice, both skills claim it.
3. **It doesn't say where explain takes over.** explain/SKILL.md:4-5 takes "why", "what does that mean" and "I don't get it". Steps should say it does not handle those.
4. **It doesn't say it covers one reply only.** The README calls it a switch for "the next reply" (README.md:34). It does not turn caveman off. That is /caveman:off (README.md:33).

## New description

```yaml
description: >
  Turns the next reply into a numbered guide of actions Max does himself, one click, key, menu or command per
  step, with what he will see after each and how he knows it worked. Use for /caveman:steps, "step by step",
  "walk me through doing X", "exactly what do I click/type", "how do I set up / install / run X myself", or
  when Max asks again how to DO something he could not follow. Not for understanding something ("why", "what
  does that mean", "how does this code work": /caveman:explain), not for Claude doing the task itself, not to
  turn caveman on/off/status (/caveman:caveman, /caveman:off, /caveman:status). One reply only.
```

## 8 requests that should pick it

| # | Request | Why it fits |
|---|---|---|
| 1 | `/caveman:steps` | The command named in the description |
| 2 | "Step by step, how do I add the marketplace in Claude Code?" | Max acts, in the app (README.md:20-23 is this kind of guide) |
| 3 | "Exactly what do I click to make a fine-grained GitHub token?" | Clicks plus where they are on screen (SKILL.md:14-15) |
| 4 | "Walk me through installing the caveman plugin" | Max does a task with an end he can check |
| 5 | "I still can't do it — how do I disable caveman@caveman again?" | Asked again how to *do* something (README.md:25-26) |
| 6 | "What exact commands do I type to run the selftest?" | Commands in bash blocks (SKILL.md:17) |
| 7 | "Give me every step to restart Claude Code and check it worked" | The last step is "how Max knows it worked" (SKILL.md:21) |
| 8 | "Don't skip anything, I'm new at this: how do I set GHM_STEPS=off?" | "No step left out because it seems obvious" (SKILL.md:19) |

## 8 near misses that should not pick it

| # | Request | Where it belongs | Why |
|---|---|---|---|
| 1 | "Why does the preset win over Concise?" | explain | "why" (explain/SKILL.md:5) |
| 2 | "Walk me through how cave.py works" | explain | Says "walk me through", but it asks to understand code, not to do something |
| 3 | "I don't get what a hook is" | explain | Max is confused (explain/SKILL.md:5) |
| 4 | "What does that mean?" asked a second time | explain | Repeating a question about meaning goes to explain (caveman/SKILL.md:57) |
| 5 | "Install the plugin for me" | none (Claude does the task) | Claude acts, not Max. There is nothing for Max to follow |
| 6 | "Stop caveman" / "normal mode" | off | That switch is listed at README.md:33 |
| 7 | "Is caveman on? Which hooks run?" | status | README.md:36 |
| 8 | "Be brief" / "less tokens" | caveman | caveman/SKILL.md:5 |

## Why these changes

- **It is about Max acting.** The first sentence uses the body's own test (one action per step, what he sees, how he knows it worked). Requests where Max wants to understand something, or wants Claude to do the work, no longer match.
- **"Walk me through" only counts when it means doing something.** It was the most likely wrong match (near miss 2).
- **"Asked how twice" becomes "asks again how to DO something."** This removes the clash with caveman/SKILL.md:57: asking about meaning again goes to explain, asking about doing again goes to steps.
- **It names the other skills.** Saying "Not for" and pointing to explain, caveman, off and status gives the finder a clear line between them.
- **"One reply only" matches the README** (README.md:34), so it isn't mistaken for a setting that stays on.

NOT CHECKED:
- How `hooks/cave.py` reads trigger words from the prompt ("steps and explain lines", README.md:48). The hook may match words without looking at this description, so changing the text may not change what the hook does.
- skills/off and skills/status SKILL.md. I took their triggers from the README only.
