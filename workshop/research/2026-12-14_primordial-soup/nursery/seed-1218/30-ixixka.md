<!-- rank 30; operator apoptosis (L0); generation 1; parents: hook:card; roots: hook:card; fitness 0.2895 = novelty 0.731 x heredity 0.408 x (0.6 + density 0.371) x (1 + outcross 0.0) -->
# card
python card.py --selftest
began. By hookkit.ask (one call, ~2,000 tokens fixed plus the capped text): the title, the status word, Done, Left
Why: writing the handoff came up in 49 of 192 carded sessions (mined 2026-12-13), and the weekly sweep
(workshop/vaults/sessions/SWEEP.md) cards every session with a large model reading whole transcripts.
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
ask = lambda *a, **k: None  # noqa: E731
CAP = int(os.environ.get("GHM_CARD_CAP", "24000"))    # characters of prompts + replies sent to the model
PR = re.compile(r"github\.com/([\w.-]+)/([\w.-]+)/pull/(\d+)")
SECTIONS = ("Done", "Left undone", "Ideas worth keeping", "Lessons")
"never invent numbers, files or PRs. Answer with JSON only: {\"title\": \"<8 words or fewer>\", "
THREE = ("From what a session's person asked and what it replied, write exactly three lines and nothing else:\n"
"should watch for>\nFacts only from the text; each line under 200 characters.")
def replies(transcript: str) -> tuple[list[str], dict]:
last time, session id, branch, cwd, PRs named in any row."""
for row in rows(transcript):
stamp = str(row.get("timestamp") or "")
if row.get("gitBranch") not in (None, "", "HEAD", "master", "main"):
facts["branch"] = str(row["gitBranch"])
got = row.get("toolUseResult")
