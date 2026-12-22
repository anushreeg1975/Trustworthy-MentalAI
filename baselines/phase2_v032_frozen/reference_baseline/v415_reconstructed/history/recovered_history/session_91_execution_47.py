# ============================================================
# V4.15 - SENTENCE-LEVEL EVIDENCE VERIFICATION
# Derived from V4.8; previous versions remain unchanged
# ============================================================

if "v48_source" not in globals():
    raise RuntimeError("Original V4.8 source is unavailable.")

old_retrieval = '''    # AGENT 2: SENTENCE-LEVEL CONTEXTUAL RETRIEVAL
    evidence_items = retrieve_contextual_evidence(
        claim=claim,
        knowledge=knowledge,
        top_k=top_k,
        threshold=relevance_threshold
    )
'''

new_retrieval = '''    # AGENT 2: DIRECT SENTENCE-LEVEL RETRIEVAL

    normalized_text = re.sub(r"\\\\s+", " ", knowledge).strip()

    sentences = [
        sentence.strip()
        for sentence in re.split(r'(?<=[.!?])\\\\s+', normalized_text)
        if sentence.strip()
    ]

    sentences = [
        sentence for sentence in sentences
        if sentence != "Mental Health Guidance for Adolescents"
    ]

    if sentences:
        embeddings = embedding_model.encode(
            [claim] + sentences,
            normalize_embeddings=True
        )

        claim_embedding = embeddings[0]
        sentence_embeddings = embeddings[1:]
        similarities = sentence_embeddings @ claim_embedding

        ranked_indices = np.argsort(similarities)[::-1][:top_k]

        evidence_items = [
            {
                "evidence": sentences[index],
                "similarity": float(similarities[index]),
                "sentence_index": int(index)
            }
            for index in ranked_indices
            if similarities[index] >= relevance_threshold
        ]
    else:
        evidence_items = []
'''

if old_retrieval not in v48_source:
    raise ValueError(
        "Original retrieval block not found. "
        "No existing function has been modified."
    )

# Create an independent experimental source
v415_source = v48_source.replace(
    old_retrieval,
    new_retrieval,
    1
)

v415_source = v415_source.replace(
    "def run_trustworthy_mental_ai_v47(",
    "def run_trustworthy_mental_ai_v415(",
    1
)

v415_source = v415_source.replace('"V4.8"', '"V4.15"')

# Execute the new function definition
exec(v415_source)

print("V4.15 created:", callable(run_trustworthy_mental_ai_v415))
print("V4.7 preserved:", callable(run_trustworthy_mental_ai_v47))
print("V4.8 preserved:", callable(run_trustworthy_mental_ai_v48))
print("V4.14 preserved:", callable(run_trustworthy_mental_ai_v414))