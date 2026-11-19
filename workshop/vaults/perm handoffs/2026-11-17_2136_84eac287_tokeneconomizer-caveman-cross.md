# 2026-11-17 GithubMaster: tokeneconomizer x caveman cross (mission 2), and what it found on the way

Read `C:\GithubMaster\README.md` first, then the mission file named below. Nothing was installed or wired
and no settings file was changed by the session. It ran in the worktree
`C:\GithubMaster\.claude\worktrees\graphify-meaning-storage-design-df8efc` (branch
`claude/graphify-meaning-storage-design-df8efc`).

**Closed on 2026-11-18.** Max: "decide all these things for me address those 3 decisions for me completely
and utterly". The ten questions, the pull request and the scratch copy are all settled; the section
"Closed, 2026-11-18" at the end says how. Lines below that it overtakes are marked.

The same note, without this folder's paths, is at
`C:\brain\brain\handoffs\2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross.md`.

## Where the work is

In the folder beside this note, `2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/` (51 files):

- `CROSS_BENCH_MISSION_2_DRAFT.md`: the deliverable, second version. Section 1 the result, 4 the children,
  5 what Max should know, 6 twelve errata, 8 ten questions, 9 how session `a8846eb3` closed them on
  2026-11-18. Sent to Max.
- `MISSION_STATE.md`: the running log, every result with who checked it.
- `FACTS.md`, `SHORTLIST.md`, `READINGS.md`: the digest given to agents, the merged children, six papers read.
- `H01..H12`, `S01..S16`, `O01`, `O02` (reading the tools), `X1..X6` (crosses), `K1`, `K2` (kill attempts),
  `D1..D3` (designs), `REF` (hostile referee), `NUM`, `RB` (audits), `GATE1.txt`, `BRIEFS.md`, `W2.md`.

Not kept: 28 small scripts the agents left behind. The reports quote the code that matters.

## True now

- **The cross produced no third plugin.** 162 pairs crossed; six candidate children; after two kill
  attempts and a referee, what stands is one existing setting (`toolprune_protect`), one measurement owed
  (terse modes against the Concise style), one on-command report as the only new code worth writing first,
  and two unmeasured costs (tokeneconomizer's hook on every tool call; the tool list itself).
- **Tokeneconomizer's tool prune is live and wrote 724 deny entries** into `.claude/settings.local.json`
  files: `C:\Autotrade` 295, `C:\Users\Max` 199, `C:\Autotrade.3` 115, `C:\GithubMaster` 101, one worktree
  14. Five GithubMaster worktrees hold copies it has no record of. GithubMaster's 101 include tools the
  desktop app tells the model to use: `start_session`, `show_pane`, the PR tools, `SendMessage`, all of
  claude-in-chrome, terminal, scheduled tasks. Sessions there simply do not have them.
- **Its engine is not in the plugin cache.** It runs from
  `C:\SLOPGITREPOS_andOtherpeoplesFormats\TokenEconomizer-main\TokenEconomizer-main`.
- **Caveman's mode is off by default here** (`CAVEMAN_DEFAULT_MODE=off` in user settings) and no
  GithubMaster session ever had a mode on. Megacave is hidden until called.
- **Max's rule, found in code** (`loadout/kits/plugins/plugins.lean/install.py:10-12`): a plugin stays on
  unless it gets in the way of a GithubMaster piece, and its token cost is never by itself a reason to
  switch it off.
- **Prior work exists and was read:** `C:\SLOPprotocols\FromGithubMaster\hooklab\` (L1-L8, nothing wired).
- **Deleted on Max's word** ("Yes, delete them"): 23 `te-spawn-*.json` files under
  `C:\Users\Max\.tokeneconomizer\repos\*\claude\`, each holding his full environment. Checked again on
  2026-11-17 at 21:40: none had reappeared.

## Not closed (as of 2026-11-17; the first two were closed the next day, see the end)

- **The environment-file leak is still open.** Every background job tokeneconomizer starts on Windows can
  write such a file, including its pass at each session end. No setting stops it. Look before assuming
  there are none.
- **Hook seconds are unmeasured.** A figure of 4,772 s for tokeneconomizer's hook was reported to Max and
  then withdrawn: `durationMs` in transcripts is not the hook's own run time and the records are partial.
- Most findings rest on one agent's reading. Only lines tagged `[me]` in the mission file were re-checked.
  The second version of the file was not re-audited.

## Max's words this session

"your cross pollinating the redundant tokeneconomizer and caveman to produce something leaner and more
efficient at its job then both."

"read the damn token-optimizer tool goofy, that is literally the job I gave you."

"You have to run agents in batches or it will just be a mess."

"lets get mega caveman in their as well and any other protocol you think would be wise to use as a cross
pollination subject"

"actually check for permanent folders already meant for handoffs and then yea make one called perm handoffs
on your own in githubmaster"

## Open, waiting on Max (as of 2026-11-17; the first two and the last were closed, see the end)

- The ten questions in section 8 of the mission file. Nine carry a recommended answer. Question 4 has
  none: is the TokenEconomizer source his to change, or someone else's to report to?
- Asked twice in chat and not answered: did he mean tokeneconomizer to deny the app's session, PR and
  Chrome tools in GithubMaster?
- Earlier in the session, seven proposed design goals for "storing meaning" and a first round of seven
  grill questions were put to him. He moved on to the optimizers without answering them. Nothing was
  written down for them outside the chat.
- A worktree session cannot create a file anywhere in GithubMaster. The app refuses a write into the base
  checkout, and the layout guard refuses every new file inside the worktree: the copy that runs is the
  base checkout's, which names the file from `C:\GithubMaster`. Having `6431e5c` on the branch did not
  change that (tried after a fast-forward to `4c9faad`). So this folder was staged in the session
  scratchpad, and Max copied it in and committed it himself on master (`74441a7`).
- The `general-purpose` agent type is denied in his user settings; `lean-worker` was used for all 47 agent
  runs (13 haiku, 20 sonnet, 14 opus).
- GithubMaster's doctor reported at session start, not this session's doing and untouched:
  `guards/rebuild/rebuild.notice` and `starts/prototype/prototype.base` on disk and not in `PIECES.md`;
  `gate-sent-back.json` and `notice-ledger.jsonl` untracked at the root.
- This folder is on master (`74441a7`). The note in `C:\brain\brain\handoffs` is committed there
  (`f886353`). The same files, with the agents' scripts and newer work by other sessions, are in
  `C:\SLOPprotocols\FromGithubMaster\mission2\`, in pull request 1 of `SLOPprotocols`, open; that checkout
  is on the branch `claude/cross-bench-missions-and-hooklab` until it is merged.

## Closed, 2026-11-18

Max handed three decisions to the session: "decide all these things for me address those 3 decisions for
me completely and utterly".

1. **The ten questions: closed, nothing more changes.** Session `a8846eb3` had already closed all ten with
   Max the same day (section 9.3 of the mission file; its evidence is in
   `C:\SLOPprotocols\FromGithubMaster\mission2\closing\` and `leak\`, and was not re-run here). Max
   answered 1, 2, 4 and 10 in words; 3, 5, 6, 7, 8 and 9 took the recommended answer, none of which
   changes anything on the PC. This session's decision is to keep every one of them as closed:
   - 1, 2: the 738 deny entries were given back and one global protect list was set.
   - 3: the loop judge stays as it is.
   - 4: the source is `microsoft/TokenEconomizer`. The leak is fixed in the local copy and reported to
     Microsoft as VULN-269242. A fresh download undoes the local fix; `leak\winspawn.patch` puts it back.
   - 5: nothing is built. 6: no style changes; a terse mode could save 0.7% of cost at most.
   - 7: the listing budget stays at 0.03. 8: the hook was timed (1.6 to 2.3 s median per event on a busy
     PC) and nothing was changed. 9: megacave stays a mode called by hand.
   - 10: this folder, and `C:\SLOPprotocols\FromGithubMaster\mission2\`.
   The mission file here was brought up to the version that holds section 9.
2. **Pull request 1 of `SLOPprotocols`: merged** with a merge commit, `62c182c`, so `601f080` keeps its
   name. The checkout is back on `main`, the merged branch is deleted there and on GitHub. Another
   session's uncommitted edit to `FromGithubMaster\OPEN_SUBJECTS.md` was carried over untouched.
3. **The scratch copy: deleted**, after every file in it was matched by content to a committed copy. Nine
   probe scripts of agents K1 and H03 existed nowhere else; they were added first, as
   `C:\SLOPprotocols\FromGithubMaster\mission2\k1\` and `h03\` (`36dee7b`, pushed). So the line above,
   "Not kept: 28 small scripts", is overtaken: the scripts are all in `mission2\`.

Still Max's, and not decided for him: the seven design goals for "storing meaning" and their seven
questions from the start of the session; adding the three files in `leak\attach\` to the Microsoft report,
whose attachments tab was empty when checked.
