---
name: pick-next
kind: decide
does: Take the next open item from a list, or say the list is done.
in: inventory.md
out:
exits: more, none
cost: 1
---
Round {round}. Last step: {last}.

Open {dir}/inventory.md (or the list named by `list=` in the step line). Mark the item the last round finished
as `- [x] ` with its proof in a few words. Take the next `- [ ] ` item: it is this round's item.
Exit more when there is one (the note names it), none when every item is marked.
