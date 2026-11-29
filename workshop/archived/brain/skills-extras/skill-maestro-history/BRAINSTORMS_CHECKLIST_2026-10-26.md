# The four brainstorms, item by item (2026-10-26, session b0f113f4)

Max's queue item, verbatim: "After you are completly done with everything I hd previously listed do all the useful
and productive things all 4 previous brainstorming sessions produced, consider constructing even more brainstrorm
sessins to help us with implimenting the helpful, useful, intresting, and productive things all4 previous
brainstorming sessions produced. Do this only when the previous tasks and assignments are done."

Assumption, stated because the prompt does not name them: the four brainstorms are (1) the seven-strategy menu,
(2) research notes A, B, C with `claims.md` and `queue_draft.md`, (3) `SKILLS_FROM_SESSION_2026-10-24.md` and
(4) `THREAD_skill-maestro_2026-10-25.md`. Labels: DONE (earlier, with its evidence), DONE NOW (this session),
NEEDS MAX (his word, his hands or his money), LATER (why not now), DROPPED (why). The Maestro was run on the queue
item (run c06636fab3: open-steps-sweep, horizontal-transfer, finish-everything, cross-breed, session-roster);
finish-everything's checker was tried on this list, the other picks rated unused.

## Brainstorm 1: the seven-strategy menu (8 items; Max: "1 yes, 2, 30, 3, yes, 4 show, 5 index, 6 later")

| item | status | evidence |
|---|---|---|
| 1 public READMEs | DONE | science-personas d59bf5d, skill-maestro 79d92ba |
| 2 roadmap dates and refuters | DONE | Autotrade 0eade9a |
| 3 `cost --listing` | DONE | v20.0.11, Autotrade 4f59d75, public 0da094d |
| 4 `pack_build.py --suggest` | DONE | Autotrade 82802e0; 64 candidates shown, no tier added |
| 5 awesome-list draft | DONE | `AWESOME_LIST_DRAFT_2026-10-26.md`, Autotrade 29384a0; submission NEEDS MAX on or after 2026-11-08 |
| 6 cross-library test | LATER | Max said later; heavy on a 3.9 GB machine, one job at a time |
| 7 community eval | LATER | waits for 3 senders; 0 bundles received so far |
| 8 | DONE | closed in the earlier session |

## Brainstorm 2: research A, B, C with `claims.md` (8 claims) and `queue_draft.md` (14 steps)

| step | status | evidence or reason |
|---|---|---|
| publish science-personas | DONE | 26d6f0e v0.1.0 |
| link science-personas from the skill-maestro README | DONE | item 1 above |
| write `pack_build --suggest` | DONE | item 4 above |
| build the next tier and publish it | NEEDS MAX | publishing is outward; the 64-candidate list is in the session report |
| community atlas of purposes | LATER | nothing to cluster until bundles arrive |
| collect three bundles | LATER | depends on strangers; v20.0.12 removed the one defect that stopped a first rating |
| `eval --community` | LATER | same |
| `share --modes` | LATER | small, but it ships a new surface; after Max says the pack direction |
| `claude plugin eval` whisper on and off | LATER | heavy; one job at a time |
| icon for the plugin packs | LATER | cosmetic; not checked whether plugin.json carries one |
| post the pack links on the social web | NEEDS MAX | outward |
| rate the unrated runs | NEEDS MAX | 12 runs in `debt` now; only the owner's ratings count as evidence |
| delete the old pack folders in the scratchpad | DROPPED | this session's scratchpad holds no old pack folder (listed: the two live clones and this session's own work folders) |
| tell Max the result | DONE NOW | the session report |

The 8 claims keep their dates and refuters; none is testable before strangers install.

## Brainstorm 3: `SKILLS_FROM_SESSION_2026-10-24.md`, "Found along the way" and after

| item | status | evidence or reason |
|---|---|---|
| two scheduled tasks skip missed runs | DONE | harvest-fred and tv-forward-1h-kraken re-registered with StartWhenAvailable |
| tv-forward-1h StartWhenAvailable=False, limit PT72H | NEEDS MAX | report only; changing a scheduled task is his call |
| landing_guard.py names an old skill folder | LATER | one line (line 9, conflict-marker-gate, folder absent); a peer's tool, a code change to land on its own |
| import_audit auto-fix dropped two imports and 8 noqa reasons | LATER | needs the diff reread before any fix; not a skill-maestro lane file |
| HARVEST_CONTACT probably done | DONE | the env var is set, per that file |
| other sessions' unlanded global skill edits | LATER | theirs |
| moment-whisper wired | DONE | 3 hook entries in the user settings, 1 in Autotrade's |
| harvest-fred downloads nothing: free disk would fall below 40 GB | NEEDS MAX | disk space or a lower floor; his machine |

## Brainstorm 4: `THREAD_skill-maestro_2026-10-25.md`

| item | status | evidence or reason |
|---|---|---|
| A to E | DONE | closed in the thread |
| 3 and 4 | DONE | closed in the thread |
| eval numbers IN FLIGHT (maestro@1 9/58 against 14/58; global 79 probes @1 19/79, @3 36/79, pool@40 66/79) | LATER | a re-measure is a heavy run; recorded, not re-run today |
| LICENSE holder name | DONE | default used, Max did not object |

## More brainstorms?

Max asked to consider more sessions to help implement the above. The count says no, not yet: of the open items,
the NEEDS MAX ones wait on one reply each and the LATER ones wait on bundles, a quiet machine or a decision.
A brainstorm adds items; none of the open ones lacks a plan. The one cheap frame worth its lines, view from the
end: a month from now the only things that will have mattered are whether any stranger sent a bundle and whether
Max rated his own runs. Both are already first on the menu. The next brainstorm is earned when the first bundle
arrives.

## What was done now, cheaply and safely

- v20.0.12 (the thumbs fix) mirrored to the three copies and the public clone, CHANGELOG lines, version bumps.
- Note D copied beside this file. WAY1 and WAY2 files written.
- The Maestro run on the queue item closed with ratings, so it is not new debt.

## Updates 2026-10-28 (session 2f93a15a; rows above are left as written)

| Row | Now | Evidence |
|---|---|---|
| landing_guard.py names an old skill folder | DONE | tools/landing_guard.py line 9 now names precommit-bundle marker_gate; its selftest PASS |
| icon for the plugin packs | LATER | checked: `icon` is a documented plugin.json field (code.claude.com plugins-reference, "Directory listing fields"): a path to an image inside the plugin, read only by Anthropic's directory listing, "Claude Code doesn't read it". The pack has no icon and no image. Add one with the directory submission (a publishing step, Max's call) |
| import_audit auto-fix dropped two imports and 8 noqa reasons | DONE | reread 318eb69 vs its parent with import_audit: pyarrow probe was already restored there; the sklearn `cosine_similarity` loss is harmless (HAVE_SKLEARN is still set by the TfidfVectorizer import in the same try). 318eb69 had swapped 10 specific noqa reasons for generic ones (some wrong, e.g. "one-shot experiment" in a test); all 10 put back by exact_patch, comment-only; agent_harness's reason was already back as a plain comment. ruff: the same 3 findings as HEAD, none new; test_calendar_facts 14 passed, test_fast_indicators 25 passed |
| icon for the plugin packs (CORRECTION to the row above) | DONE | the row above is wrong: the pack has shipped `.claude-plugin/icon.png` since v20.0.6; only plugin.json's `icon` field was missing. Pack v20.1.1 adds `"icon": "./.claude-plugin/icon.png"`; `claude plugin validate .` -> Validation passed |
| `claude plugin eval`: whisper on vs off | NOT RUN (on purpose) | the A/B it was for is gone: Max removed the whisper hook (session 3be599ca) and the pack ships no hook; every case is a full billed `claude` child on Max's credential; the real-data measure already exists (hindsight FOLLOWED 14/46). A Skill-trigger eval is on Max's menu instead (billed, his call) |
| final selftests after the K3 cap, the readers and the pattern fix | DONE | maestro 126/126, concert 23/23, hindsight 32/32, phase 26/26, scrub 9/9, modes 15/15; approval-ledger 15 PASS 0 FAIL; consent-scope 14 PASS 0 FAIL; landing_guard 12 PASS; doctor 13 ok 0 not-ok; scenarios A-G and C2 8/8 rc 0 |
| plugin pack synced to the live skill | DONE | pack 20.0.19 -> 20.1.1: SKILL.md, maestro.py, hindsight.py, evals/scenarios.py copied as LF; CHANGELOG got the v20.1.0 and v20.1.1 lines added (not copied over); owner scan clean on all five; pack maestro --selftest 126/126, hindsight 32/32, scrub 9/9 |
| strangers' table, pass 1 (20.1.1 from GitHub, empty home) | DONE | row 01 took 557 s; row 03b timed out at 900 s and crashed the table; fixed in v20.1.2 (root 6ab10bd0, public 8f54fa5) |
| strangers' table, pass 2 (20.1.2) | DONE | 03b SELFTEST FAIL 127/128 (scrub 8/9 in a sandboxed home), 06 --no-ledger wrote health.json and registry.json; both fixed in v20.1.3 (root 0e57d903, public e2476c1); selftest 129/129 |
| strangers' table, pass 3 (20.1.3) and rows 11-12 | DONE | 20 of 22 rows GOOD; 02b ROUGH (personal needs fastembed, known); row 11 ROUGH: uninstall leaves `skill-maestro-state/` and the orphaned cache, now said in the README (v20.1.4); the full table is in SESSION_RECORD_b0f113f4 |
| the six code-type survey rows, retested end to end | DONE | v20.1.5 (root e62798eb, public f9a4b55, #41 comment 6466592196): marvey partial -> works (6/6 own asks; PASS on tv-screener); ferryman, loomwright, pruner, rootmend, splicer stay partial (1-2 of 6 own asks route elsewhere; each row names the miss). The retest found two code-types bugs, fixed: a vacuous new test read red at base and passed (at_base now copies the diff's test files; a mutant removing the copy is caught), and `#<type> on` crashed with no ~/.claude (save_sticky makes the folder); code-types selftest 23/23 |
