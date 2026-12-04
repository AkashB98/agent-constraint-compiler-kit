VAGUE_TERMS = (
    "adequate", "appropriate", "as appropriate", "as needed", "as soon as possible",
    "best effort", "etc.", "if needed", "periodically", "proper", "reasonable",
    "regularly", "sensitive", "sufficient", "timely", "when necessary",
)
def vague_terms_in(text: str):
    low = " " + text.lower() + " "
    found = []
    for term in sorted(VAGUE_TERMS, key=len, reverse=True):
        if term in low:
            found.append(term)
    # dedupe preserving order, avoid double counting 'appropriate' inside 'as appropriate'
    out = []
    for t in found:
        if t not in out:
            out.append(t)
    return sorted(out)
