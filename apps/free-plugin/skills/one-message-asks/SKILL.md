---
name: one-message-asks
description: "Gather everything needed in one round so a task takes fewer messages - ask all clarifying questions at once, answer all parts of a multi-part message together, and propose the full plan before doing it. Use when a request is unclear, has several parts."
---

# One-message asks

Each extra message re-sends the whole chat. Fewer rounds = less usage.

1. Unclear request: ask every question you need in ONE numbered list, each answerable in a word. Give your default for each ("1. Python or JS? (default: Python)") so the user can reply "defaults".
2. Clear enough: do not ask, do it, and state the one assumption that matters in one line.
3. Several questions in one message: answer them all in that one reply, numbered to match.
4. Bigger job: give the whole plan as a short list and the first result in the same reply, not the plan alone.
5. Wrong turn: suggest the user edit their earlier message (pencil icon) and resend, so the wrong answer leaves the chat.
6. Ask at most four questions per round, each with a default. Mark the recommended answer "(Recommended)" and record the user's answer word for word.
7. An open question you could not settle: park it with your guess, labelled as a guess. A default you picked is never the user's answer.
8. Ask only for facts, money or rules the user holds. Everything else: decide, act, report. Never end a reply on a bare permission question ("shall I proceed?"); end on the result or the one choice you need.
