---
name: shutdown-ritual-deck
description: End a session by writing Done/Left/Watch with file:line proof into deck handoff, so the next session's deck brief shows it. Use before the last reply or /clear when Deck is present.
---

# shutdown-ritual (deck)

1. Collect from this session only: what is done (each with a file:line or a command output you saw), what is left,
   what to watch. Nothing you did not see.
2. One line, under ~600 chars:
   ```bash
   deck handoff "Done: <item> (path:line) ... Left: <item> ... Watch: <risk>"
   ```
   Never run `deck handoff` with no text: it saves an empty note.
3. Check: `deck brief` shows it. Watch: becomes an open question in Deck.
No Deck? Use shutdown-ritual-write instead.
