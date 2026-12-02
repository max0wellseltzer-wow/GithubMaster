## The description now

`apps/caveman-plugin/skills/off/SKILL.md:3-5`:

> Turn GithubMaster's caveman style off for this session: normal, clear prose. Use for /caveman:off, "stop caveman", "normal mode", "talk normally".

**Problems:**
- **It is easy to confuse with its sibling skills.** `/caveman:explain` gives one full, plain reply, and `/caveman:steps` gives one full step-by-step reply (`skills/caveman/SKILL.md:66-67`). A request like "talk normally, I don't get it" could go to either explain or off. Nothing in the current text separates "off for the whole session" from "just the next reply".
- **"normal mode" is a loose trigger.** It can match requests that have nothing to do with caveman, such as an editor's normal mode, a game's normal mode, or a "normal mode" setting in a program.
- **It doesn't say what stays on.** Answer-first, claim-only-what-you-checked, `👉 YOUR TURN` steps, exact code and paths, and ask-before-saving all still hold (`off/SKILL.md:12-15`). Without that, a finder might pick this skill for "drop all your rules" or "stop using YOUR TURN".
- **It doesn't say how to undo it** (`/caveman:caveman`, `off/SKILL.md:18`), and it doesn't point "is it on?" requests to `/caveman:status` (`caveman/SKILL.md:68`).

## The new description

```yaml
description: >
  Switch GithubMaster's caveman reply style (short, clipped fragments) off for the rest of this session, so
  replies are normal full sentences. Use for /caveman:off, "stop caveman", "caveman off", "turn off caveman
  mode", "stop talking like a caveman", "write in full sentences from now on". Only for turning the caveman
  style off for the session. Not for one fuller reply (use /caveman:explain), not for a one-time step-by-step
  guide (/caveman:steps), not for asking whether caveman is on (/caveman:status), not for turning it on
  (/caveman:caveman). It also does not turn off the base rules (answer first, claim only what was checked,
  YOUR TURN steps, exact code, ask before saving).
```

## 8 requests that should find it

1. `/caveman:off`
2. "stop caveman"
3. "turn caveman mode off for this session"
4. "stop talking like a caveman, write full sentences from now on"
5. "caveman off please"
6. "I'm sick of the fragment replies, go back to normal prose for the rest of today"
7. "disable the caveman style"
8. "no more clipped answers this session, normal English"

## 8 near misses that should not find it

1. "Explain that again, I didn't get it" → `/caveman:explain`. It covers one reply, not the session.
2. "Walk me through how to set up the hook, step by step" → `/caveman:steps`.
3. "Is caveman on right now?" → `/caveman:status`.
4. "Turn caveman back on" or "be brief again" → `/caveman:caveman`.
5. "Write the PR description in full sentences" → no switch is needed. Saved text like commits, pull requests and docs is already written in normal prose (`caveman/SKILL.md:55`).
6. "Stop putting a YOUR TURN heading on everything" → this is a caveman rule question (rule 10, `caveman/SKILL.md:45`). Turning caveman off doesn't remove that heading (`off/SKILL.md:14`).
7. "How do I get back to normal mode in vim?" → this is about the editor, not reply style. It's the false hit the old "normal mode" trigger invites.
8. "Uninstall the caveman plugin from the repo" → this changes the plugin install. The off skill only changes this session's style.

## Why

- **"for the rest of this session" against "one reply"** is the main thing that separates off from explain and steps. The skill body says "From this reply on, for the rest of this session" (`off/SKILL.md:10`), and the switch table lists explain and steps as next-reply only (`caveman/SKILL.md:66-67`).
- **Naming the sibling skills** gives the finder a better match for each near miss, instead of leaving off as the nearest one.
- **Dropping bare "normal mode" and "talk normally"** and keeping only triggers that mention caveman, full sentences or the session stops matches on editor modes and one-off "explain normally" requests. The caveman skill's own description still lists "normal mode" as the way to turn it off (`caveman/SKILL.md:6`). If you keep that phrase, I suggest only as "normal mode (caveman)", so the two descriptions agree.
- **Saying what stays on** comes from `off/SKILL.md:12-15`. It stops the skill being picked for "drop your rules" requests.
- **Saying what caveman is** ("short, clipped fragments") comes from `caveman/SKILL.md:11,39`. It lets "stop the fragment replies" match even when the word "caveman" isn't used.

**Not checked:**
- I didn't read the bodies of the steps, explain and status skills. I only saw their one-line rows in `caveman/SKILL.md:66-68`.
- I didn't check whether a plugin uninstall or disable command exists.
- I didn't check how the prompt hook detects "off" (`off/SKILL.md:17`). If it matches on exact phrases, changing the trigger phrases may also need a hook change.
