# vendor: the programs GithubMaster's pieces run, inside GithubMaster

| Folder | What it is | Run it |
|---|---|---|
| `deck/` | Deck: many Claude sessions at once, tasks, notes, handoffs, one-call code lookup | `ghm programs run deck help` |
| `assay/` | Assay: learns what each file has always kept true from git history, and says when a change breaks it | `ghm programs run assay --help` |
| `programs.json` | which commit of its own repo each copy is | |
| `outside.txt` | every outside need GithubMaster's code still has, and what happens without it | `ghm programs outside` |

Do not edit a copy here: `ghm programs` says EDITED and the next sync refuses. Change the program in its own repo, then
`ghm programs sync <name> <clone>`: it takes the newest commit once that program's own tests pass.
