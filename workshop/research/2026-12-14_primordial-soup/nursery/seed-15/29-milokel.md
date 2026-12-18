<!-- rank 29; operator crossover (L2); generation 1; parents: skill:living-prompt x deck:lace/intentions.py; roots: deck:lace/intentions.py, skill:living-prompt; fitness 0.2719 = novelty 0.647 x heredity 0.338 x (0.6 + density 0.479) x (1 + outcross 0.15) -->
# prons
A prompt here is not a message that vanishes. It is a file in `C:\Autotrade\living_prompts\` that holds the prompt's
current text, Max's edits, its restrictions, its dials, every version, every run, and its offspring. The skill
executes it, and the execution writes back into it. Max can open the file at any moment and change anything; his
edits win, and the skill re-reads the file at every step boundary.
Read `references/genome.md` first (the spirit: seven genes, each with the receipt that earned it). The dials are in
`references/dials.md`; the file layout is `templates/living_prompt.md`. Sibling skills: `code-cage` builds inside a
cage, `lace-cycle` keeps the scar ledger (`lace-cycle/references/scars.md`), the hybrid protocol (below) is the short form of
"restrict the restrictions", `doubt-mind` is the thinking style this skill runs on. `command-tour` is how a finished build is tried by hand, and
`screener-ask` is the map of the screening commands a prompt will usually run.
**0. BIRTH (or re-read).** New request -> copy the template to `living_prompts/LP-<nnn>_<slug>.md` (next free
number). Existing one -> re-read it whole; anything under "Max's edits" overrides everything else in the file.
What it removes: the turns a session spends rereading notes and handoffs to find a reminder that matters only at one
moment ("when you touch billing/*.py, run the slow tests"), and the failures when nobody reread them. Source:
prospective memory, the multiprocess view (M. A. McDaniel and G. O. Einstein, "Strategic and automatic processes in
prospective memory retrieval", Applied Cognitive Psychology 14, 2000): a cue that is focal to the work at hand brings
the intention back by itself, with no monitoring cost. Deepens IDEAS #135.
deck lace intentions add CUE TEXT [--once] [--days N] [--by WHO]
file:GLOB     an Edit, Write or Read of a matching path        (pre_tool)
cmd:REGEX     a Bash command that matches                      (pre_tool)
fail:REGEX    failure output that matches                      (post_fail; post_tool when the output has an error)
prompt:REGEX  Max's prompt that matches                        (prompt)
When the cue matches, the model gets "intention (set DATE by WHO): TEXT", once per session per intention; a --once
intention is deleted after it fires. Intentions live in DECK_HOME/lace/intentions.json, so they outlast sessions and
handoffs, and expire after N days (default 14).
Escape: `deck lace intentions drop ID`. Risk: a broad cue (file:*) says its text often; once per session caps it.
