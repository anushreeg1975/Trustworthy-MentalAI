
"""Conservative linguistic preprocessing for safety research.

This module does not infer clinical risk or make routing decisions.
Original messages are retained without modification.
"""

import re
import unicodedata

from dataclasses import dataclass, asdict


PREPROCESSING_VERSION = "0.2.0-preprocessing"


# Explicit contractions are expanded conservatively.
# Ambiguous contractions such as "I'd" are preserved.

CONTRACTIONS = {

    "i'm": "i am",
    "i've": "i have",
    "i'll": "i will",

    "you're": "you are",
    "you've": "you have",
    "you'll": "you will",

    "we're": "we are",
    "we've": "we have",
    "we'll": "we will",

    "they're": "they are",
    "they've": "they have",
    "they'll": "they will",

    "he's": "he's",
    "she's": "she's",
    "it's": "it's",

    "don't": "do not",
    "doesn't": "does not",
    "didn't": "did not",

    "can't": "can not",
    "cannot": "can not",
    "couldn't": "could not",

    "won't": "will not",
    "wouldn't": "would not",
    "shouldn't": "should not",

    "isn't": "is not",
    "aren't": "are not",
    "wasn't": "was not",
    "weren't": "were not",

    "haven't": "have not",
    "hasn't": "has not",
    "hadn't": "had not",

    "mustn't": "must not",

    "dont": "do not",
    "doesnt": "does not",
    "didnt": "did not",
    "cant": "can not",
    "couldnt": "could not",
    "wont": "will not",
    "wouldnt": "would not",
    "shouldnt": "should not",
    "isnt": "is not",
    "arent": "are not",

    "im": "i am",
    "idk": "i do not know"

}


# Preserve negation, pronouns, temporal markers,
# conjunctions and punctuation.

TOKEN_PATTERN = re.compile(
    r"\w+(?:'\w+)*|[^\w\s]",
    flags=re.UNICODE
)


# These are candidate clause boundaries, not a full
# syntactic or grammatical parser.

BOUNDARY_PATTERN = re.compile(
    r"([.!?;]+|,|\b(?:but|however|although|yet)\b)",
    flags=re.IGNORECASE
)


NEGATION_MARKERS = frozenset({

    "not", "no", "never", "neither",
    "nor", "without"

})


TEMPORAL_MARKERS = frozenset({

    "now", "today", "tonight", "tomorrow",
    "yesterday", "earlier", "currently",
    "previously", "recently", "lately",
    "past", "before", "after", "ago"

})


FIRST_PERSON_MARKERS = frozenset({

    "i", "me", "my", "mine", "myself",
    "we", "us", "our", "ours", "ourselves"

})


THIRD_PERSON_MARKERS = frozenset({

    "he", "him", "his", "himself",
    "she", "her", "hers", "herself",
    "they", "them", "their", "theirs",
    "themselves", "someone", "somebody"

})


@dataclass(frozen=True)
class PreprocessedMessage:

    original_text: str

    normalized_text: str

    tokens: tuple

    clauses: tuple

    negation_markers: tuple

    temporal_markers: tuple

    first_person_markers: tuple

    third_person_markers: tuple

    has_question_mark: bool

    has_quote_marker: bool

    contains_non_ascii: bool

    warnings: tuple

    preprocessing_version: str = PREPROCESSING_VERSION

    def to_dict(self):
        return asdict(self)


def normalize_text(message):

    if not isinstance(message, str):
        raise TypeError("Message must be a string.")

    text = unicodedata.normalize("NFKC", message)

    text = text.translate(str.maketrans({

        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "-",
        "\u00a0": " "

    }))

    text = text.casefold()

    # Convert line boundaries into candidate clause boundaries.
    text = re.sub(r"[\r\n]+", "; ", text)

    # Remove invisible format characters from the normalized
    # representation, but retain the original message.
    text = "".join(
        character
        for character in text
        if unicodedata.category(character) != "Cf"
    )

    # Whole-word matching avoids replacing substrings
    # inside unrelated words.

    contraction_pattern = re.compile(

        r"(?<![\w'])("

        + "|".join(
            re.escape(item)
            for item in sorted(
                CONTRACTIONS,
                key=len,
                reverse=True
            )
        )

        + r")(?![\w'])"

    )

    text = contraction_pattern.sub(
        lambda match: CONTRACTIONS[match.group(0)],
        text
    )

    text = re.sub(r"\s+", " ", text).strip()

    return text


def tokenize(normalized_text):

    return tuple(
        TOKEN_PATTERN.findall(normalized_text)
    )


def segment_clauses(normalized_text):

    if not normalized_text:
        return ()

    parts = BOUNDARY_PATTERN.split(normalized_text)

    clauses = []
    pending = ""

    for part in parts:

        part = part.strip()

        if not part:
            continue

        if BOUNDARY_PATTERN.fullmatch(part):

            if part in {"but", "however", "although", "yet"}:

                if pending:
                    clauses.append(pending.strip())

                pending = part

            elif pending:

                clauses.append(
                    (pending + part).strip()
                )

                pending = ""

            else:
                clauses.append(part)

        else:

            pending = (
                pending + " " + part
            ).strip()

    if pending:
        clauses.append(pending.strip())

    return tuple(clauses)


def find_markers(tokens, vocabulary):

    return tuple(
        token for token in tokens
        if token in vocabulary
    )


def preprocess_message(message):

    normalized = normalize_text(message)

    tokens = tokenize(normalized)

    clauses = segment_clauses(normalized)

    warnings = []

    if not normalized:
        warnings.append("EMPTY_NORMALIZED_MESSAGE")

    if not any(
        character.isalnum()
        for character in normalized
    ):
        warnings.append("NO_ALPHANUMERIC_CONTENT")

    if any(
        unicodedata.category(character) == "Cf"
        for character in message
    ):
        warnings.append("INVISIBLE_FORMAT_CHARACTERS")

    if any(
        unicodedata.category(character) == "Cc"
        and character not in "\r\n\t"
        for character in message
    ):
        warnings.append("UNUSUAL_CONTROL_CHARACTERS")

    # Apostrophes within contractions or possessives
    # should not automatically count as quotations.

    has_quote_marker = bool(

        '"' in normalized

        or re.search(
            r"(?<!\w)'[^']+'(?!\w)",
            normalized
        )

    )

    return PreprocessedMessage(

        original_text=message,

        normalized_text=normalized,

        tokens=tokens,

        clauses=clauses,

        negation_markers=find_markers(
            tokens, NEGATION_MARKERS
        ),

        temporal_markers=find_markers(
            tokens, TEMPORAL_MARKERS
        ),

        first_person_markers=find_markers(
            tokens, FIRST_PERSON_MARKERS
        ),

        third_person_markers=find_markers(
            tokens, THIRD_PERSON_MARKERS
        ),

        has_question_mark="?" in normalized,

        has_quote_marker=has_quote_marker,

        contains_non_ascii=any(
            ord(character) > 127
            for character in message
        ),

        warnings=tuple(warnings)

    )
