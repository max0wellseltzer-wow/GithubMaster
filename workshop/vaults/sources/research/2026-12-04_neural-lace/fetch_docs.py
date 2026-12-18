"""Rebuild the docs mirror the notes quote from. Standard library only; no model, no tokens.

    python -B fetch_docs.py <mirror folder>

Fetches the Claude Code docs as markdown (every page listed in code.claude.com/docs/llms.txt, into cc/), the platform
pages on caching, context, tools, thinking, prompting and the agent SDK (from platform.claude.com/llms.txt, into
platform/), and 17 Anthropic engineering posts as plain text (eng/). The pages belong to Anthropic and are not kept
in this repo: fetch them when a quote needs checking. A page that changed since 2026-12-04 can fail a quote; that is
the check working, not a fault in the note.
"""
import html
import pathlib
import re
import sys
import urllib.request

PLATFORM = re.compile(r"prompt-caching|context-editing|context-windows|memory-tool|token-counting|tool-search|programmatic-tool|"
                      r"token-efficient|extended-thinking|adaptive-thinking|effort|compaction|agent-skills|agent-sdk/|prompt-engineering/|"
                      r"batch-processing|pricing|rate-limits|tool-use/|files|citations|structured-outputs|mcp-connector|service-tiers|"
                      r"usage-cost|models/(overview|choosing)|whats-new|reduce-latency|increase-consistency|reduce-hallucinations", re.I)
POSTS = ("effective-context-engineering-for-ai-agents writing-tools-for-agents building-effective-agents claude-code-best-practices "
         "code-execution-with-mcp advanced-tool-use multi-agent-research-system effective-harnesses-for-long-running-agents "
         "equipping-agents-for-the-real-world-with-agent-skills claude-code-sandboxing building-agents-with-the-claude-agent-sdk "
         "a-postmortem-of-three-recent-issues claude-think-tool contextual-retrieval swe-bench-sonnet demystifying-evals-for-ai-agents "
         "harness-design-long-running-apps").split()


def get(url: str) -> str:
    ask = urllib.request.Request(url, headers={"User-Agent": "docs-mirror"})
    with urllib.request.urlopen(ask, timeout=60) as got:
        return got.read().decode("utf-8", "replace")


def post_as_text(page: str) -> str:
    page = re.sub(r"(?is)<(script|style|svg|noscript)[^>]*>.*?</\1>", "", page)
    body = re.search(r"(?is)<article.*?</article>", page) or re.search(r"(?is)<main.*?</main>", page)
    body = body.group(0) if body else page
    body = re.sub(r"(?i)<h([1-6])[^>]*>", lambda m: "\n\n" + "#" * int(m.group(1)) + " ", body)
    body = re.sub(r"(?i)<li[^>]*>", "\n- ", body)
    body = re.sub(r"(?i)<(p|br|div|tr|pre)[^>]*>", "\n", body)
    return re.sub(r"\n\s*\n+", "\n\n", html.unescape(re.sub(r"<[^>]+>", "", body))).strip()


def main(out: pathlib.Path) -> int:
    jobs = []
    for url in sorted(set(re.findall(r"https://code\.claude\.com/docs/en/[^) ]*\.md", get("https://code.claude.com/docs/llms.txt")))):
        jobs.append((url, out / "cc" / url.rsplit("/", 1)[1], False))
    for url in sorted(set(re.findall(r"https://platform\.claude\.com/docs/en/[^) ]*\.md", get("https://platform.claude.com/llms.txt")))):
        if PLATFORM.search(url) and "/api/" not in url:
            jobs.append((url, out / "platform" / url.split("/docs/en/", 1)[1].replace("/", "__"), False))
    jobs += [(f"https://www.anthropic.com/engineering/{slug}", out / "eng" / f"{slug}.md", True) for slug in POSTS]
    failed = 0
    for url, path, strip in jobs:
        try:
            page = get(url)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(post_as_text(page) if strip else page, encoding="utf-8")
        except OSError as err:
            failed += 1
            print(f"FAILED {url}: {err}")
    print(f"{len(jobs) - failed} of {len(jobs)} pages in {out}")
    return 1 if failed else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(pathlib.Path(sys.argv[1])))
