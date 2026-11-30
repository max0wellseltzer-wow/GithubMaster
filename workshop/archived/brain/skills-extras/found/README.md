# found: skills from the internet, catalogued, never installed

Every installed skill costs ~136 tokens on EVERY request (GithubMaster experiment E6). So these are not installed.
They are catalogued, and the librarian finds them by the task's words:

    python brain/skill-library/librarian/find.py <task words>        ours + found; found ones say [found]
    python brain/skill-library/librarian/find.py --ours <task words> ours only

| File | What |
|---|---|
| `catalogue.tsv` | one row per unique found skill: name, source repo@commit, path, license, vet columns, description |
| `harvest.py` | makes the catalogue; `--selftest` proves the vetting; column meanings are in its docstring |
| `mechanism.py` -> `reverse-log.tsv` | every skill (ours + found) read and given one mechanism class + its key line. WEAK heuristic: 9/40, then 17/40 tuned, against a blind scorer. Use to pick candidates only |
| `copies/` | NOT in git (69 MB). Local SKILL.md copies of skills that passed vetting. Rebuild: steps below |

Rebuild `copies/` (and refresh the catalogue):

    python brain/skills-extras/found/harvest.py --clone <some temp folder>
    python brain/skills-extras/found/harvest.py <same temp folder>

Using one (Max's ruling, 2026-11-24): never install it here. Copy it into a throwaway workspace, run it on a real
task, measure with the bench, write down the one mechanism that did the work, delete it. Log in
`reverse-log.tsv` (skill, mechanism, bench row, verdict, removed).

Receipt, 2026-11-24: 15 source repos -> 8,418 unique skills (after dedupe by name); 4,983 copied (permissive license,
no secret-like string, no network at load); 23 held back for secret-like strings, 1 for network at load; the
aggregator sickn33/antigravity-awesome-skills (2,592) and unlicensed repos are catalogue-only (link, no copy).
