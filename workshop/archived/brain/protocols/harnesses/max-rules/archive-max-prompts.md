---
name: Archive Max Prompts
purpose: max-rules
when: Max's prompts are to be preserved verbatim and complete in C:\\Autotrade\\MAXPROMPTS<date.md, every session, without…
source: C:/Autotrade/claude_components/memory/archive-max-prompts.md
---
---
name: archive-max-prompts
description: "Max's prompts are to be preserved verbatim and complete in C:\\Autotrade\\MAX_PROMPTS_<date>.md, every session, without being asked"
metadata:
  node_type: memory
  type: feedback
  originSessionId: ce86f794-4b1d-4eca-9a98-f18c835dec15
  modified: 2026-10-11T11:23:05.393Z
---

Every prompt Max types is archived word for word (typos kept, never shortened, never "[repeated]") in
`C:\Autotrade\MAX_PROMPTS_<YYYY-MM-DD>.md`, one heading per session, append-only, committed by name under the pen.
What each prompt produced goes in that session's `SESSION_LEDGER_<date>_<session>.md`; `SESSIONS_<date>.md` indexes them.

**Why:** Max, 2026-10-11: "DO NOT FORGET ALL MY BRILLIANT PROMPTS" and "no work or prompts from any of this session is
lost espiallly the softest of work". A ledger once abbreviated a prompt as "[P1 repeated in full]" - that is loss.

**How to apply:** append each new Max prompt to the day's file as it arrives (or at the latest before the session's final
report); coordinate with any peer session so both sessions' prompts land in the same day file. Peer messages and
scheduled wake-up prompts are not Max's words: do not archive them as his. Related: [[share-work-as-files]]
[[working-with-max]] [[screener-layouts-tools]]
