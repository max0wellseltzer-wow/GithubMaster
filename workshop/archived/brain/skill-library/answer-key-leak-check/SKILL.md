---
name: answer-key-leak-check
description: Searches a prompt or packet for text that gives the grader's expected answer away. Use this whenever a prompt is built with its test cases in view.
---

# answer-key-leak-check

1. Extract the test answers from the exam case file.
2. Grep the prompt and its examples for those strings and near phrases.
3. Run priming-detector on the prompt and compare primes with the answers.
4. Report leaks with line numbers and strike the exam as non-blind if any exist.

Parents: priming-detector (early concepts that steer later text) x citogenesis-check (walk back to primary source) x REFEREE

Status: Method only: not yet tested on this project.
