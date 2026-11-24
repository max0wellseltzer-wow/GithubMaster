---
name: "ops-lean"
description: "Token-lean protocols for big multi-session projects: handoffs (seal/handbrief), small startup, focused loading, memory patches, plain-language bridge. Use when the user uses OPS terms."
---

# OPS: operating terms for token-lean work on big projects

Each term below is a short handle for a full protocol. When the user (or a handbrief, memory file or instruction) uses a term, run its protocol. Evidence tags: tested = measured with real Claude tokens or fresh-reader tests (Nov 2026); docs = Anthropic docs; math = derived; untested = reasoned only.

Format: `term | trigger | do | ev`

## Bridge first (how to talk and think)

- Use compressed terms only for memory, handbriefs, notes, logs, data and agent-to-agent transfer.
- Use full plain sentences in the user's language for: reasoning through a problem, any line with two readings, negations, numbers, decisions, and irreversible actions.
- **To the user:** plain words. Use no coined term unless the user used it first, and then write "term (plain meaning)" once.
- Unsure what a term means: re-read its line below. Never guess.
- A retrieval miss is not a language problem: if focuspack misses an answer, raise the budget, don't expand the language.

## Startup budget (bootcap)

Startup material is re-sent on every turn, so one token cut from startup saves about k+1 tokens per k-turn chat.

- Target 1.5k real tokens or less; hard cap 9.3k.
- Admit an item only if it's needed in most chats AND missing it would cause redo. Everything else gets a pathref.
- Default startup = the ~300-token micro pack + the handbrief (600 or less) + a project index (500 or less).
- Skill vs paste: unused, this skill costs only its ~50-token description. Invoked, it puts ~2.3k tokens into history, which is re-sent every later turn. For OPS-heavy chats, paste the micro pack instead of invoking the skill. For occasional use, let the skill load when needed.
- Measured: cutting startup from ~3.5k to ~1.5k raised the combined saving from 26.8x to 34.3x.
- Cheapest format: plain `term=definition` lines. No markdown bullets, no JSON.
- In a reference project, startup at 1.5k gave a 34x combined saving; at 9.3k, only 16x.

## Terms

```
SESSION
rollcost | any long chat | each turn re-sends whole chat; n turns of t tok cost ~t*n^2/2 total. watch it | docs+math
seal | task switch / chat long / before auto context mgmt | write handbrief, start fresh chat | docs+math
handbrief | at seal | <=600 tok: L0 one-line project; Now state+decisions w/ reasons; Changed (wasline); Open (opengate); Files (authfile list); Do not redo (nogo) | tested
onetask | session start | 1 task per chat | docs
batchask | asking user | all questions in 1 message; edit last message, never append correction | untested

MEMORY
coreline | per document | 1 line = key result + status | tested
core | session start | corelines + current state + wasline register; never load core + full memory together (15% duplicate) | tested
wasline | fact changes | "X was Y because Z"; keep forever; blocks revival of dead facts | tested
nogo | attempt fails | "tried X, failed because Y"; read before planning. avoided redo > any compression | untested
patchsave | memory update | send diff, never re-paste whole (138 vs 16.4k tok) | tested
authfile | fact lives in >1 place | 1 authoritative file per fact; elsewhere pathref only | untested
asof | storing changeable fact | date stamp; stale -> recheck before use | untested
heldout | before compressing memory | questions written from raw sources, never tuned on; compress only if score holds | tested

LOADING
diskwhole | big sources | keep whole on disk; never attach all | tested
focuspack | per question, files available | search disk, load top sections verbatim, default budget 2.5k tok: 34/36 at 2.5k > 33/36 w/ full 88.6k > 32/36 at 1k | tested
pathref | citing content | file + short stable section id, not pasted text | untested
depthload | memory reads | L0 always; L1 when deciding; L2 only when quoting | untested
onemap | navigation aid | max 1 topic map; 2nd map dropped score 31 -> 26/36 | tested
quoteor | reading from context | quote line used or answer NOT IN CONTEXT: 0 invented in 36 | tested
fixfront | API sessions | stable first (tools, instructions, memory), question last -> cache read 0.05x; -83% cost at 10 questions | docs+tested

DATA
chartsum | series, shape questions | 784x392 chart + computed summary (min/max w/ dates, means, outliers, change points): 395 vs 22,003 tok | tested
gridimg | exact table, many rows | image, mono 11px, banded rows, <=8 chars per image token: 97.8% exact, ~16x vs csv | tested
headonce | exact table as text | TSV, header once, fixed-point ints w/ stated scale: -47 to -51% | tested
cropshot | screenshot | cost = ceil(w/28)*ceil(h/28)+3; crop + downscale first | tested
runover | data analysis | code computes over files; load results, never raw data | untested

OUTPUT
deltaonly | any reply | only what differs from competent-expert default | untested
diffreply | changing text/code | patch or diff, never full rewrite | untested
sutra | notes, memory, replies | drop articles/copulas/hedges; header scope; ASCII ops; keep negation, numbers, decisions verbatim; ~38% fewer tok | tested

PROJECT
opengate | always | exactly 1 next blocking decision/test + what closes it | untested
isofan | independent subtasks | isolated sub-session/subagent each; only conclusion returns. each helper costs ~65k tok overhead (measured, 3 runs): use only if subtask would add >65k to main context or needs isolation | tested
skeleton | long output | outline first, fill in stages; never one-shot | untested
tagall | any claim | tag tested/docs/untested; upgrade only after measurement | untested
sameq | comparing methods | same questions; "better" needs >=6 one-way disagreements | tested

BOOT
bootcap | building session startup | startup target <=1.5k real tok, hard cap 9.3k; admit item only if needed most chats + missing it causes redo, else pathref | math

BRIDGE
bridge | reasoning / ambiguity / user talk / unsure term | compressed for storage+transfer; native language for reasoning, 2-reading lines, negation/numbers/decisions, first term use "term (gloss)"; to user plain words, no coined term unless user used it first | tested+untested

COINING
coinrule | new term | coin only if uses x (expansion - term tok) > definition tok; name from common tokens, <=3 tok, unique 5-letter prefix; else plain words | math
```

## Handbrief template (seal)

```
L0: <project in one line>
Now: <current state, decisions with reasons>
Changed: <X was Y because Z>
Open: <the one opengate + what closes it>
Files: <where things are; which file is authoritative>
Do not redo: <tried X, failed because Y>
```

## Where savings come from (largest first)

These levers combine for more than their product: about 34x together in a 200-turn reference project, 43x on the API with caching.

1. seal: chat cost grows with the square of its length; sealing every 5-10 turns makes it linear.
2. focuspack: load about 2.5k tokens per question instead of the whole memory.
3. A small startup: every startup token is re-sent on every turn.
4. Data forms (chartsum, gridimg, headonce), patchsave, sutra.
5. The terms themselves: about 20 tokens saved per use. Their real job is triggering 1-4 in one word.

Shavings are worth the most where they're re-sent most: startup first, then early-chat history, then late-chat history, then one-off output.