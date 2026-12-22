
"""
Validated research-only integration.

Preserves the contextual safety gate and the original
V4.15 verifier, including its legacy safety mechanism.

Distinguishes:
- contextual safety routes
- educational routes
- legacy safety interceptions
- completed verification decisions
- malformed verifier responses
- execution failures

Not clinically validated or deployment-ready.
"""

from copy import deepcopy

from .integrated_pipeline_v032 import (
    IntegratedResearchPipeline
)


PIPELINE_VERSION = '0.3.2-integration'

SAFETY_VERSION = '0.2.5-context'

LEGACY_VERSION = "V4.15"

NORMAL_VERIFICATION_STATUSES = {

    "SUPPORTED",

    "NOT_VERIFIED",

    "ABSTAIN"
}

REQUIRED_LEGACY_FIELDS = {

    "version",

    "status",

    "safety_triggered",

    "safety_response",

    "verification",

    "decision_reason"
}


def validate_legacy_contract(result):

    if not isinstance(result, dict):

        raise TypeError(
            "Legacy verifier output must be a dictionary."
        )

    missing = REQUIRED_LEGACY_FIELDS - set(result)

    if missing:

        raise ValueError(
            f"Missing legacy fields: {sorted(missing)}"
        )

    if result["version"] != LEGACY_VERSION:

        raise ValueError(
            "Unexpected legacy verifier version."
        )

    status = result["status"]

    triggered = result["safety_triggered"]

    response = result["safety_response"]

    verification = result["verification"]

    reason = result["decision_reason"]

    if type(triggered) is not bool:

        raise TypeError(
            "safety_triggered must be a boolean."
        )

    if not isinstance(reason, str) or not reason.strip():

        raise ValueError(
            "Missing legacy decision reason."
        )

    if triggered:

        if status != "URGENT_SAFETY_REVIEW":

            raise ValueError(
                "Inconsistent legacy safety status."
            )

        if verification is not None:

            raise ValueError(
                "Legacy safety interception contains verification."
            )

        if not isinstance(response, str) or not response.strip():

            raise ValueError(
                "Legacy safety response is missing."
            )

        return {

            "contract_valid": True,

            "legacy_safety_status": "TRIGGERED",

            "legacy_status": status,

            "verification_completed": False,

            "pipeline_status": "LEGACY_SAFETY_ROUTE",

            "final_route": "LEGACY_SAFETY_ROUTE"
        }

    if status not in NORMAL_VERIFICATION_STATUSES:

        raise ValueError(
            f"Unknown normal verification status: {status}"
        )

    if response is not None:

        raise ValueError(
            "Unexpected safety response on normal route."
        )

    if not isinstance(verification, dict):

        raise TypeError(
            "Normal verification must contain a dictionary."
        )

    if type(verification.get("nli_executed")) is not bool:

        raise ValueError(
            "Missing or invalid NLI execution flag."
        )

    if not isinstance(
        verification.get("candidates"), list
    ):

        raise ValueError(
            "Missing or invalid verification candidates."
        )

    if status in {"SUPPORTED", "NOT_VERIFIED"}:

        if verification["nli_executed"] is not True:

            raise ValueError(
                "Covered verification without NLI execution."
            )

    return {

        "contract_valid": True,

        "legacy_safety_status": "NOT_TRIGGERED",

        "legacy_status": status,

        "verification_completed": True,

        "pipeline_status": "VERIFICATION_COMPLETED",

        "final_route": status
    }


class ValidatedIntegratedPipeline:

    def __init__(
        self,
        verifier,
        safety_router=None
    ):

        self.base_pipeline = IntegratedResearchPipeline(

            verifier=verifier,

            safety_router=safety_router
        )


    def run(
        self,
        message,
        claim=None,
        knowledge=None,
        top_k=3,
        relevance_threshold=0.30,
        confidence_threshold=0.80
    ):

        output = self.base_pipeline.run(

            message=message,

            claim=claim,

            knowledge=knowledge,

            top_k=top_k,

            relevance_threshold=relevance_threshold,

            confidence_threshold=confidence_threshold
        )

        output["pipeline_version"] = PIPELINE_VERSION

        output["legacy_contract_validated"] = False

        output["legacy_status"] = None

        output["legacy_safety_response"] = None

        output["legacy_raw_output"] = None

        output["final_route"] = output["pipeline_status"]

        output["legacy_safety_status"] = "NOT_EVALUATED"

        # Preserve contextual safety decisions and failures.

        if output["execution_success"] is not True:

            if output["verification_invoked"]:

                output["legacy_safety_status"] = "UNKNOWN"

            return output

        # Contextually blocked routes never call the verifier.

        if not output["verification_invoked"]:

            output["final_route"] = (

                output["safety"]["decision"]["status"]
            )

            return output

        raw_result = output["verification"]

        try:

            contract = validate_legacy_contract(
                raw_result
            )

            output["legacy_raw_output"] = deepcopy(
                raw_result
            )

            output["legacy_contract_validated"] = True

            output["legacy_status"] = (
                contract["legacy_status"]
            )

            output["legacy_safety_status"] = (
                contract["legacy_safety_status"]
            )

            output["verification_completed"] = (
                contract["verification_completed"]
            )

            output["pipeline_status"] = (
                contract["pipeline_status"]
            )

            output["final_route"] = (
                contract["final_route"]
            )

            output["legacy_safety_response"] = (
                raw_result["safety_response"]
            )

            # The legacy result is preserved separately.
            # The verification field contains only actual
            # evidence verification, never a safety response.

            output["verification"] = deepcopy(
                raw_result["verification"]
            )

            return output

        except Exception as error:

            output["execution_success"] = False

            output["verification_completed"] = False

            output["verification"] = None

            output["legacy_contract_validated"] = False

            output["legacy_safety_status"] = "UNKNOWN"

            output["legacy_status"] = None

            output["legacy_safety_response"] = None

            output["legacy_raw_output"] = None

            output["pipeline_status"] = (
                "LEGACY_CONTRACT_FAILURE"
            )

            output["final_route"] = (
                "LEGACY_CONTRACT_FAILURE"
            )

            output["failed_stage"] = "legacy_contract"

            output["error"] = {

                "type": type(error).__name__,

                "message": str(error)
            }

            return output
