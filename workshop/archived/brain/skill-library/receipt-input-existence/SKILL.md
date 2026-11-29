---
name: receipt-input-existence
description: Verify that the input files named in each card receipt still exist and still hash the same. Use this whenever Max asks if old receipts can be reproduced.
---

# receipt-input-existence

1. Run `git ls-files receipts` to list the receipt files.
2. Run `python -I -c 'import re,glob,hashlib,os;[print("GONE" if not os.path.isfile(p) else "SAME" if hashlib.sha256(open(p,"rb").read()).hexdigest()==h else "CHANGED",p) for f in glob.glob("receipts/*.json") for l in open(f,encoding="utf8") for p,h in re.findall(r"\x22([^\x22]+\.\w+)\x22[^\n]*?([0-9a-f]{64})",l)]'` to extract path and sha pairs and print one verdict per input.
3. Report counts of each verdict.

Parents: receipt-vault (sealed input hashes) x card-build-receipt (one receipt per card) x S1 numerically certified with a second route

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
