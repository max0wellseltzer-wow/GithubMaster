---
type: finding
source: software-factory.txt
sha256: c984bc41940a3813a10fa829b1a57ea22a4e85a93dbc73326a02748640a0575d
characters: 23347
generated: { by: claude/haiku, at: 2026-11-17T04:23Z }
verified:
---

- Run each task in an isolated sandbox that takes a prompt, does the work, and ends in a pull request. "That sandbox can run in an isolated environment so it's safe."

- Let the agent run unattended for long stretches. "Opus can run non-stop for hours until it fully finishes it."

- Structure a skill as separate workflows for planning, implementation, and review, with sub-agents reviewing in parallel. "you have like a planning skill you have like an implementation skill you have a different code review skill"

- Make PR descriptions cover architecture changes, risks, security analysis, and performance impact. "there's a lot more things that you want to show in the description, including how did the architecture of the system change? What are the risks involved?"

- Put a risk statement in each PR description so agents can judge whether it can be merged without review. "you probably need to make sure that you have in your PR description some type of risk that tells the agents"

- Auto-merge only low-risk changes, and require human review for changes to APIs or security. "if it's a high-risisk change maybe your you know your agent is doing some work it decided to change how your API works or change the security of your API that's a very high-risisk change and you do want a human to review that"

- Set a numeric gatekeeping rule that an agent can check before merging. "as long as it's certified not to reduce the FPS of my game by more than one or two FPS"

- Schedule recurring triggers, such as daily cron jobs, for sweeps of performance, security, cleanup, and docs. "these can all just be cron jobs that run daily"

- Have a skill review session logs and open a pull request that improves the other skills. "you can have a skill to automatically review the the history logs or the transaction logs of that cloud code session"

- Pull external context such as chat and meeting discussions into the sandbox through MCP. "these could be pulled in for context using MCP so your sandbox can more accurately build out and design what needs to happen next."

- Don't give the sandbox broad access to production databases and private chats, since that data can leak into a third-party model. "having a sandbox have access to all your production databases and all your Slack chats"

- Don't overload the model with context, because too much makes it confused and lost. "if you just keep on throwing as much context as possible to Opus, it still gets a little bit confused and a little bit lost."
