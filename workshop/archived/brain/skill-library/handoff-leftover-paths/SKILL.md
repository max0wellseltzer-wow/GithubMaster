---
name: handoff-leftover-paths
description: Lists which paths named in the live-data handoff prompt are absent from this checkout and reads what its closing word binds. Use this whenever the unfinished PC to cloud prompt is reopened or considered for reuse.
---

# handoff-leftover-paths

1. Run `awk '{while(match($0,/[A-Za-z0-9_.\/-]+\.(py|md|jsonl|json|csv|txt|bat|ps1)/)){p=substr($0,RSTART,RLENGTH);$0=substr($0,RSTART+RLENGTH);if(!(p in s)){s[p]=1;n++;if((getline x < p)>=0)ok++;else print p}}} END{print ok+0,n+0}' plans/PC_PROMPT_LIVE_DATA_2026-10-13.md` to print absent paths, then found and total.
2. Run `tail -n 4 plans/PC_PROMPT_LIVE_DATA_2026-10-13.md` to read what must travel together.
3. Report absent paths as open parts, not faults. Grade the finding S0-S3 per harnesses/audit/crucible.md.

Born from: birth-by-use. Parents: session-undertaker, live-preflight.

Status: Read and kept by a living Claude (useful 2, fascinating 1): found 9 of 12 paths named in an old handoff prompt absent; a real staleness test before reuse. Commands checked, status PASS. Not yet shown to help on a real task.
