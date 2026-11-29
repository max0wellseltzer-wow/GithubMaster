# SPEC — .fzm and .brace (v1)

## .fzm  (UTF-8, `\n` lines, read top to bottom)
```
#FZM 1                              magic + version
@L0 <one line>                      layer 0: what this pack is (always load)
@L1 <file>: <gist> | <gist> ...     layer 1: one line per source file (always load)
@D <n> <phrase>                     zip dictionary: §n§ in a node = this phrase (\n and \\ escaped)
@SRC <sha16> <path> :: <i> <i> ...  archive pointer: file = node i + node j ... in order
@L2 <key> <len>                     layer 2 node header; next <len> chars are the raw node, then \n
```
- Key = `file>heading` slug (≤40 chars). Search hits the key, so keys carry context.
- Node text: literal `§` stored as `§§`; `§n§` = dictionary phrase n. Decode = one regex pass.
- Identical sections across files are stored once (consolidation); `@SRC` reuses the index.
- Fractal: a node may itself be a `.fzm` text (own L0/L1/L2). Same tool reads it after `get`.
- Load order: L0+L1 always → L2 by key on demand → SRC/unpack never in context.

## .brace  (one task type per file)
```
#BRACE 1
@from <skill or note it came from>
@when <trigger words, space separated>     matched against task words by fz.py brace
@do   <step> > <step> > <step>              ordered steps (several @do lines allowed)
@check <question to ask before finishing>
@stop  <when to stop>
```
Keep a brace under ~10 lines. If it grows, split it.
