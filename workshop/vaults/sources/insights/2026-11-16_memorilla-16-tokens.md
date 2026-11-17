---
type: finding
source: memorilla-16-tokens.txt
sha256: 4b5fd61bbbf3eaaa3e437de8cd93eaa5cb141a40a00ece588eb8aa1fd9101c42
characters: 13549
generated: { by: claude/haiku, at: 2026-11-17T04:19Z }
verified:
---

- Compressing history into a fixed-size memory can keep the general gist while losing exact details, and this loss grows as history grows. Quote: "my guess is that squeezing a whole chat into one vector keeps the general gist but loses the precise details and that information fades as your history grows"

- Compressed memory can invent details that never appeared in the source, so its answers need checking against the original. Quote: "it started making things up"

- Pasting the full history into the prompt gets slower and more expensive as it grows. Quote: "which gets slow and expensive as it grows"

- Similarity-based retrieval can miss a relevant fact that shares no words with the current question. Quote: "a normal search from similar chats wouldn't obviously find it"

- A fixed-size memory keeps answer time roughly flat as history grows, though the number excludes encoding the documents. Quote: "Memorilla's answering time stayed basically flat at around 0.12 seconds"

- Timing claims should include the cost of preparing the memory, not only answering. Quote: "But to be fair, that doesn't include turning all the documents into vectors first."

- Only a small middle module is trained while the language model and embedding model stay frozen. Quote: "the only part that actually gets trained is the small module in the middle"

- Vendor benchmark results may not transfer to data unlike what the system was trained on. Quote: "my madeup chats with Sam were probably just too different from what it had seen before"

- When testing memory, include a control question whose answer is stated plainly, so failures in the harder questions can be separated from a broken pipeline. Quote: "And I also added one easy control question, Sam's sister's name and birthday, which was stated plainly in a single chat."
