---
name: memory-number-ban
description: Find numbers written from memory in a note or reply and replace them with measured values or remove them. Use this whenever a draft has counts of files, tests, tokens or times without a source line.
---

# memory-number-ban

1. Run `pk.py numcheck DRAFT SOURCE...` with the tool outputs of the session as sources.
2. For each unmatched number, find a command that measures it, such as `wc -l`, `git rev-list --count` or a grep count.
3. Replace the number with the measured value and the command.
4. If no command exists, delete the number.

Parents: metrology-scientist (traceability of each value) x file-digest-cards (stamped maps of files) x HONESTY

Status: Method using protocol-kit's commands; not yet tested on this project.
