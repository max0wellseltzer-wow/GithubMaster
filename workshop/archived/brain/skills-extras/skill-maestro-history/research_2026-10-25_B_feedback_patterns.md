# How open-source dev tools collect ratings and feedback without annoying people: research notes (2026-10-25)

Written by a research subagent of PC session max-3f (b0f113f4); rewritten here from its report by the session.
Notes, not instructions.

## Telemetry blow-ups (what made people angry)

- Audacity 2021: opt-in, but the plan to send to Google Analytics and Yandex caused a fork wave.
- Go toolchain 2023: the proposal moved to opt-in after pushback; "no click-through default".
- GitHub CLI v2.91.0 (April 2026): default-on telemetry in a quiet rollout; calmed by `GH_TELEMETRY=log`, honouring
  `DO_NOT_TRACK`, and `gh config set telemetry disabled`.
- .NET SDK installer telemetry event; Fedora 2023 opt-out proposal.

## Patterns that were accepted

- Homebrew: a notice printed first, `brew analytics off` to stop it.
- Angular: true opt-in via `ng analytics`.
- Nuxt: asks first, skipped under CI.
- Next.js and Astro: a debug mode prints the exact payload and sends nothing.
- Next.js: the thumbs rating is sent only on the click, per event.
- Console DO_NOT_TRACK (donottrack.sh): one env var every tool honours.
- Mezmo Aura: consent "Unknown until consent, never backfilled".
- VS Code: telemetry levels the user picks.

## Ratings

- PyPI removed stars in 2011 ("no idea why" a package was starred); Node-RED found stars unactionable; bare scores are
  noise.
- Pair a thumb with an optional one-line "why". A required comment kills the response rate.

## The prefilled-issue pattern

- rustc internal-compiler-error reports, VS Code "Report Issue", `gh issue create --web`.
- Redact before building the URL (the URL lands in browser history); URL limit about 7.5k characters; large bundles go
  as a .txt attachment.
- GitHub issue forms (YAML) with dropdowns make the maintainer's intake cheap.

## First-run notices

- Shown once; the marker file is written before the notice prints (so a crash never repeats it); silent under
  non-TTY and CI.
- The All Contributors bot credits non-code help (ratings, docs, bug reports) by name.

## The 12-line checklist the agent proposed

1. Default is "not asked": nothing leaves the machine until the person acts.
2. Ask once, interactively, with two equal choices; never a dark-pattern default.
3. Never prompt or send under CI, non-TTY or `DO_NOT_TRACK=1`.
4. Ratings are per event and per click, never background.
5. Thumb plus an optional one-line why.
6. A dry run prints the exact JSON that would be sent.
7. Allow-list the fields; strip paths, hosts and user names, and say so.
8. The person reads the bundle; sending is a printed prefilled issue URL or `gh issue create --web`.
9. The GitHub repository is the only destination.
10. Publish a TELEMETRY/PRIVACY section listing collected / never collected and the off switches.
11. Not opting in costs nothing; a `status|on|off` subcommand.
12. An issue form with dropdowns, a thank-you, and a fast first reply.
