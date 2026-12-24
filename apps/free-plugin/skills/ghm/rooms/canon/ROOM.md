<!-- ghm room canon: SKILL_DIR below means this folder, rooms/canon/ inside the ghm skill -->
# canon: the memory behind a design, as branches anyone can walk

Design work is a tree, not a line: a poster tries a type-led direction and a photo direction, a video has a rough
cut, a 30-second cut and a vertical cut. Each version came from another for a reason. CANON.md keeps all of it in
one small file: the user's taste, the design principles, the exact details the next piece must match, and every
version of every piece as a node on a branch, with its parent, what changed and why. Any chat, or any person,
can then ask "why did we drop the photo?", "go back to before the logo change", "show me the cover's history",
and get the answer from the file, not from memory.

## When
- `ghm canon`, "style guide", "brand sheet", "series bible", "keep it consistent", "remember the look".
- Any video, graphic design, illustration, music, story or app work that will take more than one chat or one version.
- The packet's CANON line passes about 120 words, or a second direction is tried for the same piece.

## Commands the user (or you) can say
| Say | Do |
|---|---|
| `ghm canon` | start CANON.md, or load the uploaded one, and work from it |
| `ghm branch <piece>/<direction>` | try a new direction; a new node from the current one (or `from <node>`) |
| `ghm tree [piece]` | show every branch and version, oldest first: `*` chosen, `-` alive, `x` dropped |
| `ghm graph [piece]` | the tree as a Mermaid diagram: give it as a Mermaid artifact so the user sees and clicks through it (`canon.py graph`) |
| `ghm why <node or words>` | the path from the first version to it, each step's reason (`path`, or `recall`) |
| `ghm back to <node>` | continue from that node: new node with `--from <node>`, its values become the working set |
| `ghm choose <node>` | mark it chosen (one chosen per piece; the old choice goes back to alive) |
| `ghm check <file>` | check a design file against the canon (palette, fonts, canvas, smallest text) |

## Run (keep the file at /mnt/user-data/outputs/CANON.md so the user can download it)
SKILL_DIR is the folder this ROOM.md was read from (rooms/canon/ inside the ghm skill); the scripts are in its
`scripts/`. If the folder is read-only, that is fine: the scripts only write the files you name.
1. Start: `python SKILL_DIR/scripts/canon.py new "<project>" > /mnt/user-data/outputs/CANON.md`, fill it from the
   chat and the last packet (KEEP, CANON, MADE). An uploaded CANON.md: copy it there first.
2. Every version you make or the user brings: `canon.py branch CANON.md <piece>/<direction> "<what changed>"
   --why "<the reason, in the user's words if they gave one>" [--from <node>] [--files <file names>]`. The why is
   the memory: never leave it out.
3. The user picks or turns down a version: `canon.py mark CANON.md <node> chosen|dropped --why "<reason>"`.
4. A value changes (palette, font, size, tempo...): write only the changed lines to UPDATES.md, then
   `canon.py merge CANON.md UPDATES.md`. Old values move to Superseded with the date; nothing silently vanishes.
5. Before giving the file, `canon.py check CANON.md`; fix every VAGUE, CONFLICT, TWICE, WHY, BRANCH, CHOSEN and
   SHOT line (ask the user once, all at once, for what only they know).
6. For the packet: `canon.py packet CANON.md` prints the CANON and MADE lines.
7. Tell the user once: download CANON.md and put it in the project's files (room workspace), replacing the old
   one. Never claim the project was updated. A Project file is in your context but maybe not in the sandbox: to
   run the scripts on it, write its text to /mnt/user-data/outputs/CANON.md first.
8. No code tool or no file writing here: write the same file by hand, in one block titled CANON.md, with the
   same `## ` sections `canon.py new` makes (Taste, Principles, Work, Look, Sound, Words, People, World, Shots,
   Branches, Rejected, Refs, Superseded; leave out empty ones), branch lines as `- piece/branch#n: date | from: parent | change | why: ... | chosen/alive/dropped`, every value
   exactly as the user gave it. Do the step 5 checks by eye.
9. Only what the user gave or accepted is canon. Your own proposal (a hook, a draft, a direction) stays out of
   CANON.md until they accept it; then it gets a branch line. `from:` names a parent only if one was stated;
   otherwise `from: -`. Never add a version, value or section they did not give.

## What to capture (exact values; "warm" is not canon, `#E8A33D, key light from the left` is)
| Section | Holds |
|---|---|
| Taste | likes and dislikes in the user's words, with "not X"; "(once)" until repeated |
| Principles | the design philosophy, each with its reason: `- type leads: the band is unknown, the name must read at 5 m` |
| Work | what, for whom, medium, size (WxH px or mm), length, fps, platform, deadline, export format |
| Look | palette with roles and hex, type (family, weight, sizes), grid, margins, safe areas, radius, imagery rules, logo rules |
| Sound | key, BPM, time signature, instruments, music cues, voice-over voice |
| Words | voice, tagline, settled lines quoted exactly, banned words, caption style |
| People | characters or personas: name, fixed look, voice |
| World | rules, places, names, numbers that must stay true |
| Shots | video only: `- 01: 0:00-0:03 \| wide, taxi enters frame left \| music: intro`, in order, no gaps |
| Branches | one node per version (the script writes these) |
| Rejected | ideas turned down that are not versions: "no lens flare: cheap" |
| Refs | uploads and outside references by name, and what to take from each (`design_check.py colors ref.png` gives its hex) |

**Graphic design:** also keep each deliverable's exact size and format (1080x1350 IG post, A3 at 300 dpi CMYK
PDF), the type scale (e.g. 120 / 48 / 18 px), logo clear space and minimum size, and image treatment (grain,
duotone #hex/#hex). Make drafts as SVG or HTML artifacts (room artifact-build) so they can be checked by
`design_check.py` and changed line by line; decks and PDFs through room doc-build.

**Video:** also keep aspect, resolution, fps, total length, average shot length, transitions allowed, grade or LUT
name, title and caption type, safe margins, music track with BPM and cue times, and the edit tool. The Shots list
is the timeline of the piece; each cut (rough, 30s, vertical) is a branch: `promo/rough#1`, `promo/30s#1 --from
promo/rough#2`. After any shot list or timing change, run `python scripts/design_check.py shots
CANON.md --length 6:00` (any file with time ranges works): gaps, overlaps and a wrong total are fixed before
you show it. Storyboards as an SVG or HTML artifact (one frame per shot, timecode under each). Prompts for image
or video tools: keep the exact prompt, model, seed and settings that worked in the node's change, verbatim
(room prompt-engineer writes them).

## Working from it
- Before making any piece: read Taste, Principles, Look and the chosen or current node, and match them. If the
  ask breaks a line, say which in one sentence and ask, or follow the new ask and record the change.
- After making it: save the same SVG or HTML you put in the artifact to `/mnt/user-data/outputs/<piece>-v<n>.svg`
  (an artifact is not a file the sandbox can read), then `design_check.py check <file> --canon CANON.md`; for anything else walk Look,
  Words and Shots line by line and name any line it breaks. Then add the node (step 2).
- Exploring options: make 2-3 directions as sibling branches from the same node rather than one long chain, so
  the user can compare, choose one and drop the others with a reason (room evolve-ideas for rounds of variants,
  room stress-test to critique a direction against the Principles).
- Taste that holds for all the user's work, not just this project, also goes to memory: see the door's rule 1.
