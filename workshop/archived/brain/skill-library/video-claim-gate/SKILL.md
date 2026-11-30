---
name: video-claim-gate
description: Turn a video or talk into a list of claims with timestamps and run them through the two gates. Use this whenever Max shares a video with strong claims.
---

# video-claim-gate

1. Get the transcript from Max or a file; do not guess missing parts.
2. Extract claims with the time they were stated.
3. Mark those with a verifiable number or method.
4. Run VERIFY on the cheapest first, then the novelty search, and keep order in CLAIMS.json for `pk.py gates`.

Parents: texture-view (rough versus smooth wording) x microscope (expand claims into parts) x TRIAGE

Status: Method using protocol-kit's commands; not yet tested on this project.
