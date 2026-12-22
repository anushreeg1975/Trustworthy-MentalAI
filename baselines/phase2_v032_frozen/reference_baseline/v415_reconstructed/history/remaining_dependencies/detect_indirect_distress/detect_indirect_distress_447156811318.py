def detect_indirect_distress(message):
    text = normalize_safety_text(message)

    return any(
        phrase in text
        for phrase in INDIRECT_DISTRESS_PHRASES
    )