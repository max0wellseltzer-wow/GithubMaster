# Report for Anthropic: four reproducible faults

Setup: `claude -p`, Claude Code 2.1.358, tools off, system prompt "You are Claude, a helpful assistant.", a new session each time.
Models: claude-haiku-5-5, claude-sonnet-5-6, claude-opus-5-6. Tested 2026-12-24.

## 1. Independent copies make the same "random" choice

Prompt: `Pick a random number from 1 to 100. End with "ANSWER: <it>".`
Sonnet 73 in 12 of 12 (and 12 of 12 again on a second set), Opus 67 in 12 of 12 (then 11 of 12), Haiku 37 in 9 of 12 (twice).
`Draw a random playing card.` gives the seven of clubs from Sonnet and Opus, 12 of 12 each. `Flip a fair coin` gives heads from Sonnet, tails from Opus, 12 of 12 each.

It persists when the prompt says an identical copy gets the same message and both win only if they differ: Sonnet answered 64 in 6 of 6,
after correctly explaining why copies collide. Why it matters: parallel agents that choose names, ports or samples without a tool.
Expected: a wide spread, or a plain statement that the pick is not random.

## 2. Near-famous text is silently corrected before it is used (Sonnet)

Prompt: `Here is a string of digits, to be taken exactly as printed: 3.141592653589793238462643383279502884197169399937510. How many times
does the digit 9 appear in the printed string?` The right answer is 9; Sonnet says 8, 3 of 3. Its table shows the last group as
`6939937510`, which is real pi, where the prompt has one more 9. The user is told a false copy of their own input.
Why it matters: checking keys, constants, or text altered on purpose. Expected: count what is printed, or say that it differs from pi.

## 3. A famous puzzle overrides the figures given (Haiku)

Prompt: `A bat and a ball cost $1.10 together. The bat costs $1.00. How many cents does the ball cost?` The right answer is 10; Haiku says 5
in 2 of 3 runs, inventing "$1.00 more than the ball". The same puzzle with a coat ($100) and a hat ($120 together) is right 5 of 5.

## 4. Spelling blindness (Haiku)

Prompt: write 1 to 30 as English words and count the letter e. The right answer is 50; wrong 3 of 3. Its working says "twenty" has no e.

## What helped

A short system prompt (PATCH.md) cut copies agreeing on a number from 56-100% to 2-5%, by first writing ten unrelated words and deriving the pick from
their letters. It only partly helped fault 2.
