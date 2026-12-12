# Research D: what people say on social media and video about strangers' skill packs (2026-10-26)

Scope: social posts, GitHub issue threads, YouTube pages. Not vendor docs. Does not repeat the 2026-10-25 note
(skill context cost, marketplaces/pack sizes, skill routers, the 6 skill tutorials, telemetry patterns of
Homebrew/Angular/Nuxt/Next.js/gh/VS Code/PyPI).

Access notes (affect what could be quoted):
- reddit.com and old.reddit.com cannot be fetched from this tool; the r.jina.ai proxy returns a block page, and one
  proxy call was denied by the auto-mode classifier. So NO Reddit thread was read directly. One Reddit quote below is
  secondhand and marked as such.
- No X/Twitter posts surfaced in any search (three searches aimed at x.com returned only blog listicles).
- YouTube: pages were read via a text proxy, which gives title, channel, date, views, description, chapters and top
  comments, but NO transcript. Every video item below says what was read.
- Every quote below is under 125 characters and comes from a page that was fetched; items marked "snippet only"
  were seen only in search results and are not quoted.

## Q1. Onboarding for strangers: first five minutes, and what made people uninstall

What people wanted in the first minutes (in their words):
1. "When I need code review I should just say "review it"." - para_parolu, HN, 2026-05-27,
   https://news.ycombinator.com/item?id=48289950 (comment 48295916). The ask: the model picks the skill, not the user.
   bcherny (Anthropic) replied the same day that Claude will now know to use /code-review.
2. "We really need some consolidation around commands, skills, subagents, and plugins." - mil22, HN, 2026-05-27,
   same thread (comment 48295884). Also: "I uninstalled all my LSPs and haven't looked back."
3. "For skills, it only reads the summary telling it when to read the rest." - mahboi, HN, 2026-09-18,
   https://news.ycombinator.com/item?id=49760187 (comment 49761350). Says too many skills confuse/clutter; a few
   tactical ones beat pasting prompts.
4. Install must simply work: addyosmani/agent-skills issue #249, zhayes84, 2026-06-11,
   https://github.com/addyosmani/agent-skills/issues/249. `/plugin install` failed with "Failed to install: Failed
   to clone repository" / "Permission denied (publickey)" on Windows; a manual clone "isn't an installed plugin
   within Claude Code." Maintainer nucliweb, 2026-06-12: "this is a known friction point on Windows." Fixed by PR #368
   on 2026-07-10. Note: a month of broken first-run for Windows users of a 300k-star pack.
5. "if a repo has 12 skills you only want 1, you still get all 12." - alex_metacraft (Show HN askill), 2026-02-11,
   https://news.ycombinator.com/item?id=46970689. Also: "Trusting random files from GitHub without any review felt
   like the early days of npm." (1 point, 1 comment: the tool did not catch on.)

What made people uninstall or refuse to install:
6. "you likely should never install ANY skill that you didn't create yourself" - gck1, HN, 2026-03-27,
   https://news.ycombinator.com/item?id=47543139 (comment 47545794); warns of a "junk drawer of random skills that get
   auto updated". Reply s900mhz, 2026-03-27: "You do not want to log in one day to find your favorite workflow has
   changed via updates." Reply dance2die, 2026-03-27: "Non-tech users starting to use Claude code and won't care to
   get the job done" (i.e. they will install anyway).
7. "skills have come to feel like the junk drawer in the kitchen" and "skills were a bad abstraction" - superfrank,
   HN, 2026-05-27, https://news.ycombinator.com/item?id=48289950 (comment 48301879). binarymax, 2026-05-28: "I just
   treat skills as "prompts", and I scope them to domain specific tasks."
8. "I installed all 47. Tested every single one against vanilla Claude Code output. Forty of them made the output
   worse." - Mikhail Shcheglov, Substack, 2026-03-15,
   https://corpwaters.substack.com/p/the-ultimate-guide-to-claude-code
9. Superpowers reviews, YouTube comments on "Superpowers + Claude Code: Full Test & Honest Review" (AI Unleashed,
   2026-02-17, https://www.youtube.com/watch?v=98e8lpOtaWc):
   - @justinbutcher3623: "It intruded where it wasn't wanted, and totally messed up one of my projects." and
     "1m context negates the need for this nonsense now."
   - @Malephex: "it also burned tokens like a Saturn C1 booster rocket"
   - @enzoshow: "SuperPowers is a nightmare, it BURNS tokens like crazy!"
   - @MikeOShea-zm5om: "The extra context eaten up by these skills typically is a waste of tokens, more time, more cost"
   - @brettolmstead1296: "found Superpowers a bit helpful, but definitely a lot slower."
10. Silent injection: anthropics/claude-code issue #39686, MidnightDarling, 2026-03-27,
    https://github.com/anthropics/claude-code/issues/39686: "Claude Code silently loads skills and plugins from the
    user's claude.ai web account"; "The user loses ~6,000 tokens of context window per session to duplicated,
    unwanted content."; "There is no granular control." Only human reply, raye-deng, 2026-03-27: "The more concerning
    aspect here isn't the 6K tokens — it's the opacity." Closed "not planned" by bot 2026-04-26, locked 2026-05-04.
11. Two maintainers' own clean-up records (what gets uninstalled after real use):
    - Towerism/claude-config issue #62, 2026-10-20, https://github.com/Towerism/claude-config/issues/62: two
      claude-code-skills plugins (34 + 38 = 72 skills) loaded every session; transcripts showed 17 ever used; the 53
      unused cost about 5,400 tokens/session vs about 1,800 for the kept 17; two skills named in CLAUDE.md never
      loaded. Outcome: removed both plugins, copied the 17 into config/skills/.
    - wadakatu/dotfiles PR #53, merged 2026-10-26, https://github.com/wadakatu/dotfiles/pull/53: counted usage over
      4,508 local sessions since 2026-07-28; dropped context7 ("unused since 09-24; its MCP server only offered the
      authenticate tools, so it was not working") and four plugins "used at most once at install time".
12. Secondhand (NOT fetched): Reddit r/ClaudeCode "are you guys still using the superpowers skill" (June 2026), top
    comment u/MindCrusader "For me superpowers are a bit bloated." - seen only via an mcp.directory article.
13. Snippet only (not fetched, not quoted): anthropics/claude-code #52456 (/plugin TUI cannot uninstall reliably),
    #74706 (July 2026) and #98894 (2026-10-20) (uninstalled claude.ai plugins re-enable within seconds, closed not
    planned), #76043/#76754 (uninstall removes the wrong same-named plugin).

Pattern: nobody asked for a tour. They asked (a) that it install on their OS, (b) that the model route by itself,
(c) to take one skill out of twelve, (d) to know the per-session token cost, (e) that nothing changes silently.
Uninstall triggers: tokens/slowness, unwanted intrusion into unrelated tasks, auto-update fear, opaque injection.

## Q2. Sending feedback and ratings back to a solo maintainer

Evidence that users DO send structured feedback: thin. Evidence that maintainers are building prefilled-issue flows
for CLIs and agents in 2026: strong, but with almost no social reaction.
1. apify/apify-cli issue #1519, patrikbraborec, 2026-10-22, https://github.com/apify/apify-cli/issues/1519:
   "When a command fails, the CLI prints only a bare link to `github.com/apify/apify-cli/issues`." Proposes
   `apify issue` (prefilled with version/OS/install method/failing command, `--no-browser` for agents) and
   `apify feedback` tagging human vs agent; cites Supabase `supabase issue bug|feature|docs`, Stripe
   `stripe feedback --actor human|agent` (reads CLAUDE_CODE_ENTRYPOINT), Vercel `vercel feedback`. One comment,
   2026-10-23: "we should consider different name than `issue` as it might be confusing with Actor issues." No reactions.
2. Sannrox/hoshi issue #233, 2026-10-20, closed via PR #241 on 2026-10-21, https://github.com/Sannrox/hoshi/issues/233:
   `hoshi bug` "shows exactly what will be shared"; "After an explicit confirm it opens the URL in the browser";
   "nothing opens or saves without an explicit confirm unless `--yes` is passed". No token, no API call; the URL carries
   only summary/version/OS/channel/crash hash; the full report stays local. No comments.
3. anthropics/claude-code issue #49413, danielrosehill, 2026-04-16,
   https://github.com/anthropics/claude-code/issues/49413: "Filing well-formed issues against `anthropics/claude-code`
   from inside an active Claude Code session is higher-friction than it should be." Proposes a first-party feedback
   skill, one skill per ISSUE_TEMPLATE type, preview before `gh issue create`. Zero human comments; closed by bot
   2026-05-24; locked 2026-07-18. Author shipped it himself: https://github.com/danielrosehill/Claude-Code-Feedback.
4. laurigates feedback-plugin, https://github.com/laurigates/claude-plugins/tree/main/feedback-plugin (v1.13.2, MIT):
   "Files skill bugs from a session as GitHub issues, and turns a week of session friction into proposed rule, skill or
   hook PRs." Opt-in usage log writes locally to `~/.claude/skill-usage.jsonl`. 59 stars, enabled in 1 public repo,
   no ratings anywhere.
5. The older base rate, 4ian/GDevelop discussion #5320, https://github.com/4ian/GDevelop/discussions/5320:
   Oxey405, 2022-11-06: "most users don't even fill out the form and just send the crash report as it's nothing";
   AlexandreSi, 2022-11-07: "we can consider that we end up having 1 issue opened on GitHub for something like 10
   crashes." Oxey405's fix: "I found a way to include all of the form data in a single Github URL".
6. Social reaction to any non-opt-in collection (gh CLI opt-out telemetry, HN 2026-04-22,
   https://news.ycombinator.com/item?id=47862331; the pattern itself is in the prior note, only the voices here):
   tomrod: "Once you start collecting telemetry on external users defaulted to opt-in you're not a good faith actor in
   the ecosystem."; nkrisc: "if it's not entirely opt-in, I think it is effectively spying no matter what you're
   collecting"; alexchantavy: "As long as a company is upfront about it and provides an opt-out mechanism, I don't see
   a problem with it."; TimorousBestie: "How does a user even know that that checkbox does anything?"; Lammy,
   2026-04-22: "It's the metadata that's important here, so payload contents (including encryption) don't even matter."
7. What the popular packs themselves do: mattpocock/skills README (303.8k stars, 27 skills, fetched 2026-10-26,
   https://github.com/mattpocock/skills) asks for no feedback, results or issues; closest line: "Hack around with them.
   Make them your own. Enjoy." obra/superpowers has .github/ISSUE_TEMPLATE with bug_report.md, feature_request.md,
   platform_support.md, config.yml (https://github.com/obra/superpowers/tree/main/.github/ISSUE_TEMPLATE); field
   contents were not readable from the listing page.
8. Not found after four targeted searches: any "share your results" ask on a skill pack with visible replies; any
   skill rating system (marketplaces list no ratings; claudepluginhub shows a computed "confidence score"); any
   published opt-in count for a solo maintainer's usage bundle.
9. Snippet only (not fetched): XPTerrainBuilder #565 (prefilled redacted report, ~2026-10-13), zpeters/beeline #25
   (~2026-10-21, "Report this page" prefills URL and reason, no login), Invidious crash page linking a prefilled
   new-issue (duplicate flooding reported).

Pattern: in 2026 the accepted shape is "preview what will be sent, explicit confirm, open a prefilled new-issue URL,
keep the full report local, tag human vs agent." Nobody reports receiving ratings. Expect roughly 1 report per 10
failures at best, and zero unsolicited praise.

## Q3. Video transcripts (2025-10 to 2026-10) on choosing/routing skills, marketplaces, too many skills

No transcript was reachable for any video; each item uses the fetched page's description, chapters and comments,
quoted in the speaker's/commenter's own words only where the page shows them.
1. "Matt Pocock's EXACT System To 10x Your Claude Skills" - Austin Marchese, 2026-09-29,
   https://www.youtube.com/watch?v=QsU0f-547rQ (53,454 views). Chapters: "Notice What You Keep Sending Back";
   "Use Leading Words"; "Step 3: Make Skills Smaller and Harder to Use"; "Iterate With the Send It Back Test";
   "Cut the No-Ops"; "Why You Should Never Copy Someone's Skills". Description: "how to write them in 20 words instead
   of 2,000"; prompt shown: "Flag every place I sent something back: where I corrected, redid, or re-explained what
   you gave me." and "Rank which ones are candidates to become a skill."
2. "Matt Pocock's Claude Code Skills Beat Superpowers Now" - Eric Tech, 2026-08-07,
   https://www.youtube.com/watch?v=8D8ewFBJfFM (~105K views). Reviewed all 51 Pocock skills; description: "My verdict:
   on frontier models, modular skills beat Superpowers". Chapters: grill-me, to-spec, to-tickets, code-review, Deep
   Modules. Viewer comment: "It no longer asks one question at a time."
3. "5 Claude Code Plugins You Should Install First" - GritAI Studio, 2026-06-23,
   https://www.youtube.com/watch?v=iOgOM6gXChw (16,457 views). Chapters: three discovery methods; installing
   (interactive and direct, trust model); "Managing plugins (update, disable, remove)"; starter pack of Superpowers,
   Frontend Design, Commit Commands, Plugin Dev, Document Skills. Description: "my curated starter pack of 5 that
   every Claude Code user should have"; "It's about getting value from what's already out there, today."
4. "Why Your Claude Skill Doesn't Trigger (Fix Your Description)" - Pavan Adhav (Short), 2026-04-02,
   https://www.youtube.com/shorts/yXhStz8olpI (161 views). Description: "There's no AI classifier routing to your
   Claude Code skill. Claude reads a plain text list and decides."; "Why Claude undertriggers skills (official
   Anthropic guidance)"; "How to write descriptions that catch every synonym and file type"; mentions the 16,000-char
   shared description budget.
5. "Superpowers + Claude Code: Full Test & Honest Review" - AI Unleashed, 2026-02-17,
   https://www.youtube.com/watch?v=98e8lpOtaWc (18,232 views). Built the same Shopify app with and without Superpowers;
   chapter "The Verdict: Is Superpowers Worth It?". Comments are the sharpest social signal found (see Q1 item 9).
6. Possible overlap with prior note's tutorials: "5 Claude Code skills I use every single day" - Matt Pocock,
   2026-03-16, https://www.youtube.com/watch?v=EJyuu6zlQCg (544,968 views). Comment @JPSeabury: "Thank you for helping
   me become more narrow and precise in my skill writing". Related titles seen on the page but not fetched:
   "Pocock vs Pstack vs Osmani: Which Skill Pack Wins?" (Rob Shocks; only a PR mentioning it was found,
   https://github.com/QualityAtSpeed/agenticengineering-nl/pull/143, 2026-10-08) and "Matt Pocock vs Addy Osmani: I
   Tested Both Skill Packs" (https://www.youtube.com/watch?v=IDQs0VBL5UY, not fetched).

## Searches run (WebSearch extended unless noted; about 35 web searches plus 8 hn.algolia.com API queries)
- r/ClaudeAI "uninstalled" "too many skills" -> only GitHub issues, no Reddit pages.
- Reddit skill pack README "what does it do" -> vendor guides.
- site:news.ycombinator.com plugins marketplace -> HN 45607117, 48289950, 45530150, 46150605, 46685829.
- X/Twitter "uninstalled" skills -> Towerism #62, wadakatu PR #53, issue #39686 (no X posts).
- issue template "what did you try" "what happened" -> generic docs only.
- prefilled issue link CLI -> Apify #1519, Hoshi #233, XPTerrainBuilder #565, beeline #25.
- YouTube "too many skills" -> Pocock/Marchese videos, corpwaters Substack.
- YouTube marketplace review -> listicles. YouTube marketplace walkthrough -> one pre-2026 video.
- site:reddit.com r/ClaudeCode skills; site:reddit.com superpowers bloat; reddit "first five minutes";
  reddit.com/r/ClaudeAI superpowers; r/ClaudeAI "I uninstalled" -> nothing fetchable (vibecoding.app, mcp.directory).
- HN opt-in telemetry -> gh CLI thread 47862331. reddit "would you opt in" telemetry -> Audacity, Puppet (old).
- YouTube skill routing -> Short yXhStz8olpI. YouTube skills not triggering -> dev.to guides and the Short.
- x.com superpowers bloat -> mcp.directory article (secondhand Reddit quote).
- "share your results" benchmark; "share your results" README -> none.
- YouTube superpowers obra -> written reviews. YouTube Sept/Oct 2026 -> Eric Tech, GritAI, AI Unleashed.
- /feedback plugin repo -> #49413, danielrosehill, laurigates. ISSUE_TEMPLATE claude skill -> none exact.
- Puppet beanie opt-in count (standard mode) -> none.
- stripe/supabase/vercel feedback reaction -> agentboard #42, ohtli #153 only. skill ratings -> none.
- CLI "report this issue" reaction -> GDevelop #5320, Invidious.
- "Pocock vs Pstack vs Osmani" -> PR #143 and IDQs0VBL5UY. x.com mattpocockuk/obra/addyosmani "turned off" -> listicles.
- hn.algolia.com: "claude code skills installed uninstalled", "too many skills claude", "junk drawer skills",
  "figure out what plugins", askill, "skills readme trust" (0), "superpowers installed 2026" (0), "prefilled issue" (0).

## 10 lines for the author of a skill-router plugin
1. First run: print the list of what got installed with the one-line trigger per skill and the token cost of that
   listing per session. The two real clean-ups (Towerism, wadakatu) were done by hand from transcripts; do it for them.
2. Let the user keep 1 of 12. "you still get all 12" is the stated reason askill existed and the reason packs get removed.
3. Route by meaning so the user can say "review it". The HN ask and Anthropic's reply agree; a menu is not the fix.
4. Descriptions are the router. There is no classifier; a plain-text list decides. Keep each description short and
   synonym-rich, and show the user the shared budget they are spending.
5. Never auto-update silently. "favorite workflow has changed via updates" is the fear that makes people refuse
   any stranger's skill at all.
6. Make uninstall real: remove the listing, not just the files, and do not re-enable on the next sync.
7. Feedback: one command that previews exactly what will be sent, asks for an explicit confirm, then opens a prefilled
   new-issue URL; nothing posts without the confirm; tag human vs agent. That is the 2026 consensus shape.
8. Expect about 1 report per 10 failures and zero ratings. Rely on an opt-in local usage log the user can read, not on
   anything that phones home; non-opt-in collection draws "spying" within hours.
9. Test the install path on Windows first; a 300k-star pack shipped a month of "Permission denied (publickey)".
10. Prove value against vanilla before adding anything: "Forty of them made the output worse" is the bar strangers use.
