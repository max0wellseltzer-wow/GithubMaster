# Skill collections, guidance and evidence for a 7,000-skill plan

Stars and sizes are as shown on the live pages on 2026-11-01, unless marked. I ran 36 searches. Page details come from WebFetch's model summaries, so check any exact figure before relying on it.

## 1. Collections
| Collection | Size | License | Distinctive | Copy with attribution? |
|---|---|---|---|---|
| [anthropics/skills](https://github.com/anthropics/skills) | 186k stars; count not on page (a third party lists 21) | Mixed: many Apache-2.0, docx/pdf/pptx/xlsx source-available | Includes spec, template, skill-creator; README says demonstration use | Apache ones yes, per folder; document skills no |
| [ComposioHQ/awesome-claude-skills](https://github.com/ComposioHQ/awesome-claude-skills) | 78.5k; claims 1000+, about 160 listed | Apache-2.0; per-skill may differ | Mostly links; about 78 Composio app automations | Only in-repo items; linked repos carry their own terms |
| [travisvn/awesome-claude-skills](https://github.com/travisvn/awesome-claude-skills) | 15.7k; about 29 entries | Not verified | Short list with a security warning | Don't assume so |
| [VoltAgent/awesome-agent-skills](https://github.com/VoltAgent/awesome-agent-skills) | 36.7k; badge says 1497+ | MIT (list) | Grouped by publishing team; "not AI-slop" | The list yes; linked skills per source |
| [danielmiessler/Fabric](https://github.com/danielmiessler/Fabric) | 44.5k; 100+ patterns (listing truncated) | MIT | One `system.md` per folder; custom patterns override built-ins | Yes |
| [obra/superpowers](https://github.com/obra/superpowers) | 310.2k; 15 skills | MIT | Small chained workflow, session-start bootstrap, separate eval harness; rarely accepts new skills | Yes |
| [wshobson/agents](https://github.com/wshobson/agents) | 42.1k; 94 plugins, 202 agents, 185 skills, 105 commands | MIT; external plugins differ | One source with adapters for other harnesses; static `plugin-eval` checks | Yes, local source |
| [davila7/claude-code-templates](https://github.com/davila7/claude-code-templates) | 33.0k; "100+" per README, [633 per a third party](https://agentconn.com/skills/claude-code-templates) | MIT; bundled items keep theirs | Aggregator with a useful attribution table | Check each item's upstream |
| [K-Dense-AI/scientific-agent-skills](https://github.com/K-Dense-AI/scientific-agent-skills) | 55.6k; 177 skills | MIT, plus a per-skill `license` field | Weekly Cisco security scan; removed vendored Anthropic document skills | Yes, after checking the field |
| MCP directories: [Glama](https://glama.ai/mcp/servers), [PulseMCP](https://www.pulsemcp.com), [Smithery](https://smithery.ai), [official registry](https://dev.to/amareswer/the-mcp-registry-by-the-numbers-38nc) | Secondary, conflicting: 17k-51k, 7k-20k, 3k-6k, 30k | Per server | Indexes, not content; Glama grades quality, Smithery hosts | Per server only |
| [PatrickJS/awesome-cursorrules](https://github.com/PatrickJS/awesome-cursorrules) | 41.1k; about 214 `.mdc` rules | CC0-1.0 | 13 tech categories; frontmatter has globs and `alwaysApply` | Yes; attribution optional |
| [openai/openai-cookbook](https://github.com/openai/openai-cookbook) | 76.9k; size not stated | MIT | Notebooks and guides, not a prompt library | Yes, keep notice |
| [LangChain Hub](https://docs.langchain.com/langsmith/manage-prompts) | Not stated | ToS; no prompt license found | "user-generated and unverified" | Treat as no: reference only |
| Found along the way: [context engineering](https://github.com/muratcankoylan/Agent-Skills-for-Context-Engineering), [Trail of Bits](https://github.com/trailofbits/skills), [NeoLab kit](https://github.com/NeoLabHQ/context-engineering-kit) | 18 skills; not counted; 13 plugins | MIT; CC-BY-SA-4.0; GPL-3.0 | Closest match to memory and evaluation topics | Yes; share-alike; copyleft, so reimplement the idea instead |

## 2. Forty ideas
I read most of these from listings, not the SKILL.md files. Check quality and license before reuse. Tags: M memory/context, R research, S self-improvement, E evaluation. "(paper)" means I turned a paper's method into a skill idea.
1. M: Working memory as a typed graph where goals and constraints are never evicted: [mnemos](https://skillselion.com/skills/alinaqi/claude-bootstrap/mnemos)
2. M: Hook re-injects saved context and a file map after compaction: [project-context](https://github.com/K021/agent-harness)
3. M: Post-compaction "where you are" briefing built from memory files: [context-anchor](https://mcp.directory/skills/context-anchor)
4. M: Advises manual compaction at workflow boundaries: [strategic-compact](https://skillselion.com/skills/affaan-m/ecc/strategic-compact)
5. M: Local vault for handoffs between Claude, Codex and Cursor: [unified-memory](https://tessl.io/registry/skills/github/affaan-m/ECC/unified-memory/quality)
6. M: Two handoff sizes, under 500 and under 2,000 tokens: [context-management](https://skillselion.com/skills/89jobrien/steve/context-management)
7. M: Diagnoses context poisoning, distraction and clash: [context-degradation](https://github.com/muratcankoylan/Agent-Skills-for-Context-Engineering)
8. M: Failed attempts become records later agents must adopt or reject with a reason (paper): [negative knowledge](https://arxiv.org/pdf/2606.21024)
9. M: Retro with a staleness and line-count scan of memory: [retro](https://tessl.io/registry/skills/github/tslateman/duet/retro/review)
10. M: Builds a linted, cited wiki from raw sources: [karpathy-llm-wiki](https://gittrend.io/repo/Astro-Han/karpathy-llm-wiki)
11. M: Builds a knowledge base from past agent sessions: [llm-wiki](https://gittrend.io/repo/Pratiyush/llm-wiki)
12. R: Multi-level research that checkpoints to disk to survive compaction: [recursive-research](https://github.com/Anjos2/recursive-research)
13. R: Pipeline with a three-vote adversarial verification step: [deep-deep-research](https://www.skills.sh/kouko/monkey-skills/deep-deep-research)
14. R: A-E source quality ratings plus citation validation: [Deep-Research](https://agentskill.work/zh/skills/liangdabiao/Claude-Code-Deep-Research-main)
15. R: Extracts falsifiable claims; training-data recall doesn't count as evidence: [fact-check](https://tessl.io/registry/skills/github/Jamie-BitFlight/claude_skills/fact-check)
16. R: Claim decomposition, adversarial manuscript review, reproducibility check: [scienceclaw-verification](https://skillselion.com/skills/beita6969/scienceclaw/scienceclaw-verification)
17. R: Independent agents attack a claim, then accept, reject or escalate: [adversarial-verification](https://www.skillsdirectory.com/skills/aidall-adversarial-verification)
18. R: Asks what would disprove a claim, capped at three cycles: [fact-checking](https://tessl.io/registry/skills/github/bradygaster/squad/fact-checking)
19. R: Rebuts only when the original artifacts hold counter-evidence: [issue-adversary](https://skills.sh/henryqw/skills/issue_adversary)
20. R: Uncited claims get a source or a NOT_VERIFIED mark: [skill-research-process](https://skills.sh/jamie-bitflight/claude_skills/skill-research-process)
21. S: Saves non-obvious debugging discoveries as new skills: [continuous-learning](https://scour.ing/@minezone/p/https://github.com/blader/claude-code-continuous-learning-skill)
22. S: Atomic "instincts" with 0.3-0.9 confidence that can evolve into skills: [continuous-learning v2](https://skills.cat/skills/affaan-m/everything-claude-code/continuous-learning)
23. S: Edits a skill only for recurring learnings; one-offs go in commits: [skills-retro](https://skillsmp.com/creators/eumemic/dev-skills/skills-retro)
24. S: Reads transcripts and reports what went wrong with line-level evidence: [diagnosing-superpowers](https://github.com/obra/superpowers)
25. S: Treats the harness itself as the thing being optimized: [self-improvement-loops](https://github.com/muratcankoylan/Agent-Skills-for-Context-Engineering)
26. S: Locked metrics, durable logs, rollback and approval boundaries: [harness-engineering](https://github.com/muratcankoylan/Agent-Skills-for-Context-Engineering)
27. S: Curates session insights into CLAUDE.md: [/memorize](https://neolab.gitbook.io/cek/plugins/reflexion/memorize)
28. S: Masks skills per task using measured causal effect on a dev set (paper): [ASSAY](https://arxiv.org/abs/2606.15390)
29. S: Triage report attributing a failure to a skill (paper): [SkillTriage](https://arxiv.org/abs/2608.11888)
30. S: Rejects self-written skills tied to first-run filenames or data (paper): [EvoClawBench](https://www.alphaxiv.org/abs/2607.09711v1)
31. S: Drafts goal commands with verifiable completion conditions: [goal-prompt](https://github.com/trailofbits/skills)
32. E: Trials with deterministic and rubric graders, presets, CI threshold: [Skillgrade](https://blog.mgechev.com/2026/03/14/skillgrade/)
33. E: Audit, functional and trigger tests with saved baselines: [sample-agent-skill-eval](https://github.com/aws-samples/sample-agent-skill-eval)
34. E: Checks whether a skill changes what an agent produces: [skill-eval-harness](https://github.com/adewale/skill-eval-harness/wiki)
35. E: Flags assertions that pass with or without the skill: [skill-creator](https://raw.githubusercontent.com/anthropics/skills/main/skills/skill-creator/SKILL.md)
36. E: Native trigger rate measurement with a `tool_used: Skill` grader: [plugin eval](https://code.claude.com/docs/en/plugin-evals)
37. E: Pairwise comparison, rubrics and bias mitigation for LLM judges: [advanced-evaluation](https://github.com/muratcankoylan/Agent-Skills-for-Context-Engineering)
38. E: Tests whether an agent can actually use a tool: [agent-usability-test](https://github.com/VoltAgent/awesome-agent-skills)
39. E: Gate that fails a new skill if it degrades existing ones: [coexistence test](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/enterprise)
40. E: Sandboxed comparison of activation hooks, counting false positives: [Spence evals](https://scottspence.com/posts/measuring-claude-code-skill-activation-with-sandboxed-evals)

## 3. Anthropic guidance that affects 7,000 skills
- **Description rules:** at most 1,024 characters, third person, and it must say what the skill does and when to use it ([best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices)). Anthropic's [skills post](https://claude.dev/blog/lessons-from-building-claude-code-how-we-use-skills/) says it is "not a summary".
- **Name rules:** at most 64 characters, lowercase letters, numbers and hyphens, and no `anthropic` or `claude`.
- **Claude Code listing:** `description` plus `when_to_use` is capped at 1,536 characters, so put the key use case first. The listing's budget is 1% of the context window ([docs](https://code.claude.com/docs/en/skills)).
- **Overflow:** every name stays listed, and descriptions drop first for the least-invoked skills. Controls are `skillListingBudgetFraction`, `SLASH_COMMAND_TOOL_CHAR_BUDGET` and `skillOverrides` (`name-only`, `user-invocable-only`, `off`).
- **Loading costs:** about 100 tokens per skill for metadata, under 5k once triggered, and nothing for bundled files until read ([overview](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview)). After compaction, each skill keeps its first 5,000 tokens, within 25,000 combined.
- **My arithmetic (inference):** 7,000 × 100 tokens is about 700k tokens, so full listing is impossible. A 1% budget fits roughly 20 full entries on a 200k window, or 100 on 1M. Names alone may cost tens of thousands of tokens per turn, so test before listing them. Your unlisted library plus router fits this better than installing everything.
- **Scale limits:** the [enterprise guide](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/enterprise) says to limit what is loaded at once and "stop adding when performance degrades". The API allows 20 skills per request. I found no stated Claude Code maximum; the docs mention "100+" and Anthropic reports "hundreds" internally.
- **Structure:** body under 500 lines, references one level deep, table of contents for long references (100 lines in the docs, 300 in skill-creator). The enterprise guide also wants a registry with owner, version, dependencies and evaluation status.
- **Evaluation:** build evals before writing, with a no-skill baseline and at least three scenarios (enterprise: 3-5 queries per skill). [skill-creator](https://raw.githubusercontent.com/anthropics/skills/main/skills/skill-creator/SKILL.md) uses about 20 near-miss-heavy queries, a 60/40 split, three runs each and up to five rounds.
- **Tensions:** skill-creator wants "pushy" descriptions, while the [announcement](https://claude.com/blog/improving-skill-creator-test-measure-and-refine-agent-skills) says precision "becomes critical" as counts grow. The overview says "without context penalty", while the Claude Code docs say each listed skill adds context every turn. `/skill-doctor` reports cost and never-invoked skills.

## 4. Evidence on use and benefit
- **Data, skills can help:** [SkillsBench](https://arxiv.org/abs/2602.12670) (87 tasks) raised pass rates from 33.9% to 50.5%. Focused skills with at most three modules beat larger bundles. [An earlier-version snippet](https://arxiv.org/html/2602.12670v1) reported 16 of 84 tasks regressing and no average benefit from self-written skills; the current abstract summary shows neither.
- **Data, often no effect:** [SWE-Skills-Bench](https://arxiv.org/abs/2603.15401) ran 98 skills and 3,920 paired runs. The pass ratio moved from 76.6% to 76.9%, and 92 of 98 had no significant effect. Individual skills ranged from +17.7 to -17.0 points, and harmful ones anchored the agent on their own templates.
- **Data, realism erodes gains:** a [study of 34,198 skills](https://the-decoder.com/agent-skills-look-great-in-benchmarks-but-fall-apart-under-realistic-conditions-researchers-find/) (arXiv 2604.04323) gave Claude 55.4% force-loaded, 43.5% with distractors, 38.4% with curated skills removed, against 35.4% with no skills. Claude loaded a skill in only 16% of runs in the most realistic setting.
- **Data, refinement:** the same study found task-specific refinement raised Claude from 40.1% to 48.2%. Offline refinement that didn't know the task helped only sporadically.
- **Data, retrieval limits:** hit@5 was [73.5% over 690 skills](https://arxiv.org/abs/2608.06196), and a typed graph did 11.2 points worse than a hybrid ranker. Author-written queries overstated hit@5 by up to 44 points, so `find.py` needs test queries you didn't write.
- **Data, index skill bodies:** [SkillRouter](https://arxiv.org/abs/2603.22455) reached 74.0% Hit@1 on about 80k skills. Hiding bodies cost 37-44 points, and distilled descriptions stayed 7-21 points short.
- **Data, per-task selection:** [ASSAY](https://arxiv.org/abs/2606.15390) found the same skill helps some task types and hurts others. Per-task masking gave the largest gain, more than removing bad skills globally.
- **Data, skills cause failures:** [one study](https://arxiv.org/abs/2608.11888) logged 307 skill-induced failures, 125 functional and 182 efficiency, including 67 cases of excessive verification. [EvoClawBench](https://www.alphaxiv.org/abs/2607.09711v1) saw self-learned skills sometimes collapse scores (77.77% to 0.99%) and cost up to about 5x tokens.
- **Small or vendor data, triggering:** [Vercel](https://vercel.com/blog/agents-md-outperforms-skills-in-our-agent-evals) (sample unreported) got 53% with no docs or a default skill, 79% with explicit instructions and 100% with an AGENTS.md index; the skill was never invoked in 56% of cases. [Spence](https://scottspence.com/posts/measuring-claude-code-skill-activation-with-sandboxed-evals) (about 250 runs) got 50-55% with no hook and 100% with forced-eval, or 75% on harder prompts. Anthropic reports [5 of 6 skills](https://claude.com/blog/improving-skill-creator-test-measure-and-refine-agent-skills) triggered better after tuning, with no magnitudes.
- **Data, supply quality:** [66.8% of 137,470 skills](https://arxiv.org/abs/2603.22447) are in clone pairs, and 67% of those in name-based clone families are superseded. [Over 99% of SKILL.md files](https://arxiv.org/abs/2607.01456) have a smell, with no effect on performance measured. [Snyk](https://snyk.io/blog/toxicskills-malicious-ai-agent-skills-clawhub) found flaws in 36.82% of 3,984 skills and 76 confirmed malicious payloads.
- **Claims without data:** gotchas are the "highest-signal content", and single-category skills work best (Anthropic post). NeoLab's quality figures have no published method. K-Dense's 250,000+ scientists is self-reported. Vercel's explanation for passive context is a stated theory.

## What I couldn't verify
- **Sizes and licenses:** exact counts for anthropics/skills and Fabric (two Fabric searches returned textile results), plus cursor.directory, LangChain Hub's size and full ToS, and travisvn's license.
- **Paper versions:** SkillsBench and SWE-Skills-Bench numbers differ across versions. I read abstracts or summaries, not full papers. The Decoder figures are secondhand, and the EvoClawBench page names models inconsistently.
- **Scale behavior:** nothing I found tests Claude Code at 7,000 skills. Whether names count against the budget, and what `off` skills cost at startup, need a local test.
- **Unconfirmed secondary figures, left out:** RAG-MCP's 13.62% to 43.13% and the Berkeley leaderboard's 43% to 2%. The [26.1% vulnerability figure](https://aiweekly.co/alerts/claude-skills-study-flags-26-vulnerability-rate) and SkillCenter's 11.5% near-duplicate rate are also unconfirmed.
- **Skill listings:** most of the 40 ideas rest on directory pages or README summaries, and some listings are mirrors. Ideas 8 and 28-30 are my adaptations, not existing skills. I didn't run or audit any of them.
- **Licensing:** my copy verdicts read license labels only and aren't legal advice.
