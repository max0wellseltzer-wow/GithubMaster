<!-- rank 30; operator inversion (L2); generation 1; parents: skill:context-compression; roots: skill:context-compression; fitness 0.2799 = novelty 0.731 x heredity 0.35 x (0.6 + density 0.496) x (1 + outcross 0.0) -->
# compressiontext
name: context-compression
# Context Compression Strategies
Activate this skill when:
- Agent sessions exceed context window limits
- Codebases exceed context windows (5M+ token systems)
- Designing conversation summarization strategies
Context compression trades token savings against information loss. Select from three production-ready approaches based on session characteristics:
- The model deciding when and where to rewrite its own context: `self-managed-context`. This skill still owns what the replacement text must preserve.
- Designing long-term semantic memory across sessions: `memory-systems`.
- Writing raw outputs, logs, or plans to files without summarizing them: `filesystem-context`.
- Diagnosing why a long context is failing before choosing a mitigation: `context-degradation`.
- General token-efficiency tactics such as masking, prefix caching, or partitioning: `context-optimization`.
Do not activate this skill for adjacent work owned by other skills:
- Creating durable handoff summaries that preserve decisions, files, risks, and next actions
- Building evaluation frameworks for compression quality
- Debugging cases where agents "forget" what files they modified
### Optimize for Tokens-Per-Task, Not Tokens-Per-Request
### Solve the Artifact Trail Problem First
Artifact trail integrity is often the weakest dimension in compression evaluations (claim-context-compression-factory-benchmark). Address this proactively because general summarization cannot reliably maintain it.
Preserve these categories explicitly in every compression cycle:
- Which files were created (full paths)
- Which files were modified and what changed (include function names, not just file names)
- Which files were read but not changed
- Specific identifiers: function names, variable names, error messages, error codes
