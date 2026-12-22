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