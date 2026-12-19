I found nothing to fix in this note. The one claim it makes still matches the dashboard, and the note has no links or tags. I couldn't check the tag or repeated-text items, because I can't list the `notes/` folder to find the other notes.

**Broken links:** none. The note has no wikilinks or markdown links (`workshop/vaults/demo/notes/checked-how-to.md:1-10`). The only reference is the plain-text "`dash/Memory`" on line 10, which points to an existing file, `workshop/vaults/demo/dash/Memory.base`. The path `dash/Memory.md` does not exist.

**Tags compared with the rest of the folder:** the frontmatter has no `tags:` field (`checked-how-to.md:1-7`). NOT CHECKED: I can't list `notes/`, so I couldn't see which tags the other notes use. Two guessed names, `stale-how-to.md` and `unchecked-how-to.md`, do not exist.

**Text that repeats another note:** NOT CHECKED, for the same reason.

**Claims compared with the repo:** "the dashboard `dash/Memory` shows it under 'By type' only" (line 10) is still true:
- **"By type":** this view only requires a `type` property (`dash/Memory.base:1-3`, `5-8`). The note has `type: how-to` (line 2), so it appears here.
- **"Stale":** this view requires `date(stale_after) < today()` (`dash/Memory.base:17-21`). The note's `stale_after` is 2027-06-01 (line 6), which is after today (2026-11-30), so it's left out.
- **"Not verified":** this view requires `!verified` (`dash/Memory.base:27-30`). The note has `verified: 2026-11-28` (line 5), so it's left out.

The claim depends on the date. From 2027-06-01 the note will also appear under "Stale" and line 10 will be wrong. If you want to change anything, this optional edit records when the claim stops being true:

```diff
--- a/workshop/vaults/demo/notes/checked-how-to.md
+++ b/workshop/vaults/demo/notes/checked-how-to.md
@@ -7,4 +7,4 @@
 ---
 # Checked how-to
 
-Verified and not stale: the dashboard `dash/Memory` shows it under "By type" only.
+Verified and not stale: the dashboard `dash/Memory.base` shows it under "By type" only (until `stale_after` 2027-06-01, after which it also appears under "Stale").
```
