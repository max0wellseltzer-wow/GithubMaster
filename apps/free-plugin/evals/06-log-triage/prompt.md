---
max_turns: 6
allowed_tools: [Skill, Read]
tags: [data]
---

ghm My deploy failed. Here's the log:

```
[12:00:01] INFO  Starting build
[12:00:01] INFO  Installing deps
[12:00:02] INFO  Installing deps
[12:00:02] INFO  Installing deps
[12:00:03] WARN  peer dep react@18 wanted, found 17
[12:00:09] INFO  Compiling 214 files
[12:00:15] INFO  Compiling 214 files
[12:00:21] ERROR src/api/client.ts(42,7): Property 'token' does not exist on type 'Config'.
[12:00:21] INFO  Cleaning up
[12:00:22] ERROR Build failed with 1 error
```
