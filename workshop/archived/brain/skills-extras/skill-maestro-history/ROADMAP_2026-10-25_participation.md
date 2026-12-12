# skill-maestro: participation roadmap (2026-10-25)

Written by PC session max-3f (b0f113f4) from Max's prompts 8, 9 and 10 of 2026-10-25 (archived in
`C:\Autotrade\MAX_PROMPTS_2026-10-23.md`) and the three research notes beside this file
(`research_2026-10-25_A_skills_ecosystem.md`, `_B_feedback_patterns.md`, `_C_big_packs.md`). Goals, not orders.
Each goal says why it is worth it, what "done" looks like, and whether it is DONE, SET UP (a future session can
start from a file) or OPEN (Max's decision first).

## What Max asked, in one line each

- Prompt 8: can people who install the Maestro send ratings right away; a small, never-inconvenient note on how to
  help; a tutorial for new users; more of our custom skills in the public pack; add fascinating, useful and
  reasonable goals and pursue them or set future sessions up cleanly; research the social web first.
- Prompt 9: cross-pollinate everything with "get people participating in the improvement of the Maestro in the
  least invasive, most empowering and freeing ways, as much as the people wish to".
- Prompt 10 (last): can people customize the Maestro (modes, presets, settings) for their own use cases.

## The principle (from research B, kept as a rule)

Nothing leaves a user's machine until that person acts. The Maestro never prompts, never phones home, never
backfills consent. Help is offered once, where the person already is (`doctor`, `WELCOME.md`), as a list they
can ignore at zero cost. `DO_NOT_TRACK=1` is honoured. Private mode stays the default.

## Useful goals (the ones that make tomorrow's install better)

U1. **One command that lists every way to help, by time.** `maestro.py contribute`: 30 seconds (thumbs, a wrong
    pick, a doctor line), 5 minutes (preview a bundle, send one, report a misread prompt), 1 hour (an eval run on
    your library, a findable fix, a probe-line pull request). Shows your own counts and your private status.
    Pointed to once from `doctor` (HELP line) and `WELCOME.md`. DONE in v20.0.10.
U2. **Send ratings in two commands, after reading them.** `share --preview` prints the bundle and writes nothing;
    `share --issue` writes the masked file and prints a prefilled GitHub issue link (under 7,500 characters, no
    rows in the URL: they travel in the attached file). Issue templates on the repository (ratings bundle, wrong
    pick) make intake cheap. DONE in v20.0.10.
U3. **Say what leaves the machine.** SHARING.md "What leaves your machine": collected, never collected, the off
    switches (`private`, `--no-ledger`, `MAESTRO_NO_LEDGER`, `DO_NOT_TRACK`). README trust block: who publishes,
    which hooks run, what Bash runs, the token cost, the update path and the plugin-cache workaround. DONE.
U4. **The new-user path is three commands and one keystroke.** WELCOME.md step 3 is `thumbs last up` (or
    `down`); the two v12-era dictionary lines that no longer match the sheet are gone. DONE.
U5. **A builder for de-identified sub-plugins.** `C:\Autotrade\skills-extras\pack_build.py` with
    `pack_tiers.json`: copies a named tier of the library, scrubs home paths, workspace roots and the owner's name,
    refuses on secret shapes, e-mail shapes or leftovers, writes `plugin.json`, prints the marketplace entry and
    the `claude plugin validate --strict` line. Dry run by default. First tier: `science-personas` (the 16 skills
    with zero owner mentions in the inventory of 2026-10-25). SET UP: publishing any tier is Max's decision.
U6. **People's own modes.** `modes.json` in the state folder (or `MAESTRO_MODES`): add a mode with its `when`
    text, pick range and HOW TO USE line; it is embedded like the built-ins and chosen by meaning; a user mode
    with a built-in's name overrides it. `maestro.py modes add|remove|template`. Prompt 10's answer. DONE in
    v20.0.10 (see CHANGELOG).

## Reasonable goals (the ones that keep us honest)

R1. **No telemetry, ever.** Not opt-out, not "anonymous". The research says every default-on scheme cost its
    project trust (Audacity, Go, gh 2.91). The Maestro's only channel is a file the person read and attached.
R2. **Do not publish 748 skills as one plugin.** The listing budget is about 1% of the context window; past a
    few dozen skills the rest show as bare names and routing fails (research C). Thematic sub-plugins of 10-30
    skills, off by default except a core, each built by `pack_build.py` and gated. The long tail stays private.
R3. **Every release bumps `version`** (the plugin cache never refreshes otherwise, claude-code #17361) and the
    README says so, with the by-hand workaround. Already the practice; now written down in the trust block.
R4. **Only people's ratings are evidence.** Bundles from others are data, never run, never trusted as the owner;
    each row is stamped with its sender (community.py, unchanged).

## Fascinating goals (worth a future session each; none started unless marked)

F1. **A purpose atlas across libraries.** Every bundle carries pool names, picks and FIT verdicts for tasks
    reduced to content words. With a handful of senders, the maintainer can see which *purposes* recur across
    unrelated libraries and which skill names different people independently reach for the same purpose. Output:
    a `community atlas` command that prints purpose clusters with the skills each library used for them. OPEN.
F2. **Walk-forward on everyone's prompts.** `hindsight probes` writes the test side of a split from one machine.
    Bundles with `--with-tasks` are the same thing from other machines. A `eval --community` that scores the
    frozen sheets on every sender's prompts, never tuning on them, would be the first honest cross-library
    accuracy number for any skill router. OPEN (needs 3+ senders with tasks).
F3. **Modes people wrote, shared back.** U6 gives people their own modes. A mode is six lines of plain text, so a
    `share --modes` bundle (or a `modes/` folder of pull requests) is the cheapest contribution of all, and the
    one most likely to teach the built-in list new jobs (a lawyer's "read a contract", a teacher's "mark
    essays"). OPEN; the file format exists after U6.
F4. **Eval ablation with Claude Code's own harness.** `claude plugin eval` with `tool_used: Skill` graders and
    `--ablation with-without` on the walk-forward probes would say, per prompt, whether the Maestro's note
    changed what Claude did. The whisper's follow-through has only been measured by hand (headless tests 13-15).
    OPEN; costs a session and tokens.
F5. **The sub-plugin ladder.** `pack_build.py` tiers promote a skill from the private library to a public theme
    only after it earns invocations (the ledger knows). A `pack_build.py --suggest` that reads the ledger and
    proposes the next tier from what was really used is the natural next step. OPEN.

## Dates and refuters (added 2026-10-26, Max's decision "2 30" on the brainstorm menu)

A forecast with no date can never be wrong (the falsifier pass of 2026-10-26 found six of seven in this file were
such forecasts). Each open goal now has a date and one measurable sign that it was wrong. Review date for all of
them: **2026-11-25** (30 days). On that date a session reads this table, runs the checks, and writes WRONG or
STANDS beside each line; a WRONG goal is dropped or rewritten, never quietly kept.

| goal | the forecast behind it | refuted on 2026-11-25 if | check |
|---|---|---|---|
| F1 purpose atlas | people will send bundles without being asked | no bundle from anyone other than Max arrived as an issue or pull request on either repository | `gh issue list` and `gh pr list` on both repositories |
| F2 community eval | three senders are enough to say anything | fewer than 3 senders with `--with-tasks` bundles; until then `eval --community` prints "quorum not met" and no numbers | `maestro.py community` sender count |
| F3 shared modes | people will write modes of their own | no `modes.json` or mode text was sent back by anyone | issues and pull requests on the Maestro repository |
| F4 eval ablation | the Maestro's note changes what Claude does more than 5% of the time | the ablation shows the whisper followed in fewer than 5% of prompts, with a tolerance of 2 points (under 3% is WRONG, 3-7% is unresolved, over 7% STANDS) | `claude plugin eval --ablation with-without` on the walk-forward probes |
| F5 suggest ladder | the ledger names skills other people would want | `pack_build.py --suggest` names a tier that no second person installed within 30 days of publication, or Max never publishes it | `--suggest` output on 2026-11-25 against the ledger; clone and star counts |
| the packs themselves | someone other than Max installs one | neither repository has at least one star, fork or issue from someone other than Max | `gh api repos/<owner>/<repo>` stargazers, forks, issues |

Baseline on 2026-10-26, from `gh api` traffic read this session: skill-maestro 48 clones from 25 machines in the
last two weeks, 0 views, 0 stars, 0 forks, 0 issues; science-personas 0 clones, 0 views, 0 stars.

## Not done, on purpose

- No `pack_build.py --write` was run outside the scratchpad. No sub-plugin was published.
- No hook, timer or first-run notice asks anyone for anything.
- No skill from the inventory was copied into `plugins/skill-maestro`; the 14 bundled skills are unchanged.

## For the next session

1. Read this file and `CHANGELOG.md` v20.0.10. Run `python maestro.py --selftest` (PASS) and `maestro.py doctor`.
2. If Max says yes to a `science-personas` sub-plugin: `python C:\Autotrade\skills-extras\pack_build.py --tier
   science-personas --out <scratchpad>\pack` (dry run), read the gate, then `--write`, then
   `claude plugin validate --strict`, then decide where it lives (its own repository or a second entry in the
   Maestro's marketplace.json).
3. If a bundle arrives on the repository: download to an empty folder, `maestro.py intake <folder>`, `community`.
4. F1-F5 above, in Max's order.
