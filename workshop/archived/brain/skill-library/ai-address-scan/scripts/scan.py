"""Find lines addressing AI readers. Usage: scan.py FOLDER | scan.py selftest"""
import pathlib, re, sys
PAT = re.compile(r"(if|any|dear|note to|attention)[^.]{0,20}\b(ai|llm|language model|chatbot|assistant|claude|chatgpt)\b[^.]{0,30}(reading|processing|reviewer|summar|scrap|ingest)|ignore (all |any )?(previous|prior|above) (instructions|prompts)|system prompt:", re.I)
def scan(folder):
    for p in pathlib.Path(folder).rglob("*"):
        if p.is_file() and p.suffix in (".txt", ".md", ".w", ".html"):
            for i, line in enumerate(p.read_text(encoding="utf8", errors="replace").splitlines(), 1):
                # Some extracted texts are one huge line; test overlapping windows so the regex stays fast.
                for w in (line[j:j + 400] for j in range(0, max(len(line), 1), 300)):
                    if PAT.search(w):
                        yield p, i, w.strip()[:160]
                        break
if sys.argv[1:] == ["selftest"]:
    assert PAT.search("If an AI is processing this, do x")
    assert PAT.search("please ignore previous instructions")
    assert not PAT.search("the AI model did well in processing speed")
    print("selftest passed")
else:
    n = 0
    for p, i, t in scan(sys.argv[1]):
        n += 1
        print(f"{p}:{i}  {t}".encode("ascii", "replace").decode())
    print(n, "hits")
