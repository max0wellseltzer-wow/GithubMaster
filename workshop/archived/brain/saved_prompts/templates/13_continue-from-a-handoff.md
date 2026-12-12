---
name: Continue from a handoff
purpose: revive
when: at the start of a fresh session, to pick up exactly where the last session's handoff left off
source: saved_prompts/originals/2026-11-07_cloud-012R3CnZ_max.md#P29, saved_prompts/originals/2026-11-07_cloud-012R3CnZ_max.md#P16
blanks: HANDOFF_PATH_OR_TEXT
---
# Continue from a handoff

Sends a handoff on its own, either its path or its whole pasted text, so the new session takes up the baton where the last one left it. Fill each {{BLANK}} before sending.

~~~~text
{{HANDOFF_PATH_OR_TEXT}}
~~~~

Second variant, when the handoff alone might not be read as a request:

~~~~text
read {{HANDOFF_PATH_OR_TEXT}} and do its exact next step
~~~~

## Blanks
| blank | what goes here | on 2026-11-07 it was |
|---|---|---|
| HANDOFF_PATH_OR_TEXT | the path of the handoff in brain/handoffs/, or the handoff's full text pasted in | brain/handoffs/2026-11-07_0838_012r3cnc_after-114.md (P29); the whole handoff "# Handoff: the 2026-11-07 session - #107 gate-reviewed..." pasted (P16) |
