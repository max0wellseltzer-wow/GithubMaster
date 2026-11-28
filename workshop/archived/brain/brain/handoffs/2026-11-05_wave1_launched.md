# Handoff: Wave 1 is RUNNING — 20 agents launched, the pipeline worked end to end, tv-guard's wrapper hole is closed
Status: OPEN

Continues `brain/handoffs/2026-11-05_50ece4d9_wave1-launcher.md`, whose headline ("the pipeline has still never
worked end to end") **is now out of date.** Agents have pushed seven branches of their own, posted their own CLAIM
and DONE comments on issue #41, and one has delivered a result good enough to change a number in the cost model.

---

## 1. The blocker in both of today's earlier packets was already gone

**`AUTOTRADE_GH_TOKEN` was fine.** Measured without printing it: **93 characters, prefix `github_pat_`, HTTP 200
from `api.github.com/user` as `max0wellseltzer-wow`, push on all 12 repos.** `agent_preflight.py` says
`READY - every prerequisite checks out`.

**Why two packets and this session all said otherwise:** a Windows process inherits its environment at start, and
this session's shell started before Max fixed the variable. `agent_preflight.py` reads `os.environ`, so it reported
the old 24-character placeholder for hours after the real token was in the registry. **A preflight is only as fresh
as its window.** The fix used here, kept for reuse: read the value from `HKCU\Environment` with `winreg` and inject
it into one child process; print only its length and an HTTP status, never the value.

**The lesson that generalises, because it cost most of a session:** a handoff's named blocker is a hypothesis about
the past. Test it against the live system before repeating it. One non-destructive read turned a blocked session
into twenty running agents.

## 2. The vault had to be rebuilt, and `go.py` would have hidden that

A vault keeps **its own copy** of the secret as it was when the vault was made, so the vault built during the
placeholder window was permanently useless — and `tools/go.py` **skips vault creation when `vault_id` is already
set**, which would have printed `GITHUB: WIRED` while handing every agent a 401. `vault_id` and `github_env_id`
were cleared from `tools/wave_ids.json` (old values kept as `stale_*`) and rebuilt: vault
`vlt_011CgkYkSL4nFB6aMdSzhdf9`, environment `env_01Xj8738n2svHKH8BqXcrMLr`, agent
`agent_0128ByCeZ6Fnk8rPC58ydVHG` (system prompt = the current `briefs/_constitution.txt`). **Do the same after any
token rotation.**

## 3. tv-guard: the wrapper hole is closed (erratum E6, commit `d46e0d5`, root pointer `2f50f42d`)

`bash -c "rm -rf C:/Autotrade"` and five sibling forms returned **ALLOW**; they now BLOCK. The read-only
`grep -n "a\|rm -rf\|b" file.py` returned BLOCK; it now ALLOWs. Both halves had to land together, exactly as the
`ceedfaaa` handoff said. **A second bypass was found while testing the first and fixed in the same change:**
`_TOKEN` ended a double-quoted run at an escaped quote, so `bash -c "bash -c \"rm -rf C:/Autotrade\""` hid its
payload. 62 new tests in `tv-guard/tests/test_shell_wrappers.py`; **185 passed, CHECK PASSED**, ruff and mypy clean.
Still an alarm, not a lock. **The survivors recorded for the guard in `shared/mutation.chain.jsonl` name lines that
no longer exist** — that record is stale and `2A_mutation_sweep` exists to redo it.

## 4. What is running, and what each wave is blocked on

Launched: wave `all` (13), then 3, 7, 10, 11 — **20 sessions**, `claude-opus-5-5`, about $690 of ceiling against
roughly $180 of expiring credit. Ceilings are not spend; the over-subscription is deliberate so no agent pauses on
`budget_reached` unattended.

`tools/wave.py` is the source of truth for the lists and the collision reasons. Still held:

| | launch when |
|---|---|
| `wave.bat 4` — `1I_guard_power` | `1H_verify_the_guard` is no longer running (both work the guards) |
| `wave.bat 9` — `2A_mutation_sweep` | `1F_test_accounting` is done (it changes how tests are counted; 2A adds tests) |
| `wave.bat 5` — `1G_pin_the_tools` | the board is empty (it edits all 16 projects) |
| `1E_jobG` | somebody makes it self-contained; it points at `AGENT_PACKET_2026-11-04.md` instead of carrying the job |

Four briefs were added for purposes the roster had no agent for: **1S** the trial ledger (`agent_actions` is 0
lines and two research sections converge on it), **1W** wave accounting, **1U** the `embargo=0` defect, **1V** the
gamma gate. Then **1X** online FDR, **1Y** Rule 605, **1Z** anytime-valid Sharpe, **2A** mutation sweep, **2B**
claims audit, **2C** chain leaves.

## 5. Results already verified from the repo, not from reports

- **1V (gamma gate) — a refusal, which is a finished result.** `agent/research-net-gamma`, 206 lines: public open
  interest alone **cannot** identify the sign of market-maker net gamma. It refused to rest on third-party
  summaries after its primary source was unreachable, and labelled every input `[PDF-READ]`, `[REPO-READ]`,
  `[DEFINITION]` or `[UNVERIFIED RECOLLECTION]`. The idea survives only as "get a signed feed", price unknown.
- **1Y (Rule 605) — the single most useful number produced today.** `agent/research-rule605-oddlot`: a 422-line
  note, a stdlib parser, 792 CSV rows each carrying its source URL and sha256, 8 tests, no network at run time.
  **Market orders under $250 paid 0.324 of the quoted half-spread at Alpaca (Aug 2026) and 0.310 (Sep).** The cost
  model's guessed **0.73 is about 2.3x too harsh at this project's own broker.** Its own stated limits must travel
  with the number: values come from a hash-receipted third-party mirror (512 shards verified against git blob
  SHAs), **Citadel Securities is absent (HTTP 403)**, and the lot-size flag exists in the primary files but the
  mirror aggregates it away — so this is **not** split round-lot versus odd-lot.
- **1J (brain breeder)** replayed 28 chain claims: **19 SAME, 4 SHRANK, 1 UNCHECKABLE, 4 WRONG.**
- **1A (GT10)** pushed `harness/worlds.py` (200 lines) with 98 lines of tests. **1K** opened a new append-only
  chain, `shared/sealed_futures.chain.jsonl`. A card edit landed as **GT541**.
- **Worth a look when reviewing:** the already-merged GT134 branch rewrote `tv-tests/tests.json` wholesale
  (3,909 deletions) while the constitution says add your lines, never rewrite.

## 6. Two new tools, and one that needs Max to run it

- **`tools/tell.py`** sends one message to a running session. Built because 1T was writing `0.73` into the cost
  model while 1Y was measuring it at 0.324 — the correction was sent to 1T mid-flight rather than becoming a
  second pull request. It carries 1Y's three caveats, and tells 1T to read the note itself and to keep 0.73 with
  its reasoning if it disagrees.
- **`launch_wave.py` honours `AUTOTRADE_ENV_ID`** for one launch, leaving card launches untouched.
- **`tools/make_research_env.py` is written but NOT run: Max's one command.** The 1V agent measured that the
  sandbox resolves **only github.com and pypi.org** (curl exit 6 everywhere else, and web search returned nothing
  all session). Correct for a card, useless for a brief whose job is reading a primary source. The script creates a
  **second** environment listing publishers this project already decided it needs (sec.gov, finra.org, theocc.com,
  cboe.com, arxiv.org, federalreserve.gov, ecfr.gov), still `type: limited`. **It does not widen the token's
  exposure**: the vault credential injects the secret only into headers bound for api.github.com regardless of what
  the environment permits. Creating it from this session was refused by the local sandbox classifier, which is why
  it is a script and not a done thing. `python -I tools\make_research_env.py --show` prints the payload first.
  **1Y's result shows this is a convenience, not a necessity** — it got its data through github.com.

## 7. Still only Max

- **Merge pull requests.** Thirteen-plus branches is more than a day's review; a branch costs nothing to leave.
  The rule holds: failing output, passing output, the project's own check printing PASSED, or close it.
- **The $60/$300 money limits.** `tv-exec/limits.toml` still reads `max_order = "600"`, `live_capital = "1200"`.
  The three assertions that then fail are in the **sealed** `tv-exec/tests/test_exec.py`. Exact values, the three
  test sites and the reseal command are in `2026-11-05_ceedfaaa.md` §B2.
- **An uncommitted reseal is sitting in the working tree:** `factory/record/sealed.json` carries a different hash
  for `tv-exec/tests/test_exec.py` than HEAD does, `seal verify` says `seal OK`, and this session did not make it
  and would not commit a reseal it cannot attribute.
- **Revoke the old GitHub token** (still live, `admin: True`, and it passed through a chat transcript).
- `tools/make_research_env.py`, per §6.

## 8. Corrections to the record, so the next session does not inherit them

- `HANDOFF_PACKET_2026-11-05_evening.md` says the token is placeholder text and that `fetch_texts.py` has no
  free-space guard. **Both are stale.** The guard is `space_problem()` / `DISK_FLOOR` at
  `brain/library/fetch_texts.py:41`, with a lock file beside it.
- A brief written this session claimed no cost model existed anywhere. **`tv-tests/harness/costs.py` exists and is
  good** — the claim came from a grep over four projects that missed the fifth. Caught before 1T launched;
  `2B_claims_audit` is now running to find the rest of this class.
- **`tools/launch_wave.ps1` was deleted.** Three handoffs said "never use it"; it cannot send a brief at all.
- Handoff step 3 of the morning packet — check tv-core/tv-lens against the odd-lot quote change — is **closed by
  measurement**: there is no round-lot or NBBO handling anywhere in tv-core, tv-lens, tv-exec or tv-screener. Every
  `quote` hit is a crypto quote currency. A change cannot bite code that never reads a quote.
