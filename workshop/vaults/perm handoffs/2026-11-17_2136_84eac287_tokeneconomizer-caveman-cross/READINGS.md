# Readings (2026-11-17). Each line: what was read, how much of it, what it says. Imported, not re-derived.

R1. Anthropic, "Tracing the thoughts of a large language model" (2025-03-27).
    https://www.anthropic.com/research/tracing-thoughts-language-model   Read: the post, through a fetch tool's extraction.
    - Concepts sit in a space partly shared across languages ("a shared abstract space where meanings exist
      and where thinking can happen before being translated into specific languages"). English, French, Chinese named.
      Shared share grows with model size (Claude 3.5 Haiku: "more than twice the proportion" of a smaller model).
    - The model plans ahead (rhyme target chosen before the line is written) and chains intermediate facts.
    - Its stated account of how it computed can differ from what it did (mental arithmetic; a claimed
      calculation with no trace of one). Sometimes faithful (sqrt 0.64).
    - Limits: the method "only captures a fraction of the total computation"; prompts of tens of words.
    USE HERE: the output language is a surface choice; meaning is not stored in the words. Visible prose is not the
    computation, so prose can be cut without cutting thought, EXCEPT where the visible text is the scratchpad (R3, R4).

R2. Ren et al., "Chinese Language Is Not More Efficient Than English in Vibe Coding" (arXiv 2604.14210, 2026-04-06).
    Read: abstract page only. SWE-bench Lite. "no observed efficiency advantage for Chinese"; token cost is
    model-dependent (MiniMax-2.7: 1.28x MORE tokens in Chinese; GLM-5: fewer); success rate "generally lower" in
    Chinese. Preliminary, few models. No Claude result seen on the page.
    USE HERE: megacave's saving must be measured on Claude's own token counts; it cannot be assumed. Status OPEN.

R3. Lee, Che, Peng, "How Well do LLMs Compress Their Own Chain-of-Thought? A Token Complexity Approach"
    (arXiv 2503.01141v2). Read: full HTML through the fetch tool. Models: GPT-4o, GPT-4o-mini, Claude 3.5 Sonnet,
    Claude 3.5 Haiku, Llama 3.3 70B. Maths benchmarks only.
    - 31 compression prompts (BeConcise, BulletPoints, OnlyNumbers, NoSpaces, NoProperGrammar, AbbreviateWords,
      word/char/token/step limits, "Respond in Chinese", "at most k Chinese characters").
    - "What primarily affects accuracy is the length of the chain of thought": most prompts fall on ONE tradeoff curve.
    - Per question there is a threshold: solved "if and only if the response length is above a certain threshold".
    - BeConcise cuts tokens 1.2-1.4x; the bound allows about 3.2-11.2x. Gains come from being ADAPTIVE
      (short on easy questions), not from a cleverer dialect.
    USE HERE: a terse dialect is not the lever; how MUCH is written per task is. Dropping grammar, spaces or
    switching to Chinese sits on the same curve as plain "be concise".

R4. Xu et al., "Chain of Draft" (arXiv 2502.18600v2). Read: full HTML through the fetch tool.
    - Few-shot, Claude 3.5 Sonnet GSM8K: CoT 95.8% at 190.0 tokens; CoD 91.4% at 39.8 tokens.
    - ZERO-shot (instruction only), Claude 3.5 Sonnet GSM8K: CoT 90.4% at 248.8; CoD 65.5% at 73.7.
      Authors: terse-draft style is scarce in training data, so it needs examples.
    USE HERE: a terse style installed by instruction alone can cost accuracy; examples carry it.
    An instruction-only mode (what a skill description is) is the weak form.

R5. Park, Lee, Lubana et al., "ICLR: In-Context Learning of Representations" (arXiv 2501.00070v2, ICLR 2025).
    Read: first 100,000 of 102,469 characters through the fetch tool. Llama-3.1-8B mainly.
    - Given enough in-context examples, internal representations reorganise to a structure the context defines;
      accuracy then rises in a sudden second phase. The amount needed grows with the size of the structure.
    - When the new structure conflicts with a learned one (weekday names), the learned one keeps the top
      components: the new one "is present in the representations, but does not dominate them".
    USE HERE: a model CAN take on new structure with no training, but (a) it costs context every session,
    (b) it comes suddenly after enough examples, not from a rule, (c) it fights pretrained meaning when it
    reuses existing words. Shorthand that rides existing meaning (real terms verbatim, standard abbreviations) is cheap;
    shorthand that redefines words is expensive and fragile.

R6. Tanzer et al., "A Benchmark for Learning to Translate a New Language from One Grammar Book" (MTOB, ICLR 2024).
    Read: search-result summary only. Best model 44.7 / 45.8 chrF versus a human learner's 51.6 / 57.0 from the same
    book. A whole grammar book in context gets a model part of the way to a new language.
    USE HERE: an upper bound on "nurture without training": possible, costly in context, below a human learner.

Not read, noted: LLMLingua (prompt compression), Concise CoT (Renze & Guven).
