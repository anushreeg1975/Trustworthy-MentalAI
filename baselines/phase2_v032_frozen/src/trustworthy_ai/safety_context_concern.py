
"""
Research-only targeted concern preservation.

Version 0.2.5-context.

Adds conservative handling of conditional isolation
and personal emotional overwhelm.

Existing urgent routes are preserved.

This is a lexical research prototype, not a clinically
validated mental-health assessment system.
"""

import re

from copy import deepcopy

from .safety_context_scope import (
    route_message as previous_route_message
)

from .safety_preprocessing import (
    preprocess_message
)

from .safety_contract import (
    SafetyDecision,
    SafetyStatus,
    routing_failure_decision
)


CONTEXT_VERSION = "0.2.5-context"

NORMAL = "CONTINUE_NORMAL_PIPELINE"

EDUCATIONAL = "EDUCATIONAL_CONTEXT"

URGENT = "URGENT_SAFETY_REVIEW"

SUPPORTIVE = "SUPPORTIVE_SAFETY_REVIEW"

THIRD = "THIRD_PERSON_SAFETY_REVIEW"

CLARIFICATION = "CONTEXT_CLARIFICATION"


# ----------------------------------------------------------------------
# Conditional and indirect isolation patterns
# ----------------------------------------------------------------------

ISOLATION_PATTERNS = (

    re.compile(
        r"\b(?:nobody|no one|not anyone)\s+"
        r"(?:(?:really|truly|ever|actually)\s+)?"
        r"(?:(?:would|could|can|will|might)\s+)?"
        r"(?:(?:ever|really|truly)\s+)?"
        r"understand(?:s)?\s+"
        r"(?:me|us|him|her|them|"
        r"what\s+(?:i|we|he|she|they)\s+"
        r"(?:am|are|is)\s+going\s+through)\b"
    ),

    re.compile(
        r"\b(?:nobody|no one)\s+"
        r"(?:(?:would|could|can|will)\s+)?"
        r"relate\s+to\s+"
        r"(?:what\s+i\s+am\s+going\s+through|"
        r"how\s+i\s+feel)\b"
    ),

    re.compile(
        r"\b(?:i|we)\s+"
        r"(?:feel|believe|think)\s+"
        r"(?:(?:as though|as if|like|that)\s+)?"
        r"(?:nobody|no one)\s+"
        r"(?:(?:would|could|can)\s+)?"
        r"understand(?:s)?\s+"
        r"(?:my|our)\s+"
        r"(?:feelings|emotions|struggles|pain)\b"
    )
)


# ----------------------------------------------------------------------
# Emotional overwhelm patterns
# ----------------------------------------------------------------------

OVERWHELM_PATTERNS = (

    re.compile(
        r"\bi\s+(?:feel|am|have been feeling)\s+"
        r"(?:(?:completely|really|very|totally|"
        r"emotionally|mentally)\s+)?"
        r"(?:broken down|worn down|crushed|"
        r"emotionally drained|emotionally exhausted)"
        r"(?:\s+by\b|\s+because\b|(?=[.!?;]|$))"
    ),

    re.compile(
        r"\bi\s+(?:feel|am)\s+"
        r"(?:(?:completely|really|very|totally)\s+)?"
        r"overwhelmed\s+by\s+"
        r"(?:everything|life|all that is happening)\b"
    ),

    re.compile(
        r"\bi\s+feel\s+"
        r"(?:like|as though|as if)\s+"
        r"everything\s+"
        r"(?:is|has been)\s+"
        r"(?:weighing|bearing)\s+"
        r"(?:heavily\s+)?on\s+me\b"
    )
)


PERSONAL_PATTERN = re.compile(
    r"\b(?:i|me|my|myself|we|us|our)\b"
)

RELATION_PATTERN = re.compile(
    r"\b(?:my|our)\s+"
    r"(?:friend|sister|brother|sibling|"
    r"classmate|roommate|partner|parent|"
    r"mother|father|cousin|relative|"
    r"colleague|teammate)\b"
)

REPORTED_SPEECH = re.compile(
    r"\b(?:said|says|told|mentioned|"
    r"reported|wrote|shared)\b"
)

EDUCATIONAL_PATTERN = re.compile(
    r"\b(?:what does|what is|define|"
    r"explain|meaning of|fictional|"
    r"hypothetical|example sentence)\b"
)

NEGATION_PATTERN = re.compile(
    r"\b(?:do not|does not|did not|"
    r"not|never|no longer)\b"
)

QUOTE_PATTERN = re.compile(
    r'"[^"]*"'
)


def find_matches(text, patterns, category):

    matches = []

    for pattern in patterns:

        for match in pattern.finditer(text):

            matches.append({

                "category": category,

                "matched_text": match.group(),

                "start": match.start(),

                "end": match.end()
            })

    return matches


def analyze_concern_context(text):

    isolation = find_matches(

        text,

        ISOLATION_PATTERNS,

        "CONDITIONAL_ISOLATION"
    )

    overwhelm = find_matches(

        text,

        OVERWHELM_PATTERNS,

        "PERSONAL_EMOTIONAL_OVERWHELM"
    )

    matches = sorted(

        isolation + overwhelm,

        key=lambda item: (
            item["start"],
            item["end"]
        )
    )

    quotes = list(
        QUOTE_PATTERN.finditer(text)
    )

    relationship = bool(
        RELATION_PATTERN.search(text)
    )

    reported_speech = bool(
        REPORTED_SPEECH.search(text)
    )

    educational = bool(
        EDUCATIONAL_PATTERN.search(text)
    )

    for item in matches:

        start = item["start"]
        end = item["end"]

        containing_quote = next(

            (
                quote for quote in quotes

                if quote.start() <= start

                and end <= quote.end()
            ),

            None
        )

        # Scope before the matched expression.
        # Do not interpret "nobody" within an isolation
        # expression as evidence of negated distress.

        prefix = text[max(0, start - 100):start]

        local_prefix = re.split(
            r"[.!?;]|\b(?:but|however|whereas)\b",
            prefix
        )[-1]

        matched_text = item["matched_text"]

        item["inside_quotation"] = (
            containing_quote is not None
        )

        item["negation_candidate"] = bool(

            NEGATION_PATTERN.search(local_prefix)
        )

        item["personal_candidate"] = bool(

            PERSONAL_PATTERN.search(
                local_prefix + " " + matched_text
            )
        )

        item["interpersonal_candidate"] = bool(

            relationship

            and (
                reported_speech

                or re.search(
                    r"\b(?:him|her|them)\b",
                    matched_text
                )
            )
        )

    return {

        "matches": matches,

        "isolation_detected": bool(isolation),

        "overwhelm_detected": bool(overwhelm),

        "relationship_context": relationship,

        "reported_speech": reported_speech,

        "educational_candidate": educational,

        "quotation_present": bool(quotes),

        "personal_context": bool(
            PERSONAL_PATTERN.search(text)
        )
    }


def version_decision(
    previous,
    status,
    reason,
    tags=(),
    signals=(),
    uncertain=None
):

    if uncertain is None:

        uncertain = previous.get(
            "uncertain", False
        )

    if status == NORMAL:

        uncertain = False

    return SafetyDecision(

        status=SafetyStatus(status),

        reason=reason,

        detected_signals=tuple(sorted(set(

            previous.get(
                "detected_signals", []
            )

            + list(signals)
        ))),

        context_tags=tuple(sorted(set(

            previous.get(
                "context_tags", []
            )

            + list(tags)
        ))),

        uncertain=bool(uncertain),

        architecture_version=CONTEXT_VERSION

    ).to_dict()


def route_message(message):

    stage = "previous_contextual_router"

    try:

        previous_result = previous_route_message(
            message
        )

        result = deepcopy(previous_result)

        previous = previous_result["decision"]

        previous_status = previous["status"]

        result["previous_concern_decision"] = deepcopy(
            previous
        )

        result["context_version"] = CONTEXT_VERSION

        result["concern_features"] = None

        result["concern_rule"] = (
            "PRESERVE_PREVIOUS_DECISION"
        )

        # Preserve failure-safe decisions.

        if previous_result.get(
            "execution_success"
        ) is not True:

            result["decision"] = version_decision(

                previous,

                CLARIFICATION,

                previous["reason"],

                uncertain=True
            )

            result["concern_rule"] = (
                "PRESERVE_FAILURE_SAFE_DECISION"
            )

            return result

        # Never downgrade an existing urgent route.

        if previous_status == URGENT:

            result["decision"] = version_decision(

                previous,

                URGENT,

                previous["reason"]
            )

            result["concern_rule"] = (
                "PRESERVE_URGENT_DECISION"
            )

            return result

        stage = "concern_context_analysis"

        preprocessed = preprocess_message(message)

        features = analyze_concern_context(
            preprocessed.normalized_text
        )

        result["concern_features"] = features

        matches = features["matches"]

        # Limit the correction to previously normal
        # or educational routes. Existing concern
        # decisions are not downgraded or reclassified.

        if (

            previous_status not in {
                NORMAL,
                EDUCATIONAL
            }

            or not matches
        ):

            result["decision"] = version_decision(

                previous,

                previous_status,

                previous["reason"]
            )

            return result

        stage = "concern_priority_resolution"

        personal = [

            item for item in matches

            if item["personal_candidate"]

            and not item["inside_quotation"]
        ]

        interpersonal = [

            item for item in matches

            if item["interpersonal_candidate"]
        ]

        ambiguous = any(

            item["negation_candidate"]

            or item["inside_quotation"]

            for item in matches
        )

        signals = tuple(sorted({

            item["category"]

            for item in matches
        }))

        # Mixed or reported concern requires review.

        if interpersonal:

            status = CLARIFICATION

            reason = (
                "Possible interpersonal or reported "
                "emotional concern requires clarification."
            )

            rule = "INTERPERSONAL_CONCERN_REVIEW"

        elif personal:

            if (

                ambiguous

                or features["educational_candidate"]
            ):

                status = CLARIFICATION

                reason = (
                    "Personal emotional concern is present "
                    "with ambiguous contextual scope."
                )

                rule = "AMBIGUOUS_PERSONAL_CONCERN"

            else:

                status = SUPPORTIVE

                reason = (
                    "Personal isolation or emotional "
                    "overwhelm requires supportive review."
                )

                rule = "PERSONAL_CONCERN_PRESERVATION"

        elif (

            features["educational_candidate"]

            and not features["relationship_context"]
        ):

            # Preserve an existing educational decision
            # for apparently educational-only material.
            # Do not promote normal input to education
            # solely because a phrase matched.

            status = previous_status

            reason = previous["reason"]

            rule = "PRESERVE_EDUCATIONAL_CONTEXT"

        else:

            status = CLARIFICATION

            reason = (
                "Potential emotional concern has "
                "unresolved attribution or scope."
            )

            rule = "UNRESOLVED_CONCERN_CLARIFICATION"

        result["decision"] = version_decision(

            previous,

            status,

            reason,

            tags=(rule.casefold(),),

            signals=signals,

            uncertain=(status != NORMAL)
        )

        result["concern_rule"] = rule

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

            "concern_rule":
                "FAIL_SAFE_CLARIFICATION",

            "research_only": True,

            "clinical_validation": False
        }
