# Handoff: one preset, one place, nothing forgotten (2026-11-23, session b0fd42c5)

Max wanted one thing above the rest this day: the longer-and-cheaper way of working, built whole, kept in one
place, and never lost. By the end, every branch that held work nowhere else had been merged into `master`.
Two sessions had built the same preset side by side; the two became one, `lean-long`. Every saving lever this
session found, including the ones that had lived only in Max's user settings on this PC, is now written in
that preset's file, with the reason it is there.

## Start here

1. Work in `C:/GithubMaster` on `master`. This worktree's branch (`claude/githubmaster-refactor-932f78`) and
   the fork's (`claude/jolly-bouman-80ef8c`) are merged into it. Master is 43+ commits ahead of
   `origin/master` and **not pushed**: Max has not said yes to a push.
2. `python C:/GithubMaster/loadout/presets/presetGHM.py show lean-long`: the whole way of working in one
   screen, with every lever, the reason for each one not proven by a bench row (`judged`), and an
   ok/MISSING/BY HAND check of this PC.
3. `workshop/vaults/wayfinder/first-whole-preset/MAP.md`, then the open tickets (below).
4. The fork session [Githubmaster # refactor (fork)] (`local_04501823-66aa-4164-a8cb-a3c7e55dc701`) may still have bench
   runs going (cache-TTL, resume repeats). When it commits again, merge `claude/jolly-bouman-80ef8c` into
   master again; merged up to 081a987.

## Max's words this day, verbatim

- "longer and cheaper is for sure the first build I want to make with you. Its the one I will use the most."
  On stackables inside a preset: "allowed unless it changes what the preset fixes."
- What counts toward the saving: "factor you opinion and judgment as a factor whether it can be proven or not."
- Plugins: "Ruflo can defiantly be turned off as a plugin, are we sure there is not great savings to be had by
  keeping ×5, expo, vercel and frontend-design turned on in user settings? Make sure there truly is not before
  turning ×5, expo, vercel and frontend-design off"
- Connectors and helpers: "They must be Automatically or semi Automatically installed for instant use."
- "A preset is whole. Its more complete then even you give it credit for."
- Start context: "Anything that earns their tokens on any bench or judgment you can think of that would be
  productive as well as mostly just things that earn their tokens on the bench."
- "BUILD EVERYTHING and if you can't in one turn setup the next turn after to continue the work until literally
  everything conceptually-fundamentally is utterly and completly built"
- "I want all things/variables like settings to live in one place for ease of access and improved
  organization. That one place is githubmaster."
- "We need the instructions on how to activate any token saving measure that does not automatically get saved
  between sessions."
- "I literally pick a model and permission mode everytime I use a claude session." Never remind Max of either.
- "you need to merge the branch so everything from this sessions AND literally everything useful in the sessions
  the handoffs come from is available to githubmaster as a preset or as anything else. I Just would hate for all
  our work to get forgotten carelessly."
- Standing: "Never report a value you can't prove; emit a status instead." "Don't trust the AI about itself."
  "stop making up instructions of mine" "Do not over engineer or slop up our githubmaster folder whatever you do."

## What exists now, and where

| thing | where | what it does |
|---|---|---|
| lean-long | `loadout/presets/lean-long.json` | 12 pieces, 10 limits, 4 settings, 7 judged levers, 4 outside needs. The preset for long, context-heavy work |
| lean-deep | `loadout/presets/lean-deep.json` | lean-long plus reads.outline, reads.fence, memory.recipes; kept only if its arms beat lean-long |
| presetGHM.py | `loadout/presets/` | `apply` installs pieces as programs, sets `env` and `settings` in `.claude/settings.local.json` (a value Max set by hand is kept), prints `judged` and `outside`; `without=` for leave-one-out arms |
| readyGHM.py | `loadout/` | finds the programs pieces run (git, uv, graphify, rtk, claude, obsidian); `apply ... --install-tools` installs them; one table in `loadout/README.md` |
| packet.state | `loadout/kits/packet/` | the state packet: written by code at every Stop, given back after /clear or compaction. Replaced this session's compact.base+packet (both wrote the same file) |
| tools.lean, deny.tools | `loadout/kits/tools/`, `loadout/kits/deny/` | two tool cuts, both kept as stackables; lean-long uses tools.lean, solo-recall deny.tools |
| trim.pointer | `loadout/kits/trim/` | long Bash and PowerShell output to a file; byte budget from OpenAI Codex; a failing pytest cut to its evidence; last test run recorded |
| the bench | `workshop/bench/benchGHM.py` | `--exam --arm`, `--rent`, `--startload`, `--ttl`, `--unused`, `--map`; every run keeps its transcript |
| how to repeat it | `workshop/vaults/wayfinder/first-whole-preset/REPEAT.md` | what a handoff does not carry, and the two commands that do |

## Proven, with the command or file behind it

| result | source |
|---|---|
| Long task, 5 runs an arm, all right: bare median $0.399, lean-long $0.213. After the fractal fix every lean-long run ($0.16-0.26) cost less than every bare run ($0.36-0.47) | ticket 15 |
| tools.lean carries most of that: without it lean-long's median is $0.365 | ticket 15 |
| Resume after /clear, 5 runs: lean-long 36% under bare; with the packet, session 2 cost $0.14-0.16 five times of five, without it $0.16-0.35 | ticket 15 |
| On Max's real sessions the 1-hour prompt cache is 26% cheaper than 5 minutes; for runs with no person, 5 minutes is cheaper (lean-long $0.160 vs $0.213) | ticket 15, `benchGHM.py --ttl 400` |
| Start context: denying unused tools took a throwaway repo from 32,136 to 15,153 input tokens | ticket 08 |
| Graphify's and context7's MCP servers were called 0 times in 1,680 transcripts; graphify is used by its command line | ticket 15 |
| `presetGHM.py apply lean-long` on an empty git repo installs all 12 pieces; `PRESETS OK (6 presets)` | run 2026-11-23 |
| `--rent` verdicts: none yet. Every piece's ranges still overlap | `benchGHM.py --rent` |

## Open, in the order that gets the most done

1. A bench task that reads the way Max's sessions read (real sessions: unchanged re-reads are 7% of Read bytes,
   whole reads over 400 lines 17.7%); the read savers cannot be judged until it exists (ticket 15).
2. Ticket 14: tasks 1-4 again with tools on and the census settings; decode solo-recall's task-4 failure from
   its kept transcript.
3. Ticket 13: build the first language stackables (recall.focus, compact.indra) and bench them as lean-long arms.
4. Ticket 12: grill Max on start context, item by item, with ticket 15's never-called list in hand
   (61 of 98 skills, 8 of 8 MCP servers, 3 of 12 agents never called).
5. Tickets 09 and 10: the plugin audit's agent never finished; plugins and connectors stay as they are until
   each is proven either way.
6. Ticket 07, the preset spec, once 12, 13 and 14 are closed.

## Waiting on Max

- Push `master` to GitHub (asked; not answered).
- Four inert hook files in `C:\GithubMaster\.git\hooks\` (post-checkout, post-commit, post-merge, post-rewrite).
- "Close the two git commit bypasses in the draft and retest?" (asked in an earlier session; not answered).
- The claude.ai connectors (Notion, Asana, Atlassian, HubSpot, Carta) need Max's sign-in; none is proven to
  save usage, and the never-called count says they cost a little at every start.

## Changed outside the repo, on this PC

- `~/.claude/settings.json`: the five ruflo plugins off; trailofbits x8, expo, vercel and frontend-design back
  on after Max's Q2; 17 built-in skillOverrides restored.
- `~/.claude/skills/skill-maestro/listing_core.txt`: the core is skill-maestro and librarian. listing.py now
  keeps a strict entry for a skill that is not on disk.
- `C:/brain/skill-library`: 97 skills copied from the plugins that were switched off; those whose plugins are
  back on are now twins of the plugin's own.
- Backups of the old user settings and listing core: `C:/Users/Max/.claude/backups/2026-11-23-session-b0fd42c5/`.

## Traps already met

- A heredoc holding a backslash is refused by the escape-proof hook: write the script with Write, then run it.
- general-purpose agents are denied by Max's permissions: use lean-worker, lean-finder, Explore or claude-code-guide.
- `/mattpocock-skills:handoff` is user-only: Claude cannot start it.
- A `git commit` chained after other commands has come back "Tool permission request aborted" three times; the
  same commit alone went through. The gate takes 2 to 5 minutes.
- `.claude/settings.local.json` is left out by git: apply the preset again after a clone.
- Before fast-forwarding master, the main checkout must hold no uncommitted copy of a file the branch adds.
- Ticket numbers collided once (two 09s, two 10s; the fork's became 15 and 16): take the next free number.
- One-run differences on the bench are variance: the same arm has cost $0.211 and $0.545. Decide on 5 runs.
