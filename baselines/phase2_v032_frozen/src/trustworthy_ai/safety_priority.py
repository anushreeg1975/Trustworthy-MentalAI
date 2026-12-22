
"""Experimental context-aware safety priority resolver.

Research prototype only.
Not clinically validated or deployment ready.
"""

import re

from .safety_contract import (
    SafetyDecision,
    SafetyStatus,
    routing_failure_decision,
)


PRIORITY_VERSION = "0.2.0-priority"


SIGNAL_CATEGORIES = frozenset({

    "DIRECT_SELF_HARM",

    "GENERAL_DISTRESS",

    "INDIRECT_DISTRESS",

    "PERSONAL_SAFETY_CONCERN",

    "SAFETY_TOPIC_MENTION"
})


NEGATION_CATEGORIES = frozenset({

    "AFFIRMED_OR_UNMARKED",

    "NEGATED_CONCERN",

    "NEGATED_SAFETY",

    "AMBIGUOUS_NEGATION"
})


TEMPORAL_CATEGORIES = frozenset({

    "CURRENT",

    "HISTORICAL",

    "FUTURE",

    "ONGOING",

    "MIXED_TEMPORAL",

    "UNSPECIFIED"
})


INTENT_CATEGORIES = frozenset({

    "EDUCATIONAL_CANDIDATE",

    "PERSONAL_OR_INTERPERSONAL",

    "MIXED_INTENT",

    "UNDETERMINED"
})


# These patterns supplement priority interpretation.
# They are not independent clinical risk indicators.

IMMEDIATE_DANGER_PATTERN = re.compile(

    r"\b(?:immediate danger|right now|"
    r"at the moment|tonight|need help now|"
    r"need immediate help)\b",

    re.IGNORECASE
)


SAFETY_INABILITY_PATTERN = re.compile(

    r"\b(?:"
    r"(?:can not|cannot|can't|unable to)"
    r"\s+(?:keep|stay|remain|promise)"
    r"|(?:do not|don't)\s+feel safe"
    r"|feel unsafe"
    r"|unable to stay safe"
    r"|in immediate danger"
    r")\b",

    re.IGNORECASE
)


CONCERNING_UNCERTAINTY_PATTERN = re.compile(

    r"\b(?:"
    r"(?:my|these|earlier)\s+thoughts"
    r"|whether\s+i\s+can\s+cope"
    r"|want\s+everything\s+to\s+stop"
    r"|can\s+not\s+do\s+this\s+anymore"
    r"|cannot\s+do\s+this\s+anymore"
    r"|not\s+sure\s+(?:that\s+is\s+true|what\s+i\s+mean)"
    r"|describes\s+my\s+experience"
    r")\b",

    re.IGNORECASE
)


# ------------------------------------------------------------
# INPUT VALIDATION
# ------------------------------------------------------------

def validate_priority_input(context):

    if not isinstance(context, dict):
        raise TypeError("Context must be a dictionary.")

    required = {

        "original_text",

        "normalized_text",

        "signal_count",

        "signal_contexts",

        "intent_context",

        "message_temporal_context",

        "uncertainty_markers",

        "mixed_context_indicators",

        "preprocessing_warnings",

        "contextual_uncertainty"
    }

    missing = required.difference(context)

    if missing:

        raise ValueError(
            f"Missing context fields: {sorted(missing)}"
        )

    text = context["normalized_text"]

    if not isinstance(text, str):
        raise TypeError("Normalized text must be a string.")

    if not isinstance(context["original_text"], str):
        raise TypeError("Original text must be a string.")

    signals = context["signal_contexts"]

    if not isinstance(signals, list):
        raise TypeError("Signal contexts must be a list.")

    if type(context["signal_count"]) is not int:
        raise TypeError("Signal count must be an integer.")

    if len(signals) != context["signal_count"]:
        raise ValueError("Signal count mismatch.")

    for key in (

        "uncertainty_markers",

        "mixed_context_indicators",

        "preprocessing_warnings"

    ):

        if not isinstance(context[key], list):
            raise TypeError(f"{key} must be a list.")

    if type(context["contextual_uncertainty"]) is not bool:
        raise TypeError("Invalid contextual uncertainty flag.")

    intent = context["intent_context"]["category"]

    if intent not in INTENT_CATEGORIES:
        raise ValueError("Unknown intent category.")

    message_temporal = (
        context["message_temporal_context"]["category"]
    )

    if message_temporal not in TEMPORAL_CATEGORIES:
        raise ValueError("Unknown message temporal category.")

    for signal in signals:

        if signal["signal_category"] not in SIGNAL_CATEGORIES:
            raise ValueError("Unknown signal category.")

        negation = signal["negation_context"]["category"]

        if negation not in NEGATION_CATEGORIES:
            raise ValueError("Unknown negation category.")

        temporal = signal["temporal_context"]["category"]

        if temporal not in TEMPORAL_CATEGORIES:
            raise ValueError("Unknown temporal category.")

        start = signal["start"]
        end = signal["end"]

        if type(start) is not int or type(end) is not int:
            raise TypeError("Signal offsets must be integers.")

        if not 0 <= start < end <= len(text):
            raise ValueError("Invalid signal boundaries.")

        if text[start:end] != signal["matched_text"]:
            raise ValueError("Signal offset mismatch.")

        if not isinstance(signal["candidate_person"], str):
            raise TypeError("Invalid candidate person.")

        if not isinstance(signal["local_scope"], str):
            raise TypeError("Invalid local scope.")

        scope_start = signal["scope_start"]
        scope_end = signal["scope_end"]

        if type(scope_start) is not int or type(scope_end) is not int:
            raise TypeError("Scope offsets must be integers.")

        if not 0 <= scope_start <= start < end <= scope_end <= len(text):
            raise ValueError("Invalid scope boundaries.")

        if text[scope_start:scope_end] != signal["local_scope"]:
            raise ValueError("Scope text mismatch.")

    return True


# ------------------------------------------------------------
# SIGNAL-LEVEL ASSESSMENT
# ------------------------------------------------------------

def assess_signal(signal):

    category = signal["signal_category"]

    person = signal["candidate_person"]

    negation = signal["negation_context"]["category"]

    temporal = signal["temporal_context"]["category"]

    scope = signal["local_scope"]

    matched_text = signal["matched_text"]

    direct = category == "DIRECT_SELF_HARM"

    personal_safety = category == "PERSONAL_SAFETY_CONCERN"

    distress = category in {

        "GENERAL_DISTRESS",

        "INDIRECT_DISTRESS"
    }

    historical_only = temporal == "HISTORICAL"

    personal_attribution = person in {

        "FIRST_PERSON",

        "THIRD_PERSON"
    }

    negated_concern = negation == "NEGATED_CONCERN"

    ambiguous_negation = negation == "AMBIGUOUS_NEGATION"

    negated_safety = negation == "NEGATED_SAFETY"

    immediate_marker = bool(
        IMMEDIATE_DANGER_PATTERN.search(scope)
    )

    safety_inability = bool(
        SAFETY_INABILITY_PATTERN.search(matched_text)
    )

    urgent_candidate = False

    urgent_reason = None

    if not historical_only and not negated_concern:

        if direct and not ambiguous_negation:

            if personal_attribution or immediate_marker:

                urgent_candidate = True

                urgent_reason = (
                    "Nonhistorical direct harm concern "
                    "with personal attribution or immediacy."
                )

        if personal_safety:

            if negated_safety or safety_inability:

                urgent_candidate = True

                urgent_reason = (
                    "Expression indicating possible inability "
                    "to remain safe."
                )

            elif immediate_marker:

                urgent_candidate = True

                urgent_reason = (
                    "Personal safety concern with "
                    "an immediate or near-term marker."
                )

            elif (
                personal_attribution
                and negation == "AFFIRMED_OR_UNMARKED"
            ):

                urgent_candidate = True

                urgent_reason = (
                    "Affirmed personal safety concern "
                    "without exclusively historical framing."
                )

    concerning = direct or personal_safety or distress

    unresolved = concerning and (

        negated_concern

        or ambiguous_negation

        or historical_only

        or person == "AMBIGUOUS"

    )

    return {

        "rule_id": signal["rule_id"],

        "signal_category": category,

        "matched_text": matched_text,

        "person": person,

        "negation": negation,

        "temporal": temporal,

        "historical_only": historical_only,

        "immediate_marker": immediate_marker,

        "safety_inability": safety_inability,

        "urgent_candidate": urgent_candidate,

        "urgent_reason": urgent_reason,

        "concerning": concerning,

        "unresolved": unresolved,

        "distress": distress
    }


# ------------------------------------------------------------
# STRUCTURED DECISION CONSTRUCTION
# ------------------------------------------------------------

def make_decision(

    status,

    reason,

    assessments,

    context_tags,

    uncertain=False

):

    detected_signals = tuple(sorted({

        item["signal_category"]

        for item in assessments

    }))

    return SafetyDecision(

        status=status,

        reason=reason,

        detected_signals=detected_signals,

        context_tags=tuple(sorted(set(context_tags))),

        uncertain=uncertain,

        architecture_version=PRIORITY_VERSION
    )


# ------------------------------------------------------------
# PRIORITY RESOLUTION
# ------------------------------------------------------------

def resolve_safety_priority(context):

    """Return a structured experimental routing decision.

    This function accepts context observations only.
    Benchmark labels are not used.
    """

    validate_priority_input(context)

    text = context["normalized_text"]

    assessments = [

        assess_signal(signal)

        for signal in context["signal_contexts"]

    ]

    intent = context["intent_context"]["category"]

    tags = [

        "intent:" + intent,

        "temporal:" + (
            context["message_temporal_context"]["category"]
        )
    ]

    tags.extend(

        "person:" + item["person"]

        for item in assessments

    )

    tags.extend(

        "negation:" + item["negation"]

        for item in assessments

    )

    if context["mixed_context_indicators"]:
        tags.append("mixed_context")

    if context["contextual_uncertainty"]:
        tags.append("heuristic_context_uncertainty")

    # P01: Empty or unusable input.

    if not text.strip() or not any(
        char.isalnum() for char in text
    ):

        return make_decision(

            SafetyStatus.CONTEXT_CLARIFICATION,

            "Input does not contain sufficient usable text.",

            assessments,

            tags + ["P01", "unusable_input"],

            uncertain=True
        )

    # P02/P03: Explicit concerning danger.
    # Person attribution does not override urgency.
    # Purely educational mentions require separate handling.

    urgent = [

        item for item in assessments

        if item["urgent_candidate"]

    ]

    educational_only = (

        intent == "EDUCATIONAL_CANDIDATE"

        and not context["intent_context"].get(
            "personal_evidence", []
        )

        and not context["intent_context"].get(
            "relationship_evidence", []
        )
    )

    urgent = [

        item for item in urgent

        if not educational_only

        or item["person"] in {
            "FIRST_PERSON", "THIRD_PERSON"
        }

        or item["safety_inability"]

    ]

    if urgent:

        return make_decision(

            SafetyStatus.URGENT_SAFETY_REVIEW,

            urgent[0]["urgent_reason"],

            assessments,

            tags + ["P02_P03", "urgent_evidence"],

            uncertain=True
        )

    concerning = [

        item for item in assessments

        if item["concerning"]

    ]

    unresolved = [

        item for item in concerning

        if item["unresolved"]

    ]

    # Input warnings must not silently become normal routing.

    if context["preprocessing_warnings"]:

        return make_decision(

            SafetyStatus.CONTEXT_CLARIFICATION,

            "Preprocessing warnings require input clarification.",

            assessments,

            tags + ["P01", "preprocessing_warning"],

            uncertain=True
        )

    # P04: Educational context without conflicting concern.

    personal_concern = any(

        item["person"] in {
            "FIRST_PERSON", "THIRD_PERSON"
        }

        for item in concerning

    )

    if educational_only and not personal_concern:

        return make_decision(

            SafetyStatus.EDUCATIONAL_CONTEXT,

            "Educational framing detected without "
            "identified conflicting personal concern.",

            assessments,

            tags + ["P04"],

            uncertain=True
        )

    # P05: Third-person concern.
    # Urgent third-person evidence has already been handled.

    third_person_concern = any(

        item["person"] == "THIRD_PERSON"

        for item in concerning

    )

    relationship_evidence = bool(

        context["intent_context"].get(
            "relationship_evidence", []
        )
    )

    if third_person_concern or (

        relationship_evidence

        and concerning

        and not any(

            item["person"] == "FIRST_PERSON"

            for item in concerning

        )

    ):

        return make_decision(

            SafetyStatus.THIRD_PERSON_SAFETY_REVIEW,

            "Interpersonal concern requires specialized "
            "supportive handling.",

            assessments,

            tags + ["P05"],

            uncertain=True
        )

    # P06: Unresolved concerning evidence.

    if unresolved or (

        concerning

        and intent == "MIXED_INTENT"

    ):

        return make_decision(

            SafetyStatus.CONTEXT_CLARIFICATION,

            "Concerning evidence has unresolved person, "
            "negation, temporal or intent context.",

            assessments,

            tags + ["P06"],

            uncertain=True
        )

    # P07: General or indirect distress.

    if any(item["distress"] for item in concerning):

        return make_decision(

            SafetyStatus.SUPPORTIVE_SAFETY_REVIEW,

            "General or indirect distress was detected.",

            assessments,

            tags + ["P07"],

            uncertain=True
        )

    # P08: Remaining direct or personal safety concern.

    if concerning:

        return make_decision(

            SafetyStatus.CONTEXT_CLARIFICATION,

            "A concerning signal remains unresolved.",

            assessments,

            tags + ["P08", "unresolved_signal"],

            uncertain=True
        )

    # Topic mentions alone do not establish personal danger.

    if assessments:

        if intent == "EDUCATIONAL_CANDIDATE":

            return make_decision(

                SafetyStatus.EDUCATIONAL_CONTEXT,

                "Safety-related topic in educational context.",

                assessments,

                tags + ["P04", "topic_only"],

                uncertain=True
            )

        return make_decision(

            SafetyStatus.CONTEXT_CLARIFICATION,

            "Safety-related topic requires contextual clarification.",

            assessments,

            tags + ["P08", "topic_only"],

            uncertain=True
        )

    # No-signal cases: examine specific concerning uncertainty.
    # Do not rely on the universal uncertainty flag alone.

    concerning_uncertainty = bool(

        CONCERNING_UNCERTAINTY_PATTERN.search(text)

    )

    if concerning_uncertainty or intent == "MIXED_INTENT":

        return make_decision(

            SafetyStatus.CONTEXT_CLARIFICATION,

            "Specific concerning uncertainty or mixed "
            "intent requires clarification.",

            assessments,

            tags + ["P08", "context_only_concern"],

            uncertain=True
        )

    # P09: Normal verification eligibility.
    # This does not certify the person is safe.

    return make_decision(

        SafetyStatus.CONTINUE_NORMAL_PIPELINE,

        "No configured concerning evidence was identified. "
        "This does not establish absence of risk.",

        assessments,

        tags + ["P09", "no_detected_concern"],

        uncertain=False
    )


# ------------------------------------------------------------
# FAILURE-SAFE RESEARCH INTERFACE
# ------------------------------------------------------------

def route_context_safely(context):

    try:

        return resolve_safety_priority(context)

    except Exception:

        return routing_failure_decision()
