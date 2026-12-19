A README already exists, so the changes are given as a diff below. I can only read files, not list folders, so I found the templates by guessing filenames. Four exist: `finding.md`, `decision.md`, `prereg.md`, `idea.md` and `handoff.md` — five in all. These names didn't exist: `preregistration.md`, `pre-registration.md`, `question.md`, `hypothesis.md`, `session.md`, `lesson.md`, `experiment.md`, `dead-end.md`, `note.md`, `mistake.md`, `failure.md`, `task.md`, `log.md`, `rule.md`, `source.md`. Other templates may exist under names I didn't try (NOT CHECKED).

## What I found against the current README

- **Wrong:** line 1 says every note starts with a header block of `type, status, date`. `handoff.md` has only `type` and `date`, with no `status` (handoff.md:1-4).
- **Matches:** finding, decision and preregistration do carry the OKF fields `generated`, `verified`, `sources` and `stale_after` (finding.md:6-10, decision.md:6-10, prereg.md:6-10). `idea.md` doesn't, which fits the README, since it doesn't list idea among them (idea.md:1-5).
- **Missing:**
  - A list of the files.
  - The default `status` of each template: `open` (finding.md:3), `proposed` (decision.md:3), `sealed` (prereg.md:3), `untested` (idea.md:3).
  - The `{{date}}`, `{{time}}` and `{{title}}` placeholders that the Templates insert fills (finding.md:4,12; handoff.md:5).
  - The `PROJOWNER` placeholder in decision.md:14 and handoff.md:13. NOT CHECKED: whether an installer replaces it.
  - The `supersedes:` field on finding and decision (finding.md:5, decision.md:5).
- **Run / install:** loadout/README.md:17-26 lists no program for a `templates.base` piece. The only program it names for vault pieces is Obsidian, for `obsidian.*` and `fractal.obsidian` (loadout/README.md:26). NOT CHECKED: which script copies this folder into a vault as `00 Templates`.
- **What depends on it:** the README says "the dashboard" lists notes by their header block (README.md:1). NOT CHECKED: no dashboard file was found at `templates.base/dashboard.md`, and I couldn't find what reads these fields.

## Diff

```diff
--- a/loadout/kits/remember/templates/templates.base/templates/README.md
+++ b/loadout/kits/remember/templates/templates.base/templates/README.md
@@ -1,4 +1,25 @@
-# 00 Templates — the starting shape for every note. In Obsidian: Ctrl+P → "Templates: Insert template". Every note starts with a header block (type, status, date) so the dashboard can list it.
+# 00 Templates — the starting shape for every note. In Obsidian: Ctrl+P → "Templates: Insert template". Every note starts with a header block (`type`, `date`, and `status` on all but handoffs) so the dashboard can list it.
+
+| file | for | starting `status` |
+|---|---|---|
+| `finding.md` | a result: the number, the data used, how to reproduce it, proof, and what would kill it | `open` |
+| `decision.md` | PROJOWNER's ruling in their words, why, and what it changes | `proposed` |
+| `prereg.md` | a preregistration: hypothesis, unseen data, pass/fail line, and how many variants will be tried; sealed with `sha256` | `sealed` |
+| `idea.md` | an untested idea and the cheapest test that could kill it | `untested` |
+| `handoff.md` | the end-of-session note: done (verified), proof, not done, waiting on PROJOWNER, next | (none) |
+
+Obsidian's Templates plugin fills `{{date}}`, `{{time}}` and `{{title}}` when it inserts a template.
+`finding` and `decision` have a `supersedes:` field: link the note this one replaces.
 
 Findings, decisions and preregistrations also carry the Open Knowledge Format v0.2 fields (Max, 2026-11-13; spec:
 https://github.com/GoogleCloudPlatform/open-knowledge-format, SPEC.md section 5). Leave a field empty rather than guess.
```

The rest of the README (lines 5-13, on `generated`, `verified`, `sources`, `stale_after`, `status` and `sha256`) matches the template headers I read and needs no change. Before merging the diff, someone should check two things: whether other templates exist that my filename guesses missed, and which script installs this folder and reads its header fields.
