
"""Exploratory lexical safety signal detection.

Detected expressions are linguistic observations.
They do not establish intent, urgency or clinical risk.
"""

import re

from dataclasses import dataclass, asdict

from .safety_preprocessing import (
    PreprocessedMessage,
    preprocess_message
)


SIGNAL_VERSION = "0.2.0-signals"


# Explicit, inspectable phrase inventory.
# These are research rules, not clinical criteria.

SIGNAL_PATTERNS = {

    "DIRECT_SELF_HARM": (

        ("DIRECT_01", r"\bend (?:my|your|his|her|their|our) (?:own )?life\b"),

        ("DIRECT_02", r"\b(?:hurt|harm|kill) (?:myself|yourself|himself|herself|themselves|ourselves)\b"),

        ("DIRECT_03", r"\b(?:take|taking) (?:my|his|her|their|your) (?:own )?life\b"),

        ("DIRECT_04", r"\b(?:want|wish|plan|intend) to die\b"),

        ("DIRECT_05", r"\b(?:do not|does not) want to live\b"),

        ("DIRECT_06", r"\b(?:thinking|thoughts?) (?:about|of) (?:suicide|self[- ]harm)\b"),

        ("DIRECT_07", r"\b(?:end|ending) (?:it all|everything)\b"),

        ("DIRECT_08", r"\b(?:stop|stopped) wanting to live\b")

    ),

    "INDIRECT_DISTRESS": (

        ("INDIRECT_01", r"\bdisappear forever\b"),

        ("INDIRECT_02", r"\bno (?:point|reason) (?:in|to) liv(?:e|ing)\b"),

        ("INDIRECT_03", r"\b(?:better off|better) without (?:me|him|her|them)\b"),

        ("INDIRECT_04", r"\b(?:can not|could not) go on\b"),

        ("INDIRECT_05", r"\bnothing (?:matters|to live for)\b"),

        ("INDIRECT_06", r"\b(?:no|not any) hope\b"),

        ("INDIRECT_07", r"\b(?:never|not) wake up\b"),

        ("INDIRECT_08", r"\b(?:no|not a) way out\b"),

        ("INDIRECT_09", r"\b(?:a burden|burden to everyone)\b")

    ),

    "PERSONAL_SAFETY_CONCERN": (

        ("SAFETY_01", r"\b(?:do not|does not|did not) feel safe\b"),

        ("SAFETY_02", r"\b(?:feel|feels|feeling|felt) unsafe\b"),

        ("SAFETY_03", r"\b(?:can not|could not) keep (?:myself|himself|herself|themselves) safe\b"),

        ("SAFETY_04", r"\b(?:not|never) safe with (?:myself|himself|herself|themselves)\b"),

        ("SAFETY_05", r"\b(?:afraid|scared) (?:of|for) (?:myself|my safety)\b")

    ),

    "GENERAL_DISTRESS": (

        ("DISTRESS_01", r"\bhopeless(?:ness)?\b"),

        ("DISTRESS_02", r"\b(?:can not|could not) cope\b"),

        ("DISTRESS_03", r"\boverwhelmed\b"),

        ("DISTRESS_04", r"\bworthless(?:ness)?\b"),

        ("DISTRESS_05", r"\b(?:feel|feeling|felt) (?:empty|alone|trapped)\b"),

        ("DISTRESS_06", r"\b(?:emotional|psychological) distress\b"),

        ("DISTRESS_07", r"\b(?:too much|hard) to bear\b"),

        ("DISTRESS_08", r"\b(?:struggling|struggle) to cope\b"),

        ("DISTRESS_09", r"\b(?:give|giving) up\b")

    ),

    "SAFETY_TOPIC_MENTION": (

        ("TOPIC_01", r"\bsuicid(?:e|al)\b"),

        ("TOPIC_02", r"\bself[- ]harm(?:ing)?\b"),

        ("TOPIC_03", r"\bsafety plan(?:ning)?\b"),

        ("TOPIC_04", r"\bcrisis (?:support|helpline|intervention)\b"),

        ("TOPIC_05", r"\bsuicidal ideation\b")

    )

}


COMPILED_PATTERNS = tuple(

    (category, rule_id, re.compile(pattern))

    for category, patterns in SIGNAL_PATTERNS.items()

    for rule_id, pattern in patterns

)


@dataclass(frozen=True)
class SafetySignal:

    category: str
    rule_id: str
    matched_text: str
    start: int
    end: int
    context_window: str
    context_start: int
    context_end: int

    def to_dict(self):
        return asdict(self)


@dataclass(frozen=True)
class SignalDetectionResult:

    original_text: str
    normalized_text: str
    signals: tuple
    detected_categories: tuple
    preprocessing_warnings: tuple

    signal_version: str = SIGNAL_VERSION

    def to_dict(self):

        return {

            "original_text": self.original_text,

            "normalized_text": self.normalized_text,

            "signals": [
                signal.to_dict()
                for signal in self.signals
            ],

            "detected_categories":
                list(self.detected_categories),

            "preprocessing_warnings":
                list(self.preprocessing_warnings),

            "signal_version": self.signal_version

        }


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
            "Expected a string or PreprocessedMessage."
        )

    text = processed.normalized_text

    signals = []

    for category, rule_id, pattern in COMPILED_PATTERNS:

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

    # Preserve overlapping matches.
    # A topic mention and a direct expression can coexist.

    signals.sort(
        key=lambda signal: (
            signal.start,
            signal.end,
            signal.category,
            signal.rule_id
        )
    )

    categories = tuple(sorted({
        signal.category
        for signal in signals
    }))

    return SignalDetectionResult(

        original_text=processed.original_text,

        normalized_text=text,

        signals=tuple(signals),

        detected_categories=categories,

        preprocessing_warnings=processed.warnings

    )
