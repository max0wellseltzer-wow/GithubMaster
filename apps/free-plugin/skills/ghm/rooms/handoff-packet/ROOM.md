<!-- ghm room handoff-packet: the long form of the packet the ghm door writes on its own -->

# handoff-packet

Every message re-sends the whole chat. A fresh chat that starts from a short packet is cheaper from then on.
The door writes the packet by itself (every 8 messages, after big pastes, on "handoff", near the limit). Use
this room when the user asks for a handoff by hand, or a packet came out thin.

## The packet
Use the door's `ghm continue` block, line names unchanged, so any chat can read any packet. Then one line:
"Start a new chat, paste this as your first message (attach FILES if any)."

## Filling it well
- **Current values only.** "2 nights" then "3 nights": write 3 nights. Keep every code, date, figure and name
  exactly as typed.
- **KEEP is taste too.** Not only rules ("no em dashes") but what the user liked or turned down, in their words:
  "likes the teal", "too cute: no". A preference shown once is noted "(once)"; said twice or "always", it is firm.
- **CANON for anything made.** Writing, images, design, music, video, games, slides, code UI: the exact details
  that the next piece must match (hex, font and size, character looks and voices, key and BPM, aspect, POV and
  tense, world rules, settled lines quoted). No adjectives without a value. Over about 120 words: room canon.
- **MADE for every piece.** `name vN - what and where - accepted / draft / dropped (why)`. The "why" of a drop
  stops the next chat offering it again.
- **FILES**: files, artifacts or uploads the open work needs, so the user re-attaches them.
- **Scan before writing:** "remind me", "to do", "need to", "maybe", "idea", "later", "don't forget", "I like",
  "I hate", "always", "never", "too", "more", "less". Each goes in TASKS, IDEAS, KEEP or Rejected unless done or
  dropped.
- Leave out greetings, recaps, drafts, explanations, options the user did not pick. Mark guesses UNSURE.
- Under 250 words; up to 400 when CANON and MADE carry creative work.

## Check it (when the work matters)
Room memory-drill tests a packet by restarting from it alone. Quick self-check: could a stranger make the next
piece, in the same style, from this packet and the FILES alone? If not, add the missing value.

## Receiving a packet
When a chat starts with `ghm continue`, do not repeat or summarise it. Treat SETTLED and CANON as decided,
match KEEP, never re-offer what MADE or SETTLED marks dropped, then answer the user's message.
