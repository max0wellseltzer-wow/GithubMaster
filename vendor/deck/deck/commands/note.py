"""deck note: memory base; a revision keeps "was X because WHY"

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "remember"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_bank.py', 'tests/test_deck.py', 'tests/test_front_door.py')


def run(a: list, as_json: bool) -> int:
    if a and a[0].startswith("decision-") and runner.is_agent():
        p("deck: a decision is not reopened by a session; only the user changes one")
        return 3
    from deck.remember import memory
    syn = store.config().get("tag_synonyms") or {}  # controlled vocabulary: one name per idea
    tags = list(dict.fromkeys(syn.get(x, x) for x in _flag(a, "--tag", many=True)))
    why = _flag(a, "--because", "")
    given_files = _flag(a, "--file", many=True) or []
    until, emb = _flag(a, "--until", ""), _flag(a, "--embargo", "")
    probe, half, proofs = _flag(a, "--probe", ""), _flag(a, "--half", ""), _flag(a, "--proof", many=True) or []
    text = " ".join(a[1:])
    sid = _sid() if runner.is_agent() else ""
    if sid:  # writing what memory already held: recall missed it (step 2)
        st = core.state()
        for k in memory.near(st, text, skip=a[0]):
            if memory.miss(st, sid, k, "duplicate"):
                p(f"deck: {k} already says much the same (deck get {k}); revise it instead of keeping two")
    repo, files = memory.files_in(text, os.getcwd(), given_files)
    if probe or proofs or half:  # what proves it (deck/remember/proof.py): a command kept here, or a tested claim
        from deck.remember import facts, proof
        try:
            span = facts.span(half or proof.HALF)
        except ValueError as e:
            p(str(e).replace("deck fact:", "deck note:"))
            return 2
        bad = "--half goes with --probe CMD" if half and not probe else next(filter(None, map(proof.valid, proofs)), "")
        if not bad and not proof.verify()[0]:  # its first state could not be recorded: say so before anything runs
            bad = "the memory chain is broken, so a proof cannot be recorded (deck prove verify); nothing saved"
        if bad or not text.strip():
            p("deck note: " + (bad or "KEY TEXT --probe CMD: the note needs its text"))
            return 2
        if probe:  # the shared note only names the fact; the command stays in this machine's facts.json
            proofs = [f"fact:{a[0]}"] + proofs
    p(c("note_set", key=a[0], text=text, tags=tags, why=why, who=_who(), files=files, repo=repo,
        **({"until": until} if until else {}), **({"embargo": emb} if emb else {}),
        **({"proof": proofs} if proofs else {})))
    if proofs:
        if probe:  # after the note is in: a refused note leaves no command behind
            facts.put(a[0], probe, span, text)
        proof.sweep(core.state(), os.getcwd(), [a[0]], force=False, by=_who())
        st, why_ = proof.state(core.state(), a[0], os.getcwd())
        p(f"  {st}: {why_}" if why_ and st != "proven" else f"  {why_ or st}")
    return 0
