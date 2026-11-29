---
name: unanchored-fascinations
description: Lists fascinations whose lead word appears nowhere in tests.json, then drafts an observable replacement for each. Use this whenever a favorite topic is claimed with nothing in the test file to check it against.
---

# unanchored-fascinations

1. Run `awk 'NR==FNR{t=t tolower($0);next} /^[-*0-9]/{w=tolower($2);gsub(/[^a-z]/,"",w);if(!index(t,w))print w}' tv-tests/tests.json brain/library/fascinations.md` to print the lead words that never occur in the test text.
2. Banned obvious skill: a coverage map pairing fascinations with tests.
3. Cage: the output holds no fascination-to-test pairing. Each printed word gets only one replacement observable, written as a string or count a later grep of tv-tests/tests.json could return.
4. Report only. Edit neither file.

Born from: cagewright. Lens: Turing's replacement. Parents: numbers-pass, tests-json-registrar.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
