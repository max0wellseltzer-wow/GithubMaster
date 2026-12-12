# Where every skill-maestro thing lives (2026-10-26, session b0f113f4)

Max asked (2026-10-26) to "be more organized in other ways too, with the future being fully considered". This is the
map a fresh session needs before touching the Maestro: one place per kind of thing, who may write it, and the order
a change travels. If a later session finds the map wrong, fix the map in the same commit as the thing that moved.

## The places

| what | where | written by | notes |
|---|---|---|---|
| live source of truth | `C:\Users\Max\.claude\skills\skill-maestro\` | the PC session holding the lane | not a git repo; edit here first; `maestro.py --selftest` must PASS before anything is copied |
| repo copy | `C:\Autotrade\.claude\skills\skill-maestro\` | copy from live | mirrors live byte for byte; what cloud sessions see |
| plugin pack (de-identified) | `C:\Autotrade\plugins\skill-maestro\` | copy code from live, edit CHANGELOG by line | data files (cards, tested rows) are scrubbed: never copy live data files over them; CHANGELOG lines are ADDED, never the live file copied over |
| public repo clone | scratchpad `pub_skill_maestro` (session-local), origin `github.com/max0wellseltzer-wow/skill-maestro` | copy from the plugin pack | PUBLIC, MIT; no pen needed; add files by name; two line-ending-only diffs (`skill-finder/core_triggers.json`, `cards/cards.jsonl`) are not staged |
| the ratings and runs (ledger, state) | `C:\Users\Max\.claude\skill-maestro-state\` | maestro.py only | `private` ON; `share` writes its bundle here since v20.0.13 |
| pack tiers and the builder | `C:\Autotrade\skills-extras\pack_tiers.json`, `pack_build.py` | sessions, committed | tiers today: see the file; `pack_build.py --suggest` names the next candidates from the ledger |
| history, research, drafts | `C:\Autotrade\skills-extras\skill-maestro-history\` | sessions, committed | the brainstorms, research notes A to D, the awesome-list draft, this map |
| the other public packs | `github.com/max0wellseltzer-wow/science-personas` (14 personas), `github.com/max0wellseltzer-wow/maestro-companions` (70 skills) | built by `pack_build.py --tier` into a scratch folder, then `gh repo create` or push | one public repo per pack; version in `.claude-plugin/plugin.json` and README line 1 |
| the cloud sessions' mailbox | GitHub issue #41 on Autotrade | every session after a landing | shas and one line of what changed |

## The order a change travels

1. Edit live. 2. `maestro.py --selftest` PASS. 3. Add one CHANGELOG line (version bump). 4. Copy the changed code
files to the repo copy, the plugin pack and the public clone; insert the CHANGELOG line in each; bump the version in
both `plugin.json` files and both README first lines. 5. Public clone: scan, commit by name, push. 6. Autotrade: pen,
add by name, scan, commit, push. 7. Note on #41. A change that skips a step leaves two copies disagreeing, which is
the one thing `doctor` cannot see.

## Things a future session should know

- Disk C: had 27 GB free on 2026-10-26 of about 297. harvest-fred's floor was lowered from 40 to 10 GB that day so it
  would run at all; the real fix is freeing space. Nothing Maestro-related should be downloaded in bulk until then.
- The companions pack (v0.2.0, 70 skills) has five scripts that import skill-finder or skill-health from the
  skill-maestro plugin (its README, "Needs a neighbour"); every other import is a sibling inside the pack.
  prompt-genealogy, dead-lane-check and transcript-miner were added on 2026-10-26 at Max's word by growing the tier in
  `pack_tiers.json` and rebuilding, not by copying by hand. Publishing any further skill works the same way.
- Scheduled task tv-forward-1h (folder `\Autotrade\`) was enabled on 2026-10-26 at Max's word; it runs hourly at
  :02 with StartWhenAvailable and a 50-minute limit.
- Open later items: awesome-list submission on or after 2026-11-08 (`AWESOME_LIST_DRAFT_2026-10-26.md`); the
  cross-library test on a quiet evening; the community eval once three bundles have arrived.
