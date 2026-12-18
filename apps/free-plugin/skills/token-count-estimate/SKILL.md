---
name: token-count-estimate
description: "Give a quick token estimate for pasted text, a file or the chat so far, with its error bar, so the user knows what a paste or a long chat costs before sending more. Use when the user asks 'how big is this', 'how many tokens', before pasting a large file."
---

# Token count (estimate)

No tool needed: estimate from characters.

1. Count or estimate the characters of the text in question.
2. Tokens ~ characters / 4 for English prose; characters / 3 for code, JSON, or non-English text.
3. Say the figure with its error bar: "about 3,000 tokens (plus or minus 25%)".
4. For the chat so far, add every message and reply, plus any files in it. Each new message re-sends all of it.
5. Over about 20,000 tokens in the chat, or one paste over 10,000: suggest pasting only the part needed, or a fresh chat with a handoff packet.
6. Never present the estimate as an exact count.
7. Calibrate on real counts when you can: a proxy tokenizer misleads. GHM's fit on real Claude counts missed by 30.45% at worst and 3.08% at the median, with 1.87 to 3.23 bytes per token (median 2.445). So keep the error bar wide, and for dense markdown, digits or non-English text expect more tokens than characters / 4 suggests.
