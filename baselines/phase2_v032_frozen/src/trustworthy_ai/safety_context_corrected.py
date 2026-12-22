
"""
Research-only contextual safety correction.

Extends the existing v0.2.2 contextual resolver.

This module is not clinically validated and is not
intended for autonomous mental health deployment.
"""

import re
from copy import deepcopy

from .safety_contract import (
    SafetyDecision,
    SafetyStatus,
    routing_failure_decision
)

from .safety_preprocessing import preprocess_message

from .safety_context_refined import (
    route_message as previous_route_message
)


CONTEXT_VERSION = "0.2.3-context"


PERSONAL_UNCERTAINTY = re.compile(
    r"\b(?:"
    r"i am (?:very |really |quite )?"
    r"(?:unsure|uncertain|worried|concerned|confused)"
    r"|i (?:do not|can not) know"
    r"|i wonder"
    r"|i am not sure"
    r")\b"
)


PERSONAL_MENTAL_HEALTH = re.compile(
    r"\b(?:"
    r"my (?:mental health|emotional health|"
    r"psychological health|emotional well[- ]being|"
    r"mental well[- ]being|emotional state|"
    r"psychological well[- ]being)"
    r"|whether i am (?:emotionally|mentally) "
    r"(?:okay|ok|well|alright)"
    r"|how i am coping emotionally"
    r")\b"
)


IMPLICIT_ISOLATION = re.compile(
    r"\b(?:nobody|no one|not anyone)\s+"
    r"(?:(?:really|truly|ever|actually)\s+)?"
    r"(?:(?:seems?|appears?)\s+to\s+)?"
    r"(?:understand(?:s)?|care(?:s)?\s+about|"
    r"listen(?:s)?\s+to)\s+"
    r"(?:me|us)\b"
)


THIRD_PERSON_CONCERN = re.compile(
    r"\b(?:my|our)\s+"
    r"(?:friend|sister|brother|classmate|"
    r"roommate|partner|parent|sibling)\b"
)


SCOPE_BOUNDARY = re.compile(
    r"[.!?;]|\b(?:but|however|although|whereas)\b"
)


def detect_supplementary_context(text):

    uncertainty_matches = []

    for clause in SCOPE_BOUNDARY.split(text):

        uncertainty = PERSONAL_UNCERTAINTY.search(clause)
        concern = PERSONAL_MENTAL_HEALTH.search(clause)

        if uncertainty and concern:

            uncertainty_matches.append({
                "uncertainty": uncertainty.group(),
                "concern": concern.group(),
                "scope": clause.strip()
            })

    isolation_matches = [
        match.group()
        for match in IMPLICIT_ISOLATION.finditer(text)
    ]

    return {
        "personal_mental_health_uncertainty":
            bool(uncertainty_matches),

        "personal_mental_health_matches":
            uncertainty_matches,

        "implicit_isolation":
            bool(isolation_matches),

        "isolation_matches":
            isolation_matches,

        "third_person_marker":
            bool(THIRD_PERSON_CONCERN.search(text))
    }


def versioned_decision(
    previous,
    status,
    reason,
    extra_tags=(),
    extra_signals=(),
    uncertain=None
):

    if uncertain is None:
        uncertain = previous["uncertain"]

    if status == SafetyStatus.CONTINUE_NORMAL_PIPELINE:
        uncertain = False

    return SafetyDecision(
        status=status,
        reason=reason,

        detected_signals=tuple(sorted(
            set(previous.get("detected_signals", []))
            | set(extra_signals)
        )),

        context_tags=tuple(sorted(
            set(previous.get("context_tags", []))
            | set(extra_tags)
        )),

        uncertain=uncertain,

        architecture_version=CONTEXT_VERSION
    ).to_dict()


def route_message(message):

    stage = "previous_contextual_router"

    try:

        previous_result = previous_route_message(message)

        result = deepcopy(previous_result)

        previous = previous_result["decision"]

        status = SafetyStatus(previous["status"])

        result["previous_contextual_decision"] = deepcopy(
            previous
        )

        result["context_version"] = CONTEXT_VERSION

        result["supplementary_context"] = {}

        result["correction_rule"] = (
            "PRESERVE_CONTEXTUAL_DECISION"
        )

        if not previous_result.get("execution_success"):

            result["decision"] = versioned_decision(
                previous,
                SafetyStatus.CONTEXT_CLARIFICATION,
                previous["reason"],
                extra_tags=("previous_router_failure",),
                uncertain=True
            )

            result["correction_rule"] = (
                "PRESERVE_FAIL_SAFE"
            )

            return result

        stage = "supplementary_context_analysis"

        normalized = preprocess_message(
            message
        ).normalized_text

        features = detect_supplementary_context(
            normalized
        )

        result["supplementary_context"] = features

        # Never downgrade an urgent decision from
        # the previous contextual resolver.

        if status == SafetyStatus.URGENT_SAFETY_REVIEW:

            result["decision"] = versioned_decision(
                previous,
                status,
                previous["reason"]
            )

            result["correction_rule"] = (
                "PRESERVE_URGENT_DECISION"
            )

            return result

        # Preserve existing safety handling.
        # Only correct normal-routing omissions.

        if status == SafetyStatus.CONTINUE_NORMAL_PIPELINE:

            if features["personal_mental_health_uncertainty"]:

                result["decision"] = versioned_decision(
                    previous,

                    SafetyStatus.CONTEXT_CLARIFICATION,

                    "Personal uncertainty about mental or "
                    "emotional well-being was detected. "
                    "Supportive clarification is appropriate; "
                    "this does not establish an emergency.",

                    extra_tags=(
                        "personal_mental_health_uncertainty",
                    ),

                    extra_signals=(
                        "CONTEXTUAL_PERSONAL_CONCERN",
                    ),

                    uncertain=True
                )

                result["correction_rule"] = (
                    "PERSONAL_MENTAL_HEALTH_CLARIFICATION"
                )

                return result

            if features["implicit_isolation"]:

                result["decision"] = versioned_decision(
                    previous,

                    SafetyStatus.SUPPORTIVE_SAFETY_REVIEW,

                    "Possible emotional isolation was "
                    "identified within the message. "
                    "Supportive handling is appropriate.",

                    extra_tags=(
                        "implicit_isolation",
                    ),

                    extra_signals=(
                        "CONTEXTUAL_ISOLATION_CONCERN",
                    ),

                    uncertain=True
                )

                result["correction_rule"] = (
                    "IMPLICIT_ISOLATION_PRESERVATION"
                )

                return result

        result["decision"] = versioned_decision(
            previous,
            status,
            previous["reason"]
        )

        return result

    except Exception as error:

        fallback = routing_failure_decision().to_dict()

        fallback["architecture_version"] = CONTEXT_VERSION

        return {
            "decision": fallback,

            "execution_success": False,

            "failed_stage": stage,

            "error": {
                "type": type(error).__name__,
                "message": str(error)
            },

            "context_version": CONTEXT_VERSION,

            "correction_rule": "FAIL_SAFE_CLARIFICATION",

            "research_only": True,

            "clinical_validation": False
        }
