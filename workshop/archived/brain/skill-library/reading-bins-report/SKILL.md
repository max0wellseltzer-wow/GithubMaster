---
name: reading-bins-report
description: Report reading triage as the five bins with all counts and the next decider. Use this whenever a source has been triaged and a summary is due.
---

# reading-bins-report

1. Update CLAIMS.json with final bins.
2. Run `pk.py bins CLAIMS.json`.
3. Print all counts including zeros.
4. Add the publication honesty line stating what was and was not reproduced.

Parents: idle-load-sweeper (group and count) x traffic-light (status board) x TRIAGE

Status: Method using protocol-kit's commands; not yet tested on this project.
