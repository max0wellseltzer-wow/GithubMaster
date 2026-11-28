# Verify rubric (give this to each helper that checks a chunk of ideas)

Never edit repo files. Read files by line range or grep, not whole big files.

For EACH input line:
1. Open the cited file. Find the exact spot (function or line) the idea is about.
2. Decide:
   - KEEP+SHARPEN: the claim is true and not already done. Rewrite it with the real specifics: function name,
     line number, the real number or value from the code.
   - CUT: the claim is false, already done, generic (it could apply to any repo: "add --json", "add docstring",
     "add README", "link X for traceability", "add tests" with no named case), or trivial. Replace it with a NEW
     idea found by reading the same file or folder, which meets the same bar.
3. Every output idea must be concrete enough that someone could start work with no more research.

Output line format (one per line, no blank lines, no headers, no numbering):
`- [S|M|L] path/in/repo:LINE — Now: what the code or doc does today (a fact you saw). Do: the exact change. Why: the gain.`
S = under 1 hour, M = about a day, L = bigger.

Count rule: output line count == input line count. Check with `wc -l`.
No idea may duplicate another in the full list, except the one you are replacing (grep to check).
Last line of the reply: `kept N, sharpened N, cut+replaced N`.
