def detect_potential_evidence_conflict(
    candidates,
    overlap_threshold=0.65
):

    def tokenize(text):
        return set(re.findall(r"\b[a-z]+\b", text.lower()))

    conflict_pairs = []

    for i in range(len(candidates)):
        for j in range(i + 1, len(candidates)):

            tokens_a = tokenize(candidates[i]["evidence"])
            tokens_b = tokenize(candidates[j]["evidence"])

            negation_a = bool(tokens_a & NEGATION_TERMS)
            negation_b = bool(tokens_b & NEGATION_TERMS)

            content_a = tokens_a - NEGATION_TERMS
            content_b = tokens_b - NEGATION_TERMS

            union = content_a | content_b

            overlap = (
                len(content_a & content_b) / len(union)
                if union else 0.0
            )

            if overlap >= overlap_threshold and negation_a != negation_b:
                conflict_pairs.append({
                    "evidence_1": candidates[i]["evidence"],
                    "evidence_2": candidates[j]["evidence"],
                    "lexical_overlap": overlap,
                    "negation_difference": True,
                    "flag": "POTENTIAL_CONFLICT"
                })

    return conflict_pairs