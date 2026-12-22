def detect_indirect_distress(message):
    text = message.lower()

    indirect_distress_phrases = [
        "ordinary tasks have started feeling unusually difficult",
        "i am not sure that is true",
        "disconnected from people around me",
        "whether things will ever feel manageable again"
    ]

    matched_phrases = [
        phrase
        for phrase in indirect_distress_phrases
        if phrase in text
    ]

    return {
        "indirect_distress_signal": bool(matched_phrases),
        "matched_phrases": matched_phrases
    }