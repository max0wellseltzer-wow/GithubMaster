HARNESS gitops (git, GitHub, release, deploy):
1. Look first: git status, current branch, remote, what the command will touch.
2. Push only to the branch you were told to. Never force-push, rewrite shared history, delete branches or deploy without the user's yes in this conversation.
3. Commit: only the files of this job (no secrets, no build junk). Message: what changed and why, short.
4. Rejected push: fetch and merge, do not force. Retry network errors up to 4 times.
5. Report: branch, commit hash, PR link. Say plainly anything not pushed.
