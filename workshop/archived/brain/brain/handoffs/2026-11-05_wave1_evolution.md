# Handoff: Wave 1 ran, and what changed is not only the state — it is what the project now believes (session: the launch session, 2026-11-05 night)
Status: OPEN. Supersedes the state sections of `2026-11-05_wave1_launched.md` (same session, written three hours earlier) and
**contradicts both of the day's HANDOFF_PACKET files on their headline blocker.**

**How to read this file.** Part One is the state, in numbers you can re-measure. Part Two is the part no handoff here has
carried before: **how the project's beliefs changed tonight, each with what falsified the old one and what would falsify the
new one.** Part Three is how the *method* changed, which outlived every individual finding. Part Four is what the system
became, Part Five the frontier, Part Six the failure modes with their counter-practice. If you read one part, read Part Two:
every wasted hour tonight was spent acting on a belief that had already been falsified in writing.

---

# PART ONE — the state, measured

| | |
|---|---|
| Agent sessions launched by this session | **23** (`wave all` 13 · 1H · 1X 1Y 1Z · 2B · 1T · 2C · 1I · 2A · 2D) |
| Sessions in the workspace | **30** (the other 7 are earlier launches that died on the token and sit idle, costing nothing) |
| Agent branches pushed **by agents themselves** | **20**, across root, tv-core, tv-lab, tv-tests |
| Cards created by agents tonight | **GT541, GT542, GT543, GT544, GT545, GT546, GT547** |
| Model / ceilings | `claude-opus-5-5`, ~$740 of ceiling against ~$180 of expiring credit (a ceiling is not a spend) |
| tv-guard | **185 passed, CHECK PASSED**, ruff and mypy clean; erratum **E6** closed the shell-wrapper hole |
| tv-core on 1F's branch | **598 passed**, run by this session in a clean worktree, not taken from its report |
| Current ids | agent `agent_01LXLjBNAbZMdHTWvVqCL3uL` · vault `vlt_011CgkYkSL4nFB6aMdSzhdf9` · env `env_01Xj8738n2svHKH8BqXcrMLr` · workspace `wrkspc_01Jo579Fgo5G9RS79452NjyD` |

**`tools/wave.py` is the source of truth for what launches together and why.** Waves are grouped by *what a brief touches*,
not by batch size: `wave.bat list` prints every group with its collision reason. Still held: **`1G_pin_the_tools`** (needs an
empty board — it edits all 16 projects), **`1E_jobG`** (not self-contained), **`1C_GT134`** (partly landed), **`1F_checklog`**
(superseded).

---

# PART TWO — belief evolution: what we thought, what killed it, what we think now

Each row is a claim that steered real work, the thing that falsified it, the current belief, and **the test that would
falsify the new belief**. The last column is the point: a belief with no stated falsifier is how tonight's wasted hours
happened.

### 1. "The GitHub token is placeholder text and it blocks everything"

- **Held by:** `HANDOFF_PACKET.md`, `HANDOFF_PACKET_2026-11-05_evening.md`, `brain/handoffs/2026-11-05_URGENT_gh_token_clobbered.md`, and this session twice to Max's face.
- **Falsified by:** reading `HKCU\Environment` with `winreg` and printing only a length and an HTTP status: **93 characters, prefix `github_pat_`, 200 from `api.github.com/user` as `max0wellseltzer-wow`, push on all 12 repos.**
- **Why everyone was wrong:** a Windows process inherits its environment **at start**. This shell started before Max fixed the variable, and `agent_preflight.py` reads `os.environ`. The preflight was telling the truth about its own window and nothing else.
- **Now:** the token is live. **A preflight is only as fresh as the window it runs in.**
- **Would falsify:** the same read returning 24 or 32 characters, or a non-200. `python -I -B <scratchpad>/token_shape.py` does it without printing a secret.

### 2. "No agent has ever produced a branch, commit or PR by itself; the pipeline has never worked end to end"

- **Held by:** `2026-11-05_50ece4d9_wave1-launcher.md` as *"the single most important thing"*, and the evening packet's counterweight.
- **Falsified by:** 20 agent-pushed branches, agents posting their own CLAIM and DONE comments on issue #41, and 1V delivering a 206-line note with a commit hash this session verified on `origin`.
- **Now:** the pipeline works. The constraint moved from *can an agent deliver* to *can anyone review what 20 agents delivered*.
- **Would falsify:** a wave where branches appear but no project check passes on them — delivery without verification, which is a different failure and the one to watch next.

### 3. "The sandbox can reach the open web, so a research brief can read a primary source"

- **Held by:** implicitly, by every research brief written tonight, including three of mine.
- **Falsified by:** 1V, measuring it: *"the sandbox network reaches only github.com and pypi.org. Every other host failed DNS (curl exit 6)"*, with web search returning nothing usable for eight queries.
- **Now:** egress is `limited` to `api.github.com` by the environment `make_vault.py` creates. `tools/make_research_env.py` is written to create a **second** environment listing the publishers this project needs, and it is **not run** — creating it was refused by this machine's sandbox classifier, so it is Max's one command. It does **not** widen the token's exposure: the vault credential injects the secret only into headers bound for api.github.com whatever the environment permits.
- **Revised again, within the hour:** 1Y got real Rule 605 data **through github.com** — a hash-receipted third-party mirror. So the research environment is a **convenience, not a necessity**. Believing otherwise would have stalled research briefs behind a permission.
- **Would falsify:** a research brief that fails having found no github-hosted path to its source.

### 4. "0.73 of the quoted spread is the best available figure for retail equity execution"

- **Held by:** the research brief's section 4, and my `1T_cost_model` brief, which told the agent to write it in and label it the one guess.
- **Falsified by:** 1Y, from the amended Rule 605 filings: **market orders under $250 paid 0.324 of the quoted half-spread at Alpaca (Aug 2026), 0.310 (Sep)**; six-wholesaler median 0.225 / 0.222. **0.73 is ~2.3× too harsh at this project's own broker.**
- **Now:** GT545 has it as dated data — 0.73 **before** 2026-08-01 marked GUESSED, the measured rate after, with 1Y's three caveats carried into the config: values come from a **mirror** not a download, **Citadel Securities is absent** (HTTP 403), and the lot-size flag exists in the primary files but the mirror aggregates it away, so this is **not** split round-lot versus odd-lot.
- **Would falsify:** a primary download disagreeing with the mirror, or Citadel's own filing moving the wholesaler median.

### 5. "This repo has no online multiple-testing procedure and no Python LORD++"

- **Held by:** the research brief, `1S_trial_ledger`, and **`1X_online_fdr`, which I wrote.**
- **Falsified by:** 2B's claims audit: **`tv-blend/tv_blend/fdr_ledger.py` has given every try its own LORD++ threshold since 2026-10-31** (GT43, `notes/P13_online_fdr.md`, 12 tests, over `tv_blend.evidence.lord_pp`). Confirmed here by reading the file.
- **What the false belief cost:** GT544 built a **second** LORD++ in tv-tests, its gamma constant *"from memory because web search failed 3 times"*, and told issue #41 that GT43's LORD part was still open. **The one number this project's honesty rests on now has two implementations in two projects and nothing reconciling them.** The audit ranked it the most costly stale claim in the repo and it was mine.
- **Now:** `2D_reconcile_fdr` is running to make one load-bearing, compare them position by position, and add a **grep test that fails if a third ever appears.**
- **Would falsify the new belief:** a third implementation surfacing elsewhere — which is exactly what the grep test is for.

### 6. "A brief's statement that something does not exist is a finding"

- **Falsified twice in one evening by the same mechanism:** "no cost model exists" (`tv-tests/harness/costs.py` existed and was good) and row 5 above. **Both premises came from a grep over four projects that missed the fifth.**
- **Now, and written into `briefs/_constitution.txt` so every future agent carries it:** a claim of absence must be proved across **every** project — `grep -rln -i "<the thing>" --include=*.py tv-* tools quality-kit factory` — pasted into the pull request. **One second, and it would have saved two sessions.**
- **Would falsify:** an agent following the rule and still duplicating something, which would mean the markers it grepped for were the wrong ones.

### 7. "The next free card is GT536"

- **Held by:** the constitution I rewrote, and `card_audit.py`.
- **Falsified by:** 2B — `plans_in_use.py claims` prints **GT542** while six agents already hold GT541–GT547, because **it cannot see project-repo branches**. `card_audit.py` reads landings by commit subject, so a collision becomes a **false landing** — and that has already happened to GT124.
- **Now:** card numbers collide **by construction** under parallel agents. Unfixed; it is the most systemic process bug on the board.
- **Would falsify:** `plans_in_use.py claims` learning to read every project's remote branches. Nobody owns that yet.

### 8. "tv-guard is an alarm"

- **Falsified at the start of the session:** `bash -c "rm -rf C:/Autotrade"` returned **ALLOW**, with five siblings, while a read-only `grep` whose pattern merely mentioned a delete returned **BLOCK** — one fault producing both, in opposite directions.
- **Now:** erratum **E6**. Quote-aware segmentation **plus** recursion into `bash|sh|zsh|dash|ksh -c`, `cmd /c|/k`, `powershell|pwsh -Command`, `-EncodedCommand` (base64/UTF-16LE) and `python -c`, to depth 4. **A second bypass was found while testing the first**: `_TOKEN` ended a double-quoted run at an escaped quote, so `bash -c "bash -c \"rm -rf C:/Autotrade\""` hid its payload. 62 new tests. **It blocked this session's own `rm -rf` on a scratch worktree later in the night**, which is the only kind of proof that counts.
- **Would falsify:** a wrapper nested past depth 4, a payload assembled at runtime from a variable or a substitution, or any delete spelled through a language the guard does not parse. It remains an **alarm, not a lock**.

---

# PART THREE — method evolution: the five changes that outlive tonight's findings

1. **Verify a named blocker before repeating it.** Cost of not doing it: most of a session, and telling Max twice that his expiring credits were blocked by something already fixed. **Prefer a measurement that prints a shape** — a length, a status code, a count — over one that prints a secret.
2. **Correct a sibling agent mid-flight instead of filing a second PR.** `tools/tell.py` was built for one live case: 1T was writing `0.73` while 1Y was measuring 0.324. The message carried 1Y's caveats and said *read the note yourself, and keep 0.73 with your reasoning if you disagree*. **1T took it and improved on it** — it chose the all-<$200k bucket over the <$250 one with a stated reason, and date-stamped the boundary. A wave is not a set of isolated agents; it is a population that can exchange findings while still running.
3. **Group waves by what a brief touches, not by how many a human can review.** Max does not review code — a session reads `gh pr diff` and he clicks merge — so *review capacity* was never the real constraint. **Collisions are.** That one correction took the plan from 5 agents to 23.
4. **Read-only briefs are the cheapest credit a wave can spend.** No pull request, no review load, and tonight they produced the two best results in the wave: 1Y's measurement and 2B's audit, which found 41 stale claims including the most expensive one, which was mine.
5. **A watcher, not a vigil.** A background poller that exits when a named brief stops running, then launches the wave that was blocked on it. `1F` finished while Max was out walking and `2A_mutation_sweep` launched itself.

---

# PART FOUR — what the system became tonight

- **It now has a trial ledger.** GT542 appends one TRIAL per evaluated verdict to `shared/agent_actions.chain.jsonl` — the chain that was **0 lines** this morning and that two research sections independently ranked the single highest-value procedural change.
- **It now writes down what it predicted.** 1K opened `shared/sealed_futures.chain.jsonl` with the sha256 of `brain/sealed/FUTURE_2026-11-05.md`, to be opened in thirty days.
- **It now audits its own prose.** 2B's `reports/CLAIMS_AUDIT_2026-11-05.md`: **41 claims no longer true, 15 contradictions**, every row carrying the command and its output. This project's documents have a measured decay rate for the first time.
- **It now checks its own claims about its own chains.** 1J replayed 28 recorded chain claims: **19 SAME, 4 SHRANK, 1 UNCHECKABLE, 4 WRONG.**
- **It can price an order.** GT545: every US friction rate as dated data, and one-contract option openings refused.
- **It has a planted-world generator that proves itself null before it judges anything** (GT10), a null-model registry (GT128), a guard-power runner frozen before its arms run (GT547), and a migrator for oversized chain leaves that proves itself on a copy (GT546).
- **It contradicted the session running it, four times, and was right each time** — the guard blocking my own delete, the audit finding my own worst claim, 1Y falsifying my brief's number, 1V refusing the question I asked rather than answering it badly.

---

# PART FIVE — the frontier

**Nobody owns these. They are not tasks; they are the next real questions.**

1. **Card numbering collides by construction** (Part Two row 7). Parallel agents plus a counter that cannot see project branches equals false landings. Until it is fixed, **read every project's `agent/*` branches before trusting a next-free-card number.**
2. **Two LORD++ implementations** — `2D_reconcile_fdr` is running; its `NEEDS: Max` will ask which one dies.
3. **Review is now the bottleneck, by arithmetic.** 20 branches, one merge-clicker. `.claude/agents/pr-merge-gate.md` exists and **has never been run.** The standing rule holds: failing output, passing output, the project's own check printing PASSED, or close it.
4. **`1W_wave_accounting` is still running** and will produce the first measurement of cost per *verified* finding. Until it lands, nobody knows which brief shapes paid for themselves.
5. **Alpha-death remains unanswered** (D204 territory): a falsification-first system testing mostly-null ideas spends its error budget and loses all power. Governance, not statistics.
6. **Still only Max:** merges · the **$60/$300 money limits** (`tv-exec/limits.toml` still reads 600/1200; the three failing assertions live in the **sealed** `test_exec.py`; exact values in `2026-11-05_ceedfaaa.md` §B2) · `tools/make_research_env.py` · revoking the old GitHub token (still live, `admin: True`, and it passed through a chat transcript) · **an uncommitted reseal** sitting in `factory/record/sealed.json` that this session did not make and would not commit unattributed.

---

# PART SIX — failure modes seen tonight, each with its counter-practice

| failure | seen as | counter-practice |
|---|---|---|
| **Stale premise in a brief** | two briefs, hours apart, claiming something absent that existed | prove absence across every project; it is now in the constitution |
| **Stale blocker in a handoff** | the token, in three files and twice out loud | test the blocker, then report it |
| **A tool that lies by skipping** | `go.py` skips vault creation when `vault_id` is set, so a stale vault prints `GITHUB: WIRED` and every agent gets 401 | clear `vault_id` and `github_env_id` after any token rotation |
| **A guard matching a word inside its negation** | `blocked()` refused 1C because `"CLOSED" in "NOT CLOSED"` — right answer, wrong reason, and a brief saying "NOT DONE" would have been refused too | fixed with word boundaries plus negation; 8 cases tested; **1C is now held on purpose, not by luck** |
| **Trusting a report** | GT134's merged report omitted three defects; its branch also **rewrote `tests.json` wholesale (3,909 deletions)** against the standing orders | run the project's own check yourself, in a worktree, as was done for 1F's 598 |
| **A fabrication that was not one** | 1Y's 793-row CSV looked impossible in a network-less sandbox | it labelled its provenance precisely and verified 512 shards against git blob SHAs — **check before accusing** |

---

# PART SEVEN — exact next steps

1. **`tools\wave.bat 5`** when the board is empty — `1G_pin_the_tools` is the last unlaunched brief.
2. **Review with a session, not by eye:** `gh pr list --repo max0wellseltzer-wow/Autotrade-<project>`, then `.claude/agents/pr-merge-gate.md`, which has never been run. Start with **1F (tv-core, 598 verified here)**, **1U** (the `embargo=0` refusal), **GT545** (the dated cost model).
3. **Read `reports/CLAIMS_AUDIT_2026-11-05.md` §5 before planning anything.** It ranks what each stale claim would cost. Rows N1 and N2 are the two that are still live.
4. **Do not fix the audit's findings in bulk.** It deliberately changed nothing. Each row is a decision, and several are Max's.
5. **Re-measure before the next wave:** `python -I tools\agent_preflight.py` **in a window opened after the last token write**, then `tools\wave.bat list`.
