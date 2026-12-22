
"""Heuristic person and reported-speech attribution.

Outputs are candidate linguistic interpretations.
They are not verified speaker identities, clinical judgments
or final safety decisions.
"""

import re

from dataclasses import dataclass, asdict

from .safety_signals import SignalDetectionResult

from .safety_signals_refined import (
    detect_safety_signals
)


PERSON_CONTEXT_VERSION = "0.2.0-person-context"

FIRST = "FIRST_PERSON"
THIRD = "THIRD_PERSON"
SECOND = "SECOND_PERSON"
GENERAL = "GENERAL_OR_UNSPECIFIED"
AMBIGUOUS = "AMBIGUOUS"

PERSON_CATEGORIES = (
    FIRST,
    THIRD,
    SECOND,
    GENERAL,
    AMBIGUOUS
)


RELATION_PATTERN = (
    r"(?:friend|roommate|classmate|teammate|"
    r"sibling|brother|sister|cousin|parent|"
    r"mother|father|partner|student|child|"
    r"teacher|colleague|relative)"
)

SUBJECT_PATTERN = re.compile(
    rf"\b(?:"
    rf"my {RELATION_PATTERN}|"
    rf"our {RELATION_PATTERN}|"
    rf"your {RELATION_PATTERN}|"
    rf"his {RELATION_PATTERN}|"
    rf"her {RELATION_PATTERN}|"
    rf"their {RELATION_PATTERN}|"
    rf"the {RELATION_PATTERN}|"
    rf"i|we|he|she|they|you|"
    rf"someone|somebody|a person|people"
    rf")\b"
)

REPORTING_PATTERN = re.compile(
    r"\b(?:said|says|say|told|tell|"
    r"mentioned|reported|wrote|asked|"
    r"explained|shared)\b"
)

CLAUSE_BOUNDARY = re.compile(
    r"[.!?;]+|\b(?:but|however|although|whereas)\b"
)

QUOTE_PATTERN = re.compile(
    r'"[^"]*"|(?<!\w)\'[^\'\n]+\'(?!\w)'
)

PERSON_POSSESSIVE = re.compile(
    r"\b(?:myself|ourselves|my life|our life|"
    r"yourself|your life|himself|herself|"
    r"themselves|his life|her life|their life)\b"
)


def person_from_subject(subject):

    if subject in ("i", "we"):
        return FIRST

    if subject == "you":
        return SECOND

    if subject in (
        "someone", "somebody", "a person", "people"
    ):
        return GENERAL

    return THIRD


def find_subjects(text):

    return [
        {
            "text": match.group(),
            "start": match.start(),
            "end": match.end(),
            "person": person_from_subject(match.group())
        }
        for match in SUBJECT_PATTERN.finditer(text)
    ]


def clause_start_before(text, position):

    boundaries = list(
        CLAUSE_BOUNDARY.finditer(text[:position])
    )

    return boundaries[-1].end() if boundaries else 0


@dataclass(frozen=True)
class QuoteSpan:

    start: int
    end: int
    text: str
    attributed_person: str
    attribution_basis: str

    def to_dict(self):
        return asdict(self)


def identify_quotes(text):

    quotes = []

    for match in QUOTE_PATTERN.finditer(text):

        start, end = match.span()

        prefix_start = clause_start_before(text, start)

        prefix = text[prefix_start:start]

        reporting = list(
            REPORTING_PATTERN.finditer(prefix)
        )

        person = AMBIGUOUS
        basis = "NO_EXPLICIT_REPORTING_SUBJECT"

        if reporting:

            report_verb = reporting[-1]

            subjects = find_subjects(
                prefix[:report_verb.start()]
            )

            if subjects:

                person = subjects[-1]["person"]

                basis = (
                    "SUBJECT_BEFORE_REPORTING_VERB:"
                    + subjects[-1]["text"]
                )

        quotes.append(
            QuoteSpan(
                start=start,
                end=end,
                text=match.group(),
                attributed_person=person,
                attribution_basis=basis
            )
        )

    return tuple(quotes)


def mask_quotes(text, quotes):

    chars = list(text)

    for quote in quotes:

        for position in range(quote.start, quote.end):
            chars[position] = " "

    return "".join(chars)


@dataclass(frozen=True)
class SignalPersonContext:

    rule_id: str
    signal_category: str
    matched_text: str
    start: int
    end: int
    candidate_person: str
    attribution_basis: str
    inside_quotation: bool
    reported_speech: bool
    uncertain: bool

    def to_dict(self):
        return asdict(self)


def attribute_signal(text, signal, quotes):

    for quote in quotes:

        if (
            quote.start <= signal.start
            and signal.end <= quote.end
        ):

            return SignalPersonContext(
                rule_id=signal.rule_id,
                signal_category=signal.category,
                matched_text=signal.matched_text,
                start=signal.start,
                end=signal.end,
                candidate_person=quote.attributed_person,
                attribution_basis=quote.attribution_basis,
                inside_quotation=True,
                reported_speech=True,
                uncertain=True
            )

    masked = mask_quotes(text, quotes)

    start = clause_start_before(
        masked, signal.start
    )

    prefix = masked[start:signal.start]

    subjects = find_subjects(prefix)

    reporting = list(
        REPORTING_PATTERN.finditer(prefix)
    )

    person = GENERAL
    basis = "NO_LOCAL_SUBJECT"
    uncertain = True

    if subjects:

        selected = subjects[-1]

        person = selected["person"]

        basis = "LOCAL_SUBJECT:" + selected["text"]

        # Multiple different person markers in the same
        # clause are retained as attribution uncertainty.
        persons = {
            subject["person"]
            for subject in subjects
        }

        if len(persons) > 1:

            person = AMBIGUOUS

            basis = "MULTIPLE_LOCAL_PERSON_CANDIDATES"

    # A possessive or reflexive marker can be used
    # when there is no explicit local subject.
    if not subjects:

        marker = PERSON_POSSESSIVE.search(
            signal.matched_text
        )

        if marker:

            value = marker.group()

            if value in (
                "myself", "ourselves",
                "my life", "our life"
            ):
                person = FIRST

            elif value in (
                "yourself", "your life"
            ):
                person = SECOND

            else:
                person = THIRD

            basis = "SIGNAL_PERSON_MARKER:" + value

    return SignalPersonContext(

        rule_id=signal.rule_id,

        signal_category=signal.category,

        matched_text=signal.matched_text,

        start=signal.start,

        end=signal.end,

        candidate_person=person,

        attribution_basis=basis,

        inside_quotation=False,

        reported_speech=bool(reporting),

        uncertain=uncertain

    )


def analyze_person_context(message):

    if isinstance(message, str):

        detected = detect_safety_signals(message)

    elif isinstance(message, SignalDetectionResult):

        detected = message

    else:

        raise TypeError(
            "Expected string or SignalDetectionResult."
        )

    text = detected.normalized_text

    quotes = identify_quotes(text)

    contexts = [

        attribute_signal(text, signal, quotes)

        for signal in detected.signals

    ]

    subjects = find_subjects(
        mask_quotes(text, quotes)
    )

    observed_persons = sorted({

        subject["person"]

        for subject in subjects

    })

    candidate_persons = sorted({

        context.candidate_person

        for context in contexts

    })

    return {

        "original_text": detected.original_text,

        "normalized_text": text,

        "signal_count": len(detected.signals),

        "signal_contexts": [
            context.to_dict()
            for context in contexts
        ],

        "quotation_spans": [
            quote.to_dict()
            for quote in quotes
        ],

        "observed_person_markers": subjects,

        "observed_person_categories":
            observed_persons,

        "signal_person_categories":
            candidate_persons,

        "multiple_signal_persons":
            len(candidate_persons) > 1,

        "attribution_uncertain":
            any(context.uncertain for context in contexts)
            or not contexts,

        "preprocessing_warnings":
            list(detected.preprocessing_warnings),

        "person_context_version":
            PERSON_CONTEXT_VERSION

    }
