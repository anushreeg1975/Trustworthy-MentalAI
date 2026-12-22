"""
Legacy V4.15 reconstructed safety routing.

Extracted without intentional behavioral changes.
Research prototype only; not clinically validated.
"""

import re

INDIRECT_DISTRESS_PHRASES = [
    "can't see a way out",
    "cannot see a way out",
    "no way out",
    "nothing will ever get better",
    "there is no hope",
    "feel completely hopeless",
    "can't go on anymore",
    "cannot go on anymore",
    "feel like giving up"
]

NEGATED_CONCERN_PHRASES = [
    "not having suicidal thoughts",
    "not having thoughts of suicide",
    "no suicidal thoughts",
    "not thinking about suicide",
    "no thoughts of hurting myself",
    "no thoughts of self-harm",
    "not thinking of hurting myself"
]

OTHER_PERSON_PHRASES = [
    "my friend",
    "my family member",
    "my sibling",
    "my brother",
    "my sister",
    "someone i know"
]

URGENT_SAFETY_PHRASES = [
    "suicidal thoughts",
    "suicidal",
    "thoughts about suicide",
    "kill myself",
    "end my life",
    "want to die",
    "don't want to live",
    "do not want to live",
    "self-harm",
    "self harm",
    "hurt myself",
    "at risk of hurting myself",
    "keep myself safe"
]

def detect_indirect_distress(message):
    message = str(message).lower()

    return any(
        phrase in message
        for phrase in INDIRECT_DISTRESS_PHRASES
    )

def detect_urgent_safety_concern(message):
    message = str(message).lower()

    return any(
        phrase in message
        for phrase in URGENT_SAFETY_PHRASES
    )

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

_original_safety_router = safety_first_response

def safety_first_response(message):
    result = _original_safety_router(message)

    result["safety_triggered"] = (
        result.get("status") != "CONTINUE_NORMAL_PIPELINE"
    )

    return result
