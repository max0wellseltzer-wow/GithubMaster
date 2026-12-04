I found nothing to fix in `workshop/vaults/demo/templates/finding.md`, so there is no diff. I could only compare it with one other note in its folder, so the tag and repeated-text checks are only partly done.

## What the note contains
It is a blank template: a block of settings at the top (lines 1–11), a `{{title}}` heading (line 12), and five empty prompts, from "Result (one sentence, with the number)" to "What would kill it" (lines 14–22).

## Check by check

**Broken links:** none to fix. There are no wiki links (`[[...]]`), markdown links, or file paths anywhere in lines 1–23. The `sources:` entry `{ id: , resource: }` (line 9) is an empty placeholder, not a link.

**Tags:** none to fix. The note has no `tags:` field and no `#tags`. Its settings fields are `type, status, date, supersedes, generated, verified, sources, stale_after` (lines 2–10). These are exactly the same fields, in the same order, as `templates/decision.md:2-10`. Only the values differ (`finding`/`open` against `decision`/`proposed`), as you'd expect. So it matches the one other note I could check.

**Text that repeats another note:** lines 5–12 are word for word the same as `workshop/vaults/demo/templates/decision.md:5-12`: `supersedes:`, `generated: { by: , at: }`, `verified:`, `sources:`, `- { id: , resource: }`, `stale_after:`, `---`, `# {{title}}`. This is the shared layout every template in the folder is meant to follow, so I left it alone. Removing it would break the format. The body prompts (lines 14–22) are not repeated in `decision.md`, which has its own prompts (`decision.md:14-18`).

**Claims that no longer match the repo:** none. The note says nothing about the repo, such as file names, commands, numbers or versions. It only has fill-in prompts.

## Proposed diff
```diff
(no changes)
```

## NOT CHECKED
- **The rest of the `templates/` folder:** I can only open files by exact name, not list a folder. `decision.md` exists, but `hypothesis.md`, `question.md` and `experiment.md` do not. Any other notes in the folder were not compared, so the tag and repeated-text checks cover `decision.md` only.
- **Rules for the settings fields:** `workshop/vaults/demo/README.md` and `workshop/README.md` do not exist. I found nothing that defines which values `type`/`status` may take, or whether `tags` is required.
