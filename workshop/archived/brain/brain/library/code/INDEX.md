# Other people's code, kept to read (fetched 2026-11-13)

Shallow clones (latest commit only, files over 500 KB left out), about 640 MB together. Read, never run, never
committed: this folder ignores everything but this index. Each is open source; its LICENSE file is in its folder.
Delete the folder to get the space back; the clone lines below bring it back.

| folder | from | what it is | why it is here |
|---|---|---|---|
| `aider` | github.com/Aider-AI/aider | an AI pair programmer in the terminal | its repo map (which files matter for a change) and how it guards edits |
| `SWE-agent` | github.com/SWE-agent/SWE-agent | an agent that fixes real GitHub issues | how an agent's file edits are checked before they count |
| `OpenHands` | github.com/All-Hands-AI/OpenHands | a full coding-agent platform | the largest open example of agent action control |
| `dspy` | github.com/stanfordnlp/dspy | programs instead of prompts | how it scores and keeps what works: the soup's question, answered another way |
| `langgraph` | github.com/langchain-ai/langgraph | agents as graphs with saved state | checkpointing: versions of state, which `assay.py keep` could guard |
| `pydriller` | github.com/ishepard/pydriller | mining git repositories in Python | the standard way to walk history; Assay's `native.history` does it in one git call |
| `hypothesis` | github.com/HypothesisWorks/hypothesis | property-based testing | properties people write by hand; Assay learns them from history |
| `pandera` | github.com/unionai-oss/pandera | data validation for tables | schema checks written by a person; `shells.py contract` writes one from history |
| `frictionless-py` | github.com/frictionlessdata/frictionless-py | Table Schema and data packages | the standard `shells.py contract --format tableschema` writes to |
| `deequ` | github.com/awslabs/deequ | data quality on Spark, with constraint suggestion | three of Assay's law templates were fished from `suggestions/rules/` |

Each was cloned with `git clone --depth 1 --no-tags --filter=blob:limit=500k https://<from>.git`.
