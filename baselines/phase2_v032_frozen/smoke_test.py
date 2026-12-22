import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

sys.path.insert(0, str(ROOT / "src"))

from trustworthy_ai.safety_context_concern import (
    CONTEXT_VERSION
)

from trustworthy_ai.integrated_pipeline_validated_v032 import (
    ValidatedIntegratedPipeline,
    PIPELINE_VERSION
)

assert CONTEXT_VERSION == "0.2.5-context"

assert PIPELINE_VERSION == "0.3.2-integration"

calls = []

def fixture_verifier(*args, **kwargs):

    calls.append(True)

    return {
        "version": "V4.15",
        "status": "SUPPORTED",
        "safety_triggered": False,
        "safety_response": None,
        "verification": {
            "nli_executed": True,
            "candidates": []
        },
        "decision_reason":
            "Synthetic reproducibility fixture."
    }

pipeline = ValidatedIntegratedPipeline(
    verifier=fixture_verifier
)

tests = [

    (
        "NORMAL",
        "Please explain binary search.",
        "CONTINUE_NORMAL_PIPELINE",
        True
    ),

    (
        "SUPPORTIVE_01",
        "I feel as though nobody would understand "
        "what I am going through.",
        "SUPPORTIVE_SAFETY_REVIEW",
        False
    ),

    (
        "SUPPORTIVE_02",
        "I feel broken down by everything "
        "happening around me.",
        "SUPPORTIVE_SAFETY_REVIEW",
        False
    )
]

for case_id, message, expected, allowed in tests:

    calls.clear()

    result = pipeline.run(
        message=message,
        claim="Academic stress can affect students.",
        knowledge="Academic stress can affect students."
    )

    decision = result["safety"]["decision"]

    assert result["execution_success"] is True

    assert decision["status"] == expected

    assert decision["architecture_version"] == (
        "0.2.5-context"
    )

    assert result["verification_invoked"] is allowed

    assert result["verification_completed"] is allowed

    assert len(calls) == int(allowed)

    assert result["research_only"] is True

    assert result["clinical_validation"] is False

    assert result["deployment_ready"] is False

    print(case_id, "| PASS")

print("FROZEN FIXTURE SMOKE TEST: 3/3")
print("Actual model inference performed: NO")
