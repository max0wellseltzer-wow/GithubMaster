# tasks55, band FIND & REMEMBER: 11 tasks

Each entry: what, evidence (command and the key line), status. Paths are under `loadout/kits/`.

1. **recall.absent forgets an absence when the tree changes.** It kept both empty Grep and empty Glob, but forgot
   one only when the same search later found something, or after 30 days. A file made by a commit, a pull or an edit
   left the stale "found nothing" told at every start. Now, at SessionStart, a Glob is matched again against one walk
   of the tree, and a Grep is run against the files changed since it (300 at most). Rows keep `at` (epoch seconds).
   Red first: `python -B find/recall/recall.absent/absent.py --selftest` gave `a Glob whose file now exists was still
   told` and `a Grep whose text was since written was still told`. Green: `RECALL ABSENT OK`. Walk cost: 27,261
   files in 0.114 s. FIXED.

2. **Re-read refusal by content hash already exists: reads.hash.** It refuses a Read of the same part with the same
   sha256 and no compaction since. Gap found: it keyed on the path text, so `sub/../notes.md` was a new file. Now
   keyed on `os.path.realpath`. Red: `same file under another spelling allowed`. Green: `reads.hash OK`,
   install `READS HASH OK`. FIXED.

3. **Facts half-life: not added.** memory.base already lists notes newest first and flags `STALE` from an explicit
   `stale_after`. recall.halflife exists to fit the decay from use; on this repo it has too little data:
   `python -B find/recall/recall.halflife/halflife.py .claude/ledger` gave `144 notes used` and `too few uses` at 1,
   7 and 30 days. A guessed N would be the unmeasured rate memory.decay is already faulted for, and the repo's own
   `.claude/hooks/memory.py` is a byte copy of memory.base (outside this band). FOUND.

4. **entropy.zlib on graphify-out/graph.json.** No flag could reach it: the kit only scans `git ls-files`, and
   graph.json is git-ignored. Added `--file PATH` (repeatable, tracked or not). Red: `flagged() takes 1 positional
   argument but 2 were given`; green `ENTROPY ZLIB OK`.
   `python -S -B find/entropy/entropy.zlib/entropy_zlib.py . --file graphify-out/graph.json` gave
   `graphify-out/graph.json  32519 KB  (ratio 0.07, avg line 33299635, longest line 33299635)`. It is one 33 MB line
   that compresses 15x (2.1 MB): repeated keys and paths. A whole Read would be millions of tokens; use
   `graphify def/outline/query`, never Read. DONE.

5. **NCD as a near-twin measure, in recall.dupe.** On a code file with 9 names renamed, 5-word shingle Jaccard fell
   to 0.36 (missed at 0.6); NCD stayed 0.24, against 0.64 to 0.90 for unrelated files. On a note with one word
   renamed throughout: Jaccard 0.27, NCD 0.22; a note in the same style is 0.03 / 0.58. Added: a pair with Jaccard
   0.2 or more is also paired when NCD (zlib, both under 30 KB) is 0.35 or less. Red: `a copy with one word renamed
   was not paired`; green `recall.dupe OK`. On workshop/vaults: 0 pairs before, 18 after (15 s). All 18 are
   start-size session cards from one probe batch, 2 to 6 of 20 lines different. FIXED.

6. **Bloom (index.bloom): its false "seen" rate holds.** Filled to 6 filters (258,048 lines), then 2,000,000 new
   lines probed without adding: `false seen 9935/2000000 = 0.00497; theory 0.00492; RATE 0.005`. A 400k probe at
   first looked over RATE (0.00511); the 2M probe shows that was noise. No change. DONE.

7. **Zipf, and a fix in index.vocab.** The note vocabulary fits Zipf: exponent 1.07 (ranks 10-1000), top 100 words
   are 50.1% of tokens, 35% of words are used once. The sampling was the problem: the cap kept the first 2,000 of
   10,758 notes by name, so no workshop/ note was counted. Over the cap it now takes an even spread, first to last.
   Coverage of all-note tokens went from 65.2% (5,244 words) to 95.4% (61,849 words). Red: `the notes kept are not
   spread first to last: ['README.md', 'a/1.md']`; green `index.vocab OK`. FIXED.

8. **Spaced repetition (recall.leitner): notes could never move down.** It was wired only on PostToolUse. Claude
   Code reports a failed call as PostToolUseFailure (as recall.absent relies on), so the "down" branch never ran,
   and the next good call promoted the note. Now wired on both events, and a PostToolUseFailure counts as failed.
   Red: `a note whose next call failed (PostToolUseFailure) did not move down`; green `recall.leitner OK`. Install
   into a temp repo gave hooks `['PostToolUse', 'PostToolUseFailure']`. FIXED.

9. **The streak gene in recent.files.** Measured on this repo first (2,195 commits): a file in 2+ of the last 10
   commits is in the next commit 568/6,498 = 8.7% of the time; a file in 1 of them, 1,003/222,645 = 0.5% (19x).
   recent.files now adds one line at start: the files in 2+ of the last 10 commits, most first, 6 at most. Red:
   `a file in 3 of the last commits was not named hot`; green `RECENT FILES OK`, install `selftest ok`. Live:
   `[recent] in 2+ of the last 10 commits (likeliest to change next): .../matter.py (4), .../primordial.py (2)`.
   FIXED.

10. **Information scent: remember/README.md.** Its "Kits here" list named 16 of 22 kits. dawn, drift, handoff,
    sleep, spore and unsaved had no scent from the folder's front page. Added them; a check of backticked names
    against folders now gives `missing []` (find/README.md was already whole). FIXED.

11. **reads.hash state grew forever.** It kept every session's reads in one JSON, loaded on every Read and never
    pruned. Now it keeps the last 20 sessions, and the session reading now moves to last. Red: `33 sessions kept,
    not at most 20: the state grows forever`; green `reads.hash OK`. FIXED.

Gate: `python -B workshop/bench/verifyGHM.py` gave `VERIFY FAILED: gate, checkup`. The gate fault is
tasks55/wonders.py (island_check; another band). The checkup fault is the map: recall.leitner's install.py first line
changed, so `python workshop/bench/benchGHM.py --map` must be run to refresh workshop/maps/PIECES.md and the pieces
canvas. That is outside this band, so it was left to the coordinator. `surface` holds.
