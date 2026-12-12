# Way 1: prompt 8 taken literally (2026-10-26, session b0f113f4)

Max asked for prompt 8 to be done two ways: as written (this file) and as a sharpened prompt with its own
execution (`WAY2_EDITED_2026-10-26.md`). Each file keeps its own queue. Everything below was run in this
session; the numbers are from the outputs seen.

Prompt 8, its four asks: (a) can people who install the public plugin send ratings right away, and what small
onboarding should they get; (b) should most of the ~750 custom skills be bundled into the public pack, and how;
(c) expand the prompt into fascinating, useful, reasonable goals and pursue them or set up future sessions;
(d) heavy internet research on skills, plugins, marketplaces, feedback habits and onboarding.

## (a) Can a new installer send ratings right away? What should they be told?

**Answer: yes, after v20.0.12. Before it, the usual first run could not be rated.**

What the tool itself says (`maestro.py contribute`, run on this machine): 65 runs scored, 91 FIT verdicts, 0 ratings
by the owner, 69 by Claude, private mode ON. Three tiers of help: 30 seconds (`thumbs last up|down`, `doctor`),
5 minutes (`share --preview`, then `private off` and `share --issue`), 1 hour (`eval`, `findable`, `probe`).

The stranger test (an empty home folder as HOME and USERPROFILE, the live skill folder as the install):

| step | result |
|---|---|
| `doctor` | 11 of 12 pass in 18.8 s; the one miss is "hindsight cache none", expected on a fresh install; library 781 skills, 688 cards current, 0 stale |
| first `score` ("is there a skill for merging two PDF files into one") | 1 m 31 s, almost all of it the first index build; verdict QUICK; picks anthropic-skills:pdf and skill-retire; cost about 178 tokens |
| `thumbs last up` | **failed**: RUN_UNKNOWN, no score run "last". A QUICK verdict writes a TRIAGE row and no SCORE row, so the 30-second tier of `contribute` did not work on the run every stranger makes first |
| `share --preview` | 0 rows, sender id 9cd6bce19ae5 |
| `private off` then `share --issue` | wrote a 127-byte bundle with 0 rows and printed a prefilled issue link. The bundle landed in the current folder, which was the skill folder, not in the state folder |

The defect is fixed in v20.0.12 (`concert.py`): `thumbs last` now reaches the latest QUICK or SKIP note and rates
its picks under a run id `quick-<t>`, marked quick. Re-run as the stranger: "THUMBS UP by the owner on run
quick-1793023546: anthropic-skills:pdf, skill-retire (topic 5)", and `share --preview` then showed 2 skill rows.
Selftest 18 of 18 in concert, the full `--selftest` green.

Onboarding that fits "small and non-intrusive": the CHANGELOG line and `contribute` already say it; the one
sentence worth adding to WELCOME.md is that the first `score` takes about a minute and a half on a library of
780 skills because it builds the index once. Not added this session (text change in a file Max may want to word).

Open finding for Max: `share --issue` writes its bundle to the current folder. The state folder would be the
tidier place. Decision item in the session report.

## (b) Bundle most of the ~750 custom skills into the public pack?

**Answer: not most of them, and not by hand. The measurements say why.**

- `maestro.py cost --listing` (v20.0.11, this library): 817 skills seen, 738 name-only, about 12,979 tokens per
  session start (6.5 percent of a 200,000-token window). If every skill were described: about 122,556 tokens
  (61.3 percent). A pack that ships hundreds of described skills costs its installer most of their window
  before they type a word.
- `pack_build.py --suggest` (skills-extras): a candidate tier from what this machine's sessions really read,
  ran, judged and rated. Real run: 524 ledger rows, 67 evidenced skills, 64 candidates after excluding the 3 in
  the skill-maestro plugin; the Point of view family alone holds 22 and needs pov-core. It writes nothing; a
  tier is added to pack_tiers.json by hand.
- No tier was published. The 64-candidate list is the honest "how": evidence-ranked, family by family, with the
  engine each family needs named.

## (c) Expand into goals; pursue or set up

Done earlier in this lane and recorded: the seven-strategy brainstorm (Maestro run 6adcb5dfce, rated), the
eight-item menu Max answered ("1 yes, 2, 30, 3, yes, 4 show, 5 index, 6 later"), `claims.md` (8 forecast
claims with dates and refuters) and `queue_draft.md` (14 steps, 3 marked dead-end by means-ends-swap). The
ROADMAP gained "Dates and refuters" (Autotrade 0eade9a).

Expected-return ranking of what is still open, highest first, by this session's reading:

1. Rate the 11 unrated runs or close the stale ones (`debt --close-older-than 3`): minutes, and it is the only
   input that improves the next pick.
2. Awesome-list submission on or after 2026-11-08 (draft ready, Max fills the form).
3. Item 6, cross-library test: heavy, later, on a quiet machine.
4. Item 7, community eval: waits for 3 senders; nothing to do until bundles arrive.

## (d) Heavy internet research

Notes A, B and C were written earlier in the lane. Note D (social and video) was written by a background agent
this session and copied to `research_2026-10-26_D_social_video.md` beside this file: 203 lines, 0 home-path
hits. In short: no skill rating system was found anywhere; projects see about one report per ten failures;
a 72-skill listing was measured at about 5,400 tokens per session against about 1,800 with 17 skills; Windows
installs break; no YouTube transcript was reachable; Reddit was blocked and not retried; 0 X posts found.
The note ends with "10 lines for the author of a skill-router plugin".

## Queue (Way 1)

1. Decide where `share --issue` writes its bundle (Max; see the report's menu).
2. Rate or close the 11 unrated runs (Max, minutes).
3. One sentence in WELCOME.md about the first-score minute and a half (Claude, after Max's word on wording).
4. Item 6 cross-library test when the machine is free (heavy).
5. Item 7 when 3 bundles exist.
