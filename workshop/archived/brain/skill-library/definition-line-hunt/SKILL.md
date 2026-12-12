---
name: definition-line-hunt
description: Search for the single line in a failing result that defines a term the rest relies on. Use this whenever a surprising result may come from how something was defined.
---

# definition-line-hunt

1. Find the term central to the result, such as a time field or a return definition.
2. Grep for its definitions with `grep -rnE "(timestamp|elapsed|duration) *=|def (time|elapsed)\w*" --include=*.py .`.
3. Compare definitions across files and copies by piping that output through `sort -t: -k3 | uniq -c -f1`, since this tree has no git history.
4. Change the definition in a scratch copy and rerun to see if the result moves.

Parents: erase-the-center (remove the most central word) x glottochron (compare two copies of a text) x HONESTY

Status: Method only: not yet tested on this project.

Tested: its commands were run after repair, status EMPTY. Job not re-judged since.
