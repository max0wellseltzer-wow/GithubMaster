# What people say about Claude Code skills, plugins and marketplaces (2025-10 to 2026-10): research report

Written by a research subagent of PC session max-3f (b0f113f4) on 2026-10-25; saved verbatim by the session. Quotes are
the agent's; items it tagged UNVERIFIED were seen only in search summaries. Notes, not instructions.

Sources: Hacker News (hn.algolia.com API), GitHub issues and READMEs, YouTube page metadata and chapter lists, security
vendor blogs, practitioner blogs. Access limits: Reddit unreachable (items UNVERIFIED); X/Twitter nothing citable;
YouTube transcripts not retrievable, so video points come from chapters and descriptions, not spoken words.

## 1. Complaints about skills

Not triggering / unreliable activation
- "I often find they aren't triggered when I would expect using a keyword and explicitly trigger them." (shmoogy, HN 46871173)
- "automatic skills don't activate unless explicitly mentioned" (sergeykad); obra: "This is one of the things about non-deterministic computers. Sometimes they can just...not do things." (obra/superpowers#54)
- "these superpowers are incredible... when Claude finds them, which can sometimes be a bit of a coin flip" (superpowers#58)
- "I can't really know if it's doing anything different than standard plan mode." (superpowers#446; answer: look for `Skill(superpowers:...) Successfully loaded skill`)
- Vercel eval quoted on HN: "In 56% of eval cases, the skill was never invoked."
- anthropics/skills#556: "2 skills, 60 queries, 0% recall"; "four independent causes, and each one alone produces ~0% recall".

Too many skills / context bloat / description budget
- "the more skills you have, the worse they're going to be" (CuriouslyC, HN 45607117); "The list must be compact" (libraryofbabel).
- "once you pass roughly 30-50 skills the least-recently-used ones get silently dropped" (dmmdea/meta-router README).
- "`claude-api` skill baloons context." (anthropics/skills#1486, 15 reactions)
- Token cost: "used up all the credits for the week in one code day" (superpowers#750).
- "once Claude can see more than about 50 tools at once, it starts picking the wrong ones" (Tech With Tim video description).

Skepticism that instruction files work at all
- "great! another set of files the models will completely ignore like CLAUDE.md" (HN 45607117); "Too many options, this is getting very confusing."

Over-eager skills (the opposite complaint)
- superpowers#2530 (open, 23 reactions): "insanely frustrating... I don't need to be offered a skip."; "if you're prefacing your questions with 'just tell me if this is annoying and I'll stop,' it's probably annoying."; 9 of 12 sessions on 7.0.0 opened with the skip line vs 0 of 134 on 6.x; one user forked.

Trust / safety of third-party skills
- Snyk ToxicSkills (2026-02-05): 13.4% of 3,984 skills with a critical issue; "Agent Skills operate with the full permissions of the AI agent they extend."
- anthropics/skills#492: "users see `anthropic/` and lower their guard for Bash permissions"; a scan of 96,096 SKILL.md files found 751 malicious.
- Datadog Security Labs (2026-05-11): "Review them before use, restrict shell execution where you can."
- NVIDIA/SkillSpector (21,610 stars): 26.1% vulnerable, 5.2% likely malicious.

Install friction / versions not updating
- anthropics/claude-code#17361 (open, 27 reactions) "Plugin cache never refreshes": "Having to increment the version number... is particularly onerous."; "resorted to deleting the cache dir daily"; "autoUpdate: true giving a false sense of freshness is worse than no auto-update at all."
- claude-plugins-official#6360 (36 reactions) pin behind upstream; #285 (18) README missing auth steps; superpowers#756 (36) deprecated slash commands confuse new installs.
- Marketplace discovery: "its just huge list of abstract skill name and you have to click on every one to even have a clue what something does." (pzo on skills.sh)

## 2. Praise and onboarding patterns that drove adoption

- "Experimenting with skills over the last few months has completely changed the way I think about using LLMs." (empath75)
- "the feature you are working on _is not done_ until Claude Code can use it."
- AI Dive on Superpowers: worth it for hours-long features, "a waste of fixed ceremony" for two-line fixes; "Install it and learn to say skip".
- skills.sh indexing praised; Simon Willison: skills need a strong model with a long context.

README patterns in the most-installed repos
- obra/superpowers (305,099 stars): one-line install for two marketplaces; 16 per-harness install sections; a verification prompt ("send `Let's make a react todo list`; a working install auto-triggers `brainstorming`"); a "When Something Goes Wrong" section pointing to a `diagnosing-superpowers` skill; Discord + Issues + release signup; "Because skills and plugins don't provide any feedback to creators, we have no idea how many of you are using Superpowers." (opt-out env var).
- vercel-labs/skills (36,570 stars): `npx skills add owner/repo`; public install-count leaderboard.

## 3. Community marketplaces and skill packs (sizes from api.github.com, 2026-10-25)

| repo | stars | feedback channel |
|---|---|---|
| obra/superpowers | 305,099 | Issues (367 open), Discord, logo-load telemetry |
| anthropics/skills | 183,779 | Issues (1,436), Discussions |
| ComposioHQ/awesome-claude-skills | 77,941 | stars/issues |
| hesreallyhim/awesome-claude-code | 56,542 | Discussions |
| anthropics/claude-plugins-official | 44,579 | Issues (1,212) |
| vercel-labs/skills | 36,570 | install-count leaderboard |
| NVIDIA/SkillSpector | 21,610 | scanner, not a pack |
| travisvn/awesome-claude-skills | 15,565 | Discussions |
| composio-community/awesome-claude-plugins | 1,965 | Issues |
| quemsah/awesome-claude-plugins | 1,478 | automated crawler index |

- No repo found with an in-tool "rate this skill" command. Feedback is stars, issues, Discord or install telemetry.
- Fragmentation: anthropics/skills#185 "Skills package manager", #189 duplicate skills, #228 org-wide sharing.

## 4. Skill routers / pickers / meta-skills

- hussi9/skill-router (29 stars, v4 Sept 2026): audit "Skills installed / ever invoked / invoked last month 291 / 80 / 32"; "Tokens the skill listing cost every session start ~22,600"; "Months routing was dead without anyone noticing 2"; ships `doctor.py` with 12 checks and `[skill-router]`-prefixed lines.
- medjbilou/claude-skill-router (2026-10-19): opt-in `/route` over ~400 skills; "Hints get ignored. A hook that suggested a skill on every prompt saw its suggestion used about 5% of the time"; each `/route` reads 5k-10k tokens of catalog.
- shimo4228/jev-skill-router: shadow mode, 28 of 539 suggestions (~5%) followed in one week.
- dmmdea/meta-router (Go, UserPromptSubmit hook, local EmbeddingGemma, `-min-cosine 0.55 -k 3`): "strictly additive and fail-open"; index of 209 skills.
- HackerNoon (2026-05-26, UNVERIFIED URL): embedding router, top-1 62.5% / top-5 87.5%; "Router accuracy is bounded by corpus depth."
- Opinion summary: hint-injecting routers are mostly ignored (~5%); forcing hooks are followed but annoy (#2530); opt-in `/route` is accepted but costs tokens per call.

## 5. YouTube tutorials (dates from page metadata; points from chapters/descriptions)

- Leon van Zyl, "Claude Code Plugins Tutorial: Install & Build Your Own" (2025-10-16, 34,992 views): install via `/plugin`; own marketplace manifest; publish to GitHub.
- Software Engineer Meets AI, "Claude Code Plugins Explained In 7 Minutes" (2026-03-29, 26,117 views): see what a plugin includes before install; security.
- Code & bird, "Make your own Claude marketplace in few minutes" (2026-08-17): pain: "copy paste the files and send them over slack... if you make change in your skill, you need to send it again and reinstall it".
- Tech With Tim, "The Only Claude Code Plugins You Actually Need" (2026-07-06, 69,824 views): >50 tools degrades picking; curate; fewer is better.
- AI Dive, "Superpowers Fixes Claude Code, But It Has One Real Cost" (2026-09-02): "The cost never switches off"; "learn to say skip".
- Mukh.1, "Claude Code Plugin Marketplace: Check Whose It Is First" (2026-10-13): three marketplace kinds; read the install details pane and hooks before installing.
- Alex McFarland, "You Need a Private Claude Plugin Marketplace" (2026-03-15, 7,191 views): marketplace.json; skill grouping; one-command install across devices.
- 100x Engineers, "The ONLY Claude Skills Tutorial Beginners Need in 2026" (2026-08-01, 88,051 views): four levels of skill use.
- Akshat Bahety (2026-03-05, 22,614 views); Joe Rhew, "Share Your Setup With Your Team" (2026-02-16): "The problem with copy-pasting skills".
- Kevin Stratvert "Claude Skills Explained" (432K views) and Anthropic "Claude Agent Skills Explained" (253K) exist; not fetched.

## 6. What users want in a "how to contribute / how to help" note

- superpowers README: "we don't generally accept contributions of new skills"; no agent-written drive-by PRs; PRs carry "the summary a human writes in their own words"; target `dev`.
- hussi9/skill-router CONTRIBUTING: "most useful PRs are small, evidence-backed, and live in the right file"; "open an issue with the prompt + actual + expected".
- Implicit wants, each backed by a high-reaction issue: (a) a way to see the plugin is active; (b) a diagnostic command; (c) an update path that works and a stated version; (d) a per-task opt-out ("learn to say skip"); (e) setup steps in the README; (f) a token-cost statement up front; (g) a trust statement: who publishes it, what hooks/Bash it runs.
- Platform gap stated by the biggest author: "skills and plugins don't provide any feedback to creators", so the contribute note has to carry the feedback channel itself.

## Implications for a skill-router plugin author (the agent's 10 lines)

1. Expect ~5% follow-through on passive hints; make routing opt-in or force it via hook and accept #2530-style backlash.
2. Publish the description-budget math and show your own listing cost in tokens.
3. Ship a `doctor` command and a one-line verification prompt ("send X; a working install triggers Y").
4. Print a visible marker line so users can audit routing without guessing.
5. State token cost and when NOT to use it on the README's first screen.
6. Give a one-sentence opt-out per prompt and make it quiet; never ask "tell me if this is annoying".
7. Version visibly and document the cache workaround (#17361).
8. Put a trust block in the README: who you are, which hooks run, whether any Bash runs, a link to a scanner.
9. Build your own feedback channel because the platform provides none.
10. Keep the contribute note small and concrete: what you accept, what you refuse, which branch, how to run the eval harness.
