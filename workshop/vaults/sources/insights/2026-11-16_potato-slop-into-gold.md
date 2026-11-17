---
type: finding
source: potato-slop-into-gold.txt
sha256: a8a450c186edf6d3325270e15c29c0ad99e0c00373cf561997dc99f14ba30c07
characters: 19354
generated: { by: claude/haiku, at: 2026-11-17T04:21Z }
verified:
---

- Make a repeated correction a deterministic check in code, not another line in your rules file, because code is more reproducible and easier to trust. "So whenever you're correcting your agent, think about how you can make that a deterministic check instead of adding another line to your rules or your agents.mmd because it's far more reproducible when it's in code and it lets you trust it more."

- Ban patterns that need nuance to use well, since agents tend to misuse them. "anything that requires nuance to use well often leads to slop."

- Enforce directory boundaries with a dependency graph analyzer and lint rules, so reviewers don't have to check them. "imports between them are forbidden or banned by our dependency graph analyzer and some lint rules"

- Ban most code comments, since they go stale and give agents an excuse not to do the right thing. "we decided to just ban 99% of comments uh because they go stale easily"

- Write lint error messages that tell the agent to fix the root cause rather than patch around it. "lint rules that give uh good and very helpful error messages telling the agent to fix the root cause, the real problem, uh rather than just patch around it."

- Keep the codebase clean, because agents copy whatever patterns they find. "you want to make your codebase as pristine as possible so that agents are always copying the good stuff."

- Give agents a way to run the app and use the same debugging tools humans use. "giving your agent a way to run the code for itself and use debugging tools that you know, human developers use as well, like the Chrome DevTools protocol."

- Give agents a feature map, a user-facing list of app features, so they share vocabulary with you. "That's basically kind of like a site map of all of the features that are available in your application from the user's point of view."

- Wrap verification steps in custom CLIs inside skills to cut token use and make them testable. "we also make use of custom CLIs inside these skills so that uh agents can reuse the the CLI and the driver every time which cuts down on token usage and is also testable."

- Use formal methods such as TLA+ model checking on key user flows. "we now use TA plus to do some model checking of major user flows"

- Expect most of your token spend to go to verification. "that most of my token usage goes to verification."

- Fix the inner coding loop before automating it, because automation only multiplies bad output. "if your inner coding loop uh produces slop, then automating that loop just produces more slop"
