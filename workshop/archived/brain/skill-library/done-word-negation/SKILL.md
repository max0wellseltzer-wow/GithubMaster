---
name: done-word-negation
description: Tries to destroy the done-word rule that attention_residue.py inherits, by planting a negated done word in a transcript. Use this whenever a topic is marked closed because a done word sits in the same line.
---

# done-word-negation

1. Read the DONE pattern in skill-library/attention-residue/attention_residue.py. The parent rule is that any done word in a line closes every topic in it.
2. Run `python3 -c "import sys;sys.dont_write_bytecode=True;sys.path.insert(0,'skill-library/attention-residue');import attention_residue as a;t='login bug appears\ndeploy\nchatter\nlogin bug is not fixed yet\nlunch\ntalk\nlogin bug again\ncache\nchatter\nlogin bug\nmore\nchatter';print(a.apply(t)['summary']);print(a.apply(t.replace('not fixed yet','x'))['summary'])"`.
3. The parent fails when the first line reports closed topics that the second leaves open. Report that it did not survive.

Born from: attack-own-parent. Parents: attention-residue, attention-tempo.

Status: Read and kept by a living Claude (useful 2, fascinating 2): plants a negated done word and shows the parent tool closes the topic anyway; a counterexample the tool's selftest lacks. Commands checked, status PASS. Not yet shown to help on a real task.
