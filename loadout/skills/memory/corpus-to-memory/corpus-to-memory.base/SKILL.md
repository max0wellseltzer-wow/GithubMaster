---
name: corpus-to-memory
description: Turns a large body of notes, papers or chats into a tested layered memory that fits one chat. Use when the user points at long material and wants it carried across sessions. Asks before each save.
---

# Corpus to memory

Big material does not fit in a chat. This follows the repo's tested method (workshop/vaults/languages/indra-corpus.md):
split and remove duplicates, write a detail layer, write a small always-loaded core, then test the core against
quiz questions. The core and the full memory are both checked with the indra gate.

## Steps

1. Read `{{GHM}}/workshop/vaults/languages/indra-corpus.md` once. Follow its sections in order; do not rebuild its
   method from memory.
2. Prepare (its section 1): count the files and the tokens, and tell the user the counts. Ask: "Prepare the corpus
   this way? (yes or no)". Stop and wait for yes. Write the prepare script the doc describes into the corpus folder.
   It is not kept in this repo, so write it fresh from the doc.
3. Detail layer (section 2): one entry per document, as the doc gives the form. Keep the copy fixed once written.
4. Core (section 3): write `hot.md` with L0 (one line), L1 (current state), the digest and the index. Ask before saving
   it as the user's memory.
5. Check the core and the full memory with the indra gate:
   ```bash
   python -S -B {{GHM}}/loadout/kits/remember/memory/memory.indra/indra_check.py <folder>/hot.md
   ```
6. Test (section 4) with fresh readers and an independent quiz if the user asks for proof. Report the score per layer.
7. Give the report in this shape:

```
CORPUS TO MEMORY
files:    <count>, tokens <count>
documents: <count after duplicates and versions>
core:     <tokens, and the gate result>
quiz:     not run | <score per layer>
saved:    <what was saved, where, and with the user's yes>
```

## Rules

- Ask before each save, including the core and any memory written for the user.
- The indra gate is run on the core. A failing gate is reported, not patched around.
- Say the token count is an estimate when the tokenizer is not the model's own.

## When

Turn a large body of material (notes, papers, chat exports, drafts; hundreds of thousands of tokens) into a tested layered memory that fits in one chat, with a core, a detail layer and a check. Use when the user points at long material and wants it carried across sessions. Asks before each save.
