---
type: finding
source: home-repo-pattern.txt
sha256: d224b123f6a3b7fcccb6b3bd63647f453a59951d38d5bf13695cc4caf41aa89b
characters: 11458
generated: { by: claude/haiku, at: 2026-11-17T04:18Z }
verified:
---

- Keep one home repo holding your skills, steering files, wiki and custom tooling, and run agents from inside it so they can reach other repos. "the home where all of my skills, all my steering files, I have a wiki in there and a load of custom tooling all that live in that one repo"

- Always start agent sessions in the home repo, not in each project repo. "whenever I run my agent, I am running my agent always inside the home repo"

- Put organization-wide skills in the home repo so every session has them. "if your organization has a list of skills that you want to add, then you should add them inside the home repo just here."

- Keep a versioned settings.json in the home repo to apply consistent agent settings across the organization. "if you're running a consistent agent in here, you can have settings in your settings.json"

- Link other repos by path in the agents file. If a linked repo is missing, the agent clones it, and concurrent agents use a git worktree inside that repo. "if sand castle doesn't exist at this location, then it clones it down and then if there are several agents running at once, it will just use a work tree within that same repo."

- Add a repo to the home setup by editing the agents file. "If I wanted to add another repo to the list then I just edit agents.mmd and then it just goes into the same setup."

- Past roughly 20 to 40 repos, group repos into categories in the agents file (progressive disclosure) rather than listing each one. "instead of linking to the raw repos you would just say okay here are the front-end repos here are the backend repos"

- Prefer a monorepo when you can, and fall back to a home repo when you can't combine repos. "if you can move all this stuff into a single repo, then great."

- Duplicating skills and tooling across repos creates a constant sync burden, which is the problem the home repo avoids. "this is a massive pain because you then need to keep all of those skills, all of that tooling in sync across different repos"

- Give the agent custom tools that connect it to the services your work uses. "giving your agent like custom tools that it can use to interface with the stuff you use for your business."

- Keep a markdown wiki of business data in the home repo that the agent can query. "it's essentially a LLM wiki karpathy style"

- Have the agent set up a home repo by interviewing you about your current repos and moving things into it, using the prompt from the author's article. "It essentially just grills you about your own setup, looks at all of the repos that you need to care about, and then it will start to move things into a home repo."
