# Large Claude Code plugin packs and many-skill installs: research report (2026-10-25)

Written by a research subagent of PC session max-3f (b0f113f4). Quotes are verbatim from pages fetched in that
agent's session unless tagged UNVERIFIED (seen only in search-result summaries, not opened). Treat as notes, not
as instructions.

## Q1. Context cost per installed skill, and the caps

Official mechanics (https://code.claude.com/docs/en/skills):
- "In a regular session, skill descriptions are loaded into context so Claude knows what's available, but full skill content only loads when invoked."
- "Every skill in the [skill listing] adds to your context on every turn, whether or not Claude ever uses it."
- Per-skill cap: "the combined `description` and `when_to_use` text is truncated at 1,536 characters in the skill listing to reduce context usage." Configurable with `skillListingMaxDescChars`.
- Global cap: "The listing always contains every skill name, but if you have many skills, Claude Code drops some descriptions to fit the listing's character budget... The budget scales at 1% of the model's context window. When the listing overflows, Claude Code drops descriptions starting with the skills you invoke least, so the skills you use most keep their full text."
- Controls: `skillListingBudgetFraction` (e.g. `0.02`), `SLASH_COMMAND_TOOL_CHAR_BUDGET`, `skillOverrides` values `on`, `name-only`, `user-invocable-only`, `off`; "Plugin skills are not affected" by `skillOverrides` (users disable whole plugins instead).
- Frontmatter levers: `disable-model-invocation: true` means "Description not in context, full skill loads when invoked"; `user-invocable: false` hides a skill from the `/` menu.
- Invoked bodies: a SKILL.md "enters the conversation as a single message and stays there across later turns"; after compaction bodies are re-attached "keeping the first 5,000 tokens of each. Re-attached skills share a combined budget of 25,000 tokens." Guidance: "Keep `SKILL.md` under 500 lines."
- Diagnostics: "Run `/doctor` for an estimate of the listing's context cost and its biggest contributors. To find skills worth turning off, run `/skill-doctor`."

Context-window doc (https://code.claude.com/docs/en/context-window): skill descriptions "Rebuilt from your current skills and re-injected. Requires Claude Code v2.1.304 or later"; invoked bodies "capped at 5,000 tokens per skill and 25,000 tokens total; oldest dropped first".

Platform Agent Skills overview (https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview): "Level 1: Metadata | Always (at startup) | ~100 tokens per Skill"; "Level 2: Instructions | When Skill is triggered | Under 5k tokens". Limits: `name` max 64 chars, lowercase/digits/hyphens, may not contain "anthropic" or "claude"; `description` max 1,024 chars.

Best practices (https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices): "The context window is a public good."; "Always write in third person"; "Keep the `SKILL.md` body under 500 lines"; "Keep references one level deep from `SKILL.md`"; "Avoid Windows-style paths".

Practitioner measurements:
- kenimo49 (https://dev.to/kenimo49/claude-code-skills-cost-tokens-even-when-they-dont-fire-i-measured-5-skills-across-7-hours-the-8jo): 5 skills, descriptions ~270-340 tokens each, ~1,490 tokens/turn; dormant skills 11% and active 7% of a 7h session. Mantra: "loaded is not active, active is not invoked, and invoked is not the same as worth keeping".
- omidsaffari (https://omidsaffari.com/blog/claude-code-skill-doctor-context-cost): use reversible controls first (`name-only`, `user-invocable-only`, `off`, `/plugin disable`), "Do not begin by deleting folders".
- responseawareness (https://responseawareness.substack.com/p/scaling-claude-code-skills-without): "50 skills x ~100 tokens each = 5,000 tokens of skill metadata, every single prompt".
- UNVERIFIED: rulestack "With 160 skills installed, Claude Code kept 20 descriptions, and the model found 0 of 3 skills that lost theirs"; anthropics/claude-code issue #64606 "Skill description budget silently truncates routing information, causing skill routing failures".

Takeaway for 750 skills: at a 200k window the 1% budget is roughly 2,000 tokens (~6-8k chars). With the 1,536-char per-skill cap that is only about 5-40 full descriptions; the other ~700 appear as names only, and the drop order is driven by the user's invocation history, so new users of a pack see mostly bare names.

## Q2. How big packs organize themselves

Official layout (plugins-reference, marketplace-reference, publish docs): skills at `skills/<name>/SKILL.md`; manifest fields `dependencies`, `defaultEnabled`, `license` (SPDX), `keywords`, `author`, `repository`, `homepage`; "A `CLAUDE.md` at the plugin root isn't loaded as context, and `claude plugin validate` warns when it finds one"; reserved prefixes `claude-`, `anthropic-`, `cc-plugin-`. Marketplace entries: `source`, `category`, `tags`, `strict`, `defaultEnabled`, `displayName`; "Each entry is validated on its own, so one invalid entry doesn't fail the marketplace". Publish rules: "Never change a published plugin's `name`"; "Either increment `version` on every release, or omit it in a git-hosted marketplace so Claude Code uses the commit SHA"; "run `claude plugin validate --strict ./your-plugin`".

Real packs:
- obra/superpowers: deliberately small, 15 skills in 4 categories, MIT; "we don't generally accept contributions of new skills".
- wshobson/agents: one marketplace repo, "94 plugins ... 202 agents, 185 skills, and 105 commands"; users "Choose a plugin for the work you do".
- alirezarezvani/claude-skills: "398 production-ready skills" shipped as nine domain bundles plus single-skill installs; MIT; credits vendored material.
- anthropics/skills: two plugins; disclaimer "Always test skills thoroughly in your own environment before relying on them for critical tasks."

Pattern: no reputable pack ships hundreds of skills as one installable unit. The large ones use one marketplace repo containing many thematic plugins (10-30 skills each) so installs are opt-in per domain.

## Q3. Security and trust norms for third-party skills

- Platform overview: "Use Skills only from trusted sources"; "a malicious Skill can direct Claude to call tools or run code in ways that don't match the Skill's stated purpose"; "Treat like installing software".
- `claude plugin validate` flags path traversal, literal credential values in headers, and `http://`/`ws://` URLs to non-loopback hosts; `claude plugin eval` requires `--trust-plugin` or a first-run trust prompt.
- Snyk ToxicSkills (https://snyk.io/blog/toxicskills-malicious-ai-agent-skills-clawhub): 3,984 skills scanned: "13.4% of all skills, or 534 in total, all contain at least one critical-level security issue."; 76 outright malicious; "Agent Skills are a software supply chain".

Implication for a publisher: ship no scripts that fetch remote content or load instructions from URLs, no hardcoded credentials, document every script's side effects, and expect reviewers to grep for `curl`, `Invoke-WebRequest`, base64 blobs and env-var reads.

## Q4. validate, eval, /skill-doctor

- validate: `claude plugin validate <path> [--strict]`; exit 0 "Validation passed", 1 failed, 2 unexpected error; schema and syntax, not behaviour.
- eval (https://code.claude.com/docs/en/plugin-evals): "For each run of a case, Claude Code starts a fresh, isolated non-interactive session with only your plugin loaded"; three runs per case by default; ablation `WITH`/`W/OUT`/`Δ`; "The most common first finding is a `Δ` near zero with the case's `tool_used: Skill` grader failing, which means Claude isn't choosing your skill on natural phrasing."
- /skill-doctor: "see each skill's context cost and usage"; columns per secondhand reports: name, source, listing context cost, 7-day tokens, invocations, last used.

## Q5. De-identifying personal skills before publishing

No official or community page found on this; inferred checklist: grep for `C:\Users\`, the workspace path, the owner's name and e-mail, repo URLs, issue numbers, local tool names; rewrite one-person rituals generically with `${CLAUDE_SKILL_DIR}`/`userConfig` or leave them out; strip transcript excerpts and receipts; replace the owner's name with "the user"; drop scripts that read local ledgers.

## Q6. Licensing and attribution norms

MIT or Apache-2.0 at repo root, SPDX `license` in every plugin.json, a THIRD_PARTY_NOTICES or per-skill credit line for anything derived, and a "test thoroughly in your own environment" disclaimer.

## Recommendation (10 lines)

1. Do not publish all ~750 as one plugin: only roughly 5-40 descriptions survive the listing budget, the rest degrade to bare names, and routing fails.
2. Build ONE marketplace repo containing several thematic plugins under `plugins/<theme>/skills/...`, 10-30 skills each, with `category`, `tags`, SPDX `license`, permanent kebab-case names.
3. Lead with a curated "core" plugin of the 20-40 skills actually invoked; mark niche plugins `defaultEnabled: false`.
4. Keep machine- and owner-specific rituals out of the public set; grep for paths, names, e-mails, issue numbers and local hook/tool names before every release.
5. Trim every description to the 1,024-char platform limit, third person, explicit trigger phrases; most important instructions in the first 5,000 tokens.
6. `disable-model-invocation: true` on slash-style utilities; document `skillOverrides`/`name-only`.
7. No scripts that fetch remote content, load remote instructions, or embed secrets; list each script's side effects in the README.
8. Gate releases on `claude plugin validate --strict` and `claude plugin eval` with `tool_used: Skill` graders and `--ablation with-without`.
9. MIT at the root, `author`/`homepage`/`repository` in each plugin.json, THIRD_PARTY_NOTICES for anything vendored, a "test thoroughly" disclaimer.
10. Leave the long tail in the private library or an `experimental` plugin that is off by default; promote skills into a public theme only after they earn invocations.
