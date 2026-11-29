# Skill Atlas

A one-page map of every skill in `C:\Autotrade\skill-library\`, by what it does: search, classes, map,
duplicates, retire queue, family tree, notes and an "Ask Claude" box. Live (private) at
https://claude.ai/artifact/B2C2oE3xDL2Km69ZVL5NsK. The plan it was built from:
`C:\Users\Max\.claude\plans\virtual-strolling-rain.md`.

## Files

- `build.py`: reads the library, classifies, finds duplicates and lineage, scans for anything private, writes
  `C:\Users\Max\.claude\skill-atlas-state\out\skill-atlas.html` and `state.json`. Flags: see its first lines.
- `tpl.html`, `style.css`, `core.js` (search, filters and prompts, no DOM), `app.js` (the page): inlined by build.py.
- `taxonomy.json` (families and classes), `synonyms.json`, `overrides.json` (class fixes, `hide_desc`, `scan_ok`),
  `notes.jsonl` (notes from git).
- `usage.py`: which skills were used, from transcripts (names and times only).
- `db_sync.py`: brings what was done on the page back into git (below).
- Tests: `python -B test_build.py`, `node test_atlas.mjs`.

## Build and publish

1. `python -B build.py` (about 3 minutes; `--quick` reuses the graph cache). It must end with `SCAN CLEAN`.
2. Publish the html to the same URL with capabilities `{db:{}, user:{}, sample:{}, downloads:true}`.
3. `python -B build.py --published`, so `pulse.ps1` shows the page is current.

`snapshot.ps1` runs `build.py --if-stale --quick` and prints an `ATLAS` line; `pulse.ps1` reads `state.json` only.

## Back to git (fixes, new classes and notes made on the page)

1. ArtifactData `list` on the collections `fixes`, `notes` and `classes`.
2. Save the JSON as `{"fixes": [...], "notes": [...], "classes": [...]}` in the scratchpad.
3. `python -B db_sync.py <file> --dry-run`, then without `--dry-run`. It adds, never deletes, and never writes user ids.
4. Rebuild and republish. Stars stay in the db.

Cloud sessions: add notes as JSON lines in `brain/atlas/notes.jsonl`:
`{"id": "s-<date>-<n>", "skill": "<name>", "text": "...", "by": "session", "at": "<ISO time>"}`.
