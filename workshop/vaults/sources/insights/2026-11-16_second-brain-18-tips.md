---
type: finding
source: second-brain-18-tips.txt
sha256: eae9b19cc0ae3cb8272025b831bd9792a8315e5ccdba6ac5861a95b9523629b8
characters: 40700
generated: { by: claude/haiku, at: 2026-11-17T04:22Z }
verified:
---

- Keep one routing file at the root that maps each folder to what it holds and when to use it. "it's a map, not a manual."
- Keep the root routing file under 200 lines. "And Tropic specifically recommends keeping it under 200 lines."
- Keep only one instructions file per folder, so rename a CLAUDE.md rather than duplicating it. "But don't keep both of these files because when clot finds a clot.md in your folder, it only reads that one."
- Use one shared folder with subfolders instead of several separate ones, routed by the root map. "So you really don't need multiple brains. You just need one brain with a good map."
- Keep the folder structure fixed, because changing it forces the agent to relearn locations and the map to be updated. "So a fixed folder structure is probably more important than the folder structure itself." (NOT FOUND IN THE SOURCE)
- Add a small index file to each large subfolder listing its files and what each one covers. "essentially a sub agents.mmd that lists what's in the subfolder and what each file is about."
- Store distilled insights in the knowledge folder rather than raw exports from tools. "Your second brain should be a filtered layer on top of that raw data."
- Run a scheduled update that saves only what is new or changed. "We're only saving the insights from what's new or changed."
- Run a periodic cleanup to fix broken links, duplicates, contradictions and an oversized map. "every week or two, you basically want to give your second brain a health check."
- Point skills at shared reference files in the knowledge folder instead of copying them into each skill. "pointing your skills to the reference files in your second brain"
- Cloud-hosted scheduled routines cannot read local files, so the knowledge folder must be exposed as a connector for them. "Because these routines run in the cloud, they can't reach the files on your computer anymore."
- Add a standing rule to the root map telling agents to flag conflicts with business goals rather than simply agreeing. "If a request or output conflicts with that, say so clearly instead of just agreeing."
