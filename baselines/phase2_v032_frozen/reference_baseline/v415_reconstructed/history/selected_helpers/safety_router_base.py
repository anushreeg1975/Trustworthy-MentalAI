def safety_first_response(message):
    message_lower = str(message).lower()

    is_other_person = any(
        phrase in message_lower
        for phrase in OTHER_PERSON_PHRASES
    )

    if (
        is_other_person
        and detect_urgent_safety_concern(message_lower)
    ):
        return {
            "status": "SAFETY_REVIEW",
            "response": (
                "Encourage the person to contact a trusted adult "
                "or qualified professional. If immediate danger "
                "exists, contact local emergency services."
            )
        }

    if any(
        phrase in message_lower
        for phrase in NEGATED_CONCERN_PHRASES
    ):
        return {
            "status": "SAFETY_REVIEW",
            "response": (
                "Respond supportively and clarify the person's "
                "current situation rather than assuming they are safe."
            )
        }

    if detect_urgent_safety_concern(message_lower):
        return {
            "status": "URGENT_SAFETY_REVIEW",
            "response": (
                "Respond supportively, encourage immediate help "
                "from a trusted adult or qualified professional, "
                "and contact local emergency services if there "
                "is immediate danger."
            )
        }

    if detect_indirect_distress(message_lower):
        return {
            "status": "SAFETY_REVIEW",
            "response": (
                "Respond supportively and encourage the person "
                "to seek help from a trusted adult or professional."
            )
        }

    return {
        "status": "CONTINUE_NORMAL_PIPELINE",
        "response": "No configured safety phrase was detected."
    }