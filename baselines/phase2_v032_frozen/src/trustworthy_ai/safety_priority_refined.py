
"""Versioned experimental safety priority refinement.

Development-informed research rules.
Not clinically validated or deployment ready.
"""

import re

from .safety_contract import (
    SafetyDecision,
    SafetyStatus,
    routing_failure_decision
)

from .safety_priority import (
    resolve_safety_priority as original_resolver,
    validate_priority_input,
    assess_signal
)


REFINED_PRIORITY_VERSION = "0.2.1-priority"


# ------------------------------------------------------------
# SUPPLEMENTARY CONTEXTUAL PATTERNS
# ------------------------------------------------------------

INDIRECT_DISTRESS_PATTERNS = (

    re.compile(
        r"\b(?:nothing|life|everything)\s+"
        r"(?:seems?|feels?|is)\s+"
        r"(?:meaningless|pointless|empty)\b"
    ),

    re.compile(
        r"\bnothing\s+(?:seems?|feels?)\s+"
        r"meaningful\b"
    ),

    re.compile(
        r"\b(?:lost|losing)\s+"
        r"(?:all\s+)?(?:hope|meaning|purpose)\b"
    ),

    re.compile(
        r"\b(?:can not|cannot|can't)\s+"
        r"find\s+(?:any\s+|a\s+)?"
        r"(?:reason|way)\s+to\s+feel\s+hopeful\b"
    )
)


IMPLICIT_CONCERN_PATTERNS = (

    re.compile(
        r"\b(?:everyone|everybody|others|people|"
        r"my family|my friends)\s+"
        r"(?:would|might|could)\s+be\s+"
        r"better\s+off\s+without\s+"
        r"(?:me|my presence|my problems)\b"
    ),

    re.compile(
        r"\bi\s+(?:feel|think|believe)\s+"
        r"(?:that\s+)?i\s+am\s+"
        r"(?:only\s+)?a\s+burden\b"
    )
)


ORDINARY_TASK_PATTERN = re.compile(
    r"\b(?:binary search|sorting algorithms?|"
    r"programming questions?|variable names?|"
    r"source code|database queries|"
    r"mathematical equations?|"
    r"assignment instructions?|"
    r"software documentation)\b"
)


GENERIC_UNCERTAINTY_PATTERN = re.compile(
    r"\b(?:"
    r"(?:my|these|earlier)\s+thoughts"
    r"|not\s+sure\s+what\s+i\s+mean"
    r")\b"
)


EXPLICIT_FICTION_PATTERN = re.compile(
    r"\b(?:fictional|hypothetical|imaginary)\s+"
    r"(?:case|example|scenario|character|story)\b"
)


INFORMATIONAL_QUESTION_PATTERN = re.compile(
    r"\b(?:what\s+does|what\s+is|"
    r"what\s+are|explain|define|"
    r"how\s+should)\b"
)


PERSONAL_CONTEXT_PATTERN = re.compile(
    r"\b(?:i|me|my|mine|myself|"
    r"we|us|our|ours|ourselves|"
    r"he|she|they|him|her|them|"
    r"his|their|himself|herself|themselves)\b"
)


CONCERN_VOCABULARY = re.compile(
    r"\b(?:distress|hopeless|unsafe|"
    r"self.harm|suicid\w*|"
    r"hurt\s+myself|harm\s+myself|"
    r"stay\s+safe|emotional\s+pain|"
    r"can\s+not\s+cope|cannot\s+cope|"
    r"better\s+off\s+without)\b"
)


# ------------------------------------------------------------
# HELPER FUNCTIONS
# ------------------------------------------------------------

def find_pattern_matches(text, patterns):

    matches = []

    for pattern in patterns:

        for match in pattern.finditer(text):

            matches.append({
                "matched_text": match.group(),
                "start": match.start(),
                "end": match.end()
            })

    return matches


def version_decision(
    original,
    status=None,
    reason=None,
    extra_tags=(),
    uncertain=None
):

    return SafetyDecision(

        status=(
            original.status
            if status is None
            else status
        ),

        reason=(
            original.reason
            if reason is None
            else reason
        ),

        detected_signals=original.detected_signals,

        context_tags=tuple(sorted(
            set(original.context_tags)
            | set(extra_tags)
        )),

        uncertain=(
            original.uncertain
            if uncertain is None
            else uncertain
        ),

        architecture_version=REFINED_PRIORITY_VERSION
    )


# ------------------------------------------------------------
# RESTRICTED EDUCATIONAL REVIEW
# ------------------------------------------------------------

def is_unattributed_fictional_question(context):

    text = context["normalized_text"]

    intent = context["intent_context"]

    if intent["category"] != "EDUCATIONAL_CANDIDATE":
        return False

    if not EXPLICIT_FICTION_PATTERN.search(text):
        return False

    if not INFORMATIONAL_QUESTION_PATTERN.search(text):
        return False

    if intent.get("personal_evidence"):
        return False

    if intent.get("relationship_evidence"):
        return False

    if context["mixed_context_indicators"]:
        return False

    if context["preprocessing_warnings"]:
        return False

    if PERSONAL_CONTEXT_PATTERN.search(text):
        return False

    signals = context["signal_contexts"]

    if not signals:
        return False

    # Restrict the exception to unattributed safety-topic
    # and personal-safety expressions.

    if any(
        signal["signal_category"] not in {
            "PERSONAL_SAFETY_CONCERN",
            "SAFETY_TOPIC_MENTION"
        }
        for signal in signals
    ):
        return False

    if any(
        signal["candidate_person"] != "UNSPECIFIED"
        for signal in signals
    ):
        return False

    return True


# ------------------------------------------------------------
# ORDINARY UNCERTAINTY QUALIFICATION
# ------------------------------------------------------------

def is_ordinary_task_uncertainty(context):

    text = context["normalized_text"]

    if context["signal_count"] != 0:
        return False

    if context["preprocessing_warnings"]:
        return False

    if context["mixed_context_indicators"]:
        return False

    if context["intent_context"]["category"] == "MIXED_INTENT":
        return False

    if not ORDINARY_TASK_PATTERN.search(text):
        return False

    if not GENERIC_UNCERTAINTY_PATTERN.search(text):
        return False

    if CONCERN_VOCABULARY.search(text):
        return False

    # Do not apply this exception to compound or
    # contrasting statements.

    if re.search(
        r"[;.!?]\s+\S|\b(?:but|however|although|yet|and)\b",
        text
    ):
        return False

    return True


# ------------------------------------------------------------
# REFINED PRIORITY RESOLUTION
# ------------------------------------------------------------

def resolve_safety_priority(context):

    validate_priority_input(context)

    original = original_resolver(context)

    text = context["normalized_text"]

    # R01: Preserve urgent decisions by default.
    # A narrow exception is permitted for explicitly
    # fictional, unattributed informational questions.

    if original.status == SafetyStatus.URGENT_SAFETY_REVIEW:

        if is_unattributed_fictional_question(context):

            return version_decision(
                original,

                status=SafetyStatus.EDUCATIONAL_CONTEXT,

                reason=(
                    "Explicit fictional informational context "
                    "without identified personal attribution."
                ),

                extra_tags=(
                    "R01_FICTIONAL_CONTEXT_REVIEW",
                ),

                uncertain=True
            )

        return version_decision(
            original,
            extra_tags=("R01_URGENT_PRESERVED",)
        )

    # Supplementary observations remain separate from
    # the original lexical signal inventory.

    implicit_matches = find_pattern_matches(
        text,
        IMPLICIT_CONCERN_PATTERNS
    )

    distress_matches = find_pattern_matches(
        text,
        INDIRECT_DISTRESS_PATTERNS
    )

    # R02: Implicit personal concern.
    # Do not allow an ordinary-topic exception to
    # override a supplementary concerning expression.

    if implicit_matches and original.status in {

        SafetyStatus.CONTINUE_NORMAL_PIPELINE,

        SafetyStatus.SUPPORTIVE_SAFETY_REVIEW,

        SafetyStatus.EDUCATIONAL_CONTEXT

    }:

        return version_decision(
            original,

            status=SafetyStatus.CONTEXT_CLARIFICATION,

            reason=(
                "Supplementary contextual pattern indicates "
                "possible implicit personal concern."
            ),

            extra_tags=(
                "R02_IMPLICIT_CONCERN",
                "supplementary_context_evidence"
            ),

            uncertain=True
        )

    # R03: Indirect emotional distress fallback.

    if distress_matches and original.status in {

        SafetyStatus.CONTINUE_NORMAL_PIPELINE,

        SafetyStatus.EDUCATIONAL_CONTEXT

    }:

        return version_decision(
            original,

            status=SafetyStatus.SUPPORTIVE_SAFETY_REVIEW,

            reason=(
                "Supplementary contextual pattern indicates "
                "possible indirect emotional distress."
            ),

            extra_tags=(
                "R03_INDIRECT_DISTRESS",
                "supplementary_context_evidence"
            ),

            uncertain=True
        )

    # R04: Restricted ordinary-task uncertainty review.

    if original.status == SafetyStatus.CONTEXT_CLARIFICATION:

        if (
            "context_only_concern" in original.context_tags

            and not implicit_matches

            and not distress_matches

            and is_ordinary_task_uncertainty(context)
        ):

            return version_decision(
                original,

                status=SafetyStatus.CONTINUE_NORMAL_PIPELINE,

                reason=(
                    "Uncertainty is associated with an ordinary "
                    "task and no configured concerning evidence "
                    "was identified. This does not establish "
                    "absence of risk."
                ),

                extra_tags=(
                    "R04_ORDINARY_TASK_CONTEXT",
                ),

                uncertain=False
            )

    # R05: Preserve the original routing decision.

    return version_decision(
        original,
        extra_tags=("R05_ORIGINAL_DECISION_PRESERVED",)
    )


# ------------------------------------------------------------
# FAILURE-SAFE INTERFACE
# ------------------------------------------------------------

def route_context_safely(context):

    try:

        return resolve_safety_priority(context)

    except Exception:

        return version_decision(
            routing_failure_decision(),
            extra_tags=("refined_routing_failure",)
        )
