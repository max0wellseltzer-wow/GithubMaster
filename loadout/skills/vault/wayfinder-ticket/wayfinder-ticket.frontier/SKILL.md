---
name: wayfinder-ticket-frontier
description: Lists the open, unblocked, unclaimed tickets of a wayfinder map. Use when starting work on a map, asked 'what is next on this map', or before claiming a ticket. Reads only.
---

# Wayfinder ticket (frontier)

A map is a set of tickets, some blocking others. Work should start only where no open ticket blocks it. This lists the
tickets that can start now.

## Steps

1. Find the map folder: a folder under `workshop/vaults/wayfinder/` holding `MAP.md` and `NN-<slug>.md` tickets.
2. Run the frontier:
   `python3 -B {{GHM}}/loadout/skills/vault/wayfinder-ticket/ticket.py frontier <map folder>`
3. Read the first line, `FRONTIER <n>`, then the list: id, type, slug.
4. If `n` is 0, say so, and read the map's `MAP.md` to see what blocks the rest.
5. Report in the shape below. Name the ticket you would take next, and why, in one line.

## Shape

```
FRONTIER <n> in <map>:
  <id>  <type>  <slug>
NEXT: <id> <slug> - <why, one line>
```

## Rules

- Read only. Claiming a ticket is a separate step, with its own yes.
- A ticket claimed by someone else is not on the frontier. Do not take it.

## When

List the frontier of a wayfinder map - every open, unclaimed ticket whose blocking tickets are all closed, so the next piece of work is the one that can start now. Use when starting work on a map, when asked "what is next on this map", or before claiming a ticket. Reads only.
