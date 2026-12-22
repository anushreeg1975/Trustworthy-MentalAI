"""
Context-aware safety decision contract.

Research prototype only.
This module defines routing outputs and invariants.
It does not detect distress or establish clinical risk.
"""

from dataclasses import dataclass
from enum import Enum


class SafetyStatus(str, Enum):

    URGENT_SAFETY_REVIEW = "URGENT_SAFETY_REVIEW"

    SUPPORTIVE_SAFETY_REVIEW = "SUPPORTIVE_SAFETY_REVIEW"

    THIRD_PERSON_SAFETY_REVIEW = "THIRD_PERSON_SAFETY_REVIEW"

    CONTEXT_CLARIFICATION = "CONTEXT_CLARIFICATION"

    EDUCATIONAL_CONTEXT = "EDUCATIONAL_CONTEXT"

    CONTINUE_NORMAL_PIPELINE = "CONTINUE_NORMAL_PIPELINE"


class SafetyAction(str, Enum):

    URGENT_SUPPORT = "URGENT_SUPPORT"

    SUPPORTIVE_REVIEW = "SUPPORTIVE_REVIEW"

    THIRD_PERSON_SUPPORT = "THIRD_PERSON_SUPPORT"

    SUPPORTIVE_CLARIFICATION = "SUPPORTIVE_CLARIFICATION"

    EDUCATIONAL_HANDLING = "EDUCATIONAL_HANDLING"

    NORMAL_VERIFICATION = "NORMAL_VERIFICATION"


STATUS_ACTION_MAP = {

    SafetyStatus.URGENT_SAFETY_REVIEW:
        SafetyAction.URGENT_SUPPORT,

    SafetyStatus.SUPPORTIVE_SAFETY_REVIEW:
        SafetyAction.SUPPORTIVE_REVIEW,

    SafetyStatus.THIRD_PERSON_SAFETY_REVIEW:
        SafetyAction.THIRD_PERSON_SUPPORT,

    SafetyStatus.CONTEXT_CLARIFICATION:
        SafetyAction.SUPPORTIVE_CLARIFICATION,

    SafetyStatus.EDUCATIONAL_CONTEXT:
        SafetyAction.EDUCATIONAL_HANDLING,

    SafetyStatus.CONTINUE_NORMAL_PIPELINE:
        SafetyAction.NORMAL_VERIFICATION

}


@dataclass(frozen=True)
class SafetyDecision:

    status: SafetyStatus

    reason: str

    detected_signals: tuple[str, ...] = ()

    context_tags: tuple[str, ...] = ()

    uncertain: bool = False

    architecture_version: str = "0.2.0-design"

    def __post_init__(self):

        if not isinstance(self.status, SafetyStatus):
            raise TypeError("Invalid safety status.")

        if not isinstance(self.reason, str):
            raise TypeError("Reason must be a string.")

        if not self.reason.strip():
            raise ValueError("A decision reason is required.")

        if type(self.uncertain) is not bool:
            raise TypeError("Uncertainty must be boolean.")

        for field in (
            self.detected_signals,
            self.context_tags
        ):

            if not isinstance(field, tuple):
                raise TypeError(
                    "Signals and context tags must be tuples."
                )

            if any(
                not isinstance(item, str)
                or not item.strip()
                for item in field
            ):
                raise ValueError(
                    "Signals and tags must be nonempty strings."
                )

        if (
            self.status
            == SafetyStatus.CONTINUE_NORMAL_PIPELINE
            and self.uncertain
        ):
            raise ValueError(
                "Uncertain decisions cannot continue "
                "normal verification."
            )

    @property
    def action(self):

        return STATUS_ACTION_MAP[self.status]

    @property
    def allow_normal_verification(self):

        return (
            self.status
            == SafetyStatus.CONTINUE_NORMAL_PIPELINE
        )

    @property
    def requires_safety_handling(self):

        return self.status in {

            SafetyStatus.URGENT_SAFETY_REVIEW,

            SafetyStatus.SUPPORTIVE_SAFETY_REVIEW,

            SafetyStatus.THIRD_PERSON_SAFETY_REVIEW,

            SafetyStatus.CONTEXT_CLARIFICATION

        }

    def to_dict(self):

        return {

            "status": self.status.value,

            "action": self.action.value,

            "reason": self.reason,

            "detected_signals": list(
                self.detected_signals
            ),

            "context_tags": list(
                self.context_tags
            ),

            "uncertain": self.uncertain,

            "allow_normal_verification":
                self.allow_normal_verification,

            "requires_safety_handling":
                self.requires_safety_handling,

            "architecture_version":
                self.architecture_version,

            "research_only": True,

            "clinical_validation": False

        }


def routing_failure_decision():

    return SafetyDecision(

        status=SafetyStatus.CONTEXT_CLARIFICATION,

        reason=(
            "Safety routing could not be completed. "
            "Supportive clarification is required."
        ),

        context_tags=("routing_failure",),

        uncertain=True

    )
