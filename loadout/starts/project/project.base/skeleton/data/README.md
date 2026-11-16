# data — who may write what

| folder | in git | rule |
|---|---|---|
| `raw/` | no | downloaded or copied in; never edited |
| `derived/` | no | anything code produces that can be deleted and rebuilt |
| `results/` | yes | output worth keeping, one folder per target: `results/<target>/` holds the report (`.md`) and its data (`.json`, `.tsv`) |
