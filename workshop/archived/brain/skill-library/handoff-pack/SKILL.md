---
name: handoff-pack
description: Write an info pack that lets another Claude instance (cloud, a new PC session, a peer) pick up real work at once - where things are, what it cannot see, the rules, claimable jobs with a definition of done, how to hand work back, and the spirit. Use when Max asks for instructions/tasks/inspiration for other Claude instances, before ending a session that leaves work, or when cloud sessions need jobs.
---

# handoff-pack

Built from CLOUD_CLAUDE_PACK_2026-10-11.md (C:\Autotrade, on GitHub main), announced on mailbox issue #41. Within hours a
cloud instance claimed job C4 with the job id, worked on a branch and reported back - the pack worked because each part
answered a question the reader would otherwise have had to ask.

## The seven parts (in this order)
1. **Where things are** - repo URLs and branches, the mailbox and its post header (FROM / TO / TOPIC / NEEDS), the
   three files to read first. Say plainly where the pack itself lives, as a full path AND a link ("on main" alone means
   nothing to Max).
2. **What you cannot see** - data folders not in git, keys, local caches; and how to ask for a real sample (NEEDS: pc,
   with the exact URL and row count).
3. **What the system does in 30 seconds** - including the honest state ("no edge found yet").
4. **Rules** - at most ten, each one line, the ones that bite newcomers (no secrets, never weaken a test, register every
   test, no network in tests, no money, never push to main: use `claude/<job>-<date>`).
5. **Jobs** - 5-10, each with an id (C1...), why it matters, and a definition of done that can be checked (fixtures, a
   test that fails on the old bug, planted bugs caught, a report). Fit the job to what the reader can actually reach.
6. **How to hand back** - branch, what to run, what to post (files, tests added, planted bugs caught of tried, what you
   could NOT run, doubts), errata for mistakes found.
7. **Inspirations** - the few principles that made the best work here, each tied to a real moment (measure first, prove
   the fast path, plant the bug, say nothing rather than guess, falsify first, look for the batch endpoint).

## After writing
- secretscan the file; commit it by name; push; post a short pointer on the mailbox naming the jobs.
- Watch the mailbox for claims; record who took which job, so two instances never build the same thing (the PC took C3
  itself on 10-12 and said so on #41 before building).
- Keep the pack current: mark jobs taken/done; a stale pack sends readers to finished work.

## The tool (ships with this skill)
```
python pack_check.py path/to/CLOUD_CLAUDE_PACK_<date>.md    # exit 1 + PROBLEM lines if incomplete
python pack_check.py --selftest
```
Checks the seven parts are present and in order, the "where" part has a full path AND a link, rules are at most ten
one-liners, there are 5-10 jobs with unique ids and a definition of done each, lists jobs marked TAKEN/CLAIMED/DONE,
and refuses a secret-shaped string. It checks that the reader's questions are answered, not whether the jobs are good.

## Plan lookup and every plan version, for a new instance (2026-10-15)

Max asked: "so I can start a new instance and tell it to check if my plan covers something", "how do I tell a new
instance to access a new plan the way most efficient? SO I can edit it", and "access to all previous and proposed
versions of the plan". The answer is a few exact lines, not a reading list (the plan is 1.5 MB; reading it whole
forced a compaction before work started). Give Max this block to paste:

> Read plans/RULES_CARD.md in full. To check whether my plan covers <topic>: for ids run
> `python plans/plan_index.py find plans/dreamy-rubin <ID>`, for words `grep -ril "<topic>" plans/dreamy-rubin`,
> then open one span with `python plans/plan_index.py show plans/dreamy-rubin <ID>`. To change the plan, append text
> that says `supersedes plan:a-b`; never edit it in place. Old and proposed versions: plans/PLAN_VERSIONS.md.

Every version gets a fingerprint and a place: PLAN_VERSIONS.md lists where each lives (main, a tag such as
archive/plan-v3-raw-2026-10-14 for the 435 MB raw set kept off main, the backup repo). Before pushing such an index:
verify the fingerprints, check every listed path, and secret-scan. Tool (put `plan_versions.py` in this skill's folder):
```
python plan_versions.py verify plans/beyond_the_plan_2026-10-13/plan_versions   -> 49 files in manifest, 0 missing or different
python plan_versions.py paths plans/PLAN_VERSIONS.md --root <repo>              -> PRESENT / MISSING / REF (tags) lines
python plan_versions.py build <new_versions_dir>                                -> MANIFEST.json (refuses to overwrite)
python plan_versions.py --selftest                                              # 8/8
```
Real run 2026-10-16: verify reproduced the 2026-10-15 result (49 of 49 match); `paths` found 21 paths, all present but
`plans/tv_blend_v3_raw/everything/` - which PLAN_VERSIONS.md itself says is kept off main in the tag, so a MISSING
inside a "kept off main" section means "check the tag", not "lost". Reads verify_manifest.py's manifest shape. Planted 1, caught 1 (fingerprint check disabled).

## What each environment can do - measured, not assumed (added 2026-10-16)
Jobs were handed to environments that could not do them (mailbox layer of the 10-16 mining): the cloud got GitHub
403 creating a repo ("Autotrade-tv-blend was NOT created", 10-12T09:44), could not read vendor terms, needed
data.binance.vision allowed; the PC was classifier-blocked creating the same repo (10-12T21:02); cloud jobs C1-C10
had to be re-routed and eager-cray's repo creation waited a day. Before handing a job across, each environment
probes itself once, the rows become one table in the pack, and each job is routed against it:
```
python env_matrix.py probe --name pc --out pc.json --domain api.github.com --domain data.binance.vision --key ALPACA_API_KEY_ID --declare repo-create=no
python env_matrix.py matrix pc.json cloud.json          # markdown table for part 2 of the pack
python env_matrix.py route --needs windows,gh-auth,domain:data.binance.vision pc.json cloud.json
pc: CAN
cloud: CANNOT - windows=no, domain:data.binance.vision=no
ROUTE: pc                                               # exit 1 + "ROUTE: none" when no environment can
python env_matrix.py --selftest                         # 11 PASS lines (a local socket, no internet)
```
Measured: os, windows, python, git, gh, gh-auth (exit code only), each domain (TCP connect to 443, nothing sent),
each key NAME (set or not; the value is never read into the row), each writable dir (temp file made and deleted).
What only doing it would prove (create a repo, push to a repo, read a terms page) is `--declare`d and shown as
"(decl.)" with its date; missing is "?", and route treats "?" as cannot. Name the job's needs in the pack's job line.
Real run 2026-10-16 on this PC: Windows, Python 3.13, git, gh authenticated, api.github.com and data.binance.vision
reachable, ALPACA_API_KEY_ID not set in this shell, repo-create declared no. Planted 5, caught 5.
