#!/bin/bash
# which setting really stops thinking on a headless call
P="$(printf 'Write dur.py only. No comments, no docstrings.\n\n=== spec.md ===\n'; cat /tmp/bb/spec.md)"
S='You write code with no tools. Reply ONLY with whole files, each as a fenced block whose opening line is ```python path. No prose.'
probe(){ # label, extra env..., -- extra flags...
  label=$1; shift
  envs=(); while [ "$1" != "--" ]; do envs+=("$1"); shift; done; shift
  cd /tmp && env DISABLE_PROMPT_CACHING=1 "${envs[@]}" claude -p "$P" --model haiku --output-format json --setting-sources "" \
    --strict-mcp-config --disable-slash-commands --system-prompt "${SS:+$S Answer at once: do not deliberate or plan before writing.}${SS:-$S}" --tools "" --max-turns 1 "$@" |
    python -c "import json,sys; d=json.load(sys.stdin); u=d['usage']; print('$label', 'out', u['output_tokens'], 'think', u.get('output_tokens_details',{}).get('thinking_tokens'), 'usd %.4f' % d['total_cost_usd'])"
}
for i in 1 2 3; do
probe "none" X=1 --
probe "DISABLE_THINKING=1" CLAUDE_CODE_DISABLE_THINKING=1 --
S2="$S Answer at once: do not deliberate or plan before writing."
SS=1 probe "prompt: no deliberation" X=1 --
done
