---
name: template-cache-leak
description: Finds build leftovers (__pycache__, node_modules, .DS_Store) in template folders and makes the copier skip them. Use when a project start or template copy fails with UnicodeDecodeError or copies junk.
---

# Template cache leak

On 2026-12-15 the commit gate failed in a fresh session with
`UnicodeDecodeError: 'utf-8' codec can't decode byte 0xf3` from the project start. Someone had run the
skeleton's tests without `python -B`, which left `__pycache__/*.pyc` in `skeleton/`; the start copies every file
there as text. The files were ignored by git, so no diff showed them.

## Find

```
find <templates-or-skeleton> \( -name __pycache__ -o -name '*.pyc' -o -name node_modules -o -name .DS_Store \) -print
git status --short --ignored -- <templates-or-skeleton>      # ignored files hide here
```

And any file the copier will read as text but cannot:

```
for f in $(find <dir> -type f); do python3 -c "import sys;open(sys.argv[1],encoding='utf-8').read()" "$f" 2>/dev/null || echo "BAD $f"; done
```

## Fix the copier, not only the folder

Deleting the caches fixes today; the next run without `-B` brings them back. Make the copy skip them:

```python
if not src.is_file() or "__pycache__" in src.parts or src.suffix == ".pyc":
    continue
```

Prove it: plant a binary `.pyc` in the template (a throwaway worktree), run the copier's selftest (red), add the
skip, run it again (green), remove the planted file.

## When

Find build and cache leftovers (__pycache__, .pyc, node_modules, .DS_Store) inside folders that are copied as templates or skeletons, which crash or bloat whatever lays them out, and make the copier skip them. Use when a project start, scaffold or template copy fails with a UnicodeDecodeError or copies junk, or as a periodic check of template folders.
