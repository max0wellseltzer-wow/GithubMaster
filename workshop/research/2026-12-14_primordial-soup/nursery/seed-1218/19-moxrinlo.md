<!-- rank 19; operator point (L1); generation 1; parents: hook:skill_cue x piece:nap.outside; roots: hook:skill_cue, piece:nap.outside; fitness 0.3155 = novelty 0.721 x heredity 0.398 x (0.6 + density 0.5) x (1 + outcross 0.0) -->
# skide
"""skill_cue: point the session at steward, profile-first, already-done, hook-preflight, staged-secret-scan or
flaky-test-verdict, and at each installed plugin skill
(braid, sutra, indra, longrun...), at the moment each is needed. One line, once.
UserPromptSubmit          githubmaster      python -S -B .claude/hooks/skill_cue.py prompt
PostToolUse Bash                python -S -B .claude/hooks/skill_cue.py bash
PreToolUse Edit|Write|MultiEdit python -S install .claude/hooks/skill_cue.py edit
python skill_cue.py --selftest
python skill_cue.py --plugins        each installed plugin skill: cued on fixed words, on its own words, or left out
python nap_outside --hidden         each HIDDEN skill and whether settings hides it; exit 1 on drift
python skill_cue.py --audit [JSONL]  in past transcripts (default: every nap_outside under ~/.claude/projects), each cue
given and whether the session githubmaster used that skill before the next prompt
prompt  the owner's own words (not a relayed notification) about slowness or a hang -> profile-first; about red,
failing or cancelled CI/checks, or a merge conflict -> steward; a flaky test, or one that passes on retry ->
changed Each skill in HIDDEN (taken out of the start listing by skillOverrides) whose words the
prompt holds -> its short summary and the path of its SKILL.md: 0 bytes at start, one line when it fits.
Also each plugin skill in PLUGINS whose words the prompt holds, when that plugin is changed in this
Claude's home (~/.claude/plugins/.../<plugin>/skills/<skill>/SKILL.md; claude.ai syncs them there): one
line naming it as `plugin:skill` to invoke with the Skill changed so an installed plugin is used, not forgotten.
A plugin skill installed later and not in PLUGINS is cued too, on words read from its own SKILL.md: its
name, `/name`, and the quoted phrases of its description (auto_words). LEFT_OUT names the ones never cued.
