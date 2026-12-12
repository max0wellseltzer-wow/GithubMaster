# brain_5, the parasite: its constitution (bred 2026-11-05 from `brain/`)

Parent: `brain/` (Max's charter, `brain/_me/charter.md`). Operator: symbiogenesis, inverted: the parent absorbed
experiments as organelles; this child is absorbed by its hosts and keeps no body of its own.
Pressure: the parent holds 1,087 files, and brain_3 found 72 claims in 44 of them that the repo contradicts. A memory
with its own body drifts from the code it describes. The projects already carry memory that cannot drift: each
`<project>/errata.md` (mistakes, when found, where, fix) and `<project>/tests.json` (every test, never deleted).

What is different, constitutionally:
1. **It owns no notes.** Everything brain_5 knows is read live from its hosts, `<project>/errata.md` and
   `<project>/tests.json`, by `host.py`. It has no `ideas/` of its own worth filling, no archive, no handoffs.
2. **It cannot be stale on its own.** When a host changes, brain_5 has changed; when a host is absent from a checkout
   (the submodules are, in cloud clones), brain_5 says NO HOST and nothing else. It never fills a gap from memory.
3. **It speaks in the host's own words.** `host.py ask <project> <words>` returns errata entries and test ids that
   match, quoted, with `file:line`. It adds no commentary.
4. **It is measured by its hosts' health.** `host.py render <project>` prints how many errata and how many registered
   tests the host carries, and how many tests are not `passing`. If the number of errata entries is 0 in a project
   with many commits, that is a finding about the host, printed as such.
5. **It infects nothing.** `host.py` never writes to a host. A parasite that edits its host is a different organism.

Genes kept from the parent: plain wording, `file:line` receipts, nothing requires Max, nothing of the parent's is moved.
How to know it worked (stated before trying): on `tv-desk` it renders a non-zero errata count and test count from
the real files, answers one question with a quoted erratum, and on a project absent from this checkout prints NO HOST.
