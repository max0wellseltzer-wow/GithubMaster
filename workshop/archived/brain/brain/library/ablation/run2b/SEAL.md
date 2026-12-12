# SEAL: ablation replay run 2b (PREREG_run2b.md)

- Sealed at (UTC): 2026-11-05 15:17:14 UTC (`date -u`)
- Checkout commit (`git log -1 --format=%H`): 8d6c1fc7595b0efb74888a8d28b249389ddb0a36
- Checkout branch (`git log -1 --format=%D`): HEAD -> claude/admiring-goldberg-ozyslv, origin/claude/admiring-goldberg-ozyslv
- Plan sealed: /home/user/Autotrade/brain/library/ablation/run2b/PREREG_run2b.md
- Parent seal: /home/user/Autotrade/agent-reports/prereg/2026-11-05-PREREG_run2-SEAL.md

## Hashes (sha256, from `sha256sum` at seal time)

| File | sha256 |
|---|---|
| brain/library/ablation/run2b/PREREG_run2b.md | c81908310aabb556b587cf95aaa37a30206bb0fbe31d5f0b7a0cbd15f6b86e75 |
| brain/library/ablation/run2b/questions_run2b.json | f05b21aa3645aec3f52801b48f0b508aaec10095ea0fdf45dfb25ce403e18b6f |
| brain/library/ablation/run2b/questions_sib_draft.json | ab2a3fdbf329181338085a30d9cb387c83e5f5d121ac284a8adf4e89dd320068 |
| brain/library/ablation/run2b/sibling_bank_raw.json | 7ae130c4c2bab840274e24cf88abc90d894c79d0e61e9050f36e2347e6e81678 |
| brain/library/ablation/run2b/verify2b.py | 58c53dc092c74c49d4d59901d9e1379c264bdbc464bb662b623e871b2ab02051 |
| brain/library/ablation/run2b/verify2b.log | 7d743e121282349905fcefaf52b6e1b095ec826e6609fc917dd94f9d7e31f465 |
| brain/library/ablation/run2b/manifest.json | b20de17fc0607d7372c6a63a2045abdbb9fec1f0e3cd46ee92e839b3a92fbe19 |
| brain/library/ablation/run2/replay2.py | 732f78d8587a91684f62ea7cda7bed852f058e70dade0c31029de449e7184263 |
| brain/library/ablation/run2/analyze2.py | 09224f5b47df174eb9f8fd1c745dde1af263c8c30b9e46e7d35953939c99dcec |

## What was promised

The bank of 17 questions in `questions_run2b.json` comes from eleven sibling sessions that answered after run 2 was sealed. It was reduced from 20 sent questions by removing duplicates, facts also in AGENTS.md, facts whose truth lives outside the arms, and the ripe-seed question; `verify2b.py` then kept 17, all memory kind. The run makes 170 scored calls (17 items x 5 arms x 2 trials) with the unchanged `run2/replay2.py`, under a $10 cap, and is read exactly once through `run2/analyze2.py --questions questions_run2b.json` on the complete `results.jsonl`. The readings are fixed in advance: R1 replicates the lookup result if pass(full) minus pass(none) is at least 0.50 with paired sign-flip p below 0.05 and full no more costly per run than none, and fails if the difference is under 0.25; R2 reports the refuters' guessability flags; R3 reports the pruned brain; R4 reads ask.py against full on brain facts; the minimal arm is reported on its 5 CONTEXT.md-reachable items against the other 12.

Anything done later that is not in PREREG_run2b.md is a deviation to be reported, not a result.

## Notes at seal time

- The header of PREREG_run2b.md reads "Written 2026-11-05 at 15:20 UTC". At sealing, `date -u` read 15:17:03 UTC, earlier than that header time. The header time is therefore not reliable. The seal fixes the file's content by hash, not by that header time.
- The seal covers only the hashes above. It does not cover `results.jsonl`, which had not been created or opened by this seal.
