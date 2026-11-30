---
name: progress-lineage-names
description: Use this whenever tv-harvest/progress.txt needs proof of which content each session entry described. It records no commit or hash, so this derives a content-and-parent name per line.
---

# progress-lineage-names

1. Run `python -c "import hashlib;p='';[print(i+1,(p:=hashlib.sha256((p+l).encode()).hexdigest()[:10])) for i,l in enumerate(open('tv-harvest/progress.txt',encoding='utf-8'))]"`.
2. Each name covers its line and all earlier lines, so an upstream edit changes every later name.
3. Compare against any earlier listing of the names.
4. Report lines lacking a test count or commit mention.

Born from: negative-space. Lens: Git and Merkle trees. Parents: lineage-parent-older-check, semantic-fingerprint.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
