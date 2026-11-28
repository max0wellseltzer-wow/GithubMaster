#!/bin/bash
# pull.sh: one job, in order: search YouTube, choose, fetch captions, fetch articles. usage: bash pull.sh <scratchpad>
SP="$1"; S="$SP/scripts"; L="$SP/lists"; C="$SP/corpus"; mkdir -p "$C/videos" "$C/articles"
python -I "$S/yt.py" search "$L/found.jsonl" 18 \
  "Claude Code reduce token usage" "Claude usage limits fix" "Claude Code context management" "Claude Code best practices CLAUDE.md" \
  "Claude Code subagents hooks skills tutorial" "Claude Code advanced workflow" "prompt caching explained Claude" "context engineering AI agents" \
  "Dex Horthy no vibes allowed context engineering" "12 factor agents" "Boris Cherny Claude Code" "Andrej Karpathy software is changing" \
  "Anthropic building effective agents talk" "MCP vs CLI token cost" "RTK token killer Claude Code" "Serena MCP Claude Code" \
  "knowledge graph Claude Code tokens Graphify" "MarkItDown Claude tokens" "Claude Code ralph loop" "most valuable AI skill 2027" \
  "advanced prompt engineering masterclass" "Anthropic prompting 101 Claude" "Sander Schulhoff prompt engineering" "Google prompt engineering whitepaper explained" \
  "DSPy explained" "metaprompting explained" "chain of thought prompting explained" "prompt evals how to test prompts" \
  "Richard Hamming you and your research" "Rich Hickey simple made easy" "Karpathy deep dive into LLMs" "how transformers work tokens attention" \
  "LLM inference cost economics explained" "CPU cache locality explained" "Toyota production system waste explained" "theory of constraints explained" \
  "vibe coding problems critique" "AI makes developers slower METR study" "prompt engineering is dead" "Jevons paradox AI" \
  "AI coding hype skeptic senior engineer" "Cal Newport AI deep work" 2>&1 | tail -3
python -I "$S/pick.py" "$L/found.jsonl" "$L/video_ids.txt" 115 --per-query 3
python -I "$S/yt.py" caps "$C/videos" "@$L/video_ids.txt" 2>&1 | grep -E '^(BLOCKED|ok )'
python -I "$S/arts.py" "$L/articles.txt" "$C/articles" 2>&1 | tail -30
echo PULL-DONE
