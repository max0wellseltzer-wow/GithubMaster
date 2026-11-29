---
name: Share Work As Files
purpose: max-rules
when: Max wants session work written into C:\\Autotrade as files, not left only in chat
source: C:/Autotrade/claude_components/memory/share-work-as-files.md
---
---
name: share-work-as-files
description: "Max wants session work written into C:\\Autotrade as files, not left only in chat"
metadata:
  node_type: memory
  type: feedback
  originSessionId: fc6abd15-ed53-4ddf-8a12-90412a3409e1
  modified: 2026-10-07T13:02:40.612Z
---

**SUPERSEDED 2026-10-10 (D72, DESIGN_RULES_v2.md): the pen was dropped; write where the work belongs. Kept as history only.**

Max asked to "share all your work with and in the Autotrade file". Write findings, plans and
scoping results to dated CAPS markdown files in C:\Autotrade root (e.g.
SHARED_SESSION_WORK_2026-10-07.md), and keep them updated as results arrive.

**Why:** the workspace treats files as memory (D40: memory is files, never recollection), and
Max reads work across sessions and possibly with collaborators.
**How to apply:** put deliverables in files and summarize them in chat. When another session
holds the writer pen (D44, `python -m tv_core.writer status`), write NOTHING in C:\Autotrade, not even
new files: draft in the session scratchpad and land in your own pen turn.
Corrected 2026-10-09 by max-17: the old "new uniquely named files are OK" reading was wrong; even new
files count under D44. Related:
[[autotrade-focus-areas]].
