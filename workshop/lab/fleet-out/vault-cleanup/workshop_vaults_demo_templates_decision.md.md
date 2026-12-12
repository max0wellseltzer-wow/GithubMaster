I found nothing in `workshop/vaults/demo/templates/decision.md` that needs fixing, so there is no diff. The note is an 18-line template: a metadata header and three empty prompts.

## Broken links
There are none to check. The file has no wiki links, markdown links or file paths (`workshop/vaults/demo/templates/decision.md:1-18`).

## Tags
- The note has no `tags:` field, so no tag can clash with its folder.
- I could not list the folder, so I only found one other note in it: `templates/finding.md`. I tried `note.md`, `session.md`, `concept.md`, `question.md`, `hypothesis.md`, `source.md` and `experiment.md`, and none of them exist. Any other notes in the folder are NOT CHECKED.
- The header fields match `finding.md` one for one: `type`, `status`, `date`, `supersedes`, `generated`, `verified`, `sources`, `stale_after` (`decision.md:2-10` and `finding.md:2-10`). The only differences are the values each note type should have:
  - `type: decision` versus `type: finding` (`decision.md:2`, `finding.md:2`)
  - `status: proposed` versus `status: open` (`decision.md:3`, `finding.md:3`)
- I found no list of allowed `type` or `status` values, so whether `proposed` is a valid status is NOT CHECKED.

## Repeated text
- `decision.md:4-12` is word for word the same as `finding.md:4-12`: the `date`, `supersedes`, `generated`, `verified`, `sources` and `stale_after` lines plus the `# {{title}}` heading.
- This is a shared header that each template is meant to have, not copied prose, so I would keep it.
- The three prompts (`decision.md:14-18`) appear only in this note. I didn't find them in `finding.md`.

## Claims that may be out of date
- The note says almost nothing about the repo. The only specific word is the name `PROJOWNER` (`decision.md:14`).
- Whether `PROJOWNER` is still the right name for the project owner is NOT CHECKED. I found no README or config that defines it: `workshop/README.md`, `workshop/vaults/README.md` and `workshop/vaults/demo/README.md` do not exist.
- Whether these header fields still match whatever reads or checks vault notes is NOT CHECKED. I didn't find that code.

## Diff
```diff
# No changes: nothing in decision.md is broken, mismatched, or contradicted by a file I could read.
```
