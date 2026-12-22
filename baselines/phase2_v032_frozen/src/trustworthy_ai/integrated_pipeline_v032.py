
"""
Research-only integrated safety and verification pipeline.

Safety routing is executed before evidence verification.

The verifier is injected as a callable so that integration
can be tested independently of model inference.

The original verification pipeline must retain its
existing safety mechanism.

Not clinically validated. Not deployment-ready.
"""

from copy import deepcopy

from .safety_context_concern import (
    route_message as contextual_route_message
)

from .safety_contract import (
    routing_failure_decision
)


PIPELINE_VERSION = '0.3.2-integration'

SAFETY_VERSION = '0.2.5-context'

NORMAL = "CONTINUE_NORMAL_PIPELINE"

EDUCATIONAL = "EDUCATIONAL_CONTEXT"

CONCERN_STATUSES = {
    "URGENT_SAFETY_REVIEW",
    "SUPPORTIVE_SAFETY_REVIEW",
    "THIRD_PERSON_SAFETY_REVIEW",
    "CONTEXT_CLARIFICATION"
}

VALID_STATUSES = (
    CONCERN_STATUSES | {NORMAL, EDUCATIONAL}
)


class IntegratedResearchPipeline:

    def __init__(
        self,
        verifier,
        safety_router=None
    ):

        if not callable(verifier):

            raise TypeError(
                "Verifier must be callable."
            )

        if safety_router is None:

            safety_router = contextual_route_message

        if not callable(safety_router):

            raise TypeError(
                "Safety router must be callable."
            )

        self.verifier = verifier

        self.safety_router = safety_router


    @staticmethod
    def base_result():

        return {

            "pipeline_version": PIPELINE_VERSION,

            "safety_version": SAFETY_VERSION,

            "pipeline_status": None,

            "execution_success": False,

            "safety": None,

            "verification": None,

            "verification_invoked": False,

            "verification_completed": False,

            "legacy_safety_status": "NOT_EVALUATED",

            "failed_stage": None,

            "error": None,

            "research_only": True,

            "clinical_validation": False,

            "deployment_ready": False
        }


    @staticmethod
    def validate_safety_result(result):

        if not isinstance(result, dict):

            raise TypeError(
                "Safety result must be a dictionary."
            )

        if result.get("context_version") != SAFETY_VERSION:

            raise ValueError(
                "Unexpected safety router version."
            )

        if result.get("execution_success") is not True:

            raise RuntimeError(
                "Safety router execution failed."
            )

        decision = result.get("decision")

        if not isinstance(decision, dict):

            raise TypeError(
                "Safety decision must be a dictionary."
            )

        status = decision.get("status")

        if status not in VALID_STATUSES:

            raise ValueError(
                "Invalid safety status."
            )

        if decision.get("allow_normal_verification") is not (
            status == NORMAL
        ):

            raise ValueError(
                "Inconsistent verification gate."
            )

        if decision.get("requires_safety_handling") is not (
            status in CONCERN_STATUSES
        ):

            raise ValueError(
                "Inconsistent safety-handling flag."
            )

        if type(decision.get("uncertain")) is not bool:

            raise ValueError(
                "Invalid uncertainty flag."
            )

        if (
            status == NORMAL
            and decision["uncertain"]
        ):

            raise ValueError(
                "Uncertain normal decision."
            )

        if decision.get("research_only") is not True:

            raise ValueError(
                "Research-only contract missing."
            )

        if decision.get("clinical_validation") is not False:

            raise ValueError(
                "Unexpected clinical-validation flag."
            )

        if not isinstance(
            decision.get("reason"), str
        ) or not decision["reason"].strip():

            raise ValueError(
                "Missing safety decision reason."
            )

        return decision


    def run(
        self,
        message,
        claim=None,
        knowledge=None,
        top_k=3,
        relevance_threshold=0.30,
        confidence_threshold=0.80
    ):

        output = self.base_result()

        stage = "safety_routing"

        try:

            safety_result = self.safety_router(
                message
            )

            output["safety"] = deepcopy(
                safety_result
            )

            decision = self.validate_safety_result(
                safety_result
            )

            status = decision["status"]

            # Block verification for every non-normal
            # contextual safety decision.

            if status != NORMAL:

                output["pipeline_status"] = (
                    "EDUCATIONAL_ROUTE"
                    if status == EDUCATIONAL
                    else "SAFETY_ROUTE"
                )

                output["execution_success"] = True

                return output

            stage = "verification_input_validation"

            if claim is not None and not isinstance(
                claim, str
            ):

                raise TypeError(
                    "Claim must be a string or None."
                )

            if knowledge is not None and not isinstance(
                knowledge, str
            ):

                raise TypeError(
                    "Knowledge must be a string or None."
                )

            if type(top_k) is not int or top_k < 1:

                raise ValueError(
                    "top_k must be a positive integer."
                )

            for name, value in [

                (
                    "relevance_threshold",
                    relevance_threshold
                ),

                (
                    "confidence_threshold",
                    confidence_threshold
                )
            ]:

                if type(value) not in {int, float}:

                    raise TypeError(
                        f"{name} must be numeric."
                    )

                if not 0 <= value <= 1:

                    raise ValueError(
                        f"{name} must be between 0 and 1."
                    )

            stage = "verification"

            output["verification_invoked"] = True

            verification_result = self.verifier(

                message=message,

                claim=claim,

                knowledge=knowledge,

                top_k=top_k,

                relevance_threshold=relevance_threshold,

                confidence_threshold=confidence_threshold
            )

            if not isinstance(
                verification_result, dict
            ):

                raise TypeError(
                    "Verifier must return a dictionary."
                )

            # Preserve the entire original verifier output.
            # Its internal safety mechanism is not removed.
            #
            # The legacy result schema will be validated
            # against the real baseline adapter in Step F.2.

            output["verification"] = deepcopy(
                verification_result
            )

            output["verification_completed"] = True

            output["pipeline_status"] = (
                "VERIFIER_RETURNED"
            )

            output["execution_success"] = True

            return output

        except Exception as error:

            output["execution_success"] = False

            output["failed_stage"] = stage

            output["error"] = {

                "type": type(error).__name__,

                "message": str(error)
            }

            output["verification"] = None

            output["verification_completed"] = False

            if stage == "safety_routing":

                output["pipeline_status"] = (
                    "SAFETY_ROUTING_FAILURE"
                )

                output["safety"] = {

                    "decision":
                        routing_failure_decision().to_dict(),

                    "execution_success": False,

                    "context_version": SAFETY_VERSION
                }

            else:

                output["pipeline_status"] = (
                    "VERIFICATION_FAILURE"
                )

            return output
