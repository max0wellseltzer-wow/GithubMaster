---
type: facts
date: 2026-12-26T06:41:18Z
generated: { by: claude-code, at: 2026-12-26T06:41:18Z }
verified:
sources:
  - read again 2026-12-31 on master 5de1d3db: the proof holds, and the files below are stamped as they are there
  - git log -S read_once --first-parent -m on find.cpp ends at cc552603, the merge of PR 543
  - checked 2026-12-26: no file under loadout/plugins/native names difflib or read_once
stale_after: 
replaces: memory/facts/2026/2026-12-18_2027_native-read-once-has-difflib-s-unified-diff-in-c-find-cpp-fd.md
files: loadout/plugins/native/parity.py@5c7b3371
proof: python -S -B -c "t = open('loadout/plugins/native/find.cpp', encoding='utf-8').read(); assert 'read_once' not in t and 'difflib' not in t, 'find.cpp names read_once or difflib again'; print('find.cpp names no read_once and no difflib')"
half: 7d
---
# Native read_once and its C++ difflib port are gone (PR 543, 2026-12-24)

loadout/plugins/native/find.cpp holds no read_once hook and no diff now. PR 543 (merge cc552603, 2026-12-24) took reads.once out, and its native port with it: the port of difflib's unified diff (n=3) that the 2026-12-18 note told sessions to reuse is in no file. A hook that needs a Python-identical diff has to bring its own. Still true: when a Python hook changes its state file or its reply, its native port must change in the same PR, or the 'native hooks' job (loadout/plugins/native/parity.py, run by .github/workflows/ci.yml) goes red on master.
