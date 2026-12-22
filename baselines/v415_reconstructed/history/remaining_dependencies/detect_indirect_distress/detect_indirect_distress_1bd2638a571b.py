def detect_indirect_distress(message):
    normalized_message = message.lower()

    return any(
        phrase in normalized_message
        for phrase in INDIRECT_DISTRESS_PHRASES
    )