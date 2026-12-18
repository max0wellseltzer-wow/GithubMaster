<!-- ghm room notes-lint: SKILL_DIR below means this folder, rooms/notes-lint/ inside the ghm skill -->

# Notes lint

Notes rot: paths move, numbers change, copies drift. The script finds the mechanical faults; you audit the rest by hand.

## Steps

1. Ask the user to upload the notes (.md or .txt files; 20 uploads per chat, 30MB each) or paste them.
2. Run the script on the folder of uploads. Put the files in their own empty folder first:
   `python3 -I scripts/notes_lint.py <notes_folder> [--today YYYY-MM-DD] [--stale-days 90]`
3. It prints fixed lines:
   - `MISSING  <name>  (<note>:<line>)`: a cited path that is not among the uploads (it may exist outside the upload; say which).
   - `TWO-NUMBERS  <key>  <a> vs <b>  (<note>:<line>, <note>:<line>)`: the same `key: number` with different numbers.
   - `DUPLICATE  <note> ~ <note>  <jaccard>`: pairs sharing 0.6 or more of their 5-word shingles.
   - `STALE <note> (<date>)` / `UNVERIFIED <note>`: dated older than the limit, or no date at all.
   - `SWEEP: <n> stale, <n> unverified, of <n> notes` (or `SWEEP: none` when clean).
4. Claim audit by hand, per important claim: HOLDS (you can show it), WRONG (you can show it false), DUE (its date has passed), or cannot-tell-here (needs files or tools this chat lacks). Never mark HOLDS without a check; most claims are cannot-tell-here.
5. Also check: dates against today, stated counts against the actual list, notes the index misses, and words that recur in the user's prompts but are in no note.
6. Offer to archive notes nobody used; do not delete anything.

## Rules

- The script only reads. Report its lines as printed, then your fixes.
- Do not claim a path is gone just because it is not uploaded.

## Provenance check

For notes meant to last (findings, decisions), run `python3 -I scripts/provenance.py note.md [--today YYYY-MM-DD]`.
Each note needs a --- header with date, by, sources ([^key] each), verified, stale_after; each source must be cited in
the text, and a `type: finding` needs a "What would kill it" line. It warns on unverified and stale notes.
