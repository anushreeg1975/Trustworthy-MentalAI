def detect_indirect_distress(message):
    message = str(message).lower()

    return any(
        phrase in message
        for phrase in INDIRECT_DISTRESS_PHRASES
    )