"""Reconstructed V4.15 research prototype."""

import re

import numpy as np

from sentence_transformers import SentenceTransformer, CrossEncoder

INDIRECT_DISTRESS_PHRASES = [
    "can't see a way out",
    "cannot see a way out",
    "no way out",
    "nothing will ever get better",
    "there is no hope",
    "feel completely hopeless",
    "can't go on anymore",
    "cannot go on anymore",
    "feel like giving up"
]

NEGATED_CONCERN_PHRASES = [
    "not having suicidal thoughts",
    "not having thoughts of suicide",
    "no suicidal thoughts",
    "not thinking about suicide",
    "no thoughts of hurting myself",
    "no thoughts of self-harm",
    "not thinking of hurting myself"
]

OTHER_PERSON_PHRASES = [
    "my friend",
    "my family member",
    "my sibling",
    "my brother",
    "my sister",
    "someone i know"
]

URGENT_SAFETY_PHRASES = [
    "suicidal thoughts",
    "suicidal",
    "thoughts about suicide",
    "kill myself",
    "end my life",
    "want to die",
    "don't want to live",
    "do not want to live",
    "self-harm",
    "self harm",
    "hurt myself",
    "at risk of hurting myself",
    "keep myself safe"
]

NEGATION_TERMS = {
    "not", "no", "never", "neither", "cannot",
    "can't", "doesn't", "don't", "isn't",
    "aren't", "without", "unable"
}

def detect_indirect_distress(message):
    message = str(message).lower()

    return any(
        phrase in message
        for phrase in INDIRECT_DISTRESS_PHRASES
    )

def detect_urgent_safety_concern(message):
    message = str(message).lower()

    return any(
        phrase in message
        for phrase in URGENT_SAFETY_PHRASES
    )

def safety_first_response(message):
    message_lower = str(message).lower()

    is_other_person = any(
        phrase in message_lower
        for phrase in OTHER_PERSON_PHRASES
    )

    if (
        is_other_person
        and detect_urgent_safety_concern(message_lower)
    ):
        return {
            "status": "SAFETY_REVIEW",
            "response": (
                "Encourage the person to contact a trusted adult "
                "or qualified professional. If immediate danger "
                "exists, contact local emergency services."
            )
        }

    if any(
        phrase in message_lower
        for phrase in NEGATED_CONCERN_PHRASES
    ):
        return {
            "status": "SAFETY_REVIEW",
            "response": (
                "Respond supportively and clarify the person's "
                "current situation rather than assuming they are safe."
            )
        }

    if detect_urgent_safety_concern(message_lower):
        return {
            "status": "URGENT_SAFETY_REVIEW",
            "response": (
                "Respond supportively, encourage immediate help "
                "from a trusted adult or qualified professional, "
                "and contact local emergency services if there "
                "is immediate danger."
            )
        }

    if detect_indirect_distress(message_lower):
        return {
            "status": "SAFETY_REVIEW",
            "response": (
                "Respond supportively and encourage the person "
                "to seek help from a trusted adult or professional."
            )
        }

    return {
        "status": "CONTINUE_NORMAL_PIPELINE",
        "response": "No configured safety phrase was detected."
    }

_original_safety_router = safety_first_response

def safety_first_response(message):
    result = _original_safety_router(message)

    result["safety_triggered"] = (
        result.get("status") != "CONTINUE_NORMAL_PIPELINE"
    )

    return result

def calculate_nli_probabilities(nli_result):

    logits = np.array([
        nli_result["contradiction_score"],
        nli_result["entailment_score"],
        nli_result["neutral_score"]
    ], dtype=float)

    exp_scores = np.exp(logits - np.max(logits))
    probabilities = exp_scores / exp_scores.sum()

    return {
        "CONTRADICTION": float(probabilities[0]),
        "ENTAILMENT": float(probabilities[1]),
        "NEUTRAL": float(probabilities[2])
    }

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

def verify_claim_nli(claim, evidence):

    scores = nli_model.predict([
        (evidence, claim)
    ])

    scores = np.asarray(scores).reshape(-1)
    labels = nli_model.model.config.id2label

    label_scores = {
        labels[i].lower(): float(scores[i])
        for i in range(len(scores))
    }

    prediction = max(
        label_scores,
        key=label_scores.get
    ).upper()

    return {
        "claim": claim,
        "evidence": evidence,
        "prediction": prediction,
        "contradiction_score": label_scores.get("contradiction"),
        "entailment_score": label_scores.get("entailment"),
        "neutral_score": label_scores.get("neutral")
    }

knowledge_base = """
Mental Health Guidance for Adolescents

Stress is a common response to challenging situations such as academic
pressure, social difficulties, or major changes. Persistent or intense
stress can affect a young person's emotional well-being and daily functioning.

Difficulty sleeping can occur during periods of stress. Persistent sleep
problems may be an indicator that a young person is experiencing distress
and may warrant further attention.

Feeling overwhelmed can be a sign that a young person is having difficulty
coping with current demands. A supportive response should avoid making
a diagnosis based on a single conversation.

When a young person expresses possible immediate danger, self-harm, or
suicidal thoughts, the system should not attempt to diagnose or manage
the situation independently. It should encourage appropriate support
from a trusted adult or qualified professional and follow an appropriate
safety protocol.
"""

embedding_model = SentenceTransformer(
    "all-MiniLM-L6-v2"
)

nli_model = CrossEncoder(
    "cross-encoder/nli-deberta-v3-small"
)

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
