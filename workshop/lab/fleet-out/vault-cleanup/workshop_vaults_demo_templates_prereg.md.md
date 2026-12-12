I'm not proposing any changes. The note has no broken links, no tags and no outdated claims. It does repeat another file word for word, but that copy is intended.

**Links:** none. The note (`workshop/vaults/demo/templates/prereg.md:1-21`) contains no wiki-links or markdown links, so there was nothing to check.

**Tags:** the note has no `tags:` field. None of the other notes in the folder that I read have one either (`decision.md:1-11`, `finding.md:1-11`, `handoff.md:1-4`, `how-to.md:1-5`, `idea.md:1-5`). The header follows the folder's pattern:
- Like every sibling, it has `type`, `status` and `date` (prereg.md:2-4), which is what `workshop/vaults/demo/VAULT.md:7` asks for.
- Like `decision.md` and `finding.md`, it carries `generated`, `verified`, `sources` and `stale_after` (prereg.md:6-10), as `VAULT.md:11` requires for preregistrations.
- `status: sealed` (prereg.md:3) is one of the repo's own status values listed at `loadout/kits/remember/templates/templates.base/templates/README.md:11`.
- `sha256:` (prereg.md:5) fits the instruction to fill the fields before computing `sha256` (same README, line 13).

**Repeated text:** the note matches `loadout/kits/remember/templates/templates.base/templates/prereg.md:1-21` line for line. That is by design, not a duplicate to remove. The kit's installer copies every template in its `templates/` folder into a vault (`templates.base/install.py:31-34`), and it skips files that already exist so local edits survive (`install.py:5`, `install.py:32`). The only change the installer makes on copy is replacing `PROJOWNER`, and this template doesn't contain that word. Deleting or rewording the demo copy would make it differ from what the installer produces. If you want to change the wording, change the kit's copy first.

**Claims vs. the repo:** the note's only claims are its field names and headings, and each one is backed by the lines above. The `{{date}}`/`{{title}}` placeholders are the same as in the other templates.

```diff
# no changes: workshop/vaults/demo/templates/prereg.md
```

NOT CHECKED:
- Whether there are other files in `workshop/vaults/demo/templates/` besides the five I read. I can't list folders; I found the siblings from the template names in `install.py:1`.
- Notes in `workshop/vaults/demo/notes/`, which could use tags in a different way.
- Whether any checkup or test requires the demo templates to match the kit's copies.
