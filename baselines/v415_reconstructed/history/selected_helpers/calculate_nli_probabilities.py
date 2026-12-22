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