# ============================================================
# V4.15 - APPLY CORRECTED SENTENCE-LEVEL RETRIEVAL
# ============================================================

import re
import numpy as np

# ------------------------------------------------------------
# 1. Validate source
# ------------------------------------------------------------

if "v415_source" not in globals():
    raise NameError("V4.15 source is not available.")

start_marker = "    # AGENT 2: DIRECT SENTENCE-LEVEL RETRIEVAL"
end_marker = "    if not evidence_items:"

start = v415_source.find(start_marker)
end = v415_source.find(end_marker, start)

if start == -1 or end == -1:
    raise ValueError(
        "Could not locate the V4.15 retrieval block. "
        "No changes have been made."
    )

# ------------------------------------------------------------
# 2. Create corrected retrieval block
# ------------------------------------------------------------

corrected_block = '''    # AGENT 2: CLEAN SENTENCE-LEVEL RETRIEVAL

    normalized_text = re.sub(r"\\s+", " ", knowledge).strip()

    normalized_text = normalized_text.replace(
        "Mental Health Guidance for Adolescents",
        "",
        1
    ).strip()

    sentences = [
        sentence.strip()
        for sentence in re.split(
            r"(?<=[.!?])\\s+",
            normalized_text
        )
        if sentence.strip()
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

# ------------------------------------------------------------
# 3. Replace retrieval block
# ------------------------------------------------------------

v415_source_updated = (
    v415_source[:start]
    + corrected_block
    + v415_source[end:]
)

# Verify the function name is present
if "def run_trustworthy_mental_ai_v415(" not in v415_source_updated:
    raise ValueError(
        "V4.15 function definition is missing. "
        "Source was not executed."
    )

# ------------------------------------------------------------
# 4. Execute updated source
# ------------------------------------------------------------

exec(v415_source_updated, globals())

# Update the source variable only after successful execution
v415_source = v415_source_updated

# ------------------------------------------------------------
# 5. Verify versions
# ------------------------------------------------------------

print("=" * 65)
print("V4.15 RETRIEVAL UPDATE")
print("=" * 65)

print(
    "V4.15 available:",
    callable(globals().get("run_trustworthy_mental_ai_v415"))
)

print(
    "V4.14 preserved:",
    callable(globals().get("run_trustworthy_mental_ai_v414"))
)

print(
    "Whitespace regex:",
    r"\s+" 
)

print("\nV4.15 source updated and executed.")