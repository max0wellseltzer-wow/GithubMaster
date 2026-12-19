I found nothing to fix in `workshop/vaults/demo/templates/idea.md`, so there is no diff. The file is a 10-line template and none of the four problems you listed show up in it.

**What the file contains:** front matter with `type: idea`, `status: untested` and `date: {{date}}` (`workshop/vaults/demo/templates/idea.md:1-5`), a `# {{title}}` heading (`:6`), and two blank prompts: "The idea:" and "Cheapest test that could kill it:" (`:8`, `:10`).

| Check | Result |
|---|---|
| Broken links | None. The file has no links (`idea.md:1-10`). |
| Tags that don't match its folder | It has no `tags:` field. The one other template I found, `workshop/vaults/demo/templates/decision.md`, has none either (`decision.md:1-11`), so they agree. |
| Text repeated from another note | None that I could find. Its prompts are different from `decision.md`'s ("PROJOWNER's ruling, in their words", "Why", "What it changes" at `decision.md:14-18`). |
| Claims that no longer match the repo | None. The file only holds placeholders (`{{date}}`, `{{title}}`) and prompts, so there is nothing to check against the repo. |

**One difference that may matter:** `decision.md` has extra front-matter fields: `supersedes`, `generated`, `verified`, `sources` and `stale_after` (`decision.md:5-10`). `idea.md` has none of them. I left this alone. A decision record needing those fields doesn't mean an idea note does, and I didn't find a schema or README that says idea notes need them. If they should be the same, add those fields to `idea.md`'s front matter.

**NOT CHECKED:**
- **The full list of files in `templates/`.** I can't list folders, so I only found the files I guessed. `decision.md` exists; `daily.md` and `note.md` do not. Any other templates in that folder weren't compared for tags or repeated text.
- **Repeated text in notes outside `templates/`.** I didn't search the rest of the vault.
- **A vault schema or README.** `workshop/vaults/demo/README.md` and `workshop/README.md` don't exist, and I didn't look anywhere else.
