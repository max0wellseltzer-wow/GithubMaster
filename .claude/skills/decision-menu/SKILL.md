---
name: decision-menu
description: Writes Max's open decisions and tasks as a menu (meaning, what to type, NOW or LATER, default, one reply line). Use before sending Max any decision list, or on "what do I need to do" or "which can I do now".
---

# decision-menu

Where it came from (session beadd1d3, 2026-10-19). Claude listed seven items for Max as commands without meaning.
Max: "I said I need to know how I would actualy do any of those 7 things. What is wrong with you?" The next answer
explained each item (meaning, what you do) but still did not say which could be done today; Max: "which of the 7
can I do now?" The answer after that split NOW / LATER / DONE and ended "So one reply covers everything doable
today, for example 'A, no Coinbase, 2.5.4'". Max replied with nearly that line. Earlier: "please explain my
desicions ... assume I am simple minded"; "Why would or should I tick some dumb note pad document". The shape that
worked took three messages; this skill makes it the first one.

## Procedure

1. Gather the items (max-inbox harvests them from ledgers, plans and #41). Drop what is already DONE unless Max
   asked about it; keep it as a one-line DONE item with its evidence.
2. Write each item from the template: `python menu_lint.py template N`.
   - Meaning: one plain sentence, no jargon (plain-terms).
   - You do: a reply he can type, or the click and the place (Start menu > PowerShell, File Explorer, a website).
     Click-level steps longer than two lines: run max-inbox's walkthrough_check.py on them.
   - When: NOW, LATER (when, and why not now), or DONE (evidence).
   - Default: what you recommend if he has no preference.
3. End with `Reply now: "..."`: one line that answers every NOW item that is a reply.
4. `python menu_lint.py DRAFT.md` must print `VERDICT PASS` before you send it.

## The tool

```
python menu_lint.py template 3                         # an empty 3-item menu
python menu_lint.py DRAFT.md [--json]                  # lint; exit 1 on FAIL
python menu_lint.py --transcript SESSION.jsonl --line N  # lint one message already sent
python menu_lint.py --selftest                         # 10 checks
```

Problems per item: NO_MEANING, MEANING_LONG (over 2 sentences), NO_ACTION, NO_PLACE (it says run/type/paste a
command and names no place to do it), NO_WHEN, LATER_NO_REASON, DONE_NO_EVIDENCE, NO_DEFAULT (not needed for DONE);
per menu: NO_ITEMS, NO_REPLY_LINE. Pure stdlib, read-only.

## Receipt (real data, 2026-10-19, read-only)

`menu_lint.py --transcript ~/.claude/projects/C--Autotrade/beadd1d3-....jsonl --line 26084` - the message that
explained the seven items, right before Max asked "which of the 7 can I do now?":
```
 1. [----] Pick the EXPLORE and CONFIRM hypotheses: NO_WHEN
 2. [----] Be the confirmer for the one look: MEANING_LONG, NO_DEFAULT, NO_WHEN
 3. [DONE] Re-create tv-forward-1h: done. The hourly price recorder is : OK
 4. [----] Supply the anchor code: MEANING_LONG, NO_DEFAULT, NO_WHEN
 5. [----] Rule on Coinbase: NO_WHEN
 6. [----] Choose one numpy version: NO_DEFAULT, NO_WHEN
 7. [----] Sign §16: NO_DEFAULT, NO_WHEN
[decision-menu] 7 items (NOW 0, LATER 0, DONE 1); reply line: The simplest reply covering everything you can do right now is: **"A, no Coinbase, 2.5.4"**, plus running anchor.bat once.; VERDICT FAIL
```
NO_WHEN on all six open items is exactly the gap Max named in his next message.

## Uses and limits

- Items must start with a number ("## 1.", "**1.**", "1."); a bullet list of bold titles is NO_ITEMS.
- Fields are found by their labels (Meaning / What it means, You do / What you actually do, When, Default /
  How to decide); an inline "(my recommendation)" counts as a default. Prose with no labels fails, by design.
- It checks the shape, not the truth: a wrong default or a NOW that is really LATER passes. Read it as Max would.

## Original description

Whenever Max has to decide or do something - a list of his decisions, open items, "things only you can do", a NEEDS_MAX list, choices between options - write it as a decision menu - one block per item with what it means (one plain sentence), what he actually does (the reply, or the click and WHERE), whether he can do it NOW, LATER (when and why) or it is DONE, and the recommended default - ending with ONE reply line that answers everything doable now. menu_lint.py fails a draft that lacks any of these. Use this before sending Max any list of decisions or tasks, after max-inbox harvests them, when he asks "what do I need to do", "which can I do now", "explain my decisions", "how would I actually do that", or sounds frustrated with a list of commands. Companion to max-inbox (harvest; its walkthrough_check.py for click-level steps), beginner-steps and plain-terms.
