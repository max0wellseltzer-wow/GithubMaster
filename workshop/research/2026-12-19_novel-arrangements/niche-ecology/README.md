# niche-ecology: GHM's pieces as species, hook events as niches

## The bet (written before the first run)

SessionStart would be the most crowded niche, with PreToolUse:Bash second. PermissionRequest and Notification would
be empty. deny.base, graphify and memory would be the keystones. Most "invasives" would be recent SessionStart pieces,
and the SessionStart pond would still be filling up fast.

## What exists already (not rebuilt)

- Idea card 366 `niche.overlap` (workshop/vaults/wayfinder/first-whole-preset/cards/wave-37.md) is not built. It would run
  each hook and compare the words it prints. This arrangement compares where hooks are registered instead, so it
  needs no hook runs.
- `checks/dupes/dupes.hooks` finds exact twins: the same command on the same event and matcher. Guilds here are the
  wider case: different pieces that sit in exactly the same niches.
- `kits/limit/cache/cache.hookbytes` writes the start-text ledger. The script reads it through that piece's own
  `ledger_path()`, which gives the bytes each species adds at start.
- workshop/research/2026-12-17_start-layers measures start tokens per preset. This report breaks the same pain down
  by event and by piece.
- The live workspace runs through `.claude/hooks/switchboard.py` (`.claude/switchboard.json`). The script reads that
  file's slots to find which niches each piece really uses.

## The arrangement

- **Species:** one installer folder (`loadout/{kits,checks,guards}/**/install.py`, 438 of them).
- **Niche:** one hook event plus one matcher token, e.g. `PreToolUse:Bash`. A hook with no matcher is
  `PreToolUse:*`. Git hooks count too, e.g. `git:pre-commit`.
- **How niches are read:** from the install.py text with selftests cut out, plus any `*install*` family helper it
  imports. The script looks at `settings_merge.kit` dicts, `merge()` hook dicts, `start_hook()` and `git_hook()`.
- **What it computes:**
  - overlap between species (Pianka and Jaccard)
  - guilds: species with identical niche sets
  - crowded niches and empty niches
  - weekly growth of each niche
  - keystones: the species named in the most `loadout/stacks/*.txt`
  - invasives: born in the newest quarter of git history, into niches that already held 3 or more species (one of
    them 10 or more), opening no new niche
  - pioneers: the first species into a niche
  - a food web of who installs whom (`find_piece` edges)
  - each species' **fundamental niche** (what install.py declares) against its **realized niche** (where this
    workspace's switchboard, settings and startpack actually run it)

## Run

    python niche_ecology.py [repo]      # defaults to the repo it sits in; 0.4 s

It writes `REPORT.md` (the food-web report) and `ponds.html` (each niche is a pond and each species a chip inside it;
colour shows git birth, size shows how many stacks use it). `run.txt` is the printed summary from the last run. It
reads the repo and `~/.githubmaster/startbytes.tsv`, and writes only into this folder.

## What it found (numbers the script printed)

- **Coverage:** 263 of 438 species live in a hook niche. Together they occupy 40 niches. 175 species have no hook
  (settings-only or script-only).
- **Species per event:** SessionStart 89, PostToolUse 64, Stop 58, UserPromptSubmit 58, PreToolUse 54, PreCompact 18.
- **Crowded fine niches:** after those events, the busiest are PostToolUse:Bash 37, PreToolUse:Bash 22 and
  PreToolUse:Write 18.
- **Empty event niches:** PermissionRequest, Notification, PostCompact, StopFailure, InstructionsLoaded, ConfigChange,
  WorktreeCreate, WorktreeRemove, TeammateIdle and TaskCompleted. The events after the first two come from my memory
  of the hook docs and were not checked here.
- **Empty tool niches:**
  - No species names WebSearch, Agent, TodoWrite or Skill under PreToolUse, or WebFetch under PostToolUse.
  - 4 route.* pieces match `Task` and no piece matches `Agent`.
- **Overlap and guilds:**
  - 8270 of 34453 species pairs share a niche, and 1824 pairs have identical niche sets.
  - The largest guilds are SessionStart-only (37 species), Stop-only (34) and UserPromptSubmit-only (26).
  - Among species with 2 or more niches, 19 of the 20 closest pairs shown overlap fully (Pianka 1.00), for example
    guard.grades = dry.switch (5 niches) and trim.novel = trim.same (4 niches).
- **SessionStart growth by week:** 48, then +11, +27, +3. The week of 12-14 added 3, and Stop and UserPromptSubmit
  slowed the same way.
- **Keystones (of 44 stacks):** deny.base in 6, herdr.verbs in 5, then plugins.lean, trim.pointer, cache.keep and
  packet.state in 4 each. Of those six, only packet.state has a SessionStart hook.
- **Invasives and pioneers:**
  - 79 of 109 young hooked species opened no new niche, and 42 of those 79 are in a stack.
  - The newest invasives are start.layers and cache.startpack (each landed in a SessionStart pond that already held
    86) and keel.os (8 niches, all already held).
  - 15 pioneers founded a niche after the first day. They are mostly Glob/Grep, Task, mcp__ and git hooks.
- **Seed bank:** 78 species are in no stack and no preset. 40 of them have hooks.
- **Food web:** 35 install edges. index.chunk and recall.pack are each pulled in by 3 other pieces.
- **This workspace:** 38 hooked species run here. gate.base and recall.ledger each run in one niche fewer than they
  declare, and compact.rejected runs on Stop although its install.py does not say so.
- **Start bytes (ledger):** fractal.base 1248, memory.base 1168, graphify.base+map 919. Only 4 species could be mapped.

## Three things it suggests Max change

1. **Make SessionStart cost rent, by guild.** *(surprised me)*
   - 37 pieces live only in SessionStart, and two of the newest ones are the start-load fixers themselves
     (cache.startpack, start.layers). Even the cures for crowding arrive as more SessionStart species.
   - Competitive exclusion says a guild that size keeps very few winners. A piece that joins the SessionStart-only
     guild should name the member it replaces, or move to a quieter niche: UserPromptSubmit on demand, or PreCompact.
   - The growth curve (+27, then +3) suggests the pond is already near its limit.
2. **Check the Task/Agent split and colonize the empty tool niches.** *(surprised me)*
   - Every subagent-routing piece matches `Task` and none matches `Agent`, the name this session's tool list uses.
     If the matcher no longer fires on `Agent`, all 4 route.* pieces are dormant. This was not tested here.
   - WebSearch, Skill and TodoWrite have no PreToolUse species at all. These are cheap places for a budget piece to
     live without adding start bytes.
3. **Merge full-overlap pairs and cull the seed bank.**
   - guard.grades/dry.switch, trim.novel/trim.same and docs.commands/coupling.git/tests.autotest/tests.syntax share
     every niche. Each set is a candidate for one dispatcher piece with options, which is what the switchboard
     already does at run time.
   - The 40 hooked species in no stack and no preset are latent crowding. Each one installed adds to a niche that is
     already full.
   - Not a surprise: this is roughly what I bet.

Also surprising, and against the bet: the keystones are not start-text pieces. 5 of the 6 most-stacked species add
nothing at SessionStart, so the start load comes from the long tail, not from the core.

## Limits

- Niches come from regex over install.py, not from running it. 17 or more installers that mention an event in prose
  but wire it in other ways may be missed, and 6 species' niches come only from a loose event list.
- Git births start at 2026-11-27, the first install.py in history. 102 species are dated to that day, and 104 renames
  were followed back to their old paths.
- The presets count includes archive and experiment presets (235 files), which is why the keystone ranking uses
  stacks.
