I could only check part of this note. It's short, and the one claim it makes is true. I couldn't list the other files in `notes/`, so the tag and repeated-text checks were not done.

## Broken links
- The note has no wikilinks or markdown links (`old-finding.md:1-10`).
- It mentions `` `dash/Memory` `` as inline code, not as a link (`old-finding.md:10`). There is no `dash/Memory.md`; when I tried to read it, the reply was "Did you mean Memory.base?". The real file is `workshop/vaults/demo/dash/Memory.base`. The name isn't wrong, since Obsidian refers to `.base` files without the extension, but writing the full path makes it clear which file is meant.

## Tags vs. folder siblings
- The note has no `tags:` field (`old-finding.md:1-7`).
- NOT CHECKED: whether other notes in the folder have tags. I can't list directories. Reading `notes/` failed with EISDIR, and the sibling names I guessed (`new-finding.md`, `fresh-finding.md`) don't exist.

## Text that repeats another note
- NOT CHECKED, because I couldn't find any sibling notes (see above).

## Claims vs. repo
- **"its `stale_after` date has passed, so … lists it under 'Stale'"** is true. The note has `stale_after: 2026-11-01` (`old-finding.md:5`). The "Stale" view keeps notes that have `stale_after` and where `date(stale_after) < today()` (`dash/Memory.base:17-21`). Today is 2026-11-30, so the note qualifies.
- **Not mentioned in the note:** `verified:` is empty (`old-finding.md:6`), and the "Not verified" view filters on `'!verified'` (`dash/Memory.base:27-30`). So the note probably shows up there as well. Whether Obsidian treats an empty value as false is NOT CHECKED.
- `status: done` (`old-finding.md:3`) sits awkwardly next to a stale date. It isn't wrong, but the note could be re-verified or retired.

## Fixes
```diff
--- a/workshop/vaults/demo/notes/old-finding.md
+++ b/workshop/vaults/demo/notes/old-finding.md
@@ -7,4 +7,5 @@
 ---
 # Old finding
 
-Its `stale_after` date has passed, so the dashboard `dash/Memory` lists it under "Stale".
+Its `stale_after` date (2026-11-01) has passed, so the dashboard `dash/Memory.base` lists it under "Stale".
+Its `verified` field is empty, so the same dashboard also lists it under "Not verified".
```

To finish the tag and repeated-text checks, I'd need a list of the files in `workshop/vaults/demo/notes/`.
