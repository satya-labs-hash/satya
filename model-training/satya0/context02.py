"""Optional context repair. Reference tokens are unmodified, only the matching window moves."""
from match02 import BOUNDARY, WORD, pad
from repeat02 import tokens_and_flags
from cases01 import SUFFIX


def window(prompt):
    """Broaden only a very short follow-up with no directly repeated word in its question."""
    stops=list(BOUNDARY.finditer(prompt))
    if len(stops)<2 or not prompt.endswith("?"):
        return prompt
    last=stops[-1]
    tokens=lambda s: [m[0].casefold() for m in WORD.finditer(s)]
    query=tokens(prompt[last.end():])
    if not 1<=len(query)<=3 or set(query).intersection(tokens(prompt[:last.start()])):
        return prompt
    start=stops[-2].end()
    shared=set(tokens(prompt[:start])).intersection(tokens(prompt[start:last.start()]))
    if not shared.difference({"a","an","the","to","of","for","is","in","and","on"}):
        return prompt
    # Keep offsets and model input unchanged. Treat the two sentences as a single query
    # only while computing word matches. No rights or other answer terms are parsed.
    return prompt[:last.start()]+","+prompt[last.start()+1:]


def context_vectors(prompts,tokenizer):
    texts=[p.strip() for p in prompts]
    if not all(texts):
        raise ValueError("Empty question")
    enc=tokenizer.encode_batch([p+SUFFIX for p in texts])
    return pad([tokens_and_flags(window(p),e,tokenizer.get_vocab_size())
                for p,e in zip(texts,enc,strict=True)])
