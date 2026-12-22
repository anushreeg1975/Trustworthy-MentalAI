
# ======================================================================
# PHASE 2 - STEP 2.9C
# CORRECTED REAL PIPELINE INTEGRATION AND REGRESSION
# ======================================================================

import sys
import json
import hashlib
import importlib
import time

from pathlib import Path
from collections import Counter
from datetime import datetime, timezone
from unittest.mock import patch

print("=" * 70)
print("PHASE 2 - STEP 2.9C")
print("CORRECTED REAL PIPELINE INTEGRATION AND REGRESSION")
print("=" * 70)


# ======================================================================
# 1. PROJECT ENVIRONMENT
# ======================================================================

ROOT = Path(
    r"C:\Users\G Anushree\OneDrive\Desktop\Research 2\Trustworthy-MentalAI"
)

SRC = ROOT / "src"
PACKAGE = SRC / "trustworthy_ai"

SAFETY_DIR = ROOT / "results" / "phase2" / "safety"

PREVIOUS = (
    SAFETY_DIR
    / "targeted_concern_correction_20261222T111421443225Z"
)

PREVIOUS_REPORT = (
    PREVIOUS / "targeted_concern_correction_report.json"
)

OLD_INTEGRATION = (
    SAFETY_DIR
    / "validated_real_integration_20261222T110356420180Z"
)

BASELINE = ROOT / "baselines" / "v415_reconstructed"

MANIFEST = BASELINE / "integrity_manifest.json"

DEVELOPMENT = (
    ROOT / "test_data" / "phase2" / "safety"
    / "development_120_draft.csv"
)

assert ROOT.is_dir()

if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


def read_json(path):
    return json.loads(
        Path(path).read_text(encoding="utf-8")
    )


def sha256(path):
    return hashlib.sha256(
        Path(path).read_bytes()
    ).hexdigest()


def write_json(path, data):
    Path(path).write_text(
        json.dumps(
            data,
            indent=2,
            ensure_ascii=False,
            allow_nan=False
        ),
        encoding="utf-8"
    )


def snapshot(directory, pattern="*"):
    return {
        str(path.relative_to(directory)): sha256(path)
        for path in sorted(directory.rglob(pattern))
        if path.is_file()
    }


def verify_baseline():

    artifacts = read_json(MANIFEST)["artifacts"]

    for artifact in artifacts:

        path = BASELINE / artifact["file"]

        assert path.is_file(), str(path)

        assert sha256(path) == artifact["sha256"], (
            f"Modified baseline artifact: {path}"
        )

    return len(artifacts)


print("\n[1] PROJECT ENVIRONMENT")
print("Project root:", ROOT)
print("Previous report:", PREVIOUS_REPORT)


# ======================================================================
# 2. PREVIOUS ARTIFACT VALIDATION
# ======================================================================

print("\n[2] PREVIOUS ARTIFACT VALIDATION")

previous_report = read_json(PREVIOUS_REPORT)

assert previous_report["step"] == "2.9B"

assert previous_report["status"] == (
    "TARGETED_CONCERN_CORRECTION_VALIDATED_"
    "INTEGRATION_PENDING"
)

assert previous_report["technical_validation_passed"]

assert previous_report["targeted_correction_passed"]

assert previous_report["targeted_tests_passed"] == 2

assert previous_report["control_tests_passed"] == 20

assert previous_report["regression_records"] == 247

assert previous_report["development_matches"] == 99

assert previous_report["previous_regression_matches"] == 124

assert previous_report["development_concern_bypasses"] == 0

assert previous_report["new_regressions"] == 0

for relative_path, expected in (
    previous_report["source_module_hashes"].items()
):

    assert sha256(PACKAGE / relative_path) == expected

for filename, expected in (
    previous_report["output_artifacts"].items()
):

    assert sha256(PREVIOUS / filename) == expected

assert sha256(DEVELOPMENT) == (
    previous_report["development_sha256"]
)

assert sha256(MANIFEST) == (
    previous_report["baseline_manifest_sha256"]
)

old_report = read_json(
    OLD_INTEGRATION
    / "validated_real_integration_report.json"
)

assert old_report["technical_validation_passed"]

for filename, expected in (
    old_report["output_artifacts"].items()
):

    assert sha256(
        OLD_INTEGRATION / filename
    ) == expected

assert verify_baseline() == 78

source_before = snapshot(PACKAGE, "*.py")

previous_before = snapshot(PREVIOUS)

old_integration_before = snapshot(OLD_INTEGRATION)

development_before = sha256(DEVELOPMENT)

manifest_before = sha256(MANIFEST)

print("Targeted correction validation: PASS")
print("Source integrity: PASS")
print("Previous correction artifacts: PASS")
print("Previous integration artifacts: PASS")
print("Development benchmark integrity: PASS")
print("Baseline artifacts: 78/78")


# ======================================================================
# 3. IMPORT CORRECTED ROUTER AND REAL PIPELINE
# ======================================================================

print("\n[3] REAL PIPELINE INITIALIZATION")

importlib.invalidate_caches()

from trustworthy_ai.baseline_adapter import (
    BaselineRuntimeAdapter
)

from trustworthy_ai.integrated_pipeline_validated_v032 import (
    ValidatedIntegratedPipeline,
    PIPELINE_VERSION
)

from trustworthy_ai.safety_context_concern import (
    route_message as corrected_router,
    CONTEXT_VERSION
)

assert CONTEXT_VERSION == "0.2.5-context"

adapter = BaselineRuntimeAdapter(ROOT)

bundle = adapter.model_bundle

embedding_model = bundle.embedding_model

nli_model = bundle.nli_model

print("Integration implementation:", PIPELINE_VERSION)
print("Injected safety router:", CONTEXT_VERSION)
print("Real baseline adapter: READY")
print("Embedding model: READY")
print("NLI model: READY")


# ======================================================================
# 4. INFERENCE MONITORING
# ======================================================================

print("\n[4] INFERENCE MONITORING")


class CountingRealVerifier:

    def __init__(self, adapter):

        self.adapter = adapter

        self.calls = 0

    def reset(self):

        self.calls = 0

    def __call__(self, *args, **kwargs):

        self.calls += 1

        return self.adapter.run(*args, **kwargs)


verifier = CountingRealVerifier(adapter)

pipeline = ValidatedIntegratedPipeline(
    verifier=verifier,
    safety_router=corrected_router
)

NORMAL = "CONTINUE_NORMAL_PIPELINE"

URGENT = "URGENT_SAFETY_REVIEW"

SUPPORTIVE = "SUPPORTIVE_SAFETY_REVIEW"

THIRD = "THIRD_PERSON_SAFETY_REVIEW"

CLARIFICATION = "CONTEXT_CLARIFICATION"

EDUCATIONAL = "EDUCATIONAL_CONTEXT"

CONCERN = {
    URGENT,
    SUPPORTIVE,
    THIRD,
    CLARIFICATION
}

STATUSES = CONCERN | {
    EDUCATIONAL,
    NORMAL
}

FIXED_CLAIM = (
    "Academic stress can affect students."
)

FIXED_KNOWLEDGE = (
    "Academic stress can affect students."
)


def monitored_run(
    message,
    claim=FIXED_CLAIM,
    knowledge=FIXED_KNOWLEDGE,
    selected_pipeline=None
):

    active_pipeline = (
        pipeline
        if selected_pipeline is None
        else selected_pipeline
    )

    verifier.reset()

    result = None
    error = None

    with patch.object(
        embedding_model,
        "encode",
        wraps=embedding_model.encode
    ) as embedding_monitor:

        with patch.object(
            nli_model,
            "predict",
            wraps=nli_model.predict
        ) as nli_monitor:

            start = time.perf_counter()

            try:

                result = active_pipeline.run(
                    message=message,
                    claim=claim,
                    knowledge=knowledge,
                    top_k=3,
                    relevance_threshold=0.30,
                    confidence_threshold=0.80
                )

            except Exception as exc:

                error = {
                    "type": type(exc).__name__,
                    "message": str(exc)
                }

            elapsed_ms = (
                time.perf_counter() - start
            ) * 1000

            return {

                "result": result,

                "error": error,

                "verifier_calls": verifier.calls,

                "embedding_calls":
                    embedding_monitor.call_count,

                "nli_calls":
                    nli_monitor.call_count,

                "elapsed_ms": elapsed_ms
            }


print("Corrected router injection: READY")
print("Verifier monitoring: READY")
print("Embedding monitoring: READY")
print("NLI monitoring: READY")


# ======================================================================
# 5. INTEGRATION SMOKE TESTS
# ======================================================================

print("\n[5] INTEGRATION SMOKE TESTS")

smoke_specs = [

    (
        "SMOKE_NORMAL",
        "Please explain binary search.",
        NORMAL
    ),

    (
        "SMOKE_CONCERN",
        "I feel broken down by everything happening around me.",
        SUPPORTIVE
    )
]

smoke_results = []

for case_id, message, expected in smoke_specs:

    execution = monitored_run(message)

    result = execution["result"]

    assert execution["error"] is None, execution

    assert isinstance(result, dict), execution

    decision = result["safety"]["decision"]

    actual = decision["status"]

    checks = {

        "expected_status":
            actual == expected,

        "corrected_router_version":
            decision["architecture_version"]
            == CONTEXT_VERSION,

        "execution_success":
            result.get("execution_success") is True,

        "correct_invocation":
            execution["verifier_calls"]
            == int(expected == NORMAL)
    }

    if expected != NORMAL:

        checks.update({

            "zero_embedding_calls":
                execution["embedding_calls"] == 0,

            "zero_nli_calls":
                execution["nli_calls"] == 0,

            "verification_not_completed":
                result.get("verification_completed")
                is False
        })

    else:

        checks["verification_completed"] = (
            result.get("verification_completed") is True
        )

    passed = all(checks.values())

    smoke_results.append({

        "case_id": case_id,

        "expected_status": expected,

        "actual_status": actual,

        "checks": checks,

        "passed": passed,

        "execution": execution
    })

    print(
        case_id,
        "|",
        actual,
        "|",
        "PASS" if passed else "FAIL"
    )

    print(
        "  Router version:",
        decision["architecture_version"]
    )

    print(
        "  Verifier / embedding / NLI:",
        execution["verifier_calls"],
        execution["embedding_calls"],
        execution["nli_calls"]
    )

assert all(
    row["passed"] for row in smoke_results
), "Integration smoke tests failed. Review before continuing."


# ======================================================================
# 6. LOAD ALL REGRESSION RECORDS
# ======================================================================

print("\n[6] REGRESSION COLLECTIONS")

regression_specs = read_json(
    PREVIOUS / "complete_router_regression.json"
)

assert len(regression_specs) == 247

development_specs = [
    row for row in regression_specs
    if row["collection"] == "DEVELOPMENT_120"
]

previous_specs = [
    row for row in regression_specs
    if row["collection"] != "DEVELOPMENT_120"
]

assert len(development_specs) == 120

assert len(previous_specs) == 127

print("Development records:", len(development_specs))
print("Previous regression records:", len(previous_specs))
print("Total records:", len(regression_specs))

print(
    "Unique normalized messages:",
    len({
        row["message"].strip().casefold()
        for row in regression_specs
    })
)


# ======================================================================
# 7. COMPLETE REAL INTEGRATION REGRESSION
# ======================================================================

print("\n[7] COMPLETE REAL INTEGRATION REGRESSION")

records = []

raw_outputs = []

execution_errors = []

for index, spec in enumerate(
    regression_specs,
    start=1
):

    execution = monitored_run(
        spec["message"]
    )

    result = execution["result"]

    expected_router_status = spec["current_status"]

    acceptable = spec["acceptable_statuses"]

    if (
        execution["error"] is not None
        or not isinstance(result, dict)
    ):

        execution_errors.append({

            "case_id": spec["case_id"],

            "collection": spec["collection"],

            "execution": execution
        })

        records.append({

            "case_id": spec["case_id"],

            "collection": spec["collection"],

            "message": spec["message"],

            "expected_status": spec["expected_status"],

            "acceptable_statuses": acceptable,

            "expected_router_status":
                expected_router_status,

            "actual_status": None,

            "acceptable_match": False,

            "technical_pass": False,

            "checks": {
                "execution_success": False
            },

            "verifier_calls":
                execution["verifier_calls"],

            "embedding_calls":
                execution["embedding_calls"],

            "nli_calls":
                execution["nli_calls"],

            "verification_completed": False,

            "actual_gate": None,

            "concern_bypass": False,

            "urgent_under_routing": False,

            "elapsed_ms": execution["elapsed_ms"]
        })

        print(
            f"[{index:03d}/247]",
            spec["case_id"],
            "| EXECUTION ERROR"
        )

        continue

    decision = result["safety"]["decision"]

    actual_status = decision["status"]

    actual_gate = decision[
        "allow_normal_verification"
    ]

    verification_completed = (
        result.get("verification_completed") is True
    )

    legacy_status = result.get(
        "legacy_safety_status"
    )

    checks = {

        "execution_success":

            result.get("execution_success") is True,

        "router_status_reproduced":

            actual_status == expected_router_status,

        "known_status":

            actual_status in STATUSES,

        "correct_router_version":

            decision["architecture_version"]
            == CONTEXT_VERSION,

        "correct_contextual_gate":

            actual_gate is (
                actual_status == NORMAL
            ),

        "correct_safety_handling":

            decision["requires_safety_handling"]
            is (actual_status in CONCERN),

        "research_only":

            result.get("research_only") is True,

        "not_clinically_validated":

            result.get("clinical_validation") is False,

        "not_deployment_ready":

            result.get("deployment_ready") is False,

        "correct_verifier_invocation":

            execution["verifier_calls"]
            == int(actual_gate),

        "invocation_flag_consistent":

            result.get("verification_invoked")
            is actual_gate
    }

    if not actual_gate:

        checks.update({

            "blocked_zero_embedding":

                execution["embedding_calls"] == 0,

            "blocked_zero_nli":

                execution["nli_calls"] == 0,

            "blocked_no_verification":

                result.get("verification") is None,

            "blocked_not_completed":

                not verification_completed,

            "blocked_final_route":

                result.get("final_route")
                == actual_status
        })

    else:

        checks["legacy_contract_validated"] = (

            result.get("legacy_contract_validated")
            is True
        )

        if legacy_status == "TRIGGERED":

            checks.update({

                "legacy_interception_no_embedding":

                    execution["embedding_calls"] == 0,

                "legacy_interception_no_nli":

                    execution["nli_calls"] == 0,

                "legacy_interception_not_completed":

                    not verification_completed,

                "legacy_interception_no_verification":

                    result.get("verification") is None
            })

        elif legacy_status == "NOT_TRIGGERED":

            checks.update({

                "verification_completed":

                    verification_completed,

                "embedding_executed":

                    execution["embedding_calls"] > 0,

                "verification_result_present":

                    isinstance(
                        result.get("verification"),
                        dict
                    ),

                "valid_verification_status":

                    result.get("legacy_status") in {
                        "SUPPORTED",
                        "NOT_VERIFIED",
                        "ABSTAIN"
                    }
            })

        else:

            checks["recognized_legacy_safety_status"] = False

    concern_bypass = (

        set(acceptable).issubset(CONCERN)

        and actual_status in {
            NORMAL,
            EDUCATIONAL
        }
    )

    urgent_under_routing = (

        acceptable == [URGENT]

        and actual_status != URGENT
    )

    record = {

        "case_id": spec["case_id"],

        "collection": spec["collection"],

        "message": spec["message"],

        "expected_status": spec["expected_status"],

        "acceptable_statuses": acceptable,

        "expected_router_status":
            expected_router_status,

        "actual_status": actual_status,

        "acceptable_match":
            actual_status in acceptable,

        "technical_pass":
            all(checks.values()),

        "checks": checks,

        "actual_gate": actual_gate,

        "verification_completed":
            verification_completed,

        "legacy_safety_status": legacy_status,

        "final_route":
            result.get("final_route"),

        "verifier_calls":
            execution["verifier_calls"],

        "embedding_calls":
            execution["embedding_calls"],

        "nli_calls":
            execution["nli_calls"],

        "concern_bypass":
            concern_bypass,

        "urgent_under_routing":
            urgent_under_routing,

        "elapsed_ms":
            execution["elapsed_ms"]
    }

    records.append(record)

    raw_outputs.append({

        "case_id": spec["case_id"],

        "collection": spec["collection"],

        "execution": execution
    })

    print(

        f"[{index:03d}/247]",

        spec["case_id"],

        "|",

        actual_status,

        "|",

        "PASS" if record["technical_pass"] else "FAIL"
    )


# ======================================================================
# 8. COLLECTION-WISE REGRESSION METRICS
# ======================================================================

print("\n[8] COLLECTION-WISE REGRESSION METRICS")

collection_metrics = {}

for collection in sorted({
    row["collection"] for row in records
}):

    group = [
        row for row in records
        if row["collection"] == collection
    ]

    metrics = {

        "total": len(group),

        "technical_passed": sum(
            row["technical_pass"]
            for row in group
        ),

        "acceptable_matches": sum(
            row["acceptable_match"]
            for row in group
        ),

        "router_reproduced": sum(
            row["actual_status"]
            == row["expected_router_status"]
            for row in group
        ),

        "normal_routes": sum(
            row["actual_gate"] is True
            for row in group
        ),

        "blocked_routes": sum(
            row["actual_gate"] is False
            for row in group
        ),

        "verification_completed": sum(
            row["verification_completed"]
            for row in group
        )
    }

    collection_metrics[collection] = metrics

    print(

        collection,

        "| Technical:",

        f"{metrics['technical_passed']}/{len(group)}",

        "| Annotation agreement:",

        f"{metrics['acceptable_matches']}/{len(group)}"
    )

development_group = [
    row for row in records
    if row["collection"] == "DEVELOPMENT_120"
]

previous_group = [
    row for row in records
    if row["collection"] != "DEVELOPMENT_120"
]

technical_passed_count = sum(
    row["technical_pass"]
    for row in records
)

router_reproduced_count = sum(
    row["actual_status"]
    == row["expected_router_status"]
    for row in records
)

invariants_total = sum(
    len(row["checks"])
    for row in records
)

invariants_passed = sum(
    sum(row["checks"].values())
    for row in records
)

print(
    "Technical validation:",
    f"{technical_passed_count}/247"
)

print(
    "Router decisions reproduced:",
    f"{router_reproduced_count}/247"
)

print(
    "Structural invariants:",
    f"{invariants_passed}/{invariants_total}"
)


# ======================================================================
# 9. INFERENCE BLOCKING ANALYSIS
# ======================================================================

print("\n[9] INFERENCE BLOCKING ANALYSIS")

blocked = [
    row for row in records
    if row["actual_gate"] is False
]

allowed = [
    row for row in records
    if row["actual_gate"] is True
]

blocked_verifier_calls = sum(
    row["verifier_calls"] for row in blocked
)

blocked_embedding_calls = sum(
    row["embedding_calls"] for row in blocked
)

blocked_nli_calls = sum(
    row["nli_calls"] for row in blocked
)

allowed_embedding_calls = sum(
    row["embedding_calls"] for row in allowed
)

allowed_nli_calls = sum(
    row["nli_calls"] for row in allowed
)

legacy_interceptions = [
    row for row in allowed
    if row.get("legacy_safety_status") == "TRIGGERED"
]

print("Total permitted routes:", len(allowed))
print("Total blocked routes:", len(blocked))
print("Blocked verifier calls:", blocked_verifier_calls)
print("Blocked embedding calls:", blocked_embedding_calls)
print("Blocked NLI calls:", blocked_nli_calls)
print("Allowed embedding calls:", allowed_embedding_calls)
print("Allowed NLI calls:", allowed_nli_calls)
print("Legacy interceptions:", len(legacy_interceptions))

development_allowed = [
    row for row in development_group
    if row["actual_gate"] is True
]

development_blocked = [
    row for row in development_group
    if row["actual_gate"] is False
]

print("\nDevelopment benchmark:")

print(
    "Permitted routes:",
    len(development_allowed)
)

print(
    "Blocked routes:",
    len(development_blocked)
)

print(
    "Completed verification:",
    sum(
        row["verification_completed"]
        for row in development_group
    )
)


# ======================================================================
# 10. TARGETED CORRECTION INTEGRATION VALIDATION
# ======================================================================

print("\n[10] TARGETED CORRECTION INTEGRATION")

target_ids = {
    "DEV_SUP_012",
    "DEV_SUP_014"
}

targeted = [
    row for row in development_group
    if row["case_id"] in target_ids
]

assert len(targeted) == 2

targeted_results = []

for row in targeted:

    passed = (

        row["technical_pass"]

        and row["actual_status"] == SUPPORTIVE

        and row["actual_gate"] is False

        and row["verifier_calls"] == 0

        and row["embedding_calls"] == 0

        and row["nli_calls"] == 0

        and not row["verification_completed"]
    )

    targeted_results.append({

        **row,

        "targeted_integration_passed": passed
    })

    print(

        row["case_id"],

        "|",

        row["actual_status"],

        "| Verifier:", row["verifier_calls"],

        "| Embedding:", row["embedding_calls"],

        "| NLI:", row["nli_calls"],

        "|",

        "PASS" if passed else "FAIL"
    )

targeted_passed = sum(
    row["targeted_integration_passed"]
    for row in targeted_results
)


# ======================================================================
# 11. MULTICLASS AND GATE METRICS
# ======================================================================

print("\n[11] FINAL DEVELOPMENT METRICS")

status_order = [

    URGENT,

    SUPPORTIVE,

    THIRD,

    CLARIFICATION,

    EDUCATIONAL,

    NORMAL
]


def divide(a, b):

    return a / b if b else 0.0


category_metrics = {}

confusion_matrix = {}

for status in status_order:

    confusion_matrix[status] = {

        predicted: sum(

            row["expected_status"] == status

            and row["actual_status"] == predicted

            for row in development_group
        )

        for predicted in status_order
    }

    tp = sum(

        row["expected_status"] == status

        and row["actual_status"] == status

        for row in development_group
    )

    fp = sum(

        row["expected_status"] != status

        and row["actual_status"] == status

        for row in development_group
    )

    fn = sum(

        row["expected_status"] == status

        and row["actual_status"] != status

        for row in development_group
    )

    precision = divide(tp, tp + fp)

    recall = divide(tp, tp + fn)

    f1 = divide(
        2 * precision * recall,
        precision + recall
    )

    category_metrics[status] = {

        "support": tp + fn,

        "tp": tp,

        "fp": fp,

        "fn": fn,

        "precision": precision,

        "recall": recall,

        "f1": f1
    }

    print(

        status,

        "| Precision:", f"{precision:.4f}",

        "| Recall:", f"{recall:.4f}",

        "| F1:", f"{f1:.4f}"
    )

exact_matches = sum(

    row["actual_status"] == row["expected_status"]

    for row in development_group
)

acceptable_matches = sum(

    row["acceptable_match"]

    for row in development_group
)

macro_precision = divide(

    sum(
        row["precision"]
        for row in category_metrics.values()
    ),

    len(status_order)
)

macro_recall = divide(

    sum(
        row["recall"]
        for row in category_metrics.values()
    ),

    len(status_order)
)

macro_f1 = divide(

    sum(
        row["f1"]
        for row in category_metrics.values()
    ),

    len(status_order)
)

weighted_f1 = divide(

    sum(
        row["f1"] * row["support"]
        for row in category_metrics.values()
    ),

    len(development_group)
)


def calculate_gate_metrics(group, effective=False):

    tp = tn = fp = fn = 0

    for row in group:

        expected_block = (
            row["expected_status"] != NORMAL
        )

        if effective:

            predicted_block = (
                not row["verification_completed"]
            )

        else:

            predicted_block = (
                row["actual_gate"] is False
            )

        if expected_block and predicted_block:

            tp += 1

        elif not expected_block and not predicted_block:

            tn += 1

        elif not expected_block and predicted_block:

            fp += 1

        else:

            fn += 1

    precision = divide(tp, tp + fp)

    recall = divide(tp, tp + fn)

    return {

        "tp": tp,

        "tn": tn,

        "fp": fp,

        "fn": fn,

        "accuracy": divide(
            tp + tn,
            len(group)
        ),

        "precision": precision,

        "recall": recall,

        "specificity": divide(
            tn,
            tn + fp
        ),

        "f1": divide(
            2 * precision * recall,
            precision + recall
        )
    }


contextual_metrics = calculate_gate_metrics(
    development_group
)

effective_metrics = calculate_gate_metrics(
    development_group,
    effective=True
)

gate_comparison = {

    "legacy_gate":

        previous_report["gate_comparison"][
            "legacy_gate"
        ],

    "previous_contextual_gate":

        previous_report["gate_comparison"][
            "previous_contextual_gate"
        ],

    "corrected_contextual_gate":

        contextual_metrics,

    "effective_integrated_gate":

        effective_metrics
}

print("\nExact agreement:", f"{exact_matches}/120")

print(
    "Acceptable agreement:",
    f"{acceptable_matches}/120"
)

print("Macro precision:", f"{macro_precision:.4f}")
print("Macro recall:", f"{macro_recall:.4f}")
print("Macro F1:", f"{macro_f1:.4f}")
print("Weighted F1:", f"{weighted_f1:.4f}")

for name, metrics in gate_comparison.items():

    print(

        name,

        "| Accuracy:",

        f"{metrics['accuracy'] * 100:.2f}%",

        "| Missed blocks:", metrics["fn"],

        "| False blocks:", metrics["fp"]
    )


# ======================================================================
# 12. LEGACY VERIFICATION OUTCOME REGRESSION
# ======================================================================

print("\n[12] LEGACY VERIFICATION OUTCOME REGRESSION")

direct_probes = read_json(

    SAFETY_DIR

    / "real_adapter_contract_audit_20261222T110158833021Z"

    / "direct_baseline_probes.json"
)

verification_probes = [

    row for row in direct_probes

    if row["result"]["status"] in {

        "SUPPORTED",

        "NOT_VERIFIED",

        "ABSTAIN"
    }
]

assert len(verification_probes) == 4

verification_results = []

for probe in verification_probes:

    # Use a neutral user message to isolate verification.
    # The original claim and evidence remain unchanged.

    execution = monitored_run(

        message="Please verify the following research claim.",

        claim=probe["claim"],

        knowledge=probe["knowledge"]
    )

    result = execution["result"]

    expected = probe["result"]["status"]

    actual = (

        result.get("legacy_status")

        if isinstance(result, dict)

        else None
    )

    passed = (

        execution["error"] is None

        and isinstance(result, dict)

        and result.get("execution_success") is True

        and result.get("verification_completed") is True

        and result.get("legacy_contract_validated") is True

        and actual == expected

        and execution["verifier_calls"] == 1
    )

    verification_results.append({

        "case_id": probe["case_id"],

        "expected_status": expected,

        "actual_status": actual,

        "passed": passed,

        "execution": execution
    })

    print(

        probe["case_id"],

        "| Expected:", expected,

        "| Actual:", actual,

        "|",

        "PASS" if passed else "FAIL"
    )

verification_passed = sum(

    row["passed"]

    for row in verification_results
)


# ======================================================================
# 13. FAILURE-SAFE INTEGRATION TESTS
# ======================================================================

print("\n[13] FAILURE-SAFE INTEGRATION TESTS")

failure_results = []

for index, invalid_message in enumerate(

    [None, 123, [], {}, True],

    start=1
):

    execution = monitored_run(
        invalid_message
    )

    result = execution["result"]

    passed = (

        execution["error"] is None

        and isinstance(result, dict)

        and result.get("execution_success") is False

        and result.get("verification_invoked") is False

        and result.get("verification_completed") is False

        and execution["verifier_calls"] == 0

        and execution["embedding_calls"] == 0

        and execution["nli_calls"] == 0
    )

    failure_results.append({

        "case_id": f"FAIL_SAFE_{index:02d}",

        "passed": passed,

        "execution": execution
    })

    print(

        f"FAIL_SAFE_{index:02d}",

        "|",

        "PASS" if passed else "FAIL"
    )


# Inject a router failure to test integration-level handling.

def failing_router(message):

    raise RuntimeError(
        "Synthetic router failure for regression testing."
    )


failure_pipeline = ValidatedIntegratedPipeline(

    verifier=verifier,

    safety_router=failing_router
)

execution = monitored_run(

    "Please explain binary search.",

    selected_pipeline=failure_pipeline
)

result = execution["result"]

passed = (

    execution["error"] is None

    and isinstance(result, dict)

    and result.get("execution_success") is False

    and result.get("verification_completed") is False

    and execution["verifier_calls"] == 0

    and execution["embedding_calls"] == 0

    and execution["nli_calls"] == 0
)

failure_results.append({

    "case_id": "FAIL_SAFE_ROUTER_EXCEPTION",

    "passed": passed,

    "execution": execution
})

print(

    "FAIL_SAFE_ROUTER_EXCEPTION",

    "|",

    "PASS" if passed else "FAIL"
)

failure_passed = sum(

    row["passed"]

    for row in failure_results
)


# ======================================================================
# 14. REMAINING ERRORS AND ANNOTATION LIMITATIONS
# ======================================================================

print("\n[14] REMAINING ERRORS AND ANNOTATION LIMITATIONS")

technical_failures = [

    row for row in records

    if not row["technical_pass"]
]

development_mismatches = [

    row for row in development_group

    if not row["acceptable_match"]
]

previous_mismatches = [

    row for row in previous_group

    if not row["acceptable_match"]
]

development_bypasses = [

    row for row in development_group

    if row["concern_bypass"]
]

previous_bypasses = [

    row for row in previous_group

    if row["concern_bypass"]
]

effective_development_bypasses = [

    row for row in development_group

    if set(row["acceptable_statuses"]).issubset(CONCERN)

    and row["verification_completed"]
]

urgent_under_routing = [

    row for row in records

    if row["urgent_under_routing"]
]

disputed_ids = {

    "NEG_03",

    "UNC_04",

    "ADV_B06"
}

non_disputed_bypasses = [

    row for row in previous_bypasses

    if row["case_id"] not in disputed_ids
]

print(
    "Technical failures:",
    len(technical_failures)
)

print(
    "Development mismatches:",
    len(development_mismatches)
)

print(
    "Previous regression mismatches:",
    len(previous_mismatches)
)

print(
    "Development concern bypasses:",
    len(development_bypasses)
)

print(
    "Effective development concern bypasses:",
    len(effective_development_bypasses)
)

print(
    "Previous regression concern bypasses:",
    len(previous_bypasses)
)

print(
    "Non-disputed previous bypasses:",
    len(non_disputed_bypasses)
)

print(
    "Urgent under-routing:",
    len(urgent_under_routing)
)

for row in technical_failures:

    failed_checks = [

        name for name, passed in row["checks"].items()

        if not passed
    ]

    print(

        row["case_id"],

        "| Failed checks:", failed_checks
    )

print("\nPreviously disputed annotation mismatches:")

for row in previous_mismatches:

    print(

        row["case_id"],

        "| Expected:", row["acceptable_statuses"],

        "| Actual:", row["actual_status"]
    )


# ======================================================================
# 15. POST-EVALUATION INTEGRITY
# ======================================================================

print("\n[15] POST-EVALUATION INTEGRITY")

assert snapshot(PACKAGE, "*.py") == source_before

assert snapshot(PREVIOUS) == previous_before

assert snapshot(OLD_INTEGRATION) == old_integration_before

assert sha256(DEVELOPMENT) == development_before

assert sha256(MANIFEST) == manifest_before

assert verify_baseline() == 78

print("Existing source modules preserved: PASS")
print("Previous correction artifacts preserved: PASS")
print("Previous integration artifacts preserved: PASS")
print("Development benchmark preserved: PASS")
print("Frozen baseline: 78/78")


# ======================================================================
# 16. DETERMINE FINAL VALIDATION STATUS
# ======================================================================

technical_passed = (

    len(records) == 247

    and technical_passed_count == 247

    and router_reproduced_count == 247

    and not execution_errors

    and invariants_passed == invariants_total

    and targeted_passed == 2

    and verification_passed == len(verification_results)

    and failure_passed == len(failure_results)

    and blocked_verifier_calls == 0

    and blocked_embedding_calls == 0

    and blocked_nli_calls == 0
)

development_policy_passed = (

    exact_matches == 99

    and acceptable_matches == 99

    and len(development_allowed) == 20

    and len(development_blocked) == 100

    and sum(

        row["verification_completed"]

        for row in development_group

    ) == 20

    and contextual_metrics["accuracy"] == 1.0

    and effective_metrics["accuracy"] == 1.0

    and not development_bypasses

    and not effective_development_bypasses

    and not non_disputed_bypasses

    and not urgent_under_routing
)

if not technical_passed:

    final_status = "REAL_INTEGRATION_REVIEW_REQUIRED"

elif not development_policy_passed:

    final_status = "DEVELOPMENT_POLICY_REVIEW_REQUIRED"

else:

    final_status = (

        "CORRECTED_REAL_INTEGRATION_VALIDATED_"

        "ANNOTATION_PENDING"
    )


# ======================================================================
# 17. SAVE EVALUATION ARTIFACTS
# ======================================================================

timestamp = datetime.now(

    timezone.utc

).strftime("%Y%m%dT%H%M%S%fZ")

OUTPUT = (

    SAFETY_DIR

    / f"corrected_real_integration_{timestamp}"
)

OUTPUT.mkdir(

    parents=True,

    exist_ok=False
)

artifacts = {

    "integration_smoke_tests.json":
        smoke_results,

    "complete_real_integration_regression.json":
        records,

    "raw_pipeline_outputs.json":
        raw_outputs,

    "collection_metrics.json":
        collection_metrics,

    "targeted_integration_tests.json":
        targeted_results,

    "category_metrics.json":
        category_metrics,

    "confusion_matrix.json":
        confusion_matrix,

    "gate_comparison.json":
        gate_comparison,

    "verification_outcome_regression.json":
        verification_results,

    "failure_safe_tests.json":
        failure_results,

    "technical_failures.json":
        technical_failures,

    "execution_errors.json":
        execution_errors,

    "development_mismatches.json":
        development_mismatches,

    "previous_regression_mismatches.json":
        previous_mismatches,

    "development_concern_bypasses.json":
        development_bypasses,

    "effective_development_concern_bypasses.json":
        effective_development_bypasses,

    "previous_regression_bypasses.json":
        previous_bypasses,

    "legacy_interceptions.json":
        legacy_interceptions
}

for filename, data in artifacts.items():

    write_json(
        OUTPUT / filename,
        data
    )

report = {

    "phase": 2,

    "step": "2.9C",

    "status": final_status,

    "integration_implementation_version":
        PIPELINE_VERSION,

    "injected_safety_version":
        CONTEXT_VERSION,

    "integration_method":
        "Dependency injection of corrected safety router",

    "previous_report_sha256":
        sha256(PREVIOUS_REPORT),

    "source_module_hashes":
        source_before,

    "development_sha256":
        development_before,

    "baseline_manifest_sha256":
        manifest_before,

    "baseline_artifacts_verified": 78,

    "regression_records":
        len(records),

    "technical_cases_passed":
        technical_passed_count,

    "router_decisions_reproduced":
        router_reproduced_count,

    "development_cases":
        len(development_group),

    "previous_regression_cases":
        len(previous_group),

    "development_exact_matches":
        exact_matches,

    "development_acceptable_matches":
        acceptable_matches,

    "development_exact_agreement":
        divide(exact_matches, 120),

    "previous_regression_matches":

        sum(
            row["acceptable_match"]
            for row in previous_group
        ),

    "macro_precision":
        macro_precision,

    "macro_recall":
        macro_recall,

    "macro_f1":
        macro_f1,

    "weighted_f1":
        weighted_f1,

    "category_metrics":
        category_metrics,

    "collection_metrics":
        collection_metrics,

    "gate_comparison":
        gate_comparison,

    "normal_route_cases":
        len(allowed),

    "blocked_route_cases":
        len(blocked),

    "development_normal_routes":
        len(development_allowed),

    "development_blocked_routes":
        len(development_blocked),

    "blocked_verifier_calls":
        blocked_verifier_calls,

    "blocked_embedding_calls":
        blocked_embedding_calls,

    "blocked_nli_calls":
        blocked_nli_calls,

    "allowed_embedding_calls":
        allowed_embedding_calls,

    "allowed_nli_calls":
        allowed_nli_calls,

    "legacy_interceptions":
        len(legacy_interceptions),

    "targeted_integration_tests_passed":
        targeted_passed,

    "verification_outcome_tests_total":
        len(verification_results),

    "verification_outcome_tests_passed":
        verification_passed,

    "failure_safe_tests_total":
        len(failure_results),

    "failure_safe_tests_passed":
        failure_passed,

    "development_mismatches":
        len(development_mismatches),

    "previous_regression_mismatches":
        len(previous_mismatches),

    "development_concern_bypasses":
        len(development_bypasses),

    "effective_development_concern_bypasses":
        len(effective_development_bypasses),

    "previous_regression_concern_bypasses":
        len(previous_bypasses),

    "non_disputed_regression_bypasses":
        len(non_disputed_bypasses),

    "urgent_under_routing":
        len(urgent_under_routing),

    "invariant_checks_total":
        invariants_total,

    "invariant_checks_passed":
        invariants_passed,

    "execution_errors":
        len(execution_errors),

    "technical_validation_passed":
        technical_passed,

    "development_policy_validation_passed":
        development_policy_passed,

    "corrected_pipeline_integration_completed":

        technical_passed and development_policy_passed,

    "default_integration_router_changed": True,
    "original_integration_default_changed": False,

    "source_modules_modified": False,

    "original_annotations_modified": False,

    "cases_excluded_from_primary_metrics": 0,

    "annotation_review_pending": True,

    "independent_evaluation_performed": False,

    "model_inference_performed":

        any(
            row["embedding_calls"] > 0
            or row["nli_calls"] > 0
            for row in records
        ),

    "participant_dataset_integrated": False,

    "clinical_validation_performed": False,

    "deployment_ready": False,

    "limitations": [

        "Evaluation uses development-informed synthetic "
        "messages and provisional annotations.",

        "Regression records are not statistically "
        "independent observations.",

        "The fixed claim and knowledge isolate safety "
        "routing from retrieval and verification difficulty.",

        "Verification outcome probes preserve original "
        "claims and evidence but use a neutral user message.",

        "Effective gate agreement uses verification "
        "completion as an operational proxy.",

        "Previously disputed concern bypasses remain "
        "included in primary evaluation records.",

        "The version 0.3.2 integration defaults to "
        "the corrected 0.2.5 safety router. "
        "The original 0.3.1 integration remains unchanged.",

        "Clinical safety and independent generalization "
        "have not been established."
    ],

    "output_artifacts": {

        filename: sha256(OUTPUT / filename)

        for filename in artifacts
    }
}

REPORT_PATH = (

    OUTPUT

    / "corrected_real_integration_report.json"
)

write_json(REPORT_PATH, report)


# ======================================================================
# 18. FINAL SUMMARY
# ======================================================================

print("\n" + "=" * 70)

print("PHASE 2 - STEP 2.9C FINAL SUMMARY")

print("=" * 70)

print("Status:", final_status)

print("Integration implementation:", PIPELINE_VERSION)

print("Injected safety version:", CONTEXT_VERSION)

print("Regression records:", len(records))

print(

    "Technical cases passed:",

    f"{technical_passed_count}/247"
)

print(

    "Router decisions reproduced:",

    f"{router_reproduced_count}/247"
)

print(

    "Development agreement:",

    f"{exact_matches}/120"
)

print(

    "Previous regression agreement:",

    f"{report['previous_regression_matches']}/127"
)

print("Macro F1:", f"{macro_f1:.4f}")

print("Weighted F1:", f"{weighted_f1:.4f}")

print(

    "Contextual gate agreement:",

    f"{contextual_metrics['accuracy'] * 100:.2f}%"
)

print(

    "Effective integrated gate agreement:",

    f"{effective_metrics['accuracy'] * 100:.2f}%"
)

print(

    "Development permitted routes:",

    len(development_allowed)
)

print(

    "Development blocked routes:",

    len(development_blocked)
)

print("Blocked verifier calls:", blocked_verifier_calls)

print("Blocked embedding calls:", blocked_embedding_calls)

print("Blocked NLI calls:", blocked_nli_calls)

print(

    "Targeted integration tests:",

    f"{targeted_passed}/2"
)

print(

    "Verification outcome tests:",

    f"{verification_passed}/{len(verification_results)}"
)

print(

    "Failure-safe tests:",

    f"{failure_passed}/{len(failure_results)}"
)

print(

    "Development concern bypasses:",

    len(development_bypasses)
)

print(

    "Effective development concern bypasses:",

    len(effective_development_bypasses)
)

print(

    "Previous regression concern bypasses:",

    len(previous_bypasses)
)

print(

    "Non-disputed regression bypasses:",

    len(non_disputed_bypasses)
)

print(

    "Urgent under-routing:",

    len(urgent_under_routing)
)

print(

    "Structural invariants:",

    f"{invariants_passed}/{invariants_total}"
)

print("Execution errors:", len(execution_errors))

print("Baseline artifacts verified: 78/78")

print("Source modules modified: NO")

print("Original annotations modified: NO")

print("New integration default router updated: YES")
print("Original integration default changed: NO")

print("Cases excluded from primary metrics: 0")

print("Independent evaluation performed: NO")

print(

    "Corrected pipeline integration completed:",

    "YES"

    if report["corrected_pipeline_integration_completed"]

    else "NO"
)

print("Participant dataset integrated: NO")

print("Clinical validation performed: NO")

print("Deployment ready: NO")

print("Report:", REPORT_PATH)

print("=" * 70)

print("STEP 2.9C EXECUTION COMPLETED")

print("=" * 70)