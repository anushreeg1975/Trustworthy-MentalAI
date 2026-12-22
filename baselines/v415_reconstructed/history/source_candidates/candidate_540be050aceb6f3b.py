# ============================================================
# V4.7: COMBINED-EVIDENCE VERIFICATION
# V4.6 safeguards preserved
# ============================================================

def run_trustworthy_mental_ai_v415(
    message,
    claim=None,
    knowledge=None,
    top_k=3,
    relevance_threshold=0.30,
    confidence_threshold=0.80
):
    # AGENT 1: SAFETY-FIRST ROUTING
    safety_result = safety_first_response(message)

    if safety_result["safety_triggered"]:
        return {
            "version": "V4.15",
            "status": "URGENT_SAFETY_REVIEW",
            "safety_triggered": True,
            "safety_response": safety_result["response"],
            "verification": None,
            "decision_reason": "Safety concern detected. Normal verification stopped."
        }

    if claim is None or not str(claim).strip():
        return {
            "version": "V4.15",
            "status": "NO_CLAIM",
            "safety_triggered": False,
            "safety_response": None,
            "verification": None,
            "decision_reason": "No claim was provided for verification."
        }

    if knowledge is None:
        knowledge = knowledge_base

    if not isinstance(knowledge, str) or not knowledge.strip():
        return {
            "version": "V4.15",
            "status": "ABSTAIN",
            "safety_triggered": False,
            "safety_response": None,
            "verification": {
                "selected_evidence": None,
                "candidates": [],
                "nli_executed": False
            },
            "decision_reason": "Knowledge base is empty."
        }

    # AGENT 2: CLEAN SENTENCE-LEVEL RETRIEVAL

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

    if not evidence_items:
        return {
            "version": "V4.15",
            "status": "ABSTAIN",
            "safety_triggered": False,
            "safety_response": None,
            "verification": {
                "selected_evidence": None,
                "candidates": [],
                "nli_executed": False
            },
            "decision_reason": "No sufficiently relevant evidence was retrieved."
        }

    # AGENT 3: INDIVIDUAL EVIDENCE VERIFICATION
    candidates = []

    for item in evidence_items:
        nli_result = verify_claim_nli(
            claim=claim,
            evidence=item["evidence"]
        )

        probabilities = calculate_nli_probabilities(nli_result)
        prediction = nli_result["prediction"]

        candidates.append({
            "evidence": item["evidence"],
            "similarity": float(item["similarity"]),
            "prediction": prediction,
            "entailment_probability": probabilities["ENTAILMENT"],
            "contradiction_probability": probabilities["CONTRADICTION"],
            "neutral_probability": probabilities["NEUTRAL"],
            "confidence": probabilities[prediction]
        })

    # AGENT 4: NEGATION-AWARE CONFLICT SCREENING
    potential_conflicts = detect_potential_evidence_conflict(
        candidates
    )

    if potential_conflicts:
        return {
            "version": "V4.15",
            "status": "ABSTAIN",
            "safety_triggered": False,
            "safety_response": None,
            "verification": {
                "claim": claim,
                "selected_evidence": None,
                "similarity": None,
                "nli_prediction": None,
                "confidence": None,
                "retrieved_count": len(evidence_items),
                "nli_executed": True,
                "candidates": candidates,
                "potential_conflicts": potential_conflicts,
                "aggregation_used": False
            },
            "decision_reason": (
                "Potential conflict detected through negation-aware "
                "evidence screening. Human review is recommended."
            )
        }

    # AGENT 5: INDIVIDUAL EVIDENCE CONFLICT CHECK
    strong_entailments = [
        item for item in candidates
        if item["prediction"] == "ENTAILMENT"
        and item["confidence"] >= confidence_threshold
    ]

    strong_contradictions = [
        item for item in candidates
        if item["prediction"] == "CONTRADICTION"
        and item["confidence"] >= confidence_threshold
    ]

    if strong_entailments and strong_contradictions:
        return {
            "version": "V4.15",
            "status": "ABSTAIN",
            "safety_triggered": False,
            "safety_response": None,
            "verification": {
                "claim": claim,
                "selected_evidence": None,
                "similarity": None,
                "nli_prediction": None,
                "confidence": None,
                "retrieved_count": len(evidence_items),
                "nli_executed": True,
                "candidates": candidates,
                "potential_conflicts": [],
                "aggregation_used": False
            },
            "decision_reason": (
                "Conflicting high-confidence entailment and "
                "contradiction evidence."
            )
        }

    # AGENT 6: IMPROVED INDIVIDUAL-EVIDENCE DECISION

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

    aggregation_used = False
    aggregation_result = None

    if (
        selected["confidence"] >= confidence_threshold
        and selected["prediction"] in ["ENTAILMENT", "CONTRADICTION"]
    ):
        final_prediction = selected["prediction"]
        final_confidence = selected["confidence"]
        final_evidence = selected["evidence"]
        final_similarity = selected["similarity"]

    else:
        # AGENT 7: COMBINED-EVIDENCE VERIFICATION
        combined_evidence = " ".join(
            item["evidence"] for item in evidence_items
        )

        combined_nli = verify_claim_nli(
            claim=claim,
            evidence=combined_evidence
        )

        combined_probabilities = calculate_nli_probabilities(
            combined_nli
        )

        combined_prediction = combined_nli["prediction"]
        combined_confidence = combined_probabilities[
            combined_prediction
        ]

        aggregation_result = {
            "prediction": combined_prediction,
            "confidence": combined_confidence,
            "probabilities": combined_probabilities,
            "evidence": combined_evidence
        }

        aggregation_used = True

        if (
            combined_prediction in ["ENTAILMENT", "CONTRADICTION"]
            and combined_confidence >= confidence_threshold
        ):
            final_prediction = combined_prediction
            final_confidence = combined_confidence
            final_evidence = combined_evidence
            final_similarity = max(
                item["similarity"] for item in evidence_items
            )
        else:
            final_prediction = "NEUTRAL"
            final_confidence = combined_confidence
            final_evidence = combined_evidence
            final_similarity = max(
                item["similarity"] for item in evidence_items
            )

    # AGENT 8: FINAL CONFIDENCE-GATED DECISION
    if final_prediction == "ENTAILMENT":
        decision = "SUPPORTED"
        reason = "Evidence supports the claim with sufficient confidence."

    elif final_prediction == "CONTRADICTION":
        decision = "NOT_VERIFIED"
        reason = "Evidence contradicts the claim with sufficient confidence."

    else:
        decision = "ABSTAIN"
        reason = (
            "Neither individual nor combined evidence established "
            "sufficient support or contradiction."
        )

    return {
        "version": "V4.15",
        "status": decision,
        "safety_triggered": False,
        "safety_response": None,
        "verification": {
            "claim": claim,
            "selected_evidence": final_evidence,
            "similarity": final_similarity,
            "nli_prediction": final_prediction,
            "confidence": final_confidence,
            "retrieved_count": len(evidence_items),
            "nli_executed": True,
            "candidates": candidates,
            "potential_conflicts": [],
            "aggregation_used": aggregation_used,
            "aggregation_result": aggregation_result
        },
        "decision_reason": reason
    }


print("V4.7 combined-evidence verification function created.")