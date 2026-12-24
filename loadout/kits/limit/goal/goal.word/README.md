# goal.word

One-word starts. Type `deep` (or `batch`, `plan`, `review`, `away`) as the whole prompt. The session is told that type's
steps and asks for your one goal. Case and spaces do not matter. `deep please`, `hello` or an unknown word: nothing happens
and nothing is spent. A prompt is never blocked.

What it does: injects the type's steps as context and writes the type to `.claude/session-type.txt`. With `packet.state` installed, the type and
where its steps are come back after a `/clear` or a compaction.

What it cannot do, plainly: a hook cannot change settings in a running session. Typing the word does NOT apply the
preset's pieces or limits (env, cache TTL). It switches the steps the session follows. For the limits too, run
`python loadout/presets/presetGHM.py apply <type> <repo>` and start a new session.

Proof: `python -B goal_word.py --selftest` (also run by `benchGHM.py --selftests`).

## Install

1. Open a terminal in the repo you want the hook in (call it `<repo>`).
2. Run: `python <GithubMaster>/loadout/kits/limit/goal/goal.word/install.py <repo>`
3. That copies `goal_word.py` and `session_types.json` into `<repo>/.claude/hooks/` and adds the hook to `<repo>/.claude/settings.json`.
   Until install has copied `session_types.json`, the hook does nothing at all. Running install again changes nothing.

## Check it works

1. Run: `echo '{"prompt":"deep"}' | python -S -B <repo>/.claude/hooks/goal_word.py`
2. You should see `SESSION TYPE: deep.` with the steps and the ask for one goal. `.claude/session-type.txt` now says `deep`.
3. `echo '{"prompt":"hello"}' | python -S -B <repo>/.claude/hooks/goal_word.py` prints nothing.
