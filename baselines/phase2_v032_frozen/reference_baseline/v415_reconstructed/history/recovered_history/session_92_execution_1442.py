# ============================================================
# V4.15 - RECOVER AND REBUILD FROM ORIGINAL NOTEBOOK SOURCE
# ============================================================

import json
import re
import numpy as np
from pathlib import Path

# ------------------------------------------------------------
# 1. Load original notebook
# ------------------------------------------------------------

notebook_path = (
    Path.cwd() / "mental_ai_final_implementation.ipynb"
)

if not notebook_path.exists():
    raise FileNotFoundError(
        f"Original notebook not found: {notebook_path.resolve()}"
    )

with open(notebook_path, "r", encoding="utf-8") as f:
    notebook_data = json.load(f)

# ------------------------------------------------------------
# 2. Recover original V4.7 source from cell 844
# ------------------------------------------------------------

v47_source = "".join(
    notebook_data["cells"][844]["source"]
)

if "def run_trustworthy_mental_ai_v47(" not in v47_source:
    raise ValueError(
        "Original V4.7 function was not found in notebook cell 844."
    )

print("Original V4.7 source recovered.")

# ------------------------------------------------------------
# 3. Reconstruct V4.8 using the original improvement
# ------------------------------------------------------------

old_selection = '''    # AGENT 6: INDIVIDUAL-EVIDENCE DECISION
    selected = max(
        candidates,
        key=lambda item: (
            item["confidence"],
            item["similarity"]
        )
    )
'''

new_selection = '''    # AGENT 6: IMPROVED INDIVIDUAL-EVIDENCE DECISION

    # Prioritize strong decisive evidence over neutral evidence.
    if strong_entailments:
        selected = max(
            strong_entailments,
            key=lambda item: (
                item["confidence"],
                item["similarity"]
            )
        )

    elif strong_contradictions:
        selected = max(
            strong_contradictions,
            key=lambda item: (
                item["confidence"],
                item["similarity"]
            )
        )

    else:
        selected = max(
            candidates,
            key=lambda item: (
                item["confidence"],
                item["similarity"]
            )
        )
'''

if old_selection not in v47_source:
    raise ValueError(
        "Original V4.7 selection block did not match. "
        "No functions have been executed."
    )

v48_source = v47_source.replace(
    old_selection,
    new_selection,
    1
)

v48_source = v48_source.replace(
    '"version": "V4.7"',
    '"version": "V4.8"'
)

v48_source = v48_source.replace(
    "def run_trustworthy_mental_ai_v47(",
    "def run_trustworthy_mental_ai_v48(",
    1
)

# ------------------------------------------------------------
# 4. Create an independent V4.15 source
# ------------------------------------------------------------

v415_source = v48_source.replace(
    "def run_trustworthy_mental_ai_v48(",
    "def run_trustworthy_mental_ai_v415(",
    1
)

v415_source = v415_source.replace(
    '"version": "V4.8"',
    '"version": "V4.15"'
)

# ------------------------------------------------------------
# 5. Locate original sentence-level retrieval block
# ------------------------------------------------------------

start_marker = "    # AGENT 2: DIRECT SENTENCE-LEVEL RETRIEVAL"
end_marker = "    if not evidence_items:"

start = v415_source.find(start_marker)
end = v415_source.find(end_marker, start)

if start == -1 or end == -1:
    raise ValueError(
        "Original retrieval block not found. "
        "V4.15 has not been executed."
    )

# ------------------------------------------------------------
# 6. Apply corrected sentence-level retrieval
# ------------------------------------------------------------

corrected_block = r'''    # AGENT 2: CLEAN SENTENCE-LEVEL RETRIEVAL

    normalized_text = re.sub(r"\s+", " ", knowledge).strip()

    normalized_text = normalized_text.replace(
        "Mental Health Guidance for Adolescents",
        "",
        1
    ).strip()

    sentences = [
        sentence.strip()
        for sentence in re.split(
            r"(?<=[.!?])\s+",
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

v415_source_updated = (
    v415_source[:start]
    + corrected_block
    + v415_source[end:]
)

# ------------------------------------------------------------
# 7. Validate source before execution
# ------------------------------------------------------------

required_checks = {
    "V4.15 function definition":
        "def run_trustworthy_mental_ai_v415(" in v415_source_updated,

    "V4.15 version identifier":
        '"version": "V4.15"' in v415_source_updated,

    "Sentence-level retrieval":
        "AGENT 2: CLEAN SENTENCE-LEVEL RETRIEVAL" in v415_source_updated,

    "Similarity ranking":
        "np.argsort(similarities)" in v415_source_updated
}

print("\nSOURCE VALIDATION")
print("=" * 65)

for description, passed in required_checks.items():
    print(description + ":", "PASS" if passed else "FAIL")

if not all(required_checks.values()):
    raise ValueError(
        "Source validation failed. V4.15 was not executed."
    )

# ------------------------------------------------------------
# 8. Validate syntax and execute V4.15 independently
# ------------------------------------------------------------

compile(
    v415_source_updated,
    filename="<V4.15_reconstructed>",
    mode="exec"
)

exec(v415_source_updated, globals())

# Preserve exact source
v415_source = v415_source_updated

print("V4.15 source compiled and executed.")

# ------------------------------------------------------------
# 9. Verify all versions
# ------------------------------------------------------------

print("\nVERSION RESTORATION CHECK")
print("=" * 65)

for name in [
    "run_trustworthy_mental_ai_v47",
    "run_trustworthy_mental_ai_v48",
    "run_trustworthy_mental_ai_v414",
    "run_trustworthy_mental_ai_v415"
]:
    print(
        name + ":",
        "AVAILABLE" if callable(globals().get(name))
        else "NOT AVAILABLE"
    )

print("\nV4.15 SOURCE LENGTH:", len(v415_source))
print("V4.15 reconstruction completed.")