# Quality bar for every idea

Repo: /home/user/GithubMaster. Never edit repo files. Read files by line range or grep, not whole big files.

For EACH input line:
1. Open the cited file. Find the exact spot (function or line) the idea is about.
2. Decide:
   - KEEP+SHARPEN: claim is true, not already done. Rewrite with the real specifics (function name, line number, real number/value from the code).
   - CUT: claim is false, already done, generic (could apply to any repo: "add --json", "add docstring", "add README", "link X for traceability", "add tests" with no named case), or trivial. Replace it with a NEW idea you found by reading the same file or folder, meeting the same bar.
3. Every output idea must be concrete enough that someone could start work with no further research.

Output line format (one per line, no blank lines, no headers, no numbering):
`- [S|M|L] path/in/repo:LINE — Now: what the code/doc does today (fact you saw). Do: the exact change. Why: the gain.`
S = under 1h, M = a day, L = bigger.

Count rule: output line count == input line count. Verify with `wc -l`.
No idea may duplicate another in /tmp/claude-0/-home-user-GithubMaster/dfc7faa5-343d-50ac-8c35-3848eafc0f99/scratchpad/ideas/all.md beyond the one you are replacing (grep to check).
Last line of reply: `kept N, sharpened N, cut+replaced N`.
