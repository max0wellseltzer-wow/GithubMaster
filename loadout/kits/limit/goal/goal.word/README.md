# goal.word

One-word starts. Type `deep` (or `batch`, `plan`, `review`, `away`) as the whole prompt. The session is told that type's
steps and asks for your one goal. Case and spaces do not matter. `deep please`, `hello` or an unknown word: nothing happens
and nothing is spent. A prompt is never blocked.

What it does: injects the type's steps as context and writes the type to `.claude/session-type.txt`.

What it cannot do, plainly: a hook cannot change settings in a running session. Typing the word does NOT apply the
preset's pieces or limits (env, cache TTL). It switches the steps the session follows. For the limits too, run
`python loadout/presets/presetGHM.py apply <type> <repo>` and start a new session.

Proof: `python -B goal_word.py --selftest` (also run by `benchGHM.py --selftests`).
