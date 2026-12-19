<!-- rank 26; operator inversion (L2); generation 1; parents: deck:lace/intentions.py; roots: deck:lace/intentions.py; fitness 0.2942 = novelty 0.549 x heredity 0.499 x (0.6 + density 0.472) x (1 + outcross 0.0) -->
# intentintions
"""intentions: "when X comes up, remember Y" is kept by code and said at the moment X comes up.
What it removes: the turns a session spends rereading notes and handoffs to find a reminder that matters only at one
moment ("when you touch billing/*.py, run the slow tests"), and the failures when nobody reread them. Source:
prospective memory, the multiprocess view (M. A. McDaniel and G. O. Einstein, "Strategic and automatic processes in
ABOUT = "reminders tied to a cue (file, command, failure, prompt) are said when the cue comes up"
Escape: `deck lace intentions drop ID`. Risk: a broad cue (file:*) says its text often; once per session caps it.
handoffs, and expire after N days (default 14).
intention is deleted after it fires. Intentions live in DECK_HOME/lace/intentions.json, so they outlast sessions and
When the cue matches, the model gets "intention (set DATE by WHO): TEXT", once per session per intention; a --once
prompt:REGEX  Max's prompt that matches                        (prompt)
fail:REGEX    failure output that matches                      (post_fail; post_tool when the output has an error)
cmd:REGEX     a Bash command that matches                      (pre_tool)
file:GLOB     an Edit, Write or Read of a matching path        (pre_tool)
deck lace intentions add CUE TEXT [--once] [--days N] [--by WHO]
the intention back by itself, with no monitoring cost. Deepens IDEAS #135.
prospective memory retrieval", Applied Cognitive Psychology 14, 2000): a cue that is focal to the work at hand brings
KINDS = ("file", "cmd", "fail", "prompt")
FILE_TOOLS = ("Edit", "Write", "Read", "MultiEdit", "NotebookEdit")
_cache = {"key": None, "data": None}
return {"next": 1, "items": []}
k = (p, st.st_mtime_ns, st.st_size)
d = common.load(FILE, {})
_cache["data"] = d if isinstance(d, dict) and isinstance(d.get("items"), list) else {"next": 1, "items": []}
def _save(d: dict) -> None:
