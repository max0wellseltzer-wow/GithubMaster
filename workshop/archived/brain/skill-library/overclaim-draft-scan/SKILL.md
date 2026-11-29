---
name: overclaim-draft-scan
description: Scan a draft for the words new, law, proven, discovery and similar that appear without gate evidence. Use this whenever a report or note is about to be sent.
---

# overclaim-draft-scan

1. Save the draft to a scratch file.
2. Run `python ../protocol-kit/scripts/pk.py overclaim FILE`.
3. For each line it prints, either add the gate evidence beside it or replace the word with a plainer one.
4. Rerun on the edited file and keep the first output in the scratch folder as the record.

Parents: tense-sort (flat certainty markers) x strip-adjectives (remove decoration) x HONESTY

Status: Method using protocol-kit's commands; not yet tested on this project.
