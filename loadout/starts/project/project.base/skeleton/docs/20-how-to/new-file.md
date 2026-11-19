---
type: how-to
status: current
date: PROJDATE
---
# How to add a new file (and when to promote a messy one)

**Not sure, or just trying something?** Put it in `scratch/`. No rules there, nothing reads it by default.

**Promote it out of `scratch/` when** a later session will need it to do its work: a result that changes what is
done, a fact that keeps being looked up, code another module must call, or anything copied twice. Move it (don't
copy) to the row below that fits, give it a plain name, and add its line to that folder's `README.md`.

| what it is | where it goes | also do |
|---|---|---|
| an idea not in the plan | `docs/70-research/ideas/` | template `docs/00-templates/idea.md` |
| predictions or a test plan, written before the first run | `docs/70-research/preregistrations/` | template `prereg.md` |
| a tested result | `docs/70-research/findings/` | template `finding.md`; link the proof |
| an exact fact to look up | `docs/30-reference/` | one topic per file |
| why something is the way it is | `docs/40-explanation/` | |
| steps for one task | `docs/20-how-to/` | template `how-to.md` |
| what a session did | `docs/80-sessions/handoffs/` | template `handoff.md`, name `YYYY-MM-DD_HHMM_title.md` |
| a ruling | `docs/50-decisions/` | PROJOWNER's words; its line in that README's index |
| a code module | `src/PROJNAME/` | its line in `src/PROJNAME/README.md`; its tests in `tests/` |
| a planted bug the tests must catch | the `PLANTS` list in `tests/plants.py` | |
| a script | `tools/` | its line in `tools/README.md` |
| a setting | `config/` | its line in `config/README.md` |
| a downloaded or copied-in data file | `data/raw/` | never edit it |
| anything code produces that can be rebuilt | `data/derived/` | |
| output worth keeping | `data/results/<target>/` | |
| a replaced document | `docs/90-archive/YYYY-MM/` | |

`.claude/hooks/session_guard.py` refuses a new file outside these places (and `config/allowed-new.txt`); the
session-end hook refuses to finish while one is there. A new top-level folder is PROJOWNER's call.
