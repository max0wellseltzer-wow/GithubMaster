---
name: unsettled-prompt-questions
description: Writes five exam questions from Max's 2026-10-16 prompts and lists which the text alone cannot settle. Use this whenever a prompt log must be followed without the earlier conversation.
---

# unsettled-prompt-questions

1. Run `awk '/^### P/{p=$2} /other instance|the download|Buildable|we good/{print p, $0}' MAX_PROMPTS_2026-10-16.md`.
2. Write five questions. Which instance is "the other instance" in P7, what "the download" is in P9, which skills are "Buildable" in P5, what P6 asks, and which P-number says to clean up.
3. Answer from the text only and score each. Only the P-number question is settled.
4. List the four unsettled ones. Format the exam files as skill-library/prompt-exam/scripts/exam.py expects, without running a model.

Born from: exam-the-prompt. Parents: branch-followup-scan, question-not-ruling.

Status: Read and kept by a living Claude (useful 2, fascinating 2): five exam questions a prompt log must settle without the conversation, scored from the text alone; a cold-reader test. Commands checked, status PASS. Not yet shown to help on a real task.
