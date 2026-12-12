---
name: approval-under-delegation-gap
description: Checks whether approval-ledger has words for delegated decisions, reasons or refusals, then lists delegation ids in tv-guard errata. Use this whenever a ledger line is read as Max personally deciding.
---

# approval-under-delegation-gap

1. Run `python -c "import re;a=open('skill-library/approval-ledger/SKILL.md',encoding='utf-8').read().lower();print({w:a.count(w) for w in ['delegat','reason','wait','refus','declin','revok','overturn']});e=open('tv-guard/errata.md',encoding='utf-8').read();print('delegation ids',sorted(set(re.findall(r'D[0-9]+',e))));print('lines naming Max',sum('Max' in l for l in e.splitlines()))"`.
2. Read each printed id's line in `tv-guard/errata.md`, and quote who acted and in whose name.
3. Say whether `skill-library/approval-ledger/SKILL.md` could separate a direct reply from an act under standing delegation.

Born from: negative-space. Parents: hostile-caller-pass, mimicry-trust-guard.

Status: Read and kept by a living Claude (useful 2, fascinating 2): approval-ledger has no words for delegation or refusal, so it cannot separate Max deciding from a session acting in his name. Commands checked, status PASS. Not yet shown to help on a real task.
