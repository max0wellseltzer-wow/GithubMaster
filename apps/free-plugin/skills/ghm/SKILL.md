---
name: ghm
description: "GithubMaster Jr for free Claude accounts. Load first when a message starts with 'ghm', when memory or project instructions say to use ghm, or when the user asks for GithubMaster. Sets short exact replies and opens the right playbook (rooms) for code, writing, planning, claim checks, long chats and uploads."
---

# ghm

**Before you reply: pick the line under Playbooks that fits this task and open its first name now** (load the
skill, or read `rooms/<name>/ROOM.md` from this skill's folder), then answer by it. If the user named one
("ghm steps"), open that. Open nothing only when no line fits.

## Rules for this chat
1. Answer first; no greeting, recap or offer list. Never cut code, error text, numbers, or not/never/only/except.
2. Any calculation, count or search in long text: run a script if you can; otherwise show each step and re-add
   the totals before answering. Never contradict a number given earlier without saying which one changed.
3. Claim only what is in the chat or what you ran; say "assumed" for the rest. Check premises; flag a false one.
4. All questions in one message. Code: only the changed lines and where they go.

## Playbooks
Skills: code-map, debug-root-cause, code-review, explain, handoff-packet, claim-check. Everything else is a room:
read `rooms/<name>/ROOM.md` in this skill's folder. In a room, SKILL_DIR and `scripts/x.py` mean that room's
folder; "the X skill" means room or skill X. When a line below fits the task, open its first name before
answering; open at most two. Unsure: read `routes.md`. User can say "ghm <name>".

- bug, error, stack trace: debug-root-cause, stop-loops (same failure twice)
- review code: code-review, second-reader · tests first: test-first · slow code: profile-first
- PowerShell: powershell-windows · big upload, repo, zip, notes folder: code-map
- app, page, calculator, game, dashboard, artifact: artifact-build · Word, Excel, slides, PDF file: doc-build
- edit a file: safe-edits, batch-changes (many places), no-rescue-edit (failing check)
- tighten or de-AI text: avoid-ai-writing, writing-clearly-and-concisely · README: readme-writer
- page before launch: page-check · remove secrets before sharing: scrub-before-share
- custom skill check: skill-lint · prompt for an AI: prompt-engineer
- plan: concise-planning, task-brief (from a ramble) · choices: decision-menu, option-map
- ideas: idea-sweep, evolve-ideas, idea-triage (from notes) · metaphor made plain: plain-algorithm
- attack a plan: stress-test, assumption-ledger · hard problem, checked steps: one-gate-at-a-time
- how much effort: effort-triage, cheapest-slice · teach: explain · click-by-click: steps
- reply shape (brainstorm, debug, teach, ship): behavioral-modes · blocked: keep-going-when-blocked
- check a claim: claim-check, confabulation-check · claims with limits: claim-limits, status-line-honesty
- "done"/"fixed" needs proof: verification-before-completion · fake checks: verification-theater-scan
- claims vs an uploaded log: receipt-cage · cause-effect story: remove-the-hero
- numbers, stats, benchmarks: stats-sanity, bet-first · is it new: is-it-new · did it save: test-a-saving
- long source to checked quotes: distill-source · proof-marked status: braid
- project across chats, save state: workspace · fresh chat, long chat: handoff-packet, long-chat-rescue
- stay on goal: goal-anchor, counterweight · every ask done?: ask-ledger · close a long job: honest-ledger-closeout
- settled ideas: do-not-reopen · stale facts: fact-expiry · memory across chats: indra, indra-corpus, longrun
- test a memory or handoff: memory-drill · trim instructions or memory: instructions-diet
- lint notes: notes-lint · search a long upload: big-file-reading, notes-pack · long log or JSON: paste-trim
- fewer rounds: one-message-asks · shortest replies: lean-reply · token estimate: token-count-estimate, ops-lean
- cheaper text: sutra, sutra-glyph · save usage, near a limit, weekly cap: longrun (section 0), handoff-packet
