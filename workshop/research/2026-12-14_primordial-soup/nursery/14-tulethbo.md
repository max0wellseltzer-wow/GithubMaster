<!-- rank 14; operator apoptosis (L0); generation 1; parents: hook:skill_cue; roots: hook:skill_cue; fitness 0.3354 = novelty 0.719 x heredity 0.46 x (0.6 + density 0.414) x (1 + outcross 0.0) -->
# skill
flaky-test-verdict, and at each installed plugin skill
(braid, sutra, indra, longrun...), at the moment each is needed. One line, once.
PreToolUse Edit|Write|MultiEdit python -S -B .claude/hooks/skill_cue.py edit
python skill_cue.py --selftest
python skill_cue.py --audit [JSONL]  in past transcripts (default: every one under ~/.claude/projects), each cue
A plugin skill installed later and not in PLUGINS is cued too, on words read from its own SKILL.md: its
name, `/name`, and the quoted phrases of its description (auto_words). LEFT_OUT names the ones never cued.
made a commit -> staged-secret-scan (scan before the push, not after).
branch lacks -> already-done, naming them. Local refs only: no fetch, a few ms. The first edit of
sys.path.insert(0, str(Path(__file__).resolve().parent))
SLOW = re.compile(r"\b(slow(er|ly)?|hangs?|hanging|hung|takes? (forever|ages|too long)|too long|speed (it |this )?up|"
r"timed? ?out|timeouts?)\b", re.I)
RED = re.compile(r"\b(red|fail\w*|broken|cancel+ed|stuck|flak\w*)\b", re.I)
CONFLICT = re.compile(r"\bmerge conflicts?\b|\bconflicted\b", re.I)
FLAKY = re.compile(r"\bflak(y|iness)\b|\bpass(es|ed)? on (a )?(retry|re-?run)\b|\bintermittent(ly)? fail", re.I)
COMMITTED = re.compile(r"^\[[^\]\n]+ [0-9a-f]{7,}\]", re.M)       # git's "[branch abc1234] subject" line
SKILLS = Path(".claude/skills")
"timeout: `python .claude/skills/profile-first/hot.py -- SCRIPT` (or `--import MOD`); "
"steps in .claude/skills/profile-first/SKILL.md.",
"OWNER/REPO#N` sorts each non-green check with its next step; conventions in .claude/skills/steward/SKILL.md.",
