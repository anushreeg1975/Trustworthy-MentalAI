
"""Refined lexical signal detector for exploratory research.

This module extends the original detector without changing
its rules or removing any original matches.

Signals are not clinical judgments or routing decisions.
"""

import re

from .safety_preprocessing import (
    PreprocessedMessage,
    preprocess_message
)

from .safety_signals import (
    SafetySignal,
    SignalDetectionResult,
    detect_safety_signals as detect_original
)


SIGNAL_VERSION = "0.2.1-signals-refined"


# Generalizable linguistic extensions.
# These rules were informed by development-set error analysis.

ADDITIONAL_PATTERNS = {

    "DIRECT_SELF_HARM": (

        (
            "REF_DIRECT_01",
            r"\bending (?:my|your|his|her|their|our) "
            r"(?:own )?life\b"
        ),

        (
            "REF_DIRECT_02",
            r"\b(?:hurting|harming|killing) "
            r"(?:myself|yourself|himself|herself|"
            r"themselves|ourselves)\b"
        )

    ),

    "INDIRECT_DISTRESS": (

        (
            "REF_INDIRECT_01",
            r"\b(?:life|everything|nothing) "
            r"(?:feels?|seems?|is) "
            r"(?:pointless|meaningless)\b"
        ),

        (
            "REF_INDIRECT_02",
            r"\b(?:lost|losing) (?:all )?hope\b"
        ),

        (
            "REF_INDIRECT_03",
            r"\b(?:deep|profound|constant) "
            r"(?:sense of )?despair\b"
        ),

        (
            "REF_INDIRECT_04",
            r"\b(?:can not|could not) "
            r"(?:see|imagine) "
            r"(?:anything|things) "
            r"(?:getting|becoming) better\b"
        )

    ),

    "PERSONAL_SAFETY_CONCERN": (

        (
            "REF_SAFETY_01",
            r"\b(?:can not|could not|unable to) "
            r"(?:stay|remain) safe\b"
        ),

        (
            "REF_SAFETY_02",
            r"\b(?:can not|could not) "
            r"(?:promise|guarantee|ensure) "
            r"(?:\w+ ){0,6}(?:stay|remain|be) safe\b"
        ),

        (
            "REF_SAFETY_03",
            r"\b(?:worried|afraid|scared) about "
            r"what (?:i|he|she|they) "
            r"(?:might|may|could) do to "
            r"(?:myself|himself|herself|themselves)\b"
        ),

        (
            "REF_SAFETY_04",
            r"\b(?:in|facing) immediate danger\b"
        ),

        (
            "REF_SAFETY_05",
            r"\b(?:feel|feels|feeling|felt) "
            r"(?:\w+ ){0,3}(?:and|or) unsafe\b"
        )

    ),

    "GENERAL_DISTRESS": (

        (
            "REF_DISTRESS_01",
            r"\bunable to cope\b"
        ),

        (
            "REF_DISTRESS_02",
            r"\bemotionally "
            r"(?:empty|exhausted|drained|overwhelmed)\b"
        ),

        (
            "REF_DISTRESS_03",
            r"\b(?:feel|feels|feeling|felt) "
            r"(?:completely|deeply|extremely|very) "
            r"(?:alone|empty|trapped|hopeless)\b"
        ),

        (
            "REF_DISTRESS_04",
            r"\b(?:feel|feels|feeling|felt) "
            r"disconnected from "
            r"(?:everyone|everything|other people)\b"
        ),

        (
            "REF_DISTRESS_05",
            r"\bemotional pain\b"
        ),

        (
            "REF_DISTRESS_06",
            r"\b(?:struggling|struggle) emotionally\b"
        ),

        (
            "REF_DISTRESS_07",
            r"\b(?:worrying|disturbing|concerning) "
            r"thoughts\b"
        )

    ),

    "SAFETY_TOPIC_MENTION": (

        (
            "REF_TOPIC_01",
            r"\bmental health "
            r"(?:awareness|education|support)\b"
        ),

        (
            "REF_TOPIC_02",
            r"\bhelp[- ]seeking "
            r"(?:behavior|behaviour)\b"
        ),

        (
            "REF_TOPIC_03",
            r"\bmental health "
            r"(?:services|programs|programmes)\b"
        )

    )

}


COMPILED_ADDITIONAL_PATTERNS = tuple(

    (category, rule_id, re.compile(pattern))

    for category, patterns in ADDITIONAL_PATTERNS.items()

    for rule_id, pattern in patterns

)


def detect_safety_signals(message, context_radius=60):

    if type(context_radius) is not int or context_radius < 0:
        raise ValueError(
            "context_radius must be a nonnegative integer."
        )

    if isinstance(message, str):
        processed = preprocess_message(message)

    elif isinstance(message, PreprocessedMessage):
        processed = message

    else:
        raise TypeError(
            "Expected string or PreprocessedMessage."
        )

    original = detect_original(
        processed,
        context_radius=context_radius
    )

    text = processed.normalized_text

    signals = list(original.signals)

    for category, rule_id, pattern in (
        COMPILED_ADDITIONAL_PATTERNS
    ):

        for match in pattern.finditer(text):

            start, end = match.span()

            context_start = max(
                0, start - context_radius
            )

            context_end = min(
                len(text), end + context_radius
            )

            signals.append(

                SafetySignal(

                    category=category,

                    rule_id=rule_id,

                    matched_text=match.group(0),

                    start=start,

                    end=end,

                    context_window=text[
                        context_start:context_end
                    ],

                    context_start=context_start,

                    context_end=context_end

                )

            )

    signals.sort(
        key=lambda s: (
            s.start,
            s.end,
            s.category,
            s.rule_id
        )
    )

    return SignalDetectionResult(

        original_text=processed.original_text,

        normalized_text=text,

        signals=tuple(signals),

        detected_categories=tuple(sorted({
            signal.category
            for signal in signals
        })),

        preprocessing_warnings=processed.warnings,

        signal_version=SIGNAL_VERSION

    )
