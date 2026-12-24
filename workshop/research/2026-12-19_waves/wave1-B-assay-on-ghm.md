# Wave 1-B: assay run on GithubMaster (2026-12-19)

First time assay was run on GHM, at GHM HEAD `f69c705e`. Nothing was committed and assay's code was not edited.
The results are in `/home/user/assay/results/githubmaster/` (ASSAY.md, laws.json, breaks.tsv, events.tsv, ...).

## Commands
```
python -I -B /home/user/assay/assay/assay.py run   --repo /home/user/GithubMaster --out /home/user/assay/results/githubmaster
python -I -B /home/user/assay/assay/assay.py check --repo /home/user/GithubMaster --out /home/user/assay/results/githubmaster --brief
python -I -B /home/user/assay/assay/assay.py check --repo /home/user/GithubMaster --out /home/user/assay/results/githubmaster --all --brief
```
The run used default options and took 29 s wall time (37 s user), with no limit on history or files. Nothing failed.

## The main limit: assay reads first-parent history, and GHM is mostly merges
- GHM has 2,394 commits, but only **387 are first-parent**, because nearly every change lands as a PR merge.
  Assay therefore sees one version per merge, not the commits inside each PR.
- Of 11,110 files at HEAD, **10,536 have fewer than 4 first-parent versions** (MIN_VERSIONS), so assay has no
  laws for them. Another 211 are file kinds assay asks nothing about. Native laws cover **363 files**.
- The probe engine ran 22 daily snapshots (2026-11-27..12-18). It took 1,056 replayable commands out of 2,272
  cited in GHM's notes and skills, and bred 1,004 candidate laws for the 255 most-edited files.

## Native laws (laws.json `native`)
There are 1,788 laws on 363 files, and all of them held for 3 or more versions (LAW_AT).

| law | files |
|---|---|
| no_byte_order_mark / utf8 / no_conflict_markers | 363 each |
| keeps_its_lines (never lost half its lines at once) | 338 |
| parses | 296 |
| keeps_its_headings | 42 |
| keeps_its_keys | 23 |

Strongest laws, counted in versions held:
- `parses` workshop/bench/benchGHM.py 81
- `keeps_its_lines` benchGHM.py 80
- `keeps_its_lines` README.md 72
- `parses` loadout/doctorGHM.py 37
- `parses` workshop/bench/checkupGHM.py 35
- `parses` loadout/presets/presetGHM.py 34
- `keeps_its_lines` .claude/settings.json 34
- `keeps_its_headings` workshop/bench/STACKS.md 33, README.md 33, workshop/bench/PROOF.md 30
- `keeps_its_keys` .claude/settings.json 29
- `parses` loadout/ghmGHM.py 27, loadout/guards/layout/guard.py 25, loadout/settings_merge.py 23, loadout/kits/hookkit.py 22

## Breaks
There are 4 native breaks in breaks.tsv. ASSAY.md reports 3, because it does not count the one that came after a
law had held only 2 versions.
- `.claude/settings.json` stopped parsing twice: `86464fef` (2026-11-27, fixed 0.3 h later) and `0a5cca05`
  (2026-12-16, "Update permissions in settings.json", fixed 0.1 h later by `955e95c9`). Both were hand edits made
  in the web UI, and both were fixed quickly. This is the clearest guard case.
- `README.md` lost 7 of 19 headings in `99718645` (#230, a deliberate restructure). The removal was never undone.
- `CLAUDE.md` lost 4 of 5 headings in `963db27d` (#403). The "Deck" block was removed. This is probably on purpose,
  but nobody confirmed it.
- **Nothing is wrong at HEAD now.**

The bred laws gave 40 pinned moves (events.tsv). Most of them are increases in the `no-duplicate-lines` count on
the hook scripts. 24 ratchets and 10 slips were reported. Out-of-sample test: of the bred laws mined on the first
half of the snapshots, 615 of 673 (91%) still held in the second half.

## Do breaks cluster on the GHM pain files? No for stale copies, slightly for start-load
I did not reproduce the coordinator's counts (185 / 127 / 49). On this checkout, subject lines give stale 20,
windows 92, and start-load 4. Full commit messages with broader regexes give 210 / 236 / 146.

I built the file sets from the full messages:
- stale: `stale|drift|twin|copies|out of sync|mirror`
- win: `windows|crlf|powershell|backslash`
- start: `start.?load|startload|load at start|session.?start`

Then I compared those sets with the 38 files that had a bred-law break:

| pain set | files touched | share of assay's 363 mined files in set | share of the 38 break files in set |
|---|---|---|---|
| stale copies | 1,291 | 0.77 | 0.76 (no enrichment) |
| Windows | 448 | 0.47 | 0.53 (slight) |
| start-load | 223 | 0.24 | 0.37 (some, but n=38) |

Of the 4 native breaks, 3 are on files in the stale set (README.md, CLAUDE.md, settings.json). Those files are in
nearly every set, though, so this does not show a link.

**Why assay cannot see stale copies:** every law is about one file at a time. No law says "file A stays
byte-identical to file B". REJECTED does not list such a law either, so it was never tried.

I measured that law by hand over the 387 first-parent commits for the 17 twin groups that assay mined. A twin
group is a hook in `.claude/hooks` or `.claude/bin` plus its `loadout/kits/...` source.
- At HEAD, all 17 groups are byte-identical.
- 11 groups were identical at every first-parent commit where both copies existed.
- 6 groups drifted at some first-parent commit:

  | copy | first-parent commits where the copies differed |
  |---|---|
  | leanp.py | 28 |
  | fractal.py | 14 |
  | memory_cloud.py | 14 |
  | compact_keep.py | 1 |
  | subagent_start.py | 1 |
  | trim_pointer.py | 1 |

  That is 59 commit-group pairs in total. The `differ` value in the table is the number of first-parent commits
  where the copies were not equal.
- Merge `b4dc0d87` (#251 "harmonize", 2026-12-05) was the last drift point for 4 of these groups. The last drift
  for leanp.py was `578cf924` (#216); for fractal.py it was `e814d8e3` (#221).

So drift between twins was real and lasted many commits, and assay's own report never flags it. The only trace in
ASSAY.md is in the "Same behaviour / moved together" families: for example save_ladder.py is paired with its
loadout copy, and memory_cloud.py with coronerGHM.py. That section says the files moved together. It does not say
when they parted.

Windows: assay has no law about line endings or path separators, so it is blind to that class of problem too.

## check --brief at HEAD
- `ASSAY 856 laws mined at f69c705e (2026-12-19); 2 files changed since; 0 laws name them; none broken` (exit 0).
- With `--all`: 856 laws were run and **none broke** (exit 0).
- The 2 changed files were `.claude/switchboard.json` (modified) and this untracked folder.

## The 5 laws most worth guarding
1. `.claude/settings.json` **parses**: it held 34 versions and broke twice, and both breaks were hand edits that
   took the session harness down. It also **keeps_its_keys** (29 versions).
2. **Twin equality** (not an assay law; it needs a new law or a GHM check): each `.claude/hooks/X` and
   `.claude/bin/X` must be byte-equal to its `loadout/kits/.../X`. It holds at HEAD for all 17 groups, and 59
   drift-commits are in the history.
3. `workshop/bench/benchGHM.py` **parses** and **keeps_its_lines** (81 / 80 versions). This is the bench and the
   most-edited file.
4. `README.md`, `CONTRACT.md` and `workshop/maps/DEEPER.md` **keeps_its_headings** (33 / 16 / 16 versions).
   Sessions navigate by these headings. This would be a notice only, since assay ships this law in NOTICE mode.
5. `loadout/doctorGHM.py`, `loadout/presets/presetGHM.py` and `loadout/ghmGHM.py` **parses** (37 / 34 / 27). They
   are the core entry points.

## Open
- Assay would need a cross-file "copy stays equal" law to predict GHM's biggest pain. That is a design choice for
  assay's owner. It touches the shape of `laws.json`, which counts as an interface.
- To give assay a view of GHM's per-PR commits, the first-parent decision would have to change. It is listed as
  expensive to reverse.
