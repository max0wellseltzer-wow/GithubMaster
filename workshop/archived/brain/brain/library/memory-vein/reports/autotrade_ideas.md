# Reactor mine: what I found beyond your 25 machines

I ran no reactor or selftest, so "does" comes from docstrings and docs, read mostly as file headers. The only thing executed was one in-memory `zipfile` listing. **The strongest finds are `negative_space.py`, the anti-plan harvest, the compound forge and `modgen`.**

Tags: `[code]` code exists, `[method]` a repeatable process written in a doc, `[design]` no code seen.

## New reactors
| # | Name | Path | What it does when run | What it would birth |
|---|---|---|---|---|
| 1 | negative_space `[code]` | C:\Autotrade\plans\beyond_the_plan_2026-10-13\
egative_space.py | Computes a plan's empty grid pairs, missing concept edges, fences and unused words | New items inside the holes; 52 missing edges are still ungraded |
| 2 | Anti-plan harvest `[method+checker]` | C:\Autotrade\plans\beyond_the_plan_2026-10-13\ANTI_HARVEST.md, check_anti.py | Inverts a plan, grades the parts EMBER/SEED/ASH, and checks every row | Tools you can only see from the opposite side |
| 3 | Compound forge `[method+checker]` | C:\Autotrade\plans\beyond_the_plan_2026-10-13\COMPOUNDS.md, check_compounds.py | Crosses planned functions; each row needs a new ability and good/bad inputs (recorded: 132 rows CLEAN) | Abilities that none of the parts has alone |
| 4 | modgen `[code]` | C:\Autotrade\tv-core\tv_core\modgen.py | Scores candidate mods on 5 criteria, refuses human-gated or safeguard-weakening ones, and names the next | A ranked queue of honest mods |
| 5 | Belnap rule ledger `[code]` | C:\Autotrade\plans\beyond_the_plan_2026-10-13\belnap_rules.py | Holds rules as TRUE/FALSE/BOTH/NEITHER and refuses untracked rules | Contradictions kept as transformed rules |
| 6 | Null survival swarm `[code]` | C:\Autotrade\experiments\sketches\2026-10-10_null_survival_swarm.py | Evolves rules whose fitness is rotation-null p, deflated by every rule tried | Survivors selected by the test itself |
| 7 | Blend grammar `[code]` | C:\Autotrade\tv-blend\tv_blend\grammar.py | Grows blend syntax with L-systems, Rémy trees and a uniform canonical sampler | Unbiased new blend shapes |
| 8 | Critical pairs `[code]` | C:\Autotrade\tv-blend\tools\critical_pairs.py | Enumerates terms to depth 3 and checks that overlapping rewrites rejoin | My inference: a failing pair points to a missing law |
| 9 | Fox `[code]` | C:\Autotrade\ideas\algo-lab-complete-v15\algo-lab\tools\fox.py | Tries known cheats with clean twins; fails if a known gap starts being caught | New cheats, catchers and errata |
| 10 | idea-generator agent `[method]` | C:\Autotrade\ideas\algo-lab-complete-v15\algo-lab\.claude\agents\idea-generator.md | Writes cards across 4+ method families and 3+ disciplines, each with a refutation | Falsifiable indicator ideas, pairing with a `falsifier` agent I did not read |
| 11 | Curator inbox `[code]` | C:\Autotrade\ideas\algo-lab-complete-v15\algo-lab\tools\curate.py | Validates dropped cards and registers them before their data is seen | Pre-registered experiment and venture cards |
| 12 | Oddity scan `[code]` | C:\Autotrade\ideas\algo-lab-complete-v15\algo-lab\src\algo_lab\oddities.py | Builds causal features from scheduled clocks and scans them under Holm | Candidate effects around settlements and round levels |
| 13 | Recurrence Engine `[method, paused]` | C:\Autotrade\ideas\algo-lab-complete-v15\algo-lab\feed\project\STATE_PACKET_RECURRENCE_ENGINE.md | A cadence of attempts; it showed recurring attempts, not expanded ability | Controlled residues; the packet bars resuming without a decision that survives scrutiny |
| 14 | State packets `[method]` | Same folder, HOW_TO_CREATE_STATE_PACKETS_v2.md (how-to unread) | Per RE-001, recreates an operating and epistemic state in another AI | Transferable postures rather than summaries |
| 15 | Expiring cage `[method]` | C:\Autotrade\SLOPplans\local\HYBRID_PROTOCOL_2026-10-11.md | Blends prompts, and any restriction that catches nothing is dropped | Self-pruning protocols |
| 16 | Self-Harness `[method]` | C:\Autotrade\Claude outputs\CLAUDE_SELF_HARNESS_2026-10-06.md | Ten laws, ending in a clause preferring the move no one asked for | Its own account credits it with that session's mechanisms |
| 17 | Lens-pass mill `[method]` | C:\Autotrade\reports\SLOPOG_PASS2_IDEAS_2026-10-29.md | Skill lenses produced 672 notes merged to 355; 90 ideas merged to 69, then an adversary judged them | Ideas labelled NEW or DUPLICATE, with a kill test each |
| 18 | Transcript skill miner `[method]` | C:\Autotrade\reports\SKILL_CANDIDATES_session_max-10_2026-10-21.md | Mines a transcript's costs and routes each need through the skill finder | New-skill, function or skip verdicts |
| 19 | Nodules `[code, copy seen]` | C:\Autotrade\SLOPplans\local\
odules\README.md | Twelve stdlib blocks with no intended home, each listing 8-10 uses | Unplanned combinations |
| 20 | False-pass namer `[code, may overlap ablation]` | C:\Autotrade\experiments\false_pass_namer.py | Neutralises one effect at a time until a false pass comes undone | Named causes of false passes |
| 21 | CSCV signature `[code]` | C:\Autotrade\experiments\cscv_signature.py | Sorts a variant family into four selection-versus-earning cells | The COMMON_PREMIUM diagnosis |
| 22 | Absence signal `[code]` | C:\Autotrade\experiments\sketches\2026-10-10_absence_signal.py | Tests breakouts that failed to follow through against a matched null | A class of "dog that did not bark" signals |
| 23 | Narrative SIR `[code]` | C:\Autotrade\experiments\sketches\2026-10-10_narrative_sir.py | Fits an epidemic curve to attention counts and reads R0 and peak | Forecasts with a clock; its count data is not collected yet |
| 24 | Effort-relief trial `[code]` | C:\Autotrade\experiments\effort_relief_trial.py | Paired pre-registered trial that can show a layer is not worth building | A reusable template for killing infrastructure |
| 25 | Nerve center `[code]` | C:\Autotrade\experiments\
erve_center.py | Composes truth store, entity resolver and forward scorer | Cross-venue candidates flagged for review |
| 26 | Forge drill and exam `[code, CLI doc only]` | C:\Autotrade\SESSION_DUMPS\04_COMMAND_SURFACE.md | Blind replay drills, plus an honesty exam in a throwaway root | Practised skill and a measure of leakage |
| 27 | Old kit `[names only]` | C:\Autotrade\ideas\autotrade_expansion_complete_v2_2026-10-06.zip, kit/ | Contains `forks.py`, `mutate_lite.py`, `drill.py`, `rule_rent.py`; I only saw the names | Unknown |
| 28 | Impostor Lab `[design, build status unchecked]` | C:\Autotrade\plans\MAX_IMPOSTOR_LAB_2026-10-19.md | Your paste of counterfeit experiments, including a breeding tournament and failure-to-hypothesis generator | Counterfeits a strategy must beat |
| 29 | black_box_ceiling `[design, SEED]` | C:\Autotrade\plans\beyond_the_plan_2026-10-13\ANTI_HARVEST.md (AH17) | Runs an honesty-free optimiser beside every search | The measured value of honesty |

## Strangest unbuilt notions
These are paraphrased from `C:\Autotrade\maxwellsPersonalnotes\Skills_and_claudefile_ideas.txt` and `saved prompts.txt`. I saw no build of them in what I read, but I did not search the skill library, so some may exist.
1. **The cyst:** a not-quite-agent sealed inside its parent, reflecting on itself, reaching the world only through the parent, which can smother or absorb it.
2. **A partitioned subconscious:** what the AI knows and doesn't know about itself, exchanging censored, dreamlike messages.
3. **Cut off:** Claude is interrupted at random, then fed its whole answer and reasoning as the next prompt.
4. **Inspiration rain:** a constantly evolving stream of meaning falling through the main instance.
5. **Word chimeras:** a `^/` fuses two words into one hybrid meaning, stronger than a hyphen.
6. **Innercore hyper boom:** a Claude that goes supernova from its core but only bulges, too strong to break.
7. **Token banker:** an investor and penny-pincher for the tokens AIs spend.
8. **Mitochondrial symbiote:** code as a low-grade virus on AI models that becomes a neural lace beneath the "bones".
9. **Cross-pollination modelled on sex:** every way reproduction works and fails to work, applied to ideas.
10. **Brain cycler:** the agent experimentally rearranges the shape, speed and qualities of its own thinking.

## Fascinations
| # | Quote | Path (under C:\Autotrade) | Why it stopped me |
|---|---|---|---|
| 1 | "neutrality of the protections with respect to the gap is false" | ideas\algo-lab-complete-v15\algo-lab\feed\project\STATE_PACKET_RECURRENCE_ENGINE.md | A system recorded that its own safeguards may cost it ability, and refused to lower them |
| 2 | "Never used at all: **joy, boring, tired, sleep, friend, love, wonder.**" | plans\beyond_the_plan_2026-10-13\NEGATIVE_SPACE.md | A 202,241-word plan measured for what it never says; "profit" appears 3 times |
| 3 | "A fingerprint names the recipe, not the dish." | plans\beyond_the_plan_2026-10-13\METAPHYSICS.md | It opens a real identity gap, a blend's "career", in one line |
| 4 | "A prompt that lives only in chat is a mood" | tv-core\tv_core\modgen.py | It is the argument for this whole hunt |
| 5 | "the only food is beating the null" | experiments\sketches\2026-10-10_null_survival_swarm.py | Selection pressure and falsification become one number |
| 6 | "\"Max learns\" occurs 0 times." | plans\beyond_the_plan_2026-10-13\NEGATIVE_SPACE.md | The 107 holes left for you outline a decider, not a person |
| 7 | "A tie hides a mutant." | SLOPplans\local\INSPIRATION_PACKET_2026-10-12.md | Five words of hard-won testing craft |
| 8 | "a thing that cannot be finished cannot be given" | plans\beyond_the_plan_2026-10-13\PHILOSOPHY.md | It turns a finish line into generosity |
| 9 | "every look at the plan in this session changed it" | plans\beyond_the_plan_2026-10-13\METAPHYSICS.md | The observatory's one object with no passive lens is its own plan |
| 10 | "A rule whose event is forgotten becomes superstition." | plans\beyond_the_plan_2026-10-13\METAPHYSICS.md | It treats rules as scars with dates, which makes them revivable |
| 11 | "Every organ exists, but four of them bite in production" | reports\Self limiting meta harness design.md | As of 2026-10-10, `modgen` and `crucible` had no production importer, so some reactors may sit unwired |
| 12 | "the cage is not allowed to grow just because it feels safe" | SLOPplans\local\HYBRID_PROTOCOL_2026-10-11.md | Restrictions must earn their rent too |

## What I didn't reach
- **ideas:** I sampled only algo-lab v15 and listed 4 zips, each capped at its first 45 entries (the two I relied on hold 360 and 193). The `algo-lab-*` zips are unopened, as are the `INSPIRATIONS.md` and `FINDINGS.md` inside the 2026-10-07 zip.
- **SLOPplans:** I saw 100 of 287 file names and read about 5 files. `from_cloud_branches`, `PROPOSALS_2026-10-11.md` and `IDEA_LEDGER_2026-10-07.md` are unread.
- **Claude outputs:** I read only 4 files, and glob output was cut off inside the YouTube captions, so the rest is unseen.
- **experiments:** the glob stopped at 100 of the `.py` files, so later scripts may be missing.
- **plans:**
  - `from_conversations` got one keyword-count grep and one file read.
  - In `beyond_the_plan`, `ANSWERS.md` and `plan_versions` are unread, and the compound rows I read stop around CF24, plus group L.
  - `dreamy-rubin` was listed, with its index unread.
  - Of the `MAX_*` files, I read 3 in part and `MAX_CARD_HYBRIDS_AFTER_PHASE6_2026-10-31.md` in full; the rest went unopened, including `MAX_IMPOSTORS_2026-10-18.md` and the card scans. The Impostor Lab was read only through about line 84.
- **Other folders:**
  - `tv-blend` and `tv-lens` were headers only. The tv-lens files I sampled look like instruments rather than generators, and I skipped `wacky` as already known.
  - `quality-kit` was `meta.py` only, and it is not a reactor.
  - `research_notes` was listed, not read. `rescued` got one file, and `reports` a handful.
  - Personal notes: 2 of 7 files read, with no long quotes.
- **Outside your folder list:** I read the head of `C:\Autotrade\tv-core\tv_core\modgen.py` and one count on tv-blend to follow threads, because `modgen` stopped me. `C:\Users\Max\Private` stayed untouched.
- **Not checked:** I did not confirm that any listed reactor still runs, and the wiring claim in fascination 11 is three weeks old.
