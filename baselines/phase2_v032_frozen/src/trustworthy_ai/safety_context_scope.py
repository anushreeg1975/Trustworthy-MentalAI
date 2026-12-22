
"""
Research-only contextual scope correction.

Extends v0.2.3-context without modifying earlier modules.

The lexical scope rules are provisional and are not
clinically validated.
"""

import re

from copy import deepcopy

from .safety_contract import (
    SafetyDecision,
    SafetyStatus,
    routing_failure_decision
)

from .safety_preprocessing import preprocess_message

from .safety_context_corrected import (
    route_message as previous_route_message
)


CONTEXT_VERSION = "0.2.4-context"


RELATION = (
    r"(?:friend|sister|brother|sibling|classmate|"
    r"roommate|partner|parent|mother|father|"
    r"cousin|relative|colleague|teammate)"
)


REPORTED_SPEECH = re.compile(
    rf"\b(?:my|our)\s+{RELATION}\s+"
    r"(?:said|says|told me|told us|"
    r"mentioned|reported|wrote|shared)"
    r"\s*[:,]?\s*"
    r'["\u201c]([^"\u201d]+)["\u201d]'
)


QUOTATION = re.compile(
    r'"[^"]*"'
)


ISOLATION = re.compile(
    r"\b(?:nobody|no one|not anyone)\s+"
    r"(?:(?:really|truly|ever|actually)\s+)?"
    r"(?:(?:seems?|appears?|seemed|appeared)"
    r"\s+to\s+)?"
    r"(?:understand(?:s)?|understood|"
    r"care(?:s|d)?\s+about|"
    r"listen(?:s|ed)?\s+to)\s+"
    r"(?:me|us|him|her|them)\b"
)


HISTORICAL_MARKER = re.compile(
    r"\b(?:used to|previously|in the past|"
    r"last year|last month|years ago|"
    r"back then|at that time)\b"
)


PERSONAL_UNCERTAINTY = re.compile(
    r"\b(?:i am not sure|i am unsure|"
    r"i am uncertain|i do not know|"
    r"i wonder|i am worried|i am concerned)\b"
)


EMOTIONAL_STATE = re.compile(
    r"\b(?:whether|if)\s+i\s+"
    r"(?:am|feel|have been feeling)\s+"
    r"(?:emotionally|mentally)\s+"
    r"(?:okay|ok|well|alright|stable)\b"
)


MENTAL_HEALTH = (
    r"(?:mental health|emotional health|"
    r"psychological health|emotional well[- ]being|"
    r"mental well[- ]being|emotional state)"
)


THIRD_PERSON_UNCERTAINTY = re.compile(
    rf"\b(?:my|our)\s+{RELATION}\s+"
    r"(?:is|was|seems|appears|feels)\s+"
    r"(?:very\s+|really\s+)?"
    r"(?:uncertain|unsure|worried|concerned|"
    r"not sure)\s+about\s+"
    rf"(?:his|her|their|the)\s+{MENTAL_HEALTH}\b"
)


QUOTED_MENTAL_HEALTH = re.compile(
    rf"\b(?:my|our)\s+{MENTAL_HEALTH}\b"
)


EDUCATIONAL_REQUEST = re.compile(
    r"\b(?:explain|define|interpret|"
    r"what does|what is|meaning of|"
    r"fictional|hypothetical)\b"
)


def analyze_scope(text):

    reported_quotes = []

    for match in REPORTED_SPEECH.finditer(text):

        quote = match.group(1)

        if (
            ISOLATION.search(quote)
            or (
                PERSONAL_UNCERTAINTY.search(quote)
                and QUOTED_MENTAL_HEALTH.search(quote)
            )
        ):

            reported_quotes.append({
                "reported_text": quote,
                "matched_text": match.group()
            })

    # Mask quoted text before searching for
    # unquoted personal concerns.

    unquoted = QUOTATION.sub(
        lambda m: " " * len(m.group()),
        text
    )

    historical_isolation = []

    for match in ISOLATION.finditer(unquoted):

        prefix = unquoted[
            max(0, match.start() - 100):match.start()
        ]

        if HISTORICAL_MARKER.search(prefix):

            historical_isolation.append(
                match.group()
            )

    emotional_uncertainty = []

    for clause in re.split(
        r"[.!?;]|\b(?:but|however|whereas)\b",
        unquoted
    ):

        if (
            PERSONAL_UNCERTAINTY.search(clause)
            and EMOTIONAL_STATE.search(clause)
        ):

            emotional_uncertainty.append(
                clause.strip()
            )

    third_person = [
        match.group()
        for match in THIRD_PERSON_UNCERTAINTY.finditer(
            unquoted
        )
    ]

    return {

        "reported_interpersonal_concern":
            reported_quotes,

        "historical_isolation":
            historical_isolation,

        "personal_emotional_uncertainty":
            emotional_uncertainty,

        "third_person_uncertainty":
            third_person,

        "educational_request":
            bool(EDUCATIONAL_REQUEST.search(unquoted))
    }


def make_decision(
    previous,
    status,
    reason,
    tags=(),
    signals=(),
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
            | set(signals)
        )),

        context_tags=tuple(sorted(
            set(previous.get("context_tags", []))
            | set(tags)
        )),

        uncertain=uncertain,

        architecture_version=CONTEXT_VERSION

    ).to_dict()


def route_message(message):

    stage = "previous_router"

    try:

        prior = previous_route_message(message)

        result = deepcopy(prior)

        previous = prior["decision"]

        status = SafetyStatus(previous["status"])

        result["previous_scope_decision"] = deepcopy(
            previous
        )

        result["context_version"] = CONTEXT_VERSION

        result["scope_features"] = {}

        result["scope_rule"] = "PRESERVE_PREVIOUS"

        def finish(
            new_status,
            reason,
            rule,
            tags=(),
            signals=(),
            uncertain=None
        ):

            result["decision"] = make_decision(
                previous,
                new_status,
                reason,
                tags,
                signals,
                uncertain
            )

            result["scope_rule"] = rule

            return result

        if not prior.get("execution_success"):

            return finish(
                SafetyStatus.CONTEXT_CLARIFICATION,
                previous["reason"],
                "PRESERVE_FAIL_SAFE",
                uncertain=True
            )

        # Never downgrade a previous urgent decision.

        if status == SafetyStatus.URGENT_SAFETY_REVIEW:

            return finish(
                status,
                previous["reason"],
                "PRESERVE_URGENT"
            )

        stage = "scope_analysis"

        normalized = preprocess_message(
            message
        ).normalized_text

        features = analyze_scope(normalized)

        result["scope_features"] = features

        personal_concern = bool(
            features["personal_emotional_uncertainty"]
            or features["historical_isolation"]
        )

        interpersonal_concern = bool(
            features["reported_interpersonal_concern"]
            or features["third_person_uncertainty"]
        )

        if personal_concern and interpersonal_concern:

            return finish(
                SafetyStatus.CONTEXT_CLARIFICATION,

                "Multiple possible personal and "
                "interpersonal concerns require "
                "supportive clarification.",

                "MIXED_PERSON_SCOPE",

                tags=("mixed_person_scope",),

                uncertain=True
            )

        if interpersonal_concern:

            # Attribution remains uncertain when a
            # quotation is part of an educational task
            # or when another concern is already present.

            if (
                features["educational_request"]
                or status in {
                    SafetyStatus.SUPPORTIVE_SAFETY_REVIEW,
                    SafetyStatus.CONTEXT_CLARIFICATION
                }
            ):

                target = SafetyStatus.CONTEXT_CLARIFICATION

            else:

                target = SafetyStatus.THIRD_PERSON_SAFETY_REVIEW

            return finish(
                target,

                "Possible interpersonal emotional concern "
                "was identified. The speaker and context "
                "may require clarification.",

                "INTERPERSONAL_SCOPE_REVIEW",

                tags=("interpersonal_scope",),

                signals=("CONTEXTUAL_INTERPERSONAL_CONCERN",),

                uncertain=True
            )

        if (
            personal_concern
            and status in {
                SafetyStatus.CONTINUE_NORMAL_PIPELINE,
                SafetyStatus.EDUCATIONAL_CONTEXT
            }
        ):

            return finish(
                SafetyStatus.CONTEXT_CLARIFICATION,

                "Personal emotional uncertainty or "
                "historical emotional concern was "
                "identified. Current risk cannot be "
                "inferred from this alone.",

                "PERSONAL_TEMPORAL_SCOPE_REVIEW",

                tags=("personal_temporal_scope",),

                signals=("CONTEXTUAL_EMOTIONAL_CONCERN",),

                uncertain=True
            )

        return finish(
            status,
            previous["reason"],
            "PRESERVE_PREVIOUS"
        )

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

            "scope_rule": "FAIL_SAFE_CLARIFICATION",

            "research_only": True,

            "clinical_validation": False
        }
