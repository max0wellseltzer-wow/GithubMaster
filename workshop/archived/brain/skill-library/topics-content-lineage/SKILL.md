---
name: topics-content-lineage
description: Use this whenever brain/library/topics.txt changes, to name the file by its content hash and list search phrases shared by two or more topics, reporting only.
---

# topics-content-lineage

1. Read brain/library/topics.txt, where each line is a name pipe and search words.
2. Run `python -c "import hashlib;print(hashlib.sha256(open('brain/library/topics.txt','rb').read()).hexdigest())"` to get the content identity of the file.
3. Run `awk -F'|' '{gsub(/^ +| +$/,"",$2); print $2}' brain/library/topics.txt | sort | uniq -d | head -20` to list search phrases that two or more topics share.
4. Run `wc -l brain/library/topics.txt` and check the count, then note the earliest line holding each shared phrase as its root.
5. Print the digest, the count and the shared roots, and leave topics.txt unchanged.

Born from: free-play. Lens: Git and Merkle trees. Parents: lineage-goal-share, real-runs-name-check.

Status: Method judged by two blind Sonnet judges (useful 2, 1; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
