I found one small thing to fix, and the claims I could check still match the repo. I couldn't do the tag check or the repeated-text check, because my tools can't list the notes folder, so I never saw the other notes in it.

## Links
- The note has no `[[wikilinks]]` and no markdown links (`workshop/vaults/demo/notes/pick-a-database.md:1-12`).
- It does point to a dashboard in the text: `dash/Waiting on Max` (`:12`). There is no `dash/Waiting on Max.md`, but `workshop/vaults/demo/dash/Waiting on Max.base` exists. So the target is there, but the note names it without its `.base` extension, so the path is ambiguous. The diff below adds the extension.

## Tags
- The note has no `tags:` field in its frontmatter (`:1-9`).
- **NOT CHECKED:** whether the other notes in `notes/` use tags. Reading the folder failed with `EISDIR`, so I couldn't see its other files. If they do use tags, this note should get matching ones.

## Repeated text
- **NOT CHECKED:** for the same reason, I couldn't compare this note against the others in the folder.

## Claims checked against the repo
- **"moves from 'Open questions' to 'Answered'":** correct. The dashboard has an `Open questions` view filtered on `!answer` (`dash/Waiting on Max.base:6-9`) and an `Answered` view filtered on `answer` (`:16-19`).
- **"Fill in `answer:` above":** correct. The frontmatter has an empty `answer:` (`pick-a-database.md:7`).
- **"Max to choose":** correct. The note has `waiting_on: max` (`:5`), and the dashboard filters on `waiting_on == "max"` (`Waiting on Max.base:3`).
- The note's `question` and `date` fields are the ones the `Open questions` view shows (`:12-13`).
- **NOT CHECKED:** whether anything reads `stale_after` (`:8`). The dashboard doesn't use it.
- **NOT CHECKED:** whether "the demo app" in `question:` (`:6`) exists in the repo.

## Fix

```diff
--- a/workshop/vaults/demo/notes/pick-a-database.md
+++ b/workshop/vaults/demo/notes/pick-a-database.md
@@ -9,4 +9,4 @@
 ---
 # Pick a database
 
-A session needs Max to choose. Fill in `answer:` above, and this note moves from "Open questions" to "Answered" in the dashboard `dash/Waiting on Max`.
+A session needs Max to choose. Fill in `answer:` above, and this note moves from "Open questions" to "Answered" in the dashboard `dash/Waiting on Max.base`.
```
