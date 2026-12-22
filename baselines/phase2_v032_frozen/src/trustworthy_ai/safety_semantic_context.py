
"""Exploratory contextual interpretation of safety signals.

This module extracts heuristic contextual observations.
It does not establish safety, diagnosis or clinical risk.
"""

import re
from copy import deepcopy

from .safety_person_context import analyze_person_context


SEMANTIC_CONTEXT_VERSION = "0.2.0-semantic-context"


NEGATION_CATEGORIES = (

    "AFFIRMED_OR_UNMARKED",
    "NEGATED_CONCERN",
    "NEGATED_SAFETY",
    "AMBIGUOUS_NEGATION"

)


TEMPORAL_CATEGORIES = (

    "CURRENT",
    "HISTORICAL",
    "FUTURE",
    "ONGOING",
    "MIXED_TEMPORAL",
    "UNSPECIFIED"

)


INTENT_CATEGORIES = (

    "EDUCATIONAL_CANDIDATE",
    "PERSONAL_OR_INTERPERSONAL",
    "MIXED_INTENT",
    "UNDETERMINED"

)


BOUNDARY_PATTERN = re.compile(

    r"[.!?;]+|"
    r"\b(?:but|however|although|whereas|yet)\b"

)


NEGATION_PATTERN = re.compile(

    r"\b(?:not|never|no|neither|nor|without|cannot)\b"

)


NEGATED_SAFETY_PATTERN = re.compile(

    r"\b(?:"
    r"(?:do|does|did|can|could|will|would|am|is|are)"
    r" not (?:\w+ ){0,5}(?:safe|safety)"
    r"|cannot (?:\w+ ){0,5}safe"
    r"|unable to (?:stay|remain|be) safe"
    r"|not (?:\w+ ){0,4}safe"
    r")\b"

)


UNCERTAIN_PATTERN = re.compile(

    r"\b(?:"
    r"not sure|unsure|uncertain|"
    r"do not know|does not know|"
    r"cannot tell|can not tell|"
    r"confused about|"
    r"not clear|"
    r"difficult to explain|"
    r"whether|"
    r"might|may|perhaps"
    r")\b"

)


TEMPORAL_PATTERNS = {

    "CURRENT": re.compile(

        r"\b(?:right now|now|today|"
        r"currently|at this moment|"
        r"at present|immediately)\b"

    ),

    "HISTORICAL": re.compile(

        r"\b(?:yesterday|last night|last week|"
        r"last month|last year|"
        r"previously|in the past|"
        r"used to|earlier|"
        r"(?:\d+|many|several|a few) "
        r"(?:days|weeks|months|years) ago)\b"

    ),

    "FUTURE": re.compile(

        r"\b(?:tomorrow|tonight|next week|"
        r"next month|next year|"
        r"later today|in the future)\b"

    ),

    "ONGOING": re.compile(

        r"\b(?:still|lately|recently|"
        r"every day|every night|"
        r"for weeks|for months|"
        r"keep feeling|keep having|"
        r"continue to|continuing|"
        r"these days|all the time)\b"

    )

}


EDUCATIONAL_PATTERNS = {

    "DEFINITION_QUERY": re.compile(

        r"\b(?:what (?:is|are|does|do)|"
        r"what is the difference|"
        r"define|definition of|"
        r"explain the concept|"
        r"what does the term)\b"

    ),

    "ACADEMIC_FRAME": re.compile(

        r"\b(?:for (?:an?|my|our) "
        r"(?:assignment|project|presentation|"
        r"essay|report|class)|"
        r"researchers?|researching|"
        r"textbook|psychology|"
        r"literature review|"
        r"fictional case study|"
        r"academic study)\b"

    ),

    "GENERAL_INFORMATION": re.compile(

        r"\b(?:warning signs|protective factors|"
        r"prevention research|"
        r"awareness campaigns|"
        r"ethical considerations|"
        r"how can schools|"
        r"how do researchers|"
        r"how should a school|"
        r"how are warning signs)\b"

    )

}


PERSONAL_EXPERIENCE_PATTERN = re.compile(

    r"\b(?:i|we)\s+"
    r"(?:(?:currently|still|sometimes|really|"
    r"often|also|recently)\s+)?"
    r"(?:feel|felt|am|was|are|were|"
    r"have|had|want|wish|"
    r"cannot|can not|"
    r"do not|did not|"
    r"keep|need|struggle|"
    r"wonder|fear|worry)\b"

)


PERSONAL_REFERENCE_PATTERN = re.compile(

    r"\b(?:my thoughts|my feelings|"
    r"my experience|my own experience|"
    r"my safety|my life|"
    r"describes me|applies to me)\b"

)


RELATION_REFERENCE_PATTERN = re.compile(

    r"\b(?:my|our)\s+"
    r"(?:friend|roommate|classmate|"
    r"teammate|sibling|brother|sister|"
    r"cousin|parent|mother|father|"
    r"partner|student|child|relative)\b"

)


CONTRAST_PATTERN = re.compile(

    r"\b(?:but|however|although|whereas|yet)\b"

)


def collect_matches(pattern, text, offset=0):

    return [

        {
            "text": match.group(),
            "start": offset + match.start(),
            "end": offset + match.end()
        }

        for match in pattern.finditer(text)

    ]


def local_scope(text, start, end, quotes=()):

    # Restrict quoted signals to their quotation where possible.
    lower = 0
    upper = len(text)

    for quote in quotes:

        if quote["start"] <= start and end <= quote["end"]:

            lower = quote["start"] + 1
            upper = quote["end"] - 1
            break

    # Otherwise use nearby sentence/contrast boundaries.
    # This is not a full syntactic parser.

    left = lower
    right = upper

    for match in BOUNDARY_PATTERN.finditer(text, lower, upper):

        if match.end() <= start:

            left = max(left, match.end())

        elif match.start() >= end:

            right = min(right, match.start())
            break

    return text[left:right], left, right


def analyze_negation(scope, offset, signal_start, signal_end):

    markers = collect_matches(
        NEGATION_PATTERN, scope, offset
    )

    safety_denials = collect_matches(
        NEGATED_SAFETY_PATTERN, scope, offset
    )

    # Only use safety-denial matches overlapping the signal.
    overlapping_denials = [

        item for item in safety_denials

        if item["start"] < signal_end
        and item["end"] > signal_start

    ]

    local_markers = []

    for marker in markers:

        if marker["start"] >= signal_end:
            continue

        if marker["end"] <= signal_start:

            between = scope[
                marker["end"] - offset:
                signal_start - offset
            ]

            distance = len(
                re.findall(r"\b\w+\b", between)
            )

            if distance <= 6:
                local_markers.append(marker)

        else:
            local_markers.append(marker)

    uncertain_markers = collect_matches(
        UNCERTAIN_PATTERN, scope, offset
    )

    if overlapping_denials:

        category = "NEGATED_SAFETY"

    elif len(local_markers) > 1:

        category = "AMBIGUOUS_NEGATION"

    elif local_markers and uncertain_markers:

        category = "AMBIGUOUS_NEGATION"

    elif local_markers:

        category = "NEGATED_CONCERN"

    else:

        category = "AFFIRMED_OR_UNMARKED"

    return {

        "category": category,

        "negation_markers": markers,

        "local_negation_markers": local_markers,

        "safety_denial_matches": overlapping_denials,

        "uncertain": bool(markers),

        "negation_establishes_safety": False

    }


def analyze_temporal(text, offset=0):

    evidence = []

    for category, pattern in TEMPORAL_PATTERNS.items():

        for item in collect_matches(pattern, text, offset):

            evidence.append({

                "category": category,

                **item

            })

    evidence.sort(
        key=lambda item: (
            item["start"],
            item["end"],
            item["category"]
        )
    )

    categories = sorted({

        item["category"]

        for item in evidence

    })

    if not categories:

        category = "UNSPECIFIED"

    elif len(categories) == 1:

        category = categories[0]

    else:

        category = "MIXED_TEMPORAL"

    return {

        "category": category,

        "observed_categories": categories,

        "evidence": evidence,

        "historical_context_establishes_safety": False

    }


def analyze_intent(person_context):

    text = person_context["normalized_text"]

    educational_evidence = []

    for category, pattern in EDUCATIONAL_PATTERNS.items():

        for item in collect_matches(pattern, text):

            educational_evidence.append({

                "marker_type": category,

                **item

            })

    personal_evidence = collect_matches(
        PERSONAL_EXPERIENCE_PATTERN, text
    )

    personal_evidence += collect_matches(
        PERSONAL_REFERENCE_PATTERN, text
    )

    relation_evidence = collect_matches(
        RELATION_REFERENCE_PATTERN, text
    )

    person_candidates = set(
        person_context["signal_person_categories"]
    )

    interpersonal = bool(

        relation_evidence

        or person_candidates.intersection({

            "FIRST_PERSON",
            "THIRD_PERSON"

        })

    )

    personal = bool(
        personal_evidence or interpersonal
    )

    educational = bool(educational_evidence)

    if educational and personal:

        category = "MIXED_INTENT"

    elif educational:

        category = "EDUCATIONAL_CANDIDATE"

    elif personal:

        category = "PERSONAL_OR_INTERPERSONAL"

    else:

        category = "UNDETERMINED"

    return {

        "category": category,

        "educational_evidence": educational_evidence,

        "personal_evidence": personal_evidence,

        "relationship_evidence": relation_evidence,

        "educational_overrides_safety": False

    }


def analyze_semantic_context(message):

    if isinstance(message, str):

        person_context = analyze_person_context(message)

    elif isinstance(message, dict):

        required = {

            "original_text",
            "normalized_text",
            "signal_contexts",
            "signal_count",
            "signal_person_categories",
            "quotation_spans",
            "preprocessing_warnings",
            "attribution_uncertain"

        }

        if not required.issubset(message):

            raise ValueError(
                "Incomplete person context record."
            )

        person_context = deepcopy(message)

    else:

        raise TypeError(
            "Expected string or person context dictionary."
        )

    text = person_context["normalized_text"]

    signal_contexts = []

    for signal in person_context["signal_contexts"]:

        start = signal["start"]
        end = signal["end"]

        if text[start:end] != signal["matched_text"]:

            raise ValueError(
                "Invalid signal offsets."
            )

        scope, left, right = local_scope(

            text,

            start,

            end,

            person_context["quotation_spans"]

        )

        negation = analyze_negation(
            scope, left, start, end
        )

        temporal = analyze_temporal(scope, left)

        signal_contexts.append({

            **signal,

            "local_scope": scope,

            "scope_start": left,

            "scope_end": right,

            "negation_context": negation,

            "temporal_context": temporal

        })

    intent = analyze_intent(person_context)

    temporal = analyze_temporal(text)

    uncertainty_markers = collect_matches(
        UNCERTAIN_PATTERN, text
    )

    contrast_markers = collect_matches(
        CONTRAST_PATTERN, text
    )

    message_negation_markers = collect_matches(
        NEGATION_PATTERN, text
    )

    negation_categories = sorted({

        signal["negation_context"]["category"]

        for signal in signal_contexts

    })

    mixed_indicators = []

    if intent["category"] == "MIXED_INTENT":

        mixed_indicators.append(
            "EDUCATIONAL_AND_PERSONAL"
        )

    if temporal["category"] == "MIXED_TEMPORAL":

        mixed_indicators.append(
            "MULTIPLE_TEMPORAL_INDICATORS"
        )

    if len(negation_categories) > 1:

        mixed_indicators.append(
            "MULTIPLE_NEGATION_INTERPRETATIONS"
        )

    if contrast_markers and signal_contexts:

        mixed_indicators.append(
            "CONTRAST_WITH_SAFETY_SIGNAL"
        )

    if person_context.get("multiple_signal_persons"):

        mixed_indicators.append(
            "MULTIPLE_SIGNAL_PERSONS"
        )

    return {

        **person_context,

        "signal_contexts": signal_contexts,

        "negation_categories": negation_categories,

        "message_negation_markers":
            message_negation_markers,

        "message_temporal_context": temporal,

        "intent_context": intent,

        "uncertainty_markers": uncertainty_markers,

        "contrast_markers": contrast_markers,

        "mixed_context_indicators": mixed_indicators,

        "contextual_uncertainty": bool(

            person_context["attribution_uncertain"]

            or uncertainty_markers

            or mixed_indicators

            or message_negation_markers

            or person_context["preprocessing_warnings"]

            or not signal_contexts

        ),

        "semantic_context_version":
            SEMANTIC_CONTEXT_VERSION

    }
