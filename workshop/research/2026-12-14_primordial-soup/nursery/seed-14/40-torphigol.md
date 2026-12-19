<!-- rank 40; operator apoptosis (L0); generation 1; parents: hook:compact_keep; roots: hook:compact_keep; fitness 0.2621 = novelty 0.554 x heredity 0.453 x (0.6 + density 0.444) x (1 + outcross 0.0) -->
# kect
"""PreCompact hook: say what the summary of a long session must keep. Installed by compact.base as
.claude/hooks/compact_keep.py. Standard library only.
writing that summary (Claude Code hooks reference, PreCompact). It prints two things:
KEEP    what to carry over word for word, and what to drop.
and not committed, the short-term memory notes and the questions waiting on Max (when
memory.base is installed).
come back on their own; this hook does not repeat them.
one cut) are copied from the transcript to scratch/compact/<session>.txt; with `--after`, as the
OpenAI Codex (core/src/compact.rs keeps 20,000 tokens of user messages and rebuilds history as those
the stream-json compact_boundary event has it), and which of the owner's typed prompts and
the session is given: seen live, compact_summary also holds an <analysis> that is dropped). So each real
GHM_COMPACT_DIR names; else `compactions/` in GHM_HANDOFF_DIR when that folder lies outside the repo (beside
--after       SessionStart, source compact: give back the words saved before the summary
HERE = Path(__file__).resolve()
_SESSION = os.environ.get("CLAUDE_PROJECT_DIR")   # run from a plugin, this file is in none of the session's folders:
ROOT = Path(_SESSION).resolve()               # the session's repo, which Claude Code names to every hook
FILES = 40          # uncommitted files named; past this they are counted
WORDS, ONE = 8000, 2000     # bytes of the owner's newest messages kept through a compaction; bytes of any one
KEEP = f"""Keep in the summary, word for word where quoted:
- Every decision or ruling {OWNER} made, in their own words, with what it was about. Never paraphrase one.
