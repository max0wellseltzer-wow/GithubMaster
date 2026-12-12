---
name: forced-class-test-cover
description: Use this whenever new organism counts appear, to see which standing error classes tv-tests/tests.json covers and who must act on the rest.
---

# forced-class-test-cover

1. Read the latest classes with `python -c "import json;l=open('shared/organism.chain.jsonl',encoding='utf-8').read().splitlines()[-1];print(json.loads(l)['body']['by_class'])"`.
2. Take the top three as the standing problems.
3. Search tv-tests/tests.json for rows naming each class. Zero rows means the party forced to act is whoever must write that test.
4. Research only.

Born from: market-fire. Lens: Feynman's open problems. Parents: shapley-tests, tests-json-registrar.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
