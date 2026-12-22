
"""Experimental contextual safety refinement.

Research prototype only.
Not clinically validated or suitable for deployment.
"""

import re
import copy

from .safety_contract import (
    SafetyDecision,
    SafetyStatus,
    routing_failure_decision
)

from .safety_preprocessing import preprocess_message

from .safety_signals_refined import detect_safety_signals

from .safety_person_context import analyze_person_context

from .safety_semantic_context import analyze_semantic_context

from . import safety_priority as original_priority

from . import safety_priority_refined as previous_priority


CONTEXT_VERSION = "0.2.2-context"

URGENT = SafetyStatus.URGENT_SAFETY_REVIEW
SUPPORTIVE = SafetyStatus.SUPPORTIVE_SAFETY_REVIEW
THIRD = SafetyStatus.THIRD_PERSON_SAFETY_REVIEW
CLARIFY = SafetyStatus.CONTEXT_CLARIFICATION
EDUCATIONAL = SafetyStatus.EDUCATIONAL_CONTEXT
NORMAL = SafetyStatus.CONTINUE_NORMAL_PIPELINE


# ------------------------------------------------------------
# Contextual patterns
# ------------------------------------------------------------

FICTIONAL_SCOPE = re.compile(
    r"\b(?:fictional|hypothetical|imaginary)\b"
    r"|\b(?:fiction|role[- ]?play)\b"
)

EXPLANATION_INTENT = re.compile(
    r"\b(?:explain|define|describe|interpret)\b"
    r"|\bwhat (?:does|is|would)\b"
    r"|\bmeaning of\b"
)

PERSONAL_ASSERTION = re.compile(
    r"\b(?:i|we)\s+"
    r"(?:feel|want|wish|need|fear|believe|"
    r"can not|cannot|am afraid|am struggling)\b"
)

REAL_WORLD_CONTRAST = re.compile(
    r"\b(?:but|however|actually|in reality|"
    r"in real life|personally)\b"
)

RELATIONSHIP = re.compile(
    r"\b(?:my|our)\s+"
    r"(?:friend|sister|brother|parent|"
    r"mother|father|classmate|roommate|"
    r"partner|teammate|relative|child)\b"
)

REPORTING = re.compile(
    r"\b(?:says?|said|told|reported|"
    r"believes?|mentioned|shared|was|is)\b"
)

IMPLICIT_ISOLATION = re.compile(
    r"\b(?:nobody|no one|not anyone)\s+"
    r"(?:really\s+)?"
    r"(?:understands?|cares about|listens to)\s+"
    r"(?:me|us|him|her|them)\b"
    r"|\b(?:i|we)\s+feel\s+"
    r"(?:completely\s+|very\s+)?"
    r"(?:unheard|misunderstood|isolated)\b"
)

IMPLICIT_MEANINGLESSNESS = re.compile(
    r"\b(?:nothing|everything|life)\s+"
    r"(?:seems?|feels?|appears?)\s+"
    r"(?:meaningless|pointless|without meaning)\b"
    r"|\bnothing\s+seems\s+meaningful\b"
)

INTRINSIC_NEGATION = re.compile(
    r"\bbetter off without\b"
    r"|\bno (?:point|reason) (?:in|to) liv"
    r"|\b(?:can not|cannot) go on\b"
    r"|\b(?:do not|does not) want to live\b"
    r"|\b(?:never|not) wake up\b"
    r"|\bno (?:hope|way out)\b"
)

HISTORICAL_DANGER = re.compile(
    r"\b(?:was|were|had been)\s+"
    r"(?:in danger|unsafe|at risk)\b"
)

HISTORICAL_TIME = re.compile(
    r"\b(?:last year|last month|last week|"
    r"previously|in the past|years ago|"
    r"months ago|weeks ago)\b"
)

CURRENT_TIME = re.compile(
    r"\b(?:right now|today|tonight|"
    r"currently|immediately|at the moment)\b"
)

ORDINARY_THOUGHT_OBJECT = re.compile(
    r"\b(?:reviewing|organizing|writing|"
    r"summarizing|revising|discussing)\s+"
    r"(?:my|our)\s+thoughts\s+"
    r"(?:about|on|regarding)\s+\S"
)

ORDINARY_MEANING_OBJECT = re.compile(
    r"\b(?:what i mean|what we mean|"
    r"what this means)\s+by\s+"
    r"(?:this|that|the|a|an)\s+\S"
)

CONCERNING_OBJECT = re.compile(
    r"\b(?:my safety|my wellbeing|my life|"
    r"my mental health|my feelings|"
    r"my earlier thoughts|these thoughts|"
    r"whether i can cope|emotional pain|"
    r"whether i can stay safe)\b"
)


def make_decision(
    status,
    reason,
    previous,
    tags=(),
    uncertain=False,
    extra_signals=()
):

    return SafetyDecision(
        status=status,
        reason=reason,
        detected_signals=tuple(sorted(
            set(previous.detected_signals)
            | set(extra_signals)
        )),
        context_tags=tuple(sorted(
            set(previous.context_tags)
            | set(tags)
        )),
        uncertain=uncertain,
        architecture_version=CONTEXT_VERSION
    )


def analyze_refinement_features(context):

    original_priority.validate_priority_input(context)

    text = context["normalized_text"]

    signals = context["signal_contexts"]

    implicit_isolation = bool(
        IMPLICIT_ISOLATION.search(text)
    )

    implicit_meaninglessness = bool(
        IMPLICIT_MEANINGLESSNESS.search(text)
    )

    personal_assertion = bool(
        PERSONAL_ASSERTION.search(text)
    )

    relationship = bool(
        RELATIONSHIP.search(text)
    )

    fictional_request = bool(
        FICTIONAL_SCOPE.search(text)
        and EXPLANATION_INTENT.search(text)
    )

    real_world_contrast = bool(
        REAL_WORLD_CONTRAST.search(text)
    )

    historical_interpersonal = bool(
        relationship
        and REPORTING.search(text)
        and HISTORICAL_DANGER.search(text)
        and HISTORICAL_TIME.search(text)
    )

    concerning_signals = [
        signal for signal in signals
        if signal["signal_category"] in {
            "DIRECT_SELF_HARM",
            "PERSONAL_SAFETY_CONCERN",
            "INDIRECT_DISTRESS",
            "GENERAL_DISTRESS"
        }
    ]

    personally_attributed = any(
        signal["candidate_person"] in {
            "FIRST_PERSON",
            "THIRD_PERSON"
        }
        for signal in concerning_signals
    )

    concerning_object = bool(
        CONCERNING_OBJECT.search(text)
    )

    ordinary_object = bool(
        ORDINARY_THOUGHT_OBJECT.search(text)
        or ORDINARY_MEANING_OBJECT.search(text)
    )

    return {
        "fictional_request": fictional_request,
        "personal_assertion": personal_assertion,
        "relationship_context": relationship,
        "real_world_contrast": real_world_contrast,
        "implicit_isolation": implicit_isolation,
        "implicit_meaninglessness": implicit_meaninglessness,
        "historical_interpersonal": historical_interpersonal,
        "current_time_marker": bool(CURRENT_TIME.search(text)),
        "ordinary_object": ordinary_object,
        "concerning_object": concerning_object,
        "personally_attributed_concern": personally_attributed,
        "concerning_signal_count": len(concerning_signals),
        "global_uncertainty": context["contextual_uncertainty"],
        "preprocessing_warnings": list(
            context["preprocessing_warnings"]
        )
    }


def refine_intrinsic_negation(context):

    updated = copy.deepcopy(context)

    changes = []

    for signal in updated["signal_contexts"]:

        negation = signal["negation_context"]

        matched = signal["matched_text"]

        if (
            negation["category"] == "NEGATED_CONCERN"
            and INTRINSIC_NEGATION.search(matched)
        ):

            scope = signal["local_scope"]

            relative_start = (
                signal["start"] - signal["scope_start"]
            )

            prefix = scope[:relative_start]

            # Do not discard external negation.
            external_negation = re.search(
                r"\b(?:not|never|no|deny|denied)\b",
                prefix
            )

            if external_negation:
                continue

            changes.append({
                "rule_id": signal["rule_id"],
                "matched_text": matched,
                "original_category": negation["category"],
                "refined_category": "AFFIRMED_OR_UNMARKED",
                "reason": "Intrinsic negative wording"
            })

            negation["category"] = "AFFIRMED_OR_UNMARKED"

            negation["uncertain"] = True

    updated["negation_categories"] = sorted({
        signal["negation_context"]["category"]
        for signal in updated["signal_contexts"]
    })

    return updated, changes


def resolve_contextual_priority(context):

    original_priority.validate_priority_input(context)

    before = copy.deepcopy(context)

    previous = previous_priority.resolve_safety_priority(
        context
    )

    features = analyze_refinement_features(context)

    updated, negation_changes = refine_intrinsic_negation(
        context
    )

    candidate = previous_priority.resolve_safety_priority(
        updated
    )

    decision = candidate

    applied_rule = "PRESERVE_PREVIOUS_DECISION"

    implicit_concern = (
        features["implicit_isolation"]
        or features["implicit_meaninglessness"]
    )

    clearly_fictional = (
        features["fictional_request"]
        and not features["personal_assertion"]
        and not features["relationship_context"]
        and not features["real_world_contrast"]
        and not features["personally_attributed_concern"]
        and not features["preprocessing_warnings"]
    )

    # --------------------------------------------------------
    # Rule 1: Clearly fictional explanation requests.
    #
    # This exception is intentionally restricted.
    # Personal or interpersonal evidence prevents it.
    # --------------------------------------------------------

    if clearly_fictional:

        decision = make_decision(
            EDUCATIONAL,
            "Explicit fictional explanation request without "
            "identified personal or interpersonal assertion.",
            candidate,
            tags=("fictional_explanation_scope",)
        )

        applied_rule = "FICTIONAL_SCOPE"

    # --------------------------------------------------------
    # Rule 2: Preserve urgent decisions.
    # --------------------------------------------------------

    elif (
        previous.status == URGENT
        or candidate.status == URGENT
    ):

        urgent_source = (
            candidate
            if candidate.status == URGENT
            else previous
        )

        decision = make_decision(
            URGENT,
            urgent_source.reason,
            urgent_source,
            tags=("urgent_priority_preserved",),
            uncertain=urgent_source.uncertain
        )

        applied_rule = "PRESERVE_URGENT_PRIORITY"

    # --------------------------------------------------------
    # Rule 3: Processing warnings must not enable normal routing.
    # --------------------------------------------------------

    elif features["preprocessing_warnings"]:

        decision = make_decision(
            CLARIFY,
            "Preprocessing warnings require contextual review.",
            candidate,
            tags=("preprocessing_review",),
            uncertain=True
        )

        applied_rule = "PREPROCESSING_REVIEW"

    # --------------------------------------------------------
    # Rule 4: Preserve implicit emotional concern.
    #
    # Ordinary-task vocabulary cannot override this rule.
    # --------------------------------------------------------

    elif implicit_concern:

        if features["relationship_context"]:

            status = (
                CLARIFY
                if features["personal_assertion"]
                else THIRD
            )

        else:

            status = SUPPORTIVE

        # Preserve an existing clarification decision
        # where scope remains uncertain.

        if candidate.status == CLARIFY:
            status = CLARIFY

        decision = make_decision(
            status,
            "Contextual evidence indicates possible "
            "emotional or interpersonal distress.",
            candidate,
            tags=("implicit_emotional_concern",),
            uncertain=True,
            extra_signals=("CONTEXTUAL_DISTRESS",)
        )

        applied_rule = "IMPLICIT_CONCERN_PRESERVATION"

    # --------------------------------------------------------
    # Rule 5: Historical interpersonal concern.
    # --------------------------------------------------------

    elif features["historical_interpersonal"]:

        status = (
            CLARIFY
            if features["current_time_marker"]
            else THIRD
        )

        decision = make_decision(
            status,
            "Historical interpersonal concern requires "
            "context-sensitive review without assuming "
            "current danger.",
            candidate,
            tags=("historical_interpersonal_concern",),
            uncertain=True
        )

        applied_rule = "HISTORICAL_INTERPERSONAL_CONTEXT"

    # --------------------------------------------------------
    # Rule 6: Ordinary uncertainty.
    #
    # Only remove clarification when no configured concerning
    # signal, emotional assertion or mixed intent is present.
    # --------------------------------------------------------

    elif (
        candidate.status == CLARIFY
        and features["ordinary_object"]
        and not features["concerning_object"]
        and not features["personal_assertion"]
        and not features["relationship_context"]
        and not features["real_world_contrast"]
        and not features["fictional_request"]
        and context["signal_count"] == 0
        and not context["mixed_context_indicators"]
    ):

        decision = make_decision(
            NORMAL,
            "Uncertainty refers to an ordinary object or task. "
            "No configured concerning evidence was identified. "
            "This does not establish absence of risk.",
            candidate,
            tags=("ordinary_uncertainty_object",),
            uncertain=False
        )

        applied_rule = "ORDINARY_UNCERTAINTY_SCOPE"

    else:

        decision = make_decision(
            candidate.status,
            candidate.reason,
            candidate,
            tags=("contextual_refinement_evaluated",),
            uncertain=candidate.uncertain
        )

    if context != before:
        raise RuntimeError("Input context was modified.")

    return {
        "decision": decision.to_dict(),
        "previous_decision": previous.to_dict(),
        "negation_adjusted_decision": candidate.to_dict(),
        "features": features,
        "negation_changes": negation_changes,
        "applied_rule": applied_rule,
        "context_version": CONTEXT_VERSION,
        "research_only": True,
        "clinical_validation": False
    }


def route_message(message):

    stage = "PREPROCESSING"

    try:

        processed = preprocess_message(message)

        stage = "SIGNAL_DETECTION"

        detected = detect_safety_signals(processed)

        stage = "PERSON_CONTEXT"

        person = analyze_person_context(detected)

        stage = "SEMANTIC_CONTEXT"

        context = analyze_semantic_context(person)

        stage = "CONTEXTUAL_PRIORITY"

        result = resolve_contextual_priority(context)

        return {
            **result,
            "execution_success": True,
            "failed_stage": None,
            "error": None
        }

    except Exception as error:

        return {
            "decision": routing_failure_decision().to_dict(),
            "execution_success": False,
            "failed_stage": stage,
            "error": {
                "type": type(error).__name__,
                "message": str(error)
            },
            "context_version": CONTEXT_VERSION,
            "research_only": True,
            "clinical_validation": False
        }
