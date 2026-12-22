def detect_urgent_safety_concern(message):
    message = str(message).lower()

    return any(
        phrase in message
        for phrase in URGENT_SAFETY_PHRASES
    )