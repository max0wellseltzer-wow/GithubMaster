# Handoff: one preset, one place, pushed (2026-11-23, session b0fd42c5)

Max asked for one thing above the rest this day: the longer-and-cheaper way of working, built whole, kept in
one place, and never lost. Two sessions had been building it side by side, this one and its fork (04501823),
each with its own preset, its own state packet and its own tool cut. By the end the two were one. **lean-long**
is the single preset for long, context-heavy work. It holds every saving lever either session found, including
the ones that had lived only in Max's user settings on this PC, each with the reason it is there. Every branch
that held work nowhere else is merged into `master`, and `master` is on GitHub.

## Start here

1. Work in `C:/GithubMaster` on `master`, pushed to `github.com/max0wellseltzer-wow/GithubMaster` with this
   note in it. `git -C C:/GithubMaster status -sb` says whether anything newer is still unpushed.
2. One command shows the whole way of working, with a check of this PC:

       python C:/GithubMaster/loadout/presets/presetGHM.py show lean-long

3. One command puts it into any repo (run `git init` there first; `--install-tools` installs missing programs):

       python C:/GithubMaster/loadout/presets/presetGHM.py apply lean-long <folder>

4. Then read `workshop/vaults/wayfinder/first-whole-preset/MAP.md` (Max's rulings, quoted) and ticket 15
   (every measurement, newest at the end).

## What lean-long is, in one screen

| part | what is in it |
|---|---|
| 12 pieces | deny.base, tools.lean, rtk.base, plugins.lean, graphify.base, fractal.base, fractal.rules, trim.pointer, packet.state, cache.keep, compact.base, subagents.base |
| 10 limits (`env`) | output caps (Bash 12,000; Read 8,000; MCP 8,000), subagents on haiku at medium effort, tool search on, no git instructions, no goal check-ins, no prompt suggestions, caveman ultracave |
| 5 settings | 1-hour prompt cache, output style Concise, auto memory off, away summary off, skill listing at 3% |
| `judged` | 8 levers in it by judgment and not yet by a bench row, each with its reason; one left out on purpose (compacting at 70%: each compaction rebuilds the cache, the largest cost) |
| `outside` | context7 and caveman plugins (checked: `ok` or `MISSING` with the command); two steps no file can hold, printed `BY HAND`: say yes to the graphify server once, type `/mattpocock-skills:handoff` yourself |
| 6 steps | shown at every session start: cards before files, batch the turns, wide reading to a haiku subagent, tests cut to their evidence, /clear between tasks, end in three lines |

The values go into the repo's `.claude/settings.local.json`, which git leaves out: apply again after a clone. A
value Max set there by hand is kept, and `apply` says so. How to repeat all of it anywhere:
`workshop/vaults/wayfinder/first-whole-preset/REPEAT.md`.

## Proven (five runs an arm unless said; every run right; list $ from the billed total)

| result | numbers | where |
|---|---|---|
| lean-long about halves the long task | median $0.213 against bare $0.399; after the fractal fix every lean-long run ($0.16-0.26) cost less than every bare run ($0.36-0.47) | ticket 15 |
| tools.lean carries most of it | without it lean-long's median rises to $0.365 | ticket 15 |
| lean-long 36% under bare when work resumes after /clear | $0.366 against $0.568, both sessions | ticket 15 |
| the code-written packet steadies the session that re-orients | session 2 $0.14-0.16 with it five times of five; $0.16-0.35 without, one run 21 turns | ticket 15 |
| the 1-hour prompt cache fits Max's sessions | a 5-minute cache would cost 1.261x on 400 real transcripts | `benchGHM.py --ttl 400` |
| a 5-minute cache wins when no person is in the run | lean-long $0.160 against $0.213 (3 runs) | ticket 15 |
| denying unused tools shrinks every start | a throwaway repo from 32,136 to 15,153 tokens; denying ToolSearch instead backfires (58,533) | tickets 08, 15 |
| graphify's and context7's MCP servers were never called in 1,680 transcripts | graphify is used by its command line | ticket 15 |

Not proven: reads.once, reads.outline, reads.fence, memory.recipes, trim.pointer's pytest cut. The bench's
tasks read only a few files; Max's real sessions spend 7% of Read bytes on unchanged re-reads and 17.7% on
whole reads over 400 lines. `--rent` has given no piece a verdict yet: every range still overlaps.

## Max's words this day, verbatim

- "longer and cheaper is for sure the first build I want to make with you. Its the one I will use the most."
  A stackable on a preset is "allowed unless it changes what the preset fixes." "The preset always always always wins."
- "factor you opinion and judgment as a factor whether it can be proven or not."
- "Ruflo can defiantly be turned off as a plugin, are we sure there is not great savings to be had by keeping ×5,
  expo, vercel and frontend-design turned on in user settings? Make sure there truly is not before turning ×5,
  expo, vercel and frontend-design off"
- "They must be Automatically or semi Automatically installed for instant use."
- "A preset is whole. Its more complete then even you give it credit for."
- "Anything that earns their tokens on any bench or judgment you can think of that would be productive as well as
  mostly just things that earn their tokens on the bench."
- "BUILD EVERYTHING and if you can't in one turn setup the next turn after to continue the work until literally
  everything conceptually-fundamentally is utterly and completly built"
- "I want all things/variables like settings to live in one place for ease of access and improved organization.
  That one place is githubmaster."
- "We need the instructions on how to activate any token saving measure that does not automatically get saved
  between sessions."
- "I literally pick a model and permission mode everytime I use a claude session." Never remind Max of either.
- "you need to merge the branch so everything from this sessions AND literally everything useful in the sessions
  the handoffs come from is available to githubmaster as a preset or as anything else. I Just would hate for all
  our work to get forgotten carelessly."
- To the fork, asked which tool cut stays: "Keep tools.lean". Then, here: "I want to create multiple presets,
  stacks, and maps for usage saving workflows. So have one that still runs deny.tools." Both stay as stackables:
  lean-long runs tools.lean, solo-recall runs deny.tools. Many presets, stacks and maps are the aim, not one.
- "push master to github"
- Standing: "Never report a value you can't prove; emit a status instead." "Don't trust the AI about itself."
  "stop making up instructions of mine" "Do not over engineer or slop up our githubmaster folder whatever you do."

## What the merge decided

- Two presets for one job became one: this session's long-cheap was folded into the fork's lean-long, which
  already had bench rows under that name.
- Two state packets wrote the same file: the fork's packet.state stayed (it records the task as Max typed it,
  the files edited and the last test run, and shows only after /clear or compaction); compact.base+packet went.
- Undone 2026-11-24 on Max's "yes more stackables": long-cheap is its own preset again (deny.tools and
  compact.base+packet, where lean-long has tools.lean and packet.state), and compact.base+packet is back, writing
  its own `ghm-compact-packet.md`. Both apply to an empty repo. A twin worth racing is kept, not merged away.
- trim.pointer kept both lines of work: the byte budget ported from OpenAI Codex, stderr included, and the fork's
  pytest cut and PowerShell cover.
- presetGHM checks plugins and BY HAND steps; programs are readyGHM's (from GitHub's master), not a second copy.
- Ticket numbers collided: the fork's 09 and 10 are now 15 (what the prefix costs) and 16 (fifty savers). Its own
  handoff still calls them 09 and 10.
- Nothing that works is thrown away; a piece no preset wants stays a stackable for the next preset. Found
  after the merge: lean-deep named reads.once, which the fork had cut that morning, so lean-deep could not be
  applied; reads.once is back. deep-read stopped at obsidian.base, whose installer needs options; a preset's
  piece may now carry its options as in a stack. The preset selftest now fails when a preset names a piece that
  is not in loadout, and all six presets apply to an empty repo.
- Also merged: the hc guard (reverent-driscoll), the start map's cap (graphify-meaning), the token savers ported
  from Codex (kind-austin), and readyGHM with the install table (GitHub's master).

## Open, in the order that gets the most done

1. A bench task that reads the way Max's sessions read; then lean-deep and its leave-one-out arms on it, five
   runs each. Until then the read savers cannot be judged.
2. From the fifty savers (ticket 16): a diff on a changed re-read, byte-stable SessionStart text, unused
   connectors denied per repo, code mode for repetitive jobs.
3. Ticket 14: tasks 1-4 with tools on; decode solo-recall's task-4 failure from its kept transcript.
4. Ticket 13: the first language stackables (recall.focus, compact.indra) as lean-long arms.
5. Ticket 12: grill Max on start context item by item, with ticket 15's never-called list (61 of 98 skills,
   8 of 8 MCP servers, 3 of 12 agents).
6. Tickets 09 and 10: the plugin audit's agent never finished; plugins and connectors stay until each is proven.
7. Ticket 07, the preset's spec, when 12, 13 and 14 close.

## Waiting on Max

- Four inert hook files in `C:\GithubMaster\.git\hooks\` (post-checkout, post-commit, post-merge, post-rewrite).
- "Close the two git commit bypasses in the draft and retest?" (an earlier session; not answered).
- The claude.ai connectors (Notion, Asana, Atlassian, HubSpot, Carta) need Max's sign-in; none was ever called,
  and none is proven to save usage.

## Changed outside the repo, on this PC

- `~/.claude/settings.json`: the five ruflo plugins off; trailofbits x8, expo, vercel and frontend-design back on
  after Max's Q2; 17 built-in skillOverrides restored.
- `~/.claude/skills/skill-maestro/listing_core.txt`: the core is skill-maestro and librarian; listing.py keeps a
  strict entry for a skill not on disk.
- `C:/brain/skill-library`: 97 skills copied from plugins then switched off (those back on now have twins), and
  the fork's `usage-savers` skill (not committed there: `C:/brain` had others' uncommitted changes).
- Backups of the old user settings and listing core: `C:/Users/Max/.claude/backups/2026-11-23-session-b0fd42c5/`.

## Traps already paid for

- One run says nothing: the same arm has cost $0.211 and $0.545 on the same task. Five runs, ranges, then a verdict.
- The result event's `usage` can hold only what followed the last compaction; the bench reads `modelUsage`.
- A heredoc holding a backslash is refused by the escape-proof hook: write the script with Write, then run it.
- general-purpose agents are denied by Max's permissions: use lean-worker, lean-finder, Explore or claude-code-guide.
- `/mattpocock-skills:handoff` is user-only: Claude cannot start it.
- A `git commit` chained after other commands came back "Tool permission request aborted" several times; the
  same commit alone went through. The gate takes 2 to 5 minutes.
- Before fast-forwarding master, the main checkout must hold no uncommitted copy of a file the branch adds.
- Take the next free ticket number; two sessions on one map will otherwise collide.
