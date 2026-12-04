I found nothing in `how-to.md` that I can confirm is broken, so I have no required fixes. There is one optional change at the end, based on the only other note in the folder I could find.

The note is 8 lines long (`workshop/vaults/demo/templates/how-to.md:1-8`): frontmatter with `type: how-to`, `status: current` and `date: {{date}}`, a heading `# How to {{title}}`, and an empty numbered step `1. `.

## Findings

| Check | Result |
|---|---|
| Broken links | **None.** The note has no wikilinks or markdown links (`how-to.md:1-8`). |
| Tags that don't match the folder | **No `tags:` field**, and `decision.md` has none either (`decision.md:1-11`). The frontmatter fields do differ, though (see below). |
| Text that repeats another note | **None found.** The only shared lines are the template placeholders `date: {{date}}` (`how-to.md:4`, `decision.md:4`) and the `{{title}}` heading (`how-to.md:6`, `decision.md:12`). That is template boilerplate, not copied content. Notes outside the two I read: NOT CHECKED. |
| Claims that no longer match the repo | **None.** The note makes no claims about the repo. |

## How far I could check
I can't list directories (reading `templates/` returned `EISDIR`), so I tried likely file names in the folder:
- **Exist:** `decision.md`, which I read.
- **Don't exist:** `tutorial.md`, `reference.md`, `explanation.md`, `note.md`, `concept.md`, `source.md`, `fact.md`. The vault `README.md` files I tried don't exist either.
- **Other files in `templates/` and any vault schema or config:** NOT CHECKED. So "matches the other notes in its folder" rests on a single sibling.

## Frontmatter differs from `decision.md`
`decision.md` has provenance fields that `how-to.md` doesn't: `supersedes:`, `generated: { by: , at: }`, `verified:`, `sources:` and `stale_after:` (`decision.md:5-10`). Also, `decision.md` starts with `status: proposed` (`decision.md:3`), while `how-to.md` starts with `status: current` (`how-to.md:3`). That may be on purpose, since a decision needs a ruling and a how-to doesn't.

I couldn't find anything saying how-to notes need these fields, so the diff below is **optional**. Apply it only if every note type is supposed to carry provenance. I left out `supersedes:`, which seems specific to decisions.

```diff
--- a/workshop/vaults/demo/templates/how-to.md
+++ b/workshop/vaults/demo/templates/how-to.md
@@ -1,8 +1,13 @@
 ---
 type: how-to
 status: current
 date: {{date}}
+generated: { by: , at: }
+verified:
+sources:
+  - { id: , resource: }
+stale_after:
 ---
 # How to {{title}}
 
 1. 
```
