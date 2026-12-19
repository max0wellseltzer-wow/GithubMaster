The note has no broken internal links and no tags. Its main problems are that it copies another file word for word and that its first line is out of date in three ways. A diff that fixes it is at the end. One open question: a rule written in the kit's code says this file shouldn't be in a vault at all (see section 4).

## 1. Links
- `README.md:4` links to `https://github.com/GoogleCloudPlatform/open-knowledge-format` and its `SPEC.md` section 5. **NOT CHECKED**: I can't reach the web, so I don't know whether that page or section exists.
- `README.md:12`, ``[text](../<folder>/<note>.md)``, is a sample pattern, not a link to a real file. There are no other links.

## 2. Tags and header block
- None of the notes I read in `templates/` has a `tags:` field (`finding.md:1-11`, `decision.md:1-11`, `prereg.md:1-11`, `handoff.md:1-4`, `how-to.md:1-5`, `idea.md:1-5`). Their headers hold `type`, `date` and usually `status`. So there are no tags to mismatch.
- `README.md` has no header block at all, even though its own line 1 says "Every note starts with a header block". I didn't add one. Any `.md` file in the templates folder can be inserted as a template (`.obsidian/templates.json:2`), so giving the README a header would make it look more like a real template.
- **NOT CHECKED**: I can't list folders, so there may be other files in `templates/` that I didn't open.

## 3. Text that repeats another note
- **All 14 lines are an exact copy of `loadout/kits/remember/templates/templates.base/templates/README.md:1-14`.**
- `README.md:1` (the header-block sentence) repeats `workshop/vaults/demo/VAULT.md:7`.
- `README.md:12` (relative links) repeats `VAULT.md:8`.
- Lines 3-10 are a longer version of `VAULT.md:11`.

## 4. Claims that no longer match the repo
| Line | Claim | What the repo shows |
|---|---|---|
| 1 | The folder is "00 Templates" | The folder is `templates` (`.obsidian/templates.json:2`, `VAULT.md:6`). |
| 1 | "so the dashboard can list it" | There are several dashboards, in `dash/` (`VAULT.md:13-16`). `VAULT.md:7` says "so Obsidian can list and filter it". |
| 1 | Every note has `(type, status, date)` | `handoff.md:1-4` has no `status`. |
| 11 | Status values are "open, proposed, sealed, ..." | The templates also use `current` (`how-to.md:3`) and `untested` (`idea.md:3`). |
| whole file | That this file should exist here at all | `templates.base/install.py:9-11` says this README is the kit's own page and is "never copied into a workspace: a vault has one documentation file, VAULT.md (Max, 2026-11-16)". `obsidian.base/install.py:12-13` says the same. |

The last row is the bigger question. Under that ruling the right fix is to **delete** `workshop/vaults/demo/templates/README.md`, since `VAULT.md:11` already carries the one line sessions need. That decision is Max's to make, so the diff below only tidies the file. Delete it instead if you agree.

## Diff
```diff
--- a/workshop/vaults/demo/templates/README.md
+++ b/workshop/vaults/demo/templates/README.md
@@ -1,4 +1,4 @@
-# 00 Templates — the starting shape for every note. In Obsidian: Ctrl+P → "Templates: Insert template". Every note starts with a header block (type, status, date) so the dashboard can list it.
+# templates — the starting shape for every note. In Obsidian: Ctrl+P → "Templates: Insert template". Every note starts with a header block (type, date, and status on all but a handoff) so Obsidian and the dashboards in `dash/` can list and filter it.
 
 Findings, decisions and preregistrations also carry the Open Knowledge Format v0.2 fields (Max, 2026-11-13; spec:
 https://github.com/GoogleCloudPlatform/open-knowledge-format, SPEC.md section 5). Leave a field empty rather than guess.
@@ -8,7 +8,6 @@
   a session's own report about its work does not count as a check.
 - `sources:` one `- { id: KEY, resource: PATH-OR-URL }` per thing the note rests on; cite one in the text as `[^KEY]`.
 - `stale_after:` the UTC instant after which the note must be re-checked before anyone relies on it.
-- `status:` keeps this repo's own values (open, proposed, sealed, ...), not OKF's draft/stable/deprecated.
-- Link to other notes with relative markdown links, `[text](../<folder>/<note>.md)`, so the graph has edges.
+- `status:` keeps this repo's own values (open, proposed, sealed, current, untested), not OKF's draft/stable/deprecated.
 - On a preregistration, fill these before computing `sha256`; later checks go in the finding, not the sealed file.
```
I removed the linking line because `VAULT.md:8` already says it. The file will still differ from the kit's copy at `loadout/kits/remember/templates/templates.base/templates/README.md`. If you want the two to stay the same, the kit's copy needs a decision too.
