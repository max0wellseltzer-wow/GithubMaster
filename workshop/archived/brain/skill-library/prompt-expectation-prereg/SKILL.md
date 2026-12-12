---
name: prompt-expectation-prereg
description: Records the expected result before a prompt test and chases the largest unexplained gap afterward. Use this whenever a prompt test is about to run.
---

# prompt-expectation-prereg

1. Write the expected score for each arm in a file before running.
2. Run the test.
3. Compute the gap between expected and actual per arm.
4. Pick the largest gap and explain it with the cheapest decider.

Parents: controlled-fire (declare objects and a finite gate) x dark-matter (study the residual) x STEERING

Status: Method only: not yet tested on this project.
