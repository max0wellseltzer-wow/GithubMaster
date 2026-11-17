---
type: finding
source: osmani-five-coding-practices.txt
sha256: 07d84c31b73cae83d829bfbb9dfaaab5510c65d9137a19574f8a8646d9a34da7
characters: 30698
generated: { by: claude/haiku, at: 2026-11-17T04:20Z }
verified:
---

- Write a spec before any code, describing requirements and success criteria but not implementation details. Source: "create a spec before writing any code."
- Keep a long-lived product spec per feature or slice that describes current behavior, so every AI session reads it first. Source: "So this is going to live around um forever and will be updated as we go."
- Use a temporary change spec for each change that states the outcome, not the method. Source: "This describes the outcome of a specific change, what should happen and not how."
- Split each plan into phases where every phase is one logical change that leaves the codebase working. Source: "each phase being one logical change that leaves the codebase in a working state."
- Work in small atomic tasks, reviewing and committing each one so commits act as rollback points. Source: "treating commits as safe points you can roll back to."
- Start a new session for each task, and cut the session once it passes about half its context. Source: "I'll usually just cut it and get a new one."
- Put coding style and architecture rules in an agent file such as CLAUDE.md so each new agent loads them without repeating them. Source: "provide coding style guidelines and architectural preferences that will prime the model before it writes any code."
- In large codebases, keep documentation in separate files placed near the code it describes so agents load only what is relevant. Source: "I break documentation out into independent documents located near the logic in question"
- Run type checking, tests, and linting automatically after each change so the agent can fix its own failures. Source: "it'll do the type checking, it'll run the tests, and then it will lint."
- Keep tests as the main feedback signal, since the agent assumes success unless told otherwise. Source: "AI does assume success unless told otherwise."
- Link tests to the product spec so the agent does not delete or weaken tests to make them pass. Source: "coupling tests with specs also helps prevent AIS from just changing and deleting the tests to pass."
- Use CI/CD as the final automated check on agent-produced pull requests before they merge. Source: "without these automated checks telling you if this like PR is good or not"
