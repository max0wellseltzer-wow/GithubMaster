<!-- rank 1; operator transposon (L2); generation 1; parents: hook:skill_cue x skill:prompt-fossil-record; roots: hook:skill_cue, skill:prompt-fossil-record; fitness 0.4094 = novelty 0.678 x heredity 0.478 x (0.6 + density 0.5) x (1 + outcross 0.15) -->
# recoll
"""skill_cue: point the session at steward, profile-first, already-done, hook-preflight, staged-secret-scan or
flaky-test-verdict, and at each installed plugin skill
description: Keep every version of a bred prompt with its scores, so you can read what evolution kept and threw away. Use after breeding or after a long series of prompt edits.
(braid, sutra, indra, longrun...), at the moment each is needed. One line, once.
UserPromptSubmit                python -S -B .claude/hooks/skill_cue.py prompt
PostToolUse Bash                python -S -B .claude/hooks/skill_cue.py bash
PreToolUse Edit|Write|MultiEdit python -S -B .claude/hooks/skill_cue.py edit
python skill_cue.py --selftest
python skill_cue.py --plugins        each installed plugin skill: cued on fixed words, on its own words, or left out
python skill_cue.py --hidden         each HIDDEN skill and whether settings hides it; exit 1 on drift
1. Save each generation and its parent.
python skill_cue.py --audit [JSONL]  in past transcripts (default: every one under ~/.claude/projects), each cue
given and whether the session then used that skill before the next prompt
prompt  the owner's own words (not a relayed notification) about slowness or a hang -> profile-first; about red,
failing or cancelled CI/checks, or a merge conflict -> steward; a flaky test, or one that passes on retry ->
flaky-test-verdict. Each skill in HIDDEN (taken out of the start listing by skillOverrides) whose words the
prompt holds -> its short summary and the path of its SKILL.md: 0 bytes at start, one line when it fits.
2. For each line, record when it appeared and died.
Also each plugin skill in PLUGINS whose words the prompt holds, when that plugin is installed in this
Claude's home (~/.claude/plugins/.../<plugin>/skills/<skill>/SKILL.md; claude.ai syncs them there): one
line naming it as `plugin:skill` to invoke with the Skill tool, so an installed plugin is used, not forgotten.
A plugin skill installed later and not in PLUGINS is cued too, on words read from its own SKILL.md: its
name, `/name`, and the quoted phrases of its description (auto_words). LEFT_OUT names the ones never cued.
bash    a command that timed out -> profile-first; a merge or pull that left a CONFLICT -> steward; a git commit that
made a commit -> staged-secret-scan (scan before the push, not after).
