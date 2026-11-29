---
name: seed-hash-pair
description: Stores a seed and its full edition under content hashes so any later test names exactly which versions it used. Use this whenever seeds are revised and old test results must stay meaningful.
---

# seed-hash-pair

1. Put both files in a content store and record the hashes.
2. Write the hash pair into the test result header.
3. When the seed changes, store the new one and keep the old hash.
4. Reject any comparison whose headers hold different hash pairs.

Parents: content-store (store bytes by sha256) x token-thrift (spend only on the ask) x HONESTY

Status: Method only: not yet tested on this project.
