---
name: ask-fab0
kind: check
does: Let fab0 itself say whether the pipeline is valid.
in: PIPELINE.yml
out: VALID.json
skill: agentic-actions-auditor
gate: works fab0_bridge checked
cost: 1
---
{last}

Call fab0's `validate_pipeline` with the whole text of {dir}/PIPELINE.yml, and write {dir}/VALID.json: {"sha": "<the sha the last step sealed>",
"answer": <its answer as it came>}. Not valid: the fault is in works/fab0_bridge.py, not in the YAML; mend it there.
Putting it in fab0 (`put_pipeline`) is the owner's yes, once it is valid. `agentic-actions-auditor` before any step is given to an agent that reads issues.
