<!-- rank 34; operator apoptosis (L0); generation 1; parents: hook:shutdown_stub; roots: hook:shutdown_stub; fitness 0.2802 = novelty 0.649 x heredity 0.425 x (0.6 + density 0.424) x (1 + outcross 0.0) -->
# stub
session's own transcript.
Glomb (2018) measured the same: a short "ready-to-resume" plan cuts the attention left behind on unfinished work.
SessionEnd   (also fired by /clear) and PreCompact: write a stub, facts only, into the checkout's own git
folder: <git dir>/ghm-shutdown/<time>_<session>.md. Never tracked, never a stray, one per worktree.
<git dir>/ghm-goal/<session>.json, when that kit is installed), the commits made during the
OPEN / Next / Not done block of its last reply, else its last lines). The newest KEEP stay.
A resumed or compacted session already has the context, so it is told nothing.
ends the turn says nothing on what is left (no RESULT / FILES / OPEN / Next line), send the
(stop_hook_active), so it cannot loop. The stub then carries the session's own words.
HERE = Path(__file__).resolve()
_SESSION = os.environ.get("CLAUDE_PROJECT_DIR")   # run from a plugin, this file is in none of the session's folders:
ROOT = Path(_SESSION).resolve()               # the session's repo, which Claude Code names to every hook
FOLDER = "ghm-shutdown"     # in the checkout's git folder
SAID_WORDS = re.compile(r"^\W*(result|files|open|next|not done|waiting on)\b", re.I)   # what +ask looks for
OPEN_WORDS = re.compile(r"^\W*(open|next|not done|waiting on|left|todo|still to do)\b", re.I)
def git(*args: str) -> list[str]:
done = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
errors="replace", timeout=20)
except (OSError, subprocess.TimeoutExpired):
def home() -> Path | None:
