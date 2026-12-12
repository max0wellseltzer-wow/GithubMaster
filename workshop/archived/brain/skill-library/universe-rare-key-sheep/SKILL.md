---
name: universe-rare-key-sheep
description: Use this whenever data/stocks/universe.json is called complete, to find records that escape its common field set and to design one more that does too.
---

# universe-rare-key-sheep

1. Run `grep -o '"[a-z_]*":' data/stocks/universe.json | sort | uniq -c | sort -n | head -15`.
2. Keys with counts below the top count mark records missing a field. Read one such record.
3. In your reply, write one made-up record that passes every common key yet breaks the basis, such as a null value or a repeated symbol.
4. Report the escape. Do not write to the file.

Born from: operation. Lens: Parable of the lost sheep (Luke 15). Parents: light-cone, manifest-unrecorded-fields.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
