## The description now

apps/caveman-plugin/skills/caveman/SKILL.md:3-6:

> GithubMaster's reply style for Max: short, plain and exact, with full numbered steps whenever he must act.
> Use for /caveman:caveman, "caveman on", "be brief", "less tokens". The plugin's hooks load it at every session start, so it is on until "/caveman:off", "stop caveman" or "normal mode".

### What is wrong with it for a finder

- **"be brief" and "less tokens" are too wide.** "Be brief" also fits "write a brief commit message" or "make the README brief". The body says the skill never applies to saved text: "code comments, commits, pull requests, issues, docs, notes, memory" (SKILL.md:55) or to "Messages that other people or other sessions read" (SKILL.md:56). The description does not say this.
- **No "do not use for" line.** Nothing points away from the sibling switches `/caveman:explain`, `/caveman:steps` and `/caveman:status` (SKILL.md:66-68). It also does not say that when Max is confused or asks "explain", he gets a full explanation (SKILL.md:57-58).
- **Off phrases are listed as if they were triggers.** "/caveman:off", "stop caveman" and "normal mode" sit in the same sentence as the on triggers. A finder that matches on keywords could pick this skill for an off request. The body sends those to off (SKILL.md:65).
- **It names a style but not the job.** It does not say the skill controls how Claude's own chat replies are shaped. It leaves out the rules a finder could match on: answer first, a `👉 YOUR TURN` step list, claim only what was checked (SKILL.md:31-38).

## The new description

```yaml
description: >
  Turns on caveman, the reply style for Max's chat replies in GithubMaster: answer first, short and plain, exact
  words, nothing claimed that was not checked, and numbered 👉 YOUR TURN steps whenever Max must act.
  Use when Max types /caveman:caveman or "caveman on", or asks for shorter, terser replies with fewer tokens.
  It loads at every session start through the plugin's hooks.
  Do not use for text that gets saved or that others read (commits, PRs, issues, code comments, docs, memory),
  for shortening a file or a document, or when Max is confused or says "explain" (use /caveman:explain).
  Not for a step-by-step guide (/caveman:steps), a status check (/caveman:status), or turning it off
  (/caveman:off, "stop caveman", "normal mode").
```

Every claim in it comes from the body: the rules (SKILL.md:31-45), the hook load (SKILL.md:5-6, 64), the saved-text exclusion (SKILL.md:55-56), the explain exclusion (SKILL.md:57-58) and the switches (SKILL.md:64-68).

## 8 requests that should find it

1. `/caveman:caveman`: the on command (SKILL.md:64).
2. "caveman on": the on phrase (SKILL.md:5).
3. "Your replies are too long, cut them down from now on." This is about the style of replies.
4. "Less tokens please, just give me the answer first." Matches "less tokens" (SKILL.md:5) and rule 1 (SKILL.md:31).
5. "Stop padding your answers: no recaps, no apologies." Matches rule 5 (SKILL.md:39).
6. "When I have to do something, give me numbered steps and keep the rest short." Matches rules 2 and 11 (SKILL.md:32-34, 47-49).
7. "Be brief in chat with me for this session." Brief, and the scope is the chat replies.
8. "Don't tell me it's merged unless you checked; keep it terse." Matches rules 3-4 (SKILL.md:35-38) plus short replies.

## 8 near misses that should not find it

1. "Write a brief commit message for this change." Saved text gets normal prose (SKILL.md:55).
2. "Make the README shorter." This shortens a document, not a reply (SKILL.md:55).
3. "Draft a short PR description." PRs are excluded (SKILL.md:55).
4. "I don't get it, explain what a rebase is." That goes to /caveman:explain (SKILL.md:57-58, 67).
5. "Walk me through setting up the hook, every step." That goes to /caveman:steps (SKILL.md:66).
6. "Is caveman on? Which hooks are running?" That goes to /caveman:status (SKILL.md:68).
7. "Stop caveman" or "normal mode." That turns it off (SKILL.md:65).
8. "Summarize this 2,000-line log file." This is about shrinking content, not reply style. The old description's "be brief" and "less tokens" could pull it in.

## Why

- **Name the job.** "Reply style for Max's chat replies" plus the rules gives a finder something concrete to match. A bare "be brief" does not.
- **Fence off the wide words.** "brief", "short" and "less tokens" also show up in requests about commits, PRs, docs and summaries. The "Do not use for…" sentence copies the body's own limits (SKILL.md:53-58), so a finder can no longer read them as triggers.
- **Send the siblings to their own commands.** explain, steps, status and off each get a pointer, so the finder sends those requests there and not here.
- **Move the off phrases.** Putting them under "Not for… turning it off" keeps the old description's signal without a keyword match picking this skill.

NOT CHECKED: whether the sibling commands (`/caveman:explain`, `/caveman:steps`, `/caveman:status`, `/caveman:off`) have their own SKILL.md files with descriptions. I read only this file, and the pointers above rest on its switches table (SKILL.md:62-68). Also NOT CHECKED: whether the hooks really load this skill at session start. I did not read the hook files.
