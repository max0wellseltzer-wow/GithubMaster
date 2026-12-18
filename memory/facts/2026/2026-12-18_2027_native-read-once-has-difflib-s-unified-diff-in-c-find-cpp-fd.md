---
type: facts
date: 2026-12-18T20:27:35Z
generated: { by: claude-code, at: 2026-12-18T20:27:35Z }
verified:
sources:
stale_after: 
---
# Native read_once has difflib's unified diff in C++ (find.cpp fd_unified)

2026-12-18, PR 441: loadout/plugins/native/find.cpp holds fd_keeplines, fd_opcodes (SequenceMatcher, autojunk at 200+ lines) and fd_unified (n=3). Reuse them for any other hook that needs a Python-identical diff. Parity cases: cases_find.read_once_diffs. When a Python hook changes its state file or reply, the native port must change in the same PR or the 'native hooks' job goes red on master.
