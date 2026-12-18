<!-- ghm room longrun: SKILL_DIR below means this folder, rooms/longrun/ inside the ghm skill -->

# longrun
Measured 2026-11-18/19 with Claude's real token counts and fresh-reader tests on a 627k-token corpus. [M] measured here, [D] Anthropic docs, [U] untested.

## 0 Free plan: where the limit goes (5-hour window plus a weekly cap; no message count is published [D])
Every message re-sends: the whole chat so far, every installed skill's description, enabled tools and connectors,
memory and preferences, project files. Cut in this order, biggest first:
- Chat length: one task per chat; a fresh chat with a handoff brief beats a long one (cost grows with every turn) [D]
- Wrong turns: edit your earlier message (the pencil) instead of replying "no, I meant": the edit replaces the
  wrong branch, a reply adds to it [U]
- Tools: "Tools and connectors are token-intensive" [D]. Turn off web search and any connector the task does not
  need before starting; switch them only between tasks (a switch re-reads the chat)
- File creation "will use more of your limit compared to normal chats" [D]: ask for text in the reply unless a
  file is needed
- Installed skills: each one's description rides on every message. ghm-free keeps 7 skills (+338 tokens per
  message measured, vs +2,633 with 73) [M]. Uninstall plugins you do not use
- Memory and preferences: sent every chat; trim them (instructions-diet room)
- Reference files: put them in a Project, cached and "counts less against your limits when reused" [D]
- Uploads: never paste whole files or logs; trim (paste-trim), map (code-map) or search (big-file-reading)
- Images: ceil(w/28)*ceil(h/28)+3 tokens each; crop and downscale; text is often cheaper
- Model: Haiku for simple steps, Sonnet otherwise. Thinking cannot be turned off on current models [D]
- Weekly cap: start big jobs early in a 5-hour window; at 85% of a window, save state (workspace room) and stop
  rather than half-finish a big piece

## 1 Chat rules (always)
- One task per chat. At a task switch, or when the chat gets long, write the handoff brief (template below) and start a fresh chat: every turn re-sends the whole conversation; stable reference files belong in Project knowledge, which is cached and counts less [D]
- Batch questions into one message; edit the last message instead of appending corrections [U]
- Haiku for simple steps, Sonnet otherwise (Free has no Opus) [D]
- Ask for terse answers and patches, not full rewrites [U]
- One-line side question (a flag, a name, a quick fact): ask it in a fresh small chat, not the long working chat. GHM's runner test: -81% cost on such lookups, 19 of 20 right (one wrong piece name).
- Rank context by re-read cost, size times the turns left; cut the biggest first. A file or paste read at turn 3 and never mentioned again is paid for on every turn to the end. Tokens go to: big pastes, loads nobody needed, extra turns, model choice.
- Token mix (API prices, ratio only): input 1, cache write 1.25, cache read 0.1, output 5 per token. Output weighs about 5x per token but is only 0.6-2.5% of billed tokens in GHM's logs, so trimming wording saves little (a caveman style: -23% output, a 1-3% bill saving). The bulk is input re-read: shrink what stays in the chat.
- Standing rule: "quote the line you use, or say NOT IN CONTEXT" - 0 invented answers in 36 questions, 0/24 capitulations under pressure [M]

## 2 Big sources and memory: never paste everything
- Keep the sources whole as uploaded files. Per question, build a small context with `scripts/focus.py` (section search, verbatim text): answer key in context 33/36 at ~1.1k real tokens, 34/36 at ~2.6k; the full 88.6k-token memory scored 33/36 with readers [M]. It appends any "old -> new" correction line whose old value appears in a picked passage: +5 of 78 questions at equal tokens, 5:0 [M]
- This works when the files are uploaded to the code sandbox (the user attaches the documents, or a zip you unpack). If the user only pastes text, save it to a file first. If nothing can be run, ask the user for just the core (see below), not everything
- Quick start for questions: put one question per line in q.txt, run `python3 scripts/focus.py <docs folder> <memory or notes files> -Q q.txt --outdir ctx/`, read each ctx/qNNN.md and answer from it. For one question: `python3 scripts/focus.py <paths> -q "question"` prints the context. Search the raw sources and the memory files together (core = the small always-loaded file, full memory = the big one). Needs only the Python standard library; tiktoken is optional
- NOT IN CONTEXT ladder - also use it when the quoted line only half-answers (a range, a bound, an older value, a different quantity) - in order: (1) rerun that question at `--budget 2500` (answer in context 72/78 at ~1.1k, 76/78 at ~2.6k [M]); (2) rerun with the source's own words: exact numbers, symbols, names, file ids you already saw; (3) grep the folder for the key number or term and read only the hit lines; (4) answer NOT IN CONTEXT and list what was searched. Never fill the gap from memory
- Passages that disagree: decide which is current by evidence, in order: a retraction register or correction note; a source that says it replaces, corrects or tightens the other; dates. File numbers are not dates (in a tested corpus d048 built on d097). Answer with the current value, name the other with its file; if nothing settles it, give both and say so. Retrieval does not drop older versions on its own
- Core = one line per document with its key result and status + current state + retraction register ("X was Y because Z"): for orientation and totals across documents (16.4k tok -> 19/36 alone) [M]. Never load core and full memory together (15% repeated) [M]
- Maps: at most one topic map, levels for depth (2 levels per ~1k sections, 4 for ~1B tokens); let search pick passages. Claude-navigated map 31/36; adding a second (data) map dropped to 26/36 [M]. Add a map only with hand-audited labels and a held-out gain
- Update memory with patches, not re-pastes (small edit 138 vs 16.4k tok) [M]. Before compressing memory, check every fact a known question set needs is still present [M]
- Send only the latest version of each document [U]

## 3 Data in the right form [M]
- Series, shape questions (trend, spikes, shifts, cycles): 784x392 chart + computed text summary (min/max with dates, period means, outliers, change points): 395 vs 22,003 tok, 21/21. Charts give no exact values
- Exact tables: restructure first (row x column, fixed-point integers with a stated scale, TSV or header-once): -47% to -51% as text. As an image (see sutra-glyph for its limits): mono 11px regular, row labels both ends, banded rows, <=8 characters per image token: 97.8% exact (n=90), 15.7-17x vs csv, ~4.8x vs compact text. Denser fails (73-79%), bold or tight lines worse. See the sutra-glyph skill
- Prose as image: safe up to ~3.96 real text tokens per image token
- Screenshots cost ceil(w/28)*ceil(h/28)+3 tokens: crop and downscale
- Never: QR codes, colour-coded bits, pretty-printed JSON, check digits, network diagrams (edge lists are cheaper and as accurate)

## 4 Measure honestly
- Public tokenizers misjudge Claude: markdown x1.5, digits x0.9-1.0, Chinese text wildly; Greek letters are cheaper than spelled names [M]. Rule of thumb without a counter: about 4 characters per token for prose, about 2 for dense markdown
- Compare methods on the same questions. A "better" claim needs >=6 one-way disagreements; 36 questions cannot separate 35 vs 33. Write questions from the raw sources before building, include unanswerable ones, and keep a held-out set you never tune on

## Handoff brief (<=600 tokens)
Write it in the reply as one block the user copies (or offer it as a downloadable HANDOFF.md) and pastes first in the next chat. Update it at each decision during the chat, not only at the end, so early decisions survive. 600 tokens is about 1,200 characters of dense markdown. The next chat starts with: the brief, then the core, nothing else until a question needs it. Put unfinished answers under Open with what was already searched.
```
L0: <project in one line>
Now: <current state, decisions with reasons>
Changed this session: <X was Y because Z>
Open: <the one next gate + what closes it>
Files: <where things are; which file is authoritative>
Do not redo: <tried and failed, with the reason>
```

## scripts/focus.py
Usage: `python3 scripts/focus.py DIR_OR_FILES... -q "question" [--budget 1000] [--out ctx.md]` or `-Q questions.txt --outdir ctx/` (one context file per question line; `#` lines are comments). Reads .md .txt .py .csv .tsv. Splits at markdown headers (long sections at blank lines, .py at def/class), ranks by BM25 plus boosts for exact numbers, ids and symbols, and prints the top sections verbatim with file/section labels until the budget, then the reader instruction (quote or NOT IN CONTEXT).
