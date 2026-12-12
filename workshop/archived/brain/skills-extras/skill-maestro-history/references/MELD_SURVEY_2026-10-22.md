# Meld survey of every skill the Maestro can see (742 skills, 2026-10-22)

Machine pass over every skill's description and meaning line (cards/mechanisms*.jsonl): one row each, so "checked all skills at least briefly" is a receipt, not a claim. `score` = how specific the skill's mechanism is to the Maestro's own work: one point per core operation tag (routing, ranking, selecting, summarizing, composing, verifying, learning), two per word about skills / prompts / sessions / agents in its text (max four), one for a tool, one for a hand-written meaning line. Verdicts: MELD = a tool scoring 6+ (borrow the function); PROTOCOL = a written discipline scoring 6+; LENS = a doc-only lens scoring 6+; CANDIDATE = 4-5 (read if a stage needs it); AUDIENCE = a general-audience voice to borrow; CONTEXT = a harness or environment the Maestro should know; NONE = the skill is about something else (it may still be a PICK on a task; this survey is about melding INTO the Maestro, not about being picked by it). Flags: A audience, C context, P protocol.

Counts: CANDIDATE 268, NONE 244, MELD 203, CONTEXT 11, AUDIENCE 8, LENS 5, PROTOCOL 2, SELF 1

The hand-read pass over MELD / PROTOCOL / LENS / AUDIENCE / CONTEXT is in CROSS_POLLINATION_2026-10-22.md.

| skill | source | tool | score | verdict | stages | flags | why (meaning line) |
|---|---|---|---|---|---|---|---|
| transcript-miner | custom | T | 10 | MELD | LEARN,UNDERSTAND,VERIFY |  | Reads every past conversation in full through digests and fresh readers to audit completeness, recover lost as |
| burn-the-map | custom | T | 9 | MELD | LEARN,VERIFY | P | ignores the plan and extracts only what a log shows was done, then lists unexecuted plan steps and unplanned a |
| cold-replication | custom | T | 9 | MELD | CONDUCT,VERIFY | CP | re-runs a result from its recipe alone, blind to the claimed numbers, and compares afterwards |
| cross-breed | custom | T | 9 | MELD | CONDUCT,LEARN,WEIGH |  | breeds two or more things into an offspring by choosing a fitting reproduction operator and keeps it only if i |
| demand-scan | custom | T | 9 | MELD | CONSIDER,LEARN,VERIFY |  | Counts how many real past requests each tool would have served, revealing unused tools and unmet needs. |
| dream-recombination | custom | T | 9 | MELD | CONDUCT,LEARN |  | Pairs salient terms drawn from two different documents, discards pairs already seen together, and keeps the un |
| effort-relief | custom | T | 9 | MELD | LEARN,VERIFY | C | Runs a library of design and challenge prompts against a system to find ways to reduce repeated effort and str |
| exaptation-finder | custom | T | 9 | MELD | LEARN,UNDERSTAND |  | Indexes every public function across a tool library by signature and docstring so existing parts can be repurp |
| handicap-test | custom | T | 9 | MELD | CONSIDER,VERIFY |  | scores the evidence behind each claim by how costly it would be to fake |
| handoff-pack | custom | T | 9 | MELD | CONDUCT,UNDERSTAND | C | Writes a self-contained briefing so another worker can continue immediately, covering location, limits, rules, |
| kingdom-sweep | custom | T | 9 | MELD | CONSIDER,LEARN | P | mines a concept for ideas by asking structured questions across every domain from living things to stars and s |
| landing-inbox | custom | T | 9 | MELD | CONDUCT,CONSIDER,VERIFY | C | turns many landing requests into one ordered queue, showing the newest head per branch and its current state a |
| living-prompt | custom | T | 9 | MELD | CONDUCT,LEARN |  | turns a request into an editable versioned file, runs it several ways at once, lets each run rewrite it and br |
| max-lexicon | custom | T | 9 | MELD | CONSIDER,LEARN,UNDERSTAND | C | learns a person's own vocabulary and maps their special words to precise meanings with examples |
| memory-prune | custom | T | 9 | MELD | LEARN,VERIFY | CP | Reviews a memory folder and index to list what should be forgotten, with a reason per item, such as dead links |
| momentum | custom | T | 9 | MELD | CONDUCT,LEARN,UNDERSTAND | C | Saves and restores a train of thought across restarts using a thread file and a packet cut from the transcript |
| peer-verify | custom | T | 9 | MELD | LEARN,VERIFY | C | re-derives another worker's numbers and green claims from commands before acting on them |
| petrie-seriation | custom | T | 9 | MELD | CONDUCT,CONSIDER,VERIFY | C | Orders undated versions by shared-content similarity so the most likely sequence emerges. |
| read-as-human | custom | T | 9 | MELD | UNDERSTAND |  | Reads a message for the purpose behind the words and emotional cues the way a good colleague would. |
| receipt-report | custom | T | 9 | MELD | LEARN,UNDERSTAND | CP | Writes a final report answer-first, with a single ledger of done, running, blocked and not-started, every numb |
| retire-a-rule | custom | T | 9 | MELD | LEARN,VERIFY | C | Removes or replaces a rule everywhere it lives by listing every reference first and sorting each into delete,  |
| session-inspiration-packet | custom | T | 9 | MELD | CONDUCT,LEARN,UNDERSTAND | P | Distills a finished session into a few ideas, each tied to the real moment it came from with a lesson and code |
| session-ledger | custom | T | 9 | MELD | CONDUCT,LEARN | C | keeps a record of prompts, results and a resume page so a long session survives restarts or a second worker |
| skill-compose | custom | T | 9 | MELD | CONDUCT,VERIFY | CP | builds a pipeline of modules by type-checking that every input is produced by an earlier step or source |
| skill-finder | custom | T | 9 | MELD | CONSIDER,WEIGH | ACP | Matches a need described in plain words against a library and returns the best-matching tools ranked. |
| skill-maestro | custom | T | 9 | SELF | CONDUCT,CONSIDER,WEIGH |  | Chooses, reads and applies the best combination of tools from a large library to a task laid out as understand |
| skills-index | custom | T | 9 | MELD | CONSIDER,UNDERSTAND |  | generates a grouped catalog of every item with a one-line reach-for-this-when |
| anthropic-skills:google-workspace | synced | T | 8 | MELD | CONSIDER,UNDERSTAND |  | Read this before the first Google Drive, Docs, Sheets or Slides connector call whenever the task creates or ch |
| autotrade-start | custom | T | 8 | MELD | CONDUCT,LEARN | CP | brings a fresh worker up to date from stored files before it touches anything |
| chain-query | custom | T | 8 | MELD | LEARN | C | Verifies a hash-chained ledger and then filters its rows by kind, field pattern, label or time. |
| check-under-concurrent-writers | custom | T | 8 | MELD | CONDUCT | C | Runs a long check while others edit shared files, holding the write lock and snapshotting shared state so peer |
| cold-reader-round | custom | T | 8 | MELD | CONDUCT,CONSIDER,UNDERSTAND |  | The acceptance test for "another instance can execute this plan" - run a round of fresh cold readers over a pl |
| collision-registry | custom | T | 8 | MELD | CONSIDER,LEARN |  | Records each new entry in an append-only list and scores it against all earlier ones, writing down every near- |
| controlled-fire | custom | T | 8 | MELD | LEARN,VERIFY | P | Runs a rigorous-claims protocol that grades every claim, traces every number to a source or computation, and s |
| db-replication-ledger | custom | T | 8 | MELD | VERIFY | C | Compares copies of a versioned keyed store key by key and labels each as same, lagging, ahead or conflicting. |
| diff-patch | custom | T | 8 | MELD | CONSIDER,VERIFY | C | makes a list of line edits between two texts and applies such edits with exact context checks |
| doubt-mind | custom | T | 8 | MELD | VERIFY |  | A discipline of suspecting your own result first, checking magnitudes against the world, and narrowing disagre |
| egregore-mailbox | custom | T | 8 | MELD | CONDUCT,UNDERSTAND | C | Turns many sessions' supporting and refuting posts into one graded collective belief per claim, using each sou |
| forgery-plan | custom | T | 8 | MELD | VERIFY |  | Lists every cheap way a faker could produce the same evidence with no real effect behind it and marks which ar |
| graft | custom | T | 8 | MELD | CONDUCT | C | Attaches a new unproven capability to a proven base's guards so its outputs are checked at the join and cannot |
| heredoc-promoter | custom | T | 8 | MELD | CONSIDER,LEARN |  | Finds repeated snippets typed across sessions by comparing structure, clusters them and shows each cluster to  |
| incubation-card | custom | T | 8 | MELD | CONDUCT,LEARN |  | parks a stuck problem as a dated, hashed card with fresh-eyes questions built from its own open points for lat |
| intrusive-thought | custom | T | 8 | MELD | CONSIDER,LEARN |  | finds phrases recurring across the most separate sections and when each first and last appeared |
| key-hit-triage | custom | T | 8 | MELD | CONSIDER,LEARN | C | decides for each key-shaped string in files whether it is a real secret or a fixture, without ever printing it |
| lace-cycle | custom | T | 8 | MELD | CONDUCT,LEARN |  | runs a repeating build cycle that turns records and requests into one proven, connected, tested piece of work  |
| lineage-ledger | custom | T | 8 | MELD | LEARN |  | keeps an append-only birth record of each item's parents, the operation that made it and its trigger |
| machine-eye | custom | T | 8 | MELD | UNDERSTAND,VERIFY |  | Reads text as a parser would, counting tokens, sentence-split disagreements and ambiguous references taken lit |
| mark-recapture | custom | T | 8 | MELD | VERIFY,WEIGH | C | Estimates how many items exist that no searcher found from the overlap between independent searchers' lists. |
| merge-cloud-branch | custom | T | 8 | MELD | CONDUCT,VERIFY | C | evaluates work produced elsewhere and either lands it or hands it back with reasons |
| metaphor-to-algorithm | custom | T | 8 | MELD | CONSIDER |  | Reduces a metaphor-named idea to the plain algorithm it stands for and checks whether the library already has  |
| minimal-genome | custom | T | 8 | MELD | LEARN,WEIGH |  | Computes the smallest set of tools that still serves every stated need using a greedy set-cover. |
| one-ahead-claims | custom | T | 8 | MELD | LEARN,VERIFY | P | Finds outcome claims written before any evidence for them existed in the same turn by scanning transcripts. |
| own-writes-guard | custom | T | 8 | MELD | CONDUCT,LEARN | C | Build test-isolation guards that record only THIS test process's writes at the single write chokepoint (wrap t |
| peacock-tail | custom | T | 8 | MELD | VERIFY |  | audits whether each skill's claims about functions, counts and capabilities match what its code actually offer |
| peer-handoff | custom | T | 8 | MELD | CONDUCT | C | Procedure for working alongside another session on the same repository without overwriting each other's work. |
| pen-run | custom | T | 8 | MELD | CONDUCT,LEARN | CP | Runs one command only while holding an exclusive write lock, releasing it on every exit path and printing a re |
| pollinator-routing | custom | T | 8 | MELD | CONDUCT,CONSIDER |  | Picks which two items to cross next by complementarity, favoring pairs with different jobs but shared neighbor |
| promise-ledger | custom | T | 8 | MELD | LEARN,VERIFY | CP | Lists every commitment made in a transcript and grades each against evidence that it was kept. |
| report-replay | custom | T | 8 | MELD | LEARN,VERIFY | CP | re-runs the commands behind a helper's report to check the claimed counts, files and passes |
| role-rotation | custom | T | 8 | MELD | CONDUCT,WEIGH |  | Cycles each actor through each role in Latin-square rotations and lists pairs that break and irreplaceable act |
| rule-miner | custom | T | 8 | MELD | LEARN,UNDERSTAND | CP | Extracts rule-shaped sentences from many conversations, merges repeats, and counts how often each standing rul |
| scratch-landing-audit | custom | T | 8 | MELD | LEARN,VERIFY | C | Lists temporary workspace files whose content never reached any permanent repository by comparing content hash |
| session-roster | custom | T | 8 | MELD | CONDUCT,UNDERSTAND | AC | Lists running assistant sessions with id, name, folder, last activity status and the exact command to resume e |
| ship-of-theseus | custom | T | 8 | MELD | LEARN,VERIFY |  | Tracks what fraction of a file's original lines survive through its history, following renames. |
| spore-handoff | custom | T | 8 | MELD | CONDUCT,LEARN | C | seals notes and needed files into one portable hashed package for another worker to resume from |
| subagent-preamble | custom | T | 8 | MELD | CONDUCT | C | gives every helper the session's learned rules in one standard block before its task |
| terms-reader | custom | T | 8 | MELD | CONDUCT,UNDERSTAND |  | reads several vendors' terms in parallel against one stated use and holds each reading to a checked format |
| trap-street | custom | T | 8 | MELD | LEARN,VERIFY | CP | plants fake rows in a copy of a dataset so any later copy can be proven derived from it |
| trie-search | custom | T | 8 | MELD | CONSIDER,LEARN |  | Builds a prefix tree over strings for fast autocomplete, exact lookup and ranked completions. |
| windows-port-audit | custom | T | 8 | MELD | CONSIDER,VERIFY | C | Finds platform-specific failures in code written elsewhere, such as encodings, line endings and path handling, |
| access-check | custom | T | 7 | MELD | VERIFY | C | probes what the current worker can and cannot reach right now and lists the blind spots with reasons |
| anthropic-skills:chrome-browser | synced | D | 7 | LENS | CONDUCT,CONSIDER,LEARN |  | Read this skill before the first step that uses Claude in Chrome, the browser extension whose tools are named  |
| anthropic-skills:docx | synced | T | 7 | MELD | CONSIDER |  | Use this skill whenever the user wants to create, read, edit, or manipulate Word documents (.docx) or Word tem |
| anthropic-skills:pptx | synced | T | 7 | MELD | CONSIDER,UNDERSTAND |  | Use this skill any time a .pptx or .potx file is involved in any way — as input, output, or both. |
| attention-residue | custom | T | 7 | MELD | VERIFY |  | finds topics that keep resurfacing in a long record without ever being marked finished |
| attention-tempo | custom | T | 7 | MELD | UNDERSTAND |  | Cuts a conversation into turns, labels each by topic, and measures how time and words were spread across topic |
| blind-spot-sweep | custom | T | 7 | MELD | VERIFY |  | Runs a fixed sweep with receipts for what was missed: open requests, parked items, and unused command families |
| broadcast-spawn | custom | T | 7 | MELD | LEARN,WEIGH | P | makes many cheap candidates at once and keeps only those passing a strict filter, reporting the survival rate |
| built-not-wired | custom | T | 7 | MELD | VERIFY | CP | Checks every built component for proof it is installed, scheduled and actually ran, and labels those built but |
| chess-ladder | custom | T | 7 | MELD | CONSIDER |  | puts many contestants on one rating scale from head-to-head results |
| code-switch-audit | custom | T | 7 | MELD | CONSIDER | C | classifies each shell command in transcripts by which dialect it uses and counts mismatches with the real shel |
| convergence-detector | custom | T | 7 | MELD | CONSIDER |  | finds functions that independently ended up with the same normalised code in different places |
| date-duration-claims | custom | T | 7 | MELD | UNDERSTAND,VERIFY | P | Check the calendar arithmetic in a draft before it goes to the user - a weekday written next to a date that falls o |
| decision-renumber | custom | T | 7 | MELD | LEARN | A | lands branches that each numbered their own ledger rows without editing, losing, or reusing any row number |
| deflated-sharpe | custom | T | 7 | MELD | WEIGH |  | Judges a performance ratio after discounting for how many options were tried, sample length and fat tails. |
| doc-truth | custom | T | 7 | MELD | VERIFY |  | Checks that every command a document shows still matches its script's real flags, sub-commands and self-test c |
| exchange-places | custom | T | 7 | MELD | CONSIDER,VERIFY,WEIGH |  | swaps attribute values between ranked items one at a time to see which attributes decide the order |
| first-person-rewrite | custom | T | 7 | MELD | LEARN,UNDERSTAND,VERIFY |  | Rewrites passive and ownerless claims into first person so the actor is visible, and counts claims nobody owns |
| gray-goo-guard | custom | T | 7 | MELD | CONDUCT | C | scans code for anything that copies or launches itself and caps its replication with a kill switch |
| handback-rescue | custom | T | 7 | MELD | LEARN | C | Recovers a helper's final report from the raw session transcript when the expected report file was never writt |
| hapax-commands | custom | T | 7 | MELD | CONSIDER |  | treats typed shell commands as a corpus of shapes and counts how many occur once, with word-frequency slope an |
| hook-preflight | custom | T | 7 | MELD | VERIFY | C | Checks an automatic guard script's configuration before it goes live, then runs it on harmless and violating e |
| horizontal-transfer | custom | T | 7 | MELD | CONDUCT,CONSIDER,VERIFY |  | Lifts one self-contained function from one module into an unrelated one only after confirming the host provide |
| keep-going-latency | custom | T | 7 | MELD | CONSIDER |  | timestamps each nudge to continue, measures the idle gap before it and classifies why work stopped |
| keys-in-process | custom | T | 7 | MELD | CONDUCT | C | Loads secret credentials from the system's stored settings into one process only, without ever printing or typ |
| kin-selection | custom | T | 7 | MELD | CONSIDER |  | Ranks code modules for improvement by how many others depend on them and share content, weighing benefit again |
| knuth-plass-split | custom | T | 7 | MELD | CONDUCT | C | Cuts a long text file into reader-sized chunks by dynamic programming over break penalties, minimising total d |
| label-blind | custom | T | 7 | MELD | CONSIDER,VERIFY |  | Drops item names, clusters on numeric attributes alone, and scores how well the given labels agree with the cl |
| legacy-view | custom | T | 7 | MELD | CONDUCT,UNDERSTAND,VERIFY |  | Lists what an author leaves behind after leaving, such as artifacts, docs and debts like hard-coded paths and  |
| library-vitals | custom | T | 7 | MELD | UNDERSTAND |  | Reports a skill collection's overall health in one call: counts, failures, routing accuracy, births and deaths |
| loomwright | custom | D | 7 | PROTOCOL | CONDUCT,CONSIDER,WEIGH | CP | Loomwright - CODE type 16 of 16. Its work - skills, prompts and the agent harness - code that shapes how Claud |
| minhash | custom | T | 7 | MELD | CONSIDER | P | estimates set overlap from small signatures and finds near-duplicate pairs without comparing every pair |
| mutation-audit | custom | T | 7 | MELD | VERIFY | C | plants small bugs in a tool in memory and reruns its own tests to report which mutants survive and where tests |
| omori-aftershock | custom | T | 7 | MELD | WEIGH |  | fits a decaying aftershock rate law to the stream of errors following an incident |
| over-the-shoulder | custom | T | 7 | MELD | UNDERSTAND,VERIFY |  | Reads an output as a stranger with no context and lists undefined acronyms, jargon, dangling references and un |
| plant-ledger | custom | T | 7 | MELD | CONDUCT,LEARN,VERIFY | C | Keeps planted-fault specs as a durable manifest and sweeps each in a temp copy of the repo to see which the te |
| process-owner-map | custom | T | 7 | MELD | LEARN | CP | lists running processes and attributes each to an owner by walking up its parent chain |
| projection-check | custom | T | 7 | MELD | CONSIDER,LEARN,VERIFY |  | Finds claims about what others want or believe and marks each as evidenced by a quote or projected by the writ |
| prompt-genealogy | custom | T | 7 | MELD | LEARN |  | traces a theme through a person's past requests as a dated timeline of mentions |
| prove-the-read | custom | T | 7 | MELD | CONDUCT | C | proves a newcomer read all required context in full by logging each chunk's line range, hash and gist, then ch |
| question-not-ruling | custom | T | 7 | MELD | CONSIDER | C | labels each spoken clause as order, question, preference, delegation or fact before recording it as a rule |
| quota-prompt | custom | T | 7 | MELD | LEARN |  | Delivers requests of the form N of each kind exactly, counting each category against its required quantity. |
| raci-view | custom | T | 7 | MELD | VERIFY | C | extracts who decides, does, is consulted and informed per step and flags missing or doubled owners |
| read-as-spec | custom | T | 7 | MELD | UNDERSTAND |  | reads a request with explicit constraints binding to the letter, using intent only to fill gaps and stating ev |
| reading-dial | custom | T | 7 | MELD | UNDERSTAND |  | Lets the requester choose how literally each prompt is read through four modes from strictly literal to loosel |
| reassort | custom | T | 7 | MELD | CONDUCT,LEARN,WEIGH |  | Generates every combination of swapping interchangeable modules between two variants and picks the best by a s |
| record-row-append | custom | T | 7 | MELD | LEARN | C | appends one numbered ledger row with the next free number, shape-checked and pen-verified, with a dry run |
| restriction-matrix | custom | T | 7 | MELD | WEIGH | P | before acting on a request, ranks its possible readings by work needed, burns cheap ones, and builds the most  |
| route-audit | custom | T | 7 | MELD | CONSIDER |  | Tests a search router against itself by querying each item's own pitch and reporting top-1 and top-3 accuracy  |
| rule-text-locator | custom | T | 7 | MELD | LEARN,VERIFY | P | Find the rule-like text inside plans and docs - every line with a binding modal (must, shall, required, forbid |
| rules-binding-audit | custom | T | 7 | MELD | CONSIDER | C | audits rule files rule by rule for who each binds, what enforces it, whether it can be overridden, and duplica |
| scheduled-run-forensics | custom | T | 7 | MELD | LEARN | CP | answers did the scheduled job run and if not why, by reading task state, last result and time limits |
| shapley-tests | custom | T | 7 | MELD | CONSIDER,VERIFY,WEIGH |  | gives each test credit for catching planted bugs by its fair marginal contribution and finds a small covering  |
| signal-fusion | custom | T | 7 | MELD | CONDUCT,WEIGH |  | Crosses two signals into a combined one and keeps it only if it beats both parents. |
| skill-graph | custom | T | 7 | MELD | VERIFY |  | Builds the link network among skills to show which are leaned on, what breaks if one is removed, and which are |
| skill-retire | custom | T | 7 | MELD | LEARN |  | removes one item safely by folding it into a host, archiving the old, moving its tools and repointing referenc |
| skill-sync-audit | custom | T | 7 | MELD | VERIFY |  | Compares multiple copies of a skill library by name and content hash, listing missing, drifted and identical c |
| skills-land | custom | T | 7 | MELD | VERIFY | C | Mirrors a source folder into a repository copy, removing vanished folders, staging, and refusing if secrets ar |
| smuggled-premise | custom | T | 7 | MELD | VERIFY | P | Before calling a text self-contradictory, names the exact sentence supplying the hidden assumption that create |
| tacit-knowledge | custom | T | 7 | MELD | CONSIDER,LEARN,VERIFY |  | Finds actions repeated in a log that no written rule mentions and ranks them as unwritten habits. |
| tilt-meter | custom | T | 7 | MELD | WEIGH |  | measures whether the next decision changes in size after a loss versus a win, with a permutation test |
| time-loop-self-consistency | custom | T | 7 | MELD | LEARN,VERIFY |  | Reruns a frozen method on today's data for dates already logged and compares regenerated predictions with the  |
| toctou-append-audit | custom | T | 7 | MELD | VERIFY | P | finds check-then-append races, stale lock files and name-pattern kills in code that writes to append-only reco |
| transcript-grep | custom | T | 7 | MELD | LEARN | C | searches huge session logs by pattern, streamed per channel, printing matches with context |
| transform-fed-prompts | custom | T | 7 | MELD | CONSIDER |  | splits a fed document into items, collapses duplicates, and ranks candidates by concreteness, action and novel |
| wave-yield | custom | T | 7 | MELD | VERIFY |  | Compares two library snapshots and reports births, deaths and merges to show what survived a culling wave. |
| word-sex | custom | T | 7 | MELD | CONDUCT,CONSIDER,LEARN |  | Breeds two words by crossing them at vowel seams and keeps only pronounceable new offspring. |
| writer-pen | custom | T | 7 | MELD | CONDUCT | CP | A one-writer lock for a shared repository: claim it, gate landings on the claim, release promptly and never fo |
| anthropic-skills:built-in-browser | synced | D | 6 | LENS | CONDUCT,LEARN | C | Read this skill before the first step that uses the built-in browser, the browser pane inside the Claude deskt |
| anthropic-skills:computer-use | synced | D | 6 | LENS | CONDUCT,CONSIDER | C | Read this skill before the first step of any request to do something in an app on the person's own computer (N |
| anthropic-skills:deep-research | synced | D | 6 | LENS | CONDUCT,WEIGH |  | Use this skill when the user's prompt requires (1) researching a topic across multiple sources, comparing opti |
| anthropic-skills:internal-comms | synced | D | 6 | LENS | CONSIDER |  | A set of resources to help me write all kinds of internal communications, using the formats that my company li |
| anthropic-skills:skill-creator | synced | T | 6 | MELD | LEARN | C | Create new skills, modify and improve existing skills, and measure skill performance. |
| apprentice-master | custom | T | 6 | MELD | UNDERSTAND,VERIFY | A | splits a text into what an expert would skip and what a newcomer would still need defined |
| blast-radius-mutation | custom | T | 6 | MELD | CONSIDER,VERIFY | P | Ranks the planted faults that tests missed by how much damage each would allow, worst first, instead of just c |
| blind-men-elephant | custom | T | 6 | MELD | CONDUCT,VERIFY |  | merges several partial accounts of one thing into a union and shows what each source alone saw or missed |
| blocker-provenance | custom | T | 6 | MELD | CONSIDER | CP | Every "X waits on Y", "can't until Y", "starts once Y", "blocked by Y" in a report, plan or status table must  |
| bystander-eye | custom | T | 6 | MELD | UNDERSTAND,VERIFY | P | Compares the affected parties a plan names against a standard list and lists those affected but never mentione |
| calibration-check | custom | T | 6 | MELD | WEIGH |  | tests whether stated probabilities match how often those things actually happen |
| chimera | custom | T | 6 | MELD | CONDUCT,VERIFY |  | fuses three or more parents on purpose and reports clashing assumptions and requirements no part satisfies |
| citogenesis-check | custom | T | 6 | MELD | LEARN,VERIFY | AC | Walks a claim's citation graph down to primary evidence and reports hop counts and claims that only cite each  |
| code-cage | custom | T | 6 | MELD | CONDUCT,LEARN | CP | forces better code by outlawing the obvious implementation and its easy moves before building |
| container-image-instances | custom | T | 6 | MELD | LEARN,VERIFY | CP | Captures a fingerprint of a working environment's versions, settings and variable names so it can be compared  |
| default-mode-wander | custom | T | 6 | MELD | LEARN |  | random-walks a similarity graph of old ideas from a starting point and surfaces distant, much-visited ones wit |
| endosymbiosis | custom | T | 6 | MELD | LEARN,VERIFY | C | pins a copied-in module to its source and checks it against pin and upstream, labelling each file pristine or  |
| error-threshold | custom | T | 6 | MELD |  |  | Computes the copying-error rate above which a master pattern melts into a cloud of mutants and simulates both  |
| evolution-arena | custom | T | 6 | MELD | CONDUCT,LEARN | P | runs generations of candidates through competition, elimination, blending and mutation to improve parameter se |
| finder-tries-counter | custom | T | 6 | MELD | WEIGH |  | Counts every configuration a search evaluated across all result files and deflates the reported best against t |
| flux-balance | custom | T | 6 | MELD | VERIFY |  | Verifies that flow into each internal node equals flow out and locates the nodes that leak or gain. |
| forward-pipeline | custom | T | 6 | MELD | CONDUCT,LEARN,WEIGH |  | runs an honest forward test end to end from frozen spec through unbackdated logging, scoring and sequential st |
| free-association | custom | T | 6 | MELD | LEARN |  | Chains associations from key terms through a word co-occurrence map built from past writing and lists where ea |
| glottochron | custom | T | 6 | MELD | VERIFY,WEIGH |  | dates when two copies of a text split from their shared-line share and a per-day retention rate |
| guard-respect | custom | T | 6 | MELD | CONSIDER | C | when an action is blocked, finds the honest allowed equivalent and detects a retry that merely disguises the b |
| hl9-rules | custom | T | 6 | MELD |  | P | lints a report against fifteen mechanical rules and prints every rule's status so none is skipped silently |
| inner-child | custom | T | 6 | MELD | CONDUCT,UNDERSTAND | P | Reframes a plan or checklist as a game with rules, points, a win condition and a lose condition. |
| interval-merge | custom | T | 6 | MELD |  | C | Merges overlapping ranges, intersects range lists, and finds peak overlap, gaps and covered length. |
| iteration-finder | custom | T | 6 | MELD | CONSIDER,VERIFY | P | groups drafts into document families, reads each version from name or heading, and flags where newest by numbe |
| kruskal-count | custom | T | 6 | MELD |  |  | follows a one-next-item map to find the cycles every walk falls into |
| lens-coverage | custom | T | 6 | MELD | UNDERSTAND,VERIFY |  | counts which viewpoints a review used, groups them and names the viewpoint families never tried |
| list-position-bias | custom | T | 6 | MELD | WEIGH |  | tests whether supposedly free choices were really decided by their position in the list shown |
| lot-acceptance | custom | T | 6 | MELD | WEIGH | P | Computes how many items to spot-check so a batch with some bad ones is caught at set confidence, then bounds t |
| map-vs-territory | custom | T | 6 | MELD | VERIFY |  | Compares numbers that comments and docstrings claim with what the code actually measures and lists drifted cla |
| max-inbox | custom | T | 6 | MELD | CONDUCT,UNDERSTAND | C | Harvests every item waiting on one person from ledgers, plans and mailboxes, drops answered ones, merges dupli |
| metaphor-questions | custom | T | 6 | MELD | UNDERSTAND |  | asks a codebase biological-style questions and answers each with a count or measurement |
| mimicry-trust-guard | custom | T | 6 | MELD | LEARN,VERIFY | CP | Scans a peer's message for sentences that borrow authority, such as a named approval or a decision id, and dem |
| mise-en-place | custom | T | 6 | MELD | CONDUCT,VERIFY | CP | runs a script under an audit hook and lists every resource it reached versus what was declared |
| mullers-ratchet | custom | T | 6 | MELD | CONDUCT,LEARN |  | simulates lineages that irreversibly accumulate defects without recombination and shows mixing repairs them |
| night-shift-tripwire | custom | T | 6 | MELD |  | C | Counts failed actions during unattended runs and, when errors cluster, pauses once and presents a triage table |
| noise-pick-force | custom | T | 6 | MELD | WEIGH | P | tests whether a selection procedure favours certain options even on pure noise |
| novelty-meter | custom | T | 6 | MELD |  | C | Measures whether a generator has run dry by scoring each new candidate's similarity to all earlier ones and tr |
| novice-operator | custom | T | 6 | MELD | UNDERSTAND,VERIFY | P | checks whether a step list can be followed literally by someone with no context, flagging vague verbs and dang |
| numbers-pass | custom | T | 6 | MELD | LEARN,VERIFY | P | Checks that every number in a report appears in the output or receipt it supposedly came from. |
| omniscient-narrator | custom | T | 6 | MELD | VERIFY |  | Tabulates which actor knows which item after each step of a plan and flags steps that use knowledge the actor  |
| open-steps-sweep | custom | T | 6 | MELD | LEARN | CP | Never let the user be the one who remembers what is left. Before you list remaining steps, say anything is don |
| oscillatory-stack | custom | T | 6 | MELD | LEARN | P | Runs and audits a multi-stage research protocol through a cycle log, checking locks, rejection sets, penalties |
| phonotactic-check | custom | T | 6 | MELD | CONSIDER |  | tests whether a new name sounds like the vocabulary it joins using a letter-pair model |
| plain-terms | custom | T | 6 | MELD | CONSIDER,UNDERSTAND | CP | rewrites text so each insider term gets a short plain gloss or is replaced |
| precommit-bundle | custom | T | 6 | MELD |  | CP | runs one fast gate over staged files only, checking for conflict markers, missing test registrations, lint and |
| predict-then-run | custom | T | 6 | MELD | LEARN,WEIGH |  | writes down expected result, confidence and timing before running a check, then compares |
| rashomon | custom | T | 6 | MELD | VERIFY |  | Lines up several accounts of one event as slot-value facts and tabulates where the accounts conflict. |
| recent-writes | custom | T | 6 | MELD | LEARN,UNDERSTAND |  | Lists every file written under a root since a time, skipping caches and personal paths. |
| regen | custom | T | 6 | MELD | CONDUCT,VERIFY |  | regrows a whole from a fragment by applying derivation rules until nothing more can be derived and reports unr |
| replay-recorder | custom | T | 6 | MELD | CONDUCT,LEARN |  | Records calls to outside services into cassettes and replays them so tests run deterministically offline. |
| scope-creep-check | custom | T | 6 | MELD | CONSIDER,VERIFY | CP | compares what was asked with what was done, classifying each action as asked, implied, unasked or forbidden |
| significance-budget | custom | T | 6 | MELD | LEARN,WEIGH |  | keeps a ledger of how much false-alarm allowance each family of tests has spent |
| skeptic-eye | custom | T | 6 | MELD | CONSIDER,VERIFY |  | Grades each claim's strength from evidence markers versus hedges and lists the most confident claims with the  |
| skill-foundry | custom | T | 6 | MELD |  | P | takes a seed idea through ordered gates of validity, novelty, overlap and sourcing before admitting it into th |
| skill-health | custom | T | 6 | MELD |  |  | runs every tool's self-test and checks naming and portability rules across the whole library |
| source-labels | custom | T | 6 | MELD | CONSIDER,LEARN |  | Tags each claim by origin as observed with source, imagined design or deliberate fabrication. |
| spotlight | custom | T | 6 | MELD | CONSIDER,VERIFY |  | Ranks items by one attribute, shows the lit top few and measures how much total weight remains in the dark bel |
| supernova-seed-priors | custom | T | 6 | MELD | LEARN |  | turns every killed or surviving candidate trait into a prior probability for the next generation |
| superposition | custom | T | 6 | MELD | CONDUCT,LEARN |  | Finds the minimal set of out-of-order lines in an append-only log by removing the complement of the longest no |
| swiss-pairing | custom | T | 6 | MELD | CONSIDER,WEIGH |  | runs a Swiss tournament pairing similar-scoring candidates each round without rematches to rank many options c |
| symbiosis | custom | T | 6 | MELD | CONSIDER,VERIFY |  | Before coupling two components, measures who benefits and classifies the relationship as mutualism, commensali |
| terminal-copy-paste | custom | T | 6 | MELD | CONDUCT | AC | Find out how copy and paste ACTUALLY work in the window this Claude Code session runs in on Windows, then tell |
| tree-status | custom | T | 6 | MELD | UNDERSTAND,VERIFY |  | Prints one read-only table of branch, ahead-behind, changes and pointer match for a project and all its sub-re |
| triangle-taste | custom | T | 6 | MELD | WEIGH |  | Tests whether two samples are distinguishable by shuffling them into disjoint triads and counting how often th |
| uncommitted-record-sentinel | custom | T | 6 | MELD | LEARN,VERIFY |  | Compares the lines of append-only records on disk with the saved history and labels each file same, ahead, beh |
| view-from-zero | custom | T | 6 | MELD | UNDERSTAND,VERIFY |  | Lists everything a plan or text presupposes already exists, as if starting from nothing. |
| wardsmith | custom | D | 6 | PROTOCOL | CONDUCT,VERIFY | CP | Wardsmith - CODE type 8 of 16. Its work - safety code that blocks bad actions - hooks, guards, permission gate |
| windows-bypass-fixtures | custom | T | 6 | MELD | VERIFY | C | Attacks a path, host or human check with platform-specific spoofed inputs to find ways around it. |
| additions-only-splice | custom | T | 5 | CANDIDATE | VERIFY | C | inserts a block into a large file at a unique marker and refuses to write unless every old line survives in or |
| anthropic-skills:docs | synced | D | 5 | CANDIDATE | CONDUCT | A | docs (editable docs people share and comment on; the default for any document, named as a doc or not: a docume |
| anthropic-skills:import-memory | synced | D | 5 | CANDIDATE | CONDUCT,CONSIDER,UNDERSTAND | C | Import a memory export from another AI assistant into Claude's memory — conversationally, additively, and with |
| anthropic-skills:pdf | synced | T | 5 | CANDIDATE | CONSIDER,LEARN |  | Use this skill whenever the user wants to do anything with PDF files. |
| anthropic-skills:xlsx | synced | T | 5 | CANDIDATE | CONSIDER | C | Use this skill any time a spreadsheet file is the primary input or output. |
| audience-switch | custom | T | 5 | CANDIDATE | CONSIDER,UNDERSTAND |  | rewrites one text three ways by keeping or dropping sentences per reader type and lists terms each needs expla |
| blame-failure-by-branch | custom | T | 5 | CANDIDATE | CONDUCT,LEARN,VERIFY |  | reruns only failing tests on the base and on each contributing branch alone to tell which branch caused the fa |
| bud | custom | T | 5 | CANDIDATE | VERIFY |  | splits a small self-contained part off a bigger one with a declared seam, valid only if it needs nothing outsi |
| card-build-receipt | custom | T | 5 | CANDIDATE | VERIFY | P | Keep one receipt per built plan card (GTnnn) - the red run (must show failures), the green run (passes, no fai |
| caricature | custom | T | 5 | CANDIDATE | CONSIDER |  | exaggerates each item's standout traits to name its signature features and see how far it sits from its neares |
| chain-reaction-fissile | custom | T | 5 | CANDIDATE | VERIFY |  | measures how a planted fault spreads through a graph of dependent checks with limits on runs and generations |
| claude-api | built-in | D | 5 | CANDIDATE | CONDUCT | C | Reference for the Claude API and Anthropic SDK: model ids, pricing, params, streaming, tool use, MCP, agents,  |
| code-kaleidoscope | custom | T | 5 | CANDIDATE | VERIFY |  | Examines code through many small measurements, each aimed at a bug class that has already bitten, and lists fi |
| code-types | custom | T | 5 | CANDIDATE |  | CP | The front door of the CODE types family - coding split by PURPOSE into 16 kinds (Keelwright strategic foundati |
| commons-grazing | custom | T | 5 | CANDIDATE | LEARN | CP | Blames each memory crunch on the owner who overused a shared resource, from timed snapshots of use per owner. |
| cowork-plugin-management:create-cowork-plugin | plugin cowork-plugin-management | D | 5 | CANDIDATE | LEARN | C | Guide users through creating a new plugin from scratch in a cowork session. |
| crispr-errata-immunity | custom | T | 5 | CANDIDATE | LEARN |  | turns past bug descriptions into patterns that scan new code for the same mistake |
| crowd-view | custom | T | 5 | CANDIDATE | CONSIDER |  | combines many forecasts into a crowd average, measures diversity, and lists individuals who beat the crowd |
| customer-eye | custom | T | 5 | CANDIDATE | CONSIDER,UNDERSTAND,VERIFY |  | Splits a text's claims into what the thing has and what the user gets, reporting the ratio and features lackin |
| dark-matter | custom | T | 5 | CANDIDATE | VERIFY,WEIGH |  | infers the missing hidden factors from patterns left unexplained in the residuals, tested against noise |
| decorative-check | custom | T | 5 | CANDIDATE | VERIFY,WEIGH |  | makes a module prove it beats a flat do-nothing baseline on worlds with planted structure and none |
| downstream-view | custom | T | 5 | CANDIDATE | LEARN |  | lists every later step or function that consumes a target, transitively, with the blast radius as a share of t |
| dream-logic | custom | T | 5 | CANDIDATE | LEARN,WEIGH |  | recombines parts of sentences into new statements and keeps only those bridged by co-occurrence elsewhere |
| escape-proof | custom | T | 5 | CANDIDATE | CONSIDER | C | catches commands whose backslashes or paths will be mangled in transit and suggests the safe route |
| extractor-coverage | custom | T | 5 | CANDIDATE | CONDUCT |  | Find the lines a regex or line-pattern extractor silently skipped in a human document - every line containing  |
| fascination-forge | custom | T | 5 | CANDIDATE | LEARN,VERIFY,WEIGH |  | turns a hunch into a detector that must catch a planted effect, stay quiet on nothing, then survive a gauntlet |
| fdr-control | custom | T | 5 | CANDIDATE | WEIGH | P | corrects for testing many hypotheses at once by controlling the fraction of false discoveries |
| ferryman | custom | D | 5 | CANDIDATE | CONDUCT,CONSIDER,UNDERSTAND | CP | Ferryman - CODE type 13 of 16. Its work - make code work on another OS, platform, language or environment. |
| fog-of-war | custom | T | 5 | CANDIDATE | VERIFY |  | marks which parts of a record are freshly observed versus stale or never seen |
| fork-audit | custom | T | 5 | CANDIDATE | LEARN,VERIFY |  | After a run, compares what was pre-declared with what was executed and lists every change in data, filters, me |
| gate-registry | custom | T | 5 | CANDIDATE | VERIFY | P | Counts a check as armed only after recorded proof it passes clean input and fails a planted fault, invalidated |
| golden-rule | custom | T | 5 | CANDIDATE | UNDERSTAND |  | Swaps actor and receiver in every action sentence and flags actions you would reject if done to you. |
| heaps-saturation | custom | T | 5 | CANDIDATE | WEIGH |  | tells whether a stream of findings is still yielding new kinds, estimating how many kinds exist and chance the |
| hostile-caller-pass | custom | T | 5 | CANDIDATE | VERIFY |  | reads an interface the way a cheating caller would, looking for known attack patterns like substring id matche |
| hr-diagram | custom | T | 5 | CANDIDATE | CONSIDER |  | plots items on two properties, fits their normal band and flags those far above or below it |
| land-a-change | custom | T | 5 | CANDIDATE | CONDUCT | CP | A fixed ritual that tests, lints, checks, commits, pushes and updates pointers so a change lands cleanly and r |
| leitner-recheck | custom | T | 5 | CANDIDATE | LEARN | C | re-verifies standing claims on a spaced schedule, moving passes to longer gaps and failures back to tomorrow |
| light-cone | custom | T | 5 | CANDIDATE | VERIFY |  | Proves a value only used information available by its time by rewriting the future and requiring earlier outpu |
| liminal-view | custom | T | 5 | CANDIDATE | CONSIDER |  | treats in-between items such as half-done or blocked as their own category and counts them with oldest age |
| literal-execution | custom | T | 5 | CANDIDATE | UNDERSTAND |  | Reads a request as a contract and checks it was done with the exact verb, object, order and quantity asked. |
| live-root-pollution-guard | custom | T | 5 | CANDIDATE | CONDUCT | C | Snapshots live records before and after a test or script and fails on any change, running scripts against a fr |
| lysogen-guard | custom | T | 5 | CANDIDATE | VERIFY |  | plants dormant checks beside a pipeline that stay quiet until their trigger appears then go red |
| macro-lens | custom | T | 5 | CANDIDATE | CONSIDER |  | profiles one item on every numeric attribute as a percentile of the population and flags where it is extreme |
| mailbox-post | custom | T | 5 | CANDIDATE | CONDUCT | C | posts a note to a shared channel only after checking its header fields and that it contains no secret |
| mate-choice-ranker | custom | T | 5 | CANDIDATE | CONSIDER,WEIGH |  | Ranks candidates by the hardest test each passes in an ordered ladder of tests, stopping each at first failure |
| mda-importance | custom | T | 5 | CANDIDATE | CONSIDER,WEIGH |  | ranks input features by how much out-of-sample accuracy drops when each is shuffled, with probe features for c |
| metamorphose | custom | T | 5 | CANDIDATE | CONDUCT |  | Moves an artifact through ordered lifecycle stages keeping its identity, refusing skipped or reversed steps. |
| minimax-regret | custom | T | 5 | CANDIDATE | VERIFY,WEIGH |  | chooses among actions when the future scenario is unknown by comparing regret, worst-case and expected rules s |
| model-confidence-set | custom | T | 5 | CANDIDATE | WEIGH |  | Returns the set of models not significantly worse than the best, with p-values, using a block bootstrap on a l |
| module-rent | custom | T | 5 | CANDIDATE | LEARN | P | charges each check or guard rent in catches over use periods and labels it paying, expiring, or evict-worthy |
| mohs-scratch | custom | T | 5 | CANDIDATE | CONSIDER |  | Orders tests by hardness from which planted bugs each catches, flagging dead tests that kill nothing and tests |
| negative-capability | custom | T | 5 | CANDIDATE | CONDUCT,WEIGH |  | Holds two contradictory hypotheses open and lists the statistics and extra data that would separate them. |
| null-calibration-certificate | custom | T | 5 | CANDIDATE | WEIGH | P | Gives a test method a stored certificate of its false-positive rate on no-effect data, keyed to its code hash  |
| occultation-gaps | custom | T | 5 | CANDIDATE | CONSIDER |  | tells one shared outage hiding many series apart from separate private gaps on a common time grid |
| pass-anatomy | custom | T | 5 | CANDIDATE | VERIFY,WEIGH | P | gives each apparent success the same ablations as matched no-effect runs and measures what share of fake succe |
| past-self | custom | T | 5 | CANDIDATE | VERIFY |  | Compares a current statement with an older one on the same subject and measures changes of stance, dropped top |
| pbo-overfit | custom | T | 5 | CANDIDATE | WEIGH |  | Estimates the chance the best-performing option in a past test lands below median on fresh data by resampling  |
| periscope | custom | T | 5 | CANDIDATE | CONDUCT,CONSIDER,VERIFY |  | finds each blocker in a text and ranks the cheapest probe that would see past it |
| physarum | custom | T | 5 | CANDIDATE | LEARN |  | designs a network by growing flow-carrying links and letting unused ones wither, as slime mold does |
| playbook-from-results | custom | T | 5 | CANDIDATE | CONDUCT,CONSIDER,UNDERSTAND |  | Turns research findings into a ranked, fully specified list of actions with evidence level, data source and co |
| pov-core | custom | T | 5 | CANDIDATE | CONSIDER |  | supplies the shared loader, helpers, result record and probe corpus that a family of viewpoint tools all use |
| prion-guard | custom | T | 5 | CANDIDATE | CONSIDER |  | Scans for a bad pattern and raises an outbreak alarm only when it has spread across several files. |
| projection-shift | custom | T | 5 | CANDIDATE | CONSIDER,VERIFY |  | builds the same composite score under several normalizations and measures how much the ranking and leader chan |
| rank-lens | custom | T | 5 | CANDIDATE | CONSIDER,VERIFY,WEIGH |  | Replaces values by ranks and checks whether each conclusion survives without the raw magnitudes. |
| read-as-brief | custom | T | 5 | CANDIDATE | UNDERSTAND | C | Reads a request as a creative brief, leading with the goal while keeping every hard limit written in it bindin |
| read-as-code | custom | T | 5 | CANDIDATE | UNDERSTAND |  | reads a request like a compiler: each clause a statement with exact verbs, numbers and scope, nothing inferred |
| red-queen | custom | T | 5 | CANDIDATE | LEARN,VERIFY |  | Coevolves two competing populations, such as strategies and adversarial tests, with a hall of past champions t |
| riffle-check | custom | T | 5 | CANDIDATE | VERIFY |  | verifies a merged append-only file keeps every source's lines in order with nothing dropped |
| safe-bulk-edit | custom | T | 5 | CANDIDATE | CONDUCT |  | Rules ensuring any scripted change affecting many places cannot corrupt code or spread to unrelated files. |
| scar-to-rule | custom | T | 5 | CANDIDATE | CONSIDER,LEARN,UNDERSTAND |  | Turns the record of past mistakes into rules with mechanisms, counting failure classes and finding mistakes fi |
| scratch-clean | custom | T | 5 | CANDIDATE | LEARN | C | deletes only files the session itself created using one scoped command |
| second-person-mirror | custom | T | 5 | CANDIDATE | CONSIDER,UNDERSTAND |  | Rewrites each sentence as a direct instruction to the reader and scores whether someone could act on it. |
| self-attacking-referee | custom | T | 5 | CANDIDATE | VERIFY,WEIGH | P | makes any judge measure its own false-alarm rate and power on fake data shaped like the real case before its v |
| sharpe-diff | custom | T | 5 | CANDIDATE | VERIFY,WEIGH |  | tests whether one return-to-risk ratio is really higher than another's on the same dates, using their correlat |
| signal-vetting | custom | T | 5 | CANDIDATE | CONSIDER,WEIGH |  | Vets candidate predictors against future outcomes with correlation by horizon, an overlap-corrected t-statisti |
| simhash | custom | T | 5 | CANDIDATE | CONSIDER | P | fingerprints text so similar texts get fingerprints a few bits apart, with an index to find near matches quick |
| slip-detector | custom | T | 5 | CANDIDATE | CONSIDER |  | Finds typos, doubled words and self-corrections and ranks sentences where slips cluster as rushed or loaded. |
| spatch | custom | D | 5 | CANDIDATE | CONSIDER | CP | Spatch - CODE type 11 of 16. Its work - a throwaway prototype to see whether an idea has legs. |
| speciation | custom | T | 5 | CANDIDATE | VERIFY | C | measures how isolated two branches have become by commits apart, days diverged, shared touched files and trial |
| speed-proof | custom | T | 5 | CANDIDATE | VERIFY | A | Makes code faster without changing any answer by declaring the benchmark first, finding where time goes, and p |
| stigmergy | custom | T | 5 | CANDIDATE | CONSIDER,LEARN,WEIGH |  | ranks things by use where each use adds a trace and everything fades over time |
| tip-of-tongue | custom | T | 5 | CANDIDATE | VERIFY |  | finds vague placeholders such as that thing or somehow and suggests what each leaves unnamed |
| traffic-light | custom | T | 5 | CANDIDATE | CONSIDER |  | Colours items red, amber or green by threshold rules per column and writes a status board with colour counts. |
| tribe-view | custom | T | 5 | CANDIDATE | CONSIDER |  | counts we versus they language per sentence with the sentiment attached to each side |
| viewfinder | custom | T | 5 | CANDIDATE | LEARN,UNDERSTAND,VERIFY |  | States the frame of an analysis, what filters and date ranges kept inside and what was cropped out before it b |
| windows-gotchas | custom | T | 5 | CANDIDATE | CONSIDER | C | collects hard-won platform hazards and lints commands for them, running a command only when it is safe |
| winners-curse | custom | T | 5 | CANDIDATE | WEIGH |  | estimates the real spread among candidates and shrinks each toward the average to say what the winner will kee |
| write-ahead-log | custom | T | 5 | CANDIDATE | LEARN | A | Keeps crash-safe state in an append-only log with sequence numbers and checksums, replaying cleanly up to any  |
| ablation-ladder | custom | T | 4 | CANDIDATE | CONDUCT,LEARN |  | removes steps one at a time and keeps each removal that still lets the goal be reached, leaving a minimal set |
| abort-modes | custom | T | 4 | CANDIDATE | CONDUCT,VERIFY |  | Writes and checks a precomputed escape plan for each phase of a risky multi-step operation, with a trigger, un |
| adversary-eye | custom | T | 4 | CANDIDATE | VERIFY |  | lists, for each step of a process, what an attacker could tamper with and which check would catch it |
| alien-anthropologist | custom | T | 4 | CANDIDATE | UNDERSTAND,VERIFY |  | describes rules and repeated habits in a text that are stated without any reason, as outsider field notes |
| amnesia | custom | T | 4 | CANDIDATE | UNDERSTAND,VERIFY | C | Strips away a reader's prior context from a text and scores how well it stands alone, flagging dangling refere |
| an-scoreboard | custom | T | 4 | CANDIDATE | CONSIDER,VERIFY | P | turns rivals' claims into a board where each row is labelled measured, merely stated, or unmeasurable, with so |
| anniversary-view | custom | T | 4 | CANDIDATE | CONSIDER,VERIFY |  | compares the same point in each earlier cycle and ranks the current cycle's start against its predecessors |
| archive-without-bloat | custom | T | 4 | CANDIDATE | LEARN,VERIFY |  | Measures how much permanent weight a merge would add versus keeping only the wanted files, then picks merge or |
| atavism-check | custom | T | 4 | CANDIDATE | LEARN,VERIFY | C | Finds deliberately deleted material that later reappeared by replaying history and counting each line's presen |
| backtest-verdict | custom | T | 4 | CANDIDATE | WEIGH |  | turns a trial's returns, costs and all search attempts into one promote-or-reject verdict with failing reasons |
| backup-witness | custom | T | 4 | CANDIDATE | LEARN,VERIFY |  | Uses old backup snapshots as an independent notary, re-hashing files and proving live append-only records stil |
| balance-scale | custom | T | 4 | CANDIDATE |  |  | weighs listed upsides against downsides with intensity weights and reports which side tips |
| base-rate-view | custom | T | 4 | CANDIDATE | WEIGH |  | Combines how common something is with a test's hit and false-alarm rates to give the true chance a positive si |
| beginners-eye | custom | T | 4 | CANDIDATE | UNDERSTAND,VERIFY | A | grades each sentence's difficulty and lists the unexplained terms a newcomer would hit in order |
| benford | custom | T | 4 | CANDIDATE | WEIGH |  | Checks whether the leading digits of a set of numbers follow the expected skewed pattern, flagging data that l |
| bias-mirror | custom | T | 4 | CANDIDATE | CONSIDER,VERIFY |  | scans a text for word markers of many thinking biases and lists hits with the counter-move and biases not seen |
| blink-comparator | custom | T | 4 | CANDIDATE | VERIFY | CP | flips between two versions of a document and flags every claim whose number or wording changed |
| boundary-view | custom | T | 4 | CANDIDATE | CONSIDER,WEIGH |  | Collects the borderline cases near a cutoff and counts how many decisions would flip if the cutoff moved sligh |
| brittle-test-audit | custom | T | 4 | CANDIDATE | VERIFY | CP | Finds over-fitted tests by applying changes that should not matter, such as reordering or renaming, and seeing |
| brood-parasite-check | custom | T | 4 | CANDIDATE | CONDUCT,VERIFY | P | Plants one marked bad record in a temporary copy of a job's input and checks whether the job's guards catch it |
| call-time-collaborators | custom | T | 4 | CANDIDATE | CONDUCT,VERIFY | C | Finds functions whose default dependency is frozen at definition time so replacing it later has no effect, and |
| camera-obscura | custom | T | 4 | CANDIDATE | LEARN,UNDERSTAND |  | Reconstructs what inputs a system must have seen by working backwards from its outputs alone. |
| candidate-then-gate | custom | T | 4 | CANDIDATE | CONSIDER,WEIGH | P | links records across noisy sources by first proposing generous matches then rejecting look-alikes with strict  |
| card-truth-check | custom | T | 4 | CANDIDATE | CONDUCT,CONSIDER |  | Run a plan's build card (a `### GTnnn:` section of C:\Autotrade\plans\PLAN.md, or any plan in that form) again |
| chain-the-queue | custom | T | 4 | CANDIDATE | CONDUCT |  | Starts the steps waiting on a long job as one automatic chain and keeps doing useful work meanwhile instead of |
| child-why-chain | custom | T | 4 | CANDIDATE | LEARN,VERIFY |  | Follows a claim's own because-clauses level by level until the reasoning goes circular or unsupported. |
| clean-slate | custom | T | 4 | CANDIDATE | UNDERSTAND |  | Masks the proposed solution's words inside a requirement and restates the requirement without them, scoring ho |
| clone-check | custom | T | 4 | CANDIDATE | VERIFY |  | proves a copy matches its source by fingerprinting both over probes so drift or incomplete copying is caught |
| code-review | built-in | D | 4 | CANDIDATE | VERIFY,WEIGH | C | Review the current diff, or a PR number, branch or path, for correctness bugs at a given effort level; --comme |
| command-tour | custom | T | 4 | CANDIDATE | LEARN,VERIFY |  | runs dozens of real invocations of a command-line tool, logs every friction a person would hit, and turns each |
| competitor-eye | custom | T | 4 | CANDIDATE | CONSIDER |  | sorts assets into easy-to-copy versus hard-to-copy and names the weakest defence |
| compound-interest-edges | custom | T | 4 | CANDIDATE |  |  | Counts only confirmed results from a ledger, combines them equally into a compounding growth line, and sizes t |
| concept-card | custom | T | 4 | CANDIDATE | CONSIDER,VERIFY |  | lints structured idea cards so each assumption is tagged with a deciding test and cards that force no code are |
| content-store | custom | T | 4 | CANDIDATE | LEARN |  | stores bytes under their own hash so identical content is kept once and every read re-checks integrity |
| copula-dependence | custom | T | 4 | CANDIDATE | VERIFY,WEIGH |  | Measures how two series move together in extremes beyond one correlation number, comparing tail co-movement to |
| cost-to-whom | custom | T | 4 | CANDIDATE | CONSIDER,UNDERSTAND |  | Tabulates the costs and benefits a text assigns to each named party and names who pays the most net. |
| council-of-views | custom | T | 4 | CANDIDATE | UNDERSTAND,VERIFY |  | runs several viewpoint lenses on one subject and tallies which elements are agreed, contested, or ignored |
| counterfactual-view | custom | T | 4 | CANDIDATE | UNDERSTAND,VERIFY |  | splits each cause-effect claim into cause and effect and writes the what-if-absent twin |
| counterparty-view | custom | T | 4 | CANDIDATE | UNDERSTAND,VERIFY |  | Names who takes the other side of each claim or transaction and why they would, plus what turnover pays them. |
| cowork-plugin-management:cowork-plugin-customizer | plugin cowork-plugin-management | D | 4 | CANDIDATE |  | C | Customize a Claude Code plugin for a specific organization's tools and workflows. |
| cross-cutting-check | custom | T | 4 | CANDIDATE | CONDUCT,VERIFY |  | Checks that each row of an ordered record only cites ids defined above it and reports citations of things not  |
| cross-repo-reuse | custom | T | 4 | CANDIDATE | CONSIDER,LEARN,UNDERSTAND |  | List every place one Autotrade project reaches into another project's internals - imports of private _names or |
| dataviz | built-in | D | 4 | CANDIDATE |  |  | Before any chart, graph, plot, dashboard or data visualisation in any medium: form heuristic, colour formula,  |
| dead-lane-check | custom | T | 4 | CANDIDATE | LEARN,VERIFY | C | looks up whether an idea was already tested and killed before spending effort re-running it |
| dead-reckoning-cone | custom | T | 4 | CANDIDATE | WEIGH |  | Compares a running record step by step against the confidence cone its own registration predicted, versus a ze |
| depth-in-the-nooks | custom | T | 4 | CANDIDATE | VERIFY |  | Checks that every listed item of a plan section has its detail line, flagging missing detail and unsupported n |
| depth-of-field | custom | T | 4 | CANDIDATE | CONSIDER,VERIFY |  | sorts each sentence into on-topic, nearby or off-topic by its overlap with the stated question |
| dutch-angle | custom | T | 4 | CANDIDATE | CONSIDER,VERIFY |  | shifts and scales inputs by constants and checks which outputs respond in proportion, stay put, or distort |
| epigenetic-switch | custom | T | 4 | CANDIDATE |  | C | changes behaviour by overlaying switchable marks on an untouched base that children inherit |
| epiphany-log | custom | T | 4 | CANDIDATE | LEARN,UNDERSTAND |  | Applies several viewpoints to a subject and logs each time a viewpoint flips the plain verdict, with before an |
| equivalence-probe | custom | T | 4 | CANDIDATE | CONSIDER |  | Before writing a test to kill a planted bug, probe whether the plant can change behaviour at all - load the or |
| event-stacking | custom | T | 4 | CANDIDATE | UNDERSTAND,WEIGH | C | Aligns a series on every time an event fired and averages the windows before and after to reveal a faint commo |
| evidence-only | custom | T | 4 | CANDIDATE | LEARN,UNDERSTAND |  | Deletes every sentence that carries no number, source or measurement and shows the surviving skeleton and the  |
| expert-eye | custom | T | 4 | CANDIDATE | VERIFY |  | Flags hand-waves a sharp expert reviewer would challenge, such as hedges and unquantified comparisons, and wri |
| falsifier-view | custom | T | 4 | CANDIDATE | VERIFY |  | Writes for each claim the concrete observation that would refute it and flags claims nothing could refute. |
| fast-path-proof | custom | T | 4 | CANDIDATE | LEARN,VERIFY |  | Proves that a shortcut giving quick answers matches the slow full computation, including when its stored data  |
| fewer-permission-prompts | built-in | D | 4 | CANDIDATE |  | C | Scan transcripts for common read-only Bash and MCP calls and add a prioritised allowlist to .claude/settings.j |
| figure-eight | custom | T | 4 | CANDIDATE | CONSIDER,LEARN |  | alternates between two views of the same material repeatedly until nothing new is added |
| figure-ground | custom | T | 4 | CANDIDATE | UNDERSTAND,VERIFY |  | Splits sentences into subject and background and counts which entities are always foreground and which only ev |
| filter-sensitivity | custom | T | 4 | CANDIDATE | VERIFY,WEIGH | P | reruns one verdict across a grid of inclusion thresholds and labels it fragile if significance depends on the  |
| finish-everything | custom | T | 4 | CANDIDATE |  | P | lists every request made, demands evidence each is done, and keeps working while any is open |
| fisheye | custom | T | 4 | CANDIDATE | UNDERSTAND,WEIGH |  | views a series through a lens that magnifies recent points and compresses old ones, comparing it to the flat v |
| fission | custom | T | 4 | CANDIDATE |  |  | Splits one workload into two balanced, independently viable halves and says honestly when it cannot be split. |
| folklore-event-test | custom | T | 4 | CANDIDATE | WEIGH |  | Compares outcomes at the times a folk rule says something happens against matched random times with a permutat |
| forget-the-name | custom | T | 4 | CANDIDATE | CONSIDER,UNDERSTAND |  | replaces names with placeholders and separates judgments that keep their evidence from those resting on who sa |
| forward-score | custom | T | 4 | CANDIDATE | LEARN,WEIGH |  | Registers a frozen prediction rule with a hash, logs forecasts only forward in time, and scores them out-of-sa |
| framing-detector | custom | T | 4 | CANDIDATE | CONSIDER,UNDERSTAND |  | counts gain versus loss wording per sentence and rewrites each in the opposite frame with percentages compleme |
| freeze-frame | custom | T | 4 | CANDIDATE | LEARN,VERIFY |  | shows a dated table as it was known at one moment, hiding everything stamped later |
| fugue-verifier | custom | T | 4 | CANDIDATE | VERIFY | P | Runs two independent checks of one claim and compares every shared number within tolerance, reporting agreemen |
| funhouse-mirror | custom | T | 4 | CANDIDATE | CONSIDER,VERIFY |  | scales each weight of a scoring rule up and down and lists which conclusions survive each distortion |
| future-self | custom | T | 4 | CANDIDATE | UNDERSTAND,VERIFY |  | Lists a plan's irreversible steps and deferred costs and phrases them as regrets next week and next year. |
| genre-shift | custom | T | 4 | CANDIDATE | CONSIDER,VERIFY | P | rewrites a note into a template of another form and lists the empty slots and leftover sentences |
| gestalt | custom | T | 4 | CANDIDATE | CONSIDER,UNDERSTAND |  | Groups items or points by closeness, similarity and continuity and reports the wholes that emerge under each g |
| gradable-acceptance | custom | T | 4 | CANDIDATE |  | C | checks every acceptance line in a plan is decidable by a script rather than a vague judgment |
| granularity-switch | custom | T | 4 | CANDIDATE | VERIFY |  | regroups step changes into blocks of different sizes and tests whether conclusions hold across grains |
| hac-forward | custom | T | 4 | CANDIDATE | WEIGH |  | scores a forward record by its continuous returns with a trend-robust test statistic and an honest p-value |
| hac-regression | custom | T | 4 | CANDIDATE | WEIGH |  | Fits linear relationships with standard errors corrected for overlapping, persistent and clustered data so sig |
| horizon-line | custom | T | 4 | CANDIDATE | CONDUCT,CONSIDER |  | separates plan steps that fall within the next decision horizon from those beyond it by parsing time words |
| hot-hand-runs | custom | T | 4 | CANDIDATE | WEIGH |  | Tests whether hits and misses come independently or in streaks by counting runs against their exact expected m |
| hyperloglog | custom | T | 4 | CANDIDATE | LEARN,WEIGH |  | estimates how many distinct items a huge stream contains using a few kilobytes, with duplicates never inflatin |
| ic-decay | custom | T | 4 | CANDIDATE | WEIGH |  | measures how well a signal ranks later outcomes at each lag and reads its peak and half-life |
| immune-memory | custom | T | 4 | CANDIDATE | CONSIDER,LEARN |  | Learns a normal range, flags outliers as foreign, and remembers seen outliers so repeats are recognized rather |
| indicator-parity | custom | T | 4 | CANDIDATE | VERIFY |  | Aligns a re-implemented calculation with a reference export bar by bar and issues a certificate of maximum dif |
| inflate | custom | T | 4 | CANDIDATE | VERIFY |  | expands each because-step into its reason, conclusion and the unstated bridging premise |
| infrared | custom | T | 4 | CANDIDATE | CONSIDER,WEIGH |  | ranks items by recency-weighted activity heat and shows where heat and raw frequency disagree |
| inner-critic | custom | T | 4 | CANDIDATE | VERIFY |  | writes the sharpest question aimed at each claim's weakest spot |
| johari-sort | custom | T | 4 | CANDIDATE | CONSIDER,VERIFY |  | Sorts claims by stated confidence versus verified evidence to expose blind spots where confidence outruns proo |
| juvenile-form | custom | T | 4 | CANDIDATE | LEARN,VERIFY |  | Steps back through history to find the oldest version that still passes today's checks. |
| keelwright | custom | D | 4 | CANDIDATE | CONDUCT,UNDERSTAND | CP | Keelwright - CODE type 1 of 16. Its work - strategic, long-lived code that many things will stand on - core li |
| lag-audit | custom | T | 4 | CANDIDATE |  |  | Measures how many steps a smoothed signal runs behind real events and whether that delay is worth the smoothin |
| lane-resurrection | custom | T | 4 | CANDIDATE | VERIFY |  | Rechecks which ruled-out ideas have grown stale because data, tests or known errors changed since the verdict, |
| last-one-standing | custom | T | 4 | CANDIDATE | CONSIDER,WEIGH |  | eliminates items round by round on their weakest criterion and records the survival order |
| lens-carousel | custom | T | 4 | CANDIDATE | UNDERSTAND,VERIFY |  | Runs a fixed cycle of sibling viewpoints on one subject and diffs their findings, showing unique findings and  |
| life-stage | custom | T | 4 | CANDIDATE | CONSIDER,VERIFY |  | classifies an idea as egg, larva, pupa or adult from counted maturity markers and lists what is missing |
| lru-cache | custom | T | 4 | CANDIDATE | LEARN | C | keeps a bounded store that evicts the least recently used entry with optional expiry and hit statistics |
| lsystem-grow-structure | custom | T | 4 | CANDIDATE | CONDUCT,LEARN |  | Grows a folder-scaffold plan by repeatedly applying rewrite rules to a tiny starting string. |
| magicians-force | custom | T | 4 | CANDIDATE | VERIFY,WEIGH |  | Audits whether a supposedly random selection is really free or secretly steered by testing it under many seeds |
| maintainer-eye | custom | T | 4 | CANDIDATE | CONSIDER,UNDERSTAND |  | Scores each function from a future maintainer's seat using magic numbers, length, nesting and hardcoded paths. |
| means-ends-swap | custom | T | 4 | CANDIDATE | UNDERSTAND,VERIFY |  | links plan steps by shared nouns then flips means and ends to find steps serving nothing or unmotivated |
| merkle-tree | custom | T | 4 | CANDIDATE | LEARN,VERIFY | C | Builds a hash tree over data blocks to get one fingerprint, prove a block's membership cheaply and find which  |
| metamorphic-test | custom | T | 4 | CANDIDATE | VERIFY | A | tests a function with no known right answer by transforming the input and checking how the output must relate |
| mirror-image | custom | T | 4 | CANDIDATE | VERIFY |  | Negates each claim in a text and flags claims whose opposite the text gives no evidence against. |
| mood-lens | custom | T | 4 | CANDIDATE | UNDERSTAND,WEIGH |  | Rereads each claim under optimistic and pessimistic priors and lists conclusions whose verdict flips with the  |
| mutation-forge | custom | T | 4 | CANDIDATE | LEARN |  | Evolves a configuration by mutation and selection, keeping a child only if fitter, with a guard against overfi |
| negotiation-table | custom | T | 4 | CANDIDATE |  |  | Extracts each party's position, interest and fallback from text and computes the zone of agreement when numeri |
| night-vision | custom | T | 4 | CANDIDATE | CONSIDER,WEIGH |  | stabilizes faint small-sample rates by shrinking them toward a pooled rate and shows how ranks move |
| outside-in | custom | T | 4 | CANDIDATE | UNDERSTAND,VERIFY |  | views a module only through its public functions and lists behaviour a caller cannot see or control |
| outside-view | custom | T | 4 | CANDIDATE | WEIGH |  | Pulls a case estimate toward its reference-class average according to how well past estimates predicted outcom |
| outsider-council | custom | T | 4 | CANDIDATE | UNDERSTAND,VERIFY |  | scores a subject against concern lists from unrelated trades to find what each outsider would find missing |
| panorama | custom | T | 4 | CANDIDATE | UNDERSTAND,VERIFY | C | stitches adjacent windows or paragraphs into one wide view and scores the seams where neighbors fail to join |
| pareidolia-check | custom | T | 4 | CANDIDATE | WEIGH |  | Counts apparent patterns in a series and in shuffled copies to give each detector's false-pattern rate. |
| paste-receipt | custom | T | 4 | CANDIDATE |  |  | reports first what arrived in a paste: size, first and last line, short hash, and any sign of truncation |
| per-capita | custom | T | 4 | CANDIDATE | CONSIDER,VERIFY |  | divides each column by every other as a denominator and reports how rankings and the leader change |
| peripheral-vision | custom | T | 4 | CANDIDATE | UNDERSTAND,VERIFY |  | Lists what sits at the margins of a text, such as parentheticals, footnotes and last lines, that a center-firs |
| phase-fold | custom | T | 4 | CANDIDATE |  |  | folds a series on a candidate period and overlays cycles to get the average cycle shape and variance explained |
| plugin-authoring | built-in | D | 4 | CANDIDATE |  | C | Make a mod: a change to Claude's own interface or behaviour, a panel, status line, toast, slash command or hoo |
| polyploid | custom | T | 4 | CANDIDATE |  |  | runs a computation in several redundant copies and combines them by median or majority so one wrong copy canno |
| pre-register | custom | T | 4 | CANDIDATE | CONDUCT,LEARN |  | freezes a hypothesis, pass bars and scoring code in the permanent record before any result exists |
| precursor-scan | custom | T | 4 | CANDIDATE | LEARN,WEIGH |  | Starts from the biggest outcomes and looks back to see which signals fired more often beforehand, after removi |
| pressure-marker | custom | T | 4 | CANDIDATE |  |  | finds urgency words, exclamation runs and capitals per sentence and shows where pressure falls on a decision |
| presupposition-scan | custom | T | 4 | CANDIDATE | VERIFY |  | Extracts words that take background claims for granted and states the claim each one assumes. |
| priming-detector | custom | T | 4 | CANDIDATE | VERIFY,WEIGH |  | measures how far early-mentioned concepts carry into later sentences versus a same-frequency baseline |
| quiet-window | custom | T | 4 | CANDIDATE |  | CP | Computes whether a heavy job can run now by modelling when scheduled firings keep the machine busy. |
| quorum-sense | custom | T | 4 | CANDIDATE |  | P | triggers an action only when enough independent voices agree, abstaining below the threshold and on empty vote |
| rack-focus | custom | T | 4 | CANDIDATE | UNDERSTAND,VERIFY |  | Re-reads the same sentences focusing on one subject then another and lists which claims stay, drop or appear. |
| random-lens | custom | T | 4 | CANDIDATE | LEARN,UNDERSTAND |  | draws viewpoint lenses at random with a seed, runs them on one subject, and keeps the most surprising finding  |
| receipt-vault | custom | T | 4 | CANDIDATE | LEARN | CP | seals the exact inputs a published number used with hashes and copies so it can be verified later |
| regulator-eye | custom | T | 4 | CANDIDATE | UNDERSTAND,VERIFY |  | Finds claims that would trip compliance language such as guarantees or unlabelled hypotheticals and rates seve |
| reproduce-before-rejudge | custom | T | 4 | CANDIDATE | VERIFY | P | Re-judges a saved result with a new method only after first proving the original method still reproduces the s |
| reproductive-strategy | custom | T | 4 | CANDIDATE | LEARN,WEIGH | P | decides how to generate candidates (clone, cross, broadcast many, refine few) by simulating each against a mov |
| research-spine | custom | T | 4 | CANDIDATE | CONDUCT,WEIGH | P | Composes findings into believable ones through a ground-truth store, a broad candidate generator, a precision  |
| reverse-telescope | custom | T | 4 | CANDIDATE | UNDERSTAND |  | Shrinks a worry by sizing one item against several larger wholes it belongs to, as shares and ranks. |
| rewind | custom | T | 4 | CANDIDATE | WEIGH |  | plays a series backwards and tests whether it rises slowly and falls fast or the reverse, against a shuffle nu |
| rhythm-sense | custom | T | 4 | CANDIDATE |  |  | Measures a text's sentence-length cadence, its variation, longest monotone run and alternation rate. |
| run | built-in | D | 4 | CANDIDATE |  |  | Launch and drive this project's app to see a change working: run, start, screenshot, confirm a change works in |
| schedule | built-in | D | 4 | CANDIDATE |  | C | Create, update, list, or run scheduled cloud agents (routines) that execute on a cron schedule |
| scorched-earth | custom | T | 4 | CANDIDATE | CONDUCT,CONSIDER |  | Assumes everything is gone and ranks rebuild order by how many other things each item unblocks, flagging cycle |
| screener-ask | custom | T | 4 | CANDIDATE | CONSIDER,UNDERSTAND | A | maps a question about screens, layouts, stock groupings or crypto to the right command and how to read its ver |
| second-source | custom | T | 4 | CANDIDATE | CONSIDER,VERIFY |  | cross-checks a data source against an independent one and names each disagreement pattern like split, bad prin |
| sediment | custom | T | 4 | CANDIDATE | LEARN,VERIFY |  | Keeps an append-only layered record where depth encodes age and detects gaps in history between layers. |
| seed-crystal-playbook | custom | T | 4 | CANDIDATE | LEARN |  | Grows one template play into a whole family by every combination of its parameter axes, each with a stable id  |
| sequel-view | custom | T | 4 | CANDIDATE | CONDUCT,VERIFY |  | walks past a plan's last step to list second-order consequences and unused products |
| shibboleth | custom | T | 4 | CANDIDATE |  | C | Verifies another copy holds the same file by challenging it to hash random byte ranges with a fresh nonce, wit |
| shortest-path | custom | T | 4 | CANDIDATE |  |  | finds the cheapest route through a weighted network and the nodes along it |
| signal-nulls | custom | T | 4 | CANDIDATE | WEIGH |  | gives a signal an honest significance verdict with autocorrelation-robust statistics, multiplicity bars, cost  |
| squash | custom | T | 4 | CANDIDATE | CONSIDER,UNDERSTAND |  | Compresses text to a word budget by keeping the highest-weight content words and reports which sentences and n |
| squint | custom | T | 4 | CANDIDATE | CONSIDER,UNDERSTAND |  | blurs a series heavily and names its big shape as up, down, U, cap or flat |
| staged-secret-scan | custom | T | 4 | CANDIDATE |  |  | Scans exactly what is about to leave the machine for key shapes and secret patterns before pushing. |
| steelman | custom | T | 4 | CANDIDATE | CONSIDER,UNDERSTAND |  | Extracts an opposing text's claims, strips strawman and overreach, and rebuilds the strongest version from the |
| strip-adjectives | custom | T | 4 | CANDIDATE | LEARN,UNDERSTAND |  | Removes adjectives and adverbs from a text and reports the factual content left per sentence and the most deco |
| submodule-since-last-look | custom | T | 4 | CANDIDATE | LEARN,VERIFY |  | Keeps the last seen position per repository and prints only newer changes across all of them without altering  |
| subtext | custom | T | 4 | CANDIDATE | CONSIDER,UNDERSTAND |  | maps indirect requests and politeness forms to the plain directive each implies |
| sunk-cost-check | custom | T | 4 | CANDIDATE | LEARN,WEIGH |  | Judges open work only on remaining cost versus expected remaining value, ignoring effort already spent, and fl |
| survivorship-view | custom | T | 4 | CANDIDATE | VERIFY,WEIGH |  | Estimates the unseen part of a sample cut off below a threshold using a truncated normal and reports the bias  |
| swap-cause-effect | custom | T | 4 | CANDIDATE | UNDERSTAND,VERIFY |  | writes the reversed arrow for each cause-effect claim and grades whether the reversal is plausible |
| swiss-cheese | custom | T | 4 | CANDIDATE | VERIFY | P | Takes a faults-by-gates catch matrix and lists faults no gate catches, redundant coverage and the leanest gate |
| symmetry-variants | custom | T | 4 | CANDIDATE | UNDERSTAND,VERIFY |  | Creates swapped, flipped and tense-shifted versions of each sentence and reports which are unchanged and which |
| synesthesia | custom | T | 4 | CANDIDATE | CONSIDER,UNDERSTAND |  | maps numbers to quantile words and sentences to numeric feature vectors, reporting a word melody and standout  |
| telephoto-compression | custom | T | 4 | CANDIDATE | UNDERSTAND,WEIGH |  | bins a series by geometric age to show how distance in time squashes differences between far items |
| telescope | custom | T | 4 | CANDIDATE | UNDERSTAND |  | Reduces a long text or series to its top few coarse features seen from far away. |
| test-a-condition | custom | T | 4 | CANDIDATE | WEIGH |  | A disciplined procedure for testing whether a stated rule or indicator condition truly works across many items |
| tests-json-registrar | custom | T | 4 | CANDIDATE | LEARN |  | Registers, renames, lists stale and retires test ids in a registry the safe way through the existing registrat |
| tilt-shift | custom | T | 4 | CANDIDATE | UNDERSTAND,WEIGH |  | Keeps the middle of a series sharp, trims or blurs both ends, and tests whether the conclusion depends on the  |
| timeframe-ladder | custom | T | 4 | CANDIDATE | VERIFY |  | Reruns a signal at several coarser time resolutions and scores how consistently it agrees across scales. |
| token-thrift | custom | T | 4 | CANDIDATE | CONDUCT,LEARN |  | spends nothing not needed: answer first, check data can answer, drop unrequested actions |
| topo-sort | custom | T | 4 | CANDIDATE | CONDUCT |  | orders a dependency graph into a valid sequence, parallel waves and critical path, naming the cycle if impossi |
| trapsetter | custom | D | 4 | CANDIDATE | CONSIDER,VERIFY | CP | Trapsetter - CODE type 5 of 16. Its work - tests and checks whose job is to fail when something is wrong. |
| triage | custom | T | 4 | CANDIDATE | CONSIDER,WEIGH |  | treats the highest-priority cases first under a hard capacity cutoff and defers the rest |
| trompe-l-oeil | custom | T | 4 | CANDIDATE | VERIFY |  | Detects results that only look like success, such as constant outputs, placeholder values, echoed inputs, stub |
| unit-swap | custom | T | 4 | CANDIDATE | CONSIDER,UNDERSTAND |  | Finds numbers with units in a text and converts them into time, money or other units to make them felt. |
| unobservables | custom | T | 4 | CANDIDATE | CONSIDER,VERIFY |  | separates claims no available data can answer such as future, intentions or universals from observable ones |
| update-config | built-in | D | 4 | CANDIDATE |  | C | Configure the Claude Code harness via settings.json: hooks for automated behaviours, permissions, env vars, ho |
| vanishing-point | custom | T | 4 | CANDIDATE | CONDUCT,WEIGH |  | Finds the single dependency every end step in a plan converges on and every bottleneck step. |
| vantage-rotation | custom | T | 4 | CANDIDATE | UNDERSTAND,VERIFY |  | rotates a subject through six standpoints such as goal, assumption, opponent and past and reports which are em |
| veil-of-ignorance | custom | T | 4 | CANDIDATE | UNDERSTAND,WEIGH |  | Scores each option without knowing which position you will hold, reporting the fairest worst-case choice and w |
| venture-kill-clock | custom | T | 4 | CANDIDATE |  |  | parses each project's test and kill clauses into deadlines and lists those overdue with no verdict |
| vestigial | custom | T | 4 | CANDIDATE | LEARN,VERIFY |  | Finds structure that still exists but has not been used within a recent window as removal candidates. |
| view-from-the-end | custom | T | 4 | CANDIDATE | CONDUCT,VERIFY |  | starts from a plan's goal and back-chains the preconditions each earlier step must supply, listing unmet and o |
| view-saturation | custom | T | 4 | CANDIDATE | CONSIDER,LEARN |  | tracks the new findings each extra viewpoint adds and stops when the yield flattens |
| write-only-log | custom | T | 4 | CANDIDATE | VERIFY |  | scans code for every file written to and flags logs that nothing ever reads |
| add-a-dimension | custom | T | 3 | NONE | VERIFY |  | Splits every pairwise trend by each extra attribute and reports where the overall direction is the opposite of |
| adf-test | custom | T | 3 | NONE | WEIGH |  | Tests whether a series keeps pulling back toward a fixed level or wanders freely, using the right non-normal c |
| alert-forge | custom | T | 3 | NONE | VERIFY |  | Decides whether alarm rules may go live by checking allowed keys, required limits and proof that each rule fir |
| anamorphosis | custom | T | 3 | NONE | UNDERSTAND |  | Reweights averages of items by a chosen weight and reports how far each average moves and which item holds the |
| anchoring-detector | custom | T | 3 | NONE | WEIGH |  | measures whether later estimates cluster near the first number mentioned more than chance would allow |
| anneal | custom | T | 3 | NONE | LEARN |  | Searches for a best setting by accepting some worse moves early and gradually refusing them, so the search esc |
| antifragile | custom | T | 3 | NONE | CONSIDER |  | Tells whether an outcome gains from shocks, is hurt by them, or is indifferent, by measuring the curvature gap |
| api-probe | custom | T | 3 | NONE | LEARN | C | Tries an unknown outside service with real calls to learn its true behavior and limits, then saves one trimmed |
| apoptosis | custom | T | 3 | NONE | LEARN |  | retires a component only after it fails health checks several times in a row, tolerating one-off blips |
| assayer | custom | D | 3 | CONTEXT | LEARN | CP | Assayer - CODE type 7 of 16. Its work - research code that answers a question honestly - backtests, measuremen |
| autocatalysis | custom | T | 3 | NONE | CONSIDER |  | Classifies how a quantity grows, stable, steady, exponential or accelerating, to catch a self-feeding runaway  |
| beginner-steps | custom | T | 3 | AUDIENCE | UNDERSTAND | A | Answer a "how do I..." question about a computer task (copy and paste, open a program, find a file, change a s |
| bid-ask-trade | custom | T | 3 | NONE | LEARN |  | Keeps a paper trade record where entry and exit reasons are hashed before opening and the buy-sell spread is c |
| birds-eye | custom | T | 3 | NONE | CONDUCT |  | draws the dependency map of a plan or code showing roots, endpoints, hubs and loops |
| black-litterman | custom | T | 3 | AUDIENCE | WEIGH | A | Blends market-implied starting expectations with personal opinions weighted by confidence to produce adjusted  |
| blend-compose | custom | T | 3 | NONE | VERIFY |  | checks a settings table against a typed schema and rejects unknown or misspelt entries with suggestions |
| blend-law | custom | T | 3 | NONE | VERIFY |  | Declares an algebraic rule that a combining operation must obey and checks it on many seeded random inputs. |
| blockchain-decisions | custom | T | 3 | NONE | LEARN |  | Seals a table of rulings with a chained hash fingerprint so any later tampering with a row is detectable, with |
| bloom-filter | custom | T | 3 | NONE | LEARN | C | answers whether an item was seen using tiny fixed memory, never missing a seen item but sometimes falsely sayi |
| bokeh | custom | T | 3 | NONE | WEIGH |  | Removes the influence of all other columns from a pair and shows whether their correlation survives and which  |
| bootstrap-ci | custom | T | 3 | NONE | WEIGH |  | puts an error range on any statistic by resampling the data many times |
| branch-followup-scan | custom | T | 3 | NONE | VERIFY | CP | Reads what a work branch's own notes admit is unfinished and turns each admission into a checklist item to ver |
| branch-harvester | custom | T | 3 | NONE | VERIFY | C | checks every unmerged line of work against the main line to see which content is already there, moved, changed |
| capillary | custom | T | 3 | AUDIENCE | CONSIDER | A | Divides a limited supply among competing demands by satisfying the smallest needs fully first and sharing the  |
| cartogram | custom | T | 3 | NONE | UNDERSTAND |  | Redraws items with area proportional to an importance weight rather than one-per-item, reporting which are inf |
| caste-split | custom | T | 3 | NONE | CONDUCT |  | splits parallel work by role: many workers only compute and read, one writer applies every write |
| caustics | custom | T | 3 | NONE | CONSIDER |  | Finds the points where many paths or arrivals pile up into a concentrated hotspot versus spreading diffusely. |
| chain-fork-guard | custom | T | 3 | NONE | VERIFY | C | before merging, finds append-only records both sides extended and classifies each as forked, rewritten or one- |
| changepoint | custom | T | 3 | NONE | WEIGH |  | finds the single most likely point where a series' average shifts and how much variance that split explains |
| claim-status-labels | custom | T | 3 | NONE | VERIFY | P | checks every research claim row carries an access label and an evidence status consistent with each other |
| closing-line-value | custom | T | 3 | NONE | WEIGH |  | Scores bets by whether the price taken beat the final market price after removing the bookmaker margin, with a |
| cointegration | custom | T | 3 | NONE | WEIGH |  | Tests whether two wandering series stay tied together by regressing one on the other and checking that the lef |
| confabulation-check | custom | T | 3 | NONE | VERIFY |  | flags every because-explanation that cites no number, file or named test |
| conserve-check | custom | T | 3 | NONE | VERIFY |  | Proves a transformation kept the quantities it must not change, such as row count or total, and names any that |
| consistent-hash | custom | T | 3 | AUDIENCE | CONSIDER | A | assigns keys to nodes on a ring so adding or removing one node moves only a small fraction |
| convex-hull | custom | T | 3 | NONE | CONSIDER |  | Computes the smallest outer boundary enclosing a set of 2-D points and tests whether a point lies inside it. |
| convolve-signals | custom | T | 3 | NONE | VERIFY |  | builds one consensus series from two independent feeds, marking prints disputed when the gap exceeds a robust  |
| count-min-sketch | custom | T | 3 | NONE | LEARN | C | Counts how often each item appears in a huge stream with a fixed-size table that never undercounts and bounds  |
| cov-shrinkage | custom | T | 3 | NONE | WEIGH |  | builds a stable, invertible co-movement matrix from short histories by pulling noisy estimates toward a simple |
| crace | custom | D | 3 | AUDIENCE | UNDERSTAND | ACP | Crace - CODE type 14 of 16. Its work - human-facing output - CLIs, HTML pages, reports, dashboards. |
| creole-from-two-tongues | custom | T | 3 | NONE | CONSIDER |  | Parses two different rule-writing notations into one shared structure so either style can express the same rul |
| cross-date | custom | T | 3 | NONE | LEARN |  | dates an undated stretch of a series by sliding it along a dated master series and scoring the best fit |
| crossmatch | custom | T | 3 | NONE | VERIFY |  | Pairs events from two time-stamped streams one-to-one by nearest time within a tolerance, listing unmatched ev |
| crystallize | custom | T | 3 | NONE | CONSIDER |  | Grows a connected region outward from a seed, absorbing compatible neighbors until reaching an incompatible bo |
| cumulative-view | custom | T | 3 | NONE | UNDERSTAND |  | running-totals a series and finds the shortest window containing most of the gain and the givebacks |
| dark-frame | custom | T | 3 | NONE | WEIGH | P | Subtracts the timing of an empty call from candidate timings before believing a speedup, reporting each functi |
| data-intake | custom | T | 3 | NONE | LEARN |  | checks a batch of incoming rows, stores it immutably with an audit trail, and makes re-runs duplicate-safe, qu |
| declared-count | custom | T | 3 | NONE | VERIFY |  | Makes a reader reproduce a count declared in a file header or halt, catching silently dropped records. |
| deep-time | custom | T | 3 | NONE | UNDERSTAND |  | Reports what fraction of available history the current window covers and how many regimes preceded it. |
| defocus | custom | T | 3 | NONE | UNDERSTAND |  | swaps specifics for category tokens to expose the bare skeleton of an argument |
| dendro | custom | T | 3 | NONE | CONSIDER |  | reads a history of fat and lean periods against the series' own baseline and finds the longest drought |
| devils-advocate | custom | T | 3 | NONE | VERIFY |  | Finds each conclusion sentence and writes a tailored counter-argument using its own cause, number or subject,  |
| dial-sweep | custom | T | 3 | NONE | CONSIDER |  | classifies a response curve from a parameter sweep by shape, best setting, edge position and width of the near |
| diauxie | custom | T | 3 | NONE | CONSIDER |  | Detects two-phase growth with a pause in between, distinguishing a rise-plateau-rise from one uninterrupted cl |
| diffuse-rank | custom | T | 3 | NONE | CONSIDER |  | Scores nodes in a network by importance that spreads from seeds along links, so nodes pointed to by important  |
| distance-ladder | custom | T | 3 | NONE | WEIGH |  | propagates uncertainty through a chain of estimates where each step feeds the next and adds error |
| double-exposure | custom | T | 3 | NONE | VERIFY |  | overlays two periods or halves of one record and highlights what differs between them |
| drawdown-stats | custom | T | 3 | NONE | UNDERSTAND |  | Computes the downside numbers of a value curve: deepest fall, time spent below peak, recovery time and risk-ad |
| egg-lay | custom | T | 3 | NONE | CONDUCT | CP | freezes a thing's spec now with a hash and a hatch condition so it is built only later when conditions are met |
| entanglement | custom | T | 3 | NONE | VERIFY |  | Declares pairs of values that must stay linked and checks a state for any broken link. |
| entropy-meter | custom | T | 3 | NONE | CONSIDER |  | measures how spread out or concentrated a distribution is and flags extremes of one-bucket dominance or total  |
| epistasis-scan | custom | T | 3 | NONE | WEIGH |  | finds which switches or parameters only work in combination, estimating every main effect and pairwise interac |
| erase-the-center | custom | T | 3 | NONE | UNDERSTAND |  | Finds the most central keyword of a text and removes it to show what the text rests on. |
| erosion | custom | T | 3 | NONE | WEIGH |  | detects a slow steady drift buried in noise with a rank-based trend test |
| escape-velocity | custom | T | 3 | NONE | WEIGH | P | Measures how small a change in inputs would have flipped a rule's decision, in units of each input's typical m |
| event-time | custom | T | 3 | NONE | CONSIDER |  | resamples a series by amount of activity instead of clock time, making a new bar each time cumulative change c |
| evt-tail | custom | T | 3 | NONE | WEIGH |  | Measures how fat the extreme tail of losses really is and estimates extreme-event magnitudes at rare probabili |
| ewma-vol | custom | T | 3 | NONE | WEIGH |  | computes a recency-weighted volatility using only past data, with a lagged copy safe for sizing without look-a |
| fake-secret-sentinels | custom | T | 3 | NONE | VERIFY |  | writes leak tests using long distinctive fake secrets so absence checks cannot pass or fail by chance, and lin |
| feed-poller-add | custom | T | 3 | NONE | CONDUCT |  | gives a step-by-step recipe for adding a new data poller that obeys the server's refresh hints |
| feed-revision-rate | custom | T | 3 | NONE | VERIFY |  | Measures how often a data source later changes values it already published, by the age of the value. |
| fermi-estimate | custom | T | 3 | NONE | WEIGH |  | estimates a total as a product of uncertain low-high factors, propagating ranges and showing which factor domi |
| fixation-point | custom | T | 3 | NONE | VERIFY |  | finds the term a text keeps returning to and compares it with its stated topic |
| flash-forward | custom | T | 3 | NONE | VERIFY |  | Extends trends to a future horizon and flags the first step where the projection becomes absurd. |
| flatland | custom | T | 3 | NONE | VERIFY |  | collapses a table into group averages and compares correlations before and after to show patterns that appear, |
| foreign-advice-triage | custom | T | 3 | CONTEXT |  | C | Sort another AI's pasted advice (a Gemini or ChatGPT toolkit, a "pip install these", a table of free data sour |
| foreshortening | custom | T | 3 | NONE | WEIGH |  | measures how recency inflates the apparent importance of near items versus the full history |
| founder-effect | custom | T | 3 | NONE | WEIGH |  | recomputes a statistic after dropping the earliest data to see whether the conclusion hangs on the start |
| garch-vol | custom | T | 3 | NONE | WEIGH |  | fits a model where calm and turbulent spells cluster and forecasts how fast turbulence fades |
| gated-divergence | custom | T | 3 | NONE | VERIFY | P | computes price gaps between two markets only for pairs confirmed as matches, with time alignment, fees, stalen |
| generator-funnel | custom | T | 3 | NONE | LEARN |  | Counts at which filter stage each generated candidate first died, showing where the candidates are lost. |
| gravity-cluster | custom | T | 3 | NONE | CONSIDER |  | Groups items by mutual pull of weight over squared distance, binding strongly attracted ones and surfacing lon |
| gut-check | custom | T | 3 | NONE | CONSIDER |  | Scores each sentence's emotional charge against its factual markers and sorts text into feeling, fact, mixed a |
| half-life | custom | T | 3 | NONE | WEIGH |  | weights things by age using exponential decay and computes what remains or when a value falls to a floor |
| heartbeat-ledger | custom | T | 3 | NONE | VERIFY |  | Compares a scheduled job's run times to its declared time grid and reports on-time, late and every missing slo |
| heat-shimmer | custom | T | 3 | NONE | WEIGH |  | adds tiny noise to a series many times and lists which features wobble as unstable |
| heritability | custom | T | 3 | NONE | WEIGH | C | splits variation in results into configuration, environment, interaction and noise with a two-way variance ana |
| historian-eye | custom | T | 3 | NONE | VERIFY | C | Dates every claim in a text from its years and date words and flags undated or stale claims. |
| hmm-regimes | custom | T | 3 | NONE | CONSIDER |  | Infers hidden states such as calm versus turbulent from a series using a hidden Markov model with sticky switc |
| hurst | custom | T | 3 | NONE | CONSIDER | C | Estimates whether a series tends to continue, reverse or wander randomly by measuring how its range grows with |
| influence-lens | custom | T | 3 | NONE | VERIFY |  | Finds the few observations a result rests on by recomputing the statistic with each removed and measuring leve |
| inside-view | custom | T | 3 | NONE | WEIGH |  | Builds a bottom-up time estimate by summing step estimates with their uncertainty and naming the steps driving |
| intact | custom | D | 3 | CONTEXT | CONDUCT | CP | Intact - CODE type 6 of 16. Its work - get outside data in correctly - APIs, downloads, feeds, parsers, harves |
| isotonic-calibration | custom | T | 3 | NONE | CONSIDER |  | Maps raw scores to honest outcome rates using a monotone step function fitted to past results and reports impr |
| jury-of-twelve | custom | T | 3 | NONE | CONSIDER |  | has twelve fixed-weight reviewers vote on each claim from its evidence features and flags hung votes |
| k-means | custom | T | 3 | NONE | CONSIDER |  | partitions points into a chosen number of clusters around centroids and scans to pick the cluster count |
| kalman-filter | custom | T | 3 | NONE | WEIGH |  | Estimates a hidden value from noisy readings by blending each new reading according to how uncertain the estim |
| keystone-find | custom | T | 3 | NONE | VERIFY |  | finds the nodes whose removal splits a network into disconnected pieces |
| lagrange-points | custom | T | 3 | NONE | CONSIDER |  | finds the resting points of a small dynamical system and classifies whether each is stable |
| levy-flight | custom | T | 3 | NONE | LEARN |  | searches with mostly short steps and rare long jumps to cover more ground and escape local traps |
| lindy | custom | T | 3 | NONE | WEIGH |  | Estimates how much longer a non-perishable thing will last from how long it has already survived. |
| linkage-map | custom | T | 3 | NONE | CONSIDER |  | Mines history for files that change together and reports co-change counts, conditional odds and clusters of st |
| live-only-edge | custom | T | 3 | NONE | CONDUCT |  | catches bugs that only show against real-world conditions using thin adapters, fake-clock tests and one short  |
| lock-preflight | custom | T | 3 | CONTEXT |  | CP | Before any action that cannot be undone - locking a CONFIRM card, pushing a pre-registration, appending to a c |
| log-lens | custom | T | 3 | NONE | CONSIDER |  | tests on a log scale whether changes are additive or multiplicative |
| long-check-economy | custom | T | 3 | NONE | CONDUCT,VERIFY |  | Never pay for a long check twice - before a 20-to-75-minute project check, run its cheap gates first (ruff, my |
| long-exposure | custom | T | 3 | NONE | UNDERSTAND |  | accumulates a series or ranking over a whole window to show where it dwelt, how far it traveled and net travel |
| loop | built-in | D | 3 | NONE | LEARN |  | Run a prompt or slash command on a recurring interval, or let the model self-pace; for polling, recurring chec |
| map-generalize | custom | T | 3 | NONE | UNDERSTAND |  | simplifies a curve by keeping only vertices that deviate beyond a tolerance and reports the major swing legs |
| marginal-view | custom | T | 3 | NONE | VERIFY |  | switches from levels to step differences and lists where the two views disagree |
| matched-filter | custom | T | 3 | NONE | WEIGH | C | slides a known template along a noisy signal and reports where it fits best and whether it beats the threshold |
| meaning-drift | custom | T | 3 | NONE | VERIFY |  | Applies small word mutations one at a time and tracks wording drift against actual meaning flips from negation |
| measure-first | custom | T | 3 | NONE | LEARN |  | Measures where time or data actually is before optimizing, and looks for bulk or batch routes before fetching  |
| microscope | custom | T | 3 | NONE | UNDERSTAND |  | expands the single densest sentence or most extreme point into its parts, numbers, qualifiers and causal links |
| monte-carlo-paths | custom | T | 3 | NONE | WEIGH |  | resamples a return history into thousands of possible paths and reports spread of end wealth, drawdown, ruin a |
| mx-atlas-row | custom | T | 3 | NONE | LEARN |  | keeps an append-only atlas of concepts where each row is bound to a task and a check, refusing duplicates |
| negative-space | custom | T | 3 | NONE | VERIFY | P | diffs a text against a domain checklist and lists the items it never mentions |
| opponent-lawyer | custom | T | 3 | NONE | VERIFY |  | finds exploitable ambiguity in a rule or contract and writes the hostile reading for each clause |
| order-of-magnitude | custom | T | 3 | NONE | UNDERSTAND |  | rounds every number to its power of ten and lists distinctions that vanish or survive |
| ouroboros | custom | T | 3 | NONE | CONDUCT |  | Builds a dependency graph from text, plan or code and finds circular loops and self-referential definitions. |
| pair-trade-vet | custom | T | 3 | NONE | WEIGH |  | Runs a combined check on two series for a shared long-run link, spread reversion speed and whether reversion e |
| paper-only | custom | T | 3 | NONE | CONDUCT | C | Enforces a hard boundary that code never places real orders or exposes secrets, with going live a separate exp |
| parallax | custom | T | 3 | NONE | UNDERSTAND |  | estimates a hidden object's position from two viewpoints a known distance apart |
| phase-lock | custom | T | 3 | NONE | WEIGH |  | Measures whether two oscillating series keep a constant timing relationship, near one when locked and near zer |
| pinhole | custom | T | 3 | NONE | WEIGH | C | Peeks through many tiny random windows of a subject and measures how stable the impression is across peeks. |
| plant-the-bug | custom | T | 3 | NONE | VERIFY |  | plants bugs one at a time in code to prove the tests can actually go red |
| polarity-flip | custom | T | 3 | NONE | UNDERSTAND |  | flips every evaluative word to its antonym and reports the valence balance before and after |
| position-sizer | custom | T | 3 | NONE | WEIGH |  | Combines volatility target, edge and tail risk into one recommended size from a return history. |
| powers-of-ten | custom | T | 3 | NONE | UNDERSTAND |  | Re-expresses each quantity at several time scales and marks where it crosses from negligible to material. |
| prereg-everywhere | custom | T | 3 | NONE | LEARN | P | Puts a gate in front of every scoring run that refuses to start unless a prior registered plan exists. |
| prism | custom | T | 3 | NONE | UNDERSTAND |  | splits one aggregate number into the contribution of each component with shares and effective contributor coun |
| pruner | custom | D | 3 | CONTEXT | LEARN | CP | Pruner - CODE type 10 of 16. Its work - remove or simplify without changing behaviour - dead code, duplication |
| rank-stats | custom | T | 3 | NONE | CONSIDER |  | computes tie-aware ranks and correlations, returning nothing where the answer is undefined |
| ratchet | custom | T | 3 | NONE | LEARN |  | allows a value to move only one direction, accepting advances and counting rejected regressions against a high |
| rebalance-bands | custom | T | 3 | NONE | VERIFY |  | compares portfolio rebalancing policies such as never, calendar and tolerance bands on turnover, cost and drif |
| redaction | custom | T | 3 | NONE | VERIFY |  | blacks out every number and counts which claims collapse versus still stand |
| refraction | custom | T | 3 | NONE | CONSIDER |  | Computes how a ray bends at a boundary between two media, the critical angle and total internal reflection. |
| regime-split | custom | T | 3 | NONE | WEIGH | P | Evaluates results separately within each market state, with per-state statistics, intervals and a permutation  |
| remove-the-hero | custom | T | 3 | NONE | VERIFY |  | extracts cause and effect claims, deletes the most-cited cause, and tests whether outcomes still have another  |
| resonance | custom | T | 3 | NONE | WEIGH |  | Finds the dominant repeating period of a series through autocorrelation and says whether the rhythm is real. |
| reverse-stress-test | custom | T | 3 | NONE | VERIFY |  | starts from a fixed disaster level and resamples many paths to describe those that reach it |
| riffle-order | custom | T | 3 | NONE | CONSIDER |  | Shuffles a test suite's order repeatedly and classifies each test as stable, victim of another, or polluter. |
| ring-buffer | custom | T | 3 | NONE | LEARN |  | keeps a fixed-size circular window and updates rolling sum, mean, variance, minimum and maximum in constant ti |
| rising-sequences | custom | T | 3 | NONE | WEIGH |  | Audits a shuffle routine against a uniform shuffle on position uniformity and other exact facts. |
| rootmend | custom | D | 3 | CONTEXT | VERIFY | CP | Rootmend - CODE type 3 of 16. Its work - make broken behaviour correct - a bug, a crash, a wrong result. |
| rule-conflict | custom | T | 3 | NONE | VERIFY |  | reads a set of standing rules and reports where they collide or reference retired rules |
| saccade-scan | custom | T | 3 | NONE | CONSIDER |  | builds a scanpath by jumping to the points of largest change and dwelling there |
| season-cycle | custom | T | 3 | NONE | CONSIDER |  | Labels each point of a series as growth, peak, decline or trough from smoothed slope and level, with phase dur |
| seasonality-test | custom | T | 3 | NONE | WEIGH |  | tests whether results differ by calendar bucket with an F test and permutation p-values |
| semantic-fingerprint | custom | T | 3 | NONE | LEARN |  | Hashes a module symbol by symbol on its meaning, ignoring comments and whitespace, so a cache key changes only |
| serial-check-land-queue | custom | T | 3 | NONE | CONDUCT,VERIFY |  | One queue for "check projects P1..Pn one at a time, then land each one whose check passed" on the 4 GB PC - wa |
| shadow-view | custom | T | 3 | NONE | VERIFY |  | lists topics a text dismisses and weighs how much the rest still leans on them |
| share-view | custom | T | 3 | NONE | UNDERSTAND |  | Converts columns to percent of total and measures how concentrated the total is among a few items. |
| shin-devig | custom | T | 3 | NONE | CONSIDER |  | turns bookmaker odds or market prices into fair probabilities by removing the built-in margin with an insider  |
| silence-view | custom | T | 3 | NONE | WEIGH |  | Finds sources whose activity dropped to zero after being active and gives the chance that such a gap is random |
| skip-reason-ledger | custom | T | 3 | NONE | VERIFY |  | counts reasons tests were skipped across runs and flags tests skipped every time and never passed |
| small-multiples | custom | T | 3 | NONE | VERIFY |  | Splits a series into consecutive panels and counts how many agree with the whole-sample direction and level. |
| smell-test | custom | T | 3 | NONE | VERIFY |  | flags too-good-to-be-true markers in a claim such as perfect win rates or huge ratios, with points and the usu |
| sonify | custom | T | 3 | NONE | CONSIDER |  | maps a series to musical pitches and writes a sound file so the data can be heard |
| splicer | custom | D | 3 | CONTEXT | CONDUCT | CP | Splicer - CODE type 9 of 16. Its work - connect existing pieces and land them - merges, wiring, registration,  |
| sprt-sequential | custom | T | 3 | NONE | WEIGH | P | decides whether an effect is real as results arrive one by one using fixed accept and reject boundaries, with  |
| stretch-axis | custom | T | 3 | NONE | UNDERSTAND |  | redraws a series under tight, zero-based and padded axes and measures how visual slope and drawdown height cha |
| symmetry-break | custom | T | 3 | NONE | WEIGH |  | picks exactly one of tied options deterministically, order-independently and fairly across seeds |
| tense-sort | custom | T | 3 | NONE | CONSIDER |  | sorts sentences into past fact, present state or future forecast and flags tense confusion like future certain |
| test-expectation-oracle | custom | T | 3 | NONE | VERIFY |  | derives a test's expected value independently of the code under test and flags magic numbers, tautologies and  |
| textbook-handshake | custom | T | 3 | NONE | VERIFY |  | trusts a numeric tool only after it reproduces published reference values |
| texture-view | custom | T | 3 | NONE | CONSIDER | C | Measures how rough versus smooth a series is per window and labels each window. |
| time-lapse | custom | T | 3 | NONE | UNDERSTAND |  | compresses a long series into a few frames of averages to show the trend hidden in noise |
| triple-barrier | custom | T | 3 | NONE | CONSIDER |  | labels each trade by whichever of profit target, stop-loss or time limit is hit first, scaled to recent volati |
| tunnel-vision-check | custom | T | 3 | NONE | VERIFY | P | Measures how concentrated a text is on one concept and lists the standard topics it never mentions. |
| union-find | custom | T | 3 | NONE | CONSIDER | P | groups items into connected sets by merging same-as pairs and answering which set each belongs to |
| upstream-view | custom | T | 3 | NONE | LEARN |  | Traces what feeds a function or plan step back several levels to its sources and inputs. |
| vacuous-success-audit | custom | T | 3 | NONE | VERIFY |  | catches a command that reports success after doing no work by feeding it empty or missing inputs |
| walk-forward-split | custom | T | 3 | AUDIENCE | CONDUCT | AC | Builds train and test splits for time-ordered data that cannot leak the future, using rolling windows with gap |
| watershed | custom | T | 3 | NONE | CONSIDER |  | splits a series into basins separated by its valleys |
| worms-eye | custom | T | 3 | NONE | VERIFY |  | starts from the lowest step or leaf functions and lists upward what each must assume about everything above it |
| x-ray | custom | T | 3 | NONE | VERIFY |  | shows a text as a claim tree linking each claim to its supports and lists top claims left unsupported |
| zealot-eye | custom | T | 3 | NONE | VERIFY |  | Rewrites each claim into its absolutist form and reports where the exaggerated claim breaks against counter-ev |
| zoom-ladder | custom | T | 3 | NONE | UNDERSTAND |  | views a series at doubling resolutions and lists which features appear or vanish at each level |
| allometry | custom | T | 2 | NONE |  |  | Fits a power law between size and cost and reads the exponent to tell whether doubling size more or less than  |
| almgren-chriss | custom | T | 2 | NONE |  |  | finds the best schedule to execute one big job in slices, balancing cost of rushing against risk of waiting |
| aperture-sweep | custom | T | 2 | NONE |  |  | slides a window size across a range and reports where the conclusion drawn from the data flips |
| artifact-capabilities | built-in | D | 2 | NONE |  | P | Runtime capabilities a published Artifact can use: live data, shared state, viewer identity, files, asking Cla |
| artifact-design | built-in | D | 2 | NONE |  |  | Design guidance and fundamentals for a published Artifact page; load before writing one |
| ascii-sketch | custom | T | 2 | NONE |  |  | draws a series as a text sparkline and small line chart with extremes marked |
| backoff-retry | custom | T | 2 | NONE |  |  | Repeats a failing action with growing, randomized waits and a cap, giving up or pausing calls entirely after t |
| branch-file-copy | custom | T | 2 | NONE |  | C | lands chosen files from a commit byte for byte and refuses if any target already differs, proving each copy |
| cambrian | custom | T | 2 | NONE |  |  | detects a sudden burst in the arrival rate of new distinct types versus steady accumulation |
| cascade | custom | T | 2 | NONE |  |  | simulates a chain reaction where an item flips once enough neighbours have flipped and reports how far it spre |
| claude-in-chrome | built-in | D | 2 | NONE |  |  | Automates your Chrome browser to interact with web pages - clicking elements, filling forms, capturing screens |
| confidence-contour | custom | T | 2 | NONE |  |  | Grades the certainty wording of each sentence and draws a strip showing where text suddenly becomes more sure  |
| cron-parse | custom | T | 2 | NONE |  | C | Parses repeating-schedule expressions and computes the next firing times, applying the exact day rules. |
| data-hygiene | custom | T | 2 | NONE |  | P | Checklist of known defects to test before trusting a new numeric data source for analysis. |
| decision-menu | custom | T | 2 | AUDIENCE | CONDUCT | A | Whenever the user has to decide or do something - a list of his decisions, open items, "things only you can do", a  |
| edge-of-map | custom | T | 2 | NONE |  |  | Summarizes only the extreme tails of a set and compares their story with the central bulk, showing who owns th |
| edit-distance | custom | T | 2 | NONE |  | P | counts the minimum edits turning one string into another and finds the closest match in a list |
| envelope-view | custom | T | 2 | NONE |  |  | Measures how wide the swings of a series are around its trend and where they widen or narrow. |
| event-scheduler | custom | T | 2 | NONE |  |  | runs queued events in time and priority order on a simulated clock with cancel and repeat |
| feed-harvest | custom | T | 2 | NONE |  |  | Pulls from a data feed politely and resiliently, rate-limited, retrying only real transients, replayable offli |
| fft-spectrum | custom | T | 2 | NONE |  |  | Splits a signal into its component frequencies and reports the strongest cycles and their periods. |
| frac-diff | custom | T | 2 | NONE |  | C | Differences a series by a fractional amount to find the smallest amount that makes it stationary while keeping |
| harvest-ceilings | custom | T | 2 | NONE |  | C | Pulls from a paginated web data service robustly by decoding text correctly, measuring the real page cap and s |
| hawkes | custom | T | 2 | NONE |  |  | models bursty event streams where each event raises the chance of more, fitting the excitement and decay |
| hdr-view | custom | T | 2 | NONE |  |  | Compresses a wide range of values with a robust tone scale so small and large both show detail and lists what  |
| homeostasis | custom | T | 2 | AUDIENCE |  | A | holds a target value against disturbance with a feedback controller whose integral term erases steady offset |
| hysteresis | custom | T | 2 | NONE |  |  | Latches on above a high threshold and off below a lower one so a noisy value near a boundary cannot flip-flop. |
| init | built-in | D | 2 | NONE |  |  | Create or refresh the project's CLAUDE.md from the codebase |
| kelly-sizing | custom | T | 2 | NONE |  |  | Computes the growth-optimal bet size from odds and win chance, zero if no edge, and shows why oversizing ruins |
| keybindings-help | built-in | D | 2 | NONE |  |  | Customise keyboard shortcuts, rebind keys, chord bindings, ~/.claude/keybindings.json |
| lens-flare | custom | T | 2 | NONE |  |  | Scores each sentence for glare from superlatives and outsized numbers and finds the dazzling element and the c |
| local-contrast | custom | T | 2 | NONE |  | C | Flags points that stand out from their local neighborhood using a sliding window, catching anomalies a global  |
| logistic-growth | custom | T | 2 | NONE |  |  | Models growth that levels off at a ceiling, estimates the ceiling from a few points, and says which phase a va |
| long-job | custom | T | 2 | NONE |  |  | Starts, watches and distinguishes a slow job from a stuck one using CPU-time movement, and predicts finish tim |
| long-now | custom | T | 2 | NONE |  |  | compounds a tiny per-step rate over many steps to show where it becomes a doubling, halving or near-certainty |
| market-impact | custom | T | 2 | NONE |  |  | prices a trade's true cost from spread, fees and size-based impact, nets it against edge, and solves for the c |
| markov-chain | custom | T | 2 | NONE |  |  | Fits state-to-state transition probabilities to a sequence and derives steady state, multi-step odds and expec |
| marvey | custom | D | 2 | CONTEXT |  | CP | Marvey - CODE type 12 of 16. Its work - read, understand or audit code without changing it. |
| matrix-lite | custom | T | 2 | NONE |  |  | does small dense linear algebra in plain code including inversion, solving, factorization and eigen decomposit |
| memory-gate | custom | T | 2 | NONE |  | C | holds a heavy job until free memory suffices, then fires it automatically and passes its exit code |
| moire | custom | T | 2 | NONE |  | P | finds the slow hidden beat produced by overlaying two near-periodic cycles |
| nelder-mead | custom | T | 2 | NONE |  |  | finds the lowest point of a function with no gradient by reshaping a simplex of trial points |
| nightly-catchup-eta | custom | T | 2 | NONE |  |  | Fits seconds per item from past runs and multiplies by the remaining backlog to project when a nightly job wil |
| nightwatch | custom | D | 2 | CONTEXT |  | CP | Nightwatch - CODE type 15 of 16. Its work - unattended code - schedulers, long jobs, pollers, restarts, monito |
| options-iv | custom | T | 2 | NONE |  |  | Prices contracts with a closed-form model, computes sensitivities, and backs out the market's implied uncertai |
| osmosis | custom | T | 2 | NONE |  |  | balances a quantity across compartments until concentrations equalize while conserving the total exactly |
| precision-domain | custom | T | 2 | NONE |  | P | Finds the magnitude at which floating-point arithmetic stops matching exact integer math for an operation. |
| probe-kit | custom | T | 2 | NONE |  | C | Probes a module's edge cases from one spec, such as empty, tied, NaN or huge inputs, and prints a table of wha |
| pulsar-timing | custom | T | 2 | NONE |  | C | Fits a scheduled job's period from run times and reads the residuals for missed ticks, jumps and drift. |
| quind | custom | D | 2 | CONTEXT |  | CP | Quind - CODE type 2 of 16. Its work - small, clear code that should be finished fast - a one-off script, a sma |
| readonly-open-proof | custom | T | 2 | NONE | VERIFY | C | Prove that a "read-only" SQLite reader really wrote nothing, sidecar files included - run it against a copy sw |
| rear-view-mirror | custom | T | 2 | NONE |  |  | judges a series from only its latest N events at several N and finds where the verdict flips |
| regression-view | custom | T | 2 | NONE |  |  | predicts follow-ups to extreme points by shrinking toward the mean using lag-one correlation and scores it |
| reservoir-sample | custom | T | 2 | NONE |  | C | draws a fair random sample of fixed size from a stream of unknown length in one pass |
| risk-parity | custom | T | 2 | NONE |  |  | computes portfolio weights so every asset contributes equal risk, from a covariance matrix |
| rot-alarm-latency | custom | T | 2 | NONE |  |  | estimates how long after a real effect disappears a monitor would raise the alarm, by simulating its death at  |
| running-guard | custom | T | 2 | NONE |  | C | Before replacing or stopping a scheduled task or service, checks whether it is currently running and refuses u |
| sandpile | custom | T | 2 | NONE |  |  | models self-organized criticality by adding grains one at a time and watching avalanches of unpredictable size |
| schema-contract | custom | T | 2 | NONE |  | P | Declares a data contract with types, ranges, allowed values and uniqueness, then enforces it against rows. |
| shapley-potluck | custom | T | 2 | NONE |  |  | Splits a total result fairly among its components by averaging each component's contribution over every on-off |
| slow-motion | custom | T | 2 | NONE |  |  | upsamples around the biggest event and splits it into onset, peak and decay with timings |
| stream-quantiles | custom | T | 2 | NONE |  | C | Estimates running medians and percentiles over a stream without storing it, with a mergeable bounded histogram |
| supersaturation | custom | T | 2 | NONE |  |  | detects a quantity held past its stable threshold and signals imminent release only when excess and a trigger  |
| terms-gate | custom | T | 2 | NONE |  | P | Makes a data source's recorded terms verdict binding in code, requiring a matching saved terms hash before the |
| time-semantics-contract | custom | T | 2 | NONE |  |  | pins down what every time field means before code stamps it and lints for string compares, naive times and unc |
| titration | custom | T | 2 | NONE |  |  | Finds the input level where a rising response crosses a target by binary search, rejecting targets that are no |
| token-bucket | custom | T | 2 | NONE |  |  | Rate-limits actions with a steady refill plus burst capacity, reporting exact wait times without sleeping. |
| tolerance-edge | custom | T | 2 | NONE |  |  | Locates where a threshold test really flips by scanning and bisecting to adjacent numbers and compares with th |
| transit-search | custom | T | 2 | NONE |  |  | Finds a small repeating dip hidden in a noisy series by scanning candidate periods and durations for the best  |
| tropism | custom | T | 2 | NONE |  |  | combines several weighted directional drives into one net direction where dominant ones win |
| ultraviolet | custom | T | 2 | NONE |  | C | finds marks invisible in normal reading such as zero-width characters, lookalike letters and mixed whitespace  |
| vol-targeting | custom | T | 2 | NONE |  |  | scales a position so realized volatility lands near a target, using only past data with leverage cap and turno |
| warmup-sufficiency | custom | T | 2 | NONE | WEIGH | C | Before a screener or forward config ships a `bars =` setting for a long-memory indicator (ADX, RSI, EMA, ATR - |
| weak-assert-scan | custom | T | 2 | NONE |  |  | scans test files for checks that can never fail or can pass for the wrong reason |
| weak-signal | custom | T | 2 | NONE |  |  | Finds rarely used terms whose rate rose in the recent window against the baseline window, with a smoothed rate |
| welford-stats | custom | T | 2 | NONE |  |  | computes exact running count, mean, variance and extremes in one stable pass and merges partial results |
| whetstone | custom | D | 2 | CONTEXT |  | CP | Whetstone - CODE type 4 of 16. Its work - make existing code faster or cheaper without changing its answers. |
| workflow-authoring | built-in | D | 2 | NONE | LEARN,UNDERSTAND |  | Reference for writing a Workflow tool script that orchestrates many subagents deterministically: script API, r |
| artifact-diagramming | built-in | D | 1 | NONE | WEIGH |  | When a diagram earns its place in an Artifact and how to draw one that shows the real mechanism, legible in bo |
| simplify | built-in | D | 1 | NONE | LEARN |  | Review the changed code for reuse, simplification, efficiency and altitude cleanups, then apply the fixes; qua |
| anthropic-skills:learn | synced | D | 0 | NONE |  |  | / |
| anthropic-skills:morning | synced | D | 0 | NONE |  |  | Render the user's morning brief as a styled HTML artifact, or set it up as a recurring weekday task. |
| security-review | built-in | D | 0 | NONE |  |  | Security review of the current changes: injection, secrets, auth, unsafe deserialisation, path traversal |
| typesafe:typesafe-ai | plugin typesafe | D | 0 | NONE |  |  | > |
