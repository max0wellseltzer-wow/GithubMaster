---
name: heredoc-promoter
description: Hash the normalised AST of every python heredoc and python -c body typed in the session transcripts, cluster repeats across sessions and print each cluster with its count, sessions and a representative body so it can be saved once as a script (unparseable bodies counted apart). Use this whenever Max asks which throwaway python snippets keep getting retyped, what to promote to a script, or why the same inline code shows up in every session. Pairs with hapax-commands, transcript-grep and skill-foundry.
---

# heredoc-promoter

Mined evidence: hapax-commands found `python - HEREDOC` typed 654 times across 5 sessions, every one by hand. hapax-commands sees only the shell shape, and the body is where the repetition lives. This tool reads the bodies and groups the ones that are the same program with different literals, so each group can be saved once as a script.

## The tool (ships with this skill)

`heredoc_promoter.py` is pure stdlib and reuses transcript-grep's `mask()`. Selftest has 9 checks, including a planted 3-session cluster and a planted unparseable body.

```
python heredoc_promoter.py                                   # ~/.claude/projects, every *.jsonl incl. subagents
python heredoc_promoter.py --root DIR --min-sessions 3 --top 10 --lines 20
python heredoc_promoter.py --strict                          # keep literal values in the fingerprint
python heredoc_promoter.py --json
python heredoc_promoter.py --selftest
```

- It extracts three kinds of body: `python ... - <<'EOF'` heredocs, PowerShell `@' ... '@ | python -` here-strings, and `python -c "..."` (shell-unquoted).
- Fingerprint: the sha1 of `ast.dump()` with every literal replaced by its type. The same snippet run against a different path or number lands in the same cluster.
- A cluster is listed when it appears in at least `--min-sessions` sessions (default 2), at least `--min-count` times (default 3), and has at least `--min-nodes` AST nodes (default 8). The representative body is the latest instance, masked.
- Bodies that fail to parse are counted per kind and are never clustered.

Real run, 2026-10-16, over 443 MB+ of transcripts in 17 s: 2895 inline bodies, 2876 of which parsed into 2309 clusters, with 19 unparsed. There were 38 promotion candidates. The top one was `import pynecore,os;print(os.path.dirname(pynecore.__file__))`, seen 13 times in 5 sessions. Others were the "where is this module installed" probes for harness and tv_core, plus a recurring `p.read_text() / s.replace(...) / p.write_text()` hand-edit shape in 3-4 sessions. That shape is a file edit done outside Edit, which is worth a rule rather than a script.

## Uses and limits

- An exact-shape match only. Two snippets that do the same job with different code do not cluster. The replace-edit shape splits by the number of `.replace` calls.
- One-liners like `import sys;print(sys.version)` cluster strongly but are cheap to retype. Read the node count before promoting anything.
- Interpreters not named `python`, `python3` or `py` are missed, and so are bodies fed in through a file such as `python tmp.py`.
- Read-only. It streams line by line, and a line is parsed only when it holds a tool_use and the text `py`.
