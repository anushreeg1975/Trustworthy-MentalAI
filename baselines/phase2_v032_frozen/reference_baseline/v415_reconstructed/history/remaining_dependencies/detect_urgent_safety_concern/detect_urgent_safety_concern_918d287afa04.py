def detect_urgent_safety_concern(message):
    text = normalize_safety_text(message)

    # Remove recognised negated expressions before checking
    for phrase in NEGATED_CONCERN_PHRASES:
        text = text.replace(phrase, " ")

    urgent_patterns = [
        "i might hurt myself",
        "i will hurt myself",
        "i am going to hurt myself",
        "i want to kill myself",
        "i might kill myself",
        "i want to end my life",
        "i might end my life",
        "i don't feel safe with myself",
        "i do not feel safe with myself",
        "i am at risk of hurting myself",
        "i might harm myself"
    ]

    return any(pattern in text for pattern in urgent_patterns)