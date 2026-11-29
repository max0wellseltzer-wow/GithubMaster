---
name: Pc Overrides Win
purpose: max-rules
when: Max's standing rule - whatever he overrode on the PC wins everywhere; cloud sessions match it and never revert it
source: C:/Autotrade/claude_components/memory/pc-overrides-win.md
---
---
name: pc-overrides-win
description: "Max's standing rule - whatever he overrode on the PC wins everywhere; cloud sessions match it and never revert it"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 4cb8f208-56de-503b-b67b-be806ccf4bd5
  modified: 2026-10-26
---

Max (2026-10-26): "If I overided anything on the PC cloud sessions need to match it. I told you this before make sure
you remember it this time."

Whatever Max has set or overridden on the PC is authoritative for every session, cloud included. A cloud session
mirrors it; it never reverts it, never replaces it with a default, and never argues it back. This generalises two
rulings that already said it in one domain each: D172 (MT5, MetaEditor and MCP server features "stay as Max sets
them; sessions never switch them off") and D182 (his word outranks any data-source ruling).

**Why it had to be written down twice.** He had told a session before and it did not stick, because the place it was
recorded could not be read where it was needed: these `claude_components/memory/` files are imported on the PC and
are NOT loaded in a cloud session, and root `CLAUDE.md` did not name the rule. A rule that only lives here is
invisible to exactly the sessions most likely to break it. So the rule now also sits in root `CLAUDE.md` under
"Limits that hold", which every session loads.

**How to apply.** Before changing shared config from the cloud (`.claude/settings.json`, MCP entries, a data-source
switch, an MT5 or MetaEditor feature), assume the PC may already hold Max's chosen value and that the cloud cannot
see it: his user file `C:\Users\Max\.claude\settings.json` and his MT5/MCP options are not in the repo. Ask him to
paste the PC's value, or have a PC session report it on #41, then make the repo match. If a cloud session has already
written a different value, say so plainly and change it to his.

See [[claude-mailbox]] (how to ask across machines), [[take-max-literally]], [[skills-are-global]] (the same
two-copies-drift failure for skills).
