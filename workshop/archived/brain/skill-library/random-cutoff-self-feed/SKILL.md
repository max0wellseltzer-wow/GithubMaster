---
name: random-cutoff-self-feed
description: Cuts real_runs.txt at a random line and treats the tail as the next prompt, showing what a longer or shorter prefix gains and loses. Use this whenever you test feeding output back as input.
---

# random-cutoff-self-feed

1. Run `grep -n -i "fail" brain/library/skill-tools-proof/real_runs.txt | head -5` to find the 2 failed runs and their lines.
2. Run `python -c "import random;L=open('brain/library/skill-tools-proof/real_runs.txt').read().splitlines();n=random.randint(5,len(L));print(n);print('\n'.join(L[n-3:n]))"` to draw a cutoff and its last three lines.
3. Say whether the cutoff kept or lost a failed run. A longer prefix keeps context but repeats errors, a shorter one drops both.

Born from: wish. Lens: TRIZ. Parents: chain-cutoff-replay, real-runs-name-check.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
