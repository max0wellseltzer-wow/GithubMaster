<!-- ghm room artifact-build: SKILL_DIR below means this folder, rooms/artifact-build/ inside the ghm skill -->
# artifact-build: apps, pages and widgets that work on the first try

For "make me an app / calculator / tracker / game / page / dashboard / quiz", built as a claude.ai artifact.

## Before writing code
1. Pick the cheapest form that does the job: a short answer, then an artifact, then a downloadable file. Creating
   files "will use more of your limit" (Anthropic help), and an artifact is re-sent with every later message.
2. Turn the request into a numbered feature list (each a thing the user can click, type or see) and keep it.
   Add the states people forget: empty input, bad input (letters, negatives, zero), nothing saved yet, long text.
3. Ask only if a choice changes the build; otherwise choose, and state the choice in one line.

## Building
- One file. HTML: inline CSS and JS. React: one component with a default export and no required props; style with
  Tailwind classes only.
- Free artifacts have **no storage**: never use localStorage or sessionStorage; keep state in memory (React state
  or JS variables). If the user needs to keep data, add Export/Import (copy JSON to the clipboard, or a download).
- No network calls, no external images. Libraries only from what artifacts provide (React: recharts, lucide-react,
  lodash, d3, three, papaparse, mathjs, shadcn/ui; HTML: scripts from cdnjs.cloudflare.com).
- Every id or name the script uses must exist in the markup; every handler a button names must be defined.
- Money and totals: work in cents (integers), round only for display, to 2 decimals. Dates: validate them; never
  trust `new Date(string)` for a typed date without checking the result.
- Works at 375 px wide; buttons at least 40 px; labels on every input; keyboard Enter submits forms.

## Check before saying it works
- Walk the feature list: point to the line(s) that implement each item. Anything missing: build it or say so.
- HTML artifacts: if the sandbox runs, save the file and run `python3 SKILL_DIR/scripts/check_artifact.py app.html`
  (ids referenced but missing, undefined handlers, storage use, external fetches, unbalanced tags). Fix every hit.
- Say "built" and the feature list, never "tested" unless something actually ran.

## Changing an artifact (saves the most usage)
- Change only what was asked, as an edit to the existing artifact, not a full rewrite. A rewrite of a 300-line
  artifact costs about 4k output tokens; the edit, a few hundred.
- After 3+ rounds of edits, or when the chat gets long, offer a fresh chat with the current file pasted once.
