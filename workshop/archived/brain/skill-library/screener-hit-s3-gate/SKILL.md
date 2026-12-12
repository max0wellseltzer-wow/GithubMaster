---
name: screener-hit-s3-gate
description: Treats every new screener hit as an S3 speculation until a named decider has been run on it. Use this whenever a tv-screener result looks like an edge and someone wants to build on it.
---

# screener-hit-s3-gate

1. Write the hit into a CLAIMS.json entry with grade S3 and a named cheap decider, for example a shuffled-universe rerun.
2. Run `python ../protocol-kit/scripts/pk.py grade CLAIMS.json` and read which entries lack a decider.
3. Grep GRAVEYARD.md for the rule's indicators before spending compute.
4. Run the decider, then upgrade the grade only to what its printed residual supports.

Parents: dead-lane-check (look the lane up first) x pre-register (freeze bar before the run) x GRADES

Status: Method using protocol-kit's commands; not yet tested on this project.
