# Wave 9: sleep, work done when nobody waits

Index and legend: `../19-the-hundred-cards.md`. In a cloud session the results are committed or they are gone
(F10): every piece here writes inside the repo, where the layout allows.

### 081 `sleep.runner`
- asks: what runs when a session ends?
- runs: a SessionEnd hook runs the jobs listed in `config/night.txt`, each under a time limit, and writes one line a job to a log.
- costs: time after the session. No tokens unless a job calls a model, and then it prints the cost.
- rests on: S12; system 8; the night layer (the contract is Max's to approve).
- floor: a failing job never blocks the session's end.
- dies if: the jobs do not finish inside the limit on a real repo.

### 082 `sleep.index`
- asks: are the indexes fresh at the next start?
- runs: a night job rebuilds the trigram index (021) and the definition map (022), only for what card 024 says changed.
- costs: seconds at session end.
- rests on: system 8.
- floor: the index after an incremental rebuild equals a full rebuild, byte for byte.
- dies if: a full rebuild is already under two seconds.

### 083 `sleep.fold`
- asks: what did this session decide?
- runs: a night job reads the transcript for lines marked as decisions and for Max's quoted words, and writes them to the ledger with their commit. No model.
- costs: seconds.
- rests on: system 8; card 002's form.
- floor: every line it writes exists word for word in the transcript.
- dies if: it misses more than half the decisions a reader finds.

### 084 `sleep.brief`
- asks: is the handbrief ready before the next session asks?
- runs: a night job rewrites the handbrief (card 051) from the ledger and the last commit.
- costs: seconds.
- rests on: system 8.
- floor: at most 600 tokens; card 056's check line passes.
- dies if: session 2 costs no less than with a model-written handoff.

### 085 `sleep.cards`
- asks: which questions are asked most of each folder?
- runs: a night job counts the questions kept transcripts asked of a folder and puts the top three, with their answers' line ranges, on its card.
- costs: a few lines a card.
- rests on: bred child `captime`.
- floor: an answer on a card points at lines that exist and are unchanged (card 024).
- dies if: the next sessions ask the same questions anyway.

### 086 `sleep.rent`
- asks: which installed pieces no longer have a receipt?
- runs: a night job re-reads the ledger: a piece whose receipt is older than N days, or was on another sheet label, is proposed for removal, in a list for Max.
- costs: seconds.
- rests on: bred child `ledgeme`.
- floor: it proposes; it removes nothing.
- dies if: every proposal is refused twice running.

### 087 `sleep.preanswer`
- asks: what does every session here ask first?
- runs: a night job finds the commands most sessions run in their first three turns and puts their fresh output in the handbrief.
- costs: counted inside the 600 tokens.
- rests on: S12 (about 5 times less test-time compute, the source's number).
- floor: an output older than the last commit is never shown.
- dies if: the first-three-turn commands do not get fewer.

### 088 `sleep.handoff`
- asks: can the handoff's own form be improved by selection?
- runs: variants of the handoff's form; a cheap fresh reader answers held-out questions from each; the best score a token is kept. It spends model tokens, so it stays in the lab's rules until it has a receipt.
- costs: the readers, printed.
- rests on: bred child `sleeptif`; the EVO harness (death, sex, mutation under honest fitness).
- floor: the questions are held out from the variant's writer.
- dies if: the winner is no better than the starting form on a second, unseen set.

### 089 `recall.walk`
- asks: can an answer two links away be found in one step?
- runs: a walk over graphify's graph from the nodes a question names (Personalized PageRank, a few lines of code); the top nodes' chunks go to the packer.
- costs: one process a question.
- rests on: S14.
- floor: no worse than card 027 on one-hop questions.
- dies if: no better than card 027 on ten two-hop questions.

### 090 `index.bits`
- asks: can a shortlist be reranked by bit counts alone?
- runs: each chunk gets a bit code from hashed word and trigram features (no embedding model; that is the experiment); distance by popcount, compiled, with a fallback.
- costs: a few bytes a chunk.
- rests on: S17 (there the codes come from real embeddings); system 6.
- floor: the right chunk stays in the top 10 where trigram ranking had it.
- dies if: reranking does not move the right chunk up on the frozen questions.
