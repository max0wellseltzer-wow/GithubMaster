---
name: approval-drift-watch
description: Track how often an improving judge says yes, because a judge can gain accuracy just by becoming easier to please. Use during prompt breeding or reviewer tuning.
---

# approval-drift-watch

1. Log approval rate per generation on the same mixed cases.
2. Log false approvals separately.
3. If approvals rise faster than correct rejections hold, halt and run `punish-the-win`.

Parents: Colosseum: gains came from approving more x grade inflation

Status: Method only: not yet tested on this project.
