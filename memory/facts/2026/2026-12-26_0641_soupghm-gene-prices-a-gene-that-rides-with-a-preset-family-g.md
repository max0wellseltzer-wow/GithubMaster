---
type: facts
date: 2026-12-26T06:41:16Z
generated: { by: claude-code, at: 2026-12-26T06:41:16Z }
verified:
sources:
  - read again 2026-12-31 on master 5de1d3db: the proof holds, and the files below are stamped as they are there
  - workshop/research/2026-12-14_primordial-soup/judging/crossings.txt
  - checked 2026-12-26: the HITCHHIKERS rule in soupGHM.py, DEFAULT in everywhereGHM.py, soup-champion.json
stale_after: 
replaces: memory/facts/2026/2026-12-14_1830_soupghm-gene-prices-hitchhikers-and-the-default-preset-s-qua.md
files: loadout/presets/everywhereGHM.py@b44866aa loadout/presets/experiments/soup/soup-champion.json@6f1936cf
proof: python -S -B -c "d = [l.split('=')[1].split()[0].strip(chr(34)) for l in open('loadout/presets/everywhereGHM.py', encoding='utf-8') if l.startswith('DEFAULT =')]; assert d == ['keel'], d; assert 'HITCHHIKER' in open('workshop/bench/soupGHM.py', encoding='utf-8').read(), 'soupGHM.py has no HITCHHIKER verdict'; print('the default is keel; soupGHM.py has the HITCHHIKER verdict')"
half: 7d
---
# soupGHM gene prices: a gene that rides with a preset family gets the family's price

2026-12-14 (primordial soup, judged; records in workshop/research/2026-12-14_primordial-soup/judging/). A single gene that rides with a preset family gets the family's price: set:skillListingMaxDescChars=250, in 12 lean presets, was priced +33.5 RIGHT points. soupGHM cross gives a child whose edge is such a gene the verdict HITCHHIKER, never KEEP (9 of the 66 crossings in crossings.txt). soup-champion was the default then (2026-12-13 to 2026-12-17, README.md); the default now is keel (DEFAULT in loadout/presets/everywhereGHM.py). effortLevel low, priced at -30 RIGHT points, was taken out of soup-champion on 2026-12-14 (the `for` line of loadout/presets/experiments/soup/soup-champion.json), so the older note's open question is closed.
