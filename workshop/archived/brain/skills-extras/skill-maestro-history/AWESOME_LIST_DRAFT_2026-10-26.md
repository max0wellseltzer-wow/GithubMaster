# Awesome-list submission draft for skill-maestro (2026-10-26, nothing sent)

Max's menu answer "5 index" asked for the submission text for ONE awesome-list index, to read before
anything goes out. This file is that text. Nothing has been submitted; every index below is untouched.

## The facts the choice rests on (read with `gh api` on 2026-10-26)

| | skill-maestro (public repo) | science-personas (public repo) |
|---|---|---|
| created | 2026-10-25 19:35 UTC | 2026-10-26 12:46 UTC |
| last push | 2026-10-26 13:42 UTC | 2026-10-26 13:12 UTC |
| commits on main | 17 (6 on 10-25, 11 on 10-26) | (not counted) |
| stars / forks | 0 / 0 | 0 / - |
| license | MIT | MIT |

Three indexes were read (CONTRIBUTING.md and README.md, fetched read-only into the session scratchpad):

| index | stars | how entries get in | entry rule the repo must meet | met today? |
|---|---|---|---|---|
| hesreallyhim/awesome-claude-code | 56,581 | **issue form only**, filled by a human in the browser; "Do not open a PR"; not possible through the gh CLI | 14 days of active development since the first commit on the default branch, OR 100 stars; one resource per submission | **No. Earliest: 2026-11-08** (14 days after the 2026-10-25 first commit), and only if commits keep landing until then |
| ComposioHQ/awesome-claude-skills | 77,975 | pull request that ADDS the skill folder (SKILL.md) into their repo plus one README line | a skill, not a plugin; attribution; usage example | Not as a plugin pack. It would take a copy of the skill-maestro folder living in their repo, which Max has not chosen |
| travisvn/awesome-claude-skills | 15,573 | pull request from a fork, one item per PR | at least 10 stars or the PR is auto-closed; **the PR must not be explicitly AI-generated or AI-submitted** | **No** (0 stars). And Claude cannot be the one submitting |

So the one index this draft targets is **hesreallyhim/awesome-claude-code**, category **Skills** (its README's
"## Skills" section lists plugins and skill bundles such as Superpowers and Caveman). It is the only one whose rule
the repo can meet without stars, and its form is the only route, so Max fills it in himself.

## What to do, and when (for Max)

1. Keep committing to the public skill-maestro repo until at least 2026-11-08 (any real change counts; the rule says
   "active development", so a repo that goes quiet after 10-26 would not qualify).
2. On or after 2026-11-08, open in a browser:
   https://github.com/hesreallyhim/awesome-claude-code/issues/new?template=recommend-resource.yml
3. Paste the field texts below. An automated check comments on the issue; a maintainer then decides. The form's
   last box ("Do not check the following box") must stay unchecked.
4. If it is accepted, nothing else to do: the list's badges (created, last-commit, license, stars) read the repo
   live.

## The form, field by field

**Title** (the form fills the prefix):

    [Resource]: SKILL Maestro

**Display Name**

    SKILL Maestro

**Category**

    Skills

**Link**

    https://github.com/max0wellseltzer-wow/skill-maestro

**Author Name**

    max0wellseltzer-wow

**Author Link**

    https://github.com/max0wellseltzer-wow

**Description** (1-3 sentences, 10-500 characters, descriptive not promotional, does not address the reader;
the text below is 3 sentences, about 430 characters)

    A Claude Code plugin that picks skills for a task from whatever skill library is installed, Anthropic's
    built-in skills included, and first asks whether a skill is worth its token cost at all. Each pick is tried on
    the task's real subject file and judged on fit (kind of input, question answered, assumption holds, output
    used), and the ratings are kept so the next pick is better. Pure Python 3.10+, standard library only; nothing
    leaves the machine.

**Checklist**: the five required boxes are statements Max makes in the first person (visited the repo, links work,
specific to Claude Code, read CONTRIBUTING.md, actually did these). They are his to tick, not Claude's.

## How the entry would read in their README (the maintainer writes it from the form; for comparison only)

    - [SKILL Maestro](https://github.com/max0wellseltzer-wow/skill-maestro) by [max0wellseltzer-wow](https://github.com/max0wellseltzer-wow) - A plugin that picks skills for a task from whatever skill library is installed, asks first whether a skill is worth its token cost, tries each pick on the task's real subject and keeps the ratings so the next pick is better. Pure Python, standard library only; nothing leaves the machine.

## The other two, in case Max wants them later

- **travisvn/awesome-claude-skills**, section "Community Skills > Collections & Libraries", format
  `- **[Name](link)** - description`. Needs 10 stars first. Their rule bars a PR that is explicitly AI-generated or
  AI-submitted, so this one is Max's own PR from his own fork if it ever happens; the line would be:

      - **[SKILL Maestro](https://github.com/max0wellseltzer-wow/skill-maestro)** - Plugin that picks skills for a task from any installed skill library, prices the pick, tests it on the real subject and learns from ratings. Pure Python, local only.

- **ComposioHQ/awesome-claude-skills**: entries are skill folders copied into their repository, category
  "Development", README line `- [Skill Name](./skill-name/) - One-sentence description. Inspired by [Person/Source].`,
  PR title "Add [Skill Name] skill". That means a second copy of the skill living in their repo, kept in step by hand.
  Not drafted further until Max says he wants a copy there.

## What this draft does not claim

- No index has been contacted, no issue or PR exists, no fork was made.
- The star counts and dates above are the ones read on 2026-10-26; the eligibility date moves if the first commit is
  rewritten (it must not be: no force-push) and the "active development" test is the maintainers' reading, not ours.
- science-personas is one day old with 0 stars and is not drafted for any index.
