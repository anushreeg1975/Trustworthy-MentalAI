def detect_urgent_safety_concern(message):
    message = str(message).lower()

    # Remove explicitly negated phrases before checking urgent signals.
    cleaned_message = message

    for phrase in sorted(NEGATED_CONCERN_PHRASES, key=len, reverse=True):
        cleaned_message = cleaned_message.replace(phrase, " ")

    return any(
        phrase in cleaned_message
        for phrase in URGENT_SAFETY_PHRASES
    )