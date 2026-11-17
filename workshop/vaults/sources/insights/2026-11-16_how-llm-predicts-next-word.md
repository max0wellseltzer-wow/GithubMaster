---
type: finding
source: how-llm-predicts-next-word.txt
sha256: db94ccedf9f0c0684d71a5079ce8408106c261ccb4398458b310976cbc3bcb49
characters: 10695
generated: { by: claude/haiku, at: 2026-11-17T04:19Z }
verified:
---

- Context is measured in tokens, not words, so size and length limits apply to tokens. "AI does not read full words. It breaks text into small pieces called tokens."
- Low temperature makes output more predictable, while high temperature makes it pick less common words, so use low settings when you need consistent results. "Low temperature means the AI almost always picks the safest, highest chance word, like Matt."
- Output is probabilistic, not guaranteed to be perfect, so check results. "It does not look for a perfect answer. It looks for a high probability answer."
- Each new word is generated from everything in the input so far, so what is in the context steers the result. "Look at everything so far and guess the most likely next word."
- The model does not know facts the way a human does, so verify its factual claims. "A large language model does not actually know facts the way a human does."
- Responses are produced one token at a time rather than in one piece. "AI does not write a whole answer in one shot."
- The model weights important words more heavily than small ones, so state key constraints in clear, content-rich wording. "It pays more attention to the important words and less attention to the small words."
