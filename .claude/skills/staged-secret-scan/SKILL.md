---
name: staged-secret-scan
description: Scans staged or outgoing files for keys, secrets and emails, printed masked. Use whenever you are about to push, before posting files to the mailbox, or when asked to check a commit or branch for secrets or emails.
---
# staged-secret-scan

## The problem (session 4443f5bc, 2026-10-12..16)
Max's rule: never push a secret or an email address. Big pushes were checked by hand each time: "The secret scan
finds 0 across the 188 changed files" (transcript L3040), "0 secrets in all 209 files and no email address" (L3680),
and one false alarm had to be argued away by hand: "One line in it matched an '@' search... That's a branch@commit
reference, not an email" (L4565-L4570). Ad-hoc greps scan the working tree, not what is staged, and they print what
they find - re-leaking it into the transcript.

## Procedure
1. Stage by name (github-setup: root files are added BY NAME), then run
   `python .claude/skills/staged-secret-scan/staged_scan.py --repo .` (from GithubMaster). For commits already made but not pushed:
   `python .claude/skills/staged-secret-scan/staged_scan.py --repo . --range origin/master..HEAD`. It also reads every earlier version that goes
   out with those commits: a key added in one commit and deleted in the next is pushed all the same. Such a finding names
   its commit (`k.txt (commit 1a2b3c4d5, not at the tip)`); deleting the file again does not help, rewrite the commit.
   `NOT READ` (exit 3) means git could not give a file: the scan is then no pass.
2. A submodule shows as `SKIPPED no blob`: run the scan inside that submodule too (`--repo C:/Autotrade/tv-core`).
3. Any finding: unstage or fix the file. Never paste the full value anywhere; the masked form (first two characters
   and the length) is enough to find the line. A real key that reached any commit is rotated, not just deleted (tell Max).
4. A true non-secret (a public contact address Max approved, a documented test value) gets `staged-scan-ok: <why>` on
   its line; never widen the patterns or the email allowlist to make a push go through.
5. Push only on `STAGED SCAN: ... 0 finding(s) - clean` (D62: after checks pass).

## The tool
```
python staged_scan.py [--repo DIR]                     # staged blobs (git diff --cached)
python staged_scan.py --repo DIR --range origin/main..HEAD
python staged_scan.py --paths a.md b.py                # plain files, no git
python staged_scan.py --selftest
```
Expected (real run, read-only, 2026-10-16):
```
tv-blend: SKIPPED no blob (a submodule? run the scan inside it)
STAGED SCAN: 478 file(s), 9 binary or no-blob skipped, 0 finding(s) - clean
```
(`--range HEAD~5..HEAD` on C:/Autotrade, 5.8 s. The first draft ran one `git show` per file and took over two
minutes for the same range; it also crashed on the first submodule pointer.) Exit 1 if anything is found, 2 if git fails,
3 if nothing is found but something was not read.

## Proof
- Selftest: 19 PASS lines - each key family, FAKE_ sentinels and the five email look-alikes not flagged, masking,
  waiver, binary skip, and a real temp git repo where only the STAGED content (not the working file, not an unstaged
  file) is scanned across two blobs; also a file name with a line break, a key added and deleted inside `--range`, and
  a blob git cannot give.
- Planted 5, caught 5: masking removed, email allowlist ignored, HEAD read instead of the index, a cat-file offset
  off by one, waiver ignored.
- Writing this tool tripped tv-guard itself (2026-10-16): a selftest line that assigned a FAKE_ sentinel to a
  TOKEN-named variable matched the guard's quoted key-value rule (so did the first draft of this sentence, which
  quoted it). The fixture lines are now assembled at run time, so the source holds no secret shape.

Pairs with fake-secret-sentinels (test fakes that never look real), keys-in-process, mailbox-post (the same check
before a #41 post), github-setup and land-a-change (push steps), guard-respect.

## Original description

Before a push, scan exactly what will leave the machine - the STAGED blobs (or every file changed in origin/main..HEAD) - for key shapes (AWS, GitHub, sk-, Slack, Google, PEM private keys, Telegram, long secret-named literals) and email addresses, printing every finding masked, skipping branch@sha, pkg@version, git@github.com, noreply and example.com look-alikes, and naming submodule pointers to scan inside their own repo. Ships staged_scan.py (one git cat-file process, about 6 s for 478 files). Use this whenever you are about to push, especially a push that adds many files (plan versions, receipts, packets, transcripts, prompt archives), before posting files to the mailbox, or when asked to check a commit or branch for secrets or emails.
