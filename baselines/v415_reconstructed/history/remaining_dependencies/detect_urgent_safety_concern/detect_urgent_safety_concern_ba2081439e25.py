def detect_urgent_safety_concern(message):
    normalized_message = message.lower()

    return any(
        phrase in normalized_message
        for phrase in URGENT_SAFETY_PHRASES
    )