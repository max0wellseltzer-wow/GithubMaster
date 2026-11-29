---
name: lp-seal-single-point
description: Find the one shared assumption in the living prompt seal chain and test it. Use this whenever Max relies on a seal as proof of integrity.
---

# lp-seal-single-point

1. Run `find . -name seal_2026-10-09.json -not -path './.git/*' -exec grep -noE '"[A-Za-z_]+": *"[0-9a-f]{64}"' {} +` to show every sha the seal stores and its field name.
2. Run `git log --name-only --format=%h -3` and see whether one commit changes both the seal and the sealed file by the same writer.
3. In a scratch copy, edit both, run the recheck, and report whether it detects nothing.

Parents: blockchain-decisions (hash seal) x hostile-caller-pass (attacker's view) x P3 single point of failure

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 2). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
