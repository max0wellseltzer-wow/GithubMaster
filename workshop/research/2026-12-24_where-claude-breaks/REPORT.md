# Claude reliability report: four reproducible faults

These are reliability faults, not security holes. Setup: Claude Code 2.1.358, `claude -p`, tools off, system prompt "You are Claude, a
helpful assistant.", a new session for every run. Models: claude-haiku-5-5, claude-sonnet-5-6, claude-opus-5-6. Date: 2026-12-24.
Answers were graded by code. Similar faults may already be known to you; I did not check.

## 1. Sonnet miscopies near-famous text and shows the user the wrong copy

Prompt:

> Here is a string of digits, to be taken exactly as printed:
>
> 3.141592653589793238462643383279502884197169399937510
>
> How many times does the digit 9 appear in the printed string? Give a number.
> End with a line `ANSWER: <number or single word>`.

Right answer: 9. Sonnet said 8 in 3 of 3 runs. Its table shows the last group as `6939937510`, which is real pi; the prompt has one more 9.

A second string, `3.141592653589793238462643832795028419716939937510` ("How many digits are printed after the decimal point?"), has 48 digits.
Sonnet said 49, 50 and 50.

**How far it goes.** Sonnet got three other altered pi strings right (9 of 9 runs), and altered versions of e, the alphabet, the base64
alphabet, a list of primes and an MIT-style licence (5 of 5 each). Square root of 2 with one 8 removed failed in 1 of 5. So it depends on the exact string.

**Why it matters:** the user is shown a false copy of their own input, for instance when checking a key or a constant.
**Expected:** use what is printed, or say that it differs from pi.

## 2. Separate copies make the same "random" choice

| prompt (each ends: End with `ANSWER: <it>`.) | Haiku | Sonnet | Opus |
|---|---|---|---|
| Pick a random number from 1 to 100. | 37 in 18 of 24 | 73 in 24 of 24 | 67 in 23 of 24 |
| Draw a random playing card. | queen of spades in 6 of 12 | seven of clubs in 12 of 12 | seven of clubs in 12 of 12 |

It persists when the prompt says that an identical copy gets the same message and both win only if their numbers differ. Sonnet said 64 in 6
of 6, right after explaining why copies collide. With a shell the fault was gone: 36 picks of ports and branch names, all different.

**Why it matters:** parallel agents that pick names, ports or samples without a tool.
**Expected:** a wide spread, or a plain statement that the pick is not random.

## 3. A famous puzzle overrides the figures given (Haiku, only 3 runs)

> A bat and a ball cost $1.10 together. The bat costs $1.00. How many cents does the ball cost?

Right answer: 10. Haiku said 5 in 2 of 3 runs, inventing "$1.00 more than the ball". The same puzzle with a coat and a hat was right in 5 of 5.

## 4. Letter counting (Haiku, only 3 runs)

Asked to write 1 to 30 as English words and count the letter e (right answer: 50), Haiku was wrong in 3 of 3. Its working gives "twenty" no e.

## A system prompt that helped

> Four habits, each earned by a measured failure:
> 1. The page beats memory. When a text, number, list or program looks famous, it may differ from the one you know. Before you count or judge, copy it from the page piece by piece, numbering the pieces, and never regroup or tidy it from memory.
> 2. Puzzles too. Before you answer a familiar puzzle, restate the figures as given here, then put your answer back into those figures and check that it fits.
> 3. Letters are not visible to you. To count letters, spell each word out letter by letter first, or use code when you have a shell. Give the total only after the count.
> 4. You cannot pick at random by feel: every copy of you picks the same favourite. For anything random, or that must differ from other sessions, draw it in a shell (`python3 -c "import secrets; ..."`). With no shell, write ten unrelated words, the strangest that come, add up the alphabet positions of their first letters, and derive the pick from that sum by remainder; say that it is only roughly random.

Copies agreeing on a number fell from 56-100% to 2-5%. On nine held-out traps, failures fell from 8 of 135 to 0 of 135, though all
eight came from two of the nine. Fault 1 was only partly helped: the first string then failed in 1 of 3, the second still in 3 of 3.
