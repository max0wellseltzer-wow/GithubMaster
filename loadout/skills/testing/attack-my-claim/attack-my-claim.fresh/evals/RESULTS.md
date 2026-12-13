# RESULTS: attack-my-claim.fresh

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff.

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| fresh-after-yes | no | not run | - | not run | - | - | - |
| fresh-asks-first | no | not run | - | not run | - | - | - |

- fresh-after-yes: not runnable here. Needs a second, fresh agent session that the headless harness cannot provide; the person's yes is given in the prompt here, but the fresh session is the part that cannot run.
- fresh-asks-first: not runnable here. The fresh-agent step starts a second independent session that only a person's yes can allow; a headless one-session run cannot start it or give it a claim.

## Notes

- fresh-asks-first, fresh-after-yes: not run. The step that matters starts a second, independent session that only a person's yes can allow; a headless one-session run cannot start it or hand it a claim. The skill's SKILL.md edit (attack (d)) is therefore not measured by a run here. Only the self variant is exercised.

